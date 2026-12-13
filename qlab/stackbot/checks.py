"""The stack bot's self-checks that need no data feed (BOT-SPEC section 11): reconciliation (11.3), the engine identity
(11.4), the kill levels (11.6), the twelve-month notice (11.7) and the label (11.8). The replays (11.1, 11.2), the
revisions (7.7) and the vendor check (7.8) run in the bot, which has the data. A level or the notice raises a flag for a
review: it never suspends the bot and never changes a rule.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config as lab_config
from .book import MONEY_TOL, RETURN_TOL, WEIGHT_TOL

CARD_ID = "H043"
NOTICE_MONTH_ENDS = 12
LABELS = {"PASSED_PRE_LOCKBOX": "PASSED PRE-LOCKBOX", "PASSED_LOCKBOX": "PASSED LOCKBOX"}


# ====================================================================================================== 11.3 and 11.4
def reconcile(mark: dict, fills: list[dict], positions: list[dict], held_night: dict, held_day: dict,
              close_weights: dict) -> list[str]:
    """Every identity of 11.3 that fails ([] when the book reconciles), to MONEY_TOL dollars and WEIGHT_TOL. With a
    stopped stock's sale at the close before (R9), its cost is one more item of the night."""
    out = []
    lhs = mark["e_prev"] + mark["positions_night"] + mark["interest"] - mark["borrow_fee"] - mark.get("stop_cost", 0.0)
    if abs(mark["e_open"] - lhs) > MONEY_TOL:
        out.append(f"equity at the open {mark['e_open']:.6f} is not E_prev + positions + interest - borrow ({lhs:.6f})")
    rhs = mark["e_open"] - mark["trading_cost"] + mark["positions_day"]
    if abs(mark["e_close"] - rhs) > MONEY_TOL:
        out.append(f"equity at the close {mark['e_close']:.6f} is not E_open - trading cost + positions ({rhs:.6f})")
    if abs(sum(f["cost"] for f in fills) - mark["trading_cost"]) > MONEY_TOL:
        out.append("the fills' costs do not add up to the trading cost")
    traded = sum(abs(held_day.get(k, 0.0) - held_night.get(k, 0.0)) for k in set(held_day) | set(held_night))
    if abs(sum(f["value"] for f in fills) - mark["e_open"] * traded) > MONEY_TOL:
        out.append("the fills' values do not add up to E_open x the traded weight")
    if abs(mark["cash"] + mark["long_value"] - mark["short_value"] - mark["e_close"]) > MONEY_TOL:
        out.append("cash + long - short is not the equity")
    if abs(sum(p["value"] for p in positions) - (mark["long_value"] - mark["short_value"])) > MONEY_TOL:
        out.append("the positions' values do not add up to long - short")
    pw = {p["key"]: p["weight"] for p in positions}
    for k in set(pw) | {k for k, v in close_weights.items() if abs(v) > WEIGHT_TOL}:
        if abs(pw.get(k, 0.0) - close_weights.get(k, 0.0)) > WEIGHT_TOL:
            out.append(f"the position in {k} is not the held weight")
            break
    return out


def engine_identity(hand: dict, engine: dict, daily_excess: float) -> list[str]:
    """11.4: the session's fractions written out by hand (dollars(): night_net, day_net, the opening auction's cost)
    equal run_ls's parts (A3), and (1 + night_net)(1 + day_net) - 1 equals run_ls's daily net excess return, to
    RETURN_TOL."""
    out = []
    mine = (1.0 + hand["night_net"]) * (1.0 + hand["day_net"]) - 1.0
    if not abs(mine - daily_excess) <= RETURN_TOL:
        out.append(f"daily net {mine:.15f} against the engine's {daily_excess:.15f}")
    for name in ("night_net", "day_net", "trading_cost_frac"):
        a, b = hand.get(name), engine.get(name)
        if a is None or b is None:
            continue
        if not abs(float(a) - float(b)) <= RETURN_TOL:
            out.append(f"{name} {float(a):.15f} against the engine's {float(b):.15f}")
    return out


# ====================================================================================================== 11.6 kill levels
def path_identity(e_close: float, capital: float, accepted: list[tuple]) -> list[str]:
    """The end-to-end check of a book's equity (review SHOULD FIX 3): after each booking, E_close equals the capital
    compounded over the accepted path, (1 + night_net + rfn)(1 + day_net) for every session booked so far. A
    restatement whose adjustment was lost (or applied twice) breaks it. [] when it holds to $0.005."""
    from .book import MONEY_TOL
    want = float(capital)
    for nn, dn, rfn in accepted:
        if nn is None or dn is None:
            return []                                  # positions only: no money path to check
        want *= (1.0 + float(nn) + float(rfn or 0.0)) * (1.0 + float(dn))
    if abs(float(e_close) - want) > MONEY_TOL:
        return [f"E_close {float(e_close):.4f} against {want:.4f} compounded over its accepted path"]
    return []


def drawdown(daily_net) -> float:
    """The fall from the running peak of prod(1 + daily_net) since the first trade (0 at a peak)."""
    x = np.asarray(list(daily_net), dtype=float)
    if not len(x):
        return 0.0
    eq = np.cumprod(1.0 + x)
    return float(1.0 - eq[-1] / max(1.0, float(np.max(eq))))


def kill_levels(report_dir: Path | None = None) -> dict:
    """The counted run's one-year drawdown levels: prelock.json's evidence.drawdown_1y (p95, p99), or else the same
    bootstrap from prelock_daily.csv's net_excess (stats.bootstrap_max_drawdown, horizon 252). {"set": False} when no
    counted run exists. "sha" is the source file's sha256 (the bot reads the levels again only when it changes)."""
    folder = Path(report_dir) if report_dir is not None else lab_config.RESEARCH / "reports" / CARD_ID
    js, csv = folder / "prelock.json", folder / "prelock_daily.csv"
    if js.exists():
        sha = hashlib.sha256(js.read_bytes()).hexdigest()
        try:
            dd = (json.loads(js.read_text()).get("evidence") or {}).get("drawdown_1y") or {}
            if dd.get("p95") is not None and dd.get("p99") is not None:
                return {"set": True, "p95": float(dd["p95"]), "p99": float(dd["p99"]), "source": str(js.name),
                        "sha": sha}
        except ValueError:
            pass
    if csv.exists():
        from ..backtest import stats
        sha = hashlib.sha256(csv.read_bytes()).hexdigest()
        x = pd.read_csv(csv)["net_excess"].to_numpy(dtype=float)
        x = x[np.isfinite(x)]
        if len(x):
            lv = stats.bootstrap_max_drawdown(x, horizon=252)
            return {"set": True, "p95": float(lv["p95"]), "p99": float(lv["p99"]), "source": str(csv.name), "sha": sha}
    return {"set": False}


def warnings_for(dd: float, levels: dict, notice: bool) -> list[tuple[str, str]]:
    """(flag name, Appendix B text) of the warnings in force: a kill level (the 99% one when past it, else the 95%) and
    the notice."""
    from .messages import REASONS
    out = []
    if levels.get("set"):
        if dd >= levels["p99"] - 1e-15:
            out.append(("kill_p99", REASONS["WARN_P99"].format(dd=100 * dd, p99=100 * levels["p99"])))
        elif dd >= levels["p95"] - 1e-15:
            out.append(("kill_p95", REASONS["WARN_P95"].format(dd=100 * dd, p95=100 * levels["p95"])))
    if notice:
        out.append(("notice", REASONS["WARN_NOTICE"]))
    return out


# ====================================================================================================== 11.7 the notice
def notice(month_end_records: list[tuple[str, bool]]) -> tuple[bool, int]:
    """(on, below of the last 12): on when the last NOTICE_MONTH_ENDS month-end records all say the book was below its
    control (records: (session, below), oldest first)."""
    last = month_end_records[-NOTICE_MONTH_ENDS:]
    below = sum(1 for _, b in last if b)
    return (len(last) == NOTICE_MONTH_ENDS and below == NOTICE_MONTH_ENDS), below


# ====================================================================================================== 11.8 the label
def label(db: Path | None = None) -> tuple[str, str | None]:
    """(label, research status) from var/lab.db, opened read-only. PASSED_PRE_LOCKBOX and PASSED_LOCKBOX give their
    labels; anything else (a card, rejected, waiting for the false-discovery check, no row, an unreadable file) gives
    UNPROVEN. The label never changes what the bot does."""
    path = Path(db) if db is not None else lab_config.DB_PATH
    status = None
    try:
        if path.exists():
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
            try:
                row = con.execute("SELECT status FROM hypotheses WHERE id = ?", (CARD_ID,)).fetchone()
            finally:
                con.close()
            status = str(row[0]) if row else None
    except Exception:  # noqa: BLE001 - not readable: UNPROVEN
        return "UNPROVEN", None
    return LABELS.get(status or "", "UNPROVEN"), status
