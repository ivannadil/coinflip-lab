"""League 4: rules that pick among the monthly top 200 S&P 500 stocks (research/drafts/league-4/APPROVED.md).

The machinery of leagues 1 to 3, on the stock engine (research/CONVENTIONS-STOCKS.md):
- round 1 scores 2016-04-01 to 2019-12-31 with history from 2016-01-04; a finalist passes the look-ahead test,
  makes money after costs, still makes money at double cost, and beats its stock-swap twins (p at most 0.05);
- round 2 scores 2020-2021, with history from 2016-01-04 (stock rules may look back a year); finalists and the
  owner's "second tries" (one per family, written after round 1, judged here first) run; a rule holds up if it
  passes the look-ahead test, makes money after costs and beats its twins, with at least 300 trades over the
  rounds it was scored in;
- a champion is possible only if the field-wide luck test passes: round 1's SPA p at most 0.05 for a round-1
  finalist, round 2's SPA p over round 2's entrants for a second try. The held-back final (2022 on) is opened
  separately, after an audit.
Every run is recorded as a trial before its result is used. Paper trading only.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .. import cal, config
from ..config import TRADING_DAYS
from ..data import stocks as stockdata
from . import cards, ledger
from .league import (LeagueError, MIN_TRADES, SPA_P, TWIN_P, _clean, _pct, _recorded, _sr_daily, approved_code,
                     field_tests, round_markdown, slate)

DRAFTS = config.RESEARCH / "drafts" / "league-4"
REPORTS = config.RESEARCH / "reports" / "league-4"
PATTERN = "D[0-9][0-9]-*.md"
CORRECTIONS = stockdata.REF / "action_corrections.csv"
HISTORY_FROM = "2016-01-04"
SCORED = {1: ("2016-04-01", "2019-12-31"), 2: ("2020-01-01", "2021-12-31")}
TWIN_KINDS = ("stock_swap", "custom")
DRAFT_FIELDS = ("id", "title", "family", "status", "engine", "strategy", "params", "null")
RESULT_KEYS = ("first", "last", "sessions", "mean_excess_annual", "gross_mean_excess_annual", "cost_annual",
               "vol_annual", "sharpe", "t_hac", "max_drawdown", "trades", "trades_per_day", "win_rate", "avg_win",
               "avg_loss", "expectancy_per_trade", "avg_segments_held", "avg_nights_held", "exposure", "by_year",
               "distinct_keys_traded", "share_of_pnl_top5_keys", "beta_spy", "alpha_annual", "alpha_t")


def read_drafts(folder=DRAFTS, pattern: str = PATTERN) -> list[dict]:
    """League 4's drafts in id order. AWAITING_DATA drafts are left out; every other draft must be complete."""
    out = []
    for path in sorted(folder.glob(pattern)):
        text = path.read_text()
        if not text.startswith("---"):
            raise LeagueError(f"{path.name}: missing YAML header")
        meta = yaml.safe_load(text.split("---", 2)[1])
        if meta.get("status") == "AWAITING_DATA":
            continue
        missing = [k for k in DRAFT_FIELDS if k not in meta]
        if missing:
            raise LeagueError(f"{path.name}: missing fields {missing}")
        if meta["engine"] != "stocks":
            raise LeagueError(f"{path.name}: engine is {meta['engine']!r}, not 'stocks'")
        if meta["null"] not in TWIN_KINDS:
            raise LeagueError(f"{path.name}: unknown coin-flip twin {meta['null']!r}; known: {list(TWIN_KINDS)}")
        if len(meta.get("neighbors") or []) > 4:
            raise LeagueError(f"{path.name}: at most four neighbours")
        out.append({"path": path, "meta": meta, "sha": hashlib.sha256(path.read_bytes()).hexdigest()[:12]})
    ids = [d["meta"]["id"] for d in out]
    if len(set(ids)) != len(ids):
        raise LeagueError(f"two drafts share an id: {ids}")
    return out


def data_fingerprint(keys, first_day: str, last_day: str, spreads: Path | None = None,
                     auction: Path | None = None) -> str:
    """Short hash of every file a run read: 15-minute bars by key and year, daily and adjusted-all files, the top
    200 table, the corrections table, the measured spreads and the measured opening-auction costs."""
    m15 = json.loads(stockdata.MANIFEST15.read_text()) if stockdata.MANIFEST15.exists() else {}
    daily = stockdata._manifest()
    allm = json.loads(stockdata.ALL_MANIFEST.read_text()) if stockdata.ALL_MANIFEST.exists() else {}
    years = range(pd.Timestamp(first_day).year, pd.Timestamp(last_day).year + 1)
    parts = [f"{k}/{y}:{m15.get(f'{k}/{y}', {}).get('sha256', '-')}" for k in sorted(keys) for y in years]
    parts += [f"d/{k}:{daily.get(f'daily/{k}', {}).get('sha256', '-')}:{allm.get(k, {}).get('sha256', '-')}" for k in sorted(keys)]
    parts.append("top:" + hashlib.sha256(stockdata.TOP_FILE.read_bytes()).hexdigest())
    # corporate-action corrections; measured spreads; measured opening-auction costs (version 1.3)
    for extra in (CORRECTIONS, spreads or stockdata.SPREAD_SUMMARY, auction or stockdata.AUCTION_SUMMARY):
        parts.append(f"{extra.name}:" + (hashlib.sha256(extra.read_bytes()).hexdigest() if extra.exists() else "-"))
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def _corrections_committed() -> None:
    """The corrections table changes returns, so a run refuses an uncommitted or edited table."""
    if not cards.is_committed(CORRECTIONS) or cards._git("status", "--porcelain", "--", str(CORRECTIONS.relative_to(config.ROOT))):
        raise LeagueError(f"{CORRECTIONS.name} has uncommitted changes: commit it before a run")


def run_scored(strategy, twin_kind: str, panel, scored_from: str, costs, n_twins: int = 500, seed: int = 3,
               check_leak: bool = True) -> dict:
    """One entrant on one stretch: the rule sees the whole panel; returns, costs, the double-cost run and the twins
    use the scored sessions alone. The look-ahead test runs on the whole panel."""
    from ..stocks import leak
    from ..stocks.engine import run
    from ..stocks.metrics import summarize
    from ..stocks.twins import twin_test
    a = int(np.searchsorted(panel.days, pd.Timestamp(scored_from)))
    if a >= len(panel.days):
        raise LeagueError(f"no sessions from {scored_from} in the panel")
    W, N = strategy.weights(panel.for_rules())
    scored = panel.slice_days(a, len(panel.days))
    Ws, Ns = W[a:], N[a:]
    res = run(Ws, Ns, scored, costs)
    kwargs = {}
    if twin_kind == "custom":
        view = panel.for_rules()

        def null(_scored_view, rng):
            w, n = strategy.null_weights(view, rng)
            return w[a:], n[a:]
        kwargs["null_weights"] = null
    out = {"metrics": summarize(res), "daily": res.daily_excess,
           "mean_at_double_cost": float(run(Ws, Ns, scored, costs.scaled(2.0)).daily_excess.mean() * TRADING_DAYS),
           "twins": twin_test(Ws, Ns, scored, costs, n=n_twins, seed=seed, **kwargs),
           "history_sessions": a, "scored_sessions": int(len(scored.days))}
    if check_leak:
        out["leak"] = leak.check(strategy, panel)
    return out


def _row(run: dict, e: dict) -> dict:
    m, tw, lk = e["metrics"], e["twins"], e.get("leak") or {}
    return {"id": run["id"], "draft": run["draft"], "kind": run["kind"], "label": run["label"], "title": run["title"],
            **{k: m.get(k) for k in RESULT_KEYS}, "sr_daily": _sr_daily(e["daily"]),
            "mean_at_double_cost": e["mean_at_double_cost"], "twin_kind": tw.get("kind"),
            "twin_applicable": tw.get("applicable"), "twin_p": tw.get("p_value"),
            "twin_mean_annual": tw.get("twin_mean_annual"), "twin_p95_annual": tw.get("twin_p95_annual"),
            "twin_dropped_trades": tw.get("dropped_trades"),
            "twin_p_unmatched": (tw.get("unmatched") or {}).get("p_value"),        # reported, never deciding
            "look_ahead_ok": lk.get("ok"),
            "look_ahead": {k: lk.get(k) for k in ("points_tested", "change_points_total", "change_points_tested")},
            "look_ahead_failures": list(lk.get("failures") or [])[:5],
            # round_markdown (shared with leagues 1-3) reads avg_minutes_held; the stock engine holds by segments
            "avg_minutes_held": m.get("avg_segments_held")}


def failed_conditions(row: dict, number: int) -> list[str]:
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


def run_round(number: int, n_twins: int = 500, n_boot: int = 2000, verbose: bool = True) -> dict:
    """Run round 1 or 2 of league 4 on real prices; write research/reports/league-4/round<N>.*"""
    from ..stocks import rules as stock_rules
    from ..stocks.costs import StockCostModel
    from ..stocks.panel import build_stock_panel
    if number not in SCORED:
        raise LeagueError("league 4 has rounds 1 and 2; the final is opened separately, after an audit")
    drafts = read_drafts()
    approval = DRAFTS / "APPROVED.md"
    code_sha = approved_code(drafts, approval)
    _corrections_committed()
    scored_from, end = SCORED[number]
    runs = slate([d for d in drafts if not d["meta"].get("second_try")])
    if number == 2:
        first = REPORTS / "round1.json"
        if not first.exists():
            raise LeagueError("round 2 needs round 1's report")
        r1 = json.loads(first.read_text())
        runs = [r for r in runs if r["kind"] == "baseline" and r["id"] in set(r1["finalists"])]
        second = [d for d in drafts if d["meta"].get("second_try")]
        runs += [r for r in slate(second) if r["kind"] == "baseline"]
    if not runs:
        raise LeagueError(f"round {number} has no entrants")
    REPORTS.mkdir(parents=True, exist_ok=True)
    parts = REPORTS / f"round{number}_runs"
    parts.mkdir(parents=True, exist_ok=True)
    # the spread table can grow while a round runs (sampling of later years); every run of the round uses one snapshot
    snapshot = parts / "half_spread_bps_stocks.snapshot.json"
    if not snapshot.exists():
        snapshot.write_bytes(stockdata.SPREAD_SUMMARY.read_bytes())
    # the opening-auction costs (version 1.3) the same way; without the file when the round began, a marker keeps the
    # whole round on version 1.2's charge at the open
    auction_snapshot = parts / "open_auction_bps_stocks.snapshot.json"
    if number >= 2 and not auction_snapshot.exists():
        # from round 2 on, conventions 1.3 apply: refuse to start without a measured table for the round's years
        if not stockdata.AUCTION_SUMMARY.exists():
            raise LeagueError("round 2 needs the measured opening-auction costs (conventions 1.3): "
                              "qlab.data.stocks.summarise_open_auction has not written them yet")
        body = json.loads(stockdata.AUCTION_SUMMARY.read_text()).get("keys", {})
        years = {str(y) for y in range(pd.Timestamp(scored_from).year, pd.Timestamp(end).year + 1)}
        covered = sum(1 for v in body.values() if years & {str(y) for y in (v.get("auction") or {})})
        if covered < 150:
            raise LeagueError(f"the opening-auction table covers only {covered} keys in {sorted(years)}; "
                              "wait for the sample to finish")
    if not auction_snapshot.exists():
        if stockdata.AUCTION_SUMMARY.exists():
            auction_snapshot.write_bytes(stockdata.AUCTION_SUMMARY.read_bytes())
        else:
            auction_snapshot.write_text(json.dumps({"absent": True, "note": "no opening-auction table when the round "
                                                    "began: orders at the open pay version 1.2's quoted half-spread"}))
    costs = StockCostModel.measured(snapshot, auction_snapshot)
    con = ledger.connect()
    strategies = {r["id"]: stock_rules.make(r["strategy"], r["params"]) for r in runs}
    panels: dict[int, object] = {}
    rows, daily = {}, {}
    for i, run in enumerate(sorted(runs, key=lambda r: (strategies[r["id"]].bar_minutes, r["id"])), 1):
        strategy, part = strategies[run["id"]], parts / f"{run['id']}.json"
        if part.exists():
            saved = json.loads(part.read_text())
            if (saved["card_sha"], saved["code_sha"]) != (run["card_sha"], code_sha):
                raise LeagueError(f"{run['id']}: saved under another draft or code version; empty {parts.name} first")
        else:
            t0 = time.time()
            bm = strategy.bar_minutes
            if bm not in panels:
                panels.clear()                       # one panel in memory at a time
                panels[bm] = build_stock_panel(scored_from, end, bar_minutes=bm, history_from=HISTORY_FROM)
            panel = panels[bm]
            e = run_scored(strategy, run["null"], panel, scored_from, costs, n_twins=n_twins)
            saved = _clean({**_row(run, e), "params": strategy.params, "bar_minutes": bm,
                            "card_sha": run["card_sha"], "code_sha": code_sha,
                            "data_fingerprint": data_fingerprint(panel.keys, HISTORY_FROM, end, snapshot,
                                                                 auction_snapshot),
                            "open_cost_rule": costs.open_rule,
                            "history_sessions": e["history_sessions"], "scored_sessions": e["scored_sessions"],
                            "seconds": round(time.time() - t0, 1),
                            "daily": [[str(pd.Timestamp(d).date()), float(v)] for d, v in e["daily"].items()]})
            tmp = part.with_suffix(".tmp")
            tmp.write_text(json.dumps(saved))
            tmp.replace(part)
        kind = f"league4_r{number}_{run['kind']}"
        if not _recorded(con, run["draft"], kind, run["label"]):
            ledger.upsert_hypothesis(con, run["draft"], run["title"], run["family"], run["card_path"], status="LEAGUE_4")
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
            print(f"  [{i}/{len(runs)}] {run['id']:7s} after costs {_pct(saved['mean_excess_annual'])} a year, "
                  f"{saved['trades']} trades, twin p {saved['twin_p']}, look-ahead "
                  f"{'ok' if saved['look_ahead_ok'] else 'FAILED'} ({saved.get('seconds', 0)} s)", flush=True)

    ids = [r["id"] for r in runs]
    D = pd.DataFrame(daily).sort_index()[ids]
    D.to_csv(REPORTS / f"round{number}_daily.csv", float_format="%.10g")
    for r in runs:
        rows[r["id"]]["failed"] = failed_conditions(rows[r["id"]], number)
    report = {"league": 4, "round": number, "stage": f"league 4 round {number}", "paper_trading": True,
              "run_at": ledger.now(), "code_sha": code_sha, "approval": str(approval.relative_to(config.ROOT)),
              "history_from": HISTORY_FROM, "scored_from": str(D.index[0].date()), "scored_to": str(D.index[-1].date()),
              "scored_sessions": int(len(D)), "costs": "StockCostModel.measured() and the same doubled",
              "n_twins": n_twins, "n_boot": n_boot, "runs": len(runs), "field": _clean(field_tests(D, n_boot=n_boot))}
    base_ids = [r["id"] for r in runs if r["kind"] == "baseline"]
    if number == 1:
        report["field_baselines_only"] = _clean(field_tests(D[base_ids], n_boot=n_boot))
        report["finalists"] = [i for i in base_ids if not rows[i]["failed"]]
        verdicts = {i: ("FINALIST" if i in report["finalists"] else "REJECTED") for i in base_ids}
    else:
        r1_rows = r1["rows"]
        report["round1_spa_p"] = r1["field"]["spa"]["p_consistent"]
        report["round2_spa_p"] = report["field"]["spa"]["p_consistent"]
        tries = {d["meta"]["id"] for d in drafts if d["meta"].get("second_try")}
        for i in base_ids:
            before = int(r1_rows[i]["trades"]) if i in r1_rows and i not in tries else 0
            rows[i]["second_try"] = i in tries
            rows[i]["trades_scored"] = before + int(rows[i]["trades"])
            rows[i]["meets_history_rule"] = rows[i]["trades_scored"] >= MIN_TRADES
            # round_markdown (shared) reads this name
            rows[i]["trades_rounds_1_and_2"] = rows[i]["trades_scored"]
        report["held_up"] = [i for i in base_ids if not rows[i]["failed"]]
        report["held_up_and_history_rule"] = [i for i in report["held_up"] if rows[i]["meets_history_rule"]]
        luck_ok = {i: ((report["round2_spa_p"] if rows[i]["second_try"] else report["round1_spa_p"]) or 1.0) <= SPA_P
                   for i in base_ids}
        report["champion_possible"] = bool([i for i in report["held_up_and_history_rule"] if luck_ok[i]])
        verdicts = {i: ("HELD_UP" if i in report["held_up_and_history_rule"] else "REJECTED") for i in base_ids}
    for i, verdict in verdicts.items():
        reason = f"league 4 round {number}: " + ("passed" if verdict != "REJECTED" else
                                                 "failed " + (", ".join(rows[i]["failed"]) or "the history rule"))
        if ledger.get_status(con, i) != verdict:
            ledger.set_status(con, i, verdict, reason)
    report["rows"] = {i: {k: v for k, v in rows[i].items() if k != "daily"} for i in ids}
    (REPORTS / f"round{number}.json").write_text(json.dumps(_clean(report), indent=1))
    (REPORTS / f"round{number}.md").write_text(round_markdown(report).replace(
        "Costs are the measured bid-ask spreads plus 0.35 bp a side",
        "Costs are the stocks' sampled bid-ask spreads plus 0.35 bp a side"))
    return report
