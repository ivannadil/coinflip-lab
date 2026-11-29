"""A contest between intraday rules on past prices (docs/INTRADAY-LEAGUE.md).

Every entrant goes through the same steps: the look-ahead test, the engine with measured costs,
the same run at double cost, and its coin-flip twins. Then the whole field is tested together:
is the best rule better than the best of that many lucky rules (qlab/research/contest.py)?

Nothing here decides anything. A rule passes or fails by rules written down before the run, and
`run_league` refuses to run a slate the owner has not approved.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .. import cal, config
from ..backtest import stats
from ..config import TRADING_DAYS
from ..data import minute, store
from ..intraday import leak, rules
from ..intraday.costs import IntradayCostModel
from ..intraday.engine import run_intraday
from ..intraday.metrics import summarize
from ..intraday.panel import MinutePanel, build_minute_panel
from ..intraday.twins import KINDS, twin_test
from . import cards, contest, ledger

ROUND_1 = ("2016-01-04", "2019-12-31")
ROUND_2 = ("2020-01-01", "2021-12-31")
FINAL_FROM = "2022-01-01"
TWIN_P = 0.05

_panels: dict = {}


def panel_for(symbols: list[str], start: str, end: str | None) -> MinutePanel:
    """The minute panel for exactly these symbols and dates (the last one built is kept)."""
    key = (tuple(symbols), start, end)
    if key not in _panels:
        _panels.clear()
        _panels[key] = build_minute_panel(list(symbols), start, end)
    return _panels[key]


def run_entry(strategy, twin_kind: str, panel: MinutePanel, costs: IntradayCostModel, n_twins: int = 500,
              seed: int = 3, check_leak: bool = True) -> dict:
    """One rule on one panel: summary numbers, the daily series, the result at double cost, the
    coin-flip twins and the look-ahead test. The rule is always handed the rules view."""
    W = strategy.weights(panel.for_rules())
    res = run_intraday(W, panel, costs)
    out = {"metrics": summarize(res), "daily": res.daily_excess,
           "mean_at_double_cost": float(run_intraday(W, panel, costs.scaled(2.0)).daily_excess.mean() * TRADING_DAYS),
           "twins": twin_test(W, panel, costs, twin_kind, n=n_twins, seed=seed,
                              null_weights=strategy.null_weights if twin_kind == "custom" else None)}
    if check_leak:
        out["leak"] = leak.check(strategy, panel)
    return out


def is_finalist(entry: dict) -> tuple[bool, list[str]]:
    """The four conditions for going through round 1, and which ones failed."""
    m, tw = entry["metrics"], entry["twins"]
    failed = []
    if "leak" in entry and not entry["leak"]["ok"]:
        failed.append("look-ahead test")
    if not m.get("mean_excess_annual", 0.0) > 0:
        failed.append("made money after costs")
    if not entry["mean_at_double_cost"] > 0:
        failed.append("made money at double cost")
    if not (tw.get("applicable") and tw.get("p_value", 1.0) <= TWIN_P):
        failed.append("beat its coin-flip twins")
    return (not failed), failed


def field_tests(daily: pd.DataFrame, n_boot: int = 2000, seed: int = 17) -> dict:
    """The tests across the whole field. `daily` has one column per entrant; a session an entrant
    has no row for counts as a zero return (it held nothing)."""
    X = daily.fillna(0.0).to_numpy(dtype=float)
    years = len(daily) / TRADING_DAYS
    sharpes = [stats.sharpe(X[:, j]) for j in range(X.shape[1])]
    return {"entrants": int(X.shape[1]), "sessions": int(len(daily)), "years": round(years, 2),
            "best_sharpe": float(np.max(sharpes)) if sharpes else float("nan"),
            "luck_sharpe": contest.luck_sharpe(X.shape[1], years),
            "reality_check": contest.reality_check(X, n_boot=n_boot, seed=seed),
            "spa": contest.spa_test(X, n_boot=n_boot, seed=seed)}


def table(entries: dict[str, dict]) -> pd.DataFrame:
    """The league table, best Sharpe ratio first."""
    rows = []
    for name, e in entries.items():
        m, tw = e["metrics"], e["twins"]
        ok, failed = is_finalist(e)
        rows.append({"entrant": name, "mean_a_year": m.get("mean_excess_annual"), "sharpe": m.get("sharpe"),
                     "t": m.get("t_hac"), "trades_a_day": m.get("trades_per_day"), "cost_a_year": m.get("cost_annual"),
                     "win_rate": m.get("win_rate"), "worst_fall": m.get("max_drawdown"),
                     "mean_at_double_cost": e["mean_at_double_cost"], "twin_p": tw.get("p_value"),
                     "look_ahead_ok": e.get("leak", {}).get("ok"), "finalist": ok, "failed": ", ".join(failed)})
    return pd.DataFrame(rows).sort_values("sharpe", ascending=False, na_position="last").reset_index(drop=True)


def run_field(specs: list[dict], panel_of, costs: IntradayCostModel, n_twins: int = 500, check_leak: bool = True,
              n_boot: int = 2000) -> dict:
    """Run every entrant and the field tests. `specs` is a list of {"id", "strategy" (an object),
    "null"}; `panel_of(strategy)` returns the panel to run it on."""
    entries = {}
    for spec in specs:
        entries[spec["id"]] = run_entry(spec["strategy"], spec["null"], panel_of(spec["strategy"]), costs,
                                        n_twins=n_twins, check_leak=check_leak)
    daily = pd.DataFrame({k: e["daily"] for k, e in entries.items()})
    return {"entries": entries, "table": table(entries), "field": field_tests(daily, n_boot=n_boot)}


# ------------------------------------------------------------------ calibration on rules with no edge
def random_specs(k: int, seed: int, symbol: str = "SPY") -> list[dict]:
    """k rules with no information: random entry minutes, a mix of holding lengths and trade counts."""
    from ..intraday.rules import RandomIntraday
    rng = np.random.default_rng(seed)
    out = []
    for j in range(k):
        st = RandomIntraday(symbol=symbol, entries=int(rng.integers(1, 5)), minutes=int(rng.choice([5, 15, 30, 60, 120])),
                            seed=int(rng.integers(1, 2**31 - 1)))
        out.append({"id": f"R{j + 1:02d}", "strategy": st, "null": "time_shift" if j % 2 else "day_shuffle"})
    return out


def calibrate(panel: MinutePanel, costs: IntradayCostModel, fields: int = 100, rules_per_field: int = 16,
              twin_rules: int = 60, n_twins: int = 200, n_boot: int = 500, seed: int = 11) -> dict:
    """How often do the contest's tests cry wolf when no rule has any edge?

    Runs `fields` separate contests of `rules_per_field` random rules each and counts how often
    the Reality Check and the SPA test come out at 5% or below, and how often a contest ends
    with a "finalist" (a rule that made money after costs and at double cost; twins are checked
    on a smaller sample, `twin_rules` rules, because they are slower)."""
    rng = np.random.default_rng(seed)
    rc_hits = spa_hits = fields_with_profit = 0
    best_sharpes, means, costs_paid = [], [], []
    for _ in range(fields):
        specs = random_specs(rules_per_field, int(rng.integers(1, 2**31 - 1)), panel.symbols[0])
        cols, any_profit = {}, False
        for spec in specs:
            W = spec["strategy"].weights(panel.for_rules())
            res = run_intraday(W, panel, costs)
            cols[spec["id"]] = res.daily_excess
            means.append(float(res.daily_excess.mean() * TRADING_DAYS))
            costs_paid.append(float(res.daily_cost.mean() * TRADING_DAYS))
            if res.daily_excess.mean() > 0 and run_intraday(W, panel, costs.scaled(2.0)).daily_excess.mean() > 0:
                any_profit = True
        f = field_tests(pd.DataFrame(cols), n_boot=n_boot, seed=int(rng.integers(1, 2**31 - 1)))
        rc_hits += f["reality_check"]["p_value"] <= 0.05
        spa_hits += f["spa"]["p_consistent"] <= 0.05
        fields_with_profit += any_profit
        best_sharpes.append(f["best_sharpe"])
    p_values = []
    for spec in random_specs(twin_rules, int(rng.integers(1, 2**31 - 1)), panel.symbols[0]):
        W = spec["strategy"].weights(panel.for_rules())
        tw = twin_test(W, panel, costs, spec["null"], n=n_twins, seed=int(rng.integers(1, 2**31 - 1)))
        if tw["applicable"]:
            p_values.append(tw["p_value"])
    p_values = np.array(p_values)
    years = len(panel.days) / TRADING_DAYS
    return {"sessions": int(len(panel.days)), "years": round(years, 2), "fields": int(fields),
            "rules_per_field": int(rules_per_field),
            "reality_check_false_alarms": rc_hits / fields, "spa_false_alarms": spa_hits / fields,
            "fields_with_a_rule_profitable_at_double_cost": fields_with_profit / fields,
            "best_sharpe_mean": float(np.mean(best_sharpes)), "best_sharpe_p95": float(np.percentile(best_sharpes, 95)),
            "luck_sharpe_formula": contest.luck_sharpe(rules_per_field, years),
            "mean_net_a_year": float(np.mean(means)), "mean_cost_a_year": float(np.mean(costs_paid)),
            "twin_rules": int(len(p_values)), "twin_p_at_or_below_5pct": float((p_values <= 0.05).mean()),
            "twin_p_median": float(np.median(p_values))}


# ------------------------------------------------------------------ league 1 on real prices
DRAFT_DIR = config.RESEARCH / "drafts" / "league-1"
APPROVAL = DRAFT_DIR / "APPROVED.md"
REPORT_DIR = config.RESEARCH / "reports" / "league-1"
# Each league: its drafts (and which files), the owner's approval, and where its reports go. League 2
# is the intraday part of slate 2; that slate's daily-engine drafts go through the daily pipeline.
LEAGUES = {
    1: {"drafts": DRAFT_DIR, "pattern": "L[0-9][0-9]-*.md", "only_intraday": False, "reports": REPORT_DIR},
    2: {"drafts": config.RESEARCH / "drafts" / "slate-2", "pattern": "S[0-9][0-9]-*.md", "only_intraday": True,
        "reports": config.RESEARCH / "reports" / "league-2"},
    3: {"drafts": config.RESEARCH / "drafts" / "slate-3", "pattern": "T[0-9][0-9]-*.md", "only_intraday": True,
        "reports": config.RESEARCH / "reports" / "league-3"},
}
SCORED_FROM = {1: "2016-04-01", 2: "2020-01-01"}
WARMUP_SESSIONS = 120          # round 2: the sessions before 2020 are the rules' history, not scored
MIN_TRADES = 300               # the intraday history rule, over the scored sessions of rounds 1 and 2 together
SPA_P = 0.05                   # the field-wide luck test (Hansen's SPA, consistent p-value)
DRAFT_FIELDS = ("id", "title", "family", "status", "engine", "strategy", "params", "null")
RESULT_KEYS = ("first", "last", "sessions", "mean_excess_annual", "gross_mean_excess_annual", "cost_annual",
               "vol_annual", "sharpe", "t_hac", "max_drawdown", "trades", "trades_per_day", "win_rate", "avg_win",
               "avg_loss", "expectancy_per_trade", "avg_minutes_held", "exposure", "by_year")


class LeagueError(RuntimeError):
    """A league run was refused."""


def read_drafts(folder: Path = DRAFT_DIR, pattern: str = "L[0-9][0-9]-*.md", only_intraday: bool = False) -> list[dict]:
    """The league's drafts in id order, each with its YAML header and a hash of the file. With
    only_intraday, drafts for another engine are left out (slate 2 holds both kinds); without it
    they are refused. A draft whose status is AWAITING_DATA is left out: it cannot run."""
    out = []
    for path in sorted(folder.glob(pattern)):
        text = path.read_text()
        if not text.startswith("---"):
            raise LeagueError(f"{path.name}: missing YAML header")
        meta = yaml.safe_load(text.split("---", 2)[1])
        if only_intraday and (meta.get("engine") != "intraday" or meta.get("status") == "AWAITING_DATA"):
            continue
        missing = [k for k in DRAFT_FIELDS if k not in meta]
        if missing:
            raise LeagueError(f"{path.name}: missing fields {missing}")
        if meta["engine"] != "intraday":
            raise LeagueError(f"{path.name}: engine is {meta['engine']!r}, not 'intraday'")
        if meta["null"] not in KINDS:
            raise LeagueError(f"{path.name}: unknown coin-flip twin {meta['null']!r}; known: {list(KINDS)}")
        if len(meta.get("neighbors") or []) > 4:
            raise LeagueError(f"{path.name}: at most four neighbours")
        out.append({"path": path, "meta": meta, "sha": hashlib.sha256(path.read_bytes()).hexdigest()[:12]})
    ids = [d["meta"]["id"] for d in out]
    if len(set(ids)) != len(ids):
        raise LeagueError(f"two drafts share an id: {ids}")
    return out


def slate(drafts: list[dict]) -> list[dict]:
    """Every run of the league: each draft's baseline, then its neighbours. A neighbour's settings
    replace only the baseline settings it names."""
    runs = []
    for d in drafts:
        m = d["meta"]
        path = d["path"]
        common = {"draft": m["id"], "title": m["title"], "family": m["family"], "strategy": m["strategy"],
                  "null": m["null"], "card_sha": d["sha"],
                  "card_path": str(path.relative_to(config.ROOT)) if path.is_relative_to(config.ROOT) else str(path)}
        runs.append({**common, "id": m["id"], "kind": "baseline", "label": "baseline", "params": dict(m["params"])})
        for k, nb in enumerate(m.get("neighbors") or [], start=1):
            runs.append({**common, "id": f"{m['id']}.n{k}", "kind": "neighbour", "label": nb["label"],
                         "params": {**m["params"], **(nb.get("params") or {})}})
    return runs


def approved_code(drafts: list[dict], approval: Path = APPROVAL) -> str:
    """The code commit to run under, after checking that the owner's approval and every draft are
    committed and that no research code has uncommitted changes."""
    if not approval.exists():
        raise LeagueError(f"no approval: {approval.name} does not exist")
    for path in [approval] + [d["path"] for d in drafts]:
        if not cards.is_committed(path):
            raise LeagueError(f"{path.name} is not committed: the commit proves it came before the run")
    sha = cards.code_sha()
    if sha.endswith("-dirty"):
        raise LeagueError("research code has uncommitted changes: commit it before a run")
    return sha


def minute_fingerprint(symbols, first_day: str, last_day: str) -> str:
    """Short hash of the minute files (by year) and the daily files a run read."""
    manifest = json.loads(minute.MANIFEST.read_text()) if minute.MANIFEST.exists() else {}
    years = range(pd.Timestamp(first_day).year, pd.Timestamp(last_day).year + 1)
    blob = "|".join(f"{s}/{y}:{manifest.get(f'{s}/{y}', {}).get('sha256', 'missing')}"
                    for s in sorted(symbols) for y in years)
    daily = store.dataset_fingerprint(sorted(symbols) + ["VIX"])
    return hashlib.sha256(f"{blob}|daily:{daily}".encode()).hexdigest()[:12]


def round_window(number: int) -> tuple[str, str, str]:
    """(first session handed to the rules, first scored session, last session) of a round."""
    if number == 1:
        return ROUND_1[0], SCORED_FROM[1], ROUND_1[1]
    if number == 2:
        before = cal.sessions(ROUND_1[0], "2019-12-31")
        return str(before[-WARMUP_SESSIONS].date()), SCORED_FROM[2], ROUND_2[1]
    raise LeagueError("league 1 has rounds 1 and 2; the final is opened separately, after an audit")


def run_scored(strategy, twin_kind: str, panel: MinutePanel, scored_from: str, costs: IntradayCostModel,
               n_twins: int = 500, seed: int = 3, check_leak: bool = True) -> dict:
    """run_entry for a stretch whose first sessions are history only.

    The rule sees the whole panel. Returns, costs, the double-cost run and the twins use the
    scored sessions alone, so day-shuffle and time-shift twins are drawn inside them. A custom
    twin is drawn by the rule's own null on the whole panel (so the rule keeps its history) and
    then cut to the scored sessions. The look-ahead test runs on the whole panel."""
    a = int(np.searchsorted(panel.days, pd.Timestamp(scored_from)))
    if a >= len(panel.days):
        raise LeagueError(f"no sessions from {scored_from} in the panel")
    view = panel.for_rules()
    W = strategy.weights(view)[a:]
    scored = panel.slice_days(a, len(panel.days))
    res = run_intraday(W, scored, costs)
    null = None
    if twin_kind == "custom":
        def null(_scored_view, rng):
            return strategy.null_weights(view, rng)[a:]
    out = {"metrics": summarize(res), "daily": res.daily_excess,
           "mean_at_double_cost": float(run_intraday(W, scored, costs.scaled(2.0)).daily_excess.mean() * TRADING_DAYS),
           "twins": twin_test(W, scored, costs, twin_kind, n=n_twins, seed=seed, null_weights=null),
           "history_sessions": a, "scored_sessions": int(len(scored.days))}
    if check_leak:
        out["leak"] = leak.check(strategy, panel)
    return out


def _clean(x):
    """JSON-safe: numpy scalars to Python, NaN and infinities to None."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return float(x) if math.isfinite(float(x)) else None
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, (pd.Timestamp,)):
        return str(x.date())
    return x


def _sr_daily(x) -> float:
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / sd) if sd > 0 else 0.0


def _row(run: dict, e: dict) -> dict:
    """One line of the league table, with everything needed to judge it later."""
    m, tw, lk = e["metrics"], e["twins"], e.get("leak") or {}
    return {"id": run["id"], "draft": run["draft"], "kind": run["kind"], "label": run["label"], "title": run["title"],
            **{k: m.get(k) for k in RESULT_KEYS}, "sr_daily": _sr_daily(e["daily"]),
            "mean_at_double_cost": e["mean_at_double_cost"], "twin_kind": tw.get("kind"),
            "twin_applicable": tw.get("applicable"), "twin_p": tw.get("p_value"),
            "twin_mean_annual": tw.get("twin_mean_annual"), "twin_p95_annual": tw.get("twin_p95_annual"),
            "look_ahead_ok": lk.get("ok"),
            "look_ahead": {k: lk.get(k) for k in ("points_tested", "change_points_total", "change_points_tested")},
            "look_ahead_failures": list(lk.get("failures") or [])[:5]}


def failed_conditions(row: dict, number: int) -> list[str]:
    """Round 1: look-ahead, profit after costs, profit at double cost, twins. Round 2: look-ahead,
    profit after costs, twins (see APPROVED.md)."""
    failed = []
    if row.get("look_ahead_ok") is not True:
        failed.append("look-ahead test")
    if not (row.get("mean_excess_annual") or 0.0) > 0:
        failed.append("made money after costs")
    if number == 1 and not (row.get("mean_at_double_cost") or 0.0) > 0:
        failed.append("made money at double cost")
    if not (row.get("twin_applicable") and row.get("twin_p") is not None and row["twin_p"] <= TWIN_P):
        failed.append("beat its coin-flip twins")
    return failed


def _recorded(con, hyp_id: str, kind: str, label: str) -> bool:
    return con.execute("SELECT 1 FROM trials WHERE hyp_id=? AND kind=? AND label=?",
                       (hyp_id, kind, label)).fetchone() is not None


def run_round(number: int, n_twins: int = 500, n_boot: int = 2000, verbose: bool = True, league: int = 1) -> dict:
    """Run round 1 or 2 of a league on real prices; write research/reports/league-<L>/round<N>.*

    Refuses unless the owner's approval, every draft and the research code are committed. Each
    finished run is saved at once and recorded as a trial, so an interrupted round picks up where
    it stopped without running or counting anything twice."""
    if league not in LEAGUES:
        raise LeagueError(f"no league {league}")
    cfg = LEAGUES[league]
    REPORT_DIR, approval = cfg["reports"], cfg["drafts"] / "APPROVED.md"
    drafts = read_drafts(cfg["drafts"], cfg["pattern"], cfg["only_intraday"])
    code_sha = approved_code(drafts, approval)
    start, scored_from, end = round_window(number)
    runs = slate(drafts)
    if number == 2:
        first = REPORT_DIR / "round1.json"
        if not first.exists():
            raise LeagueError("round 2 needs round 1's report")
        r1 = json.loads(first.read_text())
        runs = [r for r in runs if r["kind"] == "baseline" and r["id"] in set(r1["finalists"])]
    if not runs:
        raise LeagueError(f"round {number} has no entrants")
    costs = IntradayCostModel.measured()
    parts = REPORT_DIR / f"round{number}_runs"
    parts.mkdir(parents=True, exist_ok=True)
    con = ledger.connect()
    strategies = {r["id"]: rules.make(r["strategy"], r["params"]) for r in runs}
    order = sorted(runs, key=lambda r: (tuple(strategies[r["id"]].symbols), r["id"]))   # each panel built once
    rows, daily = {}, {}
    for i, run in enumerate(order, 1):
        strategy, part = strategies[run["id"]], parts / f"{run['id']}.json"
        if part.exists():
            saved = json.loads(part.read_text())
            if (saved["card_sha"], saved["code_sha"]) != (run["card_sha"], code_sha):
                raise LeagueError(f"{run['id']}: saved under another draft or code version; empty {parts.name} first")
        else:
            t0 = time.time()
            panel = panel_for(strategy.symbols, start, end)
            e = run_scored(strategy, run["null"], panel, scored_from, costs, n_twins=n_twins)
            saved = _clean({**_row(run, e), "params": strategy.params, "symbols": list(strategy.symbols),
                            "card_sha": run["card_sha"], "code_sha": code_sha,
                            "data_fingerprint": minute_fingerprint(strategy.symbols, start, end),
                            "history_sessions": e["history_sessions"], "scored_sessions": e["scored_sessions"],
                            "seconds": round(time.time() - t0, 1),
                            "daily": [[str(pd.Timestamp(d).date()), float(v)] for d, v in e["daily"].items()]})
            tmp = part.with_suffix(".tmp")
            tmp.write_text(json.dumps(saved))
            tmp.replace(part)
        kind = f"league{league}_r{number}_{run['kind']}"
        if not _recorded(con, run["draft"], kind, run["label"]):
            ledger.upsert_hypothesis(con, run["draft"], run["title"], run["family"], run["card_path"], status=f"LEAGUE_{league}")
            ledger.record_trial(
                con, hyp_id=run["draft"], family=run["family"], kind=kind, label=run["label"], strategy=run["strategy"],
                params=saved["params"], data_until=end, data_fingerprint=saved["data_fingerprint"], code_sha=code_sha,
                card_sha=run["card_sha"],
                metrics={k: saved.get(k) for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades",
                                                   "trades_per_day", "cost_annual", "mean_at_double_cost", "twin_p",
                                                   "look_ahead_ok", "first", "last")})
        rows[run["id"]] = saved
        daily[run["id"]] = pd.Series({pd.Timestamp(d): v for d, v in saved["daily"]}, dtype=float)
        if verbose:
            print(f"  [{i}/{len(order)}] {run['id']:7s} after costs {_pct(saved['mean_excess_annual'])} a year, "
                  f"{saved['trades']} trades, twin p {saved['twin_p']}, look-ahead {'ok' if saved['look_ahead_ok'] else 'FAILED'} "
                  f"({saved.get('seconds', 0)} s)", flush=True)

    ids = [r["id"] for r in runs]
    D = pd.DataFrame(daily).sort_index()[ids]
    D.to_csv(REPORT_DIR / f"round{number}_daily.csv", float_format="%.10g")
    for r in runs:
        rows[r["id"]]["failed"] = failed_conditions(rows[r["id"]], number)
    report = {"league": league, "round": number, "stage": f"league {league} round {number}", "paper_trading": True,
              "run_at": ledger.now(), "code_sha": code_sha, "approval": str(approval.relative_to(config.ROOT)),
              "history_from": start, "scored_from": str(D.index[0].date()), "scored_to": str(D.index[-1].date()),
              "scored_sessions": int(len(D)), "costs": "IntradayCostModel.measured() and the same doubled",
              "n_twins": n_twins, "n_boot": n_boot, "runs": len(runs),
              "field": _clean(field_tests(D, n_boot=n_boot))}
    base_ids = [r["id"] for r in runs if r["kind"] == "baseline"]
    if number == 1:
        report["field_baselines_only"] = _clean(field_tests(D[base_ids], n_boot=n_boot))
        report["finalists"] = [i for i in base_ids if not rows[i]["failed"]]
        verdicts = {i: ("FINALIST" if i in report["finalists"] else "REJECTED") for i in base_ids}
    else:
        r1_rows = r1["rows"]
        report["round1_spa_p"] = r1["field"]["spa"]["p_consistent"]
        for i in base_ids:
            rows[i]["trades_rounds_1_and_2"] = int(r1_rows[i]["trades"]) + int(rows[i]["trades"])
            rows[i]["meets_history_rule"] = rows[i]["trades_rounds_1_and_2"] >= MIN_TRADES
        report["held_up"] = [i for i in base_ids if not rows[i]["failed"]]
        report["held_up_and_history_rule"] = [i for i in report["held_up"] if rows[i]["meets_history_rule"]]
        report["champion_possible"] = bool(report["round1_spa_p"] is not None and report["round1_spa_p"] <= SPA_P
                                           and report["held_up_and_history_rule"])
        verdicts = {i: ("HELD_UP" if i in report["held_up_and_history_rule"] else "REJECTED") for i in base_ids}
    for i, verdict in verdicts.items():
        reason = f"league {league} round {number}: " + ("passed" if verdict != "REJECTED" else
                                                 "failed " + (", ".join(rows[i]["failed"]) or "the history rule"))
        if ledger.get_status(con, i) != verdict:
            ledger.set_status(con, i, verdict, reason)
    report["rows"] = {i: {k: v for k, v in rows[i].items() if k != "daily"} for i in ids}
    (REPORT_DIR / f"round{number}.json").write_text(json.dumps(_clean(report), indent=1))
    (REPORT_DIR / f"round{number}.md").write_text(round_markdown(report))
    return report


def _pct(x, digits: int = 2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{100 * x:+.{digits}f}%"


def _p(x) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.3f}"


def round_markdown(report: dict) -> str:
    """The plain-language report of a round."""
    n, rows, f = report["round"], report["rows"], report["field"]
    base = sorted((r for r in rows.values() if r["kind"] == "baseline"),
                  key=lambda r: -(r["mean_excess_annual"] if r["mean_excess_annual"] is not None else -9))
    nbrs = [r for r in rows.values() if r["kind"] == "neighbour"]
    out = [f"# League {report.get('league', 1)}, round {n}: {report['scored_from']} to {report['scored_to']}", "",
           "Paper trading: pretend money, real past prices. Run under the owner's approval in "
           f"`{report['approval']}` (code {report['code_sha']}).", "",
           f"{report['runs']} run{'s' if report['runs'] != 1 else ''}, each scored on the same {report['scored_sessions']} sessions; rules were handed the "
           f"history from {report['history_from']}. Costs are the measured bid-ask spreads plus 0.35 bp a side, and "
           f"every run is repeated at double cost. {report['n_twins']} coin-flip twins a run.", ""]
    if n == 1:
        fin = report["finalists"]
        out += ["## Result", "",
                (f"**Finalists: {', '.join(fin)}.**" if fin else "**No rule met all four conditions. Nothing goes to round 2.**"),
                "", "A finalist must pass the look-ahead test, make money after costs, still make money at double cost, "
                "and beat its own coin-flip twins (p at most 0.05).", ""]
    else:
        out += ["## Result", "",
                f"Held up in round 2: {', '.join(report['held_up']) or 'none'}. Of those, meeting the history rule "
                f"(at least {MIN_TRADES} trades over rounds 1 and 2): {', '.join(report['held_up_and_history_rule']) or 'none'}. "
                f"Round 1's field-wide SPA p-value was {_p(report['round1_spa_p'])}. A champion is "
                + ("possible (an audit comes before the final)." if report["champion_possible"] else "not named.") + "", ""]
    if f["entrants"] > 1:
        out += ["## The field-wide luck test", "",
                f"- Best Sharpe ratio in the field: {f['best_sharpe']:.2f}. The best of {f['entrants']} rules with no edge "
                f"would show about {f['luck_sharpe']:.2f} over {f['years']} years by luck alone.",
                f"- Hansen's SPA test, p = {_p(f['spa']['p_consistent'])} (deciding; at most {SPA_P} passes). "
                f"White's Reality Check, p = {_p(f['reality_check']['p_value'])}."]
    else:
        out += ["## The field-wide luck test", "",
                f"- One entrant, so there is no field to test here; round 1's test decides. For the record, its own "
                f"bootstrap p-value against zero is {_p(f['spa']['p_consistent'])}."]
    if report.get("field_baselines_only"):
        g = report["field_baselines_only"]
        out.append(f"- The {g['entrants']} baselines alone: SPA p = {_p(g['spa']['p_consistent'])}, Reality Check p = "
                   f"{_p(g['reality_check']['p_value'])}.")
    if report.get("field_leagues_1_and_2"):
        c = report["field_leagues_1_and_2"]
        out.append(f"- All {c['entrants']} intraday round-1 runs of leagues 1 and 2 together: best Sharpe {c['best_sharpe']:.2f} "
                   f"against about {c['luck_sharpe']:.2f} for the best of that many no-edge rules; SPA p = "
                   f"{_p(c['spa']['p_consistent'])}, Reality Check p = {_p(c['reality_check']['p_value'])} (reported, not deciding).")
    out += ["", "## Baselines, best after costs first", "",
            "| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for r in base:
        verdict = "passes" if not r["failed"] else "fails: " + ", ".join(r["failed"])
        out.append(f"| {r['id']} {r['title']} | {r['trades_per_day']:.2f} | {_pct(r['gross_mean_excess_annual'])} | "
                   f"{_pct(r['cost_annual'])} | {_pct(r['mean_excess_annual'])} | {_pct(r['mean_at_double_cost'])} | "
                   f"{r['sharpe']:.2f} | {_p(r['twin_p'])} | "
                   f"{'ok' if r['look_ahead_ok'] else 'FAILED'} | {verdict} |")
    if nbrs:
        out += ["", "## Neighbouring settings (counted as trials; cannot go through on their own)", "",
                "| Run | Setting | Trades a day | After costs | At double cost | Sharpe | Twin p | Look-ahead |",
                "|---|---|---|---|---|---|---|---|"]
        for r in sorted(nbrs, key=lambda r: r["id"]):
            out.append(f"| {r['id']} | {r['label']} | {r['trades_per_day']:.2f} | {_pct(r['mean_excess_annual'])} | "
                       f"{_pct(r['mean_at_double_cost'])} | {r['sharpe']:.2f} | "
                       f"{_p(r['twin_p'])} | {'ok' if r['look_ahead_ok'] else 'FAILED'} |")
    years = sorted({y for r in base for y in (r.get("by_year") or {})})
    if years:
        out += ["", "## Baselines after costs, by year", "", "| Rule | " + " | ".join(years) + " |",
                "|---|" + "---|" * len(years)]
        for r in sorted(base, key=lambda r: r["id"]):
            by = r.get("by_year") or {}
            out.append(f"| {r['id']} | " + " | ".join(_pct(by.get(y)) for y in years) + " |")
    out += ["", "Trades over the scored sessions count toward the history rule (at least "
            f"{MIN_TRADES} over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.", ""]
    return "\n".join(out)
