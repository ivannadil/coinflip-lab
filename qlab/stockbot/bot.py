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
# the rules whose decision reads today's night or the ex-date flags ahead, so they need the declared corporate
# actions; D09 (trading_hours_residual_reversal) reads neither
NEEDS_DECLARED_ACTIONS = {"night_winners_night_only", "predicted_dividend_run_up", "dividend_run_up",
                          "sector_residual_reversal", "rsi2_pullback_uptrend"}
log = logging.getLogger("qlab.stockbot")


@dataclass(frozen=True)
class BotPaths:
    root: Path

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
        return cls(lab_config.VAR / "stockbot")


def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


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
        source = self._source(bot, session=T, opens=opens, bars=bars, fund_opens=fopens, fund_bars=fbars,
                              declared=declared, unknown=unknown)
        p = panel_mod.build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM, source=source, decision_day=T)
        return p, {"errors": errors, "key_errors": key_errors, "fund_errors": fund_errors,
                   "action_errors": action_errors, "keys_asked": len(keys), "unknown_actions": len(unknown),
                   "open_from_first_bar": sorted(first_bar)}

    def store_session(self, bot, session, keys, funds, with_adjusted: bool = True, now=None) -> list[str]:
        """Download and store one complete session (and the daily rows since OVERLAP_FROM) for keys and funds,
        asking for nothing newer than the delayed feed serves at `now`; many tickers a request."""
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
            b, failed = feed.multi_bars(names, asof, "15Min", cal.session_open(T), cal.session_close(T), get=self.get,
                                        not_after=cap)
            bad |= set(failed)
            for k, t in pairs:
                if t in bad:
                    errors.append(f"{k}: a multi-symbol request failed after retries")
                    continue
                raw = got["raw"][t]
                bot.cache.store_daily(k, raw, got.get("split", got["raw"])[t], got.get("dividend", got["raw"])[t],
                                      got.get("all", got["raw"])[t])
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

    def refresh(self, bot, session, now) -> dict:
        """Store today's complete data: daily bars (raw and adjusted) and 15-minute bars for the universe, the
        held keys and the funds; raw daily bars for the other members (next month's ranking needs their dollar
        volume). On a month's last session, rank the next month (after today's data is in) and store its newcomers."""
        T = pd.Timestamp(session).normalize()
        nxt = pd.Timestamp(cal.next_session(T))
        members = set(stocks.members_on(T))
        wanted = bot.universe_keys(T) | bot.universe_keys(nxt) | bot.held_keys()
        errors = self.store_session(bot, T, sorted(wanted), list(panel_mod.FUNDS), now=now)
        # the other members only rank next month: a failure there is reported, it does not hold the bot back
        member_errors = self.store_session(bot, T, sorted(members - wanted), [], with_adjusted=False, now=now)
        if nxt.to_period("M") != T.to_period("M") and not errors:
            universe.ensure_month(str(nxt.to_period("M")), bot.cache, bot.paths.top200_live)
            bot._top = None
            newcomers = bot.universe_keys(nxt) - wanted
            errors += self.store_session(bot, T, sorted(newcomers), [], now=now)
            wanted |= newcomers
        bot.cache.note_session(T, sorted(wanted | members), list(panel_mod.FUNDS), complete=not errors)
        return {"stored": len(wanted | members), "errors": errors[:5], "error_count": len(errors),
                "member_errors": len(member_errors)}


# ====================================================================================================== the bot
class StockBot:
    def __init__(self, cfg: BotConfig, paths: BotPaths, notifier, provider=None, costs: StockCostModel | None = None):
        self.cfg = cfg
        self.paths = paths
        self.notifier = notifier
        self.provider = provider or AlpacaProvider()
        self.ledger = Ledger(paths.state_db)
        self.cache = feed.BotCache(paths.cache)
        self._costs = costs
        self._top = None
        self._ticker = None
        self.live_clock = None          # a callable on a live run: the time is read again before each step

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
        prev = cal.previous_session(pd.Timestamp(session))
        return self.ledger.targets(prev, rule_id, book)

    def alert(self, session, cause: str, severity: str, what: str, body: str) -> None:
        sev, title, text = messages.alert(severity, what, body, self.cfg.rules)
        if self.ledger.alert_once(session, cause, sev, title, text):
            log.warning("%s %s | %s", sev, title, body)
            self.notifier.send(sev, title, text)

    def post(self, session, phase: str, slot: str, message) -> None:
        if message is None:
            return
        sev, title, text = message
        if self.ledger.message_once(session, phase, slot, title, text):
            self.notifier.send(sev, title, text)

    # ---------------------------------------------------------------- the day
    def run_due(self, now, live_clock=None) -> dict:
        """Run whatever is due now (the tick calls this every few minutes). Never raises for a phase's failure.
        With `live_clock` (a live run) the time is read again before each phase."""
        out = {"ran": [], "skipped": [], "failed": [], "idle": not self.cfg.rules}
        if not self.cfg.rules:
            return out
        self.live_clock = live_clock
        now = clock.as_ny(live_clock() if live_clock is not None else now)
        first = self.ledger.get_flag("first_session")
        if first is None:                       # the bot's first run: nothing before today is caught up or skipped
            first = f"{now.tz_localize(None):%Y-%m-%d}"
            self.ledger.set_flag("first_session", first)
        start = pd.Timestamp(first)

        def status(s, phase):
            return "DONE" if pd.Timestamp(s) < start else self.ledger.phase_status(s, phase)

        for s, phase, action in clock.due(now, status):
            name = f"{_day(s)}:{phase}"
            if action == "skip":
                self.skip_decide(s)
                out["skipped"].append(name)
                continue
            p = self.ledger.phase(s, phase)
            if p and p["status"] == "RETRY" and phase in clock.BOOKKEEPING and p["at"]:
                last = pd.Timestamp(p["at"])
                last = last.tz_localize("UTC") if last.tzinfo is None else last
                if now.tz_convert("UTC") - last < RETRY_AFTER:
                    continue                    # tried a little while ago: not again on every tick
            try:
                res = self.run_phase(s, phase, self.time_now(now))
            except Exception as exc:  # noqa: BLE001 - one failed phase must not stop the others
                log.exception("%s failed", name)
                self.ledger.set_phase(s, phase, "RETRY", {"error": f"{type(exc).__name__}: {exc}"[:500]})
                self.alert(s, f"error:{phase}", "ERROR", f"{phase} raised {type(exc).__name__}",
                           f"{exc}"[:400] + " It is tried again on the next run.")
                out["failed"].append(name)
                continue
            (out["ran"] if res.get("status") == "DONE" else out["failed"]).append(name)
        return out

    def run_phase(self, session, phase: str, now=None) -> dict:
        s = pd.Timestamp(session).normalize()
        if self.ledger.phase_status(s, phase) in ("DONE", "SKIPPED"):
            return {"status": "DONE", "note": "already done"}
        fn = {"OPEN_BOOK": self.open_book, "DECIDE": self.decide, "CLOSE_BOOK": self.close_book,
              "REFRESH": self.refresh}[phase]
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
    def _carry(self, T, phase: str, status: str, detail: dict) -> None:
        """No trades at this close: every book keeps what it holds through today's bars."""
        prev = cal.previous_session(T)
        with self.ledger.tx() as con:
            for r, book in self.books():
                entries = self.ledger.entries(prev, r.id, book)
                carry = {k: (nxt, nxt, pair, entries.get(k)) for k, (night, nxt, pair)
                         in self.previous_targets(T, r.id, book).items() if nxt > 0}
                self.ledger.put_targets(con, T, r.id, book, carry)
            self.ledger.set_phase(T, phase, status, detail, con=con)

    def skip_decide(self, T, why: str | None = None) -> None:
        """A DECIDE that did not run inside its window: holdings are carried (no trades at that close), its picks are
        never bought later, and the session is not clean."""
        if self.ledger.phase_status(T, "DECIDE") in ("DONE", "SKIPPED"):
            return
        why = why or "no run happened between 15:47 and 15:58 New York time (12:47 and 12:58 on an early close)"
        self._carry(T, "DECIDE", "SKIPPED", {"why": why})
        self.ledger.set_session(T, False, ["the decision was skipped: " + why])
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
            self._carry(T, "DECIDE", "DONE", {"fail_closed": why})
            self.ledger.set_session(T, False, ["failed closed: " + why])
            self.alert(T, "fail_closed:data", "WARNING", f"no new entries on {_day(T)}",
                       why + "; nothing was decided for this close and holdings were carried.")
            return {"status": "DONE", "fail_closed": why}
        d = int(panel.days.get_loc(T))
        reasons += self._data_problems(panel, d, report)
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
                entries = self.ledger.entries(prev, r.id, "rule")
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
                        why = "due out at an earlier decision that was missed; sold at this one"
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
                ctl_entries = self.ledger.entries(prev, r.id, "control")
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
                out[r.id] = {"held": len(targets), "buys": len(buys), "sells": len(sells)}
                pending.append((r, buys, sells, len(targets)))
            self.ledger.set_phase(T, "DECIDE", "DONE", {"fail_closed": fail_closed, "suspended": bool(suspended),
                                                         "open_from_first_bar": sorted(fallback),
                                                         **{k: v for k, v in out.items()}}, con=con)
        for r, buys, sells, held_after in pending:
            self.post(T, "DECIDE", r.id, messages.decide(_day(T), r, sorted(buys), sorted(sells), held_after,
                                                         no_entries, self.cfg.rules))
        if fail_closed:
            self.alert(T, "fail_closed:data", "WARNING", f"no new entries on {_day(T)}", fail_closed + ".")
        finished = self.time_now(now) if (self.provider.replay or self.live_clock is not None) else clock.as_ny(None)
        why = []
        if fail_closed:
            why.append("failed closed: " + fail_closed)
        if finished > clock.times(T)["close"] - pd.Timedelta(minutes=10):
            why.append(f"the decision finished at {finished:%H:%M} New York time, after "
                       f"{clock.times(T)['close'] - pd.Timedelta(minutes=10):%H:%M}")
        if chased:
            why.append("bought a stock the rule held before today: " + ", ".join(chased))
        self.ledger.set_session(T, not why, why)
        return {"status": "DONE", "fail_closed": fail_closed, **out}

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
        if not keys:
            with self.ledger.tx() as con:
                for r, book in self.books():
                    eq = self.equity_before(r, book, T)
                    self.ledger.put_mark(con, T, r.id, book, eq, 0.0, 0.0, 0.0, 0)
                self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"held": 0}, con=con)
            self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), {r.id: {
                "bought": [], "sold": [], "pnl": 0.0, "ret": 0.0, "equity": self.equity_before(r, "rule", T),
                "control_pnl": 0.0, "control_ret": 0.0, "control_equity": self.equity_before(r, "control", T),
                "held": []} for r in self.cfg.rules}, self.cfg.rules))
            return {"status": "DONE", "held": 0}
        panel = self.provider.close_panel(self, T, keys, now)
        if pd.Timestamp(T) not in panel.days:
            return {"status": "RETRY", "why": "today is not on the close panel"}
        d = int(panel.days.get_loc(pd.Timestamp(T)))
        col = {k: j for j, k in enumerate(panel.keys)}
        summary = {}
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
                pnl = eq0 * ret
                eq = eq0 * (1.0 + ret)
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
                        pos.pop(k, None)
                for k in list(pos):
                    if k not in today:
                        pos.pop(k, None)
                self.ledger.put_fills(con, T, "CLOSE_BOOK", r.id, book, fills)
                self.ledger.set_positions(con, r.id, book, pos)
                self.ledger.put_mark(con, T, r.id, book, eq, ret, pnl, cost, len(pos))
                x = summary.setdefault(r.id, {})
                if book == "rule":
                    x.update({"bought": sorted(bought), "sold": sorted(sold), "pnl": pnl, "ret": ret, "equity": eq,
                              "held": sorted(self.ticker(k) for k in pos)})
                else:
                    x.update({"control_pnl": pnl, "control_ret": ret, "control_equity": eq})
            self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"rules": len(self.cfg.rules)}, con=con)
        self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), summary, self.cfg.rules))
        for r in self.cfg.rules:
            self.apply_stop_rules(r, T)
        return {"status": "DONE", **{k: {"ret": v["ret"]} for k, v in summary.items()}}

    # ---------------------------------------------------------------- stop rules
    def stop_state(self, r, T) -> dict:
        """The shadow book's fall from its peak and its 10- and 60-session losses, against the memo's thresholds."""
        marks = self.ledger.marks_of(r.id, "rule", until=T)
        eq = [self.start_equity(r)] + [float(m["equity"]) for m in marks]
        n = len(marks)
        peak = max(eq)
        fall = 1.0 - eq[-1] / peak if peak > 0 else 0.0
        band = next(b for b in STOP_BANDS if b[0] is None or n <= b[0])
        loss10 = 1.0 - eq[-1] / eq[max(0, len(eq) - 1 - 10)]
        loss60 = 1.0 - eq[-1] / eq[max(0, len(eq) - 1 - 60)]
        label = f"sessions {n}" if band[0] is None else f"sessions 1 to {band[0]}" if band is STOP_BANDS[0] else \
            f"sessions up to {band[0]}"
        flags, suspend = [], []
        if fall >= band[1]:
            flags.append(f"its book is {fall:.1%} below its peak (the flag is at {band[1]:.0%} for {label})")
        if fall >= band[2]:
            suspend.append(f"its book is {fall:.1%} below its peak (the stop is at {band[2]:.0%} for {label})")
        if loss10 > LOSS_10_FLAG:
            flags.append(f"it lost {loss10:.1%} over ten sessions (the flag is at {LOSS_10_FLAG:.1%})")
        if loss10 > LOSS_10_SUSPEND:
            suspend.append(f"it lost {loss10:.1%} over ten sessions (the stop is at {LOSS_10_SUSPEND:.1%})")
        if loss60 > LOSS_60_FLAG:
            flags.append(f"it lost {loss60:.1%} over sixty sessions (the flag is at {LOSS_60_FLAG:.1%})")
        return {"sessions": n, "fall": fall, "loss10": loss10, "loss60": loss60, "flags": flags, "suspend": suspend}

    def apply_stop_rules(self, r, T) -> dict:
        st = self.stop_state(r, T)
        if st["suspend"] and not self.ledger.get_flag("suspended"):
            why = "; ".join(st["suspend"])
            self.ledger.set_flag("suspended", {"session": _day(T), "rule": r.id, "why": why})
            self.alert(T, f"stop:suspend:{r.id}", "ERROR", f"{r.id} suspended by its stop rules",
                       f"{why}. From the next decision on it makes no new entries and only sells, until the owner "
                       "restarts it (`qlab stockbot resume --owner-yes`).")
        elif st["flags"]:
            self.alert(T, f"stop:flag:{r.id}", "WARNING", f"{r.id}: a stop-rule warning",
                       "; ".join(st["flags"]) + ". The bot keeps running in shadow; this asks for the owner's review.")
        return st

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

    # ---------------------------------------------------------------- reports
    def status(self) -> dict:
        rows = []
        fingerprints = {r.id: self.fingerprint_state(r) for r in self.cfg.rules}
        for r in self.cfg.rules:
            for book in ("rule", "control"):
                m = self.ledger.last_mark(r.id, book)
                rows.append({"rule": r.title, "book": book, "positions": len(self.ledger.positions(r.id, book)),
                             "equity": m["equity"] if m else self.start_equity(r), "last_mark": m["session"] if m else None})
        return {"stage": self.cfg.stage, "capital": self.cfg.capital,
                "rules": [{"id": r.id, "title": r.title, "strategy": r.strategy, "capital_fraction": r.capital_fraction,
                           "proven": r.proven, "failed_conditions": list(r.failed_conditions),
                           "fingerprint": fingerprints[r.id]} for r in self.cfg.rules],
                "books": rows, "phases": self.ledger.phases(12), "alerts": self.ledger.alerts(10),
                "clean": self.ledger.clean_counts(), "suspended": self.ledger.get_flag("suspended")}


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


def tick_hook(now, notifier, live_clock=None) -> dict:
    """Called by the fund tick (qlab/live/tick.py) every run, inside its lock; the tick wraps the call so a failure
    here never stops the fund bots. On a live tick `live_clock` reads the real time before each phase."""
    from .config import load
    cfg = load()
    if not cfg.rules:
        return {"idle": True}
    bot = StockBot(cfg, BotPaths.live(), notifier, AlpacaProvider())
    try:
        return bot.run_due(now, live_clock=live_clock)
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
