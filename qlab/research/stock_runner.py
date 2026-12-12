"""The counted runner for stock cards (research/drafts/stock-gates/SPEC.md section 4; the owner's option A in
APPROVED.md beside it). Paper research only: nothing here can send an order.

`qlab research run H0xx` hands a card whose `engine` is "stocks" to run_prelock here (runner.run_prelock); fund cards
never come here. The order is enforced in code, as in the fund runner:
  - the card, the research code, every tracked file and the data a run reads are committed before it starts;
  - the ledger is the lab's own: a run refuses a ledger file that did not exist before it, or one with no earlier
    trial (from a worktree or a copy, qlab would start a new, empty ledger and count nothing that came before);
  - the panel holds sessions up to STOCK_LAST_PRE_LOCKBOX and never later, and the costs use the spreads measured up
    to 2021 only (the cut table is kept beside the report and is what the data fingerprint hashes);
  - each trial (the baseline, then each declared neighbour) is recorded in the ledger as soon as its numbers exist,
    before any gate is computed;
  - the gates are gates.pre_lockbox_stocks (the stock G1 and G5; every other gate the fund one) and the verdict is
    gates.verdict_pre_lockbox, unchanged;
  - the report keeps the fund report's top-level keys, so runner.run_fdr (G10) works on it unchanged.
There is no stock lockbox path yet: runner.run_lockbox refuses a stock card.

Gates v2 (2026-12-12; qlab/research/gates.py): a card with `gates: v2` is judged by gates.pre_lockbox_stocks with
gates_version="v2"; a card without the field by v1, through exactly the call made before v2. The report records the
gate set (gates_version, and a line on its page); a v2 verdict row in the ledger marks each gate (runner.ledger_gates).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config
from ..backtest import stats
from ..data import stocks as stockdata
from ..stocks import news
from ..stocks import panel as panel_mod
from ..stocks.costs import StockCostModel
from ..stocks.earnings_rules import PredictedEarningsWindow
from . import cards, gates, league4, ledger
from .league import LeagueError, _sr_daily
from . import runner as _fund_runner
from .runner import (PipelineError, _f, _pct, _report_dir, _write_report, card_gates_version, gates_kwargs, gates_lines,
                     ledger_gates)

HISTORY_FROM = league4.HISTORY_FROM             # "2016-01-04": the first session of the stock data
END = gates.STOCK_LAST_PRE_LOCKBOX              # the last session a pre-lockbox stock panel holds
N_TWINS = 500                                   # stock-swap twins for a card (APPROVED.md, reading 5)
TWIN_SEED = 3
UNIVERSE = "top200"
REPLICATION_UNIVERSE = "ranks201-400"
BENCHMARKS = ["SPY"]
OPEN_RULE = "rest_like_close"                   # conventions 1.4: the open is charged like the closing auction
CONVENTIONS = "1.7"                             # the twins' volatility quintiles measured with history
TIER = "T2/T3 backtest, pre-lockbox data only"
SLICE_KEYS = ("first", "last", "years", "mean_excess_annual", "sharpe", "t_hac", "max_drawdown", "trades", "win_rate",
              "expectancy_per_trade", "exposure")
TRIAL_KEYS = ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades", "first", "last")
MIN_SLICE_SESSIONS = 60                         # as the fund runner's slices: fewer sessions are not summarised
SPREADS_LAST_YEAR = int(END[:4])                # 2021: no spread measured after it is charged before the lockbox
SPREADS_SNAPSHOT = "half_spread_bps_stocks.to2021.json"   # the cut table a run charged, kept in its folder
LAB_FOLDER = "~/coinflip-lab"                   # where the lab's own ledger (var/lab.db) lives on this Mac

# The rules a stock card may name, by its `strategy` field. Each class is listed here on purpose; league 4's registry
# (qlab.stocks.rules.REGISTRY) is not changed, and the noise test's no-edge rule is never listed.
RULES = {PredictedEarningsWindow.name: PredictedEarningsWindow}


# ====================================================================================================== preconditions
def _rel(path: Path) -> str:
    try:
        return str(Path(path).relative_to(config.ROOT))
    except ValueError:
        return str(path)


def make_rule(strategy: str, params: dict | None):
    if strategy not in RULES:
        raise PipelineError(f"no stock card rule {strategy!r}; known: {sorted(RULES)} (stock_runner.RULES)")
    try:
        return RULES[strategy](**dict(params or {}))
    except (TypeError, ValueError) as exc:
        raise PipelineError(f"the rule {strategy!r} refuses these parameters: {exc}") from exc


def check_card(card: cards.Card) -> tuple[str, float]:
    """The card's own conditions (SPEC section 4). Returns (first scoreable session, t hurdle)."""
    meta, hyp_id = card.meta, card.id
    if not card.runnable:
        raise PipelineError(f"{hyp_id} is {meta.get('status')}: not runnable")
    if not cards.is_committed(card.path):
        raise PipelineError(f"{hyp_id}: commit the card before testing it (the commit proves the rules came first)")
    wanted = {"engine": "stocks", "null": "stock_swap", "universe": UNIVERSE,
              "replication_universe": REPLICATION_UNIVERSE}
    for field, value in wanted.items():
        if meta.get(field) != value:
            raise PipelineError(f"{hyp_id}: a stock card needs {field}: {value} (the card says {meta.get(field)!r})")
    if list(meta.get("benchmarks") or []) != BENCHMARKS:
        raise PipelineError(f"{hyp_id}: a stock card's benchmarks must be {BENCHMARKS} (G8 regresses on SPY alone); "
                            f"the card says {meta.get('benchmarks')!r}")
    span = meta.get("scored_pre_lockbox")
    days = [gates._day(x) for x in span] if isinstance(span, (list, tuple)) and len(span) == 2 else None
    if not days or days[1] != END or days[0] is None:
        raise PipelineError(f"{hyp_id}: scored_pre_lockbox must be [first scoreable session, {END!r}]; "
                            f"the card says {span!r}")
    first = days[0]
    try:
        session = cal.is_session(first)
    except Exception:  # noqa: BLE001 - outside the calendar
        session = False
    if not session or first < HISTORY_FROM:
        raise PipelineError(f"{hyp_id}: the first scoreable session {first} is not an exchange session of the stock "
                            f"data (from {HISTORY_FROM})")
    try:
        gates.stock_halves(first)
    except ValueError as exc:
        raise PipelineError(f"{hyp_id}: {exc}") from exc
    try:
        hurdle = float(meta["t_hurdle"])
    except (TypeError, ValueError) as exc:
        raise PipelineError(f"{hyp_id}: t_hurdle {meta.get('t_hurdle')!r} is not a number") from exc
    return first, hurdle


def card_rules(card: cards.Card) -> tuple[object, list[tuple[dict, object]]]:
    """The baseline rule and each declared neighbour's rule (its params replace only the baseline params it names),
    all on the baseline's bar length, since every neighbour runs on the same panel."""
    meta = card.meta
    base = make_rule(meta["strategy"], meta.get("params"))
    out = []
    for nb in meta.get("neighbors") or []:
        rule = make_rule(meta["strategy"], {**(meta.get("params") or {}), **(nb.get("params") or {})})
        if int(rule.bar_minutes) != int(base.bar_minutes):
            raise PipelineError(f"{card.id}: neighbour {nb.get('label')!r} uses {rule.bar_minutes}-minute bars; every "
                                f"neighbour runs on the baseline's panel ({base.bar_minutes}-minute bars)")
        out.append((nb, rule))
    return base, out


def git_status_tracked() -> str:
    """`git status --porcelain --untracked-files=no` of the repository; PipelineError if git cannot answer."""
    out = subprocess.run(["git", "-C", str(config.ROOT), "status", "--porcelain", "--untracked-files=no"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise PipelineError(f"cannot read the repository's state (git status: {out.stderr.strip()[:200]})")
    return out.stdout.strip()


def check_repository() -> str:
    """The research code committed and no tracked file changed. Returns the code commit."""
    sha = cards.code_sha()
    if sha.endswith("-dirty") or sha.startswith("nogit"):
        raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the run ({sha})")
    changed = git_status_tracked()
    if changed:
        lines = changed.splitlines()
        raise PipelineError(f"{len(lines)} tracked file(s) have uncommitted changes, e.g. {lines[0].strip()!r}: commit "
                            "them before the run")
    return sha


def data_files() -> list[Path]:
    """Files whose content changes what a stock run computes: the corporate-action corrections, the top-200 table (and
    the member list and its known gaps, which make the universe with it), the measured spreads and the SEC files."""
    return [league4.CORRECTIONS, stockdata.TOP_FILE, stockdata.COMPONENTS, stockdata.GAPS_FILE,
            stockdata.SPREAD_SUMMARY, news.CIK_MAP, news.UNMAPPED, news.FILINGS]


def check_data_committed() -> None:
    for path in data_files():
        if not Path(path).exists() or not cards.is_committed(path):
            raise PipelineError(f"{Path(path).name} is not committed: the commit proves the data came before the run")


def check_ledger() -> None:
    """The run's ledger must be the lab's own (review S3): a ledger file that does not exist yet, or one that holds no
    earlier trial, is refused, and the check opens it read-only so that it never creates or changes one. Run from a
    worktree or a copy of the lab, qlab would otherwise start a new, empty ledger beside that copy: the run's trials and
    verdict would be counted nowhere else, and G9 would read a trial count of a few instead of the lab's."""
    path = Path(config.DB_PATH)
    where = (f"run it from the lab's own folder ({LAB_FOLDER}), whose var/lab.db holds every trial so far, not from a "
             "worktree or a copy")
    if not path.exists():
        raise PipelineError(f"the ledger {path} does not exist: {where}")
    try:
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            n = con.execute("SELECT COUNT(*) FROM trials WHERE kind!='lockbox'").fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error as exc:
        if "no such table" not in str(exc):          # locked, or not a ledger at all: say so, do not guess
            raise PipelineError(f"cannot read the ledger {path} ({exc}): {where}") from exc
        n = 0
    if not n:
        raise PipelineError(f"the ledger {path} holds no earlier trial: {where}")


# ====================================================================================================== data and costs
def _year(label) -> int | None:
    text = str(label).strip()
    return int(text) if text.isdigit() else None


def pre_lockbox_spreads(path: Path | None = None) -> dict:
    """The measured half-spread table (qlab.data.stocks.SPREAD_SUMMARY) cut to the years up to 2021: everything a
    pre-lockbox stock run may be charged (review S1). The table also holds 2022 to 2026, sampled for league 4's final;
    the cost model takes "the key's year, or the nearest sampled year", which would charge some 2016-2021 key-years a
    spread measured after 2021. A key with no sample up to 2021 is left out and pays the half-cent fallback. This is
    the rule of league 4's pre-lockbox snapshots (research/reports/league-4/round2_runs/), whose 2016-2021 values equal
    the table's. Returns the file's own layout: {"keys": {key: {"open": {year: bp}, "rest": {year: bp}}}, ...}."""
    path = Path(path) if path is not None else stockdata.SPREAD_SUMMARY
    body = json.loads(path.read_text())
    table = body.get("keys", body)
    keys = {}
    for key, entry in table.items():
        if not isinstance(entry, Mapping):
            continue
        if isinstance(entry.get("open"), Mapping) or isinstance(entry.get("rest"), Mapping):
            cut = {slot: {str(y): v for y, v in (entry.get(slot) or {}).items()
                          if _year(y) is not None and _year(y) <= SPREADS_LAST_YEAR} for slot in ("open", "rest")}
            cut = {slot: years for slot, years in cut.items() if years}
        else:                                       # the other layout the cost model reads: {year: {open, rest}}
            cut = {str(y): v for y, v in entry.items() if _year(y) is not None and _year(y) <= SPREADS_LAST_YEAR}
        if cut:
            keys[str(key)] = cut
    return {"note": f"{path.name} cut to the years up to {SPREADS_LAST_YEAR} for a pre-lockbox stock run: half the "
                    "median time-weighted quoted spread, in basis points", "years_up_to": SPREADS_LAST_YEAR,
            "keys": keys}


def write_spreads_snapshot(snapshot: Path) -> Path:
    """pre_lockbox_spreads() written to `snapshot` (atomically, in a fixed form, so that its bytes change only when a
    spread the run can be charged changes)."""
    snapshot = Path(snapshot)
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    tmp = snapshot.with_name(snapshot.name + ".tmp")
    tmp.write_text(json.dumps(pre_lockbox_spreads(), indent=1, sort_keys=True))
    tmp.replace(snapshot)
    return snapshot


def stock_costs(snapshot: Path | None = None) -> StockCostModel:
    """Measured costs (conventions 1.4) from the spreads measured up to 2021 only: each stock's half-spread for its
    year, or the nearest sampled year up to 2021, else half a cent at the day's open; the open charged like the close;
    plus 0.35 bp a side. With `snapshot` the cut table is written there first and the model is loaded from that file,
    as league 4's rounds did, so the run's data fingerprint can hash exactly what it charged."""
    if snapshot is not None:
        return StockCostModel.measured(write_spreads_snapshot(snapshot), open_rule=OPEN_RULE)
    table = pre_lockbox_spreads()
    digest = hashlib.sha256(json.dumps(table, sort_keys=True).encode()).hexdigest()[:12]
    return StockCostModel(half_spread_table=table["keys"], open_rule=OPEN_RULE,
                          sources={"spreads": {"path": str(stockdata.SPREAD_SUMMARY), "sha": digest,
                                               "years_up_to": SPREADS_LAST_YEAR}})


def build_panel(first_scoreable: str, bar_minutes: int, attach_news: bool = True):
    """One stock panel, the monthly top 200 from HISTORY_FROM to END and never later, with the SEC filing flags."""
    panel = panel_mod.build_stock_panel(first_scoreable, END, bar_minutes=int(bar_minutes), history_from=HISTORY_FROM)
    if len(panel.days) == 0 or panel.days[-1] > pd.Timestamp(END):
        raise PipelineError(f"the panel runs past {END}: a pre-lockbox run never loads lockbox data")
    if attach_news:
        news.attach(panel)
    return panel


def data_fingerprint(panel, spreads: Path, sec_files: bool = True) -> str:
    """Short hash of every file the run read: league 4's fingerprint (bars, daily and adjusted files, the top-200 table,
    the corrections, the spreads and the funds' bars), with `spreads` the snapshot the costs were loaded from (the
    spreads up to 2021, stock_costs), and the SEC files (as R001's)."""
    fp = league4.data_fingerprint(panel.keys, HISTORY_FROM, END, Path(spreads), funds=list(panel.ref))
    if not sec_files:
        return fp
    parts = [fp] + [hashlib.sha256(Path(p).read_bytes()).hexdigest()
                    for p in (news.CIK_MAP, news.UNMAPPED, news.FILINGS)]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


# ====================================================================================================== scoring
def score_only(strategy, panel, scored_from: str, costs):
    """A rule's result on the scored stretch, metrics only (no twins, no look-ahead test), exactly as
    league4.run_scored scores it: weights on the whole panel's rules view, positions carried in from the history left
    out (start_flat), the scored sessions simulated alone."""
    from ..stocks.engine import run
    from ..stocks.metrics import summarize
    a = int(np.searchsorted(panel.days, pd.Timestamp(scored_from)))
    if a >= len(panel.days):
        raise PipelineError(f"no sessions from {scored_from} in the panel")
    W, N = strategy.weights(panel.for_rules())
    W, N, _ = league4.start_flat(W, N, panel, a)
    res = run(W[a:], N[a:], panel.slice_days(a, len(panel.days)), costs)
    return summarize(res), res


def slice_metrics(res, start, end, nominal: bool = False) -> dict:
    """The summary of the sessions of a StockResult between two dates (as the fund runner's slices: with fewer than
    60 sessions only the count). nominal=True also records the two dates asked for as "from" and "to"."""
    from ..stocks.metrics import summarize
    sl = res.slice(start, end)
    out = {"from": str(start), "to": str(end)} if nominal else {}
    out["sessions"] = int(len(sl.days))
    if len(sl.days):
        out["first"], out["last"] = str(sl.days[0].date()), str(sl.days[-1].date())
    if len(sl.days) >= MIN_SLICE_SESSIONS:
        m = summarize(sl)
        out.update({k: m[k] for k in SLICE_KEYS})
    return out


def core_evidence(e: dict, first_scoreable: str) -> dict:
    """The parts of a stock ev (gates.pre_lockbox_stocks) that league4.run_scored's output gives directly: the
    metrics with sr_daily, the twins, the double-cost run, the halves fixed by gates.stock_halves, and alpha and beta
    against SPY from the stock metrics. Shared by the counted runner and the stock noise test."""
    res = e["result"]
    m = dict(e["metrics"])
    m["sr_daily"] = _sr_daily(res.daily_excess.to_numpy(dtype=float))
    (h1_from, h1_to), (h2_from, h2_to) = gates.stock_halves(first_scoreable)
    beta = m.get("beta_spy")
    return {
        "first_scoreable": first_scoreable,
        "metrics": m,
        "twins": e["twins"],
        "cost_stress": {"mean_excess_annual": float(e["mean_at_double_cost"])},
        "slices": {"first_half": slice_metrics(res, h1_from, h1_to, nominal=True),
                   "second_half": slice_metrics(res, h2_from, h2_to, nominal=True)},
        "alpha": {"alpha_annual": m.get("alpha_annual"), "alpha_t": m.get("alpha_t"),
                  "betas": [round(float(beta), 3) if beta is not None else float("nan")],
                  "benchmarks": list(BENCHMARKS)},
        "history_sessions": int(e["history_sessions"]), "scored_sessions": int(e["scored_sessions"]),
        "dropped_at_start": int(e.get("dropped_at_start", 0)), "zeroed_weights": int(res.zeroed_weights),
    }


def leak_evidence(lk: dict) -> dict:
    """qlab.stocks.leak.check's answer in the shape the gates read (G0): ok, dates_tested (its points_tested) and the
    failures, with the change-point counts kept beside."""
    return {"ok": lk.get("ok"), "dates_tested": int(lk.get("points_tested") or 0),
            "failures": [str(x) for x in (lk.get("failures") or [])],
            "change_points_total": lk.get("change_points_total"),
            "change_points_tested": lk.get("change_points_tested")}


def _trial_metrics(m: dict, **extra) -> dict:
    from .league import _clean
    return _clean({**{k: m.get(k) for k in TRIAL_KEYS}, **extra})


# ====================================================================================================== the run
def run_prelock(hyp_id: str, rerun: bool = False, n_twins: int = N_TWINS) -> dict:
    """The pre-lockbox run of a stock card (SPEC section 4). Refuses with PipelineError before anything is recorded
    unless every precondition holds; then records each trial as soon as its numbers exist, the verdict and the status,
    and writes research/reports/<id>/prelock.json, prelock.md and prelock_daily.csv."""
    card = cards.find(hyp_id)
    first, hurdle = check_card(card)
    version = card_gates_version(card)           # gates v2: the card's gate set, or PipelineError
    if version == "v2":
        _fund_runner.check_v2_in_force()         # v2 is in force only after its three noise tests pass
    strategy, neighbours = card_rules(card)
    code_sha = check_repository()
    check_data_committed()
    check_ledger()                               # before ledger.connect(), which would create a missing ledger
    meta = card.meta
    con = ledger.connect()
    try:
        ledger.upsert_hypothesis(con, hyp_id, meta["title"], meta["family"], _rel(card.path))
        had = con.execute("SELECT COUNT(*) FROM trials WHERE hyp_id=? AND kind IN ('baseline','rerun')",
                          (hyp_id,)).fetchone()[0]
        if had and not rerun:
            raise PipelineError(f"{hyp_id} already has a baseline run; see research/reports/{hyp_id}/")
        snapshot = _report_dir(hyp_id) / SPREADS_SNAPSHOT
        costs = stock_costs(snapshot)
        panel = build_panel(first, strategy.bar_minutes)
        fp = data_fingerprint(panel, snapshot)
        common = dict(hyp_id=hyp_id, family=meta["family"], strategy=meta["strategy"], data_until=END,
                      data_fingerprint=fp, code_sha=code_sha, card_sha=card.sha())
        for i in range(int(meta.get("prior_trials") or 0) if not had else 0):
            ledger.record_trial(con, kind="smoke", label=f"smoke run {i + 1} before registration (same parameters)",
                                params=strategy.params, metrics={"note": "disclosed on the card"}, **common)

        # 3. the baseline: measured costs, the double-cost run, the stock-swap twins (volatility with history, 1.7)
        #    and the look-ahead test on the whole panel; recorded as soon as its numbers exist
        try:
            e = league4.run_scored(strategy, "stock_swap", panel, first, costs, n_twins=n_twins, seed=TWIN_SEED,
                                   check_leak=True, twin_vol_history=True)
        except LeagueError as exc:
            raise PipelineError(f"{hyp_id}: {exc}") from exc
        res = e["result"]
        ledger.record_trial(con, kind="rerun" if had else "baseline", label="baseline", params=strategy.params,
                            metrics=_trial_metrics({**e["metrics"], "sr_daily": _sr_daily(res.daily_excess.to_numpy())},
                                                   mean_at_double_cost=e["mean_at_double_cost"],
                                                   twin_p=e["twins"].get("p_value"), look_ahead_ok=e["leak"].get("ok")),
                            **common)
        ev = core_evidence(e, first)
        ev["leak"] = leak_evidence(e["leak"])

        # 4. each declared neighbour on the same panel and stretch, metrics only; each a trial
        ev["neighbours"] = []
        for nb, rule in neighbours:
            m2, res2 = score_only(rule, panel, first, costs)
            row = {"label": nb["label"], "params": dict(nb.get("params") or {}),
                   **{k: m2.get(k) for k in ("mean_excess_annual", "sharpe", "t_hac", "trades", "years", "first",
                                             "last")},
                   "sr_daily": _sr_daily(res2.daily_excess.to_numpy(dtype=float))}
            ledger.record_trial(con, kind="neighbour", label=nb["label"], params=rule.params,
                                metrics=_trial_metrics(row), **common)
            ev["neighbours"].append(row)
            del res2

        # 5. the rest of the evidence, as the fund runner: the post-publication slice, the deflated Sharpe with the
        #    trial counts read after this run's trials, the bootstrap ranges, the one-year drawdowns, the PSR
        ppf = meta.get("post_publication_from")
        ev["slices"]["post_publication"] = None
        if ppf and pd.Timestamp(str(ppf)) <= pd.Timestamp(END) - pd.Timedelta(days=365):
            ev["slices"]["post_publication"] = slice_metrics(res, str(ppf), END)
        x = res.daily_excess.to_numpy(dtype=float)
        fam = [t.get("sr_daily") for t in ledger.family_trials(con, meta["family"]) if t.get("sr_daily") is not None]
        n_family, n_lab = ledger.count_trials(con, meta["family"]), ledger.count_trials(con)
        ev["dsr"] = {"family": stats.dsr(x, n_family, fam), "n_family": n_family,
                     "lab": stats.dsr(x, n_lab, None), "n_lab": n_lab}
        ev["bootstrap"] = stats.bootstrap_ci(x)
        ev["drawdown_1y"] = stats.bootstrap_max_drawdown(x, horizon=config.TRADING_DAYS)
        ev["psr"] = stats.psr(x)

        # 6. the gates (under the card's gate set) and the verdict
        g = gates.pre_lockbox_stocks(ev, hurdle, **gates_kwargs(version))
        verdict, failed = gates.verdict_pre_lockbox(g)
        ledger.record_verdict(con, hyp_id, "pre_lockbox", verdict, ledger_gates(g, version))
        ledger.set_status(con, hyp_id, verdict, "failed " + ", ".join(failed) if failed else
                          "all pre-lockbox gates passed; batch false-discovery check pending")

        # 7. the report: the fund report's top-level keys (runner.run_fdr reads it), and the stock facts beside
        turnover = float(res.turnover.sum())
        report = {"id": hyp_id, "title": meta["title"], "stage": "pre_lockbox", "tier": TIER, "run_at": ledger.now(),
                  "strategy": strategy.describe(),
                  "data": {"first": str(panel.days[0].date()), "last": str(panel.days[-1].date()), "fingerprint": fp,
                           "history_from": HISTORY_FROM, "scored_from": ev["metrics"].get("first"),
                           "universe": UNIVERSE, "keys": len(panel.keys), "bar_minutes": int(panel.bar_minutes),
                           "conventions": CONVENTIONS, "panel_conventions": panel.meta.get("conventions"),
                           "sec_flags": True},
                  "code_sha": code_sha, "card_sha": card.sha(),
                  "costs_bps_per_side": float(res.daily_cost.sum() / turnover * 1e4) if turnover > 0 else None,
                  "verdict": verdict, "failed_gates": failed, "gates": g, "evidence": ev, "gates_version": version,
                  "engine": "stocks", "paper_trading": True, "n_twins": int(n_twins), "twin_seed": TWIN_SEED,
                  "costs": f"StockCostModel.measured({SPREADS_SNAPSHOT}, open_rule={OPEN_RULE!r}) (conventions 1.4; "
                           f"spreads measured up to {SPREADS_LAST_YEAR} only), and the same doubled",
                  "halves": [list(h) for h in gates.stock_halves(first)]}
        _write_report(hyp_id, "prelock", report)
        write_daily(hyp_id, res)
        return report
    finally:
        con.close()


def write_daily(hyp_id: str, res) -> Path:
    """The scored stretch's daily results (after and before costs, the day's cost, the exposure) as
    research/reports/<id>/prelock_daily.csv."""
    frame = pd.DataFrame({"net_excess": res.daily_excess, "gross_excess": res.daily_gross_excess,
                          "cost": res.daily_cost, "exposure": res.exposure})
    frame.index = pd.DatetimeIndex(res.days).strftime("%Y-%m-%d")
    frame.index.name = "date"
    path = _report_dir(hyp_id) / "prelock_daily.csv"
    frame.to_csv(path, float_format="%.10g")
    return path


# ====================================================================================================== the report page
def _num(v, how: str) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "n/a"
    return format(x, how) if np.isfinite(x) else "n/a"


def render_markdown(r: dict) -> str:
    """The plain-words page of a stock card's pre-lockbox report (runner.render_markdown sends stock reports here)."""
    ev = r.get("evidence") or {}
    m = ev.get("metrics") or {}
    data = r.get("data") or {}
    strat = r.get("strategy") or {}
    L = [f"# {r['id']}: {r.get('title', '')}", "",
         f"**Stage:** {str(r.get('stage', '')).replace('_', ' ')}  |  **Verdict:** {r.get('verdict')}"
         + (f" (failed {', '.join(r['failed_gates'])})" if r.get("failed_gates") else ""),
         f"**Evidence tier:** {r.get('tier', TIER)}. PAPER research: a backtest on past prices, not paper or live "
         "trading results.",
         f"**Data:** each month's 200 most traded S&P 500 stocks ({data.get('keys', 'n/a')} stocks over the years), "
         f"{data.get('bar_minutes', 30)}-minute bars, history from {data.get('history_from', HISTORY_FROM)}, scored "
         f"from {data.get('scored_from', 'n/a')} to {data.get('last', 'n/a')}, with the SEC 8-K filing flags "
         f"(data {data.get('fingerprint', 'n/a')}). **Rules:** `{strat.get('name')}` "
         f"{json.dumps(strat.get('params') or {})} (card {r.get('card_sha')}, code {r.get('code_sha')}).",
         f"**Costs:** each stock's measured half-spread for its year, or the nearest year measured up to "
         f"{SPREADS_LAST_YEAR} (none measured later is used), plus 0.35 bp a side (conventions 1.4); "
         f"{_num(r.get('costs_bps_per_side'), '.2f')} bp a side on average over this run's trades. "
         f"**Twins:** {r.get('n_twins', 'n/a')} stock-swap twins matched on volatility measured with history "
         f"(conventions 1.7)."]
    L += gates_lines(r) + [""]
    L += ["## Gates", "", "| Gate | Question | Result | Needed | Pass |", "|---|---|---|---|---|"]
    for g in r.get("gates") or []:
        mark = "n/a" if g.get("passed") is None else ("yes" if g["passed"] else "**NO**")
        L.append(f"| {g.get('gate')} | {g.get('name')} | {g.get('value')} | {g.get('need')} | {mark} |")
    L += ["", "## Key numbers (after costs, in excess of the T-bill rate)", "",
          f"- Mean return {_pct(m.get('mean_excess_annual'))} a year (before costs "
          f"{_pct(m.get('gross_mean_excess_annual'))}; costs {_pct(m.get('cost_annual'))} a year), volatility "
          f"{_pct(m.get('vol_annual'))}, Sharpe ratio {_f(m.get('sharpe'))}, t-statistic {_f(m.get('t_hac'))}, over "
          f"{m.get('sessions', 'n/a')} sessions ({m.get('first', 'n/a')} to {m.get('last', 'n/a')}).",
          f"- {m.get('trades', 'n/a')} trades in {m.get('distinct_keys_traded', 'n/a')} stocks, each held "
          f"{_f(m.get('avg_nights_held'), 1)} nights on average; {_pct(m.get('win_rate'), 0)} winners, average win "
          f"{_pct(m.get('avg_win'))}, average loss {_pct(m.get('avg_loss'))}, expectancy "
          f"{_pct(m.get('expectancy_per_trade'), 3)} per trade. On average {_pct(m.get('exposure'), 0)} of capital "
          "was invested.",
          f"- Worst drawdown {_pct(m.get('max_drawdown'), 1)}; longest stretch under water "
          f"{m.get('longest_underwater_sessions', 'n/a')} sessions. At double costs the mean was "
          f"{_pct((ev.get('cost_stress') or {}).get('mean_excess_annual'))} a year."]
    tw = ev.get("twins") or {}
    if tw.get("applicable"):
        L.append(f"- Coin-flip twins (the same trades in other top-200 stocks of the same volatility): the rule made "
                 f"{_pct(tw.get('actual_annual'))} a year; the average twin made {_pct(tw.get('twin_mean_annual'))} "
                 f"and the best 5% made {_pct(tw.get('twin_p95_annual'))} or more. It beat "
                 f"{_f(tw.get('percentile'), 1)}% of {tw.get('n_twins')} twins (p = {_f(tw.get('p_value'), 4)}). "
                 f"Without the volatility match (reported, not deciding): p = "
                 f"{_f((tw.get('unmatched') or {}).get('p_value'), 4)}.")
    elif tw:
        L.append("- Coin-flip twins: not applicable (the rule held nothing, or every twin was the rule itself).")
    alpha = ev.get("alpha") or {}
    L.append(f"- Against SPY (reported in G8): beta {_num((alpha.get('betas') or [None])[0], '.2f')}, alpha "
             f"{_pct(alpha.get('alpha_annual'))} a year (t = {_f(alpha.get('alpha_t'))}).")
    if ev.get("bootstrap"):
        b = ev["bootstrap"]
        L.append(f"- 95% range for the yearly mean from resampling: {_pct(b['mean_annual'][0])} to "
                 f"{_pct(b['mean_annual'][1])}; for the Sharpe ratio: {_f(b['sharpe'][0])} to {_f(b['sharpe'][1])}.")
    if ev.get("drawdown_1y"):
        d = ev["drawdown_1y"]
        L.append(f"- Drawdowns to expect in any one year, from resampling: typical {_pct(d.get('p50'), 1)}, bad (1 in "
                 f"20) {_pct(d.get('p95'), 1)}, very bad (1 in 100) {_pct(d.get('p99'), 1)}.")
    slices = ev.get("slices") or {}
    for key, label in (("first_half", "First half"), ("second_half", "Second half"),
                       ("post_publication", "After the source paper's sample")):
        sl = slices.get(key)
        if not sl:
            continue
        span = f" (fixed as {sl['from']} to {sl['to']})" if "from" in sl else ""
        if "mean_excess_annual" in sl:
            L.append(f"- {label}{span}, {sl.get('first')} to {sl.get('last')}: mean "
                     f"{_pct(sl.get('mean_excess_annual'))} a year, Sharpe {_f(sl.get('sharpe'))}, t "
                     f"{_f(sl.get('t_hac'))}, {sl.get('trades')} trades.")
        else:
            L.append(f"- {label}{span}: only {sl.get('sessions', 0)} sessions, too few to summarise.")
    lk = ev.get("leak") or {}
    if lk:
        L.append(f"- Look-ahead test: {'passed' if lk.get('ok') else 'FAILED'} at {lk.get('dates_tested')} decision "
                 f"points ({lk.get('change_points_tested')} of the rule's {lk.get('change_points_total')} changes of "
                 "holding among them)." + (" First failures: " + "; ".join(lk['failures'][:2]) if lk.get("failures")
                                           else ""))
    if ev.get("neighbours"):
        L += ["", "## Neighbouring settings (declared on the card before the run; metrics only)", "",
              "| Setting | Mean a year | Sharpe | t | Trades |", "|---|---|---|---|---|"]
        for n in ev["neighbours"]:
            L.append(f"| {n.get('label')} | {_pct(n.get('mean_excess_annual'))} | {_f(n.get('sharpe'))} | "
                     f"{_f(n.get('t_hac'))} | {n.get('trades')} |")
    if m.get("by_year"):
        L += ["", "## Year by year (net, excess)", "",
              " | ".join(f"{y}: {_num(v, '+.1%')}" for y, v in m["by_year"].items())]
    for item in r.get("refreshed") or []:
        L += ["", f"Refreshed {item['at']}: {item['what']} recomputed. {item['note']}"]
    if r.get("fdr"):
        f = r["fdr"]
        L += ["", f"Batch check: p = {_f(f.get('p'), 4)}, Benjamini-Hochberg q = {_f(f.get('bh_q'), 3)}, Holm-adjusted "
                  f"p = {_f(f.get('holm_p'), 3)} across {f.get('batch_size')} hypotheses."]
    L += ["", "A stock card is never promoted on the top 200 alone: after its one lockbox look it needs one "
              "replication look on S&P 500 ranks 201 to 400 (research/drafts/stock-gates/APPROVED.md)."]
    return "\n".join(L) + "\n"
