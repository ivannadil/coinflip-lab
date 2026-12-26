"""The stock bot's day: OPEN_BOOK, DECIDE, CLOSE_BOOK, REFRESH, CHECK (docs/STOCK-BOT.md). PAPER ONLY.

Every decision is the research rule's own: the rule classes of qlab/stocks/rules.py run on the panel of
qlab/stocks/panel.py, built as it stands at 15:47 (build_stock_panel(..., decision_day=today)). The bot then books
would-be fills at the official open and close, and works out each day's return with the research engine itself
(qlab.stocks.engine.run on the last sessions, with the weights the bot recorded), so the shadow P&L is the backtest's
arithmetic: conventions 1.4 costs, dividends through the total-return nights.

The stage, shadow or paper, is recorded in the ledger (qlab.stockbot.stage), never set in config/stockbot.yaml. In
stage paper each closing trade of a rule's own book also becomes a closing-auction order in the lab's own simulator,
var/stockbot/paper.db (qlab.stockbot.paper), written right after the decision commits and filled at the official
close with the shadow book's arithmetic, and the nightly check proves the two books equal to the cent. The optional
Alpaca paper mirror (qlab.stockbot.mirror, off by default) is the only path to an order outside the lab, and only to
Alpaca's paper host. The decision itself is the same in both stages (research/drafts/d09-paper/SPEC.md).

Fail closed: missing or stale data means no new entries that session (exits are still recorded), one alert, and the
reason in the ledger. A missed DECIDE is skipped, never chased; the bookkeeping phases catch up.
"""
from __future__ import annotations

import contextlib
import dataclasses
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
from ..execution.broker import OrderState
from . import clock, control, feed, members, messages, universe
from . import mirror as mirror_mod
from . import paper as paper_mod
from . import stage as stage_mod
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
    kill_file: Path | None = None       # the lab's kill switch, var/KILL (live only): it ends a paper stage

    @property
    def state_db(self) -> Path:
        return self.root / "state.db"

    @property
    def paper_db(self) -> Path:
        """The paper book (qlab.stockbot.paper): var/stockbot/paper.db live, never the fund bots' var/paper.db."""
        return self.root / "paper.db"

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
        return cls(lab_config.VAR / "stockbot", lab_config.REPORTS / "daily", lab_config.VAR / "KILL")


class PromotionRefused(RuntimeError):
    """promote_to_paper refused: the text says why (promotion_check's first failed check)."""


def _same_path(a, b) -> bool:
    try:
        return Path(a).resolve() == Path(b).resolve()
    except Exception:  # noqa: BLE001
        return False


def _paper_line(text: str, *args) -> None:
    """One line per paper step in the stock bot's log: a run's output goes to var/logs/stockbot.log (no key ever
    appears in one)."""
    line = text % args if args else text
    log.info(line)
    print(f"{pd.Timestamp.now(tz=clock.NY):%Y-%m-%d %H:%M:%S} {line}", flush=True)


def _ref_price(panel, d: int, j) -> float:
    """The decision panel's last finite bar close of key column j on day d, over the bars that end by 15:30 (12:30):
    an order's reference price. NaN when there is none."""
    if j is None:
        return float("nan")
    nb = int(panel_mod.decision_bars(panel.n_bars[d:d + 1], panel.bar_minutes)[0])
    closes = np.asarray(panel.c[d, :nb, j], dtype=float)
    ok = np.flatnonzero(np.isfinite(closes))
    return float(closes[ok[-1]]) if len(ok) else float("nan")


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
        # the daily files are replaced: a session stored late asks for the later stored sessions' rows too, or they are gone
        last = max([T, *(pd.Timestamp(s) for s in bot.cache.stored_sessions()[-1:])])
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
                got[adj], failed = feed.daily_rows_many(names, asof, start, last, adj, get=self.get, now=now)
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
                if with_adjusted:
                    bot.cache.store_daily(k, *(got[adj][t] for adj in adjustments))
                else:
                    bot.cache.store_raw(k, got["raw"][t])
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
        listed = set(members.members_on(T))
        wanted = bot.universe_keys(T) | bot.universe_keys(nxt) | bot.held_keys()
        errors = self.store_session(bot, T, sorted(wanted), list(panel_mod.FUNDS), now=now)
        # the other members only rank next month (their raw daily rows, no 15-minute bars): a failure there is
        # reported, it does not hold the bot back
        member_errors = self.store_session(bot, T, sorted(listed - wanted), [], with_adjusted=False, now=now,
                                           with_bars=False)
        month_end = nxt.to_period("M") != T.to_period("M")
        # ... but of a stock that has just joined the index nothing is stored yet: a list made without this evening's
        # rows would lack it for the whole month. So its failure does hold the bot back, until the morning of the month's
        # first session: that day's decision needs a list, so it is then made without the stock, and the owner is told
        unpriced = universe.without_prices(members.members_on(nxt), bot.cache) if month_end else []
        if clock.as_ny(now) < cal.session_open(nxt) - clock.NEW_MEMBER_WAIT_ENDS:
            errors += [e for e in member_errors if e.split(":")[0] in unpriced]
        if month_end and not errors:
            universe.ensure_month(str(nxt.to_period("M")), bot.cache, bot.paths.top200_live)
            bot._top = None
            newcomers = bot.universe_keys(nxt) - wanted
            errors += self.store_session(bot, T, sorted(newcomers), [], now=now)
            wanted |= newcomers
            errors += self.backfill_history(bot)
        bot.cache.note_session(T, sorted(wanted | listed), list(panel_mod.FUNDS), complete=not errors)
        return {"stored": len(wanted | listed), "errors": errors[:5], "error_count": len(errors),
                "member_errors": len(member_errors), "unpriced": unpriced}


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


class StoredProvider(AlpacaProvider):
    """A past session replayed from stored data only (`replay --ledger`, SPEC 7.5): the bars, opens and declared
    corporate actions its decision kept, and the bot's cache for the close. It never downloads."""
    replay = True

    def __init__(self):
        super().__init__(get=self._never)

    @staticmethod
    def _never(*args, **kwargs):
        raise feed.FeedError("the stored replay never downloads")

    def decision_panel(self, bot, session, now) -> tuple[panel_mod.StockPanel, dict]:
        p, rep = self.check_panel(bot, session, exact=True)
        inputs = rep.get("inputs") or {}
        return p, {"errors": [], "key_errors": 0, "fund_errors": 0, "action_errors": 0,
                   "keys_asked": len(inputs.get("keys") or []), "unknown_actions": len(inputs.get("unknown") or []),
                   "open_from_first_bar": list(inputs.get("open_from_first_bar") or [])}

    def opens(self, bot, session, keys, funds, now) -> tuple[dict, dict]:
        stored = bot.cache.opens(session)
        return {k: stored[k] for k in keys if k in stored}, {f: stored[f] for f in funds if f in stored}

    def close_panel(self, bot, session, keys, now=None) -> panel_mod.StockPanel:
        T = pd.Timestamp(session).normalize()
        start = _window_start(T)
        return panel_mod.build_stock_panel(start, T, keys=sorted(keys), history_from=start, source=self._source(bot))

    def refresh(self, bot, session, now) -> dict:
        return {"stored": 0, "source": "stored replay: nothing to download"}

    def half_spreads(self, bot, session, keys) -> dict:
        return {}

    def problems(self, bot, session) -> list[str]:
        return [] if cal.is_session(pd.Timestamp(session)) else ["the exchange calendar has no session today"]


# ====================================================================================================== the bot
class StockBot:
    def __init__(self, cfg: BotConfig, paths: BotPaths, notifier, provider=None, costs: StockCostModel | None = None,
                 readonly: bool = False, *, mirror_adapter_factory=None, dry_run: bool = False):
        """mirror_adapter_factory: a function with no arguments that returns the Alpaca paper adapter (or None when no
        keys are stored); by default only the live bot has one. dry_run: a dry run or a replay, whose mirror records
        what it would send and never sends anything."""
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
        self.dry_run = bool(dry_run)
        self.mirror_adapter_factory = mirror_adapter_factory
        self._mirror = None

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
        sev, title, text = messages.alert(severity, what, body, self.cfg.rules, prefix=self._prefix(session))
        if self.ledger.alert_once(session, cause, sev, title, text):
            log.warning("%s %s | %s", sev, title, body)
            self._deliver(session, sev, title, text)

    def post(self, session, phase: str, slot: str, message) -> None:
        if message is None:
            return
        sev, title, text = message
        if self.ledger.message_once(session, phase, slot, title, text):
            self._deliver(session, sev, title, text)

    # ---------------------------------------------------------------- the stage (research/drafts/d09-paper/SPEC.md)
    def stage_view(self, session=None) -> stage_mod.StageView:
        """The stage of `session` (today by default) as qlab.stockbot.stage records it, with one more problem: a paper
        stage whose paper book has no record of it."""
        day = _day(session) if session is not None else _day(clock.as_ny(None).tz_localize(None).normalize())
        view = stage_mod.stage_at(self.ledger, self.cfg, day)
        if view.stage == "paper" and view.epoch is not None and not self._epoch_recorded(view.epoch):
            problems = view.problems + (f"the paper book var/stockbot/paper.db has no paper stage {view.epoch}",)
            view = dataclasses.replace(view, acting="shadow", problems=problems)
        return view

    def _epoch_recorded(self, epoch) -> bool:
        if not self.paths.paper_db.exists():
            return False
        try:
            with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
                return book.epoch(epoch) is not None
        except Exception:  # noqa: BLE001 - an unreadable paper book has no record of anything
            return False

    def _acted(self, session) -> tuple[str, int | None]:
        """The stage a session acted in: its DECIDE record's `stage` (shadow when absent), and the paper stage."""
        p = self.ledger.phase(session, "DECIDE")
        if p is None or p["status"] not in ("DONE", "SKIPPED"):
            return "shadow", None
        det = json.loads(p["detail"] or "{}")
        return str(det.get("stage", "shadow")), det.get("epoch")

    def _prefix(self, session) -> str:
        """The message prefix of a session: PAPER when it acted in stage paper, or before its decision when the stage
        at it is paper; SHADOW otherwise (and whenever the stage cannot be read)."""
        try:
            p = self.ledger.phase(session, "DECIDE")
            if p is not None and p["status"] in ("DONE", "SKIPPED"):
                acting = self._acted(session)[0]
            else:
                acting = self.stage_view(session).acting
        except Exception:  # noqa: BLE001 - a message must go out whatever the stage record says
            acting = "shadow"
        return messages.PREFIX_PAPER if acting == "paper" else messages.PREFIX

    @property
    def mirror(self):
        """The Alpaca paper mirror: the recording one in a dry run or a replay (it never sends), the live one
        otherwise."""
        if self._mirror is None:
            if self.dry_run:
                self._mirror = mirror_mod.RecordingMirror(self.paths.paper_db, self.cfg, kill_file=self.paths.kill_file,
                                                          alert=self.alert)
            else:
                self._mirror = mirror_mod.Mirror(self.paths.paper_db, self.cfg, self._adapter_factory(),
                                                 kill_file=self.paths.kill_file, alert=self.alert)
        return self._mirror

    def _adapter_factory(self):
        """The mirror's adapter factory: the one given, else (on the live bot only) the paper keys through
        AlpacaPaper's guards, else none. Never in a dry run."""
        if self.dry_run:
            return None
        if self.mirror_adapter_factory is not None:
            return self.mirror_adapter_factory
        if _same_path(self.paths.root, BotPaths.live().root):
            return lambda: mirror_mod.adapter_from_env(env_file=lab_config.ROOT / ".env")
        return None

    def _kill_on(self) -> bool:
        return self.paths.kill_file is not None and Path(self.paths.kill_file).exists()

    @staticmethod
    def _stage_record(view) -> dict:
        """What a DECIDE record gains: the paper stage it acted in, or the stage problems it acted in shadow for."""
        if view.problems:
            return {"stage": "shadow", "stage_problems": list(view.problems)}
        if view.acting == "paper":
            return {"stage": "paper", "epoch": view.epoch}
        return {}

    @staticmethod
    def _stage_why(view) -> list[str]:
        return ["stage record problem: " + "; ".join(view.problems)] if view.problems else []

    def _decide_stage(self, T) -> stage_mod.StageView:
        """The stage a DECIDE of T acts in. A kill switch at the start of a paper decision ends the paper stage from
        T (3.6): T then acts in shadow."""
        view = self.stage_view(T)
        if view.stage == "paper" and self._kill_on():
            self._auto_return("kill_switch", T, T)
            view = self.stage_view(T)
        return view

    def _stage_problem(self, T, view) -> None:
        """A stage record with a hand edit: one alert and one incident for the session (it acted in shadow)."""
        if not view.problems:
            return
        problems = "; ".join(view.problems)
        self.alert(T, "stage:problem", "ERROR", f"the stage record has a problem on {_day(T)}",
                   f"{problems}. The bot acts in shadow (no orders) until this is fixed, and {_day(T)} does not count "
                   "as clean. The stage is set only by qlab stockbot promote-to-paper --owner-yes and back-to-shadow "
                   "--owner-yes; config/stockbot.yaml must say stage: shadow.")
        self.ledger.incident(T, "stage:problem", "the stage record has a problem", {"problems": list(view.problems)})

    def _first_undecided(self, T) -> pd.Timestamp:
        """The first session after T with no DECIDE record: where an automatic return to shadow takes effect."""
        s = pd.Timestamp(cal.next_session(pd.Timestamp(T))).normalize()
        while self.ledger.phase(s, "DECIDE") is not None:
            s = pd.Timestamp(cal.next_session(s)).normalize()
        return s

    def _last_booked(self) -> str | None:
        """The last session with all five phases final (DONE or SKIPPED)."""
        done = [s for s, ph in self.ledger.final_phases().items() if set(clock.PHASES) <= ph]
        return max(done) if done else None

    def _opening_book(self, L) -> dict:
        """rule id -> {"equity", "positions", "tickers"}: the shadow rule book as it stands, at the mark of session L
        (capital x capital_fraction with no mark yet)."""
        out = {}
        for r in self.cfg.rules:
            m = self.ledger.mark(L, r.id, "rule") if L else None
            pos = {k: {"weight": float(v["weight"]), "shares": float(v["shares"]), "entry_session": v["entry_session"],
                       "entry_price": v["entry_price"]} for k, v in self.ledger.positions(r.id, "rule").items()}
            out[r.id] = {"equity": float(m["equity"]) if m else self.start_equity(r), "positions": pos,
                         "tickers": {k: self.ticker(k) for k in pos}}
        return out

    def _take_over(self, epoch: int, E, L, cause: str, books: dict) -> None:
        """Open paper stage `epoch` in var/stockbot/paper.db from the shadow book (SPEC 3.4)."""
        mark_session = L if L else _day(cal.previous_session(pd.Timestamp(E)))
        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db)) as book:
            book.open_epoch(epoch, first_session=_day(E), opened_from=L, cause=cause, mark_session=mark_session,
                            books=books)

    def _end_epoch(self, epoch, E, cause: str) -> None:
        if epoch is None or not self.paths.paper_db.exists():
            return
        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db)) as book:
            book.end_epoch(epoch, ended_from=_day(E), cause=cause)

    def _mirror_holdings(self, epoch) -> dict:
        try:
            return self.mirror.holdings(epoch)
        except Exception:  # noqa: BLE001 - a message about the stage must go out whatever the mirror's file says
            return {}

    def _record_stage(self, *, to_stage, E, cause, owner_yes=0, owner_words="", detail=None) -> dict:
        return stage_mod.record(self.ledger, to_stage=to_stage, effective_session=E, cause=cause, owner_yes=owner_yes,
                                owner_words=owner_words, last_booked_session=self._last_booked(), detail=detail)

    def promote_to_paper(self, owner_words: str, now=None) -> dict:
        """Move to stage paper on the owner's yes (SPEC 3.4): every check of promotion_check, then one stage event
        that takes effect at the next decision, and the paper book opened from the shadow book as it stands."""
        ok, text = promotion_check(self, True, now)
        if not ok:
            raise PromotionRefused(text)
        if not str(owner_words or "").strip():
            raise PromotionRefused("refused: quote the owner's words with --owner-words")
        now = clock.as_ny(now)
        E = stage_mod.effective_session(self.ledger, now, before_runup=True)
        L = self._last_booked()
        books = self._opening_book(L)
        opening = {rid: b["equity"] for rid, b in books.items()}
        positions = {rid: len(b["positions"]) for rid, b in books.items()}
        ev = self._record_stage(to_stage="paper", E=E, cause="owner", owner_yes=1, owner_words=owner_words,
                                detail={"opening_equity": opening, "positions": positions, "now": now.isoformat()})
        try:
            self._take_over(ev["id"], E, L, "owner", books)
        except BaseException:
            self._record_stage(to_stage="shadow", E=E, cause="promotion_incomplete",
                               detail={"promotion": ev["id"], "now": now.isoformat()})
            raise
        _paper_line("paper: promoted on the owner's yes, stage event %s, effective %s", ev["id"], _day(E))
        self.post(E, "STAGE", f"event:{ev['id']}", messages.stage_change(
            "promoted", rule_ids=[r.id for r in self.cfg.rules], effective=_day(E), words=owner_words,
            counts={k: ev[k] for k in ("clean_in_a_row", "clean", "sessions")},
            opening={"positions": positions, "equity": opening, "session": L}, rules=self.cfg.rules))
        return {"event": ev["id"], "epoch": ev["id"], "effective_session": _day(E), "last_booked_session": L,
                "opening_equity": opening, "positions": positions}

    def back_to_shadow(self, owner_words: str | None = None, now=None) -> dict:
        """Back to shadow on the owner's word (SPEC 3.5), from the next decision that has not run. No other check:
        stopping must be easy. The mirror sells nothing on its own."""
        now = clock.as_ny(now)
        E = stage_mod.effective_session(self.ledger, now, before_runup=False)
        view = stage_mod.stage_at(self.ledger, self.cfg, E)
        if view.stage != "paper":
            return {"already": "shadow"}
        ev = self._record_stage(to_stage="shadow", E=E, cause="owner", owner_yes=1, owner_words=owner_words or "",
                                detail={"ended_epoch": view.epoch, "now": now.isoformat()})
        self._end_epoch(view.epoch, E, "owner")
        _paper_line("paper: back to shadow on the owner's word, stage event %s, effective %s", ev["id"], _day(E))
        self.post(E, "STAGE", f"event:{ev['id']}", messages.stage_change(
            "owner", rule_ids=[r.id for r in self.cfg.rules], effective=_day(E), words=owner_words,
            mirror_holdings=self._mirror_holdings(view.epoch), rules=self.cfg.rules))
        return {"event": ev["id"], "effective_session": _day(E), "ended_epoch": view.epoch}

    def _auto_return(self, cause: str, E, T, *, reason: str | None = None, differences=None) -> dict | None:
        """An automatic return to shadow (SPEC 3.6: the kill switch, a parity error, paper orders that could not be
        recorded), from session E. Only when the stage at E is still paper; never the other way."""
        view = stage_mod.stage_at(self.ledger, self.cfg, E)
        if view.stage != "paper":
            return None
        detail = {"session": _day(T), "ended_epoch": view.epoch}
        if reason:
            detail["reason"] = reason
        if differences:
            detail["differences"] = list(differences)[:20]
        ev = self._record_stage(to_stage="shadow", E=E, cause=cause, detail=detail)
        self._end_epoch(view.epoch, E, cause)
        _paper_line("paper: back to shadow from %s (%s), stage event %s", _day(E), cause, ev["id"])
        self.post(E, "STAGE", f"event:{ev['id']}", messages.stage_change(
            cause, rule_ids=[r.id for r in self.cfg.rules], effective=_day(E), differences=differences,
            mirror_holdings=self._mirror_holdings(view.epoch), rules=self.cfg.rules, session=_day(T), reason=reason,
            path=str(self.paths.kill_file) if self.paths.kill_file is not None else None))
        return ev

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
            short = title.replace(messages.PREFIX_PAPER + ": ", "").replace(messages.PREFIX + ": ", "")
            body.append(f"- {day}: {short}" + (f" [{severity}]" if severity != "INFO" else ""))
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
                                                               self.cfg.rules, prefix=self._prefix(T)))
        sold = [t for v in report.values() for t, _ in v.get("rule", [])]
        if sold and self._acted(prev)[0] == "paper":
            # SPEC 4.5: this build places closing-auction orders only; the paper book books nothing for it, and the
            # self-check of a paper session finds the shadow fill without a paper order
            self.alert(T, "paper:open_sale", "ERROR", f"an opening sale in stage paper on {_day(T)}",
                       f"{', '.join(sold)}. D09 never sells at the open and this build places closing-auction orders "
                       "only; the paper book did not book it and the self-check will report it.")
            self.ledger.incident(T, "paper:open_sale", "an opening sale in stage paper", {"tickers": sold})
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
    def _carry(self, T, phase: str, status: str, detail: dict, session_why: list[str] | None = None,
               view=None) -> None:
        """No trades at this close: every book keeps what it holds through today's bars. With `session_why`, the
        session is recorded as not clean in the same transaction. A DECIDE record notes the stage it acted in (a
        paper stage carries its holdings too: no orders)."""
        prev = cal.previous_session(T)
        if phase == "DECIDE":
            view = view if view is not None else self._decide_stage(T)
            detail = {**detail, **self._stage_record(view)}
            if view.problems:
                session_why = list(session_why or []) + self._stage_why(view)
        with self.ledger.tx() as con:
            for r, book in self.books():
                entries = self.ledger.entries(self._carry_source(T), r.id, book)
                carry = {k: (nxt, nxt, pair, entries.get(k)) for k, (night, nxt, pair)
                         in self.previous_targets(T, r.id, book).items() if nxt > 0}
                self.ledger.put_targets(con, T, r.id, book, carry)
            self.ledger.set_phase(T, phase, status, detail, con=con)
            if session_why is not None:
                self.ledger.set_session(T, False, session_why, con=con)
        if view is not None:
            self._stage_problem(T, view)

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
        view = self._decide_stage(T)                    # the stage it acts in (SPEC 3.3); the decision is the same
        reasons = list(self.provider.problems(self, T))
        for r in self.cfg.rules:
            if self.fingerprint_state(r) == "CHANGED":
                reasons.append(f"the code of {r.id}'s rule changed since it was sealed (its fingerprint no longer "
                               "matches config/stockbot.yaml)")
        try:
            panel, report = self.provider.decision_panel(self, T, now)
        except Exception as exc:  # noqa: BLE001 - Alpaca errors after its retries: fail closed for the session
            why = f"today's panel could not be built ({type(exc).__name__}: {str(exc)[:200]})"
            self._carry(T, "DECIDE", "DONE", {"fail_closed": why}, session_why=["failed closed: " + why], view=view)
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
        paper_inputs = {}                                 # what a paper stage's orders are made of (read only)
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
                               "due out at an earlier decision that failed closed; sold at this one"
                               if self._failed_closed_since(entry, T) else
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
                paper_inputs[r.id] = (list(decisions), dict(prevt), dict(targets))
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
            why += self._stage_why(view)
            self.ledger.set_phase(T, "DECIDE", "DONE", {"fail_closed": fail_closed, "suspended": bool(suspended),
                                                         "open_from_first_bar": sorted(fallback),
                                                         "finished": str(finished),
                                                         **{k: v for k, v in out.items()},
                                                         **self._stage_record(view)}, con=con)
            self.ledger.set_session(T, not why, why, con=con)
        self._stage_problem(T, view)
        mirror_lines = {}
        if view.acting == "paper":                        # after the commit: the decision never waits on the paper book
            mirror_lines = self._paper_decide(T, now, view, panel, d, paper_inputs, fail_closed, bool(suspended),
                                              finished)
        for r, buys, sells, held_after in pending:
            if view.acting == "paper":
                message = messages.decide_paper(_day(T), r, sorted(buys), sorted(sells), held_after, no_entries,
                                                self.cfg.rules, mirror_lines.get(r.id))
            else:
                message = messages.decide(_day(T), r, sorted(buys), sorted(sells), held_after, no_entries,
                                          self.cfg.rules)
            self.post(T, "DECIDE", r.id, message)
        if fail_closed:
            self.alert(T, "fail_closed:data", "WARNING", f"no new entries on {_day(T)}", fail_closed + ".")
        return {"status": "DONE", "fail_closed": fail_closed, **out}

    def _paper_decide(self, T, now, view, panel, d: int, inputs: dict, fail_closed, suspended: bool,
                      finished) -> dict:
        """SPEC 4.3: the decision just committed becomes paper orders, in a paper.db transaction of its own (the
        decision is never rolled back for the paper book's sake), after the pre-order checks; then the Alpaca paper
        mirror. Orders that could not all be recorded end the paper stage from the next session (paper_failure) and
        send nothing anywhere. Returns rule id -> the mirror's lines for the decision's message."""
        day = _day(T)
        epoch = view.epoch
        col = {k: j for j, k in enumerate(panel.keys)}
        recorded, failed, equity_prev = None, None, {}
        book = None
        try:
            book = paper_mod.PaperBook(self.paths.paper_db)
            orders, checks = [], {}
            for r in self.cfg.rules:
                decisions, prevt, targets = inputs[r.id]
                trades = []
                for k, action, w, reason in decisions:
                    if action not in ("buy", "sell"):
                        continue
                    traded = float(w) if action == "buy" else float(prevt[k][0])
                    trades.append({"key": k, "ticker": self.ticker(k), "side": action, "traded_weight": traded,
                                   "ref_price": _ref_price(panel, d, col.get(k)), "reason": reason})
                m = book.last_mark(epoch, r.id, before=day)
                equity_prev[r.id] = float(m["equity"]) if m else self.equity_before(r, "rule", T)
                mine = paper_mod.trade_orders(r.id, day, trades, equity_prev[r.id])
                tradable = {}
                for o in mine:
                    if o.side.value == "buy":
                        j = col.get(o.symbol)
                        ref = float(o.ref_price)
                        tradable[o.symbol] = bool(j is not None and panel.U[d, j] == 1 and panel.O[d, j] > 0
                                                  and np.isfinite(ref) and ref > 0)
                checks.update(paper_mod.pre_order_checks(
                    mine, is_session=cal.is_session(T), paper_mode=lab_config.EXECUTION_MODE == "paper",
                    acting_paper=view.acting == "paper", epoch_open=book.epoch_open(epoch, day),
                    fail_closed=fail_closed, suspended=suspended, kill_switch=self._kill_on(),
                    finished_in_window=pd.Timestamp(finished) <= clock.times(T)["DECIDE_LAST"],
                    targets_sum=sum(float(v[0]) for v in targets.values()), tradable=tradable))
                orders += mine
            recorded = book.record_orders(epoch, day, orders, checks)
            rejected = [o for o in recorded if o.state == OrderState.REJECTED]
            if rejected:
                failed = "; ".join(f"{getattr(o, 'ticker', o.symbol)} ({o.side.value}) {o.reason}" for o in rejected)
        except Exception as exc:  # noqa: BLE001 - the decision stands; the paper stage ends instead
            log.exception("paper: recording the orders of %s failed", day)
            failed = f"recording them raised {type(exc).__name__}: {str(exc)[:200]}"
            recorded = None
        if failed:
            if book is not None:
                with contextlib.suppress(Exception):
                    book.event("ORDERS_FAILED", epoch=epoch, session=day, detail={"reason": failed})
            E = self._first_undecided(T)
            self.alert(T, "paper:orders", "ERROR", f"paper orders not placed on {day}",
                       f"{failed}. Nothing was sent to Alpaca. The decision itself stands in the shadow book; the paper "
                       f"stage ends from {_day(E)}.")
            self.ledger.incident(T, "paper:orders", "the paper orders could not all be recorded", {"reason": failed})
            self._auto_return("paper_failure", E, T, reason=failed)
        else:
            _paper_line("paper: %d orders recorded for %s (paper stage %s)", len(recorded), day, epoch)
        if book is not None:
            with contextlib.suppress(Exception):
                book.close()
        lines = {}
        for r in self.cfg.rules:
            mine = None if failed else [o for o in recorded if o.bot_id == r.id]
            try:
                split = self._mirror_splits(panel, d, col, epoch, r.id, mine)
                report = self.mirror.send_for_decision(day, epoch, mine, equity_prev=equity_prev.get(
                    r.id, self.equity_before(r, "rule", T)), split_factor=split, now_fn=lambda: self.time_now(now),
                    catching_up=self.catching_up)
            except Exception as exc:  # noqa: BLE001 - a mirror problem is a warning, never the book's
                log.exception("mirror: the send step of %s failed", day)
                why = f"the mirror raised {type(exc).__name__}: {str(exc)[:160]}"
                self.alert(T, "mirror:send", "WARNING", f"Alpaca paper mirror: send on {day}",
                           f"{why}. The lab's own paper book is not affected; the session still counts as clean if "
                           "nothing else went wrong.")
                report = {"status": "stopped", "why": why}
            lines[r.id] = messages.mirror_decide_lines(report)
        return lines

    def _mirror_splits(self, panel, d: int, col: dict, epoch, rule_id: str, orders) -> dict:
        """key -> the split factor since the mirror's first buy of it (only for its sales, and only when it holds
        anything)."""
        if not orders or not any(o.side.value == "sell" for o in orders):
            return {}
        first = self.mirror.first_buys(epoch, rule_id)
        return {o.symbol: _split_since(panel, d, col[o.symbol], first[o.symbol]) for o in orders
                if o.side.value == "sell" and o.symbol in first and o.symbol in col}

    def _missed_since(self, entry, T) -> bool:
        """Whether a decision after the entry session and before T was skipped (no run inside its window)."""
        after = cal.next_session(pd.Timestamp(entry))
        prev = cal.previous_session(pd.Timestamp(T))
        if after > prev:
            return False
        return any(st == "SKIPPED" for st, _ in self.ledger.decide_statuses(after, prev).values())

    def _failed_closed_since(self, entry, T) -> bool:
        """Whether a decision after the entry session and before T failed closed before any rule ran: its panel could
        not be built, so it decided nothing and carried every book (`_carry`). Read as the nightly self-check reads
        it: a DONE record that holds no rule's results (bank B037)."""
        after = cal.next_session(pd.Timestamp(entry))
        prev = cal.previous_session(pd.Timestamp(T))
        if after > prev:
            return False
        return any(st == "DONE" and det.get("fail_closed") and
                   not any(isinstance(det.get(r.id), dict) for r in self.cfg.rules)
                   for st, det in self.ledger.decide_statuses(after, prev).values())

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
        paper_in = {}                                   # what the paper book is booked with (SPEC 4.6), per rule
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
                        paper_in[r.id] = {"closes": {}, "on_panel": [], "equity": eq, "ret": 0.0, "cash_accrual": c,
                                          "cost_frac": 0.0}
                    else:
                        x.update({"control_pnl": eq0 * c, "control_ret": c, "control_equity": eq})
                self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"held": 0, "cash": cash}, con=con)
            self._post_close(T, summary, paper_in)
            self._post_portfolio(T)
            for r in self.cfg.rules:
                self.apply_stop_rules(r, T)
            return {"status": "DONE", "held": 0}
        panel = self.provider.close_panel(self, T, keys, now)
        if pd.Timestamp(T) not in panel.days:
            return {"status": "RETRY", "why": "today is not on the close panel"}
        d = int(panel.days.get_loc(pd.Timestamp(T)))
        col = {k: j for j, k in enumerate(panel.keys)}
        closes = {k: (float(panel.C[d, j]) if panel.C[d, j] > 0 else float("nan")) for k, j in col.items()}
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
                                (self.ticker(k), old["entry_session"], old["entry_price"], price,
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
                    paper_in[r.id] = {"closes": closes, "on_panel": list(panel.keys), "equity": eq, "ret": ret,
                                      "cash_accrual": c, "cost_frac": cost}
                else:
                    x.update({"control_pnl": pnl, "control_ret": ret + c, "control_equity": eq})
            self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"rules": len(self.cfg.rules), "cash": cash}, con=con)
        self._post_close(T, summary, paper_in)
        self._post_portfolio(T, panel, d, col, closed)
        for r in self.cfg.rules:
            self.apply_stop_rules(r, T)
        return {"status": "DONE", **{k: {"ret": v["ret"]} for k, v in summary.items()}}

    def _post_close(self, T, summary: dict, paper_in: dict) -> None:
        """The close message, after the shadow book committed. In stage paper the paper book fills first (SPEC 4.6),
        then the mirror reads its fills, then the paper close message goes out."""
        acted, epoch = self._acted(T)
        if acted != "paper":
            self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), summary, self.cfg.rules))
            return
        day = _day(T)
        results, errors = {}, {}
        for r in self.cfg.rules:
            try:
                results[r.id] = self._book_paper_close(T, epoch, r, paper_in[r.id])
            except Exception as exc:  # noqa: BLE001 - the shadow book is booked; the self-check tries again
                errors[r.id] = f"{type(exc).__name__}: {str(exc)[:200]}"
                log.warning("paper: the paper book of %s could not be updated: %s", day, errors[r.id])
                self.alert(T, "paper:close_book", "WARNING", f"the paper book of {day} could not be updated",
                           f"{errors[r.id]}. The shadow book is booked as usual; the paper book is tried again at the "
                           "self-check.")
        for rid, res in results.items():
            _paper_line("paper: %s booked at the close of %s: %d filled, %d not filled, equity %.2f", rid, day,
                        len(res["filled"]), len(res["expired"]), res["equity"] or 0.0)
        rows = self._mirror_sync(T, epoch, at_check=False)
        per_rule = {rid: {**x, "expired": (results.get(rid) or {}).get("expired", []), "paper_error": errors.get(rid)}
                    for rid, x in summary.items()}
        self.post(T, "CLOSE_BOOK", "close", messages.close_book_paper(day, per_rule, self.cfg.rules,
                                                                      messages.mirror_close_lines(rows)))

    def _book_paper_close(self, T, epoch, r, inputs: dict) -> dict:
        """PaperBook.book_close for one rule, with the shadow computation's values and each order's cost rate."""
        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db)) as book:
            keys = [o["symbol"] for o in book.orders(epoch=epoch, session=T, bot_id=r.id)
                    if o["state"] == OrderState.ACCEPTED.value]
            rates = {k: self._rate(k, T, inputs["closes"].get(k, float("nan"))) for k in keys}
            return book.book_close(epoch, T, bot_id=r.id, closes=inputs["closes"], on_panel=inputs["on_panel"],
                                   equity=inputs["equity"], ret=inputs["ret"], cash_accrual=inputs["cash_accrual"],
                                   cost_frac=inputs["cost_frac"], rates=rates)

    def _mirror_sync(self, T, epoch, at_check: bool) -> list[dict]:
        """The mirror's read of its fills (SPEC 5.6): the session's mirror rows afterwards."""
        try:
            official, model = {}, {}
            if self.paths.paper_db.exists():
                with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
                    for o in book.orders(epoch=epoch, session=T):
                        if o["state"] == OrderState.FILLED.value:
                            official[o["client_order_id"]] = o["raw_price"]
                            model[o["client_order_id"]] = float(o["cost_rate"]) * 1e4
            return self.mirror.sync(_day(T), epoch, official=official, model_bps=model, at_check=at_check).get("rows") \
                or []
        except Exception as exc:  # noqa: BLE001 - a mirror problem is a warning, never the book's
            log.exception("mirror: reading the fills of %s failed", _day(T))
            self.alert(T, "mirror:fills", "WARNING", f"Alpaca paper mirror: fills on {_day(T)}",
                       f"reading them raised {type(exc).__name__}: {str(exc)[:160]}. The lab's own paper book is not "
                       "affected; the session still counts as clean if nothing else went wrong.")
            return []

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
                                         self._fund_account(T), self.cfg.rules, prefix=self._prefix(T))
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
                paid = p["entry_price"]                  # None: it had no official close the day it was bought (B035)
                change, split = None, False
                if close is not None and p["entry_session"] != today and paid:
                    f = _split_since(panel, d, j, p["entry_session"])
                    change, split = close * f / paid - 1.0, f != 1.0
                held.append((self.ticker(k), p["entry_session"], paid, close, change, split))
            sold = [(t, entry, paid, at, at * f / paid - 1.0 if paid else None, f != 1.0)
                    for t, entry, paid, at, f in closed.get((r.id, book), [])]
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
        if res.get("unpriced") and self.universe_keys(cal.next_session(T)):    # the list is made, whatever failed after it
            names = ", ".join(res["unpriced"])
            self.alert(T, "unpriced", "WARNING", f"the list of {cal.next_session(T):%Y-%m} was made without {names}",
                       f"Alpaca sent no daily price for {names}, and a member of the S&P 500 without prices cannot be "
                       "ranked. This bot goes on without it. The stack bot does too, unless the requests themselves "
                       "failed: then it has no list for the month, and its line says so. Before the next month-end, "
                       "check the ticker in data/reference/sp500/live_changes.csv.")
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
            closed = json.loads((self.ledger.phase(T, "DECIDE") or {}).get("detail") or "{}").get("fail_closed")
            self.alert(T, "check:mismatch", "WARNING", f"self-check: the decision of {_day(T)} differed from a replay",
                       "; ".join(result["differences"])[:600] +
                       (f". The decision had failed closed ({closed}) and the replay read the same data, so that is the "
                        "likely cause and not a bug" if closed else
                        ". The data the decision read were not revised afterwards (or were not kept), so this may be a "
                        "bug") + ". Recorded for the improvement bank (`qlab bank incidents`); the session does not "
                       "count as clean.")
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
        acted, epoch = self._acted(T)
        paper_detail = mirror_detail = None
        if acted == "paper":                            # SPEC 4.7: the paper booking, parity, then the mirror
            paper_detail = self._paper_check(T, epoch, now)
            mirror_detail = self._mirror_check(T, epoch)
        weekly = None
        if self._week_ends(T):
            weekly = {}
            for r in self.cfg.rules:
                try:
                    weekly[r.id] = self.live_twins(r, T)
                except Exception as exc:  # noqa: BLE001
                    weekly[r.id] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}
                    log.exception("live twins of %s failed", r.id)
            paper_week = self._paper_week(T, epoch, paper_detail) if acted == "paper" else None
            self.post(T, "CHECK", "week", messages.weekly(_day(T), self._week_summary(T, weekly, not result["differences"]),
                                                          self.cfg.rules, prefix=self._prefix(T), paper=paper_week))
        detail = {**result, **extra, "weekly": weekly}
        if acted == "paper":
            detail.update({"paper": paper_detail, "mirror": mirror_detail})
        self.ledger.set_phase(T, "CHECK", "DONE", detail)
        return {"status": "DONE", "match": not result["differences"], "compared": result["compared"]}

    def _close_keys(self, T) -> set:
        """The keys CLOSE_BOOK builds its close panel for (every book's targets over the engine's window)."""
        keys = set()
        for r, book in self.books():
            for day in cal.sessions(_window_start(T), T):
                keys |= set(self.ledger.targets(day, r.id, book))
            keys |= set(self.previous_targets(_window_start(T), r.id, book))
        return keys

    def _paper_retry(self, T, epoch, r, now) -> None:
        """The paper booking of T, tried once more at CHECK (SPEC 4.7 step 1): a fresh close panel and the stored
        shadow mark's values."""
        m = self.ledger.mark(T, r.id, "rule")
        if m is None:
            raise ValueError(f"the shadow book has no mark for {_day(T)}")
        keys = self._close_keys(T)
        closes, on_panel = {}, []
        if keys:
            panel = self.provider.close_panel(self, T, keys, now)
            d = int(panel.days.get_loc(pd.Timestamp(T)))
            closes = {k: (float(panel.C[d, j]) if panel.C[d, j] > 0 else float("nan")) for j, k in enumerate(panel.keys)}
            on_panel = list(panel.keys)
        self._book_paper_close(T, epoch, r, {"closes": closes, "on_panel": on_panel, "equity": float(m["equity"]),
                                             "ret": float(m["ret"]), "cash_accrual": float(m.get("cash") or 0.0),
                                             "cost_frac": float(m["cost"])})

    def _paper_check(self, T, epoch, now) -> dict:
        """SPEC 4.7: the paper booking's retry, then the parity of the paper book with the shadow book, to the cent.
        A difference makes the session not clean and ends the paper stage."""
        day = _day(T)
        differences = []
        for r in self.cfg.rules:
            try:
                with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as ro:
                    marked = ro.mark(epoch, T, r.id, opening=0) is not None
                if not marked:
                    try:
                        self._paper_retry(T, epoch, r, now)
                        _paper_line("paper: the paper book of %s was booked at the self-check", day)
                    except Exception as exc:  # noqa: BLE001 - a second failure is a parity error
                        why = f"the paper book of {day} could not be written: {type(exc).__name__}: {str(exc)[:200]}"
                        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db)) as book:
                            differences += paper_mod.parity_failed(book, bot_id=r.id, epoch=epoch, session=T,
                                                                   why=why)["differences"]
                        continue
                with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db)) as book:
                    res = paper_mod.parity(book, self.ledger, bot_id=r.id, epoch=epoch, session=T, ticker=self.ticker)
                differences += res["differences"]
            except Exception as exc:  # noqa: BLE001 - a check that cannot run is itself a difference
                differences.append(f"the parity check of {day} could not run: {type(exc).__name__}: {str(exc)[:200]}")
        ok = not differences
        _paper_line("paper: parity of %s: %s", day, "matched" if ok else f"{len(differences)} difference(s)")
        if not ok:
            self._not_clean(T, "the paper book differed from the shadow book: " + "; ".join(differences[:3]))
            E = self._first_undecided(T)
            self.alert(T, "paper:parity", "ERROR", f"the paper book differed from the shadow book on {day}",
                       "; ".join(differences[:5]) + f". {day} does not count as clean; the paper stage ends from "
                       f"{_day(E)}.")
            self.ledger.incident(T, "paper:parity", "the paper book differed from the shadow book",
                                 {"differences": differences})
            self._auto_return("parity_error", E, T, differences=differences)
        return {"epoch": epoch, "parity_ok": ok, "differences": differences[:20]}

    def _mirror_check(self, T, epoch) -> dict:
        """SPEC 5.6 to 5.8 at CHECK: the mirror's second read of its fills, the reconciliation, and its health."""
        day = _day(T)
        rows = self._mirror_sync(T, epoch, at_check=True)
        try:
            shares, tickers, sold_on = {}, {}, {}
            with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
                for r in self.cfg.rules:
                    for k, p in book.positions_eod(epoch, T, r.id).items():
                        shares[k] = shares.get(k, 0.0) + float(p["shares"])
                for o in book.orders(epoch=epoch):
                    tickers[o["symbol"]] = o["ticker"]
                for f in book.fills(epoch=epoch):
                    if f["side"] == "sell":
                        sold_on[f["symbol"]] = max(sold_on.get(f["symbol"], ""), f["session"])
            self.mirror.reconcile(day, epoch, book_shares=shares, tickers=tickers, sold_on=sold_on)
        except Exception as exc:  # noqa: BLE001 - a mirror problem is a warning, never the book's
            log.exception("mirror: the reconciliation of %s failed", day)
            self.alert(T, "mirror:recon", "WARNING", f"Alpaca paper mirror: recon on {day}",
                       f"it raised {type(exc).__name__}: {str(exc)[:160]}. The lab's own paper book is not affected; "
                       "the session still counts as clean if nothing else went wrong.")
        health = {}
        with contextlib.suppress(Exception):
            with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
                health = {h["check_name"]: bool(h["ok"]) for h in
                          book._rows("SELECT * FROM mirror_health WHERE session=?", (day,))}
                rows = [dict(x) for x in book._rows("SELECT * FROM mirror_orders WHERE session=? AND epoch=?",
                                                    (day, int(epoch)))]
        sent = [x for x in rows if x["status"] != "not_sent"]
        filled = lambda x: float(x["filled_qty"] or 0.0)  # noqa: E731
        return {"health": health, "sent": len(sent),
                "filled_full": sum(1 for x in sent if x["qty"] and filled(x) >= float(x["qty"])),
                "partial": sum(1 for x in sent if 0 < filled(x) < float(x["qty"] or 0)),
                "unfilled": sum(1 for x in sent if filled(x) <= 0),
                "not_sent": sum(1 for x in rows if x["status"] == "not_sent")}

    def _paper_week(self, T, epoch, today: dict | None) -> dict:
        """The week in stage paper, for the weekly summary: its orders and parity checks, and the mirror's week."""
        week = [s for s in cal.sessions(pd.Timestamp(T) - pd.Timedelta(days=7), pd.Timestamp(T))
                if s.isocalendar()[:2] == pd.Timestamp(T).isocalendar()[:2]]
        days = [_day(s) for s in week]
        out = {"since": None, "placed": 0, "filled": 0, "not_filled": 0, "sessions": 0, "matched": 0, "mirror": None}
        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
            e = book.epoch(epoch)
            out["since"] = e["first_session"] if e else None
            orders = [o for o in book.orders(epoch=epoch) if o["session"] in days]
            out["placed"] = len(orders)
            out["filled"] = sum(1 for o in orders if o["state"] == OrderState.FILLED.value)
            out["not_filled"] = out["placed"] - out["filled"]
            for day in days:
                if day == _day(T):
                    ok = (today or {}).get("parity_ok")
                else:
                    if self._acted(day)[0] != "paper":
                        continue
                    ph = self.ledger.phase(day, "CHECK")
                    ok = (json.loads(ph["detail"] or "{}").get("paper") or {}).get("parity_ok") if ph else None
                if ok is None:
                    continue
                out["sessions"] += 1
                out["matched"] += int(bool(ok))
            if self.cfg.mirror_enabled:
                rows = [r for r in book._rows("SELECT * FROM mirror_orders WHERE epoch=?", (int(epoch),))
                        if r["session"] in days]
                sent = [r for r in rows if r["status"] != "not_sent"]
                got = lambda r: float(r["filled_qty"] or 0.0)  # noqa: E731
                slips = [float(r["slippage_bps"]) for r in sent if got(r) > 0 and r["slippage_bps"] is not None]
                models = [float(r["model_bps"]) for r in sent if got(r) > 0 and r["model_bps"] is not None]
                health = book._rows("SELECT * FROM mirror_health WHERE session IN (%s)" % ",".join("?" * len(days)),
                                    days) if days else []
                warned = {h["session"] for h in health if not h["ok"]}
                out["mirror"] = {"sent": len(sent),
                                 "filled_full": sum(1 for r in sent if r["qty"] and got(r) >= float(r["qty"])),
                                 "partial": sum(1 for r in sent if 0 < got(r) < float(r["qty"] or 0)),
                                 "unfilled": sum(1 for r in sent if got(r) <= 0),
                                 "not_sent": sum(1 for r in rows if r["status"] == "not_sent"),
                                 "median_bps": float(np.median(slips)) if slips else None,
                                 "model_bps": float(np.median(models)) if models else 0.0,
                                 "warned": len(warned), "sessions": len({h["session"] for h in health})}
        return out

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
        view = self.stage_view()
        return {"stage": view.acting, "capital": self.cfg.capital,
                "rules": [{"id": r.id, "title": r.title, "strategy": r.strategy, "capital_fraction": r.capital_fraction,
                           "proven": r.proven, "failed_conditions": list(r.failed_conditions),
                           "fingerprint": fingerprints[r.id]} for r in self.cfg.rules],
                "books": rows, "phases": self.ledger.phases(12), "alerts": self.ledger.alerts(10),
                "clean": self.ledger.clean_counts(), "suspended": self.ledger.get_flag("suspended"),
                "checks": checks[:5], "stops": stops,
                "live_twins": {r.id: self.ledger.get_flag(f"live_twins:{r.id}") for r in self.cfg.rules},
                "incidents": len(self.ledger.incidents()),
                "stage_view": {"stage": view.stage, "acting": view.acting, "epoch": view.epoch, "event": view.event,
                               "problems": list(view.problems), "events": stage_mod.events(self.ledger)},
                "paper": self._paper_status(view), "mirror": self._mirror_status(view)}

    def _paper_status(self, view) -> dict:
        """The paper book for `status`: each paper stage's sessions, orders and parity checks, and the current one's
        equity and holdings. A paper book that cannot be read is one status line (its error's type), never a failure
        of `status`, which the weekly critic reads too."""
        if not self.paths.paper_db.exists():
            return {"epochs": [], "current": None}
        try:
            return self._read_paper_status(view)
        except Exception as exc:  # noqa: BLE001 - a corrupt or unreadable paper.db must not take status down
            log.warning("status: the paper book could not be read (%s)", type(exc).__name__)
            return {"epochs": [], "current": None, "error": type(exc).__name__}

    def _read_paper_status(self, view) -> dict:
        out = {"epochs": [], "current": None}
        with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
            for e in book.epochs():
                n = e["epoch"]
                checks = {}
                for ev in book.events(epoch=n, kind="PARITY"):
                    checks[(ev["session"], ev["bot_id"])] = ev["detail"]
                per_session = {}
                for (session, _bot), det in sorted(checks.items()):
                    per_session.setdefault(session, []).append(det)
                differed = [(s, d["differences"][0] if d.get("differences") else "")
                            for s, dets in sorted(per_session.items()) for d in dets if not d.get("ok")]
                sessions = sorted({m["session"] for r in self.cfg.rules for m in book.marks(n, r.id) if not m["opening"]})
                orders = book.orders(epoch=n)
                info = {**e, "orders": len(orders), "sessions": sessions, "checked": len(per_session),
                        "matched": sum(1 for dets in per_session.values() if all(d.get("ok") for d in dets)),
                        "differed": differed[0] if differed else None, "mirror_holds": self._mirror_holdings(n)}
                out["epochs"].append(info)
                if view.acting == "paper" and view.epoch == n:
                    books = []
                    for r in self.cfg.rules:
                        m = book.last_mark(n, r.id)
                        latest = max([o["session"] for o in orders if o["bot_id"] == r.id] + ([m["session"]] if m else []),
                                     default=None)
                        mine = [o for o in orders if o["bot_id"] == r.id and o["session"] == latest]
                        books.append({"rule": r.id, "equity": m["equity"] if m else None,
                                      "after": m["session"] if m else None, "held": m["held"] if m else 0,
                                      "orders_on": latest, "orders": len(mine),
                                      "filled": sum(1 for o in mine if o["state"] == OrderState.FILLED.value)})
                    out["current"] = {**info, "books": books}
        return out

    def _mirror_status(self, view) -> dict:
        out = {"enabled": bool(self.cfg.mirror_enabled), "acting": view.acting, "holds": {}, "sessions": 0,
               "clean_sessions": 0}
        if view.acting == "paper" and view.epoch is not None:
            out["holds"] = self._mirror_holdings(view.epoch)
        if self.paths.paper_db.exists():
            with contextlib.suppress(Exception):
                with contextlib.closing(paper_mod.PaperBook(self.paths.paper_db, readonly=True)) as book:
                    rows = book._rows("SELECT session, ok FROM mirror_health ORDER BY session")
                    by: dict = {}
                    for h in rows:
                        by[h["session"]] = by.get(h["session"], True) and bool(h["ok"])
                    last = sorted(by)[-10:]
                    out["sessions"], out["clean_sessions"] = len(last), sum(1 for s in last if by[s])
        return out


CAUSE_WORDS = {"owner": "the owner's word", "kill_switch": "the kill switch",
               "parity_error": "the paper book differed from the shadow book",
               "paper_failure": "its paper orders could not be placed",
               "promotion_incomplete": "the promotion could not be completed"}


def _ny_minute(at) -> str:
    try:
        return f"{pd.Timestamp(at).tz_convert(clock.NY):%Y-%m-%d %H:%M}"
    except Exception:  # noqa: BLE001
        return str(at)


def _holdings_text(holds: dict) -> str:
    return ", ".join(f"{t} {q:g}" for t, q in holds.items()) if holds else "nothing"


def format_status(st: dict) -> str:
    sv = st.get("stage_view") or {}
    ev = sv.get("event") or {}
    paper = st.get("paper") or {}
    cur = paper.get("current")
    in_paper = st.get("stage") == "paper"
    if in_paper:
        lines = [f"Stock bot: stage PAPER since {ev.get('effective_session')} (paper stage {sv.get('epoch')}: orders go "
                 f"to the lab's own simulator, var/stockbot/paper.db), capital ${st['capital']:,.2f}"]
    else:
        lines = [f"Stock bot: stage {st['stage'].upper()} (PAPER: no orders), capital ${st['capital']:,.2f}"]
    if sv.get("problems"):
        lines.append(f"STAGE RECORD PROBLEM: {'; '.join(sv['problems'])}. The bot acts in shadow (no orders) and these "
                     "sessions do not count as clean.")
    elif sv:
        if in_paper and ev.get("cause") == "owner":
            lines.append(f"Stage record: verified; promoted on the owner's yes (\"{ev.get('owner_words')}\"), recorded "
                         f"{_ny_minute(ev.get('at'))} New York")
        elif in_paper:
            lines.append(f"Stage record: verified; paper stage seeded for a {ev.get('cause')} (a copy, never the live "
                         f"ledger), recorded {_ny_minute(ev.get('at'))} New York")
        elif ev:
            cause = ev.get("cause")
            lines.append(f"Stage record: verified; shadow since {ev.get('effective_session')} "
                         f"({CAUSE_WORDS.get(cause, cause)})")
        else:
            lines.append("Stage record: verified; shadow since the start (no promotion yet)")
        pending = [e for e in sv.get("events") or [] if e["id"] > (ev.get("id") or 0)]
        if pending:
            nxt = pending[-1]
            lines.append(f"Stage change recorded: {nxt['to_stage']} from the decision of {nxt['effective_session']} "
                         f"(stage event {nxt['id']}, {CAUSE_WORDS.get(nxt['cause'], nxt['cause'])})")
    if not st["rules"]:
        lines.append("No rules configured: the bot is idle.")
    for r in st["rules"]:
        lines.append(f"  rule {r['title']}: {r['strategy']}, {r['capital_fraction']:.0%} of capital; "
                     f"rule code {r['fingerprint']}")
    c = st.get("clean") or {}
    if st["rules"]:
        lines.append(f"Clean sessions: {c.get('clean', 0)} of {c.get('sessions', 0)}, {c.get('clean_in_a_row', 0)} in a row "
                     + (f"(paper stage since {ev.get('effective_session')})" if in_paper else
                        "(ten in a row are needed before paper)"))
    if st.get("suspended"):
        s = st["suspended"]
        lines.append(f"SUSPENDED since {s['session']} ({s['rule']}): {s['why']}. Exits only until the owner restarts it.")
    if in_paper and cur:
        for b in cur.get("books") or []:
            name = "Paper book" if len(cur["books"]) == 1 else f"Paper book of {b['rule']}"
            equity = f"${b['equity']:,.2f}" if b["equity"] is not None else "unknown"
            lines.append(f"{name}: equity {equity} after {b['after']}; {b['held']} position(s); orders on "
                         f"{b['orders_on']}: {b['orders']}, {b['filled']} filled")
        if cur.get("differed"):
            when, what = cur["differed"]
            lines.append(f"Paper book against the shadow book: DIFFERED on {when}: {what}")
        else:
            lines.append(f"Paper book against the shadow book: matched on {cur.get('matched', 0)} of "
                         f"{cur.get('checked', 0)} session(s) checked")
    if paper.get("error"):
        lines.append(f"Paper book: var/stockbot/paper.db could not be read ({paper['error']})")
    m = st.get("mirror")
    if m is not None and st["rules"]:
        if not m.get("enabled"):
            lines.append("Alpaca paper mirror: off")
        elif in_paper:
            lines.append(f"Alpaca paper mirror: on, {mirror_mod.SCALE} times the book in whole shares; it holds what it "
                         f"bought: {_holdings_text(m.get('holds') or {})}; sessions without a mirror warning: "
                         f"{m.get('clean_sessions', 0)} of the last {m.get('sessions', 0)}")
        else:
            lines.append("Alpaca paper mirror: on in config/stockbot.yaml, but the stage is shadow: it sends nothing")
    for e in paper.get("epochs") or []:
        if e.get("ended_from") is None:
            continue
        sessions = e.get("sessions") or []
        first, last = (sessions[0], sessions[-1]) if sessions else (e["first_session"], e["first_session"])
        lines.append(f"Paper stage {e['epoch']}: {first} to {last}, {e['orders']} order(s), the paper book matched the "
                     f"shadow book on {e.get('matched', 0)} of {e.get('checked', 0)} session(s)")
        if e.get("mirror_holds"):
            lines.append(f"The Alpaca paper account still holds what the mirror bought in paper stage {e['epoch']}: "
                         f"{_holdings_text(e['mirror_holds'])}. The bot sends nothing more; the owner can close them in "
                         "Alpaca's dashboard.")
    events = sv.get("events") or []
    if events:
        lines.append("Last stage events:")
        for e in events[-3:]:
            words = f', "{e["owner_words"]}"' if e.get("owner_words") else ""
            lines.append(f"  event {e['id']}: {e['to_stage']} from {e['effective_session']} ({e['cause']}{words}), "
                         f"recorded {_ny_minute(e['at'])} New York")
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
    paths = BotPaths(Path(root)) if root is not None else BotPaths.live()
    if root is not None and _same_path(root, BotPaths.live().root):
        # the live run watches the lab's kill switch, which ends a paper stage (SPEC 3.6), and reads the fund side's
        # daily reports for the portfolio message (which said nothing of the fund account until 2026-12-24)
        paths = dataclasses.replace(paths, kill_file=BotPaths.live().kill_file, fund_reports=BotPaths.live().fund_reports)
    bot = StockBot(cfg, paths, notifier, AlpacaProvider())
    try:
        return bot.run_due(now, live_clock=live_clock, deadline=deadline)
    finally:
        bot.close()


def replay(session, cfg: BotConfig, root: Path, notifier, provider: ReplayProvider | None = None,
           stage: str = "shadow") -> dict:
    """Every phase of a past session from cached data, in a sandbox ledger; sends nothing (notifier is the caller's: a
    printing or recording one, and the bot is a dry run, so its mirror only records). With stage="paper" the sandbox
    is seeded into stage paper at the session first (seed_paper_stage, cause replay)."""
    bot = StockBot(cfg, BotPaths(Path(root)), notifier, provider or ReplayProvider(), dry_run=True)
    try:
        T = pd.Timestamp(session).normalize()
        if stage == "paper" and bot.stage_view(T).stage != "paper":
            seed_paper_stage(bot, T, "replay")
        out = {}
        for phase in clock.PHASES:
            out[phase] = bot.run_phase(T, phase, clock.times(T)[phase] + pd.Timedelta(minutes=1))
        return out
    finally:
        bot.close()


def _sells_at_open(r) -> bool:
    """Whether a rule ever changes its book at the open: (W, N) on the fixed made-up history fail W[d+1, 0] = N[d]."""
    from .fingerprint import fingerprint_panel
    W, N = rule_classes.make(r.strategy, r.params).weights(fingerprint_panel().for_rules())
    return not np.allclose(W[1:, 0, :], N[:-1, :], atol=1e-12, rtol=0)


def _first_unbooked(bot: StockBot, now) -> tuple[str, str] | None:
    """(session, phase): the first phase not yet DONE or SKIPPED, from the bot's first session (the flag
    first_session, or its first recorded session) to the last session before today, and today when today's DECIDE
    has a record."""
    today = clock.as_ny(now).tz_localize(None).normalize()
    first = bot.ledger.get_flag("first_session")
    if first is None:
        row = bot.ledger.con.execute("SELECT MIN(session) AS s FROM phases").fetchone()
        first = row["s"] if row else None
    if first is None:
        return None
    final = bot.ledger.final_phases()
    for s in cal.sessions(pd.Timestamp(first), today):
        if s > today or (s == today and bot.ledger.phase(today, "DECIDE") is None):
            continue
        done = final.get(_day(s), set())
        for phase in clock.PHASES:
            if phase not in done:
                return _day(s), phase
    return None


def promotion_check(bot: StockBot, owner_yes: bool, now=None) -> tuple[bool, str]:
    """Whether the bot may move to stage paper now (SPEC 3.4): the first failed check as (False, text), or (True,
    "ready: ...")."""
    now = clock.as_ny(now)
    c = bot.ledger.clean_counts()
    if c["clean_in_a_row"] < stage_mod.MIN_CLEAN:
        return False, (f"refused: {c['clean_in_a_row']} clean session(s) in a row ({c['clean']} of {c['sessions']} "
                       "in all); ten in a row are needed, and the count restarts after any session that is not clean")
    if bot.ledger.get_flag("suspended"):
        return False, "refused: the bot is suspended by its stop rules"
    E = stage_mod.effective_session(bot.ledger, now, before_runup=True)
    view = bot.stage_view(E)
    if view.problems:
        return False, f"refused: the stage record has a problem: {'; '.join(view.problems)}"
    if view.stage == "paper":
        return False, f"refused: the bot is already in the paper stage (since {(view.event or {}).get('effective_session')})"
    if not bot.cfg.rules:
        return False, "refused: no rules are configured"
    for r in bot.cfg.rules:
        state = bot.fingerprint_state(r)
        if state != "unchanged":
            return False, f"refused: {r.id}'s rule code is {state}; only a sealed, unchanged rule can go to paper"
        if _sells_at_open(r):
            return False, f"refused: {r.id} sells at the open ({r.strategy}); this build places closing-auction orders only"
    if bot.cfg.mirror_enabled:
        return False, ("refused: the Alpaca paper mirror is switched on in config/stockbot.yaml; switch it off for the "
                       "promotion and turn it on later with its own yes")
    if bot._kill_on():
        return False, f"refused: the kill switch is on ({bot.paths.kill_file})"
    waiting = _first_unbooked(bot, now)
    if waiting is not None:
        return False, (f"refused: {waiting[0]} {waiting[1]} is not done yet; promote between sessions (after the day's "
                       "CHECK, about 16:50 New York time)")
    today = now.tz_localize(None).normalize()
    if cal.is_session(today) and bot.ledger.phase(today, "DECIDE") is None and now >= stage_mod.runup_start(today):
        return False, (f"refused: the decision's run-up has started ({stage_mod.runup_start(today):%H:%M} New York); "
                       "promote after today's CHECK (about 16:50 New York time)")
    if not owner_yes:
        return False, "refused: the owner's yes is needed (pass --owner-yes only when the owner has said so)"
    return True, (f"ready: {c['clean_in_a_row']} clean sessions in a row ({c['clean']} of {c['sessions']} in all), not "
                  f"suspended, nothing waiting to be booked; the paper stage would start with the decision of {_day(E)}")


def seed_paper_stage(bot: StockBot, session, cause: str) -> dict:
    """Put a replay's or a dry run's copy of the ledger into stage paper from `session` (SPEC 7.4): one stage event
    (cause replay or dry_run, no owner's yes) and the paper book opened from the copy's book as it stands (with no
    mark yet: capital x capital_fraction and no positions). Never on the live ledger."""
    if _same_path(bot.paths.root, BotPaths.live().root):
        raise RuntimeError("never on the live ledger")
    if cause not in stage_mod.SEEDED:
        raise ValueError(f"a seeded paper stage comes from a replay or a dry run, not {cause!r}")
    E = pd.Timestamp(session).normalize()
    L = bot._last_booked()
    books = bot._opening_book(L)
    opening = {rid: b["equity"] for rid, b in books.items()}
    positions = {rid: len(b["positions"]) for rid, b in books.items()}
    ev = bot._record_stage(to_stage="paper", E=E, cause=cause,
                           detail={"opening_equity": opening, "positions": positions,
                                   "now": str(clock.as_ny(None).isoformat())})
    bot._take_over(ev["id"], E, L, cause, books)
    return {"event": ev["id"], "epoch": ev["id"], "effective_session": _day(E), "last_booked_session": L,
            "opening_equity": opening, "positions": positions}
