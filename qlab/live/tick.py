"""The daily session state machine. PAPER TRADING ONLY.

`tick(now)` is called every few minutes by the scheduler. It works out, from the
exchange calendar and New York time, which of four phases is due for today's
session, runs each at most once, and records what happened:

  PRE_OPEN    (60 to 12 min before the open)  refresh data, check it is current,
              compute each bot's weights for today's open-to-close segment, send
              opening-auction orders for whatever changed.
  POST_OPEN   (5+ min after the open)         book those orders at the official open.
  PRE_CLOSE   (40 to 15 min before the close) compute weights for the coming night,
              send closing-auction orders. Nothing is sent inside the last 12 minutes.
  POST_CLOSE  (10+ min after the close)       book the close, credit dividends, mark
              to market, update drawdown limits, re-compute the day's decisions on
              final data (parity check), write the report, send the digest.

Rules that do not bend:
  * A missed order window is skipped and logged. No late orders, no catching up.
    (Bookkeeping phases do catch up: a close that was not booked because the
    machine was asleep is booked on the next tick, at the same official prices.)
  * Stale or missing data means no orders for the bot that needed it.
  * Orders come only from versioned strategy code. No model decides a trade here.
  * Every order passes the central risk manager, which can shrink or block, never grow.
  * One tick at a time (lock file), and re-running a phase cannot duplicate an order.
  * A live run reads the clock after start-up and again before every decision, never
    only at launch: on 2026-11-23 a run that took 13 minutes to get going acted on its
    launch time and so let the closing window pass. A run that takes minutes warns.

`replay(date)` walks the same four phases for a past session from cached data, in a
sandbox that never touches the real paper book and never sends a notification.
"""
from __future__ import annotations

import contextlib
import fcntl
import logging
import math
import shutil
import time
from dataclasses import dataclass, field
from logging.handlers import RotatingFileHandler

import numpy as np
import pandas as pd

from .. import cal, config
from ..backtest.engine import CostModel
from ..data import store
from ..data.panel import Panel, build_panel
from ..execution.alpaca_paper import AlpacaPaper, AlpacaPaperError
from ..execution.broker import TIF, Order, OrderState, Side
from ..execution.sim import PORTFOLIO, SimBroker
from ..notify.discord import Notifier
from ..portfolio import allocator
from ..portfolio.risk import BotRiskView, RiskContext, RiskManager
from ..strategies import incubator
from . import quotes as qmod
from .control import ControlTwin
from .paths import Paths
from .settings import BotSpec, Settings
from .settings import load as load_settings
from .state import StateStore

NY = "America/New_York"
ORDER_PHASES = ("PRE_OPEN", "PRE_CLOSE")
RETRY_BACKOFF_MIN = 30
RECENT_SESSIONS = 30        # a price missing in here is checked for: could it change a bot's choice? (over a month's worth)
MISSING_MOVE = 0.05         # ... with that day ending level with the day before it, and this far above and below it
DIVIDEND_LOOKBACK = 10      # sessions whose dividends are read again: a file can show a day before its dividend
CATCH_UP_SESSIONS = 15      # at most this many sessions without a run are booked late
PRICES_UNTIL = pd.Timedelta(minutes=50)     # after the close: the stack bot waits for its funds until 55 minutes after it
SLOW_TICK_SECONDS = 180     # a run longer than this sends a warning, at most once a day


class TickBusy(RuntimeError):
    pass


# ---------------------------------------------------------------------- small helpers
def _d(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def _as_ny(now) -> pd.Timestamp:
    if now is None:
        return pd.Timestamp.now(tz=NY)
    ts = pd.Timestamp(now)
    return ts.tz_localize(NY) if ts.tzinfo is None else ts.tz_convert(NY)


def _wall_clock() -> pd.Timestamp:
    """The real time in New York. A live run calls this before every decision (tests replace it)."""
    return pd.Timestamp.now(tz=NY)


def _clean_weight(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return 0.0
    return min(max(v, 0.0), 1.0) if math.isfinite(v) else 0.0


def _require_paper(settings: Settings) -> None:
    mode = str(settings.system.get("execution", {}).get("mode", ""))
    if config.EXECUTION_MODE != "paper" or mode != "paper":
        raise SystemExit("qlab runs in paper mode only: refusing to start with any other execution mode")


def windows(session, sched: dict) -> dict:
    """Phase windows for one session, from the exchange calendar (early closes included)."""
    o, c = cal.session_open(session), cal.session_close(session)

    def m(key: str) -> pd.Timedelta:
        return pd.Timedelta(minutes=float(sched[key]))

    return {
        "open": o, "close": c,
        "pre_open": (o - m("pre_open_start_min"), o - m("pre_open_end_min")),
        "post_open_from": o + m("post_open_delay_min"),
        "pre_close": (c - m("pre_close_start_min"), c - m("pre_close_end_min")),
        "close_cutoff": c - m("order_cutoff_before_close_min"),
        "post_close_from": c + m("post_close_delay_min"),
    }


@contextlib.contextmanager
def _lock(paths: Paths):
    paths.ensure()
    fh = open(paths.lock_file, "w")
    try:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise TickBusy("another tick is running") from None
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


def _logger(paths: Paths) -> logging.Logger:
    log = logging.getLogger(f"qlab.tick.{paths.var}")
    if not log.handlers:
        paths.logs.mkdir(parents=True, exist_ok=True)
        h = RotatingFileHandler(paths.tick_log, maxBytes=1_000_000, backupCount=3)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(h)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


# ---------------------------------------------------------------------- runtime
@dataclass
class Runtime:
    paths: Paths
    settings: Settings
    broker: SimBroker
    state: StateStore
    risk: RiskManager
    notifier: Notifier
    quotes: object
    refresh: object            # callable or None
    costs: CostModel
    log: logging.Logger
    mirror: object = None
    fetch: object = None       # callable (symbols): download only these again; None in tests and replays
    now: pd.Timestamp | None = None
    live_clock: object = None  # callable on a live run; None on a replay or in a test (time stands still)
    _strategies: dict = field(default_factory=dict)

    def clock(self) -> str:
        ts = self.now if self.now is not None else pd.Timestamp.now(tz=NY)
        return ts.tz_convert("UTC").isoformat(timespec="seconds")

    def time_now(self, fallback: pd.Timestamp) -> pd.Timestamp:
        """The real time on a live run (read again now); `fallback` when time is simulated."""
        if self.live_clock is None:
            return fallback
        self.now = self.live_clock()
        return self.now

    def sched(self) -> dict:
        return self.settings.system["schedule"]

    def strategy(self, bot: BotSpec):
        if bot.id not in self._strategies:
            s = incubator.make(bot.strategy, bot.params)
            if bot.stage == "control" and isinstance(bot.control, dict):
                # a twin of a real strategy; without a `control:` block the bot's own
                # strategy is used as it is (e.g. coin_flip_control)
                s = ControlTwin(s, seed=int(bot.control.get("seed", 1)), mode=str(bot.control.get("mode", "auto")))
            self._strategies[bot.id] = s
        return self._strategies[bot.id]

    def close(self) -> None:
        self.broker.close()
        self.state.close()


def _default_refresh() -> dict:
    return store.refresh(None, verbose=False)


def _default_fetch(symbols: list[str]) -> dict:
    return store.refresh(symbols, verbose=False)


def _once(fn):
    """Run a refresh at most once per tick; later phases reuse its outcome (or its failure)."""
    result: dict = {}

    def run():
        if "error" in result:
            raise result["error"]
        if "done" not in result:
            try:
                result["done"] = fn()
            except Exception as exc:  # noqa: BLE001
                result["error"] = exc
                raise
        return result["done"]

    return run


def build_runtime(paths: Paths, settings: Settings, quotes=None, refresh="default", notifier=None) -> Runtime:
    system = settings.system
    costs = CostModel(float(system["costs"]["half_spread_bps"]), float(system["costs"]["slippage_bps"]))
    broker = SimBroker(paths.paper_db, settings.limits.virtual_equity, costs,
                       fractional=bool(system["execution"]["fractional_shares"]))
    state = StateStore(paths.paper_db)
    if notifier is None:
        notifier = Notifier(paths, enabled=bool(system["notifications"]["discord_enabled"]),
                            trade_batch_max=int(system["notifications"]["trade_batch_max"]))
    if quotes is None:
        quotes = qmod.YahooQuotes()
    fetch = None
    if refresh == "default":
        refresh = _default_refresh if (system["data"]["refresh_on_tick"] and not paths.sandbox) else None
        fetch = _default_fetch if refresh is not None else None
    if refresh is not None:
        refresh = _once(refresh)
    mirror = None
    if not paths.sandbox:
        try:
            mirror = AlpacaPaper.from_config(system, env_file=paths.env_file)
        except AlpacaPaperError as exc:
            # a non-paper URL or key in the config is someone trying to leave paper mode: stop
            raise SystemExit(f"paper-broker configuration refused: {exc}") from None
    rt = Runtime(paths, settings, broker, state, RiskManager(settings.limits), notifier, quotes, refresh, costs,
                 _logger(paths), mirror, fetch)
    broker.clock = rt.clock
    state.clock = rt.clock
    return rt


def _alert(rt: Runtime, session: str, severity: str, title: str, body: str = "", key: str | None = None) -> None:
    """Record an alert and send it. With a key, at most once per session."""
    if rt.state.record_alert(session, severity, title, body, key):
        rt.log.log(logging.WARNING if severity != "INFO" else logging.INFO, "%s %s | %s", severity, title, body)
        rt.notifier.send(severity, title, body)


def _news(rt: Runtime, session: str, kind: str, parts: list[str]) -> str:
    """The key for a warning about `parts` (funds, or funds and days), or "" when this session's warnings of that kind
    have named them all: after the close the lab asks again for fewer and fewer funds, and a shorter list is no news."""
    said = {p for a in rt.state.alerts(session) if (a["key"] or "").startswith(kind + " ")
            for p in a["key"][len(kind) + 1:].split("|")}
    return "" if set(parts) <= said else f"{kind} {'|'.join(sorted(parts))}"


def _say_kept(rt: Runtime, session: str, refreshed) -> None:
    """A warning when a download lacked days the stored files had (store.refresh put them back), one when a download was
    refused altogether, and one when a stored file could not be read and was replaced. Each is said once a session, and
    again only when it is about a fund or a day that was not named before."""
    entries = refreshed if isinstance(refreshed, dict) else {}
    lost: dict[str, list[str]] = {}
    for name, entry in entries.items():
        for day in entry.get("kept_sessions") or []:
            lost.setdefault(day, []).append(name)
    refused = {name: entry["refused"] for name, entry in entries.items() if entry.get("refused")}
    if key := _news(rt, session, "refresh:refused", list(refused)):
        _alert(rt, session, "WARNING", f"The price download was refused for {', '.join(sorted(refused))}",
               "; ".join(refused[name] for name in sorted(refused)) + ". The other funds were stored as usual. A bot that "
               "needs a day the kept file lacks stands aside.", key=key)
    broken = {name: entry["unreadable"] for name, entry in entries.items() if entry.get("unreadable")}
    if key := _news(rt, session, "refresh:unreadable", list(broken)):
        _alert(rt, session, "WARNING", f"A stored price file could not be read: {', '.join(sorted(broken))}",
               "; ".join(f"{name}: {why}" for name, why in sorted(broken.items())) + ". The new download has replaced it. "
               "If it happens again, the disk needs a look.", key=key)
    if key := _news(rt, session, "refresh:kept", [f"{name} {day}" for day, names in lost.items() for name in names]):
        which = "; ".join(f"{day}: {', '.join(sorted(names))}" for day, names in sorted(lost.items()))
        _alert(rt, session, "WARNING", f"The price download is missing {', '.join(sorted(lost))}",
               which + ". The days stored earlier were kept, so the bots read whole files. It usually heals by the next "
               "download; if it does not, the source needs a look.", key=key)


# ---------------------------------------------------------------------- prices
def _prev_closes(symbols: list[str], prev: pd.Timestamp) -> dict[str, float]:
    out: dict[str, float] = {}
    for sym in symbols:
        try:
            df = store.load(sym)
        except Exception:  # noqa: BLE001 - a symbol with no cache simply has no price
            continue
        if prev in df.index and math.isfinite(float(df.loc[prev, "close"])):
            out[sym] = float(df.loc[prev, "close"])
    return out


def _official_bars(symbols: list[str], session: pd.Timestamp) -> dict[str, dict | None]:
    out: dict[str, dict | None] = {}
    for sym in symbols:
        try:
            df = store.load(sym)
        except Exception:  # noqa: BLE001
            out[sym] = None
            continue
        if session in df.index:
            row = df.loc[session]
            if math.isfinite(float(row["open"])) and math.isfinite(float(row["close"])) and float(row["close"]) > 0:
                out[sym] = {"open": float(row["open"]), "close": float(row["close"]),
                            "dividend": float(row.get("dividend", 0.0) or 0.0)}
                continue
        out[sym] = None
    return out


def _held_symbols(rt: Runtime) -> set[str]:
    return {sym for (_, sym) in rt.broker.positions()}


def _base_panel(strat, prev: pd.Timestamp) -> tuple[Panel | None, str]:
    """Cached bars up to the previous session, or None and why not. Every fund needs its close for that session, both as
    traded and adjusted (the rules read the adjusted one)."""
    try:
        panel = build_panel(strat.symbols).truncate(prev)
    except Exception as exc:  # noqa: BLE001
        return None, f"the stored prices could not be read ({type(exc).__name__})"
    if not len(panel.sessions) or panel.sessions[-1] != prev or \
            not all(np.isfinite(panel.fields[f].loc[prev, strat.symbols].to_numpy(dtype=float)).all() for f in ("raw_c", "c")):
        return None, f"last bar is not {_d(prev)} (data is stale)"
    return panel, ""


def _carried(base: Panel, moved: dict[str, float] | None = None) -> Panel:
    """`base` with every price missing in the last RECENT_SESSIONS filled by the close before it: a day without a move.
    `moved` puts the missing prices of a fund that much higher (0.05) or lower (-0.05) instead."""
    out = base.copy()
    recent = out.sessions[-RECENT_SESSIONS:]
    for closes, others in (("c", ("o", "h", "l")), ("raw_c", ("raw_o",))):
        filled = out.fields[closes].ffill().loc[recent]
        for sym, move in (moved or {}).items():
            filled[sym] = filled[sym] * (1.0 + move)
        for name in (closes, *others):
            out.fields[name].loc[recent] = out.fields[name].loc[recent].fillna(filled)
    return out


def _choice(strat, base: Panel, weigh) -> tuple[dict[str, float], str]:
    """What the bot wants to hold, and why that cannot be trusted ("" when it can).

    `weigh(panel)` gives the weights. A day the price files lack (2026-12-23: they held that day but not the 22nd) can
    change a rule that adds up a month's returns, because it starts counting again after the hole. So the choice is
    worked out again with that day's prices carried over from the day before, and then with one fund's at a time
    MISSING_MOVE higher and lower; if any of these differ, the bot stands aside. A rule that only reads the calendar
    never differs, so its purchases and sales go on. Inside a month every one of the filled prices gives the month's
    return exactly; the higher and lower ones are for a missing month-end, where the count starts at the price nobody
    has."""
    desired = weigh(base)
    recent = [base.fields[f][list(strat.symbols)].iloc[-RECENT_SESSIONS:] for f in ("c", "o", "raw_c", "raw_o")]
    whole = np.logical_and.reduce([np.isfinite(f.to_numpy(dtype=float)).all(axis=1) for f in recent])
    tries = [{}, *({sym: move} for sym in strat.symbols for move in (MISSING_MOVE, -MISSING_MOVE))]
    if whole.all() or all(weigh(_carried(base, moved)) == desired for moved in tries):
        return desired, ""
    days = ", ".join(_d(day) for day in recent[0].index[~whole])
    return desired, f"the stored prices lack {days}, and that can change what it would hold"


def _panel_with_today(strat, base: Panel, session: pd.Timestamp, opens: dict, latest: dict, divs: dict,
                      vix: float | None) -> Panel:
    """base (bars up to yesterday) + today's row as far as it is known + an empty row for tomorrow.

    Strict strategies get today's open and nothing else. Near-close strategies also get
    the latest price as a stand-in for the close.
    """
    prev = base.sessions[-1]
    ext = base.extend(1)
    if ext.sessions[-1] != session:
        raise ValueError("calendar mismatch while extending the panel")
    for sym in strat.symbols:
        raw_c_prev = float(base.fields["raw_c"].loc[prev, sym])
        factor_prev = float(base.fields["c"].loc[prev, sym]) / raw_c_prev
        d = float(divs.get(sym, 0.0) or 0.0)
        # keep today's prices on the same total-return scale as the cached history
        factor = factor_prev / (1.0 - d / raw_c_prev) if 0.0 < d < raw_c_prev else factor_prev
        raw_o = float(opens[sym])
        ext.fields["raw_o"].loc[session, sym] = raw_o
        ext.fields["o"].loc[session, sym] = raw_o * factor
        if strat.near_close_proxy:
            last = float(latest[sym].price)
            ext.fields["raw_c"].loc[session, sym] = last
            ext.fields["c"].loc[session, sym] = last * factor
            ext.fields["h"].loc[session, sym] = max(raw_o, last) * factor
            ext.fields["l"].loc[session, sym] = min(raw_o, last) * factor
    if "RF" in ext.aux:
        ext.aux["RF"].loc[session] = ext.aux["RF"].loc[prev]
    if strat.near_close_proxy and vix is not None and "VIX" in ext.aux:
        ext.aux["VIX"].loc[session] = float(vix)
    return ext.extend(1)


# ---------------------------------------------------------------------- order routing
class _PhaseBook:
    """Portfolio-wide tallies for one phase, so each order is checked against the
    orders already accepted in the same phase."""

    def __init__(self, rt: Runtime, session: str, phase: str, prices: dict[str, float],
                 day_pnl_frac: float | None = None):
        self.session, self.phase = session, phase
        self.prices = prices
        self.portfolio_equity = rt.broker.equity(prices)
        self.portfolio_gross = rt.broker.positions_value(prices)
        self.pending_buys = 0.0
        self.pending_sells = 0.0
        self.existing = {o.client_order_id for o in rt.broker.orders(session=session)}
        self.review = rt.state.flag("portfolio_review") is not None
        self.kill = rt.paths.kill_file.exists()
        self.day_pnl_frac = day_pnl_frac
        self.pnl_measurable = True
        self.accepted: list[Order] = []
        self.rejected: list[Order] = []
        self.decisions = 0

    def context(self, is_session: bool, data_fresh: bool, before_cutoff: bool) -> RiskContext:
        return RiskContext(
            session=self.session, phase=self.phase, is_session=is_session, data_fresh=data_fresh,
            before_cutoff=before_cutoff, kill=self.kill, portfolio_equity=self.portfolio_equity,
            portfolio_gross=self.portfolio_gross, portfolio_pending_buys=self.pending_buys,
            portfolio_pending_sells=self.pending_sells, day_pnl_frac=self.day_pnl_frac,
            pnl_measurable=self.pnl_measurable, portfolio_review=self.review,
            existing_order_ids=set(self.existing), mode=config.EXECUTION_MODE)


def _exit_only(rt: Runtime, book: _PhaseBook, bot: BotSpec) -> bool:
    """This bot may only sell, whatever its rule wants (the kill switch, its own suspension or its stage). A shadow bot
    never sells: it writes down its choice, so it always needs one."""
    return bot.stage != "shadow" and (bot.stage in ("suspended", "retired") or book.kill
                                      or bool(rt.state.bot_risk(bot.id)["suspended"]))


def _route(rt: Runtime, book: _PhaseBook, bot: BotSpec, strat, tif: TIF, segment: str, target_session: str,
           desired: dict[str, float], ref: dict[str, float], proxy_syms: set[str], before_cutoff: bool) -> None:
    """Turn one bot's weights into decisions and (for trading stages) risk-checked orders."""
    S, phase, brk = book.session, book.phase, rt.broker
    risk_state = rt.state.bot_risk(bot.id)
    positions = brk.positions(bot.id)
    for sym, p in positions.items():
        if sym not in ref and sym in book.prices:
            ref[sym] = book.prices[sym]

    if bot.stage == "shadow":
        for sym in sorted(desired):
            rt.state.record_decision(S, phase, bot.id, bot.stage, sym, segment, target_session, desired[sym],
                                     desired[sym], 0.0, ref.get(sym), sym in proxy_syms, "shadow", None,
                                     "shadow stage: decision logged, no order")
            book.decisions += 1
        with brk.conn:
            brk.log_event("SIGNAL", S, bot.id, "", stage="shadow", segment=segment, target_session=target_session,
                          weights=desired)
        return

    exit_only = _exit_only(rt, book, bot)
    effective = {s: 0.0 for s in desired} if exit_only else dict(desired)
    size_mult = float(risk_state["size_mult"])

    if bot.sends_orders and not exit_only and not brk.is_funded(bot.id) and any(v > 0 for v in effective.values()):
        frac, clipped = rt.risk.capital_fraction(bot.capital_fraction)
        if clipped:
            _alert(rt, S, "WARNING", f"{bot.id}: capital fraction cut to the {frac:.0%} cap",
                   f"bots.yaml asks for {bot.capital_fraction:.0%}", key=f"cap:{bot.id}")
        if not brk.fund_bot(bot.id, frac * rt.risk.limits.virtual_equity, S):
            _alert(rt, S, "ERROR", f"{bot.id}: not funded, the reserve cannot cover its sleeve",
                   f"reserve ${brk.reserve():,.2f}", key=f"fund:{bot.id}")
    if not brk.is_funded(bot.id) and not positions:
        for sym in sorted(desired):
            rt.state.record_decision(S, phase, bot.id, bot.stage, sym, segment, target_session, desired[sym], 0.0,
                                     0.0, ref.get(sym), sym in proxy_syms, "unfunded" if desired[sym] > 0 else "flat",
                                     None, "")
            book.decisions += 1
        return

    sleeve_equity = brk.cash(bot.id) + sum(p.qty * float(ref.get(sym, p.avg_price)) for sym, p in positions.items())
    orders, rows = allocator.plan_orders(
        bot.id, S, phase, tif, effective, size_mult, sleeve_equity, positions, ref,
        cash_buffer=float(rt.settings.system["execution"]["cash_buffer"]),
        min_order_value=rt.risk.limits.min_order_value)
    view = BotRiskView(bot.id, bot.stage, brk.cash(bot.id), sleeve_equity,
                       {s: p.qty for s, p in positions.items()}, bool(risk_state["suspended"]))
    notes: dict[str, str] = {}
    for o in orders:
        with brk.conn:
            brk.log_event("SIGNAL", S, bot.id, o.client_order_id, symbol=o.symbol, side=o.side.value,
                          strategy_weight=o.strategy_weight, target_weight=o.target_weight, segment=segment,
                          target_session=target_session, ref_price=o.ref_price, proxy=o.symbol in proxy_syms)
        decision = rt.risk.check(o, view, book.context(True, True, before_cutoff))
        with brk.conn:
            brk.log_event("RISK_CHECK", S, bot.id, o.client_order_id, approved=decision.approved,
                          checks=decision.checks, reasons=decision.reasons, qty_asked=o.qty, qty_allowed=decision.qty)
        if o.client_order_id in book.existing:
            notes[o.symbol] = "duplicate id: ignored"
            continue
        book.existing.add(o.client_order_id)
        brk.record(o)
        if not decision.approved:
            book.rejected.append(brk.reject(o, decision.reason))
            notes[o.symbol] = f"rejected: {decision.reason}"
            continue
        if not o.sell_all:
            o.qty = min(o.qty, decision.qty)
        accepted = brk.submit(o)
        if accepted.state is not OrderState.ACCEPTED:
            book.rejected.append(accepted)
            notes[o.symbol] = f"rejected: {accepted.reason}"
            continue
        book.accepted.append(accepted)
        value = accepted.qty * accepted.ref_price
        if accepted.side is Side.BUY:
            view.pending_buy_value += value
            book.pending_buys += value
        else:
            view.pending_sell_value += value
            view.pending_sell_qty[accepted.symbol] = view.pending_sell_qty.get(accepted.symbol, 0.0) + accepted.qty
            book.pending_sells += value
    for row in rows:
        sym = row["symbol"]
        rt.state.record_decision(S, phase, bot.id, bot.stage, sym, segment, target_session,
                                 desired.get(sym, 0.0), row["effective_weight"], row["in_force_weight"],
                                 row["ref_price"], sym in proxy_syms, row["action"], row["order_id"],
                                 notes.get(sym, row["note"]))
        book.decisions += 1


def _mirror_targets(rt: Runtime, book: _PhaseBook, tif: TIF) -> None:
    """Copy the net position the paper-stage bots should hold after this auction to the paper broker."""
    if rt.mirror is None:
        return
    paper_ids = {b.id for b in rt.settings.bots if b.stage == "paper"}
    desired: dict[str, float] = {}
    for (bot_id, sym), p in rt.broker.positions().items():
        if bot_id in paper_ids:
            desired[sym] = desired.get(sym, 0.0) + p.qty
    for o in book.accepted:
        if o.bot_id not in paper_ids:
            continue
        held = desired.get(o.symbol, 0.0)
        desired[o.symbol] = held + o.qty if o.side is Side.BUY else (0.0 if o.sell_all else max(held - o.qty, 0.0))
    try:
        for m in rt.mirror.mirror_targets(desired, book.session, book.phase, tif.value):
            rt.state.record_mirror(book.session, book.phase, m)
    except AlpacaPaperError as exc:
        _alert(rt, book.session, "ERROR", "Paper-broker mirror failed (the local book is unaffected)", str(exc),
               key=f"mirror:{book.phase}")


def _mirror_sync(rt: Runtime, session: str) -> None:
    """Ask the paper broker what became of the mirrored orders (for comparison only)."""
    if rt.mirror is None:
        return
    done = ("filled", "skipped", "canceled", "expired", "rejected")
    try:
        for row in rt.state.mirror_rows(session):
            if row["status"] in done:
                continue
            info = rt.mirror.order_by_client_id(row["client_order_id"])
            if info:
                price = info.get("filled_avg_price")
                rt.state.set_mirror_fill(row["client_order_id"], str(info.get("status", row["status"])),
                                         float(price) if price not in (None, "") else None)
    except Exception as exc:  # noqa: BLE001 - the mirror is a comparison, never a dependency
        rt.log.warning("mirror sync failed: %s", type(exc).__name__)


def _notify_fills(rt: Runtime, session: str, phase: str, fills: list) -> None:
    if not fills:
        return
    rows = []
    for f in fills:
        bot = rt.settings.bot(f.bot_id)
        order = rt.broker.get_order(f.order_id)
        d = f.to_dict()
        d["strategy"] = f"{bot.strategy} {bot.params} [{bot.stage}]" if bot else ""
        if order is not None:
            d["reason"] = ("exit: target weight is now 0" if order.sell_all
                           else f"target weight now {order.target_weight:.2f}; sized on ${order.ref_price:,.2f}")
        rows.append(d)
    rt.notifier.trades(session, phase, rows)


# ---------------------------------------------------------------------- phases
def _retry(rt: Runtime, session: str, phase: str, why: str, severity: str = "WARNING") -> dict:
    rt.state.set_phase(session, phase, "RETRY", reason=why)
    _alert(rt, session, severity, f"{phase} waiting: {why}",
           "No orders are sent until this clears." if phase in ORDER_PHASES else
           "The day's books are not closed until this clears; it is tried again on the next runs.",
           key=f"retry:{phase}:{why[:60]}")
    return {"status": "PENDING", "reason": why}


def _refresh_failed(exc: Exception) -> str:
    return f"data refresh failed ({type(exc).__name__}): {str(exc)[:200]}"


def _pre_open(rt: Runtime, T: pd.Timestamp, now: pd.Timestamp, w: dict) -> dict:
    S, prev = _d(T), cal.previous_session(T)
    if rt.refresh is not None:
        try:
            _say_kept(rt, S, rt.refresh())
        except Exception as exc:  # noqa: BLE001 - any refresh failure means: do not trade on old data
            return _retry(rt, S, "PRE_OPEN", _refresh_failed(exc), "ERROR")
    bots = rt.settings.bots
    universe = sorted({s for b in bots for s in _safe_symbols(rt, b)} | _held_symbols(rt))
    book = _PhaseBook(rt, S, "PRE_OPEN", _prev_closes(universe, prev))
    stale: dict[str, str] = {}
    for bot in bots:
        try:
            strat = rt.strategy(bot)
        except Exception as exc:  # noqa: BLE001
            _alert(rt, S, "ERROR", f"{bot.id}: strategy could not be built", str(exc), key=f"build:{bot.id}")
            continue
        base, why = _base_panel(strat, prev)
        if base is None:
            stale[bot.id] = why
            continue
        if base.extend(1).sessions[-1] != T:
            stale[bot.id] = "the calendar and the stored prices disagree"
            continue

        def weigh(panel, strat=strat):
            _, wd = strat.weights(panel.extend(1))
            return {s: _clean_weight(wd.loc[T, s]) for s in strat.symbols}

        desired, why = _choice(strat, base, weigh)
        if why and not _exit_only(rt, book, bot):            # a doubtful choice never holds up a sale of everything
            stale[bot.id] = why
            continue
        ref = {s: float(base.fields["raw_c"].loc[prev, s]) for s in strat.symbols}
        _route(rt, book, bot, strat, TIF.OPG, "day", S, desired, ref, set(), rt.time_now(now) <= w["pre_open"][1])
    if bots and len(stale) == len(bots):
        return _retry(rt, S, "PRE_OPEN", _reasons(stale))
    if stale:
        _alert(rt, S, "WARNING", f"Stale data: {len(stale)} bot(s) stood aside at the open",
               _reasons(stale, names=True), key="stale:PRE_OPEN")
    _mirror_targets(rt, book, TIF.OPG)
    detail = {"orders": len(book.accepted), "rejected": len(book.rejected), "decisions": book.decisions,
              "stale_bots": list(stale), "bots": len(bots), "kill": book.kill}
    rt.state.set_phase(S, "PRE_OPEN", "DONE", **detail)
    stages = {st: sum(1 for b in bots if b.stage == st) for st in ("paper", "control", "shadow", "suspended")}
    rt.notifier.send(
        "INFO", f"Pre-open check passed, {S}",
        f"Data is current through {_d(prev)}" + (f", except for {', '.join(stale)}, which stood aside" if stale else "")
        + ". Bots: " + ", ".join(f"{n} {st}" for st, n in stages.items() if n)
        + f". Orders queued for the open: {len(book.accepted)}; rejected: {len(book.rejected)}."
        + (" KILL SWITCH IS ON." if book.kill else ""))
    return {"status": "DONE", **detail}


def _reasons(stale: dict[str, str], names: bool = False) -> str:
    """Why bots stood aside, each reason once (with the bots it stopped)."""
    by: dict[str, list[str]] = {}
    for bot, why in stale.items():
        by.setdefault(why, []).append(bot)
    return "; ".join(f"{', '.join(ids)}: {why}" if names else why for why, ids in by.items())


def _safe_symbols(rt: Runtime, bot: BotSpec) -> list[str]:
    try:
        return list(rt.strategy(bot).symbols)
    except Exception:  # noqa: BLE001
        return []


def _post_open(rt: Runtime, T: pd.Timestamp, now: pd.Timestamp, official: dict | None = None) -> dict:
    S = _d(T)
    accepted = [o for o in rt.broker.orders(session=S, tif=TIF.OPG) if o.state is OrderState.ACCEPTED]
    if not accepted:
        rt.state.set_phase(S, "POST_OPEN", "DONE", fills=0)
        return {"status": "DONE", "fills": 0}
    symbols = sorted({o.symbol for o in accepted})
    if official is not None:
        prices = {s: official[s]["open"] for s in symbols if official.get(s)}
    else:
        prices = rt.quotes.session_open(symbols, T)
        missing = [s for s in symbols if s not in prices]
        if missing:
            rt.state.set_phase(S, "POST_OPEN", "RETRY", waiting_for=missing)
            return {"status": "PENDING", "reason": f"official open not available yet for {missing}"}
    fills = rt.broker.fill_auction(S, TIF.OPG, prices)
    rt.state.set_phase(S, "POST_OPEN", "DONE", fills=len(fills), booked_from="official bar" if official else "quote")
    _mirror_sync(rt, S)
    _notify_fills(rt, S, "POST_OPEN", fills)
    return {"status": "DONE", "fills": len(fills)}


def _pre_close(rt: Runtime, T: pd.Timestamp, now: pd.Timestamp, w: dict) -> dict:
    S, prev, nxt = _d(T), cal.previous_session(T), cal.next_session(T)
    bots = rt.settings.bots
    universe = sorted({s for b in bots for s in _safe_symbols(rt, b)} | _held_symbols(rt))
    max_age = float(rt.settings.system["data"]["max_quote_age_seconds"])
    latest = rt.quotes.latest(universe, now) if universe else {}
    opens = rt.quotes.session_open(universe, T) if universe else {}
    divs = rt.quotes.dividends(universe, T) if universe else {}
    fresh = {s: q for s, q in latest.items() if qmod.is_fresh(q, now, max_age)}
    prices = {s: q.price for s, q in fresh.items()}

    last = rt.broker.last_snapshot(PORTFOLIO)
    start_equity = float(last["equity"]) if last else rt.broker.virtual_equity
    held = _held_symbols(rt)
    day_frac = None
    if held and held <= set(prices) and start_equity > 0:
        day_frac = rt.broker.equity(prices) / start_equity - 1.0
    book = _PhaseBook(rt, S, "PRE_CLOSE", prices, day_frac)
    book.pnl_measurable = not held or held <= set(prices)
    if not book.pnl_measurable:
        _alert(rt, S, "WARNING", "Today's P&L cannot be measured: no new entries at this close",
               "A held position has no fresh quote, so the daily loss limit cannot be checked.", key="pnl_unknown")
    if rt.risk.daily_loss_hit(day_frac):
        _alert(rt, S, "WARNING", f"Daily loss limit reached ({day_frac:+.2%}): no new entries today",
               "Exits still go through.", key="daily_loss")

    vix = None
    stale: dict[str, str] = {}
    for bot in bots:
        try:
            strat = rt.strategy(bot)
        except Exception as exc:  # noqa: BLE001
            _alert(rt, S, "ERROR", f"{bot.id}: strategy could not be built", str(exc), key=f"build:{bot.id}")
            continue
        need = set(strat.symbols) | set(rt.broker.positions(bot.id))
        base, why = _base_panel(strat, prev)
        if base is not None and (any(s not in fresh for s in need) or any(s not in opens for s in strat.symbols)):
            why = "quotes are missing or older than the limit"
        if why:
            stale[bot.id] = why
            continue
        if strat.near_close_proxy and vix is None:
            vix = rt.quotes.aux_latest("VIX", T, now)

        def weigh(panel, strat=strat):
            wn, _ = strat.weights(_panel_with_today(strat, panel, T, opens, fresh, divs, vix))
            return {s: _clean_weight(wn.loc[nxt, s]) for s in strat.symbols}

        desired, why = _choice(strat, base, weigh)
        if why and not _exit_only(rt, book, bot):            # a doubtful choice never holds up a sale of everything
            stale[bot.id] = why
            continue
        ref = {s: fresh[s].price for s in need}
        proxy = set(strat.symbols) if strat.near_close_proxy else set()
        _route(rt, book, bot, strat, TIF.CLS, "night", _d(nxt), desired, ref, proxy,
               rt.time_now(now) <= w["close_cutoff"])
    if bots and len(stale) == len(bots):
        return _retry(rt, S, "PRE_CLOSE", _reasons(stale))
    if stale:
        _alert(rt, S, "WARNING", f"{len(stale)} bot(s) stood aside at the close",
               _reasons(stale, names=True), key="stale:PRE_CLOSE")
    _mirror_targets(rt, book, TIF.CLS)
    detail = {"orders": len(book.accepted), "rejected": len(book.rejected), "decisions": book.decisions,
              "stale_bots": list(stale), "day_pnl_frac": day_frac, "quote_source": getattr(rt.quotes, "name", "?")}
    rt.state.set_phase(S, "PRE_CLOSE", "DONE", **detail)
    return {"status": "DONE", **detail}


def _update_risk(rt: Runtime, S: str) -> list[str]:
    """Apply the drawdown ladders after the close. Suspension is sticky: only a person clears it."""
    events: list[str] = []
    for bot in rt.settings.bots:
        if not rt.broker.is_funded(bot.id):
            continue
        dd = rt.broker.drawdown(bot.id)["dd"]
        prev = rt.state.bot_risk(bot.id)
        state, mult = RiskManager.drawdown_state(dd, bot.dd_halve, bot.dd_suspend)
        suspended = bool(prev["suspended"]) or state == "suspended"
        if suspended:
            state, mult = "suspended", 0.0
        if state != prev["state"]:
            msg = f"{bot.id}: drawdown {dd:.2%} -> {state}"
            events.append(msg)
            sev = "CRITICAL" if state == "suspended" else ("WARNING" if state == "halved" else "INFO")
            detail = {"suspended": "Flat from the next auction. Stays suspended until `qlab review-clear --bot` after a review.",
                      "halved": "Position size is halved until the drawdown recovers.",
                      "ok": "Back inside its drawdown limit; full size applies to the next entry."}[state]
            _alert(rt, S, sev, f"Bot {state}: {bot.id} (drawdown {dd:.2%})", detail, key=f"dd:{bot.id}:{state}")
        rt.state.set_bot_risk(bot.id, state, mult, suspended, dd,
                              f"dd_halve={bot.dd_halve} dd_suspend={bot.dd_suspend}")
    pdd = rt.broker.drawdown(PORTFOLIO)["dd"]
    if rt.risk.portfolio_needs_review(pdd) and rt.state.flag("portfolio_review") is None:
        rt.state.set_flag("portfolio_review", f"{S}: drawdown {pdd:.2%}")
        events.append(f"portfolio drawdown {pdd:.2%}: review opened, entries stopped")
        _alert(rt, S, "CRITICAL", f"Portfolio drawdown {pdd:.2%}: review required",
               "No new entries until `qlab review-clear`. Exits still go through.", key="portfolio_review")
    return events


def _parity_check(rt: Runtime, T: pd.Timestamp) -> dict:
    """Re-compute today's decisions on final data. A difference means the live path saw
    something the backtest would not (or the near-close stand-in price misled it)."""
    S, nxt = _d(T), cal.next_session(T)
    by_bot: dict[str, list[dict]] = {}
    for d in rt.state.decisions(S):
        by_bot.setdefault(d["bot_id"], []).append(d)
    checked, mismatches, max_proxy = 0, [], 0.0
    for bot_id, rows in by_bot.items():
        bot = rt.settings.bot(bot_id)
        if bot is None:
            continue
        try:
            strat = rt.strategy(bot)
            final = build_panel(strat.symbols).truncate(T)
            if not len(final.sessions) or final.sessions[-1] != T:
                continue
            wn, wd = strat.weights(final.extend(1))
        except Exception as exc:  # noqa: BLE001
            mismatches.append({"bot_id": bot_id, "symbol": "*", "segment": "*", "error": str(exc)})
            continue
        for d in rows:
            sym = d["symbol"]
            if sym not in strat.symbols:
                continue
            re = _clean_weight(wd.loc[T, sym] if d["segment"] == "day" else wn.loc[nxt, sym])
            ok = abs(re - float(d["strategy_weight"])) < 1e-9
            proxy_bps = None
            if d["proxy"] and d["ref_price"]:
                official = float(final.fields["raw_c"].loc[T, sym])
                proxy_bps = (float(d["ref_price"]) / official - 1.0) * 1e4
                max_proxy = max(max_proxy, abs(proxy_bps))
            rt.state.record_parity(S, bot_id, sym, d["segment"], float(d["strategy_weight"]), re, ok, proxy_bps)
            checked += 1
            if not ok:
                mismatches.append({"bot_id": bot_id, "symbol": sym, "segment": d["segment"],
                                   "decided": float(d["strategy_weight"]), "recomputed": re, "proxy_bps": proxy_bps})
    if mismatches:
        _alert(rt, S, "WARNING", f"Decision check: {len(mismatches)} decision(s) differ on final data",
               "; ".join(f"{m['bot_id']} {m['symbol']} {m['segment']}" for m in mismatches[:8]), key="parity")
    return {"checked": checked, "mismatches": mismatches, "max_proxy_bps": max_proxy}


def _open_reconciliation(rt: Runtime, S: str, bars: dict) -> list[dict]:
    """Compare the open prices used for booking with the official bar."""
    out = []
    for f in rt.broker.fills(session=S):
        if f["tif"] != TIF.OPG.value or not bars.get(f["symbol"]):
            continue
        bps = (f["raw_price"] / bars[f["symbol"]]["open"] - 1.0) * 1e4
        if abs(bps) > 2.0:
            out.append({"symbol": f["symbol"], "bot_id": f["bot_id"], "booked": f["raw_price"],
                        "official": bars[f["symbol"]]["open"], "bps": bps})
    return out


def _credit_dividends(rt: Runtime, day: pd.Timestamp) -> list[dict]:
    """Credit the dividends with ex-date `day` to whoever held the fund at the close before it; each one once.

    Nothing is asked of the broker when nothing was held at that very close: it looks back to the last session
    anything was held, however long ago, and would pay a bot that had sold since (found 2026-12-24: IEF's dividends of
    2026-12-01 and 2026-12-18 would have gone to a coin that sold on 2026-11-30, had the file shown them in time)."""
    before = _d(cal.previous_session(day))
    held = {r["symbol"] for r in rt.broker.conn.execute("SELECT symbol FROM positions_eod WHERE session=?", (before,))}
    bars = _official_bars(sorted(held), day)
    paid = {s: b["dividend"] for s, b in bars.items() if b is not None and b["dividend"] > 0}
    return rt.broker.credit_dividends(_d(day), paid) if paid else []


def _late_dividends(rt: Runtime, T: pd.Timestamp) -> list[dict]:
    """Credit what the stored prices now show for the last DIVIDEND_LOOKBACK sessions and did not when each was booked:
    a file can carry a session's prices before its dividend (SPY on 2026-12-18)."""
    S = _d(T)
    credited = []
    for day in cal.sessions(T - pd.Timedelta(days=30), cal.previous_session(T))[-DIVIDEND_LOOKBACK:]:
        credited += [{**c, "session": _d(day)} for c in _credit_dividends(rt, day)]
    if credited:
        _alert(rt, S, "WARNING", f"{len(credited)} dividend(s) booked late",
               "; ".join(f"{c['symbol']} of {c['session']}: ${c['amount']:,.2f} to {c['bot_id']}" for c in credited)
               + ". The price file showed no dividend when that day was booked. It is counted in today's result.",
               key="dividend:late")
    return credited


def _post_close(rt: Runtime, T: pd.Timestamp, now: pd.Timestamp) -> dict:
    from ..reports import daily as daily_report
    from ..reports import dashboard

    S = _d(T)
    if rt.refresh is not None:
        try:
            _say_kept(rt, S, rt.refresh())
        except Exception as exc:  # noqa: BLE001
            return _retry(rt, S, "POST_CLOSE", _refresh_failed(exc))
    bots = rt.settings.bots
    need = {o.symbol for o in rt.broker.open_orders(session=S)} | _held_symbols(rt) \
        | {d["symbol"] for d in rt.state.decisions(S)}
    bars = _official_bars(sorted(need), T)
    missing = [s for s, b in bars.items() if b is None]
    if missing:
        return _retry(rt, S, "POST_CLOSE", f"official bar for {S} not in the data yet ({', '.join(missing[:6])})")

    # anything the order phases never got to is now final
    for ph in ORDER_PHASES:
        if not rt.state.phase_final(S, ph):
            was_retrying = rt.state.phase_status(S, ph) == "RETRY"
            rt.state.set_phase(S, ph, "FAILED" if was_retrying else "SKIPPED",
                               reason="window passed; no orders were sent")
    if not rt.state.phase_final(S, "POST_OPEN"):
        _post_open(rt, T, now, official=bars)

    closes = {s: b["close"] for s, b in bars.items()}
    fills = rt.broker.fill_auction(S, TIF.CLS, closes)
    expired = rt.broker.expire_open(S, "not filled by the end of the session")
    late = _late_dividends(rt, T)
    credited = _credit_dividends(rt, T)
    snap = rt.broker.snapshot_eod(S, closes)
    risk_events = _update_risk(rt, S)
    for bot in bots:
        if bot.stage == "retired" and rt.broker.is_funded(bot.id) and not rt.broker.positions(bot.id):
            rt.broker.release_bot(bot.id, S)
    parity = _parity_check(rt, T)
    _mirror_sync(rt, S)
    recon = _open_reconciliation(rt, S, bars)
    if recon:
        _alert(rt, S, "WARNING", f"{len(recon)} opening fill(s) were booked off the official open",
               "; ".join(f"{r['symbol']} {r['bps']:+.1f} bps" for r in recon[:8]), key="open_recon")
    _notify_fills(rt, S, "POST_CLOSE", fills)

    detail = {"fills": len(fills), "expired": len(expired), "dividends": len(credited), "late_dividends": len(late),
              "equity": snap["portfolio"]["equity"], "pnl_day": snap["portfolio"]["pnl_day"],
              "risk_events": risk_events, "parity_checked": parity["checked"],
              "parity_mismatches": len(parity["mismatches"]), "max_proxy_bps": parity["max_proxy_bps"],
              "open_reconciliation": recon}
    rt.state.set_phase(S, "POST_CLOSE", "DONE", **detail)
    report = None
    try:
        md, js, report = daily_report.write_report(rt.paths, S, rt.settings, broker=rt.broker, state=rt.state)
        dashboard.write_dashboard(rt.paths, rt.settings, broker=rt.broker, state=rt.state)
        detail["report"] = str(md)
    except Exception as exc:  # noqa: BLE001 - a report failure must not undo the bookkeeping
        rt.log.exception("report failed")
        _alert(rt, S, "ERROR", "Daily report could not be written", f"{type(exc).__name__}: {exc}", key="report")
    if report is not None and rt.settings.system["notifications"]["daily_digest"]:
        rt.notifier.digest(report)
    return {"status": "DONE", **detail}


# ---------------------------------------------------------------------- the tick
def _backoff(rt: Runtime, S: str, phase: str, now: pd.Timestamp) -> bool:
    """After three failed attempts, try a bookkeeping phase only every half hour; every five minutes while another bot
    still waits for this download (PRICES_UNTIL)."""
    p = rt.state.phase(S, phase)
    if not p or p["status"] != "RETRY" or p["attempts"] < 3 or not p["at"]:
        return False
    last = pd.Timestamp(p["at"])
    last = last.tz_localize("UTC") if last.tzinfo is None else last
    wait = 5 if now <= cal.session_close(pd.Timestamp(S)) + PRICES_UNTIL else RETRY_BACKOFF_MIN
    return (now.tz_convert("UTC") - last) < pd.Timedelta(minutes=wait)


def _unbooked(rt: Runtime, before: pd.Timestamp) -> list[str]:
    """Earlier sessions whose close was never booked: those a run started, and those no run touched at all (the Mac was
    off all day), which leave no row and are found from the exchange calendar."""
    out = set(rt.state.unfinished_sessions(before=_d(before)))
    booked = rt.state.last_booked(before=_d(before))
    if booked and not rt.paths.sandbox and (rt.settings.bots or rt.broker.positions()):
        days = [_d(x) for x in cal.sessions(cal.next_session(pd.Timestamp(booked)), before) if x < before]
        for day in [x for x in days[-CATCH_UP_SESSIONS:] if not rt.state.phases_for(x)]:
            out.add(day)
            _alert(rt, day, "WARNING", f"No run at all on {day}", "Nothing was recorded that day: the Mac was off or "
                   "asleep, or the program could not start. No decision was made and no order was sent; the day's close "
                   "is booked now, late.", key="missed_day")
    return sorted(out)


def _late_prices(rt: Runtime, T: pd.Timestamp, now: pd.Timestamp, w: dict) -> None:
    """The close is booked as soon as the fund bots' own funds have today's bar. The stack bot decides on others too,
    and waits for them until 55 minutes after the close: keep asking for those still behind until PRICES_UNTIL."""
    if rt.fetch is None or not w["post_close_from"] <= now <= w["close"] + PRICES_UNTIL:
        return
    try:
        behind = store.behind(T)
        if not behind:
            return
        _say_kept(rt, _d(T), rt.fetch(behind))
        left = store.behind(T)
        rt.log.info("late prices: asked again for %s; still behind: %s", ", ".join(behind), ", ".join(left) or "none")
    except Exception as exc:  # noqa: BLE001 - asked again on the next run; the other bots still start after this
        rt.log.warning("late prices: %s: %s", type(exc).__name__, str(exc)[:200])


def _run_phase(rt: Runtime, S: str, phase: str, fn, out: dict) -> None:
    try:
        res = fn()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - one broken phase must not take the others down
        rt.log.exception("%s %s failed", S, phase)
        rt.state.set_phase(S, phase, "RETRY", error=f"{type(exc).__name__}: {exc}")
        _alert(rt, S, "ERROR", f"{phase} raised {type(exc).__name__}", str(exc)[:500], key=f"error:{phase}")
        out["failed"].append(f"{S}:{phase}")
        return
    rt.log.info("%s %s -> %s", S, phase, res)
    (out["ran"] if res.get("status") == "DONE" else out["pending"]).append(f"{S}:{phase}")
    out.setdefault("detail", {})[f"{S}:{phase}"] = res


def _skip_window(rt: Runtime, S: str, phase: str, out: dict) -> None:
    was_retrying = rt.state.phase_status(S, phase) == "RETRY"
    status = "FAILED" if was_retrying else "SKIPPED"
    why = ("the problem did not clear inside the window; no orders were sent" if was_retrying
           else "no tick ran inside the window; no orders were sent")
    rt.state.set_phase(S, phase, status, reason=why)
    _alert(rt, S, "WARNING", f"{phase} {status.lower()} for {S}", why.capitalize() + ". Late orders are never sent.",
           key=f"skip:{phase}")
    out["skipped"].append(f"{S}:{phase}")


def _tick_locked(rt: Runtime, now: pd.Timestamp, clock=None) -> dict:
    """Run what is due. With `clock` (a live run) the time is read again before every decision."""

    def current() -> pd.Timestamp:
        nonlocal now
        if clock is not None:
            now = clock()
        rt.now = now
        return now

    rt.live_clock = clock
    current()
    out: dict = {"now": now.isoformat(), "session": None, "market": "closed", "ran": [], "skipped": [],
                 "pending": [], "failed": []}
    today = now.tz_localize(None).normalize()
    rt.state.set_flag("last_tick", now.isoformat())

    # 1) bookkeeping for earlier sessions that never had their close booked (e.g. the Mac was asleep)
    for s in _unbooked(rt, today):
        t = current()
        if not _backoff(rt, s, "POST_CLOSE", t):
            _run_phase(rt, s, "POST_CLOSE", lambda s=s, t=t: _post_close(rt, pd.Timestamp(s), t), out)

    # 2) today's session
    if not cal.is_session(today):
        return out
    S = _d(today)
    out["session"], out["market"] = S, "session"
    if not rt.settings.bots and not rt.broker.positions() and not rt.broker.open_orders():
        # nothing configured and nothing held: no downloads, no reports, no messages
        out["idle"] = True
        return out
    w = windows(today, rt.sched())
    # if an earlier close is still unbooked, the book does not show what is really held:
    # no new orders until it is (bookkeeping phases carry on)
    behind = _unbooked(rt, today)

    def order_phase(phase: str, fn):
        if behind:
            return lambda: _retry(rt, S, phase, f"the close of {behind[0]} is not booked yet")
        return fn

    if not rt.state.phase_final(S, "PRE_OPEN"):
        t = current()
        if w["pre_open"][0] <= t <= w["pre_open"][1]:
            _run_phase(rt, S, "PRE_OPEN", order_phase("PRE_OPEN", lambda: _pre_open(rt, today, t, w)), out)
        elif t > w["pre_open"][1]:
            _skip_window(rt, S, "PRE_OPEN", out)
    if not rt.state.phase_final(S, "POST_OPEN"):
        t = current()
        if t >= w["post_open_from"]:
            _run_phase(rt, S, "POST_OPEN", lambda: _post_open(rt, today, t), out)
    if not rt.state.phase_final(S, "PRE_CLOSE"):
        t = current()
        if w["pre_close"][0] <= t <= w["pre_close"][1]:
            _run_phase(rt, S, "PRE_CLOSE", order_phase("PRE_CLOSE", lambda: _pre_close(rt, today, t, w)), out)
        elif t > w["pre_close"][1]:
            _skip_window(rt, S, "PRE_CLOSE", out)
    if not rt.state.phase_final(S, "POST_CLOSE"):
        t = current()
        if t >= w["post_close_from"] and not _backoff(rt, S, "POST_CLOSE", t):
            _run_phase(rt, S, "POST_CLOSE", lambda: _post_close(rt, today, t), out)
    else:
        _late_prices(rt, today, current(), w)
    out["now"] = current().isoformat()
    return out


STOCK_BOT = None            # tests replace it with a callable (now, notifier) -> dict; None: qlab.stockbot's hook


def _stock_bot(rt: Runtime, now: pd.Timestamp, out: dict) -> None:
    """League 4's stock bot (qlab/stockbot, docs/STOCK-BOT.md): when a phase of it is due, start its own run
    (qlab.stockbot.runner: a separate process with its own lock and time budget) and return at once, so the stock
    bot can never hold up the fund bots. Wrapped: a failure here is logged and alerted (at most once a day) and never
    stops or fails the fund bots' tick."""
    if rt.paths.sandbox and STOCK_BOT is None:
        return                      # replays and tests of the fund tick never touch the stock bot's ledger
    try:
        if STOCK_BOT is not None:
            res = STOCK_BOT(now, rt.notifier)
        else:
            from ..stockbot.runner import launch
            res = launch(now, rt.notifier)
        out["stockbot"] = res
    except Exception as exc:  # noqa: BLE001 - the stock bot must never take the fund tick down
        rt.log.exception("stock bot failed")
        day = _d(pd.Timestamp(now).tz_convert(NY).tz_localize(None)) if pd.Timestamp(now).tzinfo else _d(now)
        with contextlib.suppress(Exception):
            _alert(rt, day, "ERROR", f"Stock bot raised {type(exc).__name__}",
                   f"{str(exc)[:400]} The fund bots were not affected; the stock bot tries again on the next tick.",
                   key="stockbot:error")
        out["stockbot"] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}


OPTIONS_BOT = None          # tests replace it with a callable (now, notifier) -> dict; None: qlab.optionsbot's hook


def _options_bot(rt: Runtime, now: pd.Timestamp, out: dict) -> None:
    """The options bot (qlab/optionsbot, docs/OPTIONS-BOT.md), right after the stock bot: when a phase of it is due,
    start its own run (qlab.optionsbot.runner: a separate process with its own lock and time budget) and return at
    once, so it can never hold up the fund bots. Wrapped: a failure here is logged and alerted (at most once a day)
    and never stops or fails the fund bots' tick."""
    if rt.paths.sandbox and OPTIONS_BOT is None:
        return                      # replays and tests of the fund tick never touch the options bot's ledger
    try:
        if OPTIONS_BOT is not None:
            res = OPTIONS_BOT(now, rt.notifier)
        else:
            from ..optionsbot.runner import launch
            res = launch(now, rt.notifier)
        out["optionsbot"] = res
    except Exception as exc:  # noqa: BLE001 - the options bot must never take the fund tick down
        rt.log.exception("options bot failed")
        day = _d(pd.Timestamp(now).tz_convert(NY).tz_localize(None)) if pd.Timestamp(now).tzinfo else _d(now)
        with contextlib.suppress(Exception):         # plain text: a broken options package must not silence it
            _alert(rt, day, "ERROR", f"Options bot [SHADOW]: raised {type(exc).__name__}",
                   f"{str(exc)[:400]} The fund bots were not affected; the options bot tries again on the next tick."
                   "\n\nPAPER trading, SHADOW stage: no order was sent anywhere.\n"
                   "The options bot's cards are UNPROVEN: judged only forward, in shadow, against a control.",
                   key="optionsbot:error")
        out["optionsbot"] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}


STACK_BOT = None            # tests replace it with a callable (now) -> dict; None: qlab.stackbot's hook


def _stack_bot(rt: Runtime, now: pd.Timestamp, out: dict) -> None:
    """Stack 2's shadow bot (qlab/stackbot, docs/STACK-BOT.md), right after the options bot: when its run is due,
    start its own process (qlab.stackbot.runner: its own lock and time budget) and return at once. It sends nothing
    and writes nothing of the fund side's: a failure here is kept in `out` and logged as one short line, at most once a
    day for each distinct error (never a traceback; BOT-SPEC R2); it shows on `qlab stackbot status --line`."""
    if rt.paths.sandbox and STACK_BOT is None:
        return                      # replays and tests of the fund tick never touch the stack bot's ledger
    try:
        if STACK_BOT is not None:
            res = STACK_BOT(now)
        else:
            from ..stackbot.runner import launch
            res = launch(now)
        out["stackbot"] = res
    except Exception as exc:  # noqa: BLE001 - the stack bot must never take the fund tick down
        text = " ".join(f"{type(exc).__name__}: {exc}".split())[:240]
        out["stackbot"] = {"error": text}
        if _stack_bot_first_today(now, text):
            rt.log.warning("stack bot: %s", text)


def _stack_bot_first_today(now, text: str) -> bool:
    """Whether `text` is the first stack-bot error of its kind today (New York): the day's errors are kept, as short
    hashes, in var/logs/stackbot-hook.json (never in var/stackbot, which a stopped bot must not create). When that
    file cannot be kept, every error counts as the first (one line a tick at worst)."""
    import hashlib
    import json
    import os
    try:
        from .. import config as lab_config
        ts = pd.Timestamp(now)
        day = _d(ts.tz_convert(NY).tz_localize(None) if ts.tzinfo else ts)
        path = lab_config.LOGS / "stackbot-hook.json"
        key = hashlib.sha256(text.encode()).hexdigest()[:16]
        try:
            seen = json.loads(path.read_text())
        except (OSError, ValueError):
            seen = {}
        errors = list(seen.get("errors") or []) if seen.get("day") == day else []
        if key in errors:
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        scratch = path.with_name(path.name + ".tmp")
        scratch.write_text(json.dumps({"day": day, "errors": (errors + [key])[-50:]}))
        os.replace(scratch, path)
    except Exception:  # noqa: BLE001 - the note never fails the tick
        return True
    return True


def _resend(rt: Runtime) -> None:
    """Offer Discord again what it did not take earlier, from any bot (qlab.notify.discord.resend)."""
    resend = getattr(rt.notifier, "resend", None)
    if resend is None:
        return
    try:
        res = resend()
        if res["sent"] or res["given_up"]:
            rt.log.info("messages sent late: %(sent)d; still waiting: %(left)d; given up: %(given_up)d", res)
    except Exception as exc:  # noqa: BLE001 - a message must never stop the tick
        rt.log.warning("sending late messages failed: %s", type(exc).__name__)


def _check_speed(rt: Runtime, out: dict, started: float) -> None:
    """Warn, at most once a day, when one run took minutes: the scheduler starts no other run meanwhile."""
    took = max(0.0, time.time() - started)
    out["seconds"] = round(took, 1)
    if took < SLOW_TICK_SECONDS:
        return
    day = out.get("session") or _d(rt.now.tz_localize(None))
    _alert(rt, day, "WARNING", f"Slow tick: one run took {took / 60:.0f} minutes",
           f"A run normally takes a few seconds; this one took {took / 60:.1f} minutes, and no other run starts "
           "while one is going. The Mac is probably short of memory or busy. Each run still acts on the real time, "
           "but an order window can be missed if runs keep taking this long.", key="slow_tick")


def tick(now=None, *, paths: Paths | None = None, settings: Settings | None = None, quotes=None,
         refresh="default", notifier=None, started: float | None = None) -> dict:
    """Run whatever is due right now. Safe to call as often as you like.

    With `now` (tests, replays) that one time is used throughout. Without it this is a live run:
    the clock is read after start-up and again before each decision, so a run that was slow to
    get going acts on the real time, not on its launch time. `started` is when the process began
    (epoch seconds, from the command line); a live run that took minutes sends a warning.
    """
    started = time.time() if started is None else float(started)
    fixed = now is not None
    paths = (paths or Paths.live()).ensure()
    settings = settings or load_settings(paths)
    _require_paper(settings)
    try:
        with _lock(paths):
            rt = build_runtime(paths, settings, quotes=quotes, refresh=refresh, notifier=notifier)
            try:
                if fixed:
                    out = _tick_locked(rt, _as_ny(now))
                    _stock_bot(rt, _as_ny(now), out)
                    _options_bot(rt, _as_ny(now), out)
                    _stack_bot(rt, _as_ny(now), out)
                    _resend(rt)
                    return out
                out = _tick_locked(rt, _wall_clock(), clock=_wall_clock)
                _check_speed(rt, out, started)          # the fund bots' own time; the stock bot's comes after
                _stock_bot(rt, _wall_clock(), out)
                _options_bot(rt, _wall_clock(), out)
                _stack_bot(rt, _wall_clock(), out)
                _resend(rt)
                return out
            finally:
                rt.close()
    except TickBusy:
        when = _as_ny(now) if fixed else _wall_clock()
        return {"now": when.isoformat(), "busy": True, "ran": [], "skipped": [], "pending": [], "failed": []}


def replay(session_date, to=None, *, bots: list[BotSpec] | None = None, bots_file=None, fresh: bool = False,
           paths: Paths | None = None, system_overrides: dict | None = None) -> dict:
    """Walk all four phases of past session(s) from cached data only.

    Runs in a sandbox (var/replay by default): its own paper book, its own reports,
    notifications written to a file and never sent. Nothing here can touch the real
    paper record. Useful for tests, demos, and checking a bot's plumbing before it
    is allowed to trade forward.
    """
    paths = paths or Paths.sandboxed("replay")
    if not paths.sandbox:
        raise ValueError("replay only runs in a sandbox; it must not write into the real paper book")
    if fresh and paths.var.exists():
        shutil.rmtree(paths.var)
    paths.ensure()
    settings = load_settings(paths, bots=bots, bots_file=bots_file, system_overrides=system_overrides)
    _require_paper(settings)
    start = pd.Timestamp(session_date).normalize()
    end = pd.Timestamp(to).normalize() if to is not None else start
    sessions = cal.sessions(start, end)
    results = []
    with _lock(paths):
        for T in sessions:
            rt = build_runtime(paths, settings, quotes=qmod.ReplayQuotes(T), refresh=None)
            try:
                w = windows(T, rt.sched())
                moments = [w["pre_open"][0] + (w["pre_open"][1] - w["pre_open"][0]) / 2,
                           w["post_open_from"] + pd.Timedelta(minutes=1),
                           w["pre_close"][0] + (w["pre_close"][1] - w["pre_close"][0]) / 2,
                           w["post_close_from"] + pd.Timedelta(minutes=5)]
                day = {"session": _d(T), "ran": [], "skipped": [], "pending": [], "failed": []}
                for t in moments:
                    out = _tick_locked(rt, t)
                    for k in ("ran", "skipped", "pending", "failed"):
                        day[k] += out[k]
                results.append(day)
            finally:
                rt.close()
    return {"sessions": results, "paper_db": str(paths.paper_db), "reports": str(paths.daily_reports),
            "notifications": str(paths.notifications), "dashboard": str(paths.dashboard)}
