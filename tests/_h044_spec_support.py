"""Independent oracle for the blind tests of card H044, Stack 3 (tests/test_h044_blind.py).

Written from the card alone (research/hypotheses/H044-halloween-five-equity-funds.md, committed in b7f48dd), the build
contract (research/drafts/stack-3/BUILD-CONTRACT.md, e21602c), research/CONVENTIONS.md, CLAUDE.md and the lab's shared
code on main (qlab/strategies/base.py and incubator.py, qlab/backtest, qlab/research/runner.py, gates.py, ledger.py,
ls_noise.py as a model, qlab/cli.py, qlab/data/panel.py, qlab/cal.py). The build (qlab/strategies/stack3.py,
qlab/research/h044_noise.py, branch stack-3-build) was never opened.

PAPER research only. The oracle maps sessions to weights: it never reads a price. The panels made here are made up.
Real data reaches these helpers only through dates, the presence of closes and opens, and weights.

Readings of the spec that the oracle encodes (each is also named at the tests that rely on it):
  - The season (contract section 1, card R3): a session is held when its calendar month is in first_month ..
    last_month, wrapping over the year end when first_month > last_month; one month when they are equal. Both
    frames hold 1/n then, whatever the panel's first session is (Reading 1 of the tests: a panel that starts inside
    the season holds from its first session, the first night included; the engine zeroes and counts that night).
  - The chance rules (contract section 2, card "noise test"): twelve-month blocks running November to October, block
    0 at the first November that has a session in the panel; one offset per block that has any session, drawn in
    block order with numpy.random.default_rng([44, c]).integers(0, 7); block months o_b .. o_b + 5 held (block month
    0 is November, 6 is May, 11 is October); nothing before the first November.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from qlab import cal, config
from qlab.backtest import metrics, stats
from qlab.backtest.engine import CostModel, run_backtest
from qlab.data.panel import Panel
from qlab.research import gates, ledger, runner

from .synth import panel_from_prices

ROOT = Path(__file__).resolve().parents[1]
CARD_FILE = ROOT / "research" / "hypotheses" / "H044-halloween-five-equity-funds.md"
REAL_REPORTS = ROOT / "research" / "reports"          # the worktree's own report folder (must stay untouched)

CARD_ID = "H044"
STRATEGY = "halloween_funds"
WINDOW = ("2001-08-27", "2021-12-31")                  # the card's scored window (R2; contract section 4)
FAMILY = "calendar_behavioural"
F5 = ["SPY", "DIA", "QQQ", "IWM", "EFA"]               # the card's baseline funds, in the card's order
F6 = F5 + ["EEM"]                                      # neighbour 1
BENCHMARKS = ["SPY", "EFA"]
SIX = ("G1", "G2", "G3", "G4", "G5", "G9")             # the gates a chance rule is judged by (contract section 2)
OWN_TRIALS = 5                                         # G9: the card's own trials at its counted run
BLOCK_START_MONTH = 11                                 # block month 0 is November


# ====================================================================================================== the season (R3)
def season_months(first_month: int, last_month: int) -> frozenset[int]:
    """The calendar months of the season: first_month .. last_month inclusive, wrapping over the year end."""
    if first_month <= last_month:
        return frozenset(range(first_month, last_month + 1))
    return frozenset(list(range(first_month, 13)) + list(range(1, last_month + 1)))


def in_season(sessions: pd.DatetimeIndex, first_month: int = 11, last_month: int = 4) -> np.ndarray:
    """True for each session whose (New York) calendar month is in the season. Sessions are New York dates already
    (tz-naive midnight timestamps), so the month is read straight off the date."""
    months = season_months(first_month, last_month)
    return np.array([int(m) in months for m in pd.DatetimeIndex(sessions).month], dtype=bool)


def frames_from_mask(sessions: pd.DatetimeIndex, funds: Sequence[str], held: np.ndarray):
    """(w_night, w_day): 1/n in every fund on held sessions, 0 elsewhere; both frames the same."""
    sessions = pd.DatetimeIndex(sessions)
    held = np.asarray(held, dtype=bool)
    n = len(funds)
    vals = np.repeat(held[:, None].astype(float) / n, n, axis=1)
    w = pd.DataFrame(vals, index=sessions, columns=list(funds))
    return w.copy(), w.copy()


def expected_weights(sessions, funds=F5, first_month: int = 11, last_month: int = 4):
    """HalloweenFunds as the card (R3) and the contract (section 1) state it (Reading 1, module docstring)."""
    return frames_from_mask(sessions, funds, in_season(sessions, first_month, last_month))


# ===================================================================================================== the chance rules
def block_month(month: int) -> int:
    """0 for November, 1 for December, 2 for January, ..., 6 for May, ..., 11 for October."""
    return (int(month) - BLOCK_START_MONTH) % 12


def block_year(ts: pd.Timestamp) -> int:
    """The calendar year of the November that opens the block holding this date."""
    return ts.year if ts.month >= BLOCK_START_MONTH else ts.year - 1


def chance_blocks(sessions) -> tuple[np.ndarray, list[int]]:
    """(block index of each session, or -1 before the first November with a session; the block indices that hold any
    session, in block order). Block 0 opens with the first November that has a session in the panel."""
    sessions = pd.DatetimeIndex(sessions)
    nov = np.flatnonzero(sessions.month == BLOCK_START_MONTH)
    out = np.full(len(sessions), -1, dtype=int)
    if not len(nov):
        return out, []
    y0 = sessions[nov[0]].year
    start = nov[0]
    for i in range(start, len(sessions)):
        out[i] = block_year(sessions[i]) - y0
    with_sessions = sorted(set(int(b) for b in out[start:]))
    return out, with_sessions


def chance_offsets(sessions, c: int) -> dict[int, int]:
    """block index -> its offset o_b, drawn in block order, one rng.integers(0, 7) per block with any session."""
    _, blocks = chance_blocks(sessions)
    rng = np.random.default_rng([44, int(c)])
    return {b: int(rng.integers(0, 7)) for b in blocks}


def chance_mask(sessions, c: int) -> np.ndarray:
    sessions = pd.DatetimeIndex(sessions)
    block, _ = chance_blocks(sessions)
    offs = chance_offsets(sessions, c)
    held = np.zeros(len(sessions), dtype=bool)
    for i, ts in enumerate(sessions):
        b = block[i]
        if b < 0:
            continue
        o = offs[b]
        held[i] = o <= block_month(ts.month) <= o + 5
    return held


def expected_chance_weights(sessions, funds, c: int):
    """Chance rule c as the contract (section 2) and the card's noise test state it."""
    return frames_from_mask(sessions, funds, chance_mask(sessions, c))


def infer_block_offsets(sessions, held) -> dict[int, set[int]]:
    """From a held mask alone (no random numbers): for each block with sessions, the offsets o in 0..6 for which
    'block months o .. o + 5 held, every other block month not held' matches the mask on the block's sessions. An
    empty set means the block's pattern is not six consecutive block months for any o in 0..6."""
    sessions = pd.DatetimeIndex(sessions)
    held = np.asarray(held, dtype=bool)
    block, blocks = chance_blocks(sessions)
    k = np.array([block_month(m) for m in sessions.month])
    out = {}
    for b in blocks:
        idx = np.flatnonzero(block == b)
        fits = set()
        for o in range(7):
            want = (k[idx] >= o) & (k[idx] <= o + 5)
            if np.array_equal(want, held[idx]):
                fits.add(o)
        out[b] = fits
    return out


def full_blocks(sessions) -> list[int]:
    """The blocks whose twelve block months each hold at least one session."""
    sessions = pd.DatetimeIndex(sessions)
    block, blocks = chance_blocks(sessions)
    k = np.array([block_month(m) for m in sessions.month])
    return [b for b in blocks if len(set(k[block == b].tolist())) == 12]


# ====================================================================================================== runs and trades
def segments(w_night: pd.DataFrame, w_day: pd.DataFrame) -> np.ndarray:
    """(2T, N) segment weights in the engine's order: night(t0), day(t0), night(t1), ..."""
    wn = np.asarray(w_night, dtype=float)
    wd = np.asarray(w_day, dtype=float)
    W = np.empty((2 * wn.shape[0], wn.shape[1]))
    W[0::2], W[1::2] = wn, wd
    return W


def runs_per_fund(w_night, w_day) -> list[int]:
    """Runs of consecutive segments with a non-zero weight, per fund: the trades (CONVENTIONS.md, Trades)."""
    W = segments(w_night, w_day)
    out = []
    for j in range(W.shape[1]):
        held = (W[:, j] > 0).astype(int)
        edges = np.diff(held, prepend=0, append=0)
        out.append(int((edges == 1).sum()))
    return out


def trade_count(w_night, w_day) -> int:
    return int(sum(runs_per_fund(w_night, w_day)))


def held_sessions(w_night: pd.DataFrame, w_day: pd.DataFrame) -> np.ndarray:
    """A session is held when any fund has a weight over both its segments."""
    return (np.asarray(w_night, dtype=float) > 0).any(axis=1) & (np.asarray(w_day, dtype=float) > 0).any(axis=1)


def entries_and_exits(sessions, held) -> tuple[list[pd.Timestamp], list[pd.Timestamp]]:
    """The closes at which runs of held sessions are bought (the session before a run's first held session) and sold
    (a run's last held session, when the run ends before the panel does: a run still open at the end is not sold)."""
    sessions = pd.DatetimeIndex(sessions)
    held = np.asarray(held, dtype=bool)
    edges = np.diff(held.astype(int), prepend=0, append=0)
    starts = np.flatnonzero(edges == 1)
    ends = np.flatnonzero(edges == -1) - 1
    entries = [sessions[i - 1] for i in starts if i > 0]
    exits = [sessions[j] for j in ends if j < len(sessions) - 1]
    return entries, exits


def zeroed_from_presence(panel: Panel, funds, w_night, w_day) -> int:
    """How many held segment weights the engine would set to zero for lack of a return, judged from the presence of
    prices only (no return is computed): night[t] needs the close of t-1 and the open of t in the panel, day[t] the
    open and the close of t. The first session's night never has a return (no previous close in the window)."""
    o = panel.fields["o"][list(funds)].notna().to_numpy()
    c = panel.fields["c"][list(funds)].notna().to_numpy()
    prev_c = np.vstack([np.zeros((1, c.shape[1]), dtype=bool), c[:-1]])
    night_ok = o & prev_c
    day_ok = o & c
    wn = np.asarray(w_night, dtype=float) != 0
    wd = np.asarray(w_day, dtype=float) != 0
    return int((wn & ~night_ok).sum() + (wd & ~day_ok).sum())


# ========================================================================================== made-up sessions and panels
def random_session_subset(start, end, seed: int, keep: float = 0.6) -> pd.DatetimeIndex:
    """A made-up session set: real exchange sessions from start to end, each kept with probability `keep`, always
    keeping the first and the last session and the first session of every month (so every month and every block
    has a session, and the set starts where asked)."""
    full = cal.sessions(start, end)
    rng = np.random.default_rng(seed)
    pick = rng.random(len(full)) < keep
    first_of_month = np.r_[True, full.month[1:] != full.month[:-1]]
    pick |= first_of_month
    pick[0] = pick[-1] = True
    return full[pick]


def first_session_outside(first_month: int, last_month: int, after: str) -> pd.Timestamp:
    """The first session of the first month, from the month of `after` on, that lies outside the season."""
    months = season_months(first_month, last_month)
    if len(months) == 12:
        raise ValueError("every month is in this season")
    day = pd.Timestamp(after).replace(day=1)
    for _ in range(24):
        if day.month not in months:
            return cal.sessions(day, day + pd.offsets.MonthEnd(0))[0]
        day = day + pd.offsets.MonthBegin(1)
    raise AssertionError("no month outside the season")


def sessions_only_panel(sessions) -> Panel:
    """A panel that holds nothing but its sessions: any read of a price, volume or other series fails."""
    return Panel(pd.DatetimeIndex(sessions), {}, {})


def made_up_panel(sessions, symbols, seed: int = 0, drift: float = 0.0, vol: float = 0.008) -> Panel:
    """Random-walk prices for `symbols` on `sessions` (rf 0, VIX 20)."""
    sessions = pd.DatetimeIndex(sessions)
    rng = np.random.default_rng(seed)
    opens, closes = {}, {}
    for s in symbols:
        rn = rng.normal(drift, vol * 0.6, len(sessions))
        rd = rng.normal(drift, vol, len(sessions))
        opens[s], closes[s] = _compound(rn, rd)
    return panel_from_prices(sessions, opens, closes, rf=0.0)


def planted_panel(sessions, symbols, held, edge: float = 0.0015, noise: float = 0.002, seed: int = 0,
                  penalty: float | None = None) -> Panel:
    """Made-up prices with a planted edge: every segment of a held session earns +edge (plus noise), every segment of
    another session -penalty (default -edge; plus noise), in every fund. Used to make one chance rule pass every
    gate (and, with a large penalty, every other rule lose)."""
    sessions = pd.DatetimeIndex(sessions)
    step = np.where(np.asarray(held, dtype=bool), edge, -(edge if penalty is None else penalty))
    rng = np.random.default_rng(seed)
    opens, closes = {}, {}
    for s in symbols:
        rn = step + rng.normal(0.0, noise, len(sessions))
        rd = step + rng.normal(0.0, noise, len(sessions))
        opens[s], closes[s] = _compound(rn, rd)
    return panel_from_prices(sessions, opens, closes, rf=0.0)


def falling_panel(sessions, symbols, step: float = -0.001, noise: float = 0.0001, seed: int = 0) -> Panel:
    """Made-up prices that fall in every segment of every fund: any holding loses, so every chance rule fails G2."""
    sessions = pd.DatetimeIndex(sessions)
    rng = np.random.default_rng(seed)
    opens, closes = {}, {}
    for s in symbols:
        opens[s], closes[s] = _compound(step + rng.normal(0.0, noise, len(sessions)),
                                        step + rng.normal(0.0, noise, len(sessions)))
    return panel_from_prices(sessions, opens, closes, rf=0.0)


def month_mean_panel(sessions, symbols, seed: int, scale: float = 0.001, noise: float = 0.004) -> Panel:
    """Made-up prices whose mean segment return is drawn afresh for each calendar month (the same in every fund),
    plus noise: chance rules with different offsets then earn different amounts, so their gates differ."""
    sessions = pd.DatetimeIndex(sessions)
    rng = np.random.default_rng(seed)
    ym = np.asarray(sessions.year * 12 + sessions.month)
    keys = np.unique(ym)
    mu = dict(zip(keys.tolist(), rng.normal(0.0, scale, len(keys))))
    m = np.array([mu[k] for k in ym.tolist()])
    opens, closes = {}, {}
    for s in symbols:
        opens[s], closes[s] = _compound(m + rng.normal(0.0, noise, len(sessions)),
                                        m + rng.normal(0.0, noise, len(sessions)))
    return panel_from_prices(sessions, opens, closes, rf=0.0)


def year_mean_panel(sessions, symbols, losers, up: float, down: float, val_up: float, val_from: int = 2016,
                    noise: float = 0.0005, seed: int = 3) -> Panel:
    """Made-up prices whose mean segment return is set by calendar year (the same in every fund): -down in the years
    `losers`, val_up from val_from on, up in every other year; plus noise. Most years gain, yet the development half
    (to 2015) can lose: a G5 that read the wrong slice would pass rules the fund G5 fails."""
    sessions = pd.DatetimeIndex(sessions)
    rng = np.random.default_rng(seed)
    yrs = np.asarray(sessions.year)
    mu = np.where(np.isin(yrs, list(losers)), -down, np.where(yrs >= val_from, val_up, up))
    opens, closes = {}, {}
    for s in symbols:
        opens[s], closes[s] = _compound(mu + rng.normal(0.0, noise, len(sessions)),
                                        mu + rng.normal(0.0, noise, len(sessions)))
    return panel_from_prices(sessions, opens, closes, rf=0.0)


def _compound(rn: np.ndarray, rd: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    o = np.empty(len(rn))
    c = np.empty(len(rn))
    prev = 100.0
    for i in range(len(rn)):
        o[i] = prev * (1.0 + rn[i])
        c[i] = o[i] * (1.0 + rd[i])
        prev = c[i]
    return o, c


def nan_prices(panel: Panel) -> Panel:
    """The same sessions with every field and aux series replaced by NaN."""
    p = panel.copy()
    p.fields = {k: pd.DataFrame(np.nan, index=v.index, columns=v.columns) for k, v in p.fields.items()}
    p.aux = {k: pd.Series(np.nan, index=v.index, name=v.name) for k, v in p.aux.items()}
    return p


def noisy_prices(panel: Panel, seed: int) -> Panel:
    """The same sessions with every field and aux series replaced by unrelated random numbers."""
    rng = np.random.default_rng(seed)
    p = panel.copy()
    p.fields = {k: pd.DataFrame(rng.uniform(1.0, 500.0, v.shape), index=v.index, columns=v.columns)
                for k, v in p.fields.items()}
    p.aux = {k: pd.Series(rng.uniform(0.0, 80.0, len(v)), index=v.index, name=v.name) for k, v in p.aux.items()}
    return p


class Symbols:
    """A stand-in with only `symbols`, for runner.panel_for's window rule (no strategy code needed)."""

    def __init__(self, symbols):
        self.symbols = list(symbols)


# ===================================================================================================== a made-up ledger
FAMILY_SHARPES = [0.012, -0.004, 0.021, 0.0, 0.015, -0.009]      # six earlier calendar_behavioural trials (made up)


def fill_ledger(con) -> tuple[list[float], int]:
    """Earlier trials in a temporary ledger: six non-lockbox trials of the card's family (each with an sr_daily, so
    the count of trials and the count of Sharpe values agree), one lockbox trial of the family (never counted), and
    three trials of other families. Returns (the family's sr_daily values, n_family for G9 = their count + 5)."""
    common = dict(strategy="made_up", params={}, data_until="2021-12-31", data_fingerprint="x", code_sha="x",
                  card_sha="x")
    for i, sr in enumerate(FAMILY_SHARPES):
        ledger.record_trial(con, hyp_id=f"H9{i:02d}", family=FAMILY, kind="baseline", label="made up",
                            metrics={"sr_daily": sr, "mean_excess_annual": 0.01}, **common)
    ledger.record_trial(con, hyp_id="H990", family=FAMILY, kind="lockbox", label="made up lockbox",
                        metrics={"sr_daily": 0.5}, **common)
    for i, fam in enumerate(("trend_following", "carry", "trend_following")):
        ledger.record_trial(con, hyp_id=f"H98{i}", family=fam, kind="baseline", label="made up other family",
                            metrics={"sr_daily": 0.3 + i}, **common)
    return list(FAMILY_SHARPES), len(FAMILY_SHARPES) + OWN_TRIALS


# ============================================================================================== gates on made-up panels
def made_up_gates(panel: Panel, funds, c: int, n_family: int, fam: list[float], t_hurdle: float = 2.0) -> dict:
    """Chance rule c's G1, G2, G4, G5 and G9 on a MADE-UP panel, through the lab's own engine, metrics, slices, dsr and
    gate function under gates v2, called as runner.run_prelock calls them. G3 is left out: the twins' seed of the
    noise test is not specified. Never call this on real prices."""
    wn, wd = expected_chance_weights(panel.sessions, funds, c)
    costs = CostModel()
    res = run_backtest(wn, wd, panel, costs)
    m = metrics.summarize(res, costs)
    stress = run_backtest(wn, wd, panel, costs.scaled(gates.COST_STRESS))
    x = res.daily_excess.to_numpy()
    d = stats.dsr(x, n_family, fam)
    ev = {"leak": {"ok": True, "dates_tested": 0, "failures": []},
          "metrics": m,
          "twins": {"p_value": 1.0, "kind": "not computed here"},
          "cost_stress": {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS)},
          "slices": {"development": runner._slice_metrics(res, costs, None, config.DISCOVERY_END),
                     "validation": runner._slice_metrics(res, costs, pd.Timestamp(config.DISCOVERY_END)
                                                         + pd.Timedelta(days=1), config.VALIDATION_END),
                     "post_publication": None},
          "neighbours": [],
          "alpha": {"alpha_annual": 0.0, "alpha_t": 0.0, "betas": []},
          "dsr": {"family": d, "n_family": n_family, "lab": d, "n_lab": n_family}}
    g = {x["gate"]: x["passed"] for x in gates.pre_lockbox_funds(ev, t_hurdle, gates_version="v2")}
    return {code: bool(g[code]) for code in ("G1", "G2", "G4", "G5", "G9")}


def shift_margins(panel: Panel, funds, c: int, min_shift: int = 5) -> tuple[float, float]:
    """Chance rule c's mean gross segment return minus (the best, the worst) of its time-shifted copies over EVERY
    allowed shift (5 .. T-5 sessions, as stats.shift_twins draws them). The first positive: it beats every possible
    twin (G3 passes whatever the twins' seed); the second negative: every possible twin beats it (G3 fails whatever
    the seed). Made-up panels only."""
    wn, wd = expected_chance_weights(panel.sessions, funds, c)
    res = run_backtest(wn, wd, panel, CostModel())
    W, X = res.W, res.X
    T = W.shape[0] // 2
    actual = float((W * X).sum(axis=1).mean())
    twins = [float((np.roll(W, 2 * k, axis=0) * X).sum(axis=1).mean()) for k in range(min_shift, T - min_shift)]
    return actual - max(twins), actual - min(twins)


def best_shift_margin(panel: Panel, funds, c: int) -> float:
    return shift_margins(panel, funds, c)[0]


def worst_shift_margin(panel: Panel, funds, c: int) -> float:
    return shift_margins(panel, funds, c)[1]


def g5_parts(panel: Panel, funds, c: int) -> dict:
    """The inputs of chance rule c's fund G5 on a MADE-UP panel, and the whole window's mean beside them."""
    wn, wd = expected_chance_weights(panel.sessions, funds, c)
    costs = CostModel()
    res = run_backtest(wn, wd, panel, costs)
    m = metrics.summarize(res, costs)
    part = lambda a, b: runner._slice_metrics(res, costs, a, b)["mean_excess_annual"]     # noqa: E731
    return {"development": part(None, config.DISCOVERY_END), "validation": part("2016-01-01", config.VALIDATION_END),
            "whole": m["mean_excess_annual"], "share_positive_years": m["share_positive_years"],
            "top_year_share_of_pnl": m["top_year_share_of_pnl"]}


# =========================================================================================== reading the build's output
def _is_bool(v) -> bool:
    return isinstance(v, (bool, np.bool_))


def row_passes(row: Mapping) -> dict[str, bool]:
    """The six gate passes of one chance rule's row, whatever shape the build gives them: a mapping code -> bool or
    code -> gate dict (with "passed"), a list of gate dicts ({"gate": code, "passed": ...}), or the codes as the row's
    own keys."""
    cand = None
    for key in ("gates", "passes", "gate_passes", "gate_rows", "passed_gates"):
        if isinstance(row.get(key), (Mapping, list, tuple)):
            cand = row[key]
            break
    if cand is None:
        cand = {k: v for k, v in row.items() if k in SIX}
    out: dict[str, object] = {}
    if isinstance(cand, Mapping):
        for code in SIX:
            v = cand.get(code)
            out[code] = v.get("passed") if isinstance(v, Mapping) else v
    else:
        for g in cand:
            if isinstance(g, Mapping) and g.get("gate") in SIX:
                out[g["gate"]] = g.get("passed")
    missing = [code for code in SIX if not _is_bool(out.get(code))]
    if missing:
        raise AssertionError(f"a chance rule's row gives no pass or fail for {missing}: {row!r}"[:600])
    return {code: bool(out[code]) for code in SIX}


def gate_shares(out: Mapping) -> dict[str, float]:
    """The summary's pass share of each of the six gates, whatever the key: a mapping code -> share at the top level,
    a list of {"gate": code, ...share...}, or flat keys such as share_G1."""
    for val in out.values():
        if isinstance(val, Mapping) and all(code in val for code in SIX):
            vals = {code: val[code] for code in SIX}
            if all(isinstance(v, (int, float, np.integer, np.floating)) and not _is_bool(v) for v in vals.values()):
                return {code: float(v) for code, v in vals.items()}
        if isinstance(val, list) and val and all(isinstance(x, Mapping) and "gate" in x for x in val):
            got = {}
            for x in val:
                for key in ("share", "pass_share", "rate", "pass_rate", "passed_share"):
                    if x.get("gate") in SIX and key in x:
                        got[x["gate"]] = float(x[key])
                        break
            if set(got) == set(SIX):
                return got
    flat = {}
    for code in SIX:
        for key in (f"share_{code}", f"{code}_share", f"pass_share_{code}", f"share_{code.lower()}",
                    f"{code.lower()}_share", f"pass_rate_{code}"):
            if key in out:
                flat[code] = float(out[key])
                break
    if set(flat) == set(SIX):
        return flat
    raise AssertionError(f"no pass share for each of {list(SIX)} among the output's keys {sorted(out)}")


def row_index(row: Mapping, default: int) -> int:
    """The chance rule's number c if the row carries one, else its place in the list."""
    for key in ("c", "i", "rule", "chance_rule", "index"):
        v = row.get(key)
        if isinstance(v, (int, np.integer)) and not _is_bool(v):
            return int(v)
    return default


def isclose(a, b, tol: float = 1e-12) -> bool:
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)
