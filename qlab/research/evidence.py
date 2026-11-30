"""E001 (research/bank/bank.yaml, research/bank/E001-plan.md): D09, unchanged, once on S&P 500 stocks it has never
traded. Paper research only.

The universe is each month's ranks 201 to 400 by the top-200 rule (qlab.data.stocks.rank: median dollar volume over
the 60 sessions before the month's first session, among that day's members with bars on at least 40 of them).
Everything else is the league 4 final's machinery: the same panel builder, rule class and parameters, engine,
look-ahead test and cost model (here with spreads measured on these stocks' own quotes), and 500 volatility-matched
stock-swap twins drawn from the same band.

The look is recorded in the ledger (lockbox_access, id "E001") before it is computed, so it can never be taken twice;
an interrupted run reuses its saved result.
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from .. import cal, config
from ..data import stocks as stockdata
from . import cards, ledger
from .league import LeagueError, MIN_TRADES, TWIN_P, _clean, _p, _pct, _recorded, slate

ID = "E001"
RULE = "D09"
BAND = (201, 400)
SCORED_FROM = "2016-04-01"          # the first ranked month (stocks.FIRST_MONTH), as in the plan
TABLE = stockdata.REF / "ranks201-400.csv"
SAMPLES = stockdata.REF / "spread_samples_ranks201-400.csv"
SUMMARY = stockdata.REF / "half_spread_bps_ranks201-400.json"
REPORTS = config.RESEARCH / "reports" / "E001"
PLAN = config.RESEARCH / "bank" / "E001-plan.md"
T_REPORTED = 3.0                    # D09's card hurdle: reported beside the result, not one of E001's conditions
RETIRE_P = 0.5                      # D09-forward-test.md: no better than its twins on fresh stocks
KB_PER_KEY_YEAR = 150               # the top 200's 15-minute files average about this much


def ranked(first: int = 1, last: int = 400, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """Each month's members ranked by the top-200 rule, ranks `first` to `last`. The same steps as
    qlab.data.stocks.rank (which writes ranks 1 to 200 to top200.csv and is left untouched); a test pins this
    function's ranks 1 to 200 to that file."""
    t = stockdata.spells() if table is None else table
    sessions = cal.sessions(stockdata.DAILY_FROM, stockdata.END)
    dv = {}
    for key in t["key"]:
        path = stockdata.DAILY_DIR / f"{key}.csv.gz"
        if not path.exists():
            continue
        d = stockdata.load_daily(key)
        if len(d):
            dv[key] = (d["c"] * d["v"]).reindex(sessions)
    panel = pd.DataFrame(dv)
    months = pd.period_range(stockdata.FIRST_MONTH, pd.Timestamp(stockdata.END).strftime("%Y-%m"), freq="M")
    ticker_of = dict(zip(t["key"], t["ticker"]))
    rows = []
    for m in months:
        in_month = sessions[(sessions >= m.start_time) & (sessions <= m.end_time)]
        if len(in_month) == 0:
            continue
        day = in_month[0]
        pos = sessions.get_loc(day)
        window = panel.iloc[max(0, pos - stockdata.LOOKBACK):pos]
        live = [k for k in stockdata.members_on(day, t) if k in panel.columns]
        counts = window[live].notna().sum()
        med = window[live].median()
        ok = med[(counts >= stockdata.MIN_DAYS) & med.notna()].sort_values(ascending=False, kind="mergesort")
        for r, (k, v) in enumerate(ok.head(last).items(), 1):
            if r >= first:
                rows.append({"month": str(m), "first_session": f"{day:%Y-%m-%d}", "rank": r, "key": k,
                             "ticker": ticker_of[k], "median_dollar_volume": round(float(v))})
    return pd.DataFrame(rows, columns=["month", "first_session", "rank", "key", "ticker", "median_dollar_volume"])


def write_band() -> pd.DataFrame:
    band = ranked(*BAND)
    band.to_csv(TABLE, index=False)
    return band


def load_band() -> pd.DataFrame:
    if not TABLE.exists():
        raise FileNotFoundError(f"{TABLE.name} is not built yet: qlab evidence band")
    return pd.read_csv(TABLE)


def band_source():
    from ..stocks.panel import PanelSource

    class BandSource(PanelSource):
        """The research caches, with E001's band in place of the top 200."""

        def top200(self) -> pd.DataFrame:
            return load_band()
    return BandSource()


def needs(band: pd.DataFrame | None = None) -> dict:
    """What the band needs that the lab does not hold yet (no download)."""
    band = load_band() if band is None else band
    plan = stockdata.minute_plan(band)
    done = json.loads(stockdata.MANIFEST15.read_text()) if stockdata.MANIFEST15.exists() else {}
    jobs = [(r.key, y) for r in plan.itertuples() for y in r.years]
    missing = [(k, y) for k, y in jobs
               if f"{k}/{y}" not in done or not (stockdata.BARS15_DIR / k / f"{y}.csv.gz").exists()]
    top_keys = set(stockdata.top200()["key"])
    months = band["month"].nunique()
    return {"months": int(months), "keys": int(band["key"].nunique()),
            "keys_never_in_top200": int(len(set(band["key"]) - top_keys)),
            "key_years": len(jobs), "key_years_missing": len(missing),
            "gb_estimate": round(len(missing) * KB_PER_KEY_YEAR / 2**20, 2),
            "spread_windows_estimate": int(2 * 3 * band.groupby("month").size().mean() * len(range(2016, 2027)))}


def download(verbose: bool = True) -> dict:
    """15-minute bars for every key and year of the band not held yet, then the quote samples for the band's own
    costs. Both skip what is stored, so an interrupted download is started again with the same call."""
    band = load_band()
    bars = stockdata.download_bars15(stockdata.minute_plan(band), verbose=verbose)
    stockdata.sample_spreads(top=band, samples=SAMPLES, verbose=verbose)
    summary = stockdata.summarise_spreads(samples=SAMPLES, summary=SUMMARY)
    return {"bars": bars, "spread_keys": len(summary)}


def failed_conditions(row: dict) -> list[str]:
    """E001's five conditions (E001-plan.md): the look-ahead test, money after costs, money at double cost, twins p at
    most 0.05, at least 300 trades. The t-statistic is reported against D09's hurdle of 3 but does not decide."""
    from .league4 import failed_conditions as league_conditions
    failed = league_conditions(row, 1)
    if int(row.get("trades") or 0) < MIN_TRADES:
        failed.append(f"at least {MIN_TRADES} trades")
    return failed


def verdict(row: dict) -> dict:
    failed = failed_conditions(row)
    p = row.get("twin_p")
    out = {"passed": not failed, "failed": failed,
           "t_reported": {"t": row.get("t_hac"), "hurdle": T_REPORTED,
                          "reached": row.get("t_hac") is not None and float(row["t_hac"]) >= T_REPORTED}}
    out["retire_signal"] = p is not None and float(p) > RETIRE_P
    if out["passed"]:
        out["label"] = ("E001 passed: with a live checkpoint at or above its twins' median, D09 would be 'Supported' "
                        "(D09-forward-test.md)")
    elif out["retire_signal"]:
        out["label"] = ("E001 found D09 no better than its twins on fresh stocks (p above 0.5): a retire condition of "
                        "D09-forward-test.md; the owner decides")
    else:
        out["label"] = "E001 did not pass; D09 stays UNPROVEN, and the live forward test continues as planned"
    return out


def run(n_twins: int = 500, verbose: bool = True) -> dict:
    """The one look. Refuses unless the plan, the band table, its spread summary and the research code are
    committed."""
    from ..stocks import rules as stock_rules
    from ..stocks.costs import StockCostModel
    from ..stocks.panel import build_stock_panel
    from .league4 import HISTORY_FROM, _corrections_committed, _row, data_fingerprint, read_drafts, run_scored
    for path in (PLAN, TABLE, SUMMARY):
        if not path.exists() or not cards.is_committed(path):
            raise LeagueError(f"{path.name} is not committed: the commit proves it came before the look")
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty"):
        raise LeagueError("research code has uncommitted changes: commit it before the look")
    _corrections_committed()
    drafts = {d["meta"]["id"]: d for d in read_drafts()}
    spec = [r for r in slate([drafts[RULE]]) if r["kind"] == "baseline"][0]
    REPORTS.mkdir(parents=True, exist_ok=True)
    part = REPORTS / "run.json"
    con = ledger.connect()
    if part.exists():
        saved = json.loads(part.read_text())
    else:
        if ledger.lockbox_used(con, ID):
            if verbose:
                print(f"  {ID}: its look was recorded but no result was saved (interrupted); computing it now", flush=True)
        else:
            ledger.record_lockbox(con, ID, spec["card_sha"], code_sha)
        t0 = time.time()
        panel = build_stock_panel(SCORED_FROM, stockdata.END, bar_minutes=30, history_from=HISTORY_FROM,
                                  source=band_source())
        costs = StockCostModel.measured(SUMMARY, open_rule="rest_like_close")
        strategy = stock_rules.make(spec["strategy"], spec["params"])
        # conventions 1.7 (the twins' volatility measured with history): E001 is a new test, run after 1.7
        e = run_scored(strategy, spec["null"], panel, SCORED_FROM, costs, n_twins=n_twins, twin_vol_history=True)
        saved = _clean({**_row({**spec, "id": ID}, e), "rule": RULE, "params": strategy.params,
                        "bar_minutes": strategy.bar_minutes, "card_sha": spec["card_sha"], "code_sha": code_sha,
                        "open_cost_rule": costs.open_rule, "keys": len(panel.keys),
                        "data_fingerprint": data_fingerprint(panel.keys, HISTORY_FROM, stockdata.END, SUMMARY,
                                                             funds=list(panel.ref)),
                        "history_sessions": e["history_sessions"], "scored_sessions": e["scored_sessions"],
                        "dropped_at_start": e.get("dropped_at_start", 0), "seconds": round(time.time() - t0, 1),
                        "daily": [[str(pd.Timestamp(d).date()), float(v)] for d, v in e["daily"].items()]})
        tmp = part.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved))
        tmp.replace(part)
    if not _recorded(con, RULE, "evidence", ID):
        ledger.record_trial(
            con, hyp_id=RULE, family=spec["family"], kind="evidence", label=ID, strategy=spec["strategy"],
            params=saved["params"], data_until=stockdata.END, data_fingerprint=saved["data_fingerprint"],
            code_sha=saved["code_sha"], card_sha=spec["card_sha"],
            metrics={k: saved.get(k) for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades",
                                               "trades_per_day", "cost_annual", "mean_at_double_cost", "twin_p",
                                               "look_ahead_ok", "first", "last")})
    v = verdict(saved)
    report = {"id": ID, "rule": RULE, "paper_trading": True, "run_at": ledger.now(), "band": list(BAND),
              "scored_from": saved.get("first"), "scored_to": saved.get("last"), "n_twins": n_twins,
              "plan": str(PLAN.relative_to(config.ROOT)), "row": {k: x for k, x in saved.items() if k != "daily"},
              "verdict": v}
    pd.Series({pd.Timestamp(d): x for d, x in saved["daily"]}, dtype=float).rename(RULE).to_csv(
        REPORTS / "E001_daily.csv", float_format="%.10g")
    (REPORTS / "E001.json").write_text(json.dumps(_clean(report), indent=1))
    (REPORTS / "E001.md").write_text(markdown(_clean(report)))
    return report


def markdown(report: dict) -> str:
    r, v = report["row"], report["verdict"]
    lines = [f"# E001: D09 on stocks it has never traded (S&P 500 ranks {report['band'][0]} to {report['band'][1]})", "",
             "PAPER research: pretend money, real past prices. One look, planned in "
             f"`{report['plan']}` and recorded in the ledger before it was computed.", "",
             f"Scored {report['scored_from']} to {report['scored_to']}, {r.get('keys')} stocks over the years, "
             f"against {report['n_twins']} coin-flip twins from the same band.", "",
             "## Result", "",
             f"**{'Passed' if v['passed'] else 'Did not pass'}.** {v['label']}.", "",
             "| | |", "|---|---|",
             f"| After costs, a year over cash | {_pct(r.get('mean_excess_annual'))} |",
             f"| Before costs | {_pct(r.get('gross_mean_excess_annual'))} |",
             f"| At double cost | {_pct(r.get('mean_at_double_cost'))} |",
             f"| Its twins, a year (mean) | {_pct(r.get('twin_mean_annual'))} |",
             f"| Twin p (needs at most {TWIN_P}) | {_p(r.get('twin_p'))} |",
             f"| Trades (needs at least {MIN_TRADES}) | {r.get('trades')} |",
             f"| Look-ahead test | {'passed' if r.get('look_ahead_ok') else 'FAILED'} |",
             f"| t-statistic (reported against D09's hurdle of {T_REPORTED:g}, not a condition) | "
             f"{'n/a' if r.get('t_hac') is None else format(float(r['t_hac']), '.2f')} |",
             f"| Beta to SPY; alpha a year (t) | {'n/a' if r.get('beta_spy') is None else format(float(r['beta_spy']), '.2f')}; "
             f"{_pct(r.get('alpha_annual'))} ({'n/a' if r.get('alpha_t') is None else format(float(r['alpha_t']), '.2f')}) |",
             f"| Worst fall | {_pct(r.get('max_drawdown'))} |", ""]
    if v["failed"]:
        lines += ["Conditions not met: " + ", ".join(v["failed"]) + ".", ""]
    return "\n".join(lines)


def cmd_evidence(args) -> int:
    if args.action == "band":
        band = write_band()
        print(f"{TABLE.name}: {band['month'].nunique()} months, {band['key'].nunique()} stocks over the years")
        print(json.dumps(needs(band), indent=1))
        return 0
    if args.action == "needs":
        print(json.dumps(needs(), indent=1))
        return 0
    if args.action == "download":
        print(json.dumps(download(), indent=1, default=str)[:2000])
        return 0
    if args.action == "run":
        rep = run()
        print((REPORTS / "E001.md").read_text())
        return 0 if rep else 1
    return 2


def register(sub) -> None:
    e = sub.add_parser("evidence", help="E001: D09 unchanged on S&P 500 ranks 201 to 400 (one look; paper)")
    e.add_argument("action", choices=["band", "needs", "download", "run"])
    e.set_defaults(fn=cmd_evidence)
