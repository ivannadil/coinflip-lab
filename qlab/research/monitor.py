"""Forward monitoring: is each bot behaving as its history says it should?

For every bot in the active list this recomputes, with the same engine and rules,
what the bot has earned since it was promoted (tier T5: data the research never saw)
and places that against two yardsticks:

  1. its own history: the range of outcomes over a window of the same length,
     resampled from its returns before promotion;
  2. its coin-flip twins over the very same sessions.

It reads only prices and the bot list, so it works in shadow as well as in paper.
It never changes anything. Decisions follow the written kill rules, not this output.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import yaml

from .. import config
from ..backtest import stats
from ..backtest.engine import CostModel, run_backtest
from ..strategies import incubator
from .runner import panel_for

MIN_SESSIONS = 5


def _strategy(entry: dict):
    base = incubator.make(entry["strategy"], entry.get("params") or {})
    if entry.get("stage") == "control":
        from ..live.control import ControlTwin
        ctl = entry.get("control") or {}
        return ControlTwin(base, seed=int(ctl.get("seed", 1)), mode=str(ctl.get("mode", "auto")))
    return base


def _window_returns(x: np.ndarray, n: int, n_boot: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = stats.stationary_bootstrap_indices(len(x), 10.0, rng)[:n]
        out[b] = float(np.prod(1.0 + x[idx]) - 1.0)
    return out


def promoted_date(entry: dict, bots: list[dict]) -> str | None:
    """When a bot joined the list. A control listed without a date of its own (the first two were)
    takes the date of the bot it twins: its id without "_coin", or the same card. Without this the
    monitor measured the controls from the last session, so it always said "0 sessions"."""
    if entry.get("promoted"):
        return str(entry["promoted"])
    if entry.get("stage") != "control":
        return None
    twin_of = str(entry.get("id", "")).removesuffix("_coin")
    for b in bots:
        if b is entry or b.get("stage") == "control" or not b.get("promoted"):
            continue
        if b.get("id") == twin_of or (entry.get("card") and b.get("card") == entry.get("card")):
            return str(b["promoted"])
    return None


def range_flags(realised: float, p5: float, p95: float) -> list[str]:
    """Where a live result sits against the range its own history gives for a stretch that long. Above the range is
    flagged too (2026-11-30: the evening check-in saw +5.93% labelled "inside" a range whose top was +1.56%): a result
    far better than its history is suspected as a bug or luck first."""
    flags = []
    if realised < p5:
        flags.append("below the 5th percentile of its own history for a window this long")
    if realised > p95:
        flags.append("above the 95th percentile of its own history for a window this long: suspect a bug or luck "
                     "before reading anything into it")
    return flags


def check_bot(entry: dict, since: str | None = None, n_boot: int = 4000, promoted: str | None = None) -> dict:
    strategy = _strategy(entry)
    panel = panel_for(strategy, strategy.symbols, None)
    wn, wd = strategy.weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    listed = str(promoted or entry.get("promoted") or "")[:10]
    start = pd.Timestamp(since or listed or panel.sessions[-1]).tz_localize(None)
    live = res.daily_excess[res.daily_excess.index > start]
    hist = res.daily_excess[res.daily_excess.index <= start]
    out = {"id": entry["id"], "stage": entry.get("stage"), "since": str(start.date()), "sessions": int(len(live)),
           "through": str(pd.Timestamp(res.daily_excess.index[-1]).date()) if len(res.daily_excess) else None,
           "tier": "T5: after promotion, engine-computed (paper fills are reported separately)"}
    if len(live) < MIN_SESSIONS:
        out["status"] = f"too early: {len(live)} sessions since promotion (need {MIN_SESSIONS})"
        if len(live):          # shown in the daily report, never judged
            out["so_far"] = float(np.prod(1.0 + live.to_numpy()) - 1.0)
        return out
    x = live.to_numpy()
    realised = float(np.prod(1.0 + x) - 1.0)
    band = _window_returns(hist.to_numpy(), len(x), n_boot, seed=17)
    sl = res.slice(live.index[0], None)
    # twins: the same position pattern slid in time, scored on the live sessions only
    rng = np.random.default_rng(23)
    T = len(res.sessions)
    live_seg = np.repeat(res.sessions > start, 2)
    twin = np.empty(1000)
    for i, k in enumerate(rng.integers(5, T - 5, size=len(twin))):
        seg = (np.roll(res.W, 2 * int(k), axis=0)[live_seg] * res.X[live_seg]).sum(axis=1)
        twin[i] = float(np.prod(1.0 + (1.0 + seg[0::2]) * (1.0 + seg[1::2]) - 1.0) - 1.0)
    eq = np.cumprod(1.0 + x)
    out.update({
        "realised": realised,
        "expected_p5": float(np.percentile(band, 5)), "expected_p50": float(np.percentile(band, 50)),
        "expected_p95": float(np.percentile(band, 95)),
        "percentile_vs_own_history": float((band < realised).mean() * 100.0),
        "percentile_vs_shift_twins": float((twin < realised).mean() * 100.0),
        "drawdown_now": float(1.0 - eq[-1] / eq.max()), "max_drawdown": float((1.0 - eq / np.maximum.accumulate(eq)).max()),
        "dd_halve": entry.get("dd_halve"), "dd_suspend": entry.get("dd_suspend"),
        "trades": int((np.diff((sl.W.sum(axis=1) > 0).astype(int), prepend=0) == 1).sum()),
    })
    flags = range_flags(realised, out["expected_p5"], out["expected_p95"])
    if entry.get("dd_suspend") and out["max_drawdown"] >= float(entry["dd_suspend"]):
        flags.append("drawdown has reached the written suspend level")
    elif entry.get("dd_halve") and out["max_drawdown"] >= float(entry["dd_halve"]):
        flags.append("drawdown has reached the written halve level")
    out["flags"] = flags
    out["status"] = "inside its expected range" if not flags else "; ".join(flags)
    return out


def check_all(since: str | None = None) -> list[dict]:
    path = config.ROOT / "config" / "bots.yaml"
    bots = (yaml.safe_load(path.read_text()) or {}).get("bots") or []
    return [check_bot(b, since, promoted=promoted_date(b, bots))
            for b in bots if b.get("stage") in ("shadow", "paper", "control")]
