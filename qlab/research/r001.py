"""R001 (research/bank/bank.yaml; card research/drafts/bank/R001-news-filter.md): D09 with one change. A stock that
filed an SEC 8-K with item 2.02 (results), 4.02 (financial statements no longer to be relied on) or 5.02 (a director
or officer leaving or joining) during the five formation sessions is neither bought nor renewed. Paper research only.

One look, batched with E001 (research/bank/E001-plan.md), on the same data: each month's S&P 500 ranks 201 to 400,
scored 2016-04-01 to 2026-11-27, with E001's band, panel builder, cost model, 500 volatility-matched stock-swap twins
and look-ahead test, plus the SEC filing flags (qlab/stocks/news.py, data/reference/sec/). The baseline and the four
neighbours the card declares are each computed once, after the look is recorded in the ledger (lockbox_access, id
"R001"); every run is a trial of R001 (kind "bank_rule").

Judged only as the bank and E001's plan say (bank.yaml R001, E001-plan.md "Changes to this plan"): adopted as a
challenger, which still needs the owner's yes to run beside D09 in shadow, only if
  1. the look-ahead test passes (every run);
  2. it beats its twins with p at most 0.05 / n, n = D09's rule-lane trials up to and including this one (R001 is the
     first, so n = 1 and the bar is 0.05; the card counts R001 as one trial because a neighbour can never be adopted
     in its place, it can only block);
  3. its t-statistic is at least 3 (D09's hurdle);
  4. its neighbours agree (gate G7's rule: every neighbour makes money after costs, and their median is at least half
     the baseline's).
Reported beside, never deciding: double cost, the trade count, the twins' mean, beta and alpha to SPY, the worst fall,
each year, and the difference from E001 (D09 unchanged on the same stocks) when E001's look has been taken.
"""
from __future__ import annotations

import hashlib
import json
import time

import numpy as np
import pandas as pd
import yaml

from .. import config
from ..data import stocks as stockdata
from ..stocks import news
from . import cards, evidence, ledger
from .league import LeagueError, _clean, _p, _pct, _recorded, slate

ID = "R001"
RULE = "D09"
CARD = config.RESEARCH / "drafts" / "bank" / "R001-news-filter.md"
REPORTS = config.RESEARCH / "reports" / "R001"
DATA_FILES = (news.CIK_MAP, news.UNMAPPED, news.FILINGS)
BASE_P = 0.05
TRIALS_SO_FAR = 1                   # D09's rule-lane trials up to and including R001 (the bank's register)
T_HURDLE = 3.0
NEIGHBOUR_SHARE = 0.5               # gate G7: the neighbours' median at least half the baseline's mean


def read_card(path=CARD) -> dict:
    text = path.read_text()
    if not text.startswith("---"):
        raise LeagueError(f"{path.name}: missing YAML header")
    meta = yaml.safe_load(text.split("---", 2)[1])
    for field in ("id", "title", "family", "strategy", "params", "null", "t_hurdle", "neighbors"):
        if field not in meta:
            raise LeagueError(f"{path.name}: missing {field}")
    if meta["id"] != ID or len(meta["neighbors"]) > 4:
        raise LeagueError(f"{path.name}: not R001's card, or more than four neighbours")
    return {"path": path, "meta": meta, "sha": hashlib.sha256(path.read_bytes()).hexdigest()[:12]}


def p_bar() -> float:
    return BASE_P / TRIALS_SO_FAR


def verdict(rows: list[dict]) -> dict:
    """The card's four conditions on the baseline (rows[0]) and its neighbours (rows[1:])."""
    base, nbs = rows[0], rows[1:]
    failed = []
    if not all(r.get("look_ahead_ok") is True for r in rows):
        failed.append("look-ahead test")
    p = base.get("twin_p")
    if not (base.get("twin_applicable") and p is not None and float(p) <= p_bar()):
        failed.append(f"beat its twins with p at most {p_bar():g}")
    t = base.get("t_hac")
    if t is None or float(t) < T_HURDLE:
        failed.append(f"t of at least {T_HURDLE:g}")
    means = [float(r.get("mean_excess_annual") or 0.0) for r in nbs]
    base_mean = float(base.get("mean_excess_annual") or 0.0)
    median = float(np.median(means)) if means else float("nan")
    agree = bool(means) and all(m > 0 for m in means) and median >= NEIGHBOUR_SHARE * base_mean
    if not agree:
        failed.append("neighbours agree (all make money after costs, median at least half the baseline's)")
    out = {"passed": not failed, "failed": failed, "p_bar": p_bar(), "t_hurdle": T_HURDLE,
           "neighbour_means": means, "neighbour_median": median}
    out["label"] = ("R001 passed the bank's bar: it may run beside D09 in shadow as a challenger, from zero, on the "
                    "owner's yes" if out["passed"] else
                    "R001 did not pass the bank's bar: it is rejected, D09 is unchanged, and the bank records one "
                    "tested change of D09")
    return out


def coverage(panel) -> dict:
    """How much of the band the filter can see (descriptive, no returns): stock-sessions in the universe with a
    company in the CIK map, and the share of them inside a baseline window of a listed filing."""
    m = news.load_map()
    U = panel.U == 1
    mapped = np.zeros_like(U)
    days = pd.DatetimeIndex(panel.days)
    col = {k: j for j, k in enumerate(panel.keys)}
    for r in m.itertuples():
        j = col.get(str(r.key))
        if j is not None:
            mapped[(days >= r.valid_from) & (days <= r.valid_to), j] = True
    from ..stocks import rules
    blocked = rules.make("trading_hours_residual_reversal_news", {}).news(panel)
    n = int(U.sum())
    return {"universe_stock_sessions": n, "with_a_company": int((U & mapped).sum()),
            "share_with_a_company": float((U & mapped).sum() / n) if n else None,
            "share_inside_a_filing_window": float((U & blocked).sum() / n) if n else None}


def run(n_twins: int = 500, verbose: bool = True) -> dict:
    """The one look. Refuses unless the card, E001's plan and band, the SEC files and the research code are
    committed."""
    from ..stocks import rules as stock_rules
    from ..stocks.costs import StockCostModel
    from ..stocks.panel import build_stock_panel
    from .league4 import HISTORY_FROM, _corrections_committed, _row, data_fingerprint, run_scored
    card = read_card()
    for path in (CARD, evidence.PLAN, evidence.TABLE, evidence.SUMMARY, *DATA_FILES):
        if not path.exists() or not cards.is_committed(path):
            raise LeagueError(f"{path.name} is not committed: the commit proves it came before the look")
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty"):
        raise LeagueError("research code has uncommitted changes: commit it before the look")
    _corrections_committed()
    runs = slate([card])
    REPORTS.mkdir(parents=True, exist_ok=True)
    part = REPORTS / "runs.json"
    saved = json.loads(part.read_text()) if part.exists() else {}
    con = ledger.connect()
    meta = card["meta"]
    if not ledger.lockbox_used(con, ID):
        ledger.upsert_hypothesis(con, ID, meta["title"], meta["family"], str(CARD.relative_to(config.ROOT)),
                                 status="CARD")
        ledger.record_lockbox(con, ID, card["sha"], code_sha)
    elif verbose and len(saved) < len(runs):
        print(f"  {ID}: its look was recorded and {len(saved)} of {len(runs)} runs were saved; finishing the rest",
              flush=True)
    panel = None
    for spec in runs:
        if spec["id"] in saved:
            continue
        if panel is None:
            t0 = time.time()
            panel = build_stock_panel(evidence.SCORED_FROM, stockdata.END, bar_minutes=30, history_from=HISTORY_FROM,
                                      source=evidence.band_source())
            news.attach(panel)
            if verbose:
                print(f"  panel: {len(panel.days)} sessions x {len(panel.keys)} stocks ({time.time() - t0:.0f} s)",
                      flush=True)
        costs = StockCostModel.measured(evidence.SUMMARY, open_rule="rest_like_close")
        strategy = stock_rules.make(spec["strategy"], spec["params"])
        t0 = time.time()
        e = run_scored(strategy, spec["null"], panel, evidence.SCORED_FROM, costs, n_twins=n_twins,
                       twin_vol_history=True)
        fp = data_fingerprint(panel.keys, HISTORY_FROM, stockdata.END, evidence.SUMMARY, funds=list(panel.ref))
        fp = hashlib.sha256((fp + "|" + "|".join(hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA_FILES))
                            .encode()).hexdigest()[:12]
        saved[spec["id"]] = _clean({**_row(spec, e), "params": strategy.params, "card_sha": card["sha"],
                                    "code_sha": code_sha, "data_fingerprint": fp, "keys": len(panel.keys),
                                    "seconds": round(time.time() - t0, 1),
                                    "daily": [[str(pd.Timestamp(d).date()), float(v)] for d, v in e["daily"].items()]})
        tmp = part.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved))
        tmp.replace(part)
        if verbose:
            r = saved[spec["id"]]
            print(f"  {spec['id']:8s} done in {r['seconds']:.0f} s", flush=True)
    for spec in runs:
        r = saved[spec["id"]]
        if not _recorded(con, ID, "bank_rule", spec["id"]):
            ledger.record_trial(
                con, hyp_id=ID, family=meta["family"], kind="bank_rule", label=spec["id"], strategy=spec["strategy"],
                params=r["params"], data_until=stockdata.END, data_fingerprint=r["data_fingerprint"],
                code_sha=r["code_sha"], card_sha=card["sha"],
                metrics={k: r.get(k) for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades",
                                               "trades_per_day", "cost_annual", "mean_at_double_cost", "twin_p",
                                               "look_ahead_ok", "first", "last")})
    rows = [saved[s["id"]] for s in runs]
    v = verdict(rows)
    status = "ADOPTABLE" if v["passed"] else "REJECTED"
    if ledger.get_status(con, ID) != status:
        ledger.set_status(con, ID, status, "bank bar on ranks 201-400: " + (", ".join(v["failed"]) or "passed"))
    if panel is not None:
        cov = coverage(panel)
        (REPORTS / "coverage.json").write_text(json.dumps(cov, indent=1))
    else:
        cov = json.loads((REPORTS / "coverage.json").read_text()) if (REPORTS / "coverage.json").exists() else {}
    report = {"id": ID, "rule": RULE, "paper_trading": True, "run_at": ledger.now(), "band": list(evidence.BAND),
              "card": str(CARD.relative_to(config.ROOT)), "n_twins": n_twins, "coverage": cov,
              "runs": [{k: x for k, x in r.items() if k != "daily"} for r in rows], "verdict": v,
              "versus_e001": versus_e001(rows[0])}
    for r in rows:
        pd.Series({pd.Timestamp(d): x for d, x in r["daily"]}, dtype=float).rename(r["id"]).to_csv(
            REPORTS / f"{r['id']}_daily.csv", float_format="%.10g")
    (REPORTS / "R001.json").write_text(json.dumps(_clean(report), indent=1))
    (REPORTS / "R001.md").write_text(markdown(_clean(report)))
    return report


def versus_e001(base: dict) -> dict | None:
    """R001's baseline minus D09 on the same stocks and sessions (E001's saved daily series), a year, with its
    t-statistic: descriptive, never deciding. None before E001's look."""
    path = evidence.REPORTS / "E001_daily.csv"
    if not path.exists():
        return None
    e = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    r = pd.Series({pd.Timestamp(d): x for d, x in base["daily"]}, dtype=float)
    both = pd.concat([r, e], axis=1, join="inner").dropna()
    diff = both.iloc[:, 0] - both.iloc[:, 1]
    if len(diff) < 20:
        return None
    from ..backtest import stats
    return {"sessions": int(len(diff)), "mean_difference_annual": float(diff.mean() * config.TRADING_DAYS),
            "t_hac": float(stats.hac_tstat(diff.to_numpy()))}


def markdown(report: dict) -> str:
    v = report["verdict"]
    base = report["runs"][0]
    lines = ["# R001: D09 without stocks that filed news with the SEC in the formation week", "",
             "PAPER research: pretend money, real past prices. One look, on S&P 500 ranks "
             f"{report['band'][0]} to {report['band'][1]} (batched with E001), recorded in the ledger before it was "
             f"computed. Card: `{report['card']}`.", "",
             f"**{'Passed' if v['passed'] else 'Did not pass'}.** {v['label']}.", "",
             "| Run | After costs, a year | Double cost | Twins' mean | Twin p | t | Trades | Look-ahead |",
             "|---|---|---|---|---|---|---|---|"]
    for r in report["runs"]:
        lines.append(f"| {r['id']} {r['label']} | {_pct(r.get('mean_excess_annual'))} | "
                     f"{_pct(r.get('mean_at_double_cost'))} | {_pct(r.get('twin_mean_annual'))} | {_p(r.get('twin_p'))} | "
                     f"{'n/a' if r.get('t_hac') is None else format(float(r['t_hac']), '.2f')} | {r.get('trades')} | "
                     f"{'passed' if r.get('look_ahead_ok') else 'FAILED'} |")
    lines += ["", f"The bar: twin p at most {v['p_bar']:g}, t at least {v['t_hurdle']:g}, and the neighbours agreeing "
              "(each makes money after costs; their median at least half the baseline's).", ""]
    if v["failed"]:
        lines += ["Conditions not met: " + "; ".join(v["failed"]) + ".", ""]
    vs = report.get("versus_e001")
    if vs:
        lines += [f"Beside it, not deciding: R001 minus D09 on the same stocks, {_pct(vs['mean_difference_annual'])} a "
                  f"year (t {vs['t_hac']:.2f}, {vs['sessions']} sessions).", ""]
    cov = report.get("coverage") or {}
    if cov:
        lines += [f"Coverage: {cov.get('share_with_a_company', 0):.1%} of the band's stock-sessions have a company in "
                  f"the SEC map; {cov.get('share_inside_a_filing_window', 0):.1%} sit inside a five-session window of a "
                  "listed filing.", ""]
    lines += [f"Beta to SPY {base.get('beta_spy')}, alpha a year {_pct(base.get('alpha_annual'))} "
              f"(t {base.get('alpha_t')}), worst fall {_pct(base.get('max_drawdown'))}.", ""]
    return "\n".join(lines)


def cmd_r001(args) -> int:
    if args.action == "check":
        card = read_card()
        runs = slate([card])
        print(f"{ID}: card {card['sha']}, {len(runs)} runs: " + ", ".join(f"{r['id']} ({r['label']})" for r in runs))
        print(f"bar: twin p at most {p_bar():g}, t at least {T_HURDLE:g}, neighbours agreeing")
        for path in (CARD, *DATA_FILES):
            print(f"  {path.relative_to(config.ROOT)}: {'committed' if cards.is_committed(path) else 'NOT committed'}")
        return 0
    if args.action == "run":
        run()
        print((REPORTS / "R001.md").read_text())
        return 0
    return 2


def register(sub) -> None:
    e = sub.add_parser("r001", help="R001: D09 with the SEC 8-K news filter, one look on ranks 201-400 (paper)")
    e.add_argument("action", choices=["check", "run"])
    e.set_defaults(fn=cmd_r001)
