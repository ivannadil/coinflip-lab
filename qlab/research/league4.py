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
from .league import (LeagueError, MIN_TRADES, SPA_P, TWIN_P, _clean, _p, _pct, _recorded, _sr_daily, approved_code,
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


def data_fingerprint(keys, first_day: str, last_day: str, spreads: Path | None = None, funds=None) -> str:
    """Short hash of every file a run read: 15-minute bars by key and year, daily and adjusted-all files, the top
    200 table, the corrections table and the measured spreads."""
    m15 = json.loads(stockdata.MANIFEST15.read_text()) if stockdata.MANIFEST15.exists() else {}
    daily = stockdata._manifest()
    allm = json.loads(stockdata.ALL_MANIFEST.read_text()) if stockdata.ALL_MANIFEST.exists() else {}
    years = range(pd.Timestamp(first_day).year, pd.Timestamp(last_day).year + 1)
    parts = [f"{k}/{y}:{m15.get(f'{k}/{y}', {}).get('sha256', '-')}" for k in sorted(keys) for y in years]
    parts += [f"d/{k}:{daily.get(f'daily/{k}', {}).get('sha256', '-')}:{allm.get(k, {}).get('sha256', '-')}" for k in sorted(keys)]
    parts.append("top:" + hashlib.sha256(stockdata.TOP_FILE.read_bytes()).hexdigest())
    for extra in (CORRECTIONS, spreads or stockdata.SPREAD_SUMMARY):   # corporate-action corrections; measured spreads
        parts.append(f"{extra.name}:" + (hashlib.sha256(extra.read_bytes()).hexdigest() if extra.exists() else "-"))
    if funds:
        from .league import minute_fingerprint
        parts.append("funds:" + minute_fingerprint(sorted(funds), first_day, last_day))
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def _corrections_committed() -> None:
    """The corrections table changes returns, so a run refuses an uncommitted or edited table."""
    if not cards.is_committed(CORRECTIONS) or cards._git("status", "--porcelain", "--", str(CORRECTIONS.relative_to(config.ROOT))):
        raise LeagueError(f"{CORRECTIONS.name} has uncommitted changes: commit it before a run")


def start_flat(W, N, panel, a: int):
    """Positions open when the scored stretch begins (bought in the history before it) are left out of the stretch
    until they would have been sold, so every round starts flat (APPROVED.md, the panel-bug section, item 3).
    Returns W, N and the number of keys dropped."""
    from ..stocks.engine import from_slots, make_grid, to_slots
    if a <= 0:
        return W, N, 0
    g = make_grid(panel)
    T = to_slots(W, N, g)
    s0 = int(g.day_start[a])                     # the night before the first scored session (history's last decision)
    carried = np.flatnonzero(T[s0] > 0)
    for k in carried:
        s = s0 + 1                               # the scored stretch's own slots: bar 0 of its first session onward
        while s <= g.S and T[s, k] > 0:
            T[s, k] = 0.0
            s += 1
    W2, N2 = from_slots(T, g)
    return W2, N2, int(len(carried))


def run_scored(strategy, twin_kind: str, panel, scored_from: str, costs, n_twins: int = 500, seed: int = 3,
               check_leak: bool = True, twin_vol_history: bool = True) -> dict:
    """One entrant on one stretch: the rule sees the whole panel; returns, costs, the double-cost run and the twins
    use the scored sessions alone. The look-ahead test runs on the whole panel.

    twin_vol_history (conventions 1.7, from 2026-11-30): the twins' volatility quintiles are measured on the whole
    panel and then cut to the scored sessions, so the first sessions of a stretch are matched like the rest. League
    4's rounds and final (conventions 1.6 and before) measured them on the scored slice alone, which left about its
    first 40 sessions unmatched: a small bias in the rules' favour, recorded in research/bank (B008); pass False to
    reproduce them."""
    from ..stocks import leak
    from ..stocks.engine import run
    from ..stocks.metrics import summarize
    from ..stocks.twins import twin_test
    a = int(np.searchsorted(panel.days, pd.Timestamp(scored_from)))
    if a >= len(panel.days):
        raise LeagueError(f"no sessions from {scored_from} in the panel")
    W, N = strategy.weights(panel.for_rules())
    W, N, dropped = start_flat(W, N, panel, a)
    scored = panel.slice_days(a, len(panel.days))
    Ws, Ns = W[a:], N[a:]
    res = run(Ws, Ns, scored, costs)
    kwargs = {}
    if twin_kind == "custom":
        view = panel.for_rules()

        def null(_scored_view, rng):
            w, n = strategy.null_weights(view, rng)
            w, n, _ = start_flat(w, n, panel, a)
            return w[a:], n[a:]
        kwargs["null_weights"] = null
    if twin_vol_history and twin_kind != "custom":
        from ..stocks.twins import vol_quintiles
        kwargs["quintiles"] = vol_quintiles(panel)[a:]
    out = {"metrics": summarize(res), "daily": res.daily_excess,
           "mean_at_double_cost": float(run(Ws, Ns, scored, costs.scaled(2.0)).daily_excess.mean() * TRADING_DAYS),
           "twins": twin_test(Ws, Ns, scored, costs, n=n_twins, seed=seed, **kwargs),
           "history_sessions": a, "scored_sessions": int(len(scored.days)), "dropped_at_start": dropped,
           "result": res}                    # the scored stretch's StockResult (the stock runner slices its halves)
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
    # round 1 ran under conventions 1.2 (orders at the open paid the quoted 09:31 half-spread); from round 2 on,
    # version 1.4: the open pays what the closing auction pays
    costs = StockCostModel.measured(snapshot, open_rule="quoted_open" if number == 1 else "rest_like_close")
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
            # conventions 1.6, as published: the twins' quintiles from the scored slice (1.7's fix, B008, is for
            # new leagues; league 4's rounds and its once-only final are never re-scored with it)
            e = run_scored(strategy, run["null"], panel, scored_from, costs, n_twins=n_twins,
                           twin_vol_history=False)
            saved = _clean({**_row(run, e), "params": strategy.params, "bar_minutes": bm,
                            "card_sha": run["card_sha"], "code_sha": code_sha,
                            "data_fingerprint": data_fingerprint(panel.keys, HISTORY_FROM, end, snapshot,
                                                                 funds=list(panel.ref)),
                            "open_cost_rule": costs.open_rule,
                            "history_sessions": e["history_sessions"], "scored_sessions": e["scored_sessions"],
                            "dropped_at_start": e.get("dropped_at_start", 0),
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
              "scored_sessions": int(len(D)), "costs": f"StockCostModel.measured(open_rule={costs.open_rule!r}) and the same doubled",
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


# ---------------------------------------------------------------- the held-back final (2022 on), opened once

FINAL = ("2022-01-01", "2026-11-27")         # every session the lab has after round 2
AUDIT_SUMMARY = config.RESEARCH / "audits" / "league4_round2_audit_summary.json"


def run_final(n_twins: int = 500, n_boot: int = 2000, verbose: bool = True) -> dict:
    """The one look at 2022 onward for the rules that held up in round 2 (APPROVED.md, "Round 2 and the final's
    conditions"). Refuses unless every entrant's round-2 audit is recorded as a match. Each entrant's look is recorded
    in the ledger before it is computed, so it can never be taken twice; an interrupted final reuses saved runs."""
    from ..stocks import rules as stock_rules
    from ..stocks.costs import StockCostModel
    from ..stocks.panel import build_stock_panel
    drafts = {d["meta"]["id"]: d for d in read_drafts()}
    approval = DRAFTS / "APPROVED.md"
    r2 = json.loads((REPORTS / "round2.json").read_text())
    ids = list(r2["held_up_and_history_rule"])
    if not ids:
        raise LeagueError("no rule held up in round 2: there is no final")
    audits = json.loads(AUDIT_SUMMARY.read_text()) if AUDIT_SUMMARY.exists() else {}
    unaudited = [i for i in ids if (audits.get(i) or {}).get("verdict") != "MATCH"]
    if unaudited:
        raise LeagueError(f"the final waits for a matching round-2 audit of {unaudited} ({AUDIT_SUMMARY.name})")
    if not cards.is_committed(AUDIT_SUMMARY):
        raise LeagueError(f"{AUDIT_SUMMARY.name} is not committed")
    code_sha = approved_code([drafts[i] for i in ids], approval)
    _corrections_committed()
    runs = [r for r in slate([drafts[i] for i in ids]) if r["kind"] == "baseline"]
    scored_from, end = FINAL
    parts = REPORTS / "final_runs"
    parts.mkdir(parents=True, exist_ok=True)
    snapshot = parts / "half_spread_bps_stocks.snapshot.json"
    if not snapshot.exists():
        snapshot.write_bytes(stockdata.SPREAD_SUMMARY.read_bytes())
    costs = StockCostModel.measured(snapshot, open_rule="rest_like_close")
    con = ledger.connect()
    panel = None
    rows, daily = {}, {}
    for i, run in enumerate(runs, 1):
        part = parts / f"{run['id']}.json"
        if part.exists():
            saved = json.loads(part.read_text())
        else:
            if ledger.lockbox_used(con, run["draft"]):
                if verbose:
                    print(f"  {run['id']}: its final look was recorded but no result was saved (interrupted); computing it now", flush=True)
            else:
                ledger.record_lockbox(con, run["draft"], run["card_sha"], code_sha)
            t0 = time.time()
            if panel is None:
                panel = build_stock_panel(scored_from, end, bar_minutes=30, history_from=HISTORY_FROM)
            strategy = stock_rules.make(run["strategy"], run["params"])
            # conventions 1.6, as published: the twins' quintiles from the scored slice (1.7's fix, B008, is for
            # new leagues; league 4's rounds and its once-only final are never re-scored with it)
            e = run_scored(strategy, run["null"], panel, scored_from, costs, n_twins=n_twins,
                           twin_vol_history=False)
            saved = _clean({**_row(run, e), "params": strategy.params, "bar_minutes": strategy.bar_minutes,
                            "card_sha": run["card_sha"], "code_sha": code_sha, "open_cost_rule": costs.open_rule,
                            "data_fingerprint": data_fingerprint(panel.keys, HISTORY_FROM, end, snapshot, funds=list(panel.ref)),
                            "history_sessions": e["history_sessions"], "scored_sessions": e["scored_sessions"],
                            "dropped_at_start": e.get("dropped_at_start", 0), "seconds": round(time.time() - t0, 1),
                            "daily": [[str(pd.Timestamp(d).date()), float(v)] for d, v in e["daily"].items()]})
            tmp = part.with_suffix(".tmp")
            tmp.write_text(json.dumps(saved))
            tmp.replace(part)
        if not _recorded(con, run["draft"], "league4_final", "baseline"):
            ledger.record_trial(
                con, hyp_id=run["draft"], family=run["family"], kind="league4_final", label="baseline",
                strategy=run["strategy"], params=saved["params"], data_until=end,
                data_fingerprint=saved["data_fingerprint"], code_sha=saved["code_sha"], card_sha=run["card_sha"],
                metrics={k: saved.get(k) for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades",
                                                   "trades_per_day", "cost_annual", "mean_at_double_cost", "twin_p",
                                                   "look_ahead_ok", "first", "last")})
        rows[run["id"]] = saved
        daily[run["id"]] = pd.Series({pd.Timestamp(d): v for d, v in saved["daily"]}, dtype=float)
        if verbose:
            print(f"  [{i}/{len(runs)}] {run['id']:7s} after costs {_pct(saved['mean_excess_annual'])} a year, "
                  f"{saved['trades']} trades, twin p {saved['twin_p']}, look-ahead "
                  f"{'ok' if saved['look_ahead_ok'] else 'FAILED'}", flush=True)
    ids = [r["id"] for r in runs]
    D = pd.DataFrame(daily).sort_index()[ids]
    D.to_csv(REPORTS / "final_daily.csv", float_format="%.10g")
    for i in ids:
        f = failed_conditions(rows[i], 1)                       # look-ahead, money after costs and at double cost, twins
        if int(rows[i]["trades"]) < MIN_TRADES:
            f.append(f"at least {MIN_TRADES} trades")
        hurdle = float(drafts[i]["meta"]["t_hurdle"])           # the owner's choice: each draft's own t-hurdle (APPROVED.md)
        rows[i]["t_hurdle"] = hurdle
        if not (rows[i].get("t_hac") is not None and float(rows[i]["t_hac"]) >= hurdle):
            f.append(f"t of at least {hurdle:g}")
        rows[i]["failed"] = f
    report = {"league": 4, "round": "final", "stage": "league 4 final", "paper_trading": True, "run_at": ledger.now(),
              "code_sha": code_sha, "approval": str(approval.relative_to(config.ROOT)), "history_from": HISTORY_FROM,
              "scored_from": str(D.index[0].date()), "scored_to": str(D.index[-1].date()), "scored_sessions": int(len(D)),
              "costs": "StockCostModel.measured() (conventions 1.4) and the same doubled", "n_twins": n_twins,
              "n_boot": n_boot, "runs": len(ids), "field": _clean(field_tests(D, n_boot=n_boot)),
              "passed": [i for i in ids if not rows[i]["failed"]]}
    for i in ids:
        verdict = "PASSED_FINAL" if i in report["passed"] else "FAILED_FINAL"
        reason = "league 4 final: " + ("passed" if verdict == "PASSED_FINAL" else "failed " + ", ".join(rows[i]["failed"]))
        if ledger.get_status(con, i) != verdict:
            ledger.set_status(con, i, verdict, reason)
    report["rows"] = {i: {k: v for k, v in rows[i].items() if k != "daily"} for i in ids}
    (REPORTS / "final.json").write_text(json.dumps(_clean(report), indent=1))
    (REPORTS / "final.md").write_text(final_markdown(_clean(report)))
    return report


def final_markdown(report: dict) -> str:
    """The plain-language report of the final."""
    f, rows = report["field"], report["rows"]
    out = [f"# League 4, the held-back final: {report['scored_from']} to {report['scored_to']}", "",
           "Paper trading: pretend money, real past prices. Opened once per rule, under the conditions written before it in "
           f"`{report['approval']}` (code {report['code_sha']}).", "",
           f"{report['runs']} rules, each scored on the same {report['scored_sessions']} sessions with history from "
           f"{report['history_from']}, starting flat. Costs: conventions 1.4 (the open charged like the close), and the "
           f"same doubled. {report['n_twins']} volatility-matched coin-flip twins a rule.", "",
           "## Result", "",
           (f"**Passed the final: {', '.join(report['passed'])}.**" if report["passed"] else "**No rule passed the final.**"),
           "", "A rule passes if it passes the look-ahead test, makes money after costs and at double cost, beats its matched "
           f"twins with p at most 0.05, makes at least {MIN_TRADES} trades, and its net t-statistic reaches its own "
           "t-hurdle (the owner's choice before the final).", "",
           "## The field-wide luck test (reported)", "",
           f"- Best Sharpe ratio: {f['best_sharpe']:.2f}; the best of {f['entrants']} no-edge rules would show about "
           f"{f['luck_sharpe']:.2f} over {f['years']} years by luck alone.",
           f"- Hansen's SPA test p = {_p(f['spa']['p_consistent'])}; White's Reality Check p = {_p(f['reality_check']['p_value'])}.",
           "", "## The rules", "",
           "| Rule | Trades | Before costs | Costs | After costs | At double cost | Sharpe | t (hurdle) | Worst fall | Twin p | Unmatched twin p | Beta | Alpha (t) | Verdict |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in rows.items():
        verdict = "passes" if not r["failed"] else "fails: " + ", ".join(r["failed"])
        out.append(f"| {i} {r['title']} | {r['trades']} | {_pct(r['gross_mean_excess_annual'])} | {_pct(r['cost_annual'])} | "
                   f"{_pct(r['mean_excess_annual'])} | {_pct(r['mean_at_double_cost'])} | {r['sharpe']:.2f} | "
                   f"{r['t_hac']:.2f} ({r.get('t_hurdle', float('nan')):g}) | {_pct(r.get('max_drawdown'))} | {_p(r['twin_p'])} | {_p(r.get('twin_p_unmatched'))} | "
                   f"{(r.get('beta_spy') or float('nan')):.2f} | {_pct(r.get('alpha_annual'))} ({(r.get('alpha_t') or float('nan')):.2f}) | {verdict} |")
    years = sorted({y for r in rows.values() for y in (r.get("by_year") or {})})
    if years:
        out += ["", "## After costs, by year", "", "| Rule | " + " | ".join(years) + " |", "|---|" + "---|" * len(years)]
        for i, r in rows.items():
            out.append(f"| {i} | " + " | ".join(_pct((r.get("by_year") or {}).get(y)) for y in years) + " |")
    out += ["", "Every look is recorded in the ledger (lockbox_access) and as a trial; the final is never re-run.", ""]
    return "\n".join(out)
