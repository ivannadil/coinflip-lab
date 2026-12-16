"""The power check (loop v2: research/drafts/loop-v2/PLAN.md item 2, BUILD-SPEC.md part B). PAPER research only.

The question. If a card's edge were real, and as large as the card writer says the literature reports after
publication, how often would the card pass G2, G3 and G9 together on the lab's data? Below budget.POWER_MIN the data
cannot judge the idea, so no trial is spent on it (the runner refuses such a card: part C). The check can only stop a
test before it starts; it never passes one, and it changes no gate.

It never computes a card's returns on real market data. A fund card is checked on made-up prices only:
  1. The window: the card's panel exactly as the runner builds it (runner.make_strategy, runner.scored_panel up to
     config.VALIDATION_END, the card's benchmarks). Its prices are read only to be resampled.
  2. Each simulation draws whole sessions of that window, both segments and every price series together, with a
     stationary block bootstrap (mean block MEAN_BLOCK sessions, stats.stationary_bootstrap_indices), and rebuilds the
     prices from the real first opens. A session's high, low and unadjusted prices keep their real ratios to its open
     and close. No synthetic session ever takes the returns of its own real date (such a draw is drawn again). What is
     not a price of a series it resamples stays real: the calendar, VIX, the T-bill rate, volume, dividends (event
     dates) and data-only columns such as T10Y3M (a rate: the cache's manifest says it comes from FRED). This keeps
     volatility, fat tails and how the funds move together, and breaks any real link between dates and returns.
     Two more steps keep a rule from finding its own real result in the draws (BUILD-SPEC section 0; the lead's
     answers of 2026-12-16):
     - Nights and days get the same mean in the gate's own terms, in every draw and for every rule. The engine books a
       session's T-bill interest on its night (none on its day), so with the window's raw means m_n and m_d and the
       mean interest booked on a night r (from engine.segment_returns), each series' nights are shifted to average
       (m_n + m_d + r) / 2 and its days (m_n + m_d - r) / 2 (Window.target_night, Window.target_day): a night less
       its interest equals a day, and a session's mean is unchanged. Without it a night/day card finds the real
       overnight premium in every draw: on H001's window (SPY overnight, twins that compare the held nights with the
       days not held), draws with no planted edge beat the twins in 35 of 40. With raw means made equal instead, the
       nights trailed the days by the rate (about 2% a year there) and none of 100 such draws did: a bias, which the
       lead ruled out on 2026-12-16 (the check's forecast must match the gates' pass rate).
     - A rule that reads the prices it trades (its positions change from one draw to the next: reads_prices) also
       gets a random sign on each segment's move. Blocks of ten real sessions keep the order of moves inside each
       block, and with it the very pattern such a rule trades on. On H017's window (a Bollinger band rule), plain draws
       with no planted edge earned about 5% a year and beat the coin-flip twins in 24 of 30 draws, close to its counted
       run (4.58% a year, twins p 0.0035); draws of single sessions beat them in 2 of 30. So each segment's move takes
       a random sign around its kind's target mean (above), the same sign for every fund in the segment (draw_signs):
       sizes, calm and wild stretches, fat tails and co-movement stay; which way the next move goes no longer follows
       from the past. Calendar and event rules keep the plain draws.
  3. The card's own strategy chooses its positions on that synthetic panel.
  4. The planted edge is added afterwards to the synthetic returns of exactly the segments the rule holds, in proportion
     to the weight held, scaled so that the rule's extra P&L is edge_annual a year (costs are unchanged, because the
     positions are). The rule never sees it, and neither do its coin-flip twins: they choose their positions on the same
     panel the rule saw.
  5. The lab's engine runs those positions on the planted panel with the lab's costs, and the lab's own gate function
     (gates.pre_lockbox_funds) reads G1, G2 (the card's gate set and t hurdle), G3 (runner.twins of the card's own
     kind, N_TWINS twins for speed) and G9 (stats.dsr with the family's trials in the ledger plus the card's own: its
     baseline, its neighbours and any declared smoke runs).
A stock or long-short card is not simulated. Its answer is G9 alone, from its published Sharpe ratio after costs
(sharpe_annual) against the bar of BUILD-SPEC A2 on its own window: p_g9 = Phi((sharpe_annual - bar) * sqrt(years)),
and p_all = p_g9. As PLAN.md item 2 says (the owner's yes: "Stock cards on the 2017 to 2021 window get the G9 bar
alone"), its verdict is judgeable when p_all reaches budget.POWER_MIN. Its G1, G2 and G3 are not simulated (g1_ok is
None), and its counted run still applies every gate.

What it never does. It never opens the ledger for writing (it reads it with mode=ro, and refuses one that is missing or
holds no trial: a worktree or a copy would otherwise count nothing that came before). It writes no report and never
runs the engine on the real window. `qlab power CARD --refuse` appends a not-judgeable answer of a full check to
research/memory/not-judgeable.yaml (budget.NOT_JUDGEABLE_FILE), and nothing else: an entry is an idea, not a trial,
and it does not raise G9's bar for anyone.

The card file may be a draft that is not committed yet. It is read here without the new-card rules of cards.parse
(loop v2 part C), because a draft gets its power: block only from this check's answer.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import math
import os
import sqlite3
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats as sps

from .. import cal, config
from ..backtest import engine, metrics, stats
from ..backtest.engine import CostModel
from ..data.panel import Panel
from ..data.store import manifest as _manifest
from . import budget, cards, gates
from .ledger import count_trials, family_trials          # the two readers G9 needs; the ledger is opened read-only
from .runner import make_strategy, scored_panel, twins    # building blocks only

DEFAULT_SIMS = budget.FULL_CHECK_SIMS   # 200 simulations make a full check; fewer is a trial run, which never
                                        # enters the register and whose block a card cannot carry (cards.parse)
N_TWINS = 400                      # coin-flip twins a simulation (BUILD-SPEC B1: 400, for speed)
MEAN_BLOCK = 10.0                  # mean block length of the stationary bootstrap, in sessions
MAX_EDGE = budget.MAX_EDGE_ANNUAL  # 100% a year: a larger figure is a percent typed as a fraction, not a published edge
MAX_DRAWS = 100                    # attempts at a draw in which no session lands on its own real date
FUND_ENGINES = (None, "daily")     # the fund runner's engines (no `engine` field means the fund runner)
STOCK_ENGINES = ("stocks", "stocks_ls")
FUND_TWINS = ("shift", "custom", "paired_night_day")
STOCK_TWINS = ("stock_swap",)
DATA_ONLY_SOURCES = ("fred:",)     # manifest sources of data-only columns, which stay real (T10Y3M)
GATES_READ = ("G1", "G2", "G3", "G9")
REGISTER_FIELDS = ("date", "card", "title", "family", "edge_annual", "p_all", "p_g2", "p_g3", "p_g9", "reason",
                   "code_sha")


# ====================================================================================================== the engine
def run_backtest(w_night, w_day, panel, costs=None):
    """The lab's engine, qlab.backtest.engine.run_backtest, looked up at each call. Every run this module makes goes
    through here, so a test that guards the engine sees each one."""
    return engine.run_backtest(w_night, w_day, panel, costs)


@contextlib.contextmanager
def _twin_count(n: int):
    """runner.twins draws N_TWINS_SHIFT or N_TWINS_CUSTOM twins, read from its own module when called. The check asks it
    for n (BUILD-SPEC B1: 400, for speed) and puts the module's numbers back afterwards, even after an error."""
    mod = sys.modules[twins.__module__]
    old = (mod.N_TWINS_SHIFT, mod.N_TWINS_CUSTOM)
    mod.N_TWINS_SHIFT = mod.N_TWINS_CUSTOM = int(n)
    try:
        yield
    finally:
        mod.N_TWINS_SHIFT, mod.N_TWINS_CUSTOM = old


class _TwinsSee:
    """The card's strategy as runner.twins uses it here: its own coin-flip twins (null_weights) choose their positions
    on the synthetic panel the rule saw, without the planted edge, and are scored on the planted panel. Everything else
    is the strategy's own."""

    def __init__(self, strategy, seen: Panel):
        self._strategy = strategy
        self._seen = seen

    def __getattr__(self, name):
        if name in ("_strategy", "_seen") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self._strategy, name)

    def null_weights(self, panel, rng):
        return self._strategy.null_weights(self._seen, rng)


# ====================================================================================================== the window
@dataclass
class Window:
    """The card's real window, read only to be resampled. Arrays are (sessions, series) in `resampled` order."""
    panel: Panel
    resampled: list[str]           # price series rebuilt from resampled sessions
    kept: list[str]                # data-only series that stay real
    night: np.ndarray              # real night returns (row 0 has none)
    day: np.ndarray                # real day returns
    high: np.ndarray               # real high / open of each session
    low: np.ndarray                # real low / open
    factor: np.ndarray             # adjusted close / unadjusted close on each real date (dividends stay on their dates)
    first_open: np.ndarray         # the real first opens, where every synthetic path starts
    pool: np.ndarray               # the sessions a draw takes from: every resampled series has a night and a day
    mean_night: np.ndarray         # (resampled series,) the real mean night return over the pool (raw)
    mean_day: np.ndarray           # the real mean day return over the pool (raw)
    night_interest: float          # the mean T-bill interest the engine books on a night over the pool (none on a day)

    @property
    def target_night(self) -> np.ndarray:
        """The mean a draw gives each series' nights: (mean_night + mean_day + night_interest) / 2."""
        return (self.mean_night + self.mean_day + self.night_interest) / 2.0

    @property
    def target_day(self) -> np.ndarray:
        """The mean a draw gives each series' days: (mean_night + mean_day - night_interest) / 2. A night less its
        interest then equals a day, in the gate's own terms, and a session's mean is unchanged."""
        return (self.mean_night + self.mean_day - self.night_interest) / 2.0

    @property
    def shift_night(self) -> np.ndarray:
        """What a draw adds to each night move."""
        return self.target_night - self.mean_night

    @property
    def shift_day(self) -> np.ndarray:
        """What a draw adds to each day move, its high and its low: minus shift_night, so a session's drift stays."""
        return self.target_day - self.mean_day


def data_only(symbols) -> list[str]:
    """The panel's data-only columns, which the check keeps real: those whose stored source in the cache's manifest is a
    rate series (DATA_ONLY_SOURCES, today T10Y3M). Read-only."""
    try:
        man = _manifest()
    except (OSError, ValueError):
        man = {}
    return [s for s in symbols if str((man.get(s) or {}).get("source", "")).startswith(DATA_ONLY_SOURCES)]


def window_source(panel: Panel, keep_real=()) -> Window:
    """The window's real segment returns and ratios, as a draw needs them. ValueError, with a plain message, when a
    series to resample is not a price (a value at or below zero), has no first open, or the window has too few whole
    sessions to draw from."""
    keep = [s for s in panel.symbols if s in set(keep_real)]
    res = [s for s in panel.symbols if s not in set(keep)]
    if not res:
        raise ValueError("the window holds no price series to resample")
    f = panel.fields

    def arr(key: str) -> np.ndarray:
        return f[key][res].to_numpy(dtype=float)

    o, c, h, lo, raw_c = arr("o"), arr("c"), arr("h"), arr("l"), arr("raw_c")
    with np.errstate(invalid="ignore"):
        bad = [s for j, s in enumerate(res) if (o[:, j] <= 0).any() or (c[:, j] <= 0).any()]
    if bad:
        raise ValueError(f"{', '.join(bad)} has values at or below zero in the window, so it is not a price: the power "
                         "check cannot resample it (a data-only series must be marked as one in the cache's manifest)")
    missing = [s for j, s in enumerate(res) if not np.isfinite(o[0, j])]
    if missing:
        raise ValueError(f"{', '.join(missing)} has no open on the window's first session "
                         f"({panel.sessions[0].date()}), so its made-up prices have no real start")
    T = len(panel.sessions)
    night = np.full_like(o, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        night[1:] = o[1:] / c[:-1] - 1.0
        day = c / o - 1.0
        high, low, factor = h / o, lo / o, c / raw_c
    whole = np.isfinite(night).all(axis=1) & np.isfinite(day).all(axis=1)
    pool = np.flatnonzero(whole)
    if len(pool) < 2 or T < 3:
        raise ValueError(f"the window has {len(pool)} whole sessions to draw from: too few to resample")
    mean_night, mean_day = night[pool].mean(axis=0), day[pool].mean(axis=0)
    rf_seg = engine.segment_returns(panel, res)[1]          # the engine's own cash interest per segment (nights only)
    return Window(panel, res, keep, night, day, high, low, factor, o[0].copy(), pool, mean_night, mean_day,
                  float(rf_seg[0::2][pool].mean()))


def draw(win: Window, rng: np.random.Generator) -> np.ndarray:
    """One draw: for each session of the window, the real session whose returns it takes. Stationary blocks of mean
    length MEAN_BLOCK from the pool (stats.stationary_bootstrap_indices, joined end to end until every session has one).
    A draw in which any session lands on its own real date is drawn again, so no real return sits on its real date."""
    T, m = len(win.panel.sessions), len(win.pool)
    own = np.arange(T)
    for _ in range(MAX_DRAWS):
        parts, n = [], 0
        while n < T:
            part = stats.stationary_bootstrap_indices(m, MEAN_BLOCK, rng)
            parts.append(part)
            n += len(part)
        src = win.pool[np.concatenate(parts)[:T]]
        if not (src == own).any():
            return src
    raise RuntimeError(f"no draw in {MAX_DRAWS} attempts kept every session off its own date")


def draw_signs(T: int, rng: np.random.Generator) -> np.ndarray:
    """(T, 2) random signs, one for each session's night and one for its day, shared by every series in that segment."""
    return 2.0 * rng.integers(0, 2, size=(int(T), 2)) - 1.0


def synthetic(win: Window, src: np.ndarray, night_add: np.ndarray | None = None,
              day_add: np.ndarray | None = None, signs: np.ndarray | None = None) -> Panel:
    """The made-up panel of one draw: the same sessions and symbols as the window, each resampled series rebuilt from
    the drawn sessions' returns from its real first open. Every night move is shifted by win.shift_night and every day
    move (with its high and low) by win.shift_day, so that a series' nights average win.target_night and its days
    win.target_day: a night less the T-bill interest the engine books on it equals a day, a session's drift stays, and
    the real gap between nights and days, which a night-against-day rule would find in every draw, goes. With `signs`
    ((T, 2), from draw_signs), each segment's move also takes the sign given for its distance from its kind's target
    mean (every series in the segment the same sign): the size of each move, how the funds move together and when
    markets are calm or wild stay; which way the next move goes no longer follows from the past. A mirrored day
    mirrors its high and low as well. night_add and day_add, a planted edge, are added last.
    Session 0 has no night (no close before it in the window), as in the real window. Highs and lows keep the drawn
    session's ratios to the open (never inside the open and close), and unadjusted prices the real date's adjustment.
    Every other field, every kept series and the aux series are the window's own."""
    p = win.panel
    T, R = len(p.sessions), len(win.resampled)
    rn, rd = win.night[src] + win.shift_night, win.day[src] + win.shift_day
    up = win.high[src] - 1.0 + win.shift_day                      # the session's high and low, as returns from its open
    down = win.low[src] - 1.0 + win.shift_day
    if signs is not None:
        sn, sd, mn, md = signs[:, 0:1], signs[:, 1:2], win.target_night, win.target_day
        rn = mn + sn * (rn - mn)
        rd = md + sd * (rd - md)
        up, down = np.where(sd > 0, up, 2.0 * md - down), np.where(sd > 0, down, 2.0 * md - up)
    if night_add is not None:
        rn = rn + night_add
    if day_add is not None:
        rd = rd + day_add
    growth = np.ones((2 * T, R))
    growth[1::2] = 1.0 + rd
    growth[2::2] = 1.0 + rn[1:]
    level = win.first_open[None, :] * np.cumprod(growth, axis=0)
    o, c = level[0::2], level[1::2]
    h = np.fmax(o * (1.0 + up), np.fmax(o, c))
    lo = np.fmin(o * (1.0 + down), np.fmin(o, c))
    made = {"o": o, "h": h, "l": lo, "c": c, "raw_o": o / win.factor, "raw_c": c / win.factor}
    fields = {}
    for key, frame in p.fields.items():
        if key not in made:
            fields[key] = frame.copy()
            continue
        out = frame.to_numpy(dtype=float, copy=True)
        out[:, frame.columns.get_indexer(win.resampled)] = made[key]
        fields[key] = pd.DataFrame(out, index=frame.index, columns=frame.columns)
    return Panel(p.sessions.copy(), fields, {k: v.copy() for k, v in p.aux.items()})


def plant(win: Window, W: np.ndarray, symbols: list[str], edge_annual: float):
    """(night_add, day_add, k): the return added to each segment the rule holds, k times the absolute weight held, with
    k set so that the rule's extra P&L, sum(W * k|W|), is edge_annual a year over the window. W is the engine's (2T, N)
    weight table of `symbols`. ValueError when the rule holds a series the check keeps real."""
    T = len(win.panel.sessions)
    W = np.asarray(W, dtype=float)
    total = float((W * np.abs(W)).sum())
    years = T / config.TRADING_DAYS
    k = float(edge_annual) * years / total if total > 0 else 0.0
    seg = k * np.abs(W)
    night_add, day_add = np.zeros((T, len(win.resampled))), np.zeros((T, len(win.resampled)))
    for j, sym in enumerate(symbols):
        if not (W[:, j] != 0).any():
            continue
        if sym not in win.resampled:
            raise ValueError(f"the rule holds {sym}, a data-only series the check keeps real: no edge can be planted "
                             "on it without its real returns")
        r = win.resampled.index(sym)
        night_add[:, r] = seg[0::2, j]
        day_add[:, r] = seg[1::2, j]
    return night_add, day_add, k


def reads_prices(strategy, win: Window, seed: int = 0) -> bool:
    """True when the rule's positions change with the made-up prices: it reads the series the check resamples. Two
    draws of the plain resampling, positions only (no return is computed). A calendar or event rule, or one that reads
    only what stays real (VIX, rates, volume), gives the same positions on every draw."""
    rng = np.random.default_rng([int(seed), 1_000_003])
    a, b = synthetic(win, draw(win, rng)), synthetic(win, draw(win, rng))
    wa, wb = strategy.weights(a), strategy.weights(b)
    return any(not np.array_equal(x.reindex(a.sessions).fillna(0.0).to_numpy(dtype=float),
                                  y.reindex(b.sessions).fillna(0.0).to_numpy(dtype=float)) for x, y in zip(wa, wb))


def simulate_once(strategy, win: Window, src: np.ndarray, *, edge_annual: float, null_kind: str,
                  costs: CostModel | None = None, twin_seed: int = 3, signs: np.ndarray | None = None) -> dict:
    """One simulation: positions on the synthetic panel, the edge planted after them, the engine on the planted panel,
    and the card's twins. Returns every piece (the panels, both engine results, the metrics, the twins, k)."""
    costs = costs or CostModel()
    syn = synthetic(win, src, signs=signs)
    wn, wd = strategy.weights(syn)
    base = run_backtest(wn, wd, syn, costs)
    night_add, day_add, k = plant(win, base.W, list(base.symbols), edge_annual)
    planted = synthetic(win, src, night_add, day_add, signs=signs)
    res = run_backtest(wn, wd, planted, costs)
    if not np.array_equal(res.W, base.W):
        raise RuntimeError("the planted panel changed the positions the engine kept: the edge was not planted cleanly")
    m = metrics.summarize(res, costs)
    with _twin_count(N_TWINS):
        tw = twins(_TwinsSee(strategy, syn), planted, res, null_kind, costs, seed=int(twin_seed))
    return {"synthetic": syn, "planted": planted, "base": base, "result": res, "metrics": m, "twins": tw, "k": k,
            "night_add": night_add, "day_add": day_add, "src": src, "signs": signs}


def read_gates(m: dict, tw: dict, x: np.ndarray, *, n_family: int, family_sharpes: list[float], t_hurdle: float,
               gates_version: str) -> dict[str, bool]:
    """G1, G2, G3 and G9 of one simulation, read by the lab's own gate function (gates.pre_lockbox_funds under the
    card's gate set) from its synthetic metrics, its twins and its deflated Sharpe ratio. No other gate is read."""
    d = stats.dsr(x, int(n_family), list(family_sharpes))
    ev = gates._placeholder_ev(metrics=m, twins=tw, dsr={"family": d, "n_family": int(n_family), "lab": d,
                                                          "n_lab": int(n_family)})
    got = {g["gate"]: g["passed"] for g in gates.pre_lockbox_funds(ev, float(t_hurdle), gates_version)}
    return {code: bool(got[code]) for code in GATES_READ}


def g1_passes(trades: float, years: float, t_hurdle: float, gates_version: str) -> bool:
    """G1 as the gate reads it, for a trade count and a length in years."""
    base = gates._placeholder_ev()["metrics"]
    ev = gates._placeholder_ev(metrics={**base, "trades": trades, "years": years})
    g1 = next(g for g in gates.pre_lockbox_funds(ev, float(t_hurdle), gates_version) if g["gate"] == "G1")
    return bool(g1["passed"])


def simulate(strategy, win: Window, *, null_kind: str, gates_version: str, t_hurdle: float, n_family: int,
             family_sharpes: list[float], edge_annual: float, sims: int = DEFAULT_SIMS, seed: int = 0,
             costs: CostModel | None = None, random_signs: bool = False) -> dict:
    """The simulation core: `sims` simulations of one window, each drawn from numpy.random.default_rng([seed, i]) (so a
    smaller run is the start of a larger one with the same seed). random_signs: each segment's move also gets a random
    sign (synthetic, draw_signs), for a rule that reads the prices it trades. Returns the share passing each gate,
    p_all (G2, G3 and G9 together), the median trade count, the years and g1_ok, plus one row a simulation."""
    costs = costs or CostModel()
    T = len(win.panel.sessions)
    rows = []
    for i in range(int(sims)):
        rng = np.random.default_rng([int(seed), i])
        src = draw(win, rng)
        signs = draw_signs(T, rng) if random_signs else None
        twin_seed = int(rng.integers(2**31 - 1))
        one = simulate_once(strategy, win, src, edge_annual=edge_annual, null_kind=null_kind, costs=costs,
                            twin_seed=twin_seed, signs=signs)
        m = one["metrics"]
        g = read_gates(m, one["twins"], one["result"].daily_excess.to_numpy(), n_family=n_family,
                       family_sharpes=family_sharpes, t_hurdle=t_hurdle, gates_version=gates_version)
        rows.append({"i": i, "trades": int(m["trades"]), "years": float(m["years"]),
                     "mean_excess_annual": float(m["mean_excess_annual"]), "t_hac": float(m["t_hac"]),
                     "twin_p": one["twins"].get("p_value"), "k": one["k"], **g,
                     "all": g["G2"] and g["G3"] and g["G9"]})
    share = {code: float(np.mean([r[code] for r in rows])) for code in GATES_READ}
    trades = float(np.median([r["trades"] for r in rows]))
    years = float(rows[0]["years"])
    return {"p_g1": share["G1"], "p_g2": share["G2"], "p_g3": share["G3"], "p_g9": share["G9"],
            "p_all": float(np.mean([r["all"] for r in rows])), "trades_median": trades, "years": years,
            "g1_ok": g1_passes(trades, years, t_hurdle, gates_version), "rows": rows}


# ====================================================================================================== G9's bar
def g9_bar(sessions: int, n_trials: int, family_sharpes) -> float:
    """BUILD-SPEC A2: the smallest annual Sharpe ratio whose deflated Sharpe ratio reaches DSR_MIN (0.95) for normal
    returns over `sessions` sessions, with n_trials trials in the family. One implementation, failures.g9_bar, serves
    this check and the scorecard (B1: "import it from failures.py if that file exists")."""
    from .failures import g9_bar as bar
    T = int(sessions)
    if T < 2:
        raise ValueError(f"G9's bar needs at least two sessions, not {sessions!r}")
    return bar(T, int(n_trials), [float(s) for s in (family_sharpes or [])])


# ====================================================================================================== reading inputs
def read_card(card) -> cards.Card:
    """The card as the check reads it: a Card, or the path of a card file (a draft is fine). Its YAML header must hold
    the fields every card has (cards.REQUIRED) and a gate set cards.gates_version accepts. The new-card rules of loop v2
    (a power: block, a listed family) are not asked here: a draft gets its power: block from this check. ValueError
    with a plain message when the file cannot be read."""
    if isinstance(card, cards.Card):
        return card
    if card is None:
        raise ValueError("no card given: name a card file")
    path = Path(card)
    try:
        text = path.read_text()
        if not text.startswith("---"):
            raise ValueError("no YAML header (the file must start with ---)")
        _, header, body = text.split("---", 2)
        meta = yaml.safe_load(header)
        if not isinstance(meta, dict):
            raise ValueError("its YAML header is not a set of fields")
        missing = [k for k in cards.REQUIRED if k not in meta]
        if missing:
            raise ValueError(f"missing fields {missing}")
        cards.gates_version(meta)
    except Exception as exc:  # noqa: BLE001 - any failure to read is the same refusal
        raise ValueError(f"cannot read the card {path}: {exc}") from None
    return cards.Card(path, meta, body.strip())


def _number(what: str, value, low: float | None = None, high: float | None = None) -> float:
    if value is None:
        raise ValueError(f"the {what} is missing")
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError(f"the {what} must be a number, not {value!r}")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"the {what} must be a finite number, not {value!r}")
    if low is not None and v < low:
        raise ValueError(f"the {what} must be at least {low}, not {value!r}")
    if high is not None and v > high:
        raise ValueError(f"the {what} must be at most {high}, not {value!r}")
    return v


def _whole(what: str, value, low: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or int(value) < low:
        raise ValueError(f"{what} must be a whole number of at least {low}, not {value!r}")
    return int(value)


def edge(edge_annual) -> float:
    """The edge as the check takes it: a fraction a year (0.02 is 2% a year), from 0 to MAX_EDGE (100% a year: a larger
    figure is a percent typed as a fraction, never a published edge). ValueError otherwise, and when it is missing."""
    return _number("edge (edge_annual: the extra return a year over the coin-flip twins after costs, as a fraction a "
                   "year, 0.02 for 2%)", edge_annual, 0.0, MAX_EDGE)


def ledger_family(family: str, ledger=None) -> tuple[int, list[float], Path]:
    """(the family's trials in the ledger, their recorded sr_daily values, the ledger's path), read with mode=ro through
    ledger.count_trials and ledger.family_trials: the rows run_prelock reads. ValueError when the ledger is missing,
    unreadable or holds no trial at all (a new, empty ledger beside a worktree or a copy counts nothing that came
    before, and would make G9's bar look lower than it is)."""
    path = Path(ledger) if ledger is not None else Path(config.DB_PATH)
    where = "pass --ledger with the lab's own ledger (var/lab.db in the lab's folder), or a read-only copy of it"
    if not path.is_file():
        raise ValueError(f"no research ledger at {path}: {where}")
    try:
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=10)
        try:
            con.row_factory = sqlite3.Row
            n_lab = count_trials(con)
            n = count_trials(con, family)
            rows = family_trials(con, family)
        finally:
            con.close()
        sharpes = [float(t["sr_daily"]) for t in rows if t.get("sr_daily") is not None]
    except (sqlite3.Error, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"cannot read the research ledger {path} ({exc}): {where}") from None
    if not n_lab:
        raise ValueError(f"the research ledger {path} holds no trial: {where}")
    return int(n), sharpes, path


def _rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path(config.ROOT).resolve()))
    except ValueError:
        return str(path)


def _pct(v, digits: int = 0) -> str:
    return "n/a" if v is None else f"{v:.{digits}%}"


# ====================================================================================================== the check
def check(card, edge_annual, sims: int = DEFAULT_SIMS, seed: int = 0, ledger=None, *, sharpe_annual=None) -> dict:
    """The power check of one card (module docstring; BUILD-SPEC B1). `card` is a card file's path (a draft is fine)
    or a Card; edge_annual is the extra return a year that the rule's timing earns over its coin-flip twins after the
    lab's costs, as a fraction (0.02 is 2% a year): the card writer's conversion of the literature's figure, never a
    lab result. A stock or long-short card takes sharpe_annual, its published Sharpe ratio after costs, instead (or the
    card's own power: sharpe_annual). `ledger` is the research ledger G9's family is read from (default
    config.DB_PATH), read-only. Deterministic for a given seed.

    ValueError, with a plain message, when the edge (or a stock card's Sharpe ratio) is missing or not believable, the
    card cannot be read, its engine is unknown, its twin kind is not one the check simulates, or the ledger cannot be
    read."""
    c = read_card(card)
    meta = c.meta
    kind_engine, null = meta.get("engine"), meta.get("null")
    stock = kind_engine in STOCK_ENGINES or null in STOCK_TWINS
    if not stock and kind_engine not in FUND_ENGINES:
        raise ValueError(f"unknown engine {kind_engine!r}: the power check knows the fund runner (no engine, or "
                         f"'daily') and the stock cards {list(STOCK_ENGINES)}")
    if not stock and null not in FUND_TWINS:
        raise ValueError(f"the power check simulates fund cards whose coin-flip twins are {list(FUND_TWINS)}; this "
                         f"card's twin kind is {null!r}")
    version = cards.gates_version(meta)
    try:
        t_hurdle = float(meta["t_hurdle"])
        if not math.isfinite(t_hurdle):
            raise ValueError("not finite")
    except (TypeError, ValueError):
        raise ValueError(f"cannot read the card {c.path}: t_hurdle {meta.get('t_hurdle')!r} is not a number") from None
    family = meta.get("family")
    if not isinstance(family, str) or not family.strip():
        raise ValueError(f"cannot read the card {c.path}: its family is missing")
    sims = _whole("sims", sims, 1)
    seed = _whole("seed", seed, 0)
    if stock:
        if sharpe_annual is None:
            sharpe_annual = _from_card(c, "sharpe_annual")
        sharpe = _number("published Sharpe ratio after costs (sharpe_annual, a stock card's input)", sharpe_annual)
        edge_value = None if edge_annual is None else edge(edge_annual)
    else:
        edge_value, sharpe = edge(edge_annual), None
    try:
        neighbours = len(meta.get("neighbors") or [])
        prior = int(meta.get("prior_trials") or 0)
    except (TypeError, ValueError):
        raise ValueError(f"cannot read the card {c.path}: its neighbors and prior_trials must be a list and a "
                         "count") from None
    own = 1 + neighbours + prior
    n_before, fam_sharpes, ledger_path = ledger_family(family, ledger)
    n_family = n_before + own
    common = {"card": _rel(c.path), "title": meta.get("title"), "family": family, "engine": kind_engine, "null": null,
              "gates_version": version, "t_hurdle": t_hurdle, "edge_annual": edge_value, "sims": sims, "seed": seed,
              "n_family": n_family, "n_family_in_ledger": n_before, "card_trials": own,
              "family_sharpes": len(fam_sharpes), "ledger": str(ledger_path), "threshold": budget.POWER_MIN,
              "paper": True}
    if stock:
        return _stock(c, meta, common, sharpe, n_family, fam_sharpes)

    try:
        strategy = make_strategy(c)
    except Exception as exc:  # noqa: BLE001 - an unknown strategy or parameters it refuses
        raise ValueError(f"cannot read the card {c.path}: its strategy {meta.get('strategy')!r} cannot be built with "
                         f"its params ({type(exc).__name__}: {exc})") from None
    benchmarks = list(meta.get("benchmarks") or strategy.symbols)
    strategy, panel = scored_panel(strategy, benchmarks, config.VALIDATION_END)
    win = window_source(panel, data_only(panel.symbols))
    signed = reads_prices(strategy, win, seed)
    out = simulate(strategy, win, null_kind=null, gates_version=version, t_hurdle=t_hurdle, n_family=n_family,
                   family_sharpes=fam_sharpes, edge_annual=edge_value, sims=sims, seed=seed, random_signs=signed)
    judgeable = out["p_all"] >= budget.POWER_MIN and out["g1_ok"]
    first, last = str(panel.sessions[0].date()), str(panel.sessions[-1].date())
    reason = _reason(out["p_all"], out["g1_ok"], out["trades_median"], out["years"], sims, seed)
    signs = (" and, because the rule reads the prices it trades, gives each segment's move a random sign around that "
             "target (so the rule's own real pattern in the order of moves is gone)") if signed else ""
    method = (f"On made-up prices only: each of {sims} simulations draws whole sessions of the card's own window "
              f"({first} to {last}) in stationary blocks of about {MEAN_BLOCK:.0f} sessions, every fund together and "
              f"never on its own date, moves each fund's nights and days to means that match after the night's T-bill "
              f"interest (a session's drift stays, the real night-against-day gap goes){signs}, rebuilds the prices "
              f"from the real first opens (calendar, VIX, rates, volume, dividends and data-only series kept real), "
              f"lets the card's rule choose its positions, "
              f"then adds {edge_value:.2%} a year to the returns of exactly the segments it holds (in proportion to "
              f"the weight held) and scores G2, G3 ({N_TWINS} {null} twins) and G9 ({n_family} trials in {family}) "
              f"with the lab's engine, costs and gate code; no real return of the rule is computed.")
    return {**common, "simulated": True, "sharpe_annual": None, "window": [first, last],
            "sessions": int(len(panel.sessions)), "years": out["years"], "p_g1": out["p_g1"], "p_g2": out["p_g2"],
            "p_g3": out["p_g3"], "p_g9": out["p_g9"], "p_all": out["p_all"], "trades_median": out["trades_median"],
            "g1_ok": bool(out["g1_ok"]), "twins": N_TWINS, "mean_block": MEAN_BLOCK, "kept_real": list(win.kept),
            "reads_prices": signed, "random_signs": signed,
            "method": method, "verdict": "judgeable" if judgeable else "not_judgeable", "reason": reason}


def _reason(p_all: float, g1_ok, trades, years, sims, seed) -> str:
    parts = []
    if p_all >= budget.POWER_MIN:
        parts.append(f"p_all {p_all:.2f} is at or above the threshold {budget.POWER_MIN:.2f}")
    else:
        parts.append(f"p_all {p_all:.2f} is below the threshold {budget.POWER_MIN:.2f}")
    if g1_ok is None:
        parts.append("G1 is not checked for a stock card (its counted run still applies every gate)")
    elif g1_ok:
        parts.append(f"G1 holds (median {trades:.0f} trades over {years:.1f} years)")
    else:
        parts.append(f"G1 fails (median {trades:.0f} trades over {years:.1f} years; it needs {gates.MIN_TRADES} trades "
                     f"and {gates.MIN_YEARS:.0f} years)")
    tail = f" ({sims} simulations, seed {seed})" if sims else ""
    return "; ".join(parts) + tail


def _stock(c: cards.Card, meta: dict, common: dict, sharpe: float, n_family: int, fam_sharpes: list[float]) -> dict:
    """A stock or long-short card: G9 alone, analytically, on the card's own window (scored_pre_lockbox)."""
    span = meta.get("scored_pre_lockbox")
    try:
        if not isinstance(span, (list, tuple)) or len(span) != 2:
            raise ValueError("not a pair of dates")
        first, last = (pd.Timestamp(str(x)).normalize() for x in span)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"cannot read the card {c.path}: a stock card's window is its scored_pre_lockbox, [first "
                         f"session, last session], and it says {span!r} ({exc})") from None
    if last > pd.Timestamp(config.VALIDATION_END) or first > last:
        raise ValueError(f"cannot read the card {c.path}: its window {span!r} must end by {config.VALIDATION_END}")
    sessions = len(cal.sessions(first, last))
    bar = g9_bar(sessions, n_family, fam_sharpes)
    years = sessions / config.TRADING_DAYS
    p_g9 = float(sps.norm.cdf((sharpe - bar) * math.sqrt(years)))
    reason = (f"G9 alone: {p_g9:.2f} chance that a published Sharpe ratio of {sharpe:.2f} after costs clears G9's bar "
              f"of {bar:.2f} over {sessions} sessions; " + _reason(p_g9, None, None, None, 0, 0))
    method = (f"Not simulated: G1, G2 and G3 were not simulated for this stock card, and its counted run still applies "
              f"every gate. G9 alone, analytically (PLAN.md item 2): p_g9 = p_all = Phi((sharpe_annual - bar) * "
              f"sqrt(years)) with sharpe_annual {sharpe:.2f} (the published figure after costs, never a lab result) "
              f"and bar {bar:.2f}, the smallest annual Sharpe ratio whose deflated Sharpe ratio reaches "
              f"{gates.DSR_MIN} for normal returns with {n_family} trials in {common['family']} over the card's own "
              f"{sessions} sessions ({years:.2f} years).")
    return {**common, "simulated": False, "sharpe_annual": sharpe, "window": [str(first.date()), str(last.date())],
            "sessions": sessions, "years": years, "g9_bar": bar, "p_g1": None, "p_g2": None, "p_g3": None,
            "p_g9": p_g9, "p_all": p_g9, "trades_median": None, "g1_ok": None, "twins": None, "mean_block": None,
            "kept_real": [], "method": method, "reason": reason,
            "verdict": "judgeable" if p_g9 >= budget.POWER_MIN else "not_judgeable"}


# ====================================================================================================== the register
def _read_register(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise ValueError(f"the register {path} is not readable YAML ({exc}); nothing written") from None
    if not isinstance(data, dict) or "refused" not in data:
        raise ValueError(f"the register {path} must hold `refused:` and its list of entries; nothing written")
    entries = data["refused"]
    if entries is None:
        return []
    if not isinstance(entries, list):
        raise ValueError(f"the register {path}: `refused` is not a list; nothing written")
    return entries


def entry(result: dict, today=None) -> dict:
    """The register's entry for a not-judgeable answer: exactly REGISTER_FIELDS (BUILD-SPEC B4)."""
    day = today if today is not None else _dt.date.today()
    day = day.isoformat() if hasattr(day, "isoformat") else str(day)

    def p(key):
        v = result.get(key)
        return None if v is None else round(float(v), 4)

    return {"date": day, "card": result.get("card"), "title": result.get("title"), "family": result.get("family"),
            "edge_annual": result.get("edge_annual"), "p_all": p("p_all"), "p_g2": p("p_g2"), "p_g3": p("p_g3"),
            "p_g9": p("p_g9"), "reason": result.get("reason"), "code_sha": cards.code_sha()}


def refuse(result: dict, path=None, today=None) -> dict:
    """Append the idea to the register of refused ideas (budget.NOT_JUDGEABLE_FILE, or `path`) when the answer is
    not_judgeable. Nothing is written for a judgeable answer, or for a trial run of fewer than DEFAULT_SIMS simulations
    (build lesson 7: a smoke run never writes an official file). The register is append-only: the entries already
    there are kept exactly, the file is replaced in one step, and it is read back before this returns. Nothing goes to
    the ledger. Returns {"written": bool, "entry": the entry or None, "path": str, "message": plain words}."""
    target = Path(path) if path is not None else Path(budget.NOT_JUDGEABLE_FILE)
    shown = _rel(target)
    if result.get("verdict") != "not_judgeable":
        return {"written": False, "entry": None, "path": str(target),
                "message": f"judgeable: nothing written to {shown}"}
    if result.get("simulated", True) and int(result.get("sims") or 0) < DEFAULT_SIMS:
        return {"written": False, "entry": None, "path": str(target),
                "message": (f"not recorded: a trial run of {result.get('sims')} simulations; the register takes only a "
                            f"full check of at least {DEFAULT_SIMS} simulations (run again without --sims)")}
    old = _read_register(target)
    new = entry(result, today)
    text = yaml.safe_dump({"refused": [*old, new]}, sort_keys=False, allow_unicode=True, width=120)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    back = _read_register(target)
    if back[:len(old)] != old or back[len(old):] != [new]:
        raise RuntimeError(f"the register {target} did not read back as its old entries plus the new one")
    return {"written": True, "entry": new, "path": str(target),
            "message": f"recorded in {shown} as entry {len(back)} (an idea, not a trial: nothing goes to the ledger)"}


# ====================================================================================================== the command
def render(r: dict) -> str:
    """The plain-words answer the command prints."""
    head = (f"PAPER research. The power check of {r['card']} ({r.get('title')}): made-up prices only; no real return "
            f"of the rule was computed." if r.get("simulated") else
            f"PAPER research. The power check of {r['card']} ({r.get('title')}): worked out from its published Sharpe "
            f"ratio; nothing was simulated and no real return of the rule was computed.")
    if r.get("simulated"):
        hurdle = f" with t at or above {r['t_hurdle']:.1f}" if r["gates_version"] == "v1" else ""
        L = [head,
             f"If its edge were real at {r['edge_annual']:.2%} a year over its coin-flip twins after costs (the card "
             f"writer's figure, not a lab result), it would pass, in {r['sims']} simulations (seed {r['seed']}):",
             f"  G2, positive after costs{hurdle} (gates {r['gates_version']}): {_pct(r['p_g2'])}",
             f"  G3, beats its {r['null']} twins (p at most {gates.TWIN_P}, {r['twins']} twins): {_pct(r['p_g3'])}",
             f"  G9, deflated Sharpe ratio at least {gates.DSR_MIN} ({r['n_family']} trials in {r['family']}): "
             f"{_pct(r['p_g9'])}",
             f"  all three together (p_all): {_pct(r['p_all'])}",
             f"  G1, enough history: median {r['trades_median']:.0f} trades over {r['years']:.1f} years: "
             f"{'ok' if r['g1_ok'] else 'NOT ok'}"]
    else:
        L = [head, f"A stock card: G1, G2 and G3 were not simulated (its counted run still applies every gate). G9 "
                   f"alone, from its published Sharpe ratio after costs of {r['sharpe_annual']:.2f} against a bar of "
                   f"{r['g9_bar']:.2f}: p_g9 = p_all = {_pct(r['p_all'])}."]
    needs = " and G1" if r.get("simulated") else ": the G9 bar alone, PLAN.md item 2"
    L += [f"Verdict: {r['verdict'].replace('_', ' ')} (needs p_all at least {r['threshold']:.0%}{needs}). "
          f"{r['reason']}.",
          f"Window {r['window'][0]} to {r['window'][1]}; family {r['family']} ({r['n_family_in_ledger']} trials in the "
          f"ledger, plus {r['card_trials']} for this card); ledger read-only: {r['ledger']}.",
          f"Method: {r['method']}"]
    return "\n".join(L)


def power_block(r: dict, today=None) -> str:
    """The answer as the card's power: block (BUILD-SPEC C2), ready to paste into the card's header: checked_on, sims,
    p_all, verdict, edge_annual as a fraction a year (a fund card) or sharpe_annual (a stock card), and source left
    empty, with a comment: cards.parse refuses the block while source is empty, until the literature note is filled
    in. The date is written as the cards write theirs (quoted, like registered:)."""
    day = today if today is not None else _dt.date.today()
    day = day.isoformat() if hasattr(day, "isoformat") else str(day)
    sims = int(r["sims"]) if r.get("simulated") else 0          # a stock card's answer is worked out, not simulated
    block = {"checked_on": day, "sims": sims, "p_all": round(float(r["p_all"]), 4), "verdict": r["verdict"]}
    if r.get("simulated"):
        block["edge_annual"] = float(r["edge_annual"])
    else:
        block["sharpe_annual"] = float(r["sharpe_annual"])
    block["source"] = ""
    unit = ("edge_annual is a fraction a year: 0.02 is 2%" if r.get("simulated")
            else "sharpe_annual is the published Sharpe ratio after costs")
    return (f"# The card's power: block, to paste into its header ({unit}).\n"
            "# cards.parse refuses it while source is empty: fill in the literature note the figure comes from.\n"
            + yaml.safe_dump({"power": block}, sort_keys=False, default_flow_style=False))


def _from_card(card: cards.Card, key: str):
    block = card.meta.get("power")
    return block.get(key) if isinstance(block, dict) else None


def cmd_power(args) -> int:
    try:
        card = read_card(args.card)
        if args.edge is not None:
            edge_annual, said = _number("edge (--edge, percent a year)", args.edge) / 100.0, "--edge"
        else:
            edge_annual, said = _from_card(card, "edge_annual"), "the card's power: edge_annual"
        sharpe = args.sharpe if args.sharpe is not None else _from_card(card, "sharpe_annual")
        result = check(card, edge_annual, sims=args.sims, seed=args.seed, ledger=args.ledger, sharpe_annual=sharpe)
    except ValueError as exc:
        print(f"qlab power: refused: {exc}")
        return 2
    except RuntimeError as exc:              # the data cache cannot give the card's window (DataError and its kin)
        if type(exc).__module__.startswith("qlab.data"):
            print(f"qlab power: refused: the card's prices are not in the data cache ({type(exc).__name__}: {exc})")
            return 2
        raise
    print(render(result))
    if result.get("simulated"):
        print(f"(The edge came from {said}.)")
    print(power_block(result), end="")
    if args.refuse:
        try:
            print(refuse(result)["message"])
        except ValueError as exc:
            print(f"qlab power: not recorded: {exc}")
            return 2
    return 0


def register(sub) -> None:
    p = sub.add_parser("power", help="the power check: could the lab's data judge this card if its published edge "
                                     "were real? (PAPER; made-up prices only)")
    p.add_argument("card", help="the card file (a draft that is not committed yet is fine)")
    p.add_argument("--edge", type=float, help="the published edge after costs, in percent a year (2 means 2%%): the "
                                              "extra return a year the rule's timing earns over its coin-flip twins; "
                                              "default: the card's power: edge_annual (a fraction)")
    p.add_argument("--sharpe", type=float, help="a stock card: its published Sharpe ratio after costs; default: the "
                                                "card's power: sharpe_annual")
    p.add_argument("--sims", type=int, default=DEFAULT_SIMS, help=f"simulations (default {DEFAULT_SIMS}; fewer is a "
                                                                    "trial run, never recorded)")
    p.add_argument("--seed", type=int, default=0, help="the seed (default 0); the answer is the same for the same seed")
    p.add_argument("--ledger", help="the research ledger G9's family is read from, read-only (default var/lab.db)")
    p.add_argument("--refuse", action="store_true", help="when not judgeable, append the idea to "
                                                         "research/memory/not-judgeable.yaml (never the ledger)")
    p.set_defaults(fn=cmd_power)
