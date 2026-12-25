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

from .. import cal, config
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


def _window_returns(x: np.ndarray, n: int, n_boot: int, seed: int, first: np.ndarray | None = None) -> np.ndarray:
    """Returns over n sessions resampled from x. With `first`, each window's first session earns first[i] in place of
    x[i]: the same session without its night (see _night_counts)."""
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = stats.stationary_bootstrap_indices(len(x), 10.0, rng)[:n]
        window = x[idx]
        if first is not None:
            window[0] = first[idx[0]]
        out[b] = float(np.prod(1.0 + window) - 1.0)
    return out


def _night_counts(promoted: str, first_session: pd.Timestamp) -> bool:
    """Whether the night into the first live session belongs to the live record (bank B038).

    A session's return is its night (from the previous close) and then its day. The bot could hold that night only if
    it was promoted before the previous close. A promotion known only by its date may have come after that day's
    close, so its first night is left out."""
    when = pd.Timestamp(promoted)
    if len(promoted.strip()) <= 10:
        return False
    when = when.tz_localize("UTC") if when.tzinfo is None else when
    return bool(when <= cal.session_close(cal.previous_session(first_session)))


def _day_only(res) -> pd.Series:
    """Each session's excess return after costs for a bot that starts at that session's open: the day alone, with the
    cost of buying what the rule holds that day."""
    side = np.array([CostModel().side_cost(s) for s in res.symbols])
    held = res.W[1::2]
    return pd.Series((held * res.X[1::2]).sum(axis=1) - np.abs(held) @ side, index=res.sessions)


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
    live = res.daily_excess[res.daily_excess.index > start].copy()
    hist = res.daily_excess[res.daily_excess.index <= start]
    # the live record starts with the first segment after the promotion, for the bot, its range and its twins alike
    whole = not len(live) or bool(since) or _night_counts(str(promoted or entry.get("promoted") or ""), live.index[0])
    day_only = _day_only(res)
    if not whole:
        live.iloc[0] = day_only[live.index[0]]
    out = {"id": entry["id"], "stage": entry.get("stage"), "since": str(start.date()), "sessions": int(len(live)),
           "through": str(pd.Timestamp(res.daily_excess.index[-1]).date()) if len(res.daily_excess) else None,
           "first_night_counted": bool(whole),
           "tier": "T5: after promotion, engine-computed (paper fills are reported separately)"}
    if len(live) < MIN_SESSIONS:
        out["status"] = f"too early: {len(live)} sessions since promotion (need {MIN_SESSIONS})"
        if len(live):          # shown in the daily report, never judged
            out["so_far"] = float(np.prod(1.0 + live.to_numpy()) - 1.0)
        return out
    x = live.to_numpy()
    realised = float(np.prod(1.0 + x) - 1.0)
    band = _window_returns(hist.to_numpy(), len(x), n_boot, seed=17,
                           first=None if whole else day_only[hist.index].to_numpy())
    sl = res.slice(live.index[0], None)
    # twins: the same position pattern slid in time, scored on the live sessions only
    rng = np.random.default_rng(23)
    T = len(res.sessions)
    live_seg = np.repeat(res.sessions > start, 2)
    twin = np.empty(1000)
    for i, k in enumerate(rng.integers(5, T - 5, size=len(twin))):
        seg = (np.roll(res.W, 2 * int(k), axis=0)[live_seg] * res.X[live_seg]).sum(axis=1)
        if not whole:
            seg[0] = 0.0                            # the same night left out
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


def total_returns(entry: dict, promoted: str | None = None, until=None) -> tuple[pd.Series, bool]:
    """What the bot's rules made in each session since it was promoted, after costs and with the interest its idle cash
    earns, so that it can stand beside a fund's return; `check_bot`'s figures are over cash. The record starts where
    `check_bot`'s does: the second value says whether its first night counts (if not, it starts at that open)."""
    strategy = _strategy(entry)
    panel = panel_for(strategy, strategy.symbols, None)
    wn, wd = strategy.weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    promoted = str(promoted or entry.get("promoted") or "")
    if not promoted:
        return res.daily_total.iloc[:0], True
    live = res.daily_total[res.daily_total.index > pd.Timestamp(promoted[:10])].copy()
    whole = not len(live) or _night_counts(promoted, live.index[0])
    if not whole:
        live.iloc[0] = _day_only(res)[live.index[0]]        # interest is earned over the night: the day alone has none
    return (live if until is None else live[live.index <= pd.Timestamp(until)]), whole


def check_all(since: str | None = None) -> list[dict]:
    path = config.ROOT / "config" / "bots.yaml"
    bots = (yaml.safe_load(path.read_text()) or {}).get("bots") or []
    return [check_bot(b, since, promoted=promoted_date(b, bots))
            for b in bots if b.get("stage") in ("shadow", "paper", "control")]
