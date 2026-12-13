"""The counted runner of the long-short stock stack, card H043 (`engine: stocks_ls`; research/drafts/stack-2/
BUILD-CONTRACT.md section 3). PAPER research only: nothing here can send an order.

`qlab research run H043` reaches run_prelock here: runner.run_prelock sends every `engine: stocks_ls` card here, as it
sends `engine: stocks` to the stock runner. The order is enforced in code:
  1. the card's own conditions (check_card), and its gate set, which must be v2;
  2. the guard, before anything is recorded (guard): gates v2 in force (runner.check_v2_in_force: the fund, stock and
     stack noise tests passed) AND the long-short noise test passed (research/reports/noise_test_ls_stacks_v2.json
     exists, is the official run of 200 chance stacks and says ok);
  3. the research code, every tracked file and the data files committed; the ledger the lab's own
     (stock_runner.check_ledger);
  4. one data set from 2016-01-04 to 2021-12-31 and never later (LSData), the costs from the spreads measured up to
     2021 only (the cut table kept beside the report and hashed into the data fingerprint, as the stock runner), and S*
     computed by the stack and equal to the first session of the card's scored_pre_lockbox;
  5. the baseline: its held weights, the long-short engine at R8's costs (qlab/stocks/ls_engine.py), G0 (look_ahead),
     its spell-preserving twins (the card's params.twins: 200, seeds [43, 0, j]) and doubled costs; recorded in the
     ledger as a trial as soon as those numbers exist;
  6. each declared neighbour on the same data and window (from the baseline's S*), recorded as a trial as soon as its
     numbers exist;
  7. the rest of the evidence: the stock G5's halves (gates.stock_halves), the post-publication slice, alpha against
     SPY (G8, reported only under v2), the deflated Sharpe ratio in the card's family (forecast_combination) with the
     trial counts read after this run's trials, the bootstrap ranges and the PSR; each sleeve's stand-alone result
     (reported only, never a trial, never deciding);
  8. gates.pre_lockbox_stocks(ev, t_hurdle, gates_version="v2") and gates.verdict_pre_lockbox, one ledger verdict row,
     the status; research/reports/<id>/prelock.json, prelock.md and prelock_daily.csv. The report keeps the fund
     report's top-level keys (and every key the fund page reads), so runner.run_fdr (G10) works on it unchanged.

G0 (look_ahead; the card's "When each input is known" and Choice 33; the lead's ruling of 2026-12-12). Points: the
close of every decision session whose position is held in the window (every month-end and week-end of the sleeves),
12 random sessions of the window (numpy.random.default_rng(5)) and the window's last session. At each point d, every
value dated after d is corrupted three ways, as CONVENTIONS-STOCKS section 3 (corrupt): random factors (returns by
factors of the opposite sign, corporate actions flipped), blanking (NaN, volumes 0, no daily bar), thinning (a random
half of the later sessions blanked for every key and fund together, the rest as random factors). That covers the stock
fields, corporate actions, has_bar, the fund series and rf; U, rank, sector, month_ranks and meta are never corrupted
(known in advance, or not data). What must not change, up to each tested point:
  - the stack's decisions() (asked for the baseline's window, start=S*): every decision made at or before d, its legs
    and choice set (and its sessions and cash flag), and every beta at a decision session at or before d;
  - its targets(): the pre-band signed targets in force at every open up to and including d+1, the next open; and each
    sleeve's own R5 targets in force from the next open (the card's check).
G0 never compares held_weights. R9 (stopped trading) ends a holding at its last close once the key has had no daily
bar for 5 sessions in a row, so the held weights read up to 5 sessions ahead by the conventions' own design (as the
long-only stock engine does); and the execution constraints at the next open (whether a key has a bar there, Rule
201's test (B)) are outside G0 by the card's design.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import inspect
import json
import math
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config
from ..backtest import stats
from ..data import stocks as stockdata
from ..data import store
from ..stocks import ls_twins
from ..stocks.ls_engine import LSCosts, run_ls
from . import cards, gates, league4, ledger, stock_runner
from . import runner as _fund_runner
from .league import _sr_daily
from .runner import PipelineError, _f, _pct, _report_dir, card_gates_version, gates_kwargs, gates_lines, ledger_gates

ENGINE = "stocks_ls"
STRATEGY = "ls_stock_stack"
NULL = "custom"
HISTORY_FROM = "2016-01-04"
END = gates.STOCK_LAST_PRE_LOCKBOX              # 2021-12-31: the last session a pre-lockbox run reads
UNIVERSE = "top200"
REPLICATION_UNIVERSE = "ranks201-400"
BENCHMARKS = ["SPY"]
GATES_VERSION = "v2"
TWIN_KIND = "spell_preserving_swap"
TWINS = {"kind": TWIN_KIND, "n": 200, "seed": [43, 0]}       # the card's params.twins
LS_NOISE_REPORT = "noise_test_ls_stacks_v2"     # research/reports/<this>.json: the long-short noise test's result
FUNDS = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
G0_RANDOM = 12
G0_SEED = 5
G0_MODES = ("scramble", "blank", "thin")
G0_MAX_FAILURES = 10                            # stop testing after this many: G0 has failed
TIER = "T2/T3 backtest, pre-lockbox data only"
SPREADS_SNAPSHOT = stock_runner.SPREADS_SNAPSHOT
TRIAL_KEYS = ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades", "first", "last")
EXEMPT = ("sessions", "keys", "U", "rank", "sector", "month_ranks", "meta")   # never corrupted by G0 (known in
#                                                                                advance, or not data)
EVENT_FIELDS = ("split", "dividend", "spin_value")
RETURN_FIELDS = ("night", "day")
VOLUME_FIELDS = ("V", "volume")


# ====================================================================================================== the stack's code
def stack_class():
    """LSStockStack (builder A's qlab/strategies/stack2.py), imported when first needed."""
    from ..strategies.stack2 import LSStockStack
    return LSStockStack


def load_data(end: str = END):
    """The card's one data set (builder A's qlab/stocks/ls_data.build_ls_data), from 2016-01-04 to `end`."""
    from ..stocks.ls_data import build_ls_data
    return build_ls_data(end=end)


def make_stack(params: dict | None):
    try:
        return stack_class()(**dict(params or {}))
    except (TypeError, ValueError) as exc:
        raise PipelineError(f"the stack refuses these parameters: {exc}") from exc


# ====================================================================================================== preconditions
def check_card(card: cards.Card) -> tuple[str, float, dict]:
    """The card's own conditions. Returns (first scored session, t hurdle, the twins' setting)."""
    meta, hyp_id = card.meta, card.id
    if not card.runnable:
        raise PipelineError(f"{hyp_id} is {meta.get('status')}: not runnable")
    if not cards.is_committed(card.path):
        raise PipelineError(f"{hyp_id}: commit the card before testing it (the commit proves the rules came first)")
    wanted = {"engine": ENGINE, "strategy": STRATEGY, "null": NULL, "universe": UNIVERSE,
              "replication_universe": REPLICATION_UNIVERSE}
    for name, value in wanted.items():
        if meta.get(name) != value:
            raise PipelineError(f"{hyp_id}: a long-short stock card needs {name}: {value} (the card says "
                                f"{meta.get(name)!r})")
    if list(meta.get("benchmarks") or []) != BENCHMARKS:
        raise PipelineError(f"{hyp_id}: the benchmarks must be {BENCHMARKS} (G8 regresses on SPY alone); the card says "
                            f"{meta.get('benchmarks')!r}")
    span = meta.get("scored_pre_lockbox")
    days = [gates._day(x) for x in span] if isinstance(span, (list, tuple)) and len(span) == 2 else None
    if not days or days[1] != END or days[0] is None:
        raise PipelineError(f"{hyp_id}: scored_pre_lockbox must be [S*, {END!r}]; the card says {span!r}")
    first = days[0]
    try:
        session = cal.is_session(first)
    except Exception:  # noqa: BLE001 - outside the calendar
        session = False
    if not session or first < HISTORY_FROM:
        raise PipelineError(f"{hyp_id}: the first scored session {first} is not a session of the stock data (from "
                            f"{HISTORY_FROM})")
    try:
        gates.stock_halves(first)
    except ValueError as exc:
        raise PipelineError(f"{hyp_id}: {exc}") from exc
    try:
        hurdle = float(meta["t_hurdle"])
    except (TypeError, ValueError, KeyError) as exc:
        raise PipelineError(f"{hyp_id}: t_hurdle {meta.get('t_hurdle')!r} is not a number") from exc
    return first, hurdle, twin_setting(meta, hyp_id)


def twin_setting(meta: dict, hyp_id: str) -> dict:
    """The card's params.twins: {kind: spell_preserving_swap, n, seed} (twin j draws with default_rng(seed + [j]))."""
    tw = (meta.get("params") or {}).get("twins")
    if not isinstance(tw, Mapping) or tw.get("kind") != TWIN_KIND:
        raise PipelineError(f"{hyp_id}: params.twins must name kind {TWIN_KIND} (the card's G3 twin); the card says "
                            f"{tw!r}")
    n, seed = tw.get("n"), tw.get("seed")
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise PipelineError(f"{hyp_id}: params.twins.n must be a whole number of twins, not {n!r}")
    if not isinstance(seed, (list, tuple)) or not seed or not all(isinstance(x, int) and x >= 0 for x in seed):
        raise PipelineError(f"{hyp_id}: params.twins.seed must be a list of whole numbers, not {seed!r}")
    return {"kind": TWIN_KIND, "n": int(n), "seed": [int(x) for x in seed]}


def check_ls_noise() -> dict:
    """The long-short noise test's official result must exist and say ok (the card's Tombstone: the counted run waits
    for the stack noise test of this card's generator). PipelineError otherwise."""
    path = config.RESEARCH / "reports" / f"{LS_NOISE_REPORT}.json"
    try:
        rep = json.loads(path.read_text())
    except (OSError, ValueError):
        raise PipelineError(f"the long-short stack noise test has no result ({path.name}): run `qlab noise-test "
                            "--ls-stacks` first; the card waits for it (at most 5% of chance stacks may pass)") from None
    if not isinstance(rep, Mapping) or rep.get("official") is not True or rep.get("ok") is not True:
        got = (rep.get("official"), rep.get("ok")) if isinstance(rep, Mapping) else (None, None)
        raise PipelineError(f"the long-short stack noise test has not passed: {path.name} says official {got[0]!r}, ok "
                            f"{got[1]!r} (the official run of 200 chance stacks must say ok; otherwise the card waits "
                            "for the owner)")
    return rep


def guard() -> None:
    """Both noise-test conditions, checked before anything is recorded."""
    _fund_runner.check_v2_in_force()
    check_ls_noise()


def data_files() -> list[Path]:
    """The committed files whose content changes what the run computes: the corrections, the top-200 table, the member
    list and its known gaps, and the measured spreads. (H043 reads no SEC file: criterion (f).)"""
    return [league4.CORRECTIONS, stockdata.TOP_FILE, stockdata.COMPONENTS, stockdata.GAPS_FILE,
            stockdata.SPREAD_SUMMARY]


def check_data_committed() -> None:
    for path in data_files():
        if not Path(path).exists() or not cards.is_committed(path):
            raise PipelineError(f"{Path(path).name} is not committed: the commit proves the data came before the run")


def data_fingerprint(data, spreads: Path) -> str:
    """Short hash of every file the run read: the stock files, the top-200 table, the corrections and the cut spread
    table (league4.data_fingerprint), and the fifteen fund files and ^IRX (store.dataset_fingerprint)."""
    stock = league4.data_fingerprint(list(data.keys), HISTORY_FROM, END, Path(spreads))
    funds = store.dataset_fingerprint(sorted(FUNDS) + ["^IRX"])
    return hashlib.sha256(f"{stock}|{funds}".encode()).hexdigest()[:12]


def ls_costs(snapshot: Path) -> LSCosts:
    """R8's costs from the spreads measured up to 2021, written to `snapshot` and loaded from it."""
    return LSCosts.pre_lockbox(snapshot)


def window(data, first: str, end: str = END) -> tuple[int, int]:
    """(S*, last) as session indices of the data."""
    sessions = pd.DatetimeIndex(data.sessions)
    a = int(np.searchsorted(sessions.values, pd.Timestamp(first).to_datetime64()))
    b = int(np.searchsorted(sessions.values, pd.Timestamp(end).to_datetime64(), side="right")) - 1
    if a >= len(sessions) or str(sessions[a].date()) != str(pd.Timestamp(first).date()):
        raise PipelineError(f"{first} is not a session of the data")
    if b < 0 or str(sessions[b].date()) != str(pd.Timestamp(end).date()):
        raise PipelineError(f"the data do not reach {end} (last session {sessions[-1].date()})")
    return a, b


# ====================================================================================================== scoring
def held(stack, data, decisions, start: int) -> tuple[np.ndarray, np.ndarray]:
    nw, dw = stack.held_weights(data, decisions, start=start)
    return np.asarray(nw, dtype=float), np.asarray(dw, dtype=float)


def twin_test(stack, data, decisions, start: int, end: int, costs: LSCosts, actual_mean: float, n: int = 200,
              seed=(43, 0)) -> dict:
    """G3: the stack's mean daily net excess return against n spell-preserving twins, twin j drawn with
    numpy.random.default_rng([*seed, j]); p = (1 + the twins at or above it) / (n + 1)."""
    rngs = [np.random.default_rng([*map(int, seed), j]) for j in range(int(n))]
    batch = ls_twins.twin_decisions_many(decisions, data, rngs, start, end)
    means = np.empty(int(n))
    for j in range(int(n)):
        nw, dw = held(stack, data, batch[j], start)
        means[j] = run_ls(nw, dw, data, costs, start, end).mean
    days = 252
    return {"applicable": True, "kind": "spell-preserving random stocks (card H043)", "n_twins": int(n),
            "seed": [int(x) for x in seed], "actual_annual": float(actual_mean * days),
            "twin_mean_annual": float(means.mean() * days), "twin_p95_annual": float(np.percentile(means, 95) * days),
            "p_value": float((1 + int((means >= actual_mean).sum())) / (1 + int(n))),
            "percentile": float((means < actual_mean).mean() * 100.0), "spells": int(batch.spells),
            "dropped_spells_total": int(batch.dropped.sum()), "dropped_spells_max": int(batch.dropped.max()),
            "fallback_spells_total": int(batch.fallback.sum()),
            "twin_means_annual": [float(v * days) for v in means]}


def quick_evidence(res, first: str, end: str = END) -> dict:
    """What G1, G2, G4 (with cost_stress added), G5 and G8 read, without the trade table (for the noise test): the
    same definitions as qlab.stocks.metrics.summarize and stock_runner.slice_metrics."""
    from ..stocks.metrics import alpha_beta
    x = res.daily_excess
    arr = x.to_numpy(dtype=float)
    n = len(arr)
    by_year = x.groupby(x.index.year).apply(lambda s: float((1.0 + s).prod() - 1.0))
    active = by_year[by_year != 0]
    total = float(by_year.sum())
    alpha, beta, alpha_t = alpha_beta(arr, res.spy_excess.to_numpy(dtype=float))
    m = {"sessions": n, "years": round(n / config.TRADING_DAYS, 2), "first": str(res.days[0].date()),
         "last": str(res.days[-1].date()), "trades": int(res.n_trades),
         "mean_excess_annual": float(arr.mean() * config.TRADING_DAYS), "t_hac": stats.hac_tstat(arr),
         "sharpe": stats.sharpe(arr), "sr_daily": _sr_daily(arr),
         "by_year": {int(y): round(float(v), 5) for y, v in by_year.items()},
         "share_positive_years": float((active > 0).mean()) if len(active) else float("nan"),
         "top_year_share_of_pnl": float(by_year.max() / total) if total > 0 else float("nan"),
         "gross_mean_excess_annual": float(res.daily_gross_excess.mean() * config.TRADING_DAYS),
         "cost_annual": float(res.daily_cost.mean() * config.TRADING_DAYS),
         "exposure": float(res.exposure.mean()), "long_exposure": float(res.long_exposure.mean()),
         "short_exposure": float(res.short_exposure.mean()),
         "beta_spy": beta, "alpha_annual": alpha * config.TRADING_DAYS if np.isfinite(alpha) else float("nan"),
         "alpha_t": alpha_t}
    (h1_from, h1_to), (h2_from, h2_to) = gates.stock_halves(first)
    halves = {}
    for name, (a, b) in (("first_half", (h1_from, h1_to)), ("second_half", (h2_from, h2_to))):
        sl = x[(x.index >= pd.Timestamp(a)) & (x.index <= pd.Timestamp(b))]
        halves[name] = {"from": a, "to": b, "sessions": int(len(sl)),
                        "first": str(sl.index[0].date()) if len(sl) else None,
                        "last": str(sl.index[-1].date()) if len(sl) else None,
                        "mean_excess_annual": float(sl.mean() * config.TRADING_DAYS) if len(sl) else float("nan")}
    return {"first_scoreable": first, "metrics": m, "slices": halves,
            "alpha": {"alpha_annual": m["alpha_annual"], "alpha_t": alpha_t,
                      "betas": [round(float(beta), 3) if np.isfinite(beta) else float("nan")],
                      "benchmarks": list(BENCHMARKS)}}


def metrics(res) -> dict:
    """The stock metrics (qlab.stocks.metrics.summarize: the stock runner's definitions) and the long-short ones."""
    from ..stocks.metrics import summarize
    m = summarize(res)
    x = res.daily_excess.to_numpy(dtype=float)
    night, day = res.bps_per_segment_held()
    m.update({"sr_daily": _sr_daily(x), "long_exposure": float(res.long_exposure.mean()),
              "short_exposure": float(res.short_exposure.mean()),
              "trading_cost_annual": float(res.trading_cost.mean() * config.TRADING_DAYS),
              "borrow_fee_annual": float(res.borrow_fee.mean() * config.TRADING_DAYS),
              "bill_charge_annual": float(res.bill_charge.mean() * config.TRADING_DAYS),
              "bps_per_night_held": night, "bps_per_day_held": day,
              "stopped_holdings": len(res.stopped), "failed_holdings": sum(s["kind"] == "failed" for s in res.stopped),
              "rises_outside_universe": res.rises_outside_universe()})
    return m


def _trial_metrics(m: dict, **extra) -> dict:
    from .league import _clean
    return _clean({**{k: m.get(k) for k in TRIAL_KEYS}, **extra})


# ====================================================================================================== G0
def g0_points(decisions: dict, sessions, start: int, end: int, n_random: int = G0_RANDOM,
              seed: int = G0_SEED) -> list[int]:
    """The close of every decision session whose position is held in the window, n_random sessions of the window
    drawn with default_rng(seed), and the window's last session."""
    pts = {int(d.decide) for decs in decisions.values() for d in decs
           if int(d.trade) <= end and int(d.until) > start}
    rng = np.random.default_rng(seed)
    pts |= {int(v) for v in rng.integers(start, end + 1, size=int(n_random))}
    pts.add(int(end))
    return sorted(pts)


def _spoil(a: np.ndarray, start: int, name: str, mode: str, rng: np.random.Generator, gone) -> np.ndarray:
    """A copy of `a` (sessions first) with every row from `start` on corrupted (module docstring)."""
    out = np.array(a, copy=True)
    part = out[start:]
    if not part.size:
        return out
    kind = out.dtype.kind
    if kind == "b":                                      # has_bar: no daily bar where the values are blanked
        if mode == "blank":
            part[...] = False
        elif mode == "thin":
            part[gone] = False
        return out
    if kind != "f":                                      # whole numbers other than the known ones: left as they are
        return out
    # A blanked value is "no data": NaN for prices and returns, no volume, and for the event fields their no-event
    # values (split 1.0, dividend and spin-off 0.0), which LSData.validate() requires (the H043 build review's BLOCKER 1).
    blank = 1.0 if name == "split" else 0.0 if (name in VOLUME_FIELDS or name in EVENT_FIELDS) else np.nan
    if mode == "blank":
        part[...] = blank
        return out
    if name in EVENT_FIELDS:
        part[...] = np.where(part == 1.0, 2.0, 1.0) if name == "split" else np.where(part > 0, 0.0, 0.5)
    else:
        f = rng.uniform(0.5, 1.5, size=part.shape)
        part *= -f if name in RETURN_FIELDS else f
    if mode == "thin":
        part[gone] = blank
    return out


def corrupt(data, d: int, mode: str, rng: np.random.Generator):
    """A copy of the data with every value dated after session d corrupted (module docstring); the data are never
    changed. U, rank, sector and month_ranks are left alone."""
    if mode not in G0_MODES:
        raise ValueError(f"unknown corruption {mode!r}; known: {G0_MODES}")
    D = len(data.sessions)
    a = int(d) + 1
    gone = rng.random(max(D - a, 0)) < 0.5 if mode == "thin" else None    # the sessions thinning blanks
    changes = {}
    for f in dataclasses.fields(data):
        name = f.name
        if name in EXEMPT:
            continue
        v = getattr(data, name)
        if isinstance(v, np.ndarray) and v.ndim >= 1 and v.shape[0] == D:
            new = _spoil(v, a, name, mode, rng, gone)
        elif isinstance(v, Mapping) and name == "funds":
            new = {sym: {col: (_spoil(np.asarray(arr), a, col, mode, rng, gone)
                               if np.ndim(arr) >= 1 and np.shape(arr)[0] == D else arr)
                         for col, arr in cols.items()} for sym, cols in v.items()}
        else:
            continue
        changes[name] = new
    try:                                         # a fresh object: nothing derived from the real values is carried over
        return dataclasses.replace(data, **changes)
    except Exception:  # noqa: BLE001 - a container that refuses the corrupted values: set them on a shallow copy
        out = copy.copy(data)
        for name, value in changes.items():
            object.__setattr__(out, name, value)
        return out


def sleeve_targets(decisions: dict, betas: dict, sleeves: list, at: int, K: int) -> dict:
    """Each sleeve's R5 target weights in force at the open of session `at` (its latest decision with trade <= at <
    until, sized by the betas at that decision), and their netted sum at equal capital ("net")."""
    out, net = {}, np.zeros(K)
    share = 1.0 / max(len(sleeves), 1)
    for s in sleeves:
        w = np.zeros(K)
        live = [d for d in decisions.get(s, []) if int(d.trade) <= at < int(d.until)]
        if live and not live[-1].cash:
            d = live[-1]
            lg, sh = np.asarray(d.long, dtype=np.int64), np.asarray(d.short, dtype=np.int64)
            b = np.asarray(betas.get(int(d.decide), np.full(K, np.nan)), dtype=float)
            if len(lg) and len(sh):
                bl, bs = float(np.mean(b[lg])), float(np.mean(b[sh]))
                with np.errstate(all="ignore"):
                    gl, gs = bs / (bl + bs), bl / (bl + bs)
                w[lg] = gl / len(lg)
                w[sh] = -gs / len(sh)
        out[s] = w
        net += share * w
    out["net"] = net
    return out


def _same(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape:
        return False
    if a.dtype.kind in "fc" or b.dtype.kind in "fc":
        return bool(np.allclose(a, b, rtol=0.0, atol=1e-12, equal_nan=True))
    return bool(np.array_equal(a, b))


def _decision_change(base: dict, got: dict, d: int, sessions) -> str | None:
    for s, decs in base.items():
        mine = [x for x in decs if int(x.decide) <= d]
        theirs = [x for x in (got.get(s) or []) if int(x.decide) <= d]
        if len(mine) != len(theirs):
            return f"{s} has {len(theirs)} decisions up to it instead of {len(mine)}"
        for x, y in zip(mine, theirs):
            for name in ("decide", "trade", "until", "cash"):
                if getattr(x, name) != getattr(y, name):
                    return f"{s}'s decision of {sessions[int(x.decide)].date()}: {name} changed"
            for name in ("choice", "long", "short"):
                if not _same(getattr(x, name), getattr(y, name)):
                    return f"{s}'s decision of {sessions[int(x.decide)].date()}: its {name} changed"
    return None


def stack_decisions(stack, data, start: int | None = None) -> dict:
    """stack.decisions(data), asked for the window from `start` (S*) when the stack takes it (builder A's
    decisions(data, start=None) returns exactly the decisions held in the window); on corrupted data this keeps the
    window the baseline's even where the corruption would move the stack's own S*."""
    try:
        takes_start = "start" in inspect.signature(stack.decisions).parameters
    except (TypeError, ValueError):
        takes_start = False
    if takes_start and start is not None:
        return stack.decisions(data, start=int(start))
    return stack.decisions(data)


def _arrays(x) -> list:
    return [np.asarray(v, dtype=float) for v in x] if isinstance(x, (tuple, list)) else [np.asarray(x, dtype=float)]


def look_ahead(stack, data, decisions: dict, start: int, end: int, points: list[int] | None = None, modes=G0_MODES,
               seed: int = G0_SEED) -> dict:
    """G0, the scramble test on the daily path (module docstring): decisions() and targets() up to each tested point,
    never held_weights. Returns {ok, dates_tested, failures, ...}."""
    sessions = pd.DatetimeIndex(data.sessions)
    D, K = len(sessions), len(data.keys)
    pts = g0_points(decisions, sessions, start, end, seed=seed) if points is None else sorted(set(points))
    sleeves = list(stack.sleeve_ids)
    betas = stack.betas(data)
    has_targets = callable(getattr(stack, "targets", None))
    base_targets = _arrays(stack.targets(data, decisions)) if has_targets else []
    rng = np.random.default_rng(seed)
    failures: list[str] = []
    tested = 0
    for d in pts:
        if len(failures) >= G0_MAX_FAILURES:
            break
        tested += 1
        upto = min(d + 1, D - 1)                         # the next open is the last whose target the point decides
        base_t = sleeve_targets(decisions, betas, sleeves, d + 1, K)
        for mode in modes:
            where = f"{mode} after the close of {sessions[d].date()}"
            spoiled = corrupt(data, d, mode, rng)
            try:
                dec2 = stack_decisions(stack, spoiled, start)
                betas2 = stack.betas(spoiled)
                targets2 = _arrays(stack.targets(spoiled, dec2)) if has_targets else []
            except Exception as exc:  # noqa: BLE001 - what stops the stack here would stop it live
                failures.append(f"{where}: the stack failed with {type(exc).__name__}: {exc}"[:300])
                continue
            problem = _decision_change(decisions, dec2, d, sessions)
            if problem is None:
                for t, b in betas.items():
                    if int(t) <= d and not _same(b, betas2.get(t, np.full(K, np.nan))):
                        problem = f"the betas of {sessions[int(t)].date()} changed"
                        break
            if problem is None:
                got = sleeve_targets(dec2, betas2, sleeves, d + 1, K)
                for s, w in base_t.items():
                    if not _same(w, got[s]):
                        problem = f"the target weights in force from the next open changed ({s})"
                        break
            if problem is None and has_targets:
                if len(targets2) != len(base_targets):
                    problem = "targets() changed shape"
                for x0, x1 in zip(base_targets, targets2):
                    if problem is not None:
                        break
                    if x0.shape != x1.shape:
                        problem = f"targets() changed shape from {x0.shape} to {x1.shape}"
                        break
                    bad = ~np.isclose(x0[:upto + 1], x1[:upto + 1], rtol=0.0, atol=1e-12, equal_nan=True)
                    if bad.any():
                        t, k = (int(v[0]) for v in np.nonzero(bad.reshape(bad.shape[0], -1)))
                        problem = (f"targets() at the open of {sessions[t].date()} changed "
                                   f"(key {data.keys[k] if bad.ndim == 2 else k})")
            if problem is not None:
                failures.append(f"{where}: {problem}")
    return {"ok": not failures, "dates_tested": int(tested), "points": int(len(pts)), "modes": list(modes),
            "failures": failures, "seed": int(seed), "targets_compared": bool(has_targets),
            "checks": "decisions() (legs, choice sets, sessions, cash) and betas up to the point; targets() up to the "
                      "next open; each sleeve's R5 targets in force from the next open; never held_weights (R9 reads "
                      "ahead by design)"}


# ====================================================================================================== the sleeves
def standalone(params: dict, data, decisions: dict, sleeves: list, start: int, end: int, costs: LSCosts) -> list:
    """Each sleeve alone, at full capital (the stack with sleeves_used = [that sleeve]), with the baseline's own
    decisions, held from the baseline's S*: reported only, never a trial, never deciding."""
    rows = []
    for s in sleeves:
        try:
            sub = make_stack({**params, "sleeves_used": [s]})
            nw, dw = held(sub, data, {s: decisions[s]}, start)
            r = run_ls(nw, dw, data, costs, start, end)
            x = r.daily_excess.to_numpy(dtype=float)
            rows.append({"sleeve": s, "mean_excess_annual": float(x.mean() * config.TRADING_DAYS),
                         "gross_mean_excess_annual": float(r.daily_gross_excess.mean() * config.TRADING_DAYS),
                         "cost_annual": float(r.daily_cost.mean() * config.TRADING_DAYS),
                         "sharpe": stats.sharpe(x), "t_hac": stats.hac_tstat(x), "trades": int(r.n_trades),
                         "exposure": float(r.exposure.mean()),
                         "cash_decisions": int(sum(bool(d.cash) for d in decisions[s]
                                                   if int(d.trade) <= end and int(d.until) > start))})
        except Exception as exc:  # noqa: BLE001 - reported only: a sleeve that cannot run alone is said so
            rows.append({"sleeve": s, "error": f"{type(exc).__name__}: {exc}"[:200]})
    return rows


# ====================================================================================================== the run
def run_prelock(hyp_id: str, rerun: bool = False) -> dict:
    """The pre-lockbox run of a long-short stock card (module docstring). Refuses with PipelineError before anything
    is recorded unless every precondition holds; then records each trial as soon as its numbers exist, the verdict
    and the status, and writes research/reports/<id>/prelock.json, prelock.md and prelock_daily.csv."""
    card = cards.find(hyp_id)
    first, hurdle, tw = check_card(card)
    version = card_gates_version(card)
    if version != GATES_VERSION:
        raise PipelineError(f"{hyp_id}: a long-short stock card is judged by gates v2 only (its noise test calibrates "
                            f"v2); the card says {version}")
    guard()                                      # gates v2 in force AND the long-short noise test passed
    meta = card.meta
    params = dict(meta.get("params") or {})
    stack = make_stack(params)
    neighbours = [(nb, make_stack({**params, **(nb.get("params") or {})})) for nb in meta.get("neighbors") or []]
    code_sha = stock_runner.check_repository()
    check_data_committed()
    stock_runner.check_ledger()                  # before ledger.connect(), which would create a missing ledger
    con = ledger.connect()
    try:
        ledger.upsert_hypothesis(con, hyp_id, meta["title"], meta["family"], stock_runner._rel(card.path))
        had = con.execute("SELECT COUNT(*) FROM trials WHERE hyp_id=? AND kind IN ('baseline','rerun')",
                          (hyp_id,)).fetchone()[0]
        if had and not rerun:
            raise PipelineError(f"{hyp_id} already has a baseline run; see research/reports/{hyp_id}/")
        snapshot = _report_dir(hyp_id) / SPREADS_SNAPSHOT
        costs = ls_costs(snapshot)
        data = load_data(END)
        sessions = pd.DatetimeIndex(data.sessions)
        if not len(sessions) or sessions[-1] > pd.Timestamp(END) or str(sessions[0].date()) != HISTORY_FROM:
            raise PipelineError(f"the data must run from {HISTORY_FROM} to {END} and never later (they run from "
                                f"{sessions[0].date() if len(sessions) else '-'} to "
                                f"{sessions[-1].date() if len(sessions) else '-'})")
        start, end = window(data, first, END)
        s_star = int(stack.score_start(data))
        if s_star != start:
            raise PipelineError(f"{hyp_id}: the stack's S* is {sessions[s_star].date()}, but the card's "
                                f"scored_pre_lockbox starts {first}")
        fp = data_fingerprint(data, snapshot)
        common = dict(hyp_id=hyp_id, family=meta["family"], strategy=meta["strategy"], data_until=END,
                      data_fingerprint=fp, code_sha=code_sha, card_sha=card.sha())

        # the baseline: held weights, R8's costs, G0, the twins, doubled costs; a trial as soon as they exist
        decisions = stack_decisions(stack, data, start)
        nw, dw = held(stack, data, decisions, start)
        res = run_ls(nw, dw, data, costs, start, end)
        leak = look_ahead(stack, data, decisions, start, end)
        twins = twin_test(stack, data, decisions, start, end, costs, res.mean, n=tw["n"], seed=tw["seed"])
        stress = run_ls(nw, dw, data, costs.scaled(gates.COST_STRESS), start, end)
        m = metrics(res)
        stress_mean = float(stress.daily_excess.mean() * config.TRADING_DAYS)
        ledger.record_trial(con, kind="rerun" if had else "baseline", label="baseline", params=stack.params,
                            metrics=_trial_metrics(m, mean_at_double_cost=stress_mean, twin_p=twins["p_value"],
                                                   look_ahead_ok=leak["ok"]), **common)
        ev = {"first_scoreable": first, "metrics": m, "twins": twins,
              "cost_stress": {"mean_excess_annual": stress_mean,
                              "sharpe": stats.sharpe(stress.daily_excess.to_numpy(dtype=float))},
              "leak": leak}
        (h1_from, h1_to), (h2_from, h2_to) = gates.stock_halves(first)
        ev["slices"] = {"first_half": stock_runner.slice_metrics(res, h1_from, h1_to, nominal=True),
                        "second_half": stock_runner.slice_metrics(res, h2_from, h2_to, nominal=True)}
        beta = m.get("beta_spy")
        ev["alpha"] = {"alpha_annual": m.get("alpha_annual"), "alpha_t": m.get("alpha_t"),
                       "betas": [round(float(beta), 3) if beta is not None and np.isfinite(beta) else float("nan")],
                       "benchmarks": list(BENCHMARKS)}

        # the neighbours, on the same data and window; each a trial as soon as its numbers exist
        ev["neighbours"] = []
        for nb, st in neighbours:
            nd = stack_decisions(st, data, start)
            n_nw, n_dw = held(st, data, nd, start)
            r2 = run_ls(n_nw, n_dw, data, costs, start, end)
            x2 = r2.daily_excess.to_numpy(dtype=float)
            row = {"label": nb["label"], "params": dict(nb.get("params") or {}),
                   "mean_excess_annual": float(x2.mean() * config.TRADING_DAYS), "sharpe": stats.sharpe(x2),
                   "t_hac": stats.hac_tstat(x2), "trades": int(r2.n_trades), "years": round(len(x2) / 252, 2),
                   "first": str(r2.days[0].date()), "last": str(r2.days[-1].date()), "sr_daily": _sr_daily(x2)}
            ledger.record_trial(con, kind="neighbour", label=nb["label"], params=st.params,
                                metrics=_trial_metrics(row), **common)
            ev["neighbours"].append(row)

        # the rest of the evidence, the sleeves alone (reported only), the gates
        ppf = meta.get("post_publication_from")
        ev["slices"]["post_publication"] = None
        if ppf and pd.Timestamp(str(ppf)) <= pd.Timestamp(END) - pd.Timedelta(days=365):
            ev["slices"]["post_publication"] = stock_runner.slice_metrics(res, str(ppf), END)
        x = res.daily_excess.to_numpy(dtype=float)
        fam = [t.get("sr_daily") for t in ledger.family_trials(con, meta["family"]) if t.get("sr_daily") is not None]
        n_family, n_lab = ledger.count_trials(con, meta["family"]), ledger.count_trials(con)
        ev["dsr"] = {"family": stats.dsr(x, n_family, fam), "n_family": n_family,
                     "lab": stats.dsr(x, n_lab, None), "n_lab": n_lab}
        ev["bootstrap"] = stats.bootstrap_ci(x)
        ev["drawdown_1y"] = stats.bootstrap_max_drawdown(x, horizon=config.TRADING_DAYS)
        ev["psr"] = stats.psr(x)
        ev["standalone"] = standalone(params, data, decisions, list(stack.sleeve_ids), start, end, costs)
        g = gates.pre_lockbox_stocks(ev, hurdle, **gates_kwargs(version))
        verdict, failed = gates.verdict_pre_lockbox(g)
        ledger.record_verdict(con, hyp_id, "pre_lockbox", verdict, ledger_gates(g, version))
        ledger.set_status(con, hyp_id, verdict, "failed " + ", ".join(failed) if failed else
                          "all pre-lockbox gates passed; batch false-discovery check pending")

        turnover = float(res.turnover.sum())
        report = {"id": hyp_id, "title": meta["title"], "stage": "pre_lockbox", "tier": TIER, "run_at": ledger.now(),
                  "strategy": {"name": getattr(stack, "name", STRATEGY), "version": getattr(stack, "version", None),
                               "params": dict(getattr(stack, "params", params))},
                  "data": {"first": str(sessions[0].date()), "last": str(sessions[-1].date()), "fingerprint": fp,
                           "history_from": HISTORY_FROM, "scored_from": m.get("first"), "universe": UNIVERSE,
                           "keys": len(data.keys), "funds": list(FUNDS)},
                  "code_sha": code_sha, "card_sha": card.sha(),
                  "costs_bps_per_side": float(res.trading_cost.sum() / turnover * 1e4) if turnover > 0 else None,
                  "verdict": verdict, "failed_gates": failed, "gates": g, "evidence": ev, "gates_version": version,
                  "engine": ENGINE, "paper_trading": True, "n_twins": tw["n"], "twin_seed": tw["seed"],
                  "costs": costs.describe(), "halves": [list(h) for h in gates.stock_halves(first)],
                  "window": {"start": str(sessions[start].date()), "end": str(sessions[end].date()),
                             "sessions": int(end - start + 1)}}
        write_report(hyp_id, report)
        write_daily(hyp_id, res)
        return report
    finally:
        con.close()


def write_report(hyp_id: str, report: dict) -> None:
    from .runner import _clean
    d = _report_dir(hyp_id)
    rep = _clean(report)
    (d / "prelock.json").write_text(json.dumps(rep, indent=1))
    (d / "prelock.md").write_text(render_markdown(rep))


def write_daily(hyp_id: str, res) -> Path:
    """The window's daily results as research/reports/<id>/prelock_daily.csv: after and before costs, each cost, the
    exposures and the turnover."""
    frame = pd.DataFrame({"net_excess": res.daily_excess, "gross_excess": res.daily_gross_excess,
                          "cost": res.daily_cost, "trading_cost": res.trading_cost, "borrow_fee": res.borrow_fee,
                          "bill_charge": res.bill_charge, "long_exposure": res.long_exposure,
                          "short_exposure": res.short_exposure, "exposure": res.exposure, "turnover": res.turnover})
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
    return format(x, how) if math.isfinite(x) else "n/a"


def render_markdown(r: dict) -> str:
    """The plain-words page of the long-short stack's pre-lockbox report."""
    ev = r.get("evidence") or {}
    m = ev.get("metrics") or {}
    data = r.get("data") or {}
    strat = r.get("strategy") or {}
    costs = r.get("costs") or {}
    L = [f"# {r['id']}: {r.get('title', '')}", "",
         f"**Stage:** {str(r.get('stage', '')).replace('_', ' ')}  |  **Verdict:** {r.get('verdict')}"
         + (f" (failed {', '.join(r['failed_gates'])})" if r.get("failed_gates") else ""),
         f"**Evidence tier:** {r.get('tier', TIER)}. PAPER research: a backtest on past prices, not paper or live "
         "trading results. Long and short positions exist only in this simulation.",
         f"**Data:** each month's 200 most traded S&P 500 stocks ({data.get('keys', 'n/a')} stocks over the years), "
         f"daily bars from {data.get('history_from', HISTORY_FROM)}, fund series as signals only, scored from "
         f"{data.get('scored_from', 'n/a')} to {data.get('last', 'n/a')} (data {data.get('fingerprint', 'n/a')}). "
         f"**Rules:** `{strat.get('name')}` (card {r.get('card_sha')}, code {r.get('code_sha')}).",
         f"**Costs (R8):** each trade at the opening auction pays the stock's measured half-spread for its year (or "
         f"the nearest year measured up to 2021) plus 0.35 bp a side (conventions 1.4), "
         f"{_num(r.get('costs_bps_per_side'), '.2f')} bp a side on average here; shorts pay a borrow fee of "
         f"{_num(costs.get('borrow_fee_annual'), '.0%')} a year and earn no interest on their proceeds (both by "
         "calendar day, at night). **Twins:** "
         f"{r.get('n_twins', 'n/a')} spell-preserving random-stock twins (seeds {r.get('twin_seed')} + [j])."]
    L += gates_lines(r) + [""]
    L += ["## Gates", "", "| Gate | Question | Result | Needed | Pass |", "|---|---|---|---|---|"]
    for g in r.get("gates") or []:
        mark = "n/a" if g.get("passed") is None else ("yes" if g["passed"] else "**NO**")
        L.append(f"| {g.get('gate')} | {g.get('name')} | {g.get('value')} | {g.get('need')} | {mark} |")
    L += ["", "## Key numbers (after costs, in excess of the T-bill rate)", "",
          f"- Mean return {_pct(m.get('mean_excess_annual'))} a year (before costs "
          f"{_pct(m.get('gross_mean_excess_annual'))}; trading {_pct(m.get('trading_cost_annual'))}, borrow fee "
          f"{_pct(m.get('borrow_fee_annual'))}, no interest on short proceeds {_pct(m.get('bill_charge_annual'))} a "
          f"year), volatility {_pct(m.get('vol_annual'))}, Sharpe ratio {_f(m.get('sharpe'))}, t-statistic "
          f"{_f(m.get('t_hac'))}, over {m.get('sessions', 'n/a')} sessions ({m.get('first', 'n/a')} to "
          f"{m.get('last', 'n/a')}).",
          f"- On average {_pct(m.get('long_exposure'), 0)} of capital long and {_pct(m.get('short_exposure'), 0)} "
          f"short; {m.get('trades', 'n/a')} trades in {m.get('distinct_keys_traded', 'n/a')} stocks; "
          f"{_pct(m.get('win_rate'), 0)} winners. Worst drawdown {_pct(m.get('max_drawdown'), 1)}. At double trading "
          f"costs and borrow fee the mean was {_pct((ev.get('cost_stress') or {}).get('mean_excess_annual'))} a year.",
          f"- Holdings ended because a stock stopped trading: {m.get('stopped_holdings', 0)} "
          f"({m.get('failed_holdings', 0)} failures). Positions raised by netting in a stock outside the universe: "
          f"{m.get('rises_outside_universe', 'n/a')} (allowed, R7)."]
    tw = ev.get("twins") or {}
    if tw.get("applicable"):
        L.append(f"- Coin-flip twins (random stocks held in exactly the stack's pattern): the stack made "
                 f"{_pct(tw.get('actual_annual'))} a year; the average twin made {_pct(tw.get('twin_mean_annual'))} "
                 f"and the best 5% made {_pct(tw.get('twin_p95_annual'))} or more. It beat "
                 f"{_f(tw.get('percentile'), 1)}% of {tw.get('n_twins')} twins (p = {_f(tw.get('p_value'), 4)}). "
                 f"Spells dropped for want of an eligible stock: {tw.get('dropped_spells_total', 0)} in all.")
    alpha = ev.get("alpha") or {}
    L.append(f"- Against SPY (reported only): beta {_num((alpha.get('betas') or [None])[0], '.2f')}, alpha "
             f"{_pct(alpha.get('alpha_annual'))} a year (t = {_f(alpha.get('alpha_t'))}).")
    if ev.get("bootstrap"):
        b = ev["bootstrap"]
        L.append(f"- 95% range for the yearly mean from resampling: {_pct(b['mean_annual'][0])} to "
                 f"{_pct(b['mean_annual'][1])}; for the Sharpe ratio: {_f(b['sharpe'][0])} to {_f(b['sharpe'][1])}.")
    slices = ev.get("slices") or {}
    for key, label in (("first_half", "First half"), ("second_half", "Second half"),
                       ("post_publication", "After the source papers' samples")):
        sl = slices.get(key)
        if not sl:
            continue
        span = f" (fixed as {sl['from']} to {sl['to']})" if "from" in sl else ""
        if "mean_excess_annual" in sl:
            L.append(f"- {label}{span}, {sl.get('first')} to {sl.get('last')}: mean "
                     f"{_pct(sl.get('mean_excess_annual'))} a year, Sharpe {_f(sl.get('sharpe'))}, t "
                     f"{_f(sl.get('t_hac'))}.")
        else:
            L.append(f"- {label}{span}: only {sl.get('sessions', 0)} sessions, too few to summarise.")
    lk = ev.get("leak") or {}
    if lk:
        L.append(f"- Look-ahead test: {'passed' if lk.get('ok') else 'FAILED'} at {lk.get('dates_tested')} decision "
                 f"points, three corruptions each." + (" First failures: " + "; ".join(lk['failures'][:2])
                                                        if lk.get("failures") else ""))
    if ev.get("neighbours"):
        L += ["", "## Neighbouring settings (declared on the card before the run; metrics only)", "",
              "| Setting | Mean a year | Sharpe | t | Trades |", "|---|---|---|---|---|"]
        for n in ev["neighbours"]:
            L.append(f"| {n.get('label')} | {_pct(n.get('mean_excess_annual'))} | {_f(n.get('sharpe'))} | "
                     f"{_f(n.get('t_hac'))} | {n.get('trades')} |")
    if ev.get("standalone"):
        L += ["", "## Each sleeve alone (reported only, never deciding)", "",
              "| Sleeve | Mean a year | Before costs | Sharpe | t | Trades |", "|---|---|---|---|---|---|"]
        for s in ev["standalone"]:
            if "error" in s:
                L.append(f"| {s['sleeve']} | could not run alone: {s['error']} | | | | |")
            else:
                L.append(f"| {s['sleeve']} | {_pct(s.get('mean_excess_annual'))} | "
                         f"{_pct(s.get('gross_mean_excess_annual'))} | {_f(s.get('sharpe'))} | {_f(s.get('t_hac'))} | "
                         f"{s.get('trades')} |")
    if m.get("by_year"):
        L += ["", "## Year by year (net, excess)", "",
              " | ".join(f"{y}: {_num(v, '+.1%')}" for y, v in m["by_year"].items())]
    if r.get("fdr"):
        f = r["fdr"]
        L += ["", f"Batch check: p = {_f(f.get('p'), 4)}, Benjamini-Hochberg q = {_f(f.get('bh_q'), 3)}, Holm-adjusted "
                  f"p = {_f(f.get('holm_p'), 3)} across {f.get('batch_size')} hypotheses."]
    L += ["", "The card is judged once. If it passes, an independent audit comes next, then the lockbox and the ranks "
              "201-400 look, each only on the owner's yes (the card's Tombstone)."]
    return "\n".join(L) + "\n"
