"""The stock bot's day: OPEN_BOOK, DECIDE, CLOSE_BOOK, REFRESH (docs/STOCK-BOT.md). PAPER ONLY, stage shadow.

Every decision is the research rule's own: the rule classes of qlab/stocks/rules.py run on the panel of
qlab/stocks/panel.py, built as it stands at 15:47 (build_stock_panel(..., decision_day=today)). The bot then books
would-be fills at the official open and close, and works out each day's return with the research engine itself
(qlab.stocks.engine.run on the last sessions, with the weights the bot recorded), so the shadow P&L is the backtest's
arithmetic: conventions 1.4 costs, dividends through the total-return nights. Nothing here can place an order.

Fail closed: missing or stale data means no new entries that session (exits are still recorded), one alert, and the
reason in the ledger. A missed DECIDE is skipped, never chased; the bookkeeping phases catch up.
"""
from __future__ import annotations

import contextlib
import json
import logging
import traceback
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config as lab_config
from ..data import stocks
from ..stocks import engine
from ..stocks import panel as panel_mod
from ..stocks import rules as rule_classes
from ..stocks.costs import StockCostModel
from . import clock, control, feed, messages, universe
from .config import BotConfig
from .ledger import Ledger

HISTORY_FROM = "2016-01-04"            # the research panels' first session (qlab.research.league4.HISTORY_FROM)
FUTURE_SESSIONS = 5                    # sessions after the decision day on its panel (the read-ahead of `known`)
WINDOW_SESSIONS = 10                   # sessions behind each day's P&L run of the engine
MISSING_BARS_LIMIT = 0.10              # more of the universe than this without a 15:30 bar: fail closed
RETRY_AFTER = pd.Timedelta(minutes=20)  # a bookkeeping phase that failed is tried again after this long
# the stop rules of the D09 red-team memo (research/reports/league-4/D09-red-team.md, section 12), from the rule's own
# 2016-2026 history: (sessions run up to, flag at a fall from the peak of, suspend at a fall of)
STOP_BANDS = ((10, 0.10, 0.16), (21, 0.14, 0.20), (60, 0.22, 0.37), (126, 0.31, 0.45), (None, 0.42, 0.45))
LOSS_10_FLAG, LOSS_10_SUSPEND, LOSS_60_FLAG = 0.115, 0.171, 0.215
# rule C, against the coin-flip control: the rule's growth over the control's over the last n sessions, flagged below
# the 5th percentile and put to the owner below the 1st (red-team step 3, pooled 2016-2021 twin series)
VS_CONTROL = {60: (-0.0531, -0.0831), 126: (-0.0605, -0.0969), 252: (-0.0610, -0.1047)}
# rule D, against 1.27 x SPY (the rule's beta, red-team step 0): the 252-session growth of the rule's excess return
# minus 1.27 x SPY's, put to the owner below its 5th percentile; never a suspension (calm bull years do this)
BETA_BENCH, VS_BETA_252 = 1.2722339992176148, -0.1269628002203791
# rule F, the card's retire conditions the bot can measure
RETIRE_NO_SECTOR = 40                   # more of the day's universe than this without a sector
RETIRE_COST_TRADES, RETIRE_COST_RATIO = 100, 1.5   # the quoted cost over the last 100 trades against the model's
LIVE_TWINS = 500                        # the weekly live test against random same-volatility twins
# the rules whose decision reads today's night or the ex-date flags ahead, so they need the declared corporate
# actions; D09 (trading_hours_residual_reversal) reads neither
NEEDS_DECLARED_ACTIONS = {"night_winners_night_only", "predicted_dividend_run_up", "dividend_run_up",
                          "sector_residual_reversal", "rsi2_pullback_uptrend"}
log = logging.getLogger("qlab.stockbot")


@dataclass(frozen=True)
class BotPaths:
    root: Path
    fund_reports: Path | None = None    # the fund side's daily reports, read for the portfolio message (live only)

    @property
    def state_db(self) -> Path:
        return self.root / "state.db"

    @property
    def cache(self) -> Path:
        return self.root / "cache"

    @property
    def top200_live(self) -> Path:
        return self.root / "top200_live.csv"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    @classmethod
    def live(cls) -> "BotPaths":
        return cls(lab_config.VAR / "stockbot", lab_config.REPORTS / "daily")


def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


def _split_since(panel, d: int, j: int, entry) -> float:
    """The product of key j's split ratios on the panel's days after `entry` up to day d (1.0 when none): a raw price
    on day d times this compares with a raw price on the entry day. Only the panel's own days are seen, so a split
    before its first day (a holding older than the close panel's window) is not adjusted."""
    e = pd.Timestamp(entry)
    factor = 1.0
    for i in range(d, -1, -1):
        if panel.days[i] <= e:
            break
        s = float(panel.split[i, j])
        if np.isfinite(s) and s > 0:
            factor *= s
    return factor


def _future_end(session, n: int = FUTURE_SESSIONS) -> pd.Timestamp:
    s = pd.Timestamp(session).normalize()
    later = cal.sessions(s, s + pd.Timedelta(days=4 * n + 14))
    return later[min(n, len(later) - 1)]


def _window_start(session, n: int = WINDOW_SESSIONS) -> pd.Timestamp:
    s = pd.Timestamp(session).normalize()
    before = cal.sessions(s - pd.Timedelta(days=4 * n + 14), s)
    return before[max(0, len(before) - 1 - n)]


# ====================================================================================================== providers
class ReplayProvider:
    """Cached research data presented as it stood at 15:47 (bars to 15:30 only): for replays and the tests.
    With a preloaded research panel the decision panel is a copy of its sessions up to five after the day, masked
    by qlab.stocks.panel.mask_for_decision exactly as build_stock_panel(decision_day=...) masks a fresh one."""
    replay = True

    def __init__(self, research: panel_mod.StockPanel | None = None):
        self.research = research

    def _research(self, first, last) -> panel_mod.StockPanel:
        if self.research is not None:
            return self.research
        return panel_mod.build_stock_panel(first, last, history_from=HISTORY_FROM)

    def decision_panel(self, bot, session, now) -> tuple[panel_mod.StockPanel, dict]:
        T = pd.Timestamp(session).normalize()
        if self.research is None:
            p = panel_mod.build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM, decision_day=T)
            return p, {"source": "research caches, as at 15:47"}
        R = self.research
        d = int(R.days.get_loc(T))
        end = min(len(R.days), d + 1 + FUTURE_SESSIONS)
        if end - d - 1 < FUTURE_SESSIONS:
            raise ValueError(f"the replay panel ends too soon after {T.date()}: it needs {FUTURE_SESSIONS} more sessions")
        p = R.slice_days(0, end)
        decision_mask(p, d)
        return p, {"source": "research panel, as at 15:47"}

    def opens(self, bot, session, keys, funds, now) -> tuple[dict, dict]:
        R = self._research(session, _future_end(session))
        d = int(R.days.get_loc(pd.Timestamp(session).normalize()))
        col = {k: j for j, k in enumerate(R.keys)}
        opens = {k: float(R.O[d, col[k]]) for k in keys if k in col and R.O[d, col[k]] > 0}
        fopens = {f: float(R.ref[f].O[d]) for f in funds if f in R.ref and R.ref[f].O[d] > 0}
        return opens, fopens

    def close_panel(self, bot, session, keys, now=None) -> panel_mod.StockPanel:
        T = pd.Timestamp(session).normalize()
        if self.research is None:
            return panel_mod.build_stock_panel(_window_start(T), T, keys=sorted(keys), history_from=_window_start(T))
        R = self.research
        d = int(R.days.get_loc(T))
        return R.slice_days(max(0, d - WINDOW_SESSIONS), d + 1)

    def refresh(self, bot, session, now) -> dict:
        return {"stored": 0, "source": "replay: nothing to download"}

    def problems(self, bot, session) -> list[str]:
        return []

    def check_panel(self, bot, session, exact: bool = False) -> tuple[panel_mod.StockPanel, dict]:
        """A replay's decision already came from the stored data: the self-check rebuilds the same panel."""
        p, rep = self.decision_panel(bot, session, None)
        return p, {**rep, "source": "research panel, as at 15:47 (replay)"}

    def half_spreads(self, bot, session, keys) -> dict:
        return {}

    def twins_panel(self, bot, history_from, session) -> panel_mod.StockPanel:
        """The panel for the weekly live twins test: from `history_from` to `session`, nothing after it."""
        T = pd.Timestamp(session).normalize()
        if self.research is None:
            return panel_mod.build_stock_panel(history_from, T, history_from=history_from)
        R = self.research
        return R.slice_days(int(np.searchsorted(R.days, pd.Timestamp(history_from))), int(R.days.get_loc(T)) + 1)


def decision_mask(p: panel_mod.StockPanel, d: int) -> None:
    """What build_stock_panel(decision_day=...) does to a complete panel's day d, on a copy: mask_for_decision and
    1.5 as far as 15:47 can tell (no trade in the last bar that ends by 15:30 clears the key's bars that day)."""
    panel_mod.mask_for_decision(p, d)
    last = int(panel_mod.decision_bars(p.n_bars[d:d + 1], p.bar_minutes)[0]) - 1
    traded = np.isfinite(p.o[d]) | np.isfinite(p.c[d])
    late = traded[last] if last >= 0 else np.zeros(len(p.keys), dtype=bool)
    early = np.zeros(p.O.shape, dtype=bool)
    early[d] = p.has_daily()[d] & ~late
    panel_mod._clear_bars(p, early)


class AlpacaProvider:
    """Live data from Alpaca's market-data API (data only) and the bot's own cache."""
    replay = False

    def __init__(self, get=None):
        self.get = get

    # ---------------------------------------------------------------- helpers
    def _asof(self) -> dict:
        t = stocks.spells()
        used = stocks._manifest()
        return {k: used.get(f"daily/{k}", {}).get("asof", a) for k, a in zip(t["key"], t["asof"])}

    def _ticker(self) -> dict:
        t = stocks.spells()
        return dict(zip(t["key"], t["ticker"]))

    def _groups(self, keys) -> dict:
        """asof -> [(key, ticker)]: keys that can share one multi-symbol request (an ended spell has its own asof)."""
        asof, ticker = self._asof(), self._ticker()
        out: dict = {}
        for k in keys:
            out.setdefault(feed._asof_or_none(asof.get(k)), []).append((k, ticker.get(k, k)))
        return out

    def _source(self, bot, **kw) -> feed.LiveSource:
        return feed.LiveSource(bot.cache, live_top=feed.load_live_top(bot.paths.top200_live), **kw)

    # ---------------------------------------------------------------- the phases' data
    def problems(self, bot, session) -> list[str]:
        """Stale history or a calendar the data does not agree with: no new entries that session."""
        out = []
        missing = bot.cache.missing_history(session)
        if missing:
            out.append(f"the bot's history lacks {len(missing)} session(s) ({missing[0]} first): REFRESH has not "
                       "stored them")
        if not cal.is_session(pd.Timestamp(session)):
            out.append("the exchange calendar has no session today")
        return out

    def opens(self, bot, session, keys, funds, now) -> tuple[dict, dict]:
        stored = bot.cache.opens(session)
        out = {k: stored[k] for k in keys if k in stored}
        fout = {f: stored[f] for f in funds if f in stored}
        for asof, pairs in self._groups([k for k in keys if k not in stored]).items():
            got, _ = feed.opens_many([t for _, t in pairs], asof, session, now, get=self.get)
            out.update({k: got[t] for k, t in pairs if t in got})
        need = [f for f in funds if f not in stored]
        if need:
            got, _ = feed.opens_many(need, None, session, now, get=self.get)
            fout.update(got)
        bot.cache.store_opens(session, {**out, **fout})
        return out, fout

    def decision_panel(self, bot, session, now) -> tuple[panel_mod.StockPanel, dict]:
        T = pd.Timestamp(session).normalize()
        keys = sorted(bot.universe_keys(T) | bot.held_keys())
        opens, fopens = self.opens(bot, T, keys, list(panel_mod.FUNDS), now)
        until = cal.session_close(T) - pd.Timedelta(minutes=30)
        ticker = self._ticker()
        bars, fbars, errors, key_errors, fund_errors, action_errors = {}, {}, [], 0, 0, 0
        groups = self._groups(keys)
        funds = list(panel_mod.SECTOR_FUNDS)
        for asof, pairs in groups.items():
            names = [t for _, t in pairs] + (funds if asof is None else [])
            got, failed = feed.bars_until_many(names, asof, T, until, get=self.get)
            for k, t in pairs:
                if t in got:
                    bars[k] = got[t]
                else:
                    key_errors += 1
            if asof is None:
                fbars = {f: got[f] for f in funds if f in got}
                fund_errors += sum(f not in got for f in funds)
            if failed:
                errors.append(f"{len(failed)} ticker(s) of a multi-symbol bars request failed after retries")
        if None not in groups:
            got, failed = feed.bars_until_many(funds, None, T, until, get=self.get)
            fbars = {f: got[f] for f in funds if f in got}
            fund_errors += sum(f not in got for f in funds)
        # today's official open is the daily bar's `o`; if Alpaca's bar in progress has none, the 09:30 bar's open
        opening = cal.session_open(T)
        first_bar = []
        for name, frames, opens_ in (("keys", bars, opens), ("funds", fbars, fopens)):
            for k, df in frames.items():
                if k in opens_ or df is None or df.empty:
                    continue
                ts = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(feed.NY)
                row = df[(ts == opening).to_numpy()]
                if len(row) and np.isfinite(float(row["o"].iloc[0])) and float(row["o"].iloc[0]) > 0:
                    opens_[k] = float(row["o"].iloc[0])
                    first_bar.append(k)
        unknown = set()
        try:
            declared = feed.declared_actions(sorted({ticker.get(k, k) for k in keys}), T, _future_end(T), get=self.get)
        except feed.FeedError as exc:
            declared, unknown = {}, set(keys)
            errors.append(str(exc)[:120])
            action_errors += 1
        for k in keys:            # a declared spin-off today: its value is not known, so today's night is not either
            if any(i["kind"] == "spin_off" and pd.Timestamp(i["date"]).normalize() == T
                   for i in declared.get(ticker.get(k, k), [])):
                unknown.add(k)
        bot.cache.store_live_bars(T, {**bars, **fbars})
        bot.cache.store_decision_inputs(T, {"opens": opens, "fund_opens": fopens, "declared": declared,
                                            "unknown": sorted(unknown), "open_from_first_bar": sorted(first_bar),
                                            "bars_until": str(until), "keys": keys,
                                            "keys_with_bars": sorted(bars), "funds_with_bars": sorted(fbars)})
        source = self._source(bot, session=T, opens=opens, bars=bars, fund_opens=fopens, fund_bars=fbars,
                              declared=declared, unknown=unknown)
        p = panel_mod.build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM, source=source, decision_day=T)
        return p, {"errors": errors, "key_errors": key_errors, "fund_errors": fund_errors,
                   "action_errors": action_errors, "keys_asked": len(keys), "unknown_actions": len(unknown),
                   "open_from_first_bar": sorted(first_bar)}

    def store_session(self, bot, session, keys, funds, with_adjusted: bool = True, now=None,
                      with_bars: bool = True) -> list[str]:
        """Download and store one complete session (and the daily rows since OVERLAP_FROM) for keys and funds,
        asking for nothing newer than the delayed feed serves at `now`; many tickers a request. Without `with_bars`
        only the daily rows (the members outside the universe: next month's ranking needs their dollar volume)."""
        T = pd.Timestamp(session).normalize()
        cap = None if now is None else pd.Timestamp(now) - feed.FEED_DELAY
        errors = []
        batches: dict = {}
        for asof, pairs in self._groups(keys).items():
            for k, t in pairs:
                start = feed.OVERLAP_FROM if (stocks.DAILY_DIR / f"{k}.csv.gz").exists() else pd.Timestamp(stocks.DAILY_FROM)
                batches.setdefault((asof, start), []).append((k, t))
        for (asof, start), pairs in batches.items():
            names = [t for _, t in pairs]
            adjustments = ("raw", "split", "dividend", "all") if with_adjusted else ("raw",)
            got = {}
            bad = set()
            for adj in adjustments:
                got[adj], failed = feed.daily_rows_many(names, asof, start, T, adj, get=self.get, now=now)
                bad |= set(failed)
            b = {}
            if with_bars:
                b, failed = feed.multi_bars(names, asof, "15Min", cal.session_open(T), cal.session_close(T),
                                            get=self.get, not_after=cap)
                bad |= set(failed)
            for k, t in pairs:
                if t in bad:
                    errors.append(f"{k}: a multi-symbol request failed after retries")
                    continue
                raw = got["raw"][t]
                bot.cache.store_daily(k, raw, got.get("split", got["raw"])[t], got.get("dividend", got["raw"])[t],
                                      got.get("all", got["raw"])[t])
                if with_bars:
                    bot.cache.store_bars(k, feed.regular_session(b[t]))
        if funds:
            b, failed = feed.multi_bars(list(funds), None, "15Min", cal.session_open(T), cal.session_close(T),
                                        get=self.get, not_after=cap)
            for f in funds:
                if f in failed:
                    errors.append(f"{f}: a multi-symbol request failed after retries")
                else:
                    bot.cache.store_bars(f, feed.regular_session(b[f]))
        return errors

    def close_panel(self, bot, session, keys, now=None) -> panel_mod.StockPanel:
        T = pd.Timestamp(session).normalize()
        errors = self.store_session(bot, T, sorted(keys), [], now=now)
        if errors:
            raise feed.FeedError("; ".join(errors[:3]))
        start = _window_start(T)
        return panel_mod.build_stock_panel(start, T, keys=sorted(keys), history_from=start, source=self._source(bot))

    def backfill_history(self, bot) -> list[str]:
        """B032: the years of 15-minute history a stock back on the list after years away needs and nobody downloaded
        (feed.missing_history), fetched into the research cache by the research download itself
        (qlab.data.stocks.download_bars15: it skips what is stored and refuses while the market is open). Problems are
        returned as errors, never raised: the panel would fail without the years, so REFRESH waits and retries."""
        try:
            plan = feed.missing_history(feed.load_live_top(bot.paths.top200_live))
            if not len(plan):
                return []
            log.info("backfilling 15-minute history: %s", {r.key: list(r.years) for r in plan.itertuples()})
            res = stocks.download_bars15(plan, verbose=False)
        except Exception as exc:  # noqa: BLE001 - reported as REFRESH errors
            return [f"history backfill: {type(exc).__name__}: {str(exc)[:200]}"]
        return [f"history backfill refused {r['key']} {r['year']}: {r['error']}" for r in res.get("refused") or []]

    def refresh(self, bot, session, now) -> dict:
        """Store today's complete data: daily bars (raw and adjusted) and 15-minute bars for the universe, the
        held keys and the funds; raw daily bars for the other members (next month's ranking needs their dollar
        volume). On a month's last session, rank the next month (after today's data is in) and store its newcomers."""
        T = pd.Timestamp(session).normalize()
        nxt = pd.Timestamp(cal.next_session(T))
        members = set(stocks.members_on(T))
        wanted = bot.universe_keys(T) | bot.universe_keys(nxt) | bot.held_keys()
        errors = self.store_session(bot, T, sorted(wanted), list(panel_mod.FUNDS), now=now)
        # the other members only rank next month (their raw daily rows, no 15-minute bars): a failure there is
        # reported, it does not hold the bot back
        member_errors = self.store_session(bot, T, sorted(members - wanted), [], with_adjusted=False, now=now,
                                           with_bars=False)
        if nxt.to_period("M") != T.to_period("M") and not errors:
            universe.ensure_month(str(nxt.to_period("M")), bot.cache, bot.paths.top200_live)
            bot._top = None
            newcomers = bot.universe_keys(nxt) - wanted
            errors += self.store_session(bot, T, sorted(newcomers), [], now=now)
            wanted |= newcomers
            errors += self.backfill_history(bot)
        bot.cache.note_session(T, sorted(wanted | members), list(panel_mod.FUNDS), complete=not errors)
        return {"stored": len(wanted | members), "errors": errors[:5], "error_count": len(errors),
                "member_errors": len(member_errors)}


    def check_panel(self, bot, session, exact: bool = False) -> tuple[panel_mod.StockPanel, dict]:
        """The decision panel rebuilt after REFRESH. With `exact`, from the very bars the decision read (kept at
        DECIDE; every other name's bars that day cleared, as at 15:47); otherwise from the complete 15-minute bars
        REFRESH stored (the panel builder hides everything after the bar that ends at 15:30). Both with the opens and
        declared corporate actions the decision read."""
        T = pd.Timestamp(session).normalize()
        inputs = bot.cache.decision_inputs(T)
        if inputs is None:
            raise feed.FeedError(f"the decision's inputs of {_day(T)} were not stored")
        kw = {"session": T, "opens": inputs.get("opens") or {}, "fund_opens": inputs.get("fund_opens") or {},
              "declared": inputs.get("declared") or {}, "unknown": set(inputs.get("unknown") or [])}
        if exact:
            live = bot.cache.live_bars(T)
            if live is None:
                raise feed.FeedError(f"the bars the decision of {_day(T)} read were not kept")
            frames = {name: g[feed.BARS_COLUMNS].reset_index(drop=True) for name, g in live.groupby("name")}
            kw["bars"] = {k: v for k, v in frames.items() if k not in panel_mod.FUNDS}
            kw["fund_bars"] = {k: v for k, v in frames.items() if k in panel_mod.FUNDS}
            kw["keep_only"] = set(frames)
        p = panel_mod.build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM, source=self._source(bot, **kw),
                                        decision_day=T)
        return p, {"source": "the decision's own data" if exact else "the bot's stored data, as at 15:47",
                   "inputs": inputs}

    def twins_panel(self, bot, history_from, session) -> panel_mod.StockPanel:
        """The panel for the weekly live twins test: from `history_from` to `session`, from the research caches and
        the bot's cache."""
        T = pd.Timestamp(session).normalize()
        return panel_mod.build_stock_panel(history_from, T, history_from=history_from, source=self._source(bot))

    def half_spreads(self, bot, session, keys) -> dict:
        """key -> the quoted half-spread (bps) at 15:30 (12:30 on an early close) of `session`, where Alpaca has one."""
        T = pd.Timestamp(session).normalize()
        moment = cal.session_close(T) - pd.Timedelta(minutes=30)
        asof, ticker = self._asof(), self._ticker()
        out = {}
        for k in sorted(keys):
            v = feed.half_spread_bps(ticker.get(k, k), feed._asof_or_none(asof.get(k)), T, moment, get=self.get)
            if v is not None and np.isfinite(v):
                out[k] = float(v)
        return out


# ====================================================================================================== the bot
class StockBot:
    def __init__(self, cfg: BotConfig, paths: BotPaths, notifier, provider=None, costs: StockCostModel | None = None,
                 readonly: bool = False):
        self.cfg = cfg
        self.paths = paths
        self.notifier = notifier
        self.provider = provider or AlpacaProvider()
        self.ledger = Ledger(paths.state_db, readonly=readonly)
        self.cache = feed.BotCache(paths.cache)
        self._costs = costs
        self._top = None
        self._ticker = None
        self.live_clock = None          # a callable on a live run: the time is read again before each step
        self.digest = None              # a list while run_due collects an earlier session's messages
        self.catching_up = False

    def time_now(self, fallback) -> pd.Timestamp:
        """The real time on a live run; `fallback` (the phase's moment) on a replay or in a test."""
        return clock.as_ny(self.live_clock()) if self.live_clock is not None else clock.as_ny(fallback)

    def close(self) -> None:
        self.ledger.close()

    # ---------------------------------------------------------------- small helpers
    @property
    def costs(self) -> StockCostModel:
        if self._costs is None:
            self._costs = StockCostModel.measured(open_rule="rest_like_close")
        return self._costs

    def ticker(self, key: str) -> str:
        if self._ticker is None:
            t = stocks.spells()
            self._ticker = dict(zip(t["key"], t["ticker"]))
        return self._ticker.get(key, key.split("_")[0])

    def top(self) -> pd.DataFrame:
        if self._top is None:
            top = stocks.top200()
            live = feed.load_live_top(self.paths.top200_live)
            if live is not None and len(live):
                top = pd.concat([top, live[~live["month"].isin(set(top["month"]))]], ignore_index=True)
            self._top = top
        return self._top

    def universe_keys(self, session) -> set:
        month = f"{pd.Timestamp(session):%Y-%m}"
        top = self.top()
        return set(top.loc[top["month"] == month, "key"])

    def held_keys(self) -> set:
        out = set()
        for r in self.cfg.rules:
            for book in ("rule", "control"):
                out |= set(self.ledger.positions(r.id, book))
        return out

    def books(self):
        for r in self.cfg.rules:
            for book in ("rule", "control"):
                yield r, book

    def start_equity(self, r) -> float:
        return float(self.cfg.capital) * float(r.capital_fraction)

    def equity_before(self, r, book: str, session) -> float:
        m = self.ledger.last_mark(r.id, book, before=session)
        return float(m["equity"]) if m else self.start_equity(r)

    def previous_targets(self, session, rule_id: str, book: str) -> dict:
        """The holdings going into `session`: the previous session's targets. If the previous session has no decision
        on record (a hole the catch-up has not filled), those of the last session that has one, so the book is
        never lost."""
        prev = cal.previous_session(pd.Timestamp(session))
        if self.ledger.phase(prev, "DECIDE") is None:
            last = self.ledger.last_decided_before(session)
            if last is not None:
                return self.ledger.targets(last, rule_id, book)
        return self.ledger.targets(prev, rule_id, book)

    def _deliver(self, session, sev: str, title: str, text: str) -> None:
        if self.digest is not None and getattr(self, "catching_up", False):
            self.digest.append((_day(session), sev, title, text))       # an earlier session: in the summary
        else:
            self.notifier.send(sev, title, text)

    def alert(self, session, cause: str, severity: str, what: str, body: str) -> None:
        sev, title, text = messages.alert(severity, what, body, self.cfg.rules)
        if self.ledger.alert_once(session, cause, sev, title, text):
            log.warning("%s %s | %s", sev, title, body)
            self._deliver(session, sev, title, text)

    def post(self, session, phase: str, slot: str, message) -> None:
        if message is None:
            return
        sev, title, text = message
        if self.ledger.message_once(session, phase, slot, title, text):
            self._deliver(session, sev, title, text)

    # ---------------------------------------------------------------- the day
    def _first_session(self, now) -> pd.Timestamp:
        first = self.ledger.get_flag("first_session")
        if first is None:                       # the bot's first run: nothing before today is caught up or skipped
            return clock.as_ny(now).tz_localize(None).normalize()
        return pd.Timestamp(first)

    def plan(self, now, live: bool = False, deadline_passed: bool = False) -> list[tuple[pd.Timestamp, str, str]]:
        """What run_due would do now, in its order, without doing it: (session, phase, "run" or "skip").

        Every session from the first one the bot has not finished is looked at, however long the Mac slept (catch-up
        is not limited to a few sessions: a session left out would lose the book's holdings). The order:
          1. the missed decisions of earlier sessions, skipped and their holdings carried (cheap, no data needed);
          2. today's decision, when its window is open: it never waits behind older bookkeeping;
          3. the bookkeeping phases, oldest session first, unless a fund order window or the run-up to the decision
             is on (clock.quiet, on a live run), a failed phase was tried in the last 20 minutes, or the run's time
             is used up."""
        now = clock.as_ny(now)
        start = self._first_session(now)
        final = self.ledger.final_phases()

        def status(s, phase):
            if pd.Timestamp(s) < start:
                return "DONE"
            return "DONE" if phase in final.get(_day(s), set()) else self.ledger.phase_status(s, phase)

        sessions = [s for s in clock.sessions_since(start, now) if set(clock.PHASES) - final.get(_day(s), set())]
        due = clock.due(now, status, sessions=sessions)
        today = now.tz_localize(None).normalize()
        skips = [x for x in due if x[2] == "skip"]
        decide = [x for x in due if x[1] == "DECIDE" and x[2] == "run" and x[0] == today]
        rest = []
        if not deadline_passed and not (live and clock.quiet(now)):
            for s, phase, action in due:
                if phase not in clock.BOOKKEEPING:
                    continue
                p = self.ledger.phase(s, phase)
                if p and p["status"] == "RETRY" and p["at"]:
                    last = pd.Timestamp(p["at"])
                    last = last.tz_localize("UTC") if last.tzinfo is None else last
                    if now.tz_convert("UTC") - last < RETRY_AFTER:
                        continue                # tried a little while ago: not again on every tick
                rest.append((s, phase, action))
        return skips + decide + rest

    def run_due(self, now, live_clock=None, deadline: float | None = None) -> dict:
        """Run whatever is due now (the stock bot's own process calls this every few minutes; see plan() for the
        order). Never raises for a phase's failure. With `live_clock` (a live run) the time is read again before each
        phase; with `deadline` (time.monotonic()) no bookkeeping phase starts after it. Messages and alerts of
        earlier sessions (a catch-up after a sleep) go out as one summary instead of one message each."""
        import time as _time
        out = {"ran": [], "skipped": [], "failed": [], "deferred": [], "idle": not self.cfg.rules}
        if not self.cfg.rules:
            return out
        self.live_clock = live_clock
        now = clock.as_ny(live_clock() if live_clock is not None else now)
        if self.ledger.get_flag("first_session") is None:
            self.ledger.set_flag("first_session", f"{now.tz_localize(None):%Y-%m-%d}")
        today = now.tz_localize(None).normalize()
        self.digest = []
        try:
            for s, phase, action in self.plan(now, live=live_clock is not None):
                name = f"{_day(s)}:{phase}"
                t = self.time_now(now)
                if phase in clock.BOOKKEEPING:
                    if deadline is not None and _time.monotonic() > deadline:
                        out["deferred"].append(name)
                        continue
                    why = clock.quiet(t) if live_clock is not None else None
                    if why:
                        out["deferred"].append(name)
                        continue
                self.catching_up = s < today
                if action == "skip":
                    self.skip_decide(s)
                    out["skipped"].append(name)
                    continue
                try:
                    res = self.run_phase(s, phase, t)
                except Exception as exc:  # noqa: BLE001 - one failed phase must not stop the others
                    log.exception("%s failed", name)
                    final = self.ledger.phase_status(s, phase) in ("DONE", "SKIPPED")
                    if not final:      # a phase that committed and then raised (a message, say) stays done
                        self.ledger.set_phase(s, phase, "RETRY", {"error": f"{type(exc).__name__}: {exc}"[:500]})
                    self.ledger.incident(s, f"error:{phase}", f"{phase} raised {type(exc).__name__}",
                                         {"error": f"{exc}"[:500], "booked": final})
                    try:              # the alert itself may fail the same way (Discord down, a full disk)
                        self.alert(s, f"error:{phase}", "ERROR", f"{phase} raised {type(exc).__name__}",
                                   f"{exc}"[:400] + (" Its result was already booked." if final else
                                                     " It is tried again on the next run."))
                    except Exception:  # noqa: BLE001
                        log.exception("the alert for %s failed too", name)
                    out["failed"].append(name)
                    continue
                except BaseException as exc:
                    # the run's time is up (runner.OverBudget) or it is stopped: an unfinished phase backs off
                    if self.ledger.phase_status(s, phase) not in ("DONE", "SKIPPED"):
                        with contextlib.suppress(Exception):
                            self.ledger.set_phase(s, phase, "RETRY", {"error": f"stopped: {type(exc).__name__}"})
                    raise
                if res.get("status") == "RETRY":
                    # waiting for another phase: recorded (again) so the next try comes after RETRY_AFTER, not every tick
                    self.ledger.set_phase(s, phase, "RETRY", {k: v for k, v in res.items() if k != "status"})
                (out["ran"] if res.get("status") == "DONE" else out["failed"]).append(name)
        finally:
            self.catching_up = False
            self._send_digest(today)
        return out

    def _send_digest(self, today) -> None:
        """One message for everything an earlier session's phases would have posted (a catch-up)."""
        lines, self.digest = self.digest or [], None
        if not lines:
            return
        sessions = sorted({ln[0] for ln in lines})
        body = [f"The bot caught up {len(sessions)} earlier session(s) ({sessions[0]} to {sessions[-1]}) that ran "
                "while the Mac was asleep or the bot could not run. In brief:"]
        for day, severity, title, _text in lines[:30]:
            body.append(f"- {day}: {title.replace(messages.PREFIX + ': ', '')}" + (f" [{severity}]" if severity != "INFO" else ""))
        if len(lines) > 30:
            body.append(f"- and {len(lines) - 30} more; `qlab stockbot status` lists them")
        sev = "WARNING" if any(ln[1] != "INFO" for ln in lines) else "INFO"
        title = f"{messages.PREFIX}: caught up {len(sessions)} session(s)"
        # recorded under this run's own slot: every line in it was recorded once already (alert_once, message_once),
        # so a second summary the same day carries new lines and must go out
        slot = f"{sessions[0]}..{sessions[-1]}@{pd.Timestamp.now(tz='UTC'):%H%M%S%f}"
        self.ledger.message_once(today, "DIGEST", slot, title, "\n".join(body))
        self.notifier.send(*messages.alert(sev, f"caught up {len(sessions)} session(s)", "\n".join(body),
                                           self.cfg.rules))

    def run_phase(self, session, phase: str, now=None) -> dict:
        s = pd.Timestamp(session).normalize()
        if self.ledger.phase_status(s, phase) in ("DONE", "SKIPPED"):
            return {"status": "DONE", "note": "already done"}
        fn = {"OPEN_BOOK": self.open_book, "DECIDE": self.decide, "CLOSE_BOOK": self.close_book,
              "REFRESH": self.refresh, "CHECK": self.check}[phase]
        return fn(s, clock.as_ny(now) if now is not None else clock.times(s)[phase])

    # ---------------------------------------------------------------- OPEN_BOOK
    def open_book(self, T, now) -> dict:
        prev = cal.previous_session(T)
        if self.ledger.phase_status(prev, "CLOSE_BOOK") not in ("DONE", "SKIPPED") and self.ledger.phase(prev, "DECIDE"):
            return {"status": "RETRY", "why": "the previous close is not booked yet"}
        sells = {}
        keys = set()
        for r, book in self.books():
            for k, (night, nxt, _pair) in self.previous_targets(T, r.id, book).items():
                if nxt < night - 1e-15 or nxt > night + 1e-15:
                    sells.setdefault((r.id, book), []).append(k)
                    keys.add(k)
        opens = {}
        if keys:
            opens, _ = self.provider.opens(self, T, sorted(keys), [], now)
            missing = sorted(keys - set(opens))
            if missing:
                self.ledger.set_phase(T, "OPEN_BOOK", "RETRY", {"missing_opens": missing[:20]})
                return {"status": "RETRY", "missing_opens": missing}
        elif not self.provider.replay:
            # read today's opens for the decision while it is quiet
            try:
                self.provider.opens(self, T, sorted(self.universe_keys(T)), list(panel_mod.FUNDS), now)
            except Exception:  # noqa: BLE001 - DECIDE reads them again if needed
                pass
        report = {}
        with self.ledger.tx() as con:
            for r, book in self.books():
                rows = []
                pos = self.ledger.positions(r.id, book)
                prevt = self.previous_targets(T, r.id, book)
                equity = self.equity_before(r, book, T)
                for k in sells.get((r.id, book), []):
                    night, nxt, pair = prevt[k]
                    price = opens[k]
                    traded = abs(night - nxt)
                    side = "sell" if nxt < night else "buy"
                    rate = self._rate(k, T, price)
                    rows.append((k, side, traded, traded * equity / price, price, "official open", traded * equity * rate))
                    if k in pos:
                        if nxt <= 0:
                            del pos[k]
                        else:
                            pos[k]["weight"] = nxt
                            pos[k]["shares"] = nxt * equity / price
                    if side == "sell":
                        report.setdefault(r.id, {}).setdefault(book, []).append((self.ticker(k), price))
                self.ledger.put_fills(con, T, "OPEN_BOOK", r.id, book, rows)
                self.ledger.set_positions(con, r.id, book, pos)
            self.ledger.set_phase(T, "OPEN_BOOK", "DONE", {"sales": sum(len(v) for v in sells.values())}, con=con)
        self.post(T, "OPEN_BOOK", "sales", messages.open_book(_day(T), {rid: {"rule": v.get("rule", []),
                                                                               "control": v.get("control", [])}
                                                                         for rid, v in report.items()},
                                                               self.cfg.rules))
        return {"status": "DONE", "sales": sum(len(v) for v in sells.values())}

    def _rate(self, key: str, T, price: float) -> float:
        """The conventions-1.4 cost per side of a trade in `key` on session T, as StockCostModel.rates computes it
        (the open and the close cost the same): max(floor, the key's rest half-spread) + 0.35 bp."""
        from ..stocks.costs import _nearest
        c = self.costs
        measured = c._measured_years(key)
        rests = {y: v[1] for y, v in (measured or {}).items() if v[1] is not None}
        if rests:
            half = rests[_nearest(rests, int(pd.Timestamp(T).year))] / 1e4
        else:
            half = 0.5 * c.tick / price if price and price > 0 else 0.0
        return c.multiplier * (max(c.floor_bps / 1e4, half) + c.extra_bps / 1e4)

    # ---------------------------------------------------------------- DECIDE
    def _carry(self, T, phase: str, status: str, detail: dict, session_why: list[str] | None = None) -> None:
        """No trades at this close: every book keeps what it holds through today's bars. With `session_why`, the
        session is recorded as not clean in the same transaction."""
        prev = cal.previous_session(T)
        with self.ledger.tx() as con:
            for r, book in self.books():
                entries = self.ledger.entries(self._carry_source(T), r.id, book)
                carry = {k: (nxt, nxt, pair, entries.get(k)) for k, (night, nxt, pair)
                         in self.previous_targets(T, r.id, book).items() if nxt > 0}
                self.ledger.put_targets(con, T, r.id, book, carry)
            self.ledger.set_phase(T, phase, status, detail, con=con)
            if session_why is not None:
                self.ledger.set_session(T, False, session_why, con=con)

    def _carry_source(self, T):
        """The session whose targets go into T (the previous one, or the last decided one across a hole)."""
        prev = cal.previous_session(pd.Timestamp(T))
        if self.ledger.phase(prev, "DECIDE") is None:
            last = self.ledger.last_decided_before(T)
            if last is not None:
                return last
        return prev

    def skip_decide(self, T, why: str | None = None) -> None:
        """A DECIDE that did not run inside its window: holdings are carried (no trades at that close), its picks are
        never bought later, and the session is not clean."""
        if self.ledger.phase_status(T, "DECIDE") in ("DONE", "SKIPPED"):
            return
        if why is None:
            p = self.ledger.phase(T, "DECIDE")
            err = json.loads(p["detail"] or "{}").get("error") if p else None
            why = (f"the decision ran but raised an error ({str(err)[:160]}) and no later run inside the window "
                   "succeeded") if err else \
                "no run happened between 15:47 and 15:58 New York time (12:47 and 12:58 on an early close)"
        self._carry(T, "DECIDE", "SKIPPED", {"why": why}, session_why=["the decision was skipped: " + why])
        self.alert(T, "skip:DECIDE", "WARNING", f"DECIDE missed on {_day(T)}",
                   f"The decision was skipped: {why}. Nothing was decided for that close and holdings were carried. "
                   "A missed decision is never made late: its picks are not bought on a later day, and positions due "
                   "out are sold at the next decision.")

    def fingerprint_state(self, r) -> str:
        """unchanged, CHANGED or not sealed: the rule's behaviour against the fingerprint in config/stockbot.yaml."""
        if not r.fingerprint:
            return "not sealed"
        from .fingerprint import behaviour_sha
        return "unchanged" if behaviour_sha(r.strategy, r.params) == r.fingerprint else "CHANGED"

    @staticmethod
    def hold_sessions(r) -> int:
        p = r.params
        return int(p.get("hold_sessions") or p.get("max_hold_sessions") or 1)

    def _too_late(self, T, now, when: str) -> bool:
        """True (and the decision is skipped and logged) once it is past the window's end, 15:58 (12:58)."""
        t = self.time_now(now)
        last = clock.times(T)["DECIDE_LAST"]
        if t <= last:
            return False
        log.warning("%s DECIDE %s at %s, after %s: skipped, nothing booked", _day(T), when, t, last)
        self.skip_decide(T, why=f"it was {t:%H:%M:%S} New York time {when}, after the window's end at {last:%H:%M}")
        return True

    def decide(self, T, now) -> dict:
        if not self.cfg.rules:
            self.ledger.set_phase(T, "DECIDE", "DONE", {"rules": 0})
            return {"status": "DONE"}
        if self.live_clock is not None and self._too_late(T, now, "when the decision was about to start"):
            return {"status": "DONE", "skipped": "too late to start"}
        reasons = list(self.provider.problems(self, T))
        for r in self.cfg.rules:
            if self.fingerprint_state(r) == "CHANGED":
                reasons.append(f"the code of {r.id}'s rule changed since it was sealed (its fingerprint no longer "
                               "matches config/stockbot.yaml)")
        try:
            panel, report = self.provider.decision_panel(self, T, now)
        except Exception as exc:  # noqa: BLE001 - Alpaca errors after its retries: fail closed for the session
            why = f"today's panel could not be built ({type(exc).__name__}: {str(exc)[:200]})"
            self._carry(T, "DECIDE", "DONE", {"fail_closed": why}, session_why=["failed closed: " + why])
            self.alert(T, "fail_closed:data", "WARNING", f"no new entries on {_day(T)}",
                       why + "; nothing was decided for this close and holdings were carried.")
            return {"status": "DONE", "fail_closed": why}
        d = int(panel.days.get_loc(T))
        reasons += self._data_problems(panel, d, report)
        nosector = int(((panel.U[d] == 1) & (panel.sector[d] < 0)).sum())
        self._retire(T, "sectors", f"{nosector} of today's {int((panel.U[d] == 1).sum())} universe stocks have no "
                                   f"sector (the card retires the rule above {RETIRE_NO_SECTOR})"
                     if nosector > RETIRE_NO_SECTOR else None)
        fail_closed = "; ".join(reasons) if reasons else None
        suspended = self.ledger.get_flag("suspended")
        no_entries = fail_closed or (f"the bot is suspended by its stop rules since {suspended['session']} "
                                     f"({suspended['why']}); exits only until the owner restarts it"
                                     if suspended else None)
        prev = cal.previous_session(T)
        last = int(panel.n_bars[d]) - 1
        ex = panel.known.get("exdate")
        quint = None
        out, pending, chased = {}, [], []
        fallback = set(report.get("open_from_first_bar") or [])
        decided = {}
        for r in self.cfg.rules:                                  # the rules run before anything is booked
            W, N = rule_classes.make(r.strategy, r.params).weights(panel.for_rules())
            decided[r.id] = (W, N)
        if self.live_clock is not None and self._too_late(T, now, "when its results were ready to book"):
            return {"status": "DONE", "skipped": "too late to book"}
        with self.ledger.tx() as con:
            for r in self.cfg.rules:
                W, N = decided[r.id]
                keys = list(panel.keys)
                col = {k: j for j, k in enumerate(keys)}
                before, after = W[d, last], N[d]                  # the rule's weight in today's last bar, and tonight
                w_next = W[d + 1, 0] if d + 1 < len(panel.days) else np.zeros(len(keys))
                prevt = self.previous_targets(T, r.id, "rule")
                entries = self.ledger.entries(self._carry_source(T), r.id, "rule")
                held = {k: nxt for k, (night, nxt, pair) in prevt.items() if nxt > 0}
                targets, decisions, buys, sells = {}, [], [], []
                # 1. the bot's own holdings: kept while the rule keeps them, sold when it exits them
                for k, w in sorted(held.items()):
                    j = col.get(k)
                    entry = entries.get(k) or _day(prev)
                    if j is None:
                        targets[k] = (w, w, None, entry)
                        decisions.append((k, "hold", w, "not on today's panel: carried"))
                        continue
                    if after[j] > 0:
                        targets[k] = (float(after[j]), float(w_next[j]), None, entry)
                        decisions.append((k, "hold", float(after[j]), "kept by the rule"))
                        continue
                    if before[j] > 0:
                        before_ex = bool(ex is not None and d + 1 < ex.shape[0] and ex[d + 1, j] == 1)
                        why = messages.sell_reason(r.strategy, before_ex)
                    elif self._rule_held_since(N, panel, j, entry, d):
                        why = ("due out at an earlier decision that was missed; sold at this one"
                               if self._missed_since(entry, T) else
                               "today's data shows the rule left it at an earlier close (the live data then "
                               "differed); sold now")
                    elif len(cal.sessions(entry, T)) - 1 >= self.hold_sessions(r):
                        why = f"its {self.hold_sessions(r)} sessions are up"
                    else:
                        targets[k] = (w, w, None, entry)
                        decisions.append((k, "hold", w, "kept: the rule's book from today's data does not hold it; "
                                                        "sold when its sessions are up"))
                        continue
                    decisions.append((k, "sell", 0.0, why))
                    sells.append((self.ticker(k), why))
                # 2. the rule's entries at today's close (never the rest of its book: start flat, never chase)
                for j in np.flatnonzero((after > 0) & (before <= 0)):
                    k = keys[j]
                    if k in targets:
                        continue
                    if no_entries:
                        decisions.append((k, "dropped", 0.0, f"no new entries: {no_entries}"[:300]))
                        continue
                    if panel.U[d, j] != 1:
                        decisions.append((k, "dropped", 0.0, "not in today's universe"))
                        continue
                    total = sum(v[0] for v in targets.values())
                    if total + float(after[j]) > 1.0 + 1e-9:
                        log.warning("%s %s: buying %s would put the book above 100%% (%.4f): skipped", _day(T), r.id, k,
                                    total + float(after[j]))
                        decisions.append((k, "dropped", 0.0, f"the book is full: it would hold "
                                                             f"{total + float(after[j]):.0%} of its capital"))
                        continue
                    why = messages.buy_reason(r.strategy)
                    if k in fallback:
                        why += " (today's open from the first 15-minute bar)"
                    targets[k] = (float(after[j]), float(w_next[j]), None, _day(T))
                    decisions.append((k, "buy", float(after[j]), why))
                    buys.append((self.ticker(k), why))
                for k, v in targets.items():                      # a buy the rule held before today would be a chase
                    j = col.get(k)
                    if v[3] == _day(T) and j is not None and before[j] > 0:
                        chased.append(f"{r.id} {k}")
                self.ledger.put_targets(con, T, r.id, "rule", targets)
                self.ledger.put_decisions(con, T, "DECIDE", r.id, "rule", decisions)
                # the coin-flip control twin follows the bot's own trades
                ctl_prev = {k: v for k, v in self.previous_targets(T, r.id, "control").items() if v[1] > 0}
                ctl_entries = self.ledger.entries(self._carry_source(T), r.id, "control")
                ctl, cdec = {}, []
                for k, (night, nxt, pair) in ctl_prev.items():
                    if pair in targets:
                        ctl[k] = (targets[pair][0], targets[pair][1], pair, ctl_entries.get(k))
                        cdec.append((k, "hold", targets[pair][0], f"stands in for {self.ticker(pair)}"))
                    else:
                        cdec.append((k, "sell", 0.0, f"{self.ticker(pair)} sold"))
                taken = set(ctl) | set(ctl_prev)              # never sold and bought again at the same close
                new = [k for k, v in targets.items() if v[3] == _day(T) and k not in held]
                if new and quint is None:
                    from ..stocks import twins
                    quint = twins.vol_quintiles(panel)
                for slot, k in enumerate(sorted(new)):
                    twin = control.draw(panel, d, k, taken, self.cfg.control_seed, r.id, slot, quint)
                    if twin is None:
                        cdec.append((f"(none for {k})", "dropped", 0.0, "no eligible stock for the twin"))
                        continue
                    taken.add(twin)
                    ctl[twin] = (targets[k][0], targets[k][1], k, _day(T))
                    cdec.append((twin, "buy", targets[k][0], f"stands in for {self.ticker(k)}"))
                self.ledger.put_targets(con, T, r.id, "control", ctl)
                self.ledger.put_decisions(con, T, "DECIDE", r.id, "control", cdec)
                own = {keys[j]: round(float(after[j]), 12) for j in np.flatnonzero(after > 0)}
                opened = sorted(keys[j] for j in np.flatnonzero((after > 0) & (before <= 0)))
                out[r.id] = {"held": len(targets), "buys": len(buys), "sells": len(sells), "book": own,
                             "entries": opened}
                pending.append((r, buys, sells, len(targets)))
            # the session's record commits with the decision (a run stopped right after cannot lose it)
            finished = self.time_now(now) if (self.provider.replay or self.live_clock is not None) else \
                clock.as_ny(None)
            why = []
            if fail_closed:
                why.append("failed closed: " + fail_closed)
            if finished > clock.times(T)["close"] - pd.Timedelta(minutes=10):
                why.append(f"the decision finished at {finished:%H:%M} New York time, after "
                           f"{clock.times(T)['close'] - pd.Timedelta(minutes=10):%H:%M}")
            if chased:
                why.append("bought a stock the rule held before today: " + ", ".join(chased))
            self.ledger.set_phase(T, "DECIDE", "DONE", {"fail_closed": fail_closed, "suspended": bool(suspended),
                                                         "open_from_first_bar": sorted(fallback),
                                                         "finished": str(finished),
                                                         **{k: v for k, v in out.items()}}, con=con)
            self.ledger.set_session(T, not why, why, con=con)
        for r, buys, sells, held_after in pending:
            self.post(T, "DECIDE", r.id, messages.decide(_day(T), r, sorted(buys), sorted(sells), held_after,
                                                         no_entries, self.cfg.rules))
        if fail_closed:
            self.alert(T, "fail_closed:data", "WARNING", f"no new entries on {_day(T)}", fail_closed + ".")
        return {"status": "DONE", "fail_closed": fail_closed, **out}

    def _missed_since(self, entry, T) -> bool:
        """Whether a decision after the entry session and before T was skipped (no run inside its window)."""
        after = cal.next_session(pd.Timestamp(entry))
        prev = cal.previous_session(pd.Timestamp(T))
        if after > prev:
            return False
        return any(st == "SKIPPED" for st, _ in self.ledger.decide_statuses(after, prev).values())

    @staticmethod
    def _rule_held_since(N, panel, j: int, entry: str, d: int) -> bool:
        """Whether the rule's book held key j at a close from the bot's entry to the session before d."""
        first = int(np.searchsorted(panel.days, pd.Timestamp(entry)))
        return bool(first < d and (N[first:d, j] > 0).any())

    def _data_problems(self, panel, d: int, report: dict) -> list[str]:
        out = []
        last = int(panel_mod.decision_bars(panel.n_bars[d:d + 1], panel.bar_minutes)[0]) - 1
        uni = panel.U[d] == 1
        n = int(uni.sum())
        if n == 0:
            return ["the universe is empty today (calendar or ranking mismatch)"]
        no_bar = uni & ~np.isfinite(panel.o[d, last])
        if no_bar.sum() > MISSING_BARS_LIMIT * n:
            out.append(f"{int(no_bar.sum())} of {n} universe stocks have no bar ending at "
                       f"{'15:30' if panel.n_bars[d] == panel.B else '12:30'}")
        no_open = uni & ~(panel.O[d] > 0)
        if no_open.sum() > MISSING_BARS_LIMIT * n:
            out.append(f"{int(no_open.sum())} of {n} universe stocks have no official open")
        for f in panel_mod.SECTOR_FUNDS:
            fund = panel.ref.get(f)
            if fund is None or not np.isfinite(fund.o[d, last]) or not fund.O[d] > 0:
                out.append(f"the sector fund {f} has no bar or open today")
                break
        for f in panel_mod.SECTOR_FUNDS:                 # the formation reads the funds' last four sessions
            fund = panel.ref.get(f)
            back = slice(max(0, d - 4), d)
            if fund is None or not (np.isfinite(fund.O[back]) & np.isfinite(fund.C[back])).all():
                out.append(f"the sector fund {f}'s daily file lacks a recent session (stale data)")
                break
        if report.get("fund_errors"):
            out.append(f"{report['fund_errors']} sector fund request(s) failed after retries")
        if report.get("key_errors", 0) > MISSING_BARS_LIMIT * max(report.get("keys_asked", 0), 1):
            out.append(f"{report['key_errors']} of {report['keys_asked']} stock requests failed after retries")
        if report.get("action_errors") and any(r.strategy in NEEDS_DECLARED_ACTIONS for r in self.cfg.rules):
            out.append("the declared corporate actions could not be read")
        return out

    # ---------------------------------------------------------------- CLOSE_BOOK
    def _window_weights(self, panel, rule_id: str, book: str):
        D, B, K = panel.o.shape
        col = {k: j for j, k in enumerate(panel.keys)}
        W, N = np.zeros((D, B, K)), np.zeros((D, K))
        for i, day in enumerate(panel.days):
            for k, (night, nxt, pair) in self.ledger.targets(day, rule_id, book).items():
                if k in col:
                    N[i, col[k]] = night
                    if i + 1 < D:
                        W[i + 1, :panel.n_bars[i + 1], col[k]] = nxt
            if i == 0:
                prev = cal.previous_session(day)
                for k, (night, nxt, pair) in self.ledger.targets(prev, rule_id, book).items():
                    if k in col:
                        W[0, :panel.n_bars[0], col[k]] = nxt
        return W, N

    def close_book(self, T, now) -> dict:
        if not self.cfg.rules:
            self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"rules": 0})
            return {"status": "DONE"}
        if self.ledger.phase_status(T, "DECIDE") not in ("DONE", "SKIPPED"):
            return {"status": "RETRY", "why": "DECIDE has not run"}
        prev = cal.previous_session(T)
        if self.ledger.phase(prev, "DECIDE") and self.ledger.phase_status(prev, "CLOSE_BOOK") not in ("DONE", "SKIPPED"):
            return {"status": "RETRY", "why": f"the close of {_day(prev)} is not booked yet"}
        keys = set()
        for r, book in self.books():
            for day in cal.sessions(_window_start(T), T):
                keys |= set(self.ledger.targets(day, r.id, book))
            keys |= set(self.previous_targets(_window_start(T), r.id, book))
        cash = self.cash_night(T)
        if not keys:
            summary = {}
            with self.ledger.tx() as con:
                for r, book in self.books():
                    c = self._cash(r, book, T, cash)
                    eq0 = self.equity_before(r, book, T)
                    eq = eq0 * (1.0 + c)
                    self.ledger.put_mark(con, T, r.id, book, eq, 0.0, eq0 * c, 0.0, 0, c)
                    x = summary.setdefault(r.id, {"bought": [], "sold": [], "held": []})
                    if book == "rule":
                        x.update({"pnl": eq0 * c, "ret": c, "equity": eq})
                    else:
                        x.update({"control_pnl": eq0 * c, "control_ret": c, "control_equity": eq})
                self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"held": 0, "cash": cash}, con=con)
            self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), summary, self.cfg.rules))
            self._post_portfolio(T)
            for r in self.cfg.rules:
                self.apply_stop_rules(r, T)
            return {"status": "DONE", "held": 0}
        panel = self.provider.close_panel(self, T, keys, now)
        if pd.Timestamp(T) not in panel.days:
            return {"status": "RETRY", "why": "today is not on the close panel"}
        d = int(panel.days.get_loc(pd.Timestamp(T)))
        col = {k: j for j, k in enumerate(panel.keys)}
        summary = {}
        closed = {}                                     # (rule, book) -> what was sold today, for the portfolio message
        with self.ledger.tx() as con:
            for r, book in self.books():
                W, N = self._window_weights(panel, r.id, book)
                start_held = (W[0].max(axis=0) > 0)
                if start_held.any():                           # entered before the window: not a new entry here
                    panel.U[0, start_held] = 1.0
                res = engine.run(W, N, panel, self.costs)
                ret = float(res.daily_excess.iloc[d])
                cost = float(res.daily_cost.iloc[d])
                eq0 = self.equity_before(r, book, T)
                c = self._cash(r, book, T, cash)
                pnl = eq0 * (ret + c)                         # the book's return over cash, plus the cash rate
                eq = eq0 * (1.0 + ret + c)
                last = int(panel.n_bars[d]) - 1
                fills, bought, sold = [], [], []
                pos = self.ledger.positions(r.id, book)
                today = self.ledger.targets(T, r.id, book)
                for k in sorted(set(today) | {k for k in pos}):
                    j = col.get(k)
                    if j is None:
                        continue
                    before = float(W[d, last, j])
                    after = float(N[d, j])
                    if abs(after - before) < 1e-15:
                        if after > 0 and k in pos:
                            pos[k]["shares"] = after * eq / panel.C[d, j] if panel.C[d, j] > 0 else pos[k]["shares"]
                        continue
                    price = float(panel.C[d, j]) if panel.C[d, j] > 0 else float("nan")
                    traded = abs(after - before)
                    side = "buy" if after > before else "sell"
                    fills.append((k, side, traded, traded * eq / price if price > 0 else 0.0, price, "official close",
                                  traded * eq * self._rate(k, T, price)))
                    (bought if side == "buy" else sold).append((self.ticker(k), price))
                    if after > 0:
                        old = pos.get(k)
                        pos[k] = {"weight": after, "shares": after * eq / price if price > 0 else 0.0,
                                  "entry_session": old["entry_session"] if old else _day(T),
                                  "entry_price": old["entry_price"] if old else price,
                                  "pair": today.get(k, (0, 0, None))[2]}
                    else:
                        old = pos.pop(k, None)
                        if old and price > 0:
                            closed.setdefault((r.id, book), []).append(
                                (self.ticker(k), old["entry_session"], float(old["entry_price"]), price,
                                 _split_since(panel, d, j, old["entry_session"])))
                for k in list(pos):
                    if k not in today:
                        pos.pop(k, None)
                self.ledger.put_fills(con, T, "CLOSE_BOOK", r.id, book, fills)
                self.ledger.set_positions(con, r.id, book, pos)
                self.ledger.put_mark(con, T, r.id, book, eq, ret, pnl, cost, len(pos), c)
                x = summary.setdefault(r.id, {})
                if book == "rule":
                    x.update({"bought": sorted(bought), "sold": sorted(sold), "pnl": pnl, "ret": ret + c,
                              "equity": eq, "held": sorted(self.ticker(k) for k in pos)})
                else:
                    x.update({"control_pnl": pnl, "control_ret": ret + c, "control_equity": eq})
            self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"rules": len(self.cfg.rules), "cash": cash}, con=con)
        self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), summary, self.cfg.rules))
        self._post_portfolio(T, panel, d, col, closed)
        for r in self.cfg.rules:
            self.apply_stop_rules(r, T)
        return {"status": "DONE", **{k: {"ret": v["ret"]} for k, v in summary.items()}}

    # ---------------------------------------------------------------- the portfolio message
    def _post_portfolio(self, T, panel=None, d: int | None = None, col: dict | None = None,
                        closed: dict | None = None) -> None:
        """Everything held after the close, in plain words, once a session (docs/STOCK-BOT.md section 7). Not for a
        session caught up after a sleep: the latest close posts its own. It can never fail the close, which is booked
        before it: a problem is logged and alerted once a day instead."""
        if self.catching_up:
            return
        try:
            message = messages.portfolio(_day(T), self._portfolio_books(T, panel, d, col, closed or {}),
                                         self._fund_account(T), self.cfg.rules)
        except Exception as exc:                              # noqa: BLE001 - a message must never stop the book
            log.warning("the portfolio message for %s failed: %r", _day(T), exc)
            self.alert(T, "portfolio_message", "WARNING", f"no portfolio message on {_day(T)}",
                       f"It could not be built ({type(exc).__name__}: {str(exc)[:200]}). The close is booked as usual.")
            return
        self.post(T, "CLOSE_BOOK", "portfolio", message)

    def _portfolio_books(self, T, panel, d, col, closed: dict) -> list[dict]:
        """Each book after today's close: its mark, its holdings (oldest first) with today's official close and the
        change since entry (adjusted for splits the close panel shows), and what it sold today."""
        today = _day(T)
        since = self.ledger.get_flag("first_session")
        out = []
        for r, book in self.books():
            m = self.ledger.mark(T, r.id, book)
            if m is None:
                continue
            held = []
            rows = self.ledger.positions(r.id, book)
            for k in sorted(rows, key=lambda k: (rows[k]["entry_session"], self.ticker(k))):
                p = rows[k]
                j = (col or {}).get(k)
                close = float(panel.C[d, j]) if j is not None and panel.C[d, j] > 0 else None
                paid = float(p["entry_price"])
                change, split = None, False
                if close is not None and p["entry_session"] != today and paid > 0:
                    f = _split_since(panel, d, j, p["entry_session"])
                    change, split = close * f / paid - 1.0, f != 1.0
                held.append((self.ticker(k), p["entry_session"], paid, close, change, split))
            sold = [(t, entry, paid, at, at * f / paid - 1.0, f != 1.0)
                    for t, entry, paid, at, f in closed.get((r.id, book), []) if paid > 0]
            out.append({"rule": r, "book": book, "start": self.start_equity(r), "since": since,
                        "equity": float(m["equity"]), "pnl": float(m["pnl"]), "held": held, "sold": sold})
        return out

    def _fund_account(self, T) -> dict | None:
        """The fund account after its own close (its daily report, written by the fund tick's POST_CLOSE, which runs
        before CLOSE_BOOK). None where there is no fund side to read (replays, tests, the nightly self-check)."""
        root = self.paths.fund_reports
        if root is None:
            return None
        path = Path(root) / f"{_day(T)}.json"
        if not path.exists():
            return {"missing": True}
        rep = json.loads(path.read_text())
        p = rep["portfolio"]
        holdings = []
        for group in ("bots", "controls"):
            for b in rep.get(group) or []:
                for x in b.get("positions") or []:
                    qty = float(x["qty"])
                    if abs(qty) < 1e-12:
                        continue
                    holdings.append({"symbol": x["symbol"], "bot": b["id"], "qty": qty,
                                     "avg_price": float(x["avg_price"]), "price": float(x["value"]) / qty})
        return {"equity": float(p["end_equity"]), "start": float(p["virtual_start"]), "pnl_day": float(p["pnl_day"]),
                "holdings": holdings}

    # ---------------------------------------------------------------- the cash rate
    def cash_night(self, T) -> float:
        """The cash rate's accrual over the night into session T, exactly as the engine subtracts it (engine.rf_night):
        the pretend account earns it on all its capital (the engine's returns are in excess of it). A book earns it
        only once it has a mark before T (see _cash): the account opens at its first close."""
        T = pd.Timestamp(T).normalize()
        prev = cal.previous_session(T)
        days = pd.DatetimeIndex([prev, T])
        view = type("Days", (), {"days": days, "aux": panel_mod._aux(days)})()
        return float(engine.rf_night(view)[1])

    def _cash(self, r, book: str, T, cash: float) -> float:
        """The night's cash accrual for one book: nothing before its first mark (the account opens at that close)."""
        return cash if self.ledger.last_mark(r.id, book, before=T) is not None else 0.0

    # ---------------------------------------------------------------- stop rules
    def _series(self, r, book: str, T) -> list[dict]:
        """The book's marks up to T since the bot started, or since the owner last restarted it (`resume`)."""
        marks = self.ledger.marks_of(r.id, book, until=T)
        base = (self.ledger.get_flag("resumed") or {}).get("base_session")
        return [m for m in marks if base is None or m["session"] > base]

    def stop_state(self, r, T) -> dict:
        """The stop rules of the red-team memo (research/reports/league-4/D09-red-team.md, section 12) on the rule's
        net return in excess of cash, the series they were measured on. A: the fall from the peak, by age; B: the
        10- and 60-session losses; C: the rule against its coin-flip control over 60, 126 and 252 sessions.
        `flags` warn, `review` asks the owner whether to suspend, `suspend` stops new entries."""
        marks = self._series(r, "rule", T)
        rets = np.array([float(m["ret"]) for m in marks])
        w = np.concatenate([[1.0], np.cumprod(1.0 + rets)])
        n = len(marks)
        peak = float(w.max())
        fall = 1.0 - w[-1] / peak if peak > 0 else 0.0
        band = next(b for b in STOP_BANDS if b[0] is None or n <= b[0])
        loss10 = 1.0 - w[-1] / w[max(0, len(w) - 1 - 10)]
        loss60 = 1.0 - w[-1] / w[max(0, len(w) - 1 - 60)]
        label = f"sessions {n}" if band[0] is None else f"sessions 1 to {band[0]}" if band is STOP_BANDS[0] else \
            f"sessions up to {band[0]}"
        flags, review, suspend = {}, {}, {}
        if fall >= band[1]:
            flags["A"] = f"its book is {fall:.1%} below its peak (the flag is at {band[1]:.0%} for {label})"
        if fall >= band[2]:
            suspend["A"] = f"its book is {fall:.1%} below its peak (the stop is at {band[2]:.0%} for {label})"
        if loss10 > LOSS_10_FLAG:
            flags["B10"] = f"it lost {loss10:.1%} over ten sessions (the flag is at {LOSS_10_FLAG:.1%})"
        if loss10 > LOSS_10_SUSPEND:
            suspend["B10"] = f"it lost {loss10:.1%} over ten sessions (the stop is at {LOSS_10_SUSPEND:.1%})"
        if loss60 > LOSS_60_FLAG:
            flags["B60"] = f"it lost {loss60:.1%} over sixty sessions (the flag is at {LOSS_60_FLAG:.1%})"
        vs = {}
        # rule C compares the rule with its control over the whole record: a restart (resume) re-bases A and B only
        ctl = {m["session"]: float(m["ret"]) for m in self.ledger.marks_of(r.id, "control", until=T)}
        paired = [(float(m["ret"]), ctl[m["session"]]) for m in self.ledger.marks_of(r.id, "rule", until=T)
                  if m["session"] in ctl]
        if paired:
            diff = np.log1p(np.array([a for a, _ in paired])) - np.log1p(np.array([b for _, b in paired]))
            for h, (flag_at, review_at) in VS_CONTROL.items():
                if len(diff) < h:
                    continue
                gap = float(np.expm1(diff[-h:].sum()))
                vs[h] = gap
                if gap < review_at:
                    review[f"C{h}"] = (f"over the last {h} sessions it trails its coin-flip control by {-gap:.1%} (the "
                                       f"owner decides on a suspension beyond {-review_at:.1%})")
                elif gap < flag_at:
                    flags[f"C{h}"] = (f"over the last {h} sessions it trails its coin-flip control by {-gap:.1%} (the "
                                      f"flag is at {-flag_at:.1%})")
        return {"sessions": n, "fall": fall, "loss10": loss10, "loss60": loss60, "vs_control": vs,
                "flags": flags, "review": review, "suspend": suspend}

    def _new_causes(self, r, kind: str, causes: dict, T) -> dict:
        """The causes that were not active at the last check (alerts go out when a condition starts, not every day)."""
        name = f"stop_active:{r.id}:{kind}"
        before = self.ledger.get_flag(name) or {}
        now_active = {c: before.get(c, _day(T)) for c in causes}
        self.ledger.set_flag(name, now_active)
        return {c: why for c, why in causes.items() if c not in before}

    def apply_stop_rules(self, r, T) -> dict:
        st = self.stop_state(r, T)
        if st["suspend"] and not self.ledger.get_flag("suspended"):
            why = "; ".join(st["suspend"].values())
            self.ledger.set_flag("suspended", {"session": _day(T), "rule": r.id, "why": why})
            self.alert(T, f"stop:suspend:{r.id}", "ERROR", f"{r.id} suspended by its stop rules",
                       f"{why}. From the next decision on it makes no new entries and only sells, until the owner "
                       "restarts it (`qlab stockbot resume --owner-yes`).")
            self.ledger.incident(T, f"stop:suspend:{r.id}", f"{r.id} suspended by its stop rules", {"why": why})
        review = self._new_causes(r, "review", st["review"], T)
        if review:
            self.alert(T, f"stop:review:{r.id}", "ERROR", f"{r.id}: the owner's review is needed",
                       "; ".join(review.values()) + ". The bot keeps running in shadow; the owner decides whether to "
                       "suspend it.")
            self.ledger.incident(T, f"stop:review:{r.id}", f"{r.id}: a stop rule asks for the owner's review", review)
        flags = self._new_causes(r, "flag", st["flags"], T)
        if flags:
            self.alert(T, f"stop:flag:{r.id}", "WARNING", f"{r.id}: a stop-rule warning",
                       "; ".join(flags.values()) + ". The bot keeps running in shadow; this asks for the owner's "
                       "review.")
            self.ledger.incident(T, f"stop:flag:{r.id}", f"{r.id}: a stop-rule warning", flags)
        return st

    def _retire(self, T, cause: str, why: str | None) -> None:
        """Stop rule F: one of the card's retire conditions (`cause`: "sectors" or "costs"; `why` None when it does
        not hold today). The bot stops new entries (as a suspension) and the owner decides whether the rule is
        retired. Said when the condition starts, not every session it lasts."""
        name = f"retire_active:{cause}"
        if why is None:
            self.ledger.set_flag(name, None)
            return
        if not self.ledger.get_flag("suspended"):
            self.ledger.set_flag("suspended", {"session": _day(T), "rule": ",".join(r.id for r in self.cfg.rules),
                                               "why": "retire condition: " + why})
        if self.ledger.get_flag(name):
            return
        self.ledger.set_flag(name, {"since": _day(T), "why": why})
        self.alert(T, f"stop:retire:{cause}", "ERROR", "a retire condition was met",
                   f"{why}. The bot makes no new entries and only sells until the owner decides whether the rule is "
                   "retired (`qlab stockbot resume --owner-yes` restarts it).")
        self.ledger.incident(T, f"stop:retire:{cause}", "a retire condition was met", {"why": why})

    # ---------------------------------------------------------------- REFRESH
    def refresh(self, T, now) -> dict:
        if not self.cfg.rules:
            self.ledger.set_phase(T, "REFRESH", "DONE", {"rules": 0})
            return {"status": "DONE"}
        res = self.provider.refresh(self, T, now)
        if res.get("error_count"):
            self.ledger.set_phase(T, "REFRESH", "RETRY", res)
            self.alert(T, "refresh", "WARNING", f"REFRESH of {_day(T)} incomplete",
                       f"{res['error_count']} download(s) failed ({'; '.join(res.get('errors', [])[:2])}). It is tried "
                       "again; until it succeeds the next decision makes no new entries.")
            return {"status": "RETRY", **res}
        self._top = None
        self.ledger.set_phase(T, "REFRESH", "DONE", res)
        return {"status": "DONE", **res}

    # ---------------------------------------------------------------- CHECK (the nightly self-check)
    def check(self, T, now) -> dict:
        """After REFRESH: rebuild the decision from the stored data as it stood at 15:47 and compare it with what the
        bot decided live (stop rule E, L6); then the slower stop rules (D against 1.27 x SPY, F's cost check) and, on
        the week's last session, the live test against 500 coin-flip twins and the week's summary. A difference is
        alerted, recorded for the improvement bank, and the session is not clean."""
        if not self.cfg.rules:
            self.ledger.set_phase(T, "CHECK", "DONE", {"rules": 0})
            return {"status": "DONE"}
        for phase in ("DECIDE", "CLOSE_BOOK", "REFRESH"):
            if self.ledger.phase_status(T, phase) not in ("DONE", "SKIPPED"):
                return {"status": "RETRY", "why": f"{phase} of {_day(T)} is not done yet"}
        result = self._compare_with_replay(T)
        if result["differences"] and result.get("explained"):
            # stop rule E: a difference that the data explain (bars revised after 15:47) is a known live-data
            # difference: recorded for the bank's watch lane, the session stays clean
            self.ledger.incident(T, "check:data_revised", "the live decision differed from a replay because the "
                                 "data were revised after 15:47", result)
        elif result["differences"]:
            self._not_clean(T, "the decision differed from a replay on the stored data: " +
                            "; ".join(result["differences"])[:300])
            self.alert(T, "check:mismatch", "WARNING", f"self-check: the decision of {_day(T)} differed from a replay",
                       "; ".join(result["differences"])[:600] + ". The data the decision read were not revised "
                       "afterwards (or were not kept), so this may be a bug. Recorded for the improvement bank "
                       "(`qlab bank incidents`); the session does not count as clean.")
            self.ledger.incident(T, "check:mismatch", "the live decision differed from a replay on the stored data",
                                 result)
        extra = {}
        for r in self.cfg.rules:
            try:
                extra[f"{r.id}:beta"] = self._vs_beta_bench(r, T)
            except Exception as exc:  # noqa: BLE001 - a slower stop rule must not hold the check back
                extra[f"{r.id}:beta"] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}
            try:
                extra[f"{r.id}:costs"] = self._cost_check(r, T)
            except Exception as exc:  # noqa: BLE001
                extra[f"{r.id}:costs"] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}
        weekly = None
        if self._week_ends(T):
            weekly = {}
            for r in self.cfg.rules:
                try:
                    weekly[r.id] = self.live_twins(r, T)
                except Exception as exc:  # noqa: BLE001
                    weekly[r.id] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}
                    log.exception("live twins of %s failed", r.id)
            self.post(T, "CHECK", "week", messages.weekly(_day(T), self._week_summary(T, weekly, not result["differences"]),
                                                          self.cfg.rules))
        self.ledger.set_phase(T, "CHECK", "DONE", {**result, **extra, "weekly": weekly})
        return {"status": "DONE", "match": not result["differences"], "compared": result["compared"]}

    def _not_clean(self, T, why: str) -> None:
        rec = self.ledger.session_record(T) or {"why": []}
        self.ledger.set_session(T, False, list(rec["why"]) + [why])

    def _rule_outputs(self, panel, T) -> dict:
        """rule id -> (its book for the night {key: weight}, its entries at the close [keys]) on `panel`."""
        d = int(panel.days.get_loc(pd.Timestamp(T)))
        last = int(panel_mod.decision_bars(panel.n_bars[d:d + 1], panel.bar_minutes)[0]) - 1
        keys = list(panel.keys)
        out = {}
        for r in self.cfg.rules:
            W, N = rule_classes.make(r.strategy, r.params).weights(panel.for_rules())
            after, before = N[d], W[d, last]
            out[r.id] = ({keys[j]: round(float(after[j]), 12) for j in np.flatnonzero(after > 0)},
                         sorted(keys[j] for j in np.flatnonzero((after > 0) & (before <= 0))))
        return out

    def _differences(self, T, det: dict, outputs: dict) -> list[str]:
        """How a replay's rule outputs differ from what the decision recorded live."""
        out = []
        for r in self.cfg.rules:
            book, opened = outputs[r.id]
            live = det.get(r.id) if isinstance(det.get(r.id), dict) else {}
            if "book" in live:
                live_book = {k: float(v) for k, v in live["book"].items()}
                if set(live_book) != set(book):
                    gone, new = sorted(set(live_book) - set(book)), sorted(set(book) - set(live_book))
                    out.append(f"{r.id}: the rule's book for the night differs (live only: "
                               f"{', '.join(map(self.ticker, gone)) or 'none'}; replay only: "
                               f"{', '.join(map(self.ticker, new)) or 'none'})")
                elif any(abs(live_book[k] - book[k]) > 1e-9 for k in book):
                    out.append(f"{r.id}: the rule's weights for the night differ")
                live_opened = sorted(live.get("entries") or [])
            else:
                live_opened = sorted(x["key"] for x in self.ledger.decisions(T, r.id)
                                     if x["book"] == "rule" and x["action"] in ("buy", "dropped")
                                     and not str(x["key"]).startswith("("))
            if live_opened != opened:
                out.append(f"{r.id}: the picks differ (live {', '.join(map(self.ticker, live_opened)) or 'none'}; "
                           f"replay {', '.join(map(self.ticker, opened)) or 'none'})")
        return out

    def _legacy_inputs(self, T) -> dict:
        """The inputs of a decision made before the self-check existed (2026-11-30): its stored opens, and for a
        universe stock without one, the open of its stored 09:30 bar (the old decision's own fallback)."""
        stored = self.cache.opens(T)
        opens = {k: v for k, v in stored.items() if k not in panel_mod.FUNDS}
        fund_opens = {k: v for k, v in stored.items() if k in panel_mod.FUNDS}
        missing = sorted(self.universe_keys(T) - set(opens))
        first_bar = []
        if missing:
            opening = cal.session_open(pd.Timestamp(T))
            for k, df in self.cache.stored_day_bars(T, missing).items():
                t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(feed.NY)
                row = df[(t == opening).to_numpy()]
                if len(row) and float(row["o"].iloc[0]) > 0:
                    opens[k] = float(row["o"].iloc[0])
                    first_bar.append(k)
        return {"opens": opens, "fund_opens": fund_opens, "declared": {}, "unknown": [], "rebuilt": True,
                "open_from_first_bar": first_bar}

    def _compare_with_replay(self, T) -> dict:
        """Stop rule E's check, in two replays. (a) With the very data the decision read (its bars, opens and declared
        actions, kept at DECIDE): the decision must come out the same, or it is a bug. (b) With the data REFRESH
        stored that evening: a difference here, after (a) matched, comes from the data changing after 15:47 (the
        red-team memo's L6) when the bars were revised, and from a difference between the live and stored data paths
        (a bug) when they were not. A decision whose bars were not kept (before 2026-12-01, or a replay) gets (b)
        alone, and any difference counts as unexplained."""
        p = self.ledger.phase(T, "DECIDE")
        det = json.loads(p["detail"] or "{}") if p else {}
        out = {"compared": False, "differences": [], "notes": [], "open_gaps": []}
        if p is None or p["status"] != "DONE" or det.get("skipped") or \
                not any(isinstance(det.get(r.id), dict) for r in self.cfg.rules):
            out["notes"].append("no decision was made live (skipped, or its panel could not be built), so there is "
                                "nothing to compare")
            return out
        if det.get("fail_closed"):
            out["notes"].append("the decision failed closed (no new entries): its exits are compared")
        legacy = not any(isinstance(det.get(r.id), dict) and "book" in det[r.id] for r in self.cfg.rules)
        if legacy and not self.provider.replay and self.cache.decision_inputs(T) is None:
            self.cache.store_decision_inputs(T, self._legacy_inputs(T))
            out["notes"].append("the decision ran before the self-check existed: its picks are compared, from its "
                                "stored opens")
        exact_possible = not legacy and not self.provider.replay and self.cache.live_bars(T) is not None
        if exact_possible:
            try:
                panel_a, _ = self.provider.check_panel(self, T, exact=True)
                diffs_a = self._differences(T, det, self._rule_outputs(panel_a, T))
            except Exception as exc:  # noqa: BLE001 - a self-check that cannot run is itself a finding
                out["differences"].append(f"the exact replay could not be built ({type(exc).__name__}: "
                                          f"{str(exc)[:160]})")
                return out
            out["exact_matched"] = not diffs_a
            if diffs_a:
                out["compared"] = True
                out["differences"] = ["with the very data it read: " + x for x in diffs_a]
                return out
        try:
            panel_b, rep = self.provider.check_panel(self, T)
            diffs_b = self._differences(T, det, self._rule_outputs(panel_b, T))
        except Exception as exc:  # noqa: BLE001
            out["differences"].append(f"the replay could not be built ({type(exc).__name__}: {str(exc)[:160]})")
            return out
        out["compared"] = True
        try:
            revised, not_stored = self._revised_bars(T)
        except Exception as exc:  # noqa: BLE001 - the revision check must not take the comparison down
            revised, not_stored = None, []
            out["notes"].append(f"the bars could not be compared ({type(exc).__name__}: {str(exc)[:120]})")
        if revised is not None:
            out["bars_revised"] = revised
            if not_stored:
                out["notes"].append(f"{len(not_stored)} name(s) the decision read have no bars stored that evening")
        out["differences"] = diffs_b
        if diffs_b and out.get("exact_matched") and revised:
            out["explained"] = (f"the decision follows from the data it read; the 15-minute bars of {len(revised)} "
                                f"name(s) were revised after 15:47 ({', '.join(map(self.ticker, revised[:8]))}"
                                f"{' and more' if len(revised) > 8 else ''})")
        elif diffs_b and out.get("exact_matched"):
            out["differences"] = [x + " (the bars were not revised: the live and stored data paths differ)"
                                  for x in diffs_b]
        # today's opens as the decision read them against the official opens stored by REFRESH (information: a known
        # live-data difference, not a mismatch by itself)
        inputs = rep.get("inputs") or {}
        for k, o in sorted((inputs.get("opens") or {}).items()):
            daily = self.cache.daily(k)
            if daily is None or pd.Timestamp(T) not in daily.index:
                continue
            official = float(daily.loc[pd.Timestamp(T), "o"])
            if official > 0 and abs(float(o) / official - 1.0) > 1e-4:
                out["open_gaps"].append({"key": k, "live": float(o), "official": official})
        if out["open_gaps"]:
            out["notes"].append(f"{len(out['open_gaps'])} open(s) read live differ from the official open by more "
                                "than 1 bp")
        return out

    def _revised_bars(self, T) -> tuple[list[str] | None, list[str]]:
        """(names whose 15-minute bars to 15:30, as the decision read them, differ from the bars REFRESH stored that
        evening; names with no stored bars). None for the first when the decision's bars were not kept."""
        live = self.cache.live_bars(T) if not self.provider.replay else None
        if live is None or not len(live):
            return None, []
        names = sorted(set(live["name"]))
        stored = self.cache.stored_day_bars(T, names)
        cut = cal.session_close(pd.Timestamp(T)) - pd.Timedelta(minutes=30)
        revised, missing = [], []
        for name, a in live.groupby("name"):
            b = stored.get(name)
            if b is None or not len(b):
                missing.append(name)
                continue
            tb = pd.to_datetime(b["t"], utc=True, format="ISO8601").dt.tz_convert(feed.NY)
            b = b[(tb < cut).to_numpy()]
            x = a.set_index(pd.to_datetime(a["t"], utc=True, format="ISO8601"))[["o", "h", "l", "c", "v"]].sort_index()
            y = b.set_index(pd.to_datetime(b["t"], utc=True, format="ISO8601"))[["o", "h", "l", "c", "v"]].sort_index()
            if not x.index.equals(y.index) or not np.allclose(x.to_numpy(float), y.to_numpy(float), rtol=1e-9,
                                                               atol=0.0, equal_nan=True):
                revised.append(name)
        return revised, missing

    def _vs_beta_bench(self, r, T) -> dict:
        """Stop rule D: the rule's 252-session growth over 1.27 x SPY (both in excess of cash), from SPY's daily file
        (the fund tick refreshes it before each open, so it runs a session behind). A review, never a suspension."""
        marks = self.ledger.marks_of(r.id, "rule", until=T)           # the whole record, as rule C
        if len(marks) < 252:
            return {"sessions": len(marks), "needs": 252}
        from ..data import store
        spy = store.load("SPY")
        fac = spy["adj_close"] / spy["close"]
        ao, ac = spy["open"] * fac, spy["adj_close"]
        night, day = ao / ac.shift(1) - 1.0, ac / ao - 1.0
        days = pd.DatetimeIndex([pd.Timestamp(m["session"]) for m in marks])
        rfn = engine.rf_night(type("Days", (), {"days": days, "aux": panel_mod._aux(days)})())
        spy_x = ((1.0 + night.reindex(days).to_numpy() - rfn) * (1.0 + day.reindex(days).to_numpy()) - 1.0)
        rule_x = np.array([float(m["ret"]) for m in marks])
        ok = np.isfinite(spy_x)
        rel = rule_x[ok] - BETA_BENCH * spy_x[ok]
        if len(rel) < 252:
            return {"sessions": int(len(rel)), "needs": 252}
        gap = float(np.expm1(np.log1p(rel[-252:]).sum()))
        out = {"gap_252": gap, "review_below": VS_BETA_252}
        if gap < VS_BETA_252:
            new = self._new_causes(r, "beta", {"D": "x"}, T)
            if new:
                self.alert(T, f"stop:beta:{r.id}", "WARNING", f"{r.id}: behind 1.27 x SPY",
                           f"Over the last 252 sessions it trails 1.27 times the S&P 500 fund by {-gap:.1%} (the "
                           f"review is at {-VS_BETA_252:.1%}). This happened in 2017, 2021 and 2024 in calm bull markets; "
                           "the owner reviews, nothing is suspended.")
                self.ledger.incident(T, f"stop:beta:{r.id}", f"{r.id} trails 1.27 x SPY", out)
        else:
            self._new_causes(r, "beta", {}, T)
        return out

    def _cost_check(self, r, T) -> dict:
        """Stop rule F's cost condition: the quoted half-spread at 15:30 of every stock the rule traded today, against
        the cost model's half-spread for it (max(floor, the key's measured `rest` half-spread)); over the last 100
        trades, a quoted cost above 1.5 times the model's is a retire condition. Shadow fills cost nothing real: the
        quote is the closest live measure there is."""
        traded = sorted({f["key"] for f in self.ledger.fills(T) if f["rule"] == r.id and f["book"] == "rule"})
        rows = []
        if traded:
            measured = self.provider.half_spreads(self, T, traded)
            sides = {(f["key"], f["side"]) for f in self.ledger.fills(T) if f["rule"] == r.id and f["book"] == "rule"}
            price = {f["key"]: float(f["price"]) for f in self.ledger.fills(T) if f["rule"] == r.id
                     and f["book"] == "rule" and f["price"] and f["price"] > 0}
            for k, side in sorted(sides):
                if k in measured:
                    rows.append((r.id, "rule", k, side, measured[k], self._model_half_bps(k, T, price.get(k))))
        if rows:
            with self.ledger.tx() as con:
                self.ledger.put_costs(con, T, r.id, rows)
        hist = self.ledger.costs_of(r.id)[-RETIRE_COST_TRADES:]
        out = {"today": len(rows), "trades": len(hist)}
        if len(hist) >= RETIRE_COST_TRADES:
            # medians: one quote window per trade is noisy, and the model's spreads are medians of sampled windows
            ratio = float(np.median([h["measured_half_bps"] for h in hist]) /
                          max(np.median([h["model_half_bps"] for h in hist]), 1e-9))
            out["ratio"] = ratio
            self._retire(T, "costs", f"over the last {RETIRE_COST_TRADES} trades the median quoted half-spread at "
                                     f"15:30 was {ratio:.2f} times the cost model's (the card retires the rule above "
                                     f"{RETIRE_COST_RATIO:.1f})" if ratio > RETIRE_COST_RATIO else None)
        return out

    def _model_half_bps(self, key: str, T, price: float | None = None) -> float:
        """The half-spread (bps) the engine charges for `key` on T, as _rate computes it without the fee: max(floor,
        the key's measured `rest` half-spread), or max(floor, half a cent over the price) for a key never measured."""
        from ..stocks.costs import _nearest
        c = self.costs
        measured = c._measured_years(key)
        rests = {y: v[1] for y, v in (measured or {}).items() if v[1] is not None}
        if rests:
            half = rests[_nearest(rests, int(pd.Timestamp(T).year))]
        else:
            half = 0.5 * c.tick / price * 1e4 if price and price > 0 else 0.0
        return float(max(c.floor_bps, half))

    @staticmethod
    def _week_ends(T) -> bool:
        """Whether T is the last session of its week (the weekly summary goes out then)."""
        nxt = pd.Timestamp(cal.next_session(pd.Timestamp(T)))
        return nxt.isocalendar()[:2] != pd.Timestamp(T).isocalendar()[:2]

    def live_twins(self, r, T) -> dict:
        """The rule's live record against 500 coin-flip twins: the same trades, at the same times and sizes, each in a
        random stock of the same volatility quintile (qlab.stocks.twins.twin_test, as in the league). The twins'
        volatility is measured with the history before the bot's first session."""
        from ..stocks import twins
        first = pd.Timestamp(self.ledger.get_flag("first_session") or _day(T))
        sessions = cal.sessions(first, pd.Timestamp(T))
        out = {"sessions": int(len(sessions)), "first": _day(first)}
        if len(sessions) < 2 or not self.ledger.marks_of(r.id, "rule", until=T):
            return {**out, "note": "too early"}
        history = cal.sessions(first - pd.Timedelta(days=200), first)[-(twins.VOL_WINDOW + 25):][0]
        panel = self.provider.twins_panel(self, history, T)
        a = int(np.searchsorted(panel.days, first))
        W, N = self._window_weights(panel, r.id, "rule")
        q = twins.vol_quintiles(panel)
        scored = panel.slice_days(a, len(panel.days))
        res = twins.twin_test(W[a:], N[a:], scored, self.costs, n=LIVE_TWINS, seed=3, quintiles=q[a:])
        rule_growth = float(np.prod([1.0 + float(m["ret"]) + float(m.get("cash") or 0.0)
                                     for m in self.ledger.marks_of(r.id, "rule", until=T)]) - 1.0)
        out.update({"rule_annual": res.get("actual_annual"), "twins_mean_annual": res.get("twin_mean_annual"),
                    "p_value": res.get("p_value"), "percentile": res.get("percentile"),
                    "applicable": bool(res.get("applicable", True)), "rule_growth": rule_growth})
        self.ledger.set_flag(f"live_twins:{r.id}", {**out, "session": _day(T)})
        return out

    def _week_summary(self, T, weekly: dict, matched_today: bool = True) -> dict:
        week = [s for s in cal.sessions(pd.Timestamp(T) - pd.Timedelta(days=7), pd.Timestamp(T))
                if s.isocalendar()[:2] == pd.Timestamp(T).isocalendar()[:2]]
        checks = []
        for s in week:
            ph = self.ledger.phase(s, "CHECK")
            det = json.loads(ph["detail"] or "{}") if ph else {}
            if s == pd.Timestamp(T):
                continue
            checks.append(bool(ph and ph["status"] == "DONE" and not det.get("differences")))
        out = {"week": [_day(s) for s in week], "clean": self.ledger.clean_counts(),
               "suspended": self.ledger.get_flag("suspended"), "rules": {}}
        for r in self.cfg.rules:
            marks = self.ledger.marks_of(r.id, "rule", until=T)
            ctl = self.ledger.marks_of(r.id, "control", until=T)
            grow = lambda ms: float(np.prod([1.0 + float(m["ret"]) + float(m.get("cash") or 0.0) for m in ms]) - 1.0)  # noqa: E731
            st = self.stop_state(r, T)
            out["rules"][r.id] = {"growth": grow(marks), "control_growth": grow(ctl), "sessions": len(marks),
                                  "equity": float(marks[-1]["equity"]) if marks else self.start_equity(r),
                                  "twins": weekly.get(r.id) or {},
                                  "stop": sorted(list(st["flags"].values()) + list(st["review"].values()))}
        out["checks_matched"] = sum(checks) + int(bool(matched_today))
        out["checks"] = len(checks) + 1
        return out

    # ---------------------------------------------------------------- reports
    def status(self) -> dict:
        rows = []
        fingerprints = {r.id: self.fingerprint_state(r) for r in self.cfg.rules}
        for r in self.cfg.rules:
            for book in ("rule", "control"):
                m = self.ledger.last_mark(r.id, book)
                rows.append({"rule": r.title, "book": book, "positions": len(self.ledger.positions(r.id, book)),
                             "equity": m["equity"] if m else self.start_equity(r), "last_mark": m["session"] if m else None})
        checks = []
        for ph in self.ledger.phases(60):
            if ph["phase"] == "CHECK" and ph["status"] == "DONE":
                det = json.loads(ph["detail"] or "{}")
                checks.append({"session": ph["session"], "compared": det.get("compared"),
                               "differences": det.get("differences") or [], "notes": det.get("notes") or []})
        stops = {}
        last = {r.id: self.ledger.last_mark(r.id, "rule") for r in self.cfg.rules}
        for r in self.cfg.rules:
            if last[r.id]:
                st = self.stop_state(r, last[r.id]["session"])
                stops[r.id] = sorted(list(st["flags"].values()) + list(st["review"].values()))
        return {"stage": self.cfg.stage, "capital": self.cfg.capital,
                "rules": [{"id": r.id, "title": r.title, "strategy": r.strategy, "capital_fraction": r.capital_fraction,
                           "proven": r.proven, "failed_conditions": list(r.failed_conditions),
                           "fingerprint": fingerprints[r.id]} for r in self.cfg.rules],
                "books": rows, "phases": self.ledger.phases(12), "alerts": self.ledger.alerts(10),
                "clean": self.ledger.clean_counts(), "suspended": self.ledger.get_flag("suspended"),
                "checks": checks[:5], "stops": stops,
                "live_twins": {r.id: self.ledger.get_flag(f"live_twins:{r.id}") for r in self.cfg.rules},
                "incidents": len(self.ledger.incidents())}


def format_status(st: dict) -> str:
    lines = [f"Stock bot: stage {st['stage'].upper()} (PAPER: no orders), capital ${st['capital']:,.2f}"]
    if not st["rules"]:
        lines.append("No rules configured: the bot is idle.")
    for r in st["rules"]:
        lines.append(f"  rule {r['title']}: {r['strategy']}, {r['capital_fraction']:.0%} of capital; "
                     f"rule code {r['fingerprint']}")
    c = st.get("clean") or {}
    if st["rules"]:
        lines.append(f"Clean sessions: {c.get('clean', 0)} of {c.get('sessions', 0)}, {c.get('clean_in_a_row', 0)} in a row "
                     "(ten in a row are needed before paper)")
    if st.get("suspended"):
        s = st["suspended"]
        lines.append(f"SUSPENDED since {s['session']} ({s['rule']}): {s['why']}. Exits only until the owner restarts it.")
    for b in st["books"]:
        lines.append(f"  {b['rule']} [{b['book']}]: {b['positions']} positions, equity ${b['equity']:,.2f} "
                     f"(last mark {b['last_mark']})")
    for rid, warn in (st.get("stops") or {}).items():
        for w in warn:
            lines.append(f"  stop-rule warning, {rid}: {w}")
    for rid, tw in (st.get("live_twins") or {}).items():
        if tw and tw.get("p_value") is not None:
            lines.append(f"  live test of {rid} against 500 coin-flip twins ({tw['session']}, {tw['sessions']} sessions): "
                         f"better than {tw['percentile']:.0f}% of them, p = {tw['p_value']:.2f}")
    if st.get("checks"):
        lines.append("Self-checks (the decision against a replay on the stored data):")
        for c in st["checks"]:
            verdict = "differed: " + "; ".join(c["differences"])[:160] if c["differences"] else \
                ("matched" if c["compared"] else "nothing to compare")
            lines.append(f"  {c['session']}: {verdict}")
    if st.get("incidents"):
        lines.append(f"Incidents recorded for the improvement bank: {st['incidents']} (`qlab bank incidents`)")
    if st["phases"]:
        lines.append("Last phases:")
        lines += [f"  {p['session']} {p['phase']}: {p['status']}" for p in st["phases"]]
    if st["alerts"]:
        lines.append("Last alerts:")
        lines += [f"  {a['session']} {a['severity']}: {a['title']}" for a in st["alerts"]]
    return "\n".join(lines)


# ====================================================================================================== entry points
def live_bot(notifier, cfg: BotConfig | None = None) -> StockBot:
    from .config import load
    return StockBot(cfg or load(), BotPaths.live(), notifier, AlpacaProvider())


def tick_hook(now, notifier, live_clock=None, deadline: float | None = None, root: Path | None = None) -> dict:
    """Whatever phase is due (the stock bot's own run, qlab.stockbot.runner.run, calls this under the bot's lock and
    time budget). On a live run `live_clock` reads the real time before each phase; no bookkeeping phase starts after
    `deadline` (time.monotonic())."""
    from .config import load
    cfg = load()
    if not cfg.rules:
        return {"idle": True}
    bot = StockBot(cfg, BotPaths(Path(root)) if root is not None else BotPaths.live(), notifier, AlpacaProvider())
    try:
        return bot.run_due(now, live_clock=live_clock, deadline=deadline)
    finally:
        bot.close()


def replay(session, cfg: BotConfig, root: Path, notifier, provider: ReplayProvider | None = None) -> dict:
    """All four phases of a past session from cached data, in a sandbox ledger; sends nothing (notifier is the
    caller's: a printing or recording one)."""
    bot = StockBot(cfg, BotPaths(Path(root)), notifier, provider or ReplayProvider())
    try:
        T = pd.Timestamp(session).normalize()
        out = {}
        for phase in clock.PHASES:
            out[phase] = bot.run_phase(T, phase, clock.times(T)[phase] + pd.Timedelta(minutes=1))
        return out
    finally:
        bot.close()


def promotion_check(bot: StockBot, owner_yes: bool) -> tuple[bool, str]:
    c = bot.ledger.clean_counts()
    if c["clean_in_a_row"] < 10:
        return False, (f"refused: {c['clean_in_a_row']} clean session(s) in a row ({c['clean']} of {c['sessions']} "
                       "in all); ten in a row are needed, and the count restarts after any session that is not clean")
    if bot.ledger.get_flag("suspended"):
        return False, "refused: the bot is suspended by its stop rules"
    if not owner_yes:
        return False, "refused: the owner's yes is needed (pass --owner-yes only when the owner has said so)"
    return False, ("refused for now: this build has no order code at all, so there is nothing to promote to; the "
                   "paper stage needs its own build and the owner's yes")
