"""The options bot's day: OPEN_BOOK, DECIDE, CLOSE_BOOK, CHECK (research/drafts/options-1/SPEC.md, docs/OPTIONS-BOT.md).
PAPER ONLY, stage shadow: it records decisions and would-be fills; nothing here can place an order.

Every trading rule is engine.decide's; this module reads the inputs once and stores them, books what decide returns,
and does the bookkeeping around it: expiry and assignment, the assigned shares' sale at the next open, the controls'
re-set, marks, interest, dividends, cycles and their leads, the fill check, the nightly exact replay, the kill rules,
the forward-test checkpoints and the Discord messages.

Fail closed: a book whose inputs are bad, missing or not yet final sells nothing that session (a close-out and an
exit still run when their own quote is usable), the reason is logged, and one alert goes out. A missed DECIDE is
skipped, never made late; the bookkeeping phases catch up, oldest session first.
"""
from __future__ import annotations

import contextlib
import gzip
import hashlib
import json
import logging
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config as lab_config
from . import clock, engine, messages
from .config import OptionsBotConfig
from .feed import AlpacaProvider, FeedError
from .ledger import FINAL, Ledger

CHAIN_DAYS = 45                         # the chain request's expiry dates: the session to 45 calendar days after
STRIKE_LOW, STRIKE_HIGH = 0.93, 1.01    # its strikes: 0.93 to 1.01 times the reference price
TRIES = 3                               # the chain and the snapshots: three tries in all
TRY_PAUSE = 0.5                         # seconds between tries (qlab.data.minute._get already waits on network errors)
RETRY_AFTER = pd.Timedelta(minutes=20)  # a bookkeeping phase that failed is tried again after this long
FILL_WINDOW = pd.Timedelta(minutes=5)   # the fill check: trades from 5 minutes before to 5 after the quote's time
MARK_WINDOW = pd.Timedelta(minutes=30)  # a mark's quote is stamped in the 30 minutes up to close + 20 minutes
STALE_RATE_SESSIONS = 5                 # a T-bill rate older than this is used and the session flagged
RETIRE_T = -2.0                         # the forward test's retire flag at any checkpoint
FUTILITY_CHECKPOINT = 3                 # t below 0 at the third checkpoint: futility
ORD = clock.ORDER
CENT = 0.005
DIVIDEND_LOOKBACK = 10                  # sessions a booked "no dividend" is looked at again in the daily file (B039)
log = logging.getLogger("qlab.optionsbot")


@dataclass(frozen=True)
class BotPaths:
    root: Path

    @property
    def state_db(self) -> Path:
        return self.root / "state.db"

    @property
    def inputs(self) -> Path:
        return self.root / "inputs"

    @classmethod
    def live(cls) -> "BotPaths":
        return cls(lab_config.VAR / "optionsbot")


def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


def _s(session) -> pd.Timestamp:
    return pd.Timestamp(engine.as_date(session))


def control(book: str) -> str:
    return f"{book}.control"


def _apply(state: dict, ev: dict) -> None:
    """One event onto a book's state (the ledger's fold)."""
    k, d = ev["kind"], ev["data"]
    state["cash"] += float(ev["cash"])
    if k == "sale":
        state["put"] = {"symbol": d["symbol"], "strike": float(d["strike"]), "expiry": d["expiry"], "n": int(d["n"]),
                        "sale_price": float(d["price"]), "sale_session": d["sale_session"]}
    elif k in ("buy", "expired", "assigned"):
        state["put"] = None
    if k == "assigned":
        state["shares"] += float(d["shares"])
    elif k == "shares_sold":
        state["shares"] -= float(d["shares"])
    elif k == "control_trade":
        state["shares"] += float(d["delta"])
        state["put_shares"] = float(d["put_shares"])


class OptionsBot:
    def __init__(self, cfg: OptionsBotConfig, paths: BotPaths, notifier, provider=None, readonly: bool = False):
        self.cfg = cfg
        self.paths = paths
        self.notifier = notifier
        self.provider = provider if provider is not None else AlpacaProvider(feed=cfg.feed)
        self.ledger = Ledger(paths.state_db, readonly=readonly)
        self.live_clock = None          # a callable on a live run: the time is read again before each step
        self.digest = None              # a list while run_due collects an earlier session's messages
        self.catching_up = False
        self._fp = None
        self._records: dict = {}

    def close(self) -> None:
        self.ledger.close()

    def time_now(self, fallback) -> pd.Timestamp:
        return clock.as_ny(self.live_clock()) if self.live_clock is not None else clock.as_ny(fallback)

    # ================================================================================================ books and state
    def spec(self, book: str) -> engine.BookSpec:
        return self.cfg.book(book[:-len(".control")] if book.endswith(".control") else book)

    def capital(self, book: str) -> float:
        return float(self.spec(book).params["capital"])

    def books(self) -> list[str]:
        """Every book and its control, in the order of section 1."""
        out = []
        for spec in self.cfg.books:
            out += [spec.book, control(spec.book)]
        return out

    def _fold(self, book: str, until: tuple | None = None, inclusive: bool = False) -> dict:
        state = {"cash": self.capital(book), "put": None, "shares": 0.0, "put_shares": 0.0}
        for ev in self.ledger.events(book, until=until, inclusive=inclusive):
            _apply(state, ev)
        return state

    def _before(self, book: str, session, phase: str) -> dict:
        return self._fold(book, (_day(session), ORD[phase]))

    def _end_of(self, book: str, session) -> dict:
        return self._fold(book, (_day(session), ORD["CHECK"]), inclusive=True)

    def book_state(self, book: str) -> dict:
        """The book now: {"cash", "put", "shares", "value", "suspended"} (controls: put None, never suspended)."""
        st = self._fold(book)
        put = engine._put(st["put"]) if st["put"] else None
        last = self.ledger.last_mark(book)
        close = float(last["close"]) if last else 0.0
        value = st["cash"] + st["shares"] * close
        if put is not None:
            mark = put["sale_price"]
            if last and last["mark"] is not None and last.get("symbol") == put["symbol"]:
                mark = float(last["mark"])
            value -= engine.MULTIPLIER * put["n"] * mark
        if last is None and put is None and not st["shares"]:
            value = st["cash"]
        suspended = bool(self.ledger.get_flag(f"suspended:{book}")) if not book.endswith(".control") else False
        return {"cash": st["cash"], "put": put, "shares": st["shares"], "value": value, "suspended": suspended}

    # ================================================================================================ the ledger's views
    def phase_status(self, session, phase: str) -> str | None:
        return self.ledger.phase_status(session, phase)

    def session_clean(self, session) -> bool | None:
        rec = self.ledger.session_record(session)
        return None if rec is None else rec["clean"]

    def alerts(self, session=None) -> list[dict]:
        return [{"session": a["session"], "cause": a["cause"], "severity": a["severity"], "title": a["title"]}
                for a in self.ledger.alerts(session)]

    def cycles(self, book: str) -> list[dict]:
        return [{"start": c["start"], "end": c["end"], "book_ret": c["book_ret"], "control_ret": c["control_ret"],
                 "lead": c["lead"], "cost": c["cost"]} for c in self.ledger.cycles(book)]

    def fills(self, session=None) -> list[dict]:
        """Every option fill, expiry, assignment and share sale of the books (not the controls'): {"session", "book",
        "phase", "step", "symbol", "side", "n", "price", "fees"}. The day's fees are split between the buy-back
        (its own fees) and the sale (the rest)."""
        evs = [e for e in self.ledger.events(session=session) if not e["book"].endswith(".control")]
        fees = {(e["session"], e["book"], e["kind"]): -float(e["cash"]) for e in evs if e["kind"] in ("fee_buy",
                                                                                                      "fee_sale")}
        out = []
        for e in evs:
            d, k, key = e["data"], e["kind"], (e["session"], e["book"])
            row = {"session": e["session"], "book": e["book"], "phase": e["phase"]}
            if k == "sale":
                out.append({**row, "step": "sale", "symbol": d["symbol"], "side": "sell", "n": int(d["n"]),
                            "price": float(d["price"]), "fees": fees.get((*key, "fee_sale"), 0.0)})
            elif k == "buy":
                out.append({**row, "step": d["step"], "symbol": d["symbol"], "side": "buy", "n": int(d["n"]),
                            "price": float(d["price"]), "fees": fees.get((*key, "fee_buy"), 0.0)})
            elif k in ("expired", "assigned"):
                out.append({**row, "step": k, "symbol": d["symbol"], "side": "buy", "n": int(d["n"]),
                            "price": float(d["strike"]) if k == "assigned" else 0.0, "fees": 0.0})
            elif k == "shares_sold":
                out.append({**row, "step": "shares_sold", "symbol": "SPY", "side": "sell", "n": float(d["shares"]),
                            "price": float(d["price"]), "fees": float(d["cost"])})
        return out

    # ================================================================================================ messages and alerts
    def _deliver(self, session, sev: str, title: str, text: str) -> None:
        if self.digest is not None and self.catching_up:
            self.digest.append((_day(session), sev, title, text))       # an earlier session: in the summary
        elif self.notifier is not None:
            self.notifier.send(sev, title, text)

    def alert(self, session, cause: str, severity: str, what: str, body: str) -> None:
        sev, title, text = messages.alert(severity, what, body, self.cfg.cards)
        if self.ledger.alert_once(session, cause, sev, title, text):
            log.warning("%s %s | %s", sev, title, body)
            self._deliver(session, sev, title, text)

    def post(self, session, phase: str, slot: str, message) -> None:
        if message is None:
            return
        sev, title, text = message
        if self.ledger.message_once(session, phase, slot, title, text):
            self._deliver(session, sev, title, text)

    def _on_start(self, session, name: str, active: bool, severity: str, what: str, body: str) -> None:
        """An alert sent when a condition starts, not every day it lasts (the flag `name` remembers it)."""
        was = self.ledger.get_flag(name)
        if active and not was:
            self.ledger.set_flag(name, {"since": _day(session)})
            self.alert(session, name, severity, what, body)
            self.ledger.incident(session, name, what, {"body": body})
        elif not active and was:
            self.ledger.set_flag(name, None)

    # ================================================================================================ the day
    def plan(self, now, live: bool = False, deadline_passed: bool = False) -> list[tuple[pd.Timestamp, str, str]]:
        """What run_due would do now, in its order: (session, phase, "run" or "skip"). Every session from the first
        one not finished is looked at, however long the Mac slept: 1. earlier missed decisions, skipped (cheap, no
        data); 2. today's decision, when its window is open; 3. the bookkeeping phases, oldest session first, unless a
        quiet window is on (a live run), a failed phase was tried in the last 20 minutes, or the run's time is up."""
        if not self.cfg.books or self.cfg.first_session is None:
            return []
        now = clock.as_ny(now)
        first = pd.Timestamp(self.cfg.first_session)
        final = self.ledger.final_phases()

        def status(s, phase):
            return "DONE" if phase in final.get(_day(s), set()) else self.ledger.phase_status(s, phase)
        sessions = [s for s in clock.sessions_since(first, now) if set(clock.PHASES) - final.get(_day(s), set())]
        due = clock.due(now, status, sessions)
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
                        continue
                rest.append((s, phase, action))
        return skips + decide + rest

    def run_due(self, now, live_clock=None, deadline: float | None = None) -> dict:
        """Run whatever is due now (see plan for the order). Never raises for a phase's failure. With `live_clock` (a
        live run) the time is read again before each phase; with `deadline` (time.monotonic()) no bookkeeping phase
        starts after it. An earlier session's messages and alerts go out as one summary."""
        out = {"ran": [], "skipped": [], "failed": [], "deferred": [], "idle": not self.cfg.books}
        if not self.cfg.books:
            return out
        self.live_clock = live_clock
        now = clock.as_ny(live_clock() if live_clock is not None else now)
        if self.ledger.get_flag("first_run") is None:
            self.ledger.set_flag("first_run", f"{now:%Y-%m-%d %H:%M} New York")
        today = now.tz_localize(None).normalize()
        self.digest = []
        try:
            for s, phase, action in self.plan(now, live=live_clock is not None):
                name = f"{_day(s)}:{phase}"
                t = self.time_now(now)
                if phase in clock.BOOKKEEPING:
                    if deadline is not None and time.monotonic() > deadline:
                        out["deferred"].append(name)
                        continue
                    if live_clock is not None and clock.quiet(t):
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
                    final = self.ledger.phase_status(s, phase) in FINAL
                    if not final:
                        self.ledger.set_phase(s, phase, "RETRY", {"error": f"{type(exc).__name__}: {exc}"[:500]})
                    self.ledger.incident(s, f"error:{phase}", f"{phase} raised {type(exc).__name__}",
                                         {"error": f"{exc}"[:500], "booked": final})
                    try:
                        self.alert(s, f"error:{phase}", "ERROR", f"{phase} raised {type(exc).__name__}",
                                   f"{exc}"[:400] + (" Its result was already booked." if final else
                                                     " It is tried again on the next run."))
                    except Exception:  # noqa: BLE001
                        log.exception("the alert for %s failed too", name)
                    out["failed"].append(name)
                    continue
                except BaseException as exc:
                    if self.ledger.phase_status(s, phase) not in FINAL:
                        with contextlib.suppress(Exception):
                            self.ledger.set_phase(s, phase, "RETRY", {"error": f"stopped: {type(exc).__name__}"})
                    raise
                if res.get("status") == "RETRY":
                    self.ledger.set_phase(s, phase, "RETRY", {k: v for k, v in res.items() if k != "status"})
                (out["ran"] if res.get("status") == "DONE" else out["failed"]).append(name)
        finally:
            self.catching_up = False
            self._send_digest(today)
        return out

    def _send_digest(self, today) -> None:
        lines, self.digest = self.digest or [], None
        if not lines:
            return
        sessions = sorted({ln[0] for ln in lines})
        body = [f"The bot caught up {len(sessions)} earlier session(s) ({sessions[0]} to {sessions[-1]}) that ran "
                "while the Mac was asleep or the bot could not run. In brief:"]
        for day, severity, title, _text in lines[:30]:
            body.append(f"- {day}: {title.replace(messages.PREFIX + ': ', '')}" + (f" [{severity}]" if severity != "INFO" else ""))
        if len(lines) > 30:
            body.append(f"- and {len(lines) - 30} more; `qlab optionsbot status` lists them")
        sev = "WARNING" if any(ln[1] != "INFO" for ln in lines) else "INFO"
        slot = f"{sessions[0]}..{sessions[-1]}@{pd.Timestamp.now(tz='UTC'):%H%M%S%f}"
        sev, title, text = messages.alert(sev, f"caught up {len(sessions)} session(s)", "\n".join(body), self.cfg.cards)
        self.ledger.message_once(today, "DIGEST", slot, title, text)
        if self.notifier is not None:
            self.notifier.send(sev, title, text)

    def run_phase(self, session, phase: str, now=None, force: bool = False) -> dict:
        """One phase of one session. Refused ({"status": "REFUSED", "why"}) outside its window or before the first
        session, unless `force` (a dry run on a copy). A phase already done is not run again."""
        if phase not in clock.PHASES:
            raise ValueError(f"no phase called {phase!r}")
        s = _s(session)
        if self.ledger.phase_status(s, phase) in FINAL:
            return {"status": "DONE", "note": "already done"}
        now = clock.as_ny(now) if now is not None else clock.times(s)[phase]
        if not force:
            if self.cfg.first_session is None or s < pd.Timestamp(self.cfg.first_session):
                return {"status": "REFUSED", "why": "before the bot's first session"}
            why = clock.window_check(s, phase, now)
            if why:
                return {"status": "REFUSED", "why": why}
        if not self.cfg.books:
            self.ledger.set_phase(s, phase, "DONE", {"books": 0})
            return {"status": "DONE"}
        fn = {"OPEN_BOOK": self.open_book, "DECIDE": self.decide, "CLOSE_BOOK": self.close_book,
              "CHECK": self.check}[phase]
        return fn(s, now)

    # ================================================================================================ small reads
    def _tries(self, fn, empty=None):
        """(result, None, tries) or (`empty` (default {}), the last error, TRIES): three tries in all."""
        err = None
        for i in range(TRIES):
            try:
                return fn(), None, i + 1
            except FeedError as exc:
                err = str(exc)[:300]
            if i + 1 < TRIES and TRY_PAUSE:
                time.sleep(TRY_PAUSE)
        return ({} if empty is None else empty), err, TRIES

    def _price(self, key: str, read):
        """A SPY price read once and kept in the ledger (so later phases and replays use the same number)."""
        seen, value = self.ledger.price(key)
        if seen:
            return value
        value = read()
        self.ledger.put_price(key, value)
        return value

    def _bar_close(self, ts) -> float | None:
        t = engine.as_utc(ts).floor("min")
        try:
            return self._price(f"bar:{t:%Y-%m-%dT%H:%MZ}", lambda: self.provider.spy_bar_close_at(t))
        except FeedError:
            return None

    def _official(self, session) -> dict | None:
        """The session's official open and close (each None until known); read once each."""
        day = _day(session)
        seen_o, o = self.ledger.price(f"open:{day}")
        seen_c, c = self.ledger.price(f"close:{day}")
        if seen_o and seen_c and o is not None and c is not None:
            return {"o": o, "c": c}
        try:
            got = self.provider.spy_official(_s(session))
        except FeedError:
            got = None
        if not got:
            return {"o": o, "c": c} if (o is not None or c is not None) else None
        return {"o": float(got["o"]) if got.get("o") is not None else None,
                "c": float(got["c"]) if got.get("c") is not None else None}

    def _keep_official(self, session, off: dict, which: str) -> None:
        if off.get(which) is not None:
            self.ledger.put_price(f"{'open' if which == 'o' else 'close'}:{_day(session)}", off[which])

    # ---------------------------------------------------------------------------------------------- SPY's dividends
    def _file_dividend(self, session) -> float | None:
        """SPY's dividend a share with ex-date `session` from the record, the lab's daily SPY file; None while the file
        does not reach the session (or cannot be read). A provider without the file read gives spy_dividend as the
        record."""
        fn = getattr(self.provider, "spy_dividend_file", None)
        try:
            value = fn(_s(session)) if fn is not None else self.provider.spy_dividend(_s(session))
        except FeedError:
            return None
        return None if value is None else float(value)

    def _compare_dividend_guess(self, session, record: float) -> None:
        """Alpaca's corporate actions, kept only as a first guess: one alert when they disagree with the record."""
        if getattr(self.provider, "spy_dividend_file", None) is None:
            return                                                    # one source only: nothing to compare
        try:
            guess = self._price(f"dividend_guess:{_day(session)}", lambda: self.provider.spy_dividend(_s(session)))
        except FeedError:
            return
        if guess is not None and abs(float(guess) - float(record)) > 0.0005:
            self.alert(session, "dividend:disagree", "WARNING", f"SPY's dividend of {_day(session)}: two sources differ",
                       f"Alpaca's corporate actions give {messages.money(float(guess))} a share with ex-date "
                       f"{_day(session)}; the lab's daily SPY file, the record, gives {messages.money(float(record))}. "
                       "The file's amount is the one booked." + (" If the file adds the dividend in the next "
                       f"{DIVIDEND_LOOKBACK} sessions, it is booked then, as of its ex-date." if not record else ""))

    def _zero_dividends(self) -> list[str]:
        """The last DIVIDEND_LOOKBACK sessions booked with no dividend, oldest first. The daily file can show a
        session's bar before its dividend (SPY on 2026-12-18: the file read 0 at the close and 2.337 the next day), so
        a 0 is looked at again until then (bank B039)."""
        booked = sorted(k.split(":", 1)[1] for k, v in self.ledger.prices("dividend:").items() if v == 0.0)
        if not booked:
            return []
        recent = cal.sessions(pd.Timestamp(booked[-1]) - pd.Timedelta(days=40), pd.Timestamp(booked[-1]))
        first = f"{recent[-DIVIDEND_LOOKBACK:][0]:%Y-%m-%d}"
        return [d for d in booked if d >= first]

    def _resolve_dividends(self) -> list[str]:
        """Each pending ex-date (its CLOSE_BOOK ran before the daily SPY file reached it), and each recent session
        booked with no dividend: once the file has the amount, it is booked as of that ex-date, for every book and
        control that held SPY at the previous close; their daily values from then on are raised to match and the cycles
        that end there are worked out again; one alert says it was booked late. Run at the start of every bookkeeping
        phase. Returns the sessions still pending (a session booked with 0 is not pending: its CHECK does not wait)."""
        still = []
        pending = [name.split(":", 1)[1] for name, info in self.ledger.flags("dividend_pending:").items() if info]
        zeros = [d for d in self._zero_dividends() if d not in pending]
        for day in sorted(pending + zeros):
            record = self._file_dividend(day)
            if day in zeros and not record:
                continue                                              # still none in the file: nothing to correct
            if record is None:
                still.append(day)
                continue
            prev = pd.Timestamp(cal.previous_session(_s(day)))
            rows = {}
            if record > 0 and prev >= pd.Timestamp(self.cfg.first_session):
                for book in self.books():
                    shares = self._end_of(book, prev)["shares"]
                    if shares > 1e-9:
                        rows[book] = (record * shares, shares)
            with self.ledger.tx() as con:
                for book, (amount, shares) in rows.items():
                    self.ledger.add_events(con, day, ORD["CLOSE_BOOK"], "CLOSE_BOOK", book,
                                           [("dividend", amount, {"per_share": record, "shares": shares, "late": True})])
                    self.ledger.shift_marks(con, book, day, amount)
                for spec in self.cfg.books:
                    mine, its = (rows.get(b, (0.0,))[0] for b in (spec.book, control(spec.book)))
                    if mine or its:
                        self.ledger.shift_boundaries(con, spec.book, day, mine, its)
                con.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (f"dividend:{day}", float(record)))
                if day in pending:
                    self.ledger.set_flag(f"dividend_pending:{day}", None, con=con)
            if rows:
                why = ("showed no dividend for the session" if day in zeros else "did not have the session yet")
                self.alert(day, "dividend:late", "WARNING", f"SPY's dividend of {day} was booked late",
                           f"{messages.money(record)} a share with ex-date {day} was credited as of that day to "
                           f"{len(rows)} book(s) and control(s) holding SPY at the previous close "
                           f"({', '.join(list(rows)[:6])}{' and more' if len(rows) > 6 else ''}): the lab's "
                           f"daily SPY file {why} when its close was booked. Their daily values "
                           "from that day on were raised to match, and the cycles that ended since were worked out "
                           "again.")
            self._compare_dividend_guess(day, record)
        return still

    def _tbill(self, session) -> tuple[float | None, str | None]:
        try:
            fn = getattr(self.provider, "tbill_asof", None)
            if fn is not None:
                return fn(_s(session))
            return self.provider.tbill(_s(session)), None
        except FeedError:
            return None, None

    def _record(self, session) -> dict | None:
        """The decision's stored inputs (the file the ledger's sha belongs to), or None."""
        day = _day(session)
        if day in self._records:
            return self._records[day]
        row = self.ledger.inputs(day)
        rec = None
        if row is not None:
            path = self.paths.inputs / Path(row["file"]).name
            if path.exists():
                rec = json.loads(gzip.decompress(path.read_bytes()))
        self._records[day] = rec
        return rec

    def _quote_at(self, session, symbol: str) -> dict | None:
        rec = self._record(session)
        if rec is None:
            return None
        return engine.listed_quotes({**(rec.get("chain") or {}), **(rec.get("extra") or {})}).get(symbol)

    def fingerprint_state(self, card) -> str:
        """unchanged, CHANGED or not sealed: decide's behaviour for the card's books against config/optionsbot.yaml."""
        if self._fp is None:
            self._fp = {}
        if card.id not in self._fp:
            if not card.fingerprint:
                self._fp[card.id] = "not sealed"
            else:
                from .fingerprint import behaviour_sha
                sha = behaviour_sha(card.params, card.neighbors)
                self._fp[card.id] = "unchanged" if sha == card.fingerprint else "CHANGED"
        return self._fp[card.id]

    # ================================================================================================ OPEN_BOOK
    def open_book(self, T, now) -> dict:
        """Sell the shares an assignment left at the session's official open, paying 1.5 bp; each control sells the
        same shares at the same open (paying its half cent a share). Nothing else."""
        prev = pd.Timestamp(cal.previous_session(T))
        if prev >= pd.Timestamp(self.cfg.first_session) and self.ledger.phase_status(prev, "CLOSE_BOOK") != "DONE":
            return {"status": "RETRY", "why": f"the close of {_day(prev)} is not booked yet"}
        self._resolve_dividends()                                     # earlier ex-dates the daily file now reaches
        holders = {}
        for spec in self.cfg.books:
            st = self._before(spec.book, T, "OPEN_BOOK")
            if st["shares"] > 1e-9:
                holders[spec.book] = st["shares"]
        if not holders:
            self.ledger.set_phase(T, "OPEN_BOOK", "DONE", {"sales": 0})
            return {"status": "DONE", "sales": 0}
        off = self._official(T)
        if not off or off.get("o") is None:
            self.ledger.set_phase(T, "OPEN_BOOK", "RETRY", {"why": "the official open is not known yet"})
            return {"status": "RETRY", "why": "the official open is not known yet"}
        self._keep_official(T, off, "o")
        o = float(off["o"])
        rows = []
        with self.ledger.tx() as con:
            for book, shares in holders.items():
                value = shares * o
                cost = value * engine.SHARES_COST_BP / 1e4
                self.ledger.add_events(con, T, ORD["OPEN_BOOK"], "OPEN_BOOK", book,
                                       [("shares_sold", value - cost, {"shares": shares, "price": o, "cost": cost})])
                ctl = self._before(control(book), T, "OPEN_BOOK")
                per = float(self.spec(book).params["control_cost_per_share"])
                self.ledger.add_events(con, T, ORD["OPEN_BOOK"], "OPEN_BOOK", control(book),
                                       [("control_trade", shares * o - per * shares,
                                         {"delta": -shares, "price": o, "cost": per * shares, "part": "assigned",
                                          "put_shares": ctl["put_shares"]})])
                if self.spec(book).kill_rules_apply:
                    rows.append({"card": self.cfg.card(self.spec(book).card), "shares": shares, "price": o, "cost": cost})
            self.ledger.set_phase(T, "OPEN_BOOK", "DONE", {"sales": len(holders), "open": o}, con=con)
        self.post(T, "OPEN_BOOK", "shares", messages.open_book(_day(T), rows, self.cfg.cards))
        return {"status": "DONE", "sales": len(holders)}

    # ================================================================================================ DECIDE
    def _too_late(self, T, now, when: str) -> bool:
        t = self.time_now(now)
        last = clock.times(T)["DECIDE_LAST"]
        if t <= last:
            return False
        log.warning("%s DECIDE %s at %s, after %s: skipped, nothing booked", _day(T), when, t, last)
        self.skip_decide(T, why=f"it was {t:%H:%M:%S} New York time {when}, after the window's end at {last:%H:%M}")
        return True

    def skip_decide(self, T, why: str | None = None) -> None:
        """A DECIDE that did not run inside its window: the books keep what they hold, nothing is decided for that
        session and it is never decided later; the session is not clean."""
        if self.ledger.phase_status(T, "DECIDE") in FINAL:
            return
        if why is None:
            p = self.ledger.phase(T, "DECIDE")
            err = json.loads(p["detail"] or "{}").get("error") if p else None
            t = clock.times(T)
            why = (f"the decision ran but raised an error ({str(err)[:160]}) and no later run inside the window "
                   "succeeded") if err else \
                f"no run happened between {t['DECIDE']:%H:%M} and {t['DECIDE_LAST']:%H:%M} New York time"
        with self.ledger.tx() as con:
            self.ledger.set_phase(T, "DECIDE", "SKIPPED", {"why": why}, con=con)
            self.ledger.not_clean(T, ["the decision was skipped: " + why], con=con)
        self.alert(T, "skip:DECIDE", "WARNING", f"DECIDE missed on {_day(T)}",
                   f"The decision was skipped: {why}. Nothing was decided that session and every book kept what it "
                   "held. A missed decision is never made late; a put that reaches its expiry is expired or assigned "
                   "at the close.")

    def _bar(self, b) -> dict:
        t = b.get("t")
        t = engine.as_utc(t).isoformat() if not isinstance(t, str) else t
        return {"t": t, **{k: (float(b[k]) if b.get(k) is not None else None) for k in ("o", "h", "l", "c", "v")}}

    def _read_inputs(self, T, now) -> dict:
        """The decision's inputs, read once (section 3): SPY's bars to close - 30 min, the chain (three tries), the
        open puts the chain did not return, and the previous session's T-bill rate."""
        close = cal.session_close(T)
        bars_end = close - clock.REFERENCE_BEFORE_CLOSE
        prev = pd.Timestamp(cal.previous_session(T))
        raw = getattr(self.provider, "responses", None)
        if isinstance(raw, list):
            raw.clear()
        rec = {"version": 1, "session": _day(T), "close": close.isoformat(), "bars_end": bars_end.isoformat(),
               "problems": [], "requests": [], "chain_ok": True}
        bars, err, tries = self._tries(lambda: list(self.provider.spy_minute_bars(T, bars_end)), empty=[])
        rec["requests"].append({"what": "spy_minute_bars", "end": bars_end.isoformat(), "ok": err is None,
                                "tries": tries, "error": err})
        if err is not None:                                           # three tries in all, as for the chain
            rec["problems"].append(f"SPY's bars could not be read after {TRIES} tries ({err[:160]})")
        rec["bars"] = [self._bar(b) for b in bars]
        reference = engine.reference_price(rec["bars"], close)
        rec["reference"] = reference
        rate, asof = self._tbill(prev)
        rec["rate"], rec["rate_asof"], rec["rate_for"] = rate, asof, _day(prev)
        open_puts = set()
        for spec in self.cfg.books:
            put = self._before(spec.book, T, "DECIDE")["put"]
            if put is not None and engine.expiry_session(put["expiry"]) >= T.date():
                open_puts.add(put["symbol"])
        chain, extra = {}, {}
        if reference is not None:
            exp_gte, exp_lte = T.date(), (T + pd.Timedelta(days=CHAIN_DAYS)).date()
            params = {"strike_gte": STRIKE_LOW * reference, "strike_lte": STRIKE_HIGH * reference,
                      "exp_gte": exp_gte.isoformat(), "exp_lte": exp_lte.isoformat()}
            chain, err, tries = self._tries(lambda: self.provider.chain(T, params["strike_gte"], params["strike_lte"],
                                                                        exp_gte, exp_lte))
            rec["requests"].append({"what": "chain", "params": params, "ok": err is None, "tries": tries, "error": err})
            if err is not None:
                rec["chain_ok"] = False
                rec["chain_error"] = f"the chain request failed after {TRIES} tries ({err[:160]})"
                rec["problems"].append(rec["chain_error"])
        else:
            rec["problems"].append("no reference price, so the chain was not requested")
        need = sorted(open_puts - set(chain or {}))
        if need:
            extra, err, tries = self._tries(lambda: self.provider.snapshots(need))
            rec["requests"].append({"what": "snapshots", "symbols": need, "ok": err is None, "tries": tries,
                                    "error": err})
            if err is not None:
                rec["problems"].append(f"the open puts' snapshots failed after {TRIES} tries ({err[:160]})")
        # the decision moment: when the decision's reads have returned (the cards' clarification of 2026-12-05; it was
        # first "when the chain request is sent", which would reject a live quote stamped while the request was in flight)
        moment = self.time_now(now)
        rec["moment"] = moment.isoformat()
        rec["chain"], rec["extra"] = dict(chain or {}), dict(extra or {})
        # every raw response, in order; an options answer's `snapshots` names its symbols (their snapshots, exactly as
        # Alpaca returned them, are stored once, in `chain` and `extra`)
        rec["raw"] = []
        for r in list(getattr(self.provider, "responses", None) or []):
            body = dict(r.get("body") or {})
            if str(r.get("path", "")).startswith("/v1beta1/options/snapshots") and isinstance(body.get("snapshots"), dict):
                body["snapshots"] = sorted(body["snapshots"])
            rec["raw"].append({"path": r.get("path"), "params": r.get("params"), "body": body})
        return rec

    def _store_inputs(self, T, rec: dict) -> tuple[Path, str, dict]:
        """Written whole (scratch file, then a rename), gzipped with no time stamp; returns the path, its sha256 and
        the record as read back from the file (what the decision then uses)."""
        data = json.dumps(rec, sort_keys=True, default=str).encode()
        blob = gzip.compress(data, mtime=0)
        self.paths.inputs.mkdir(parents=True, exist_ok=True)
        path = self.paths.inputs / f"{_day(T)}.json.gz"
        scratch = path.with_name(path.name + ".tmp")
        scratch.write_bytes(blob)
        os.replace(scratch, path)
        self._records.pop(_day(T), None)
        return path, hashlib.sha256(blob).hexdigest(), json.loads(data)

    def _is_checkpoint(self, session) -> bool:
        k = len(clock.sessions_since(self.cfg.first_session, clock.times(session)["close"]))
        return any(k > 0 and k % c.checkpoint_sessions == 0 and k // c.checkpoint_sessions <= c.checkpoints_max
                   for c in self.cfg.cards)

    def _decision_state(self, spec, T, rec: dict) -> engine.BookState:
        """The state decide is given: the book's fold before today's decision, with any put whose expiry session has
        passed dropped (its CLOSE_BOOK may not have run yet), and every reason this book may not sell today."""
        st = self._before(spec.book, T, "DECIDE")
        put = st["put"]
        if put is not None and engine.expiry_session(put["expiry"]) < T.date():
            put = None
        why = []
        card = self.cfg.card(spec.card)
        if not card.matches:
            why.append(f"config/optionsbot.yaml does not match card {card.id} ({card.mismatch})")
        if self.fingerprint_state(card) == "CHANGED":
            why.append(f"the decision code's behaviour changed since card {card.id}'s fingerprint was sealed")
        prev = pd.Timestamp(cal.previous_session(T))
        if prev >= pd.Timestamp(self.cfg.first_session):
            if self.ledger.phase_status(prev, "CLOSE_BOOK") != "DONE":
                why.append(f"the close of {_day(prev)} is not booked yet, so the book's value and kill rules are not "
                           "known")
            elif self._is_checkpoint(prev) and self.ledger.phase_status(prev, "CHECK") != "DONE":
                why.append(f"the forward-test checkpoint of {_day(prev)} has not run yet")
        if st["shares"] > 1e-9 and self.ledger.phase_status(T, "OPEN_BOOK") != "DONE":
            why.append("its assigned shares are not sold yet (the open is not booked)")
        if not rec.get("chain_ok", True):
            why.append(rec.get("chain_error") or "the chain request failed")
        suspended = bool(self.ledger.get_flag(f"suspended:{spec.book}")) if spec.kill_rules_apply else False
        return engine.BookState(cash=st["cash"], put=put, shares=st["shares"], suspended=suspended,
                                no_sale="; ".join(why) or None)

    def _book_decision(self, con, T, spec, state: engine.BookState, d: engine.Decision) -> None:
        buys = [a for a in d.actions if a["side"] == "buy"]
        sales = [a for a in d.actions if a["side"] == "sell"]
        fee_buy = engine.day_fees([{"side": "buy", "n": a["n"], "price": a["price"]} for a in buys], T)["total"] \
            if buys else 0.0
        fee_sale = round(float(d.fees.get("total", 0.0)) - fee_buy, 2)
        rows = []
        for a in buys:
            rows.append(("buy", -a["price"] * engine.MULTIPLIER * a["n"],
                         {"step": a["step"], "symbol": a["symbol"], "n": a["n"], "price": a["price"],
                          "quote_t": a["quote_t"].isoformat()}))
        if buys:
            rows.append(("fee_buy", -fee_buy, {"fees": fee_buy}))
        for a in sales:
            o = engine.parse_occ(a["symbol"])
            rows.append(("sale", a["price"] * engine.MULTIPLIER * a["n"],
                         {"step": "sale", "symbol": a["symbol"], "strike": o.strike, "expiry": o.expiry.isoformat(),
                          "n": a["n"], "price": a["price"], "quote_t": a["quote_t"].isoformat(),
                          "sale_session": _day(T)}))
        if sales or abs(fee_sale) > 1e-9:
            rows.append(("fee_sale", -fee_sale, {"fees": fee_sale, "day": d.fees}))
        if rows:
            self.ledger.add_events(con, T, ORD["DECIDE"], "DECIDE", spec.book, rows)
        self.ledger.put_decision(con, T, spec.book, engine.spec_to_json(spec), engine.state_to_json(state),
                                 engine.decision_to_json(d))

    def decide(self, T, now) -> dict:
        """Read the inputs once, store them, run engine.decide for every book, book the fills."""
        if self.live_clock is not None and self._too_late(T, now, "when the decision was about to start"):
            return {"status": "DONE", "skipped": "too late to start"}
        rec = self._read_inputs(T, now)
        if self.live_clock is not None and self._too_late(T, now, "when its inputs were read"):
            return {"status": "DONE", "skipped": "too late to book"}
        path, sha, stored = self._store_inputs(T, rec)
        inputs = engine.inputs_from_record(stored)
        out, why = {}, []
        decided = {}
        for spec in self.cfg.books:                                  # every book decides before anything is booked
            state = self._decision_state(spec, T, stored)
            decided[spec.book] = (state, engine.decide(spec, state, inputs))
        if self.live_clock is not None and self._too_late(T, now, "when its results were ready to book"):
            return {"status": "DONE", "skipped": "too late to book"}
        if stored.get("rate") is None:
            why.append("no T-bill rate could be read for the previous session")
        elif stored.get("rate_asof"):
            gap = len(cal.sessions(stored["rate_asof"], stored["rate_for"])) - 1
            if gap > STALE_RATE_SESSIONS:                                    # used, and the session flagged
                why.append(f"the T-bill rate is from {stored['rate_asof']}, {gap} sessions before "
                           f"{stored['rate_for']}")
        with self.ledger.tx() as con:
            for spec in self.cfg.books:
                state, d = decided[spec.book]
                self._book_decision(con, T, spec, state, d)
                out[spec.book] = {"actions": len(d.actions), "problems": list(d.problems)}
                if d.problems:
                    why.append(f"failed closed: {spec.book}: " + "; ".join(d.problems))
            self.ledger.put_inputs(con, T, path.name, sha, stored["moment"])
            finished = self.time_now(now)
            self.ledger.set_phase(T, "DECIDE", "DONE", {"moment": stored["moment"], "finished": str(finished),
                                                         "reference": stored.get("reference"), "sha256": sha,
                                                         "books": out, "problems": stored.get("problems")}, con=con)
            if why:
                self.ledger.not_clean(T, why, con=con)
            else:
                self.ledger.ensure_session(T, con=con)
        self._decide_messages(T, decided, stored, inputs)
        return {"status": "DONE", "books": out}

    def _reasons(self, spec, state: engine.BookState, d: engine.Decision, inputs) -> dict:
        out = {"sale": messages.SALE_WORDS.get(spec.params["sale_sessions"], "a sale session")}
        put = state.put
        if put is not None and engine.expiry_session(put["expiry"]) != engine.as_date(inputs.session):
            out["close_out"] = ("SPY's options look adjusted" if inputs.adjusted else
                                "exits only: the book is suspended by its kill rules")
        return out

    def _decide_messages(self, T, decided: dict, stored: dict, inputs) -> None:
        rows = []
        for card in self.cfg.cards:
            state, d = decided[card.id]
            rows.append({"card": card, "actions": d.actions, "fees": d.fees.get("total", 0.0), "problems": d.problems,
                         "notes": d.notes, "put_after": d.put_after,
                         "reasons": self._reasons(self.spec(card.id), state, d, inputs)})
        at = f"{clock.times(T)['DECIDE']:%H:%M}"
        self.post(T, "DECIDE", "decisions", messages.decide(_day(T), at, rows, self.cfg.cards))
        # alerts: one a day for failed-closed books; the causes that last are said when they start
        start_only = ("one contract does not fit", "config/optionsbot.yaml does not match",
                      "the decision code's behaviour changed")
        daily = []
        for spec in self.cfg.books:
            state, d = decided[spec.book]
            nofit = "one contract does not fit" in d.problems
            self._on_start(T, f"nofit:{spec.book}", nofit, "WARNING", f"{spec.book}: one contract does not fit",
                           f"{spec.book} has {messages.money(state.cash)} of cash: not enough to secure one put. It "
                           "sells nothing and its control holds no shares until it fits again.")
            rest = [part for p in d.problems for part in p.split("; ") if not any(part.startswith(x) for x in start_only)]
            if rest:
                daily.append(f"{spec.book}: " + "; ".join(rest))
        for card in self.cfg.cards:
            self._on_start(T, f"config:{card.id}", not card.matches, "ERROR",
                           f"{card.id}: the configuration differs from the card",
                           f"config/optionsbot.yaml does not match card {card.id} ({card.mismatch}). Its books sell "
                           "nothing new (close-outs still run) until the two agree again.")
            self._on_start(T, f"fingerprint:{card.id}", self.fingerprint_state(card) == "CHANGED", "ERROR",
                           f"{card.id}: the decision code changed",
                           f"engine.decide no longer decides card {card.id}'s made-up set as when it was sealed. Its "
                           "books sell nothing new (close-outs still run): a changed rule is a new version.")
        if inputs.adjusted:
            self.alert(T, "adjusted", "ERROR", f"SPY's options look adjusted on {_day(T)}",
                       f"The chain lists the adjusted root(s) {', '.join(inputs.adjusted)} (a split or a special "
                       "distribution). By the cards' rule 10 nothing new is sold and open puts are bought back at a "
                       "usable quote. The owner decides what happens next.")
        if daily:
            self.alert(T, "fail_closed", "WARNING", f"nothing sold by {len(daily)} book(s) on {_day(T)}",
                       "Failed closed (no sale, by the cards' rule 11): " + " | ".join(daily)[:1500])

    # ================================================================================================ CLOSE_BOOK
    def _control_plan(self, spec, T, b_dec: dict, expiry, rec, inputs, c: float) -> dict:
        """The control's re-set (section 5): {"put_target", "put_price", "flag"}. The put part is the open put's
        Black-Scholes exposure, from its stored quote at the decision; the assigned part follows the book's assigned
        shares one for one (the caller trades it). A suspended book's control holds no put part (card O01,
        "Suspension": "the control holds no shares"), even while a buy-back of its put keeps failing."""
        book = spec.book
        ctl = self._before(control(book), T, "CLOSE_BOOK")
        dec = self.ledger.decision(T, book) if rec is not None else None
        out = {"put_target": ctl["put_shares"], "put_price": None, "flag": None}
        open_put = None if expiry is not None else b_dec["put"]
        if spec.kill_rules_apply and self.ledger.get_flag(f"suspended:{book}"):
            if abs(ctl["put_shares"]) < 1e-12:
                out["put_target"] = 0.0
            elif expiry is not None or dec is None:
                out.update(put_target=0.0, put_price=c)              # no decision moment to trade at: the close
            else:
                buys = [a for a in dec["decision"]["actions"] if a["side"] == "buy"]
                ts = buys[-1]["quote_t"] if buys else inputs.moment
                S = self._bar_close(ts)
                if S is None:
                    out["flag"] = f"{book}'s control could not be emptied (no SPY bar at {engine.as_utc(ts):%H:%M} UTC)"
                else:
                    out.update(put_target=0.0, put_price=S)
            return out
        if open_put is None:
            if abs(ctl["put_shares"]) < 1e-12:
                out["put_target"] = 0.0
            elif expiry is not None:
                out.update(put_target=0.0, put_price=c)              # the put ended at the close
            elif dec is not None:
                acts = dec["decision"]["actions"]
                buys = [a for a in acts if a["side"] == "buy"]
                ts = buys[-1]["quote_t"] if buys else inputs.moment
                S = self._bar_close(ts)
                if S is None:
                    out["flag"] = f"{book}'s control could not be re-set (no SPY bar at {engine.as_utc(ts):%H:%M} UTC)"
                else:
                    out.update(put_target=0.0, put_price=S)
        elif dec is not None:
            p = spec.params
            q = inputs.quotes.get(open_put["symbol"])
            why = engine.quote_problem(q, inputs.moment, "buy", 0, float(p.get("quote_max_age_min", 20)))
            rate = inputs.rate
            S = self._bar_close(q["t"]) if why is None else None
            if why is not None:
                out["flag"] = f"{book}'s control kept its shares: its open put's quote was unusable ({why})"
            elif rate is None:
                out["flag"] = f"{book}'s control kept its shares: no T-bill rate"
            elif S is None:
                out["flag"] = f"{book}'s control kept its shares: no SPY bar at the quote's minute"
            else:
                mid = (float(q["bid"]) + float(q["ask"])) / 2.0
                K = float(open_put["strike"])
                Tq = engine.time_to_expiry(q["t"], open_put["expiry"])
                qd = float(p["dividend_yield"])
                sigma = engine.implied_vol(mid, S, K, Tq, float(rate), qd)
                out.update(put_target=engine.put_exposure(S, K, Tq, float(rate), qd, sigma) * engine.MULTIPLIER *
                           int(open_put["n"]), put_price=S, sigma=sigma, S=S)
        return out

    def close_book(self, T, now) -> dict:
        """Expiry and assignment of puts still open on their expiry session, the controls' re-set, marks, interest,
        dividends, daily values, kill rule A, the day's message."""
        if self.ledger.phase_status(T, "DECIDE") not in FINAL:
            return {"status": "RETRY", "why": "DECIDE has not run"}
        prev = pd.Timestamp(cal.previous_session(T))
        first_day = prev < pd.Timestamp(self.cfg.first_session)
        if not first_day and self.ledger.phase_status(prev, "CLOSE_BOOK") != "DONE":
            return {"status": "RETRY", "why": f"the close of {_day(prev)} is not booked yet"}
        if self.ledger.phase_status(T, "OPEN_BOOK") != "DONE":
            return {"status": "RETRY", "why": "OPEN_BOOK has not run"}
        off = self._official(T)
        if not off or off.get("c") is None:
            self.ledger.set_phase(T, "CLOSE_BOOK", "RETRY", {"why": "SPY's official close is not known yet"})
            return {"status": "RETRY", "why": "SPY's official close is not known yet"}
        c = float(off["c"])
        self._resolve_dividends()                                     # earlier ex-dates the daily file now reaches
        record = self._file_dividend(T)                               # None: the daily file does not reach T yet
        div = 0.0 if record is None else record
        self._keep_official(T, off, "c")
        rec = self._record(T) if self.ledger.phase_status(T, "DECIDE") == "DONE" else None
        inputs = engine.inputs_from_record(rec) if rec is not None else None
        if rec is not None:
            rate = rec.get("rate")
        else:
            rate, _asof = self._tbill(prev)
        flags = []
        if rate is None and not first_day:
            flags.append("no T-bill rate: no interest was counted")
        days = (T - prev).days
        night = 0.0 if first_day or rate is None else float(rate) * days / 360.0
        # 1. expiry, and the puts left open
        plan = {}
        for spec in self.cfg.books:
            b = self._before(spec.book, T, "CLOSE_BOOK")
            expiry = None
            if b["put"] is not None and engine.expiry_session(b["put"]["expiry"]) <= T.date():
                expiry = (engine.expiry_outcome(b["put"]["strike"], c), dict(b["put"]))
            plan[spec.book] = {"b": b, "expiry": expiry}
        # 2. marks: one snapshot read for every put still open
        mark_time = clock.times(T)["CLOSE_BOOK"]
        syms = sorted({x["b"]["put"]["symbol"] for x in plan.values() if x["b"]["put"] and x["expiry"] is None})
        quotes = {}
        if syms:
            snaps, err, _ = self._tries(lambda: self.provider.snapshots(syms))
            quotes = engine.listed_quotes(snaps or {})
            if err:
                flags.append(f"the marks could not be read ({err[:120]})")
        # 3. the controls' re-set (reads SPY's bar closes, kept in the ledger)
        for spec in self.cfg.books:
            x = plan[spec.book]
            x["control"] = self._control_plan(spec, T, x["b"], x["expiry"], rec, inputs, c)
        summary = {}
        with self.ledger.tx() as con:
            for spec in self.cfg.books:
                book, x = spec.book, plan[spec.book]
                b, expiry = x["b"], x["expiry"]
                p = spec.params
                events, cash, put, shares = [], b["cash"], b["put"], b["shares"]
                if expiry is not None:
                    outcome, ep = expiry
                    n = int(ep["n"])
                    if outcome == "assigned":
                        flow = -float(ep["strike"]) * engine.MULTIPLIER * n
                        events.append(("assigned", flow, {"symbol": ep["symbol"], "strike": ep["strike"], "n": n,
                                                          "shares": float(engine.MULTIPLIER * n), "close": c}))
                        cash += flow
                        shares += engine.MULTIPLIER * n
                    else:
                        events.append(("expired", 0.0, {"symbol": ep["symbol"], "strike": ep["strike"], "n": n,
                                                        "close": c}))
                    put = None
                    if engine.expiry_session(ep["expiry"]) < T.date():
                        flags.append(f"{book}'s put {ep['symbol']} reached this close after its expiry session")
                base = None if first_day else self._end_of(book, prev)
                if base is not None:
                    interest = engine.night_interest(base["cash"], rate, days) if rate is not None else 0.0
                    if interest:
                        events.append(("interest", interest, {"base": base["cash"], "rate": rate, "days": days}))
                        cash += interest
                    if div and base["shares"] > 1e-9:
                        events.append(("dividend", div * base["shares"], {"per_share": div, "shares": base["shares"]}))
                        cash += div * base["shares"]
                # the mark
                mark, carried = None, False
                if put is not None:
                    q = quotes.get(put["symbol"])
                    usable = (q is not None and engine._finite(q.get("bid")) and engine._finite(q.get("ask"))
                              and 0 <= q["bid"] <= q["ask"] and q["ask"] > 0 and q.get("t") is not None
                              and mark_time - MARK_WINDOW <= q["t"] <= mark_time)
                    if usable:
                        mark = (float(q["bid"]) + float(q["ask"])) / 2.0
                    else:
                        carried = True
                        last = self.ledger.last_mark(book, before=T)
                        mark = float(last["mark"]) if (last and last.get("symbol") == put["symbol"]
                                                       and last["mark"] is not None) else float(put["sale_price"])
                        flags.append(f"{book}'s mark of {put['symbol']} was carried (no usable quote at the close)")
                value = cash - (engine.MULTIPLIER * int(put["n"]) * mark if put is not None else 0.0) + shares * c
                prev_mark = self.ledger.last_mark(book, before=T)
                prev_value = float(prev_mark["value"]) if prev_mark else self.capital(book)
                ret = value / prev_value - 1.0
                if events:
                    self.ledger.add_events(con, T, ORD["CLOSE_BOOK"], "CLOSE_BOOK", book, events)
                self.ledger.put_mark(con, T, book, value, ret, ret - night, cash, shares, mark, carried, c,
                                     put["symbol"] if put else None)
                # the control
                cp = x["control"]
                ctl = self._before(control(book), T, "CLOSE_BOOK")
                if cp.get("flag"):
                    flags.append(cp["flag"])
                cur_assigned = ctl["shares"] - ctl["put_shares"]
                trades = []
                d_assigned = shares - cur_assigned
                d_put = cp["put_target"] - ctl["put_shares"]
                per = float(p["control_cost_per_share"])
                if abs(d_put) > 1e-9 and cp.get("put_price") is not None:
                    trades.append((d_put, float(cp["put_price"]), "put", cp["put_target"]))
                else:
                    d_put = 0.0
                if abs(d_assigned) > 1e-9:
                    trades.append((d_assigned, c, "assigned", ctl["put_shares"] + d_put))
                ccash, cshares = ctl["cash"], ctl["shares"]
                cevents = []
                for delta, price, part, put_shares_after in trades:
                    cost = per * abs(delta)
                    flow = -delta * price - cost
                    cevents.append(("control_trade", flow, {"delta": delta, "price": price, "cost": cost, "part": part,
                                                            "put_shares": put_shares_after,
                                                            **({"sigma": cp.get("sigma"), "S": cp.get("S")}
                                                               if part == "put" and cp.get("sigma") else {})}))
                    ccash += flow
                    cshares += delta
                cbase = None if first_day else self._end_of(control(book), prev)
                if cbase is not None:
                    ci = engine.night_interest(cbase["cash"], rate, days) if rate is not None else 0.0
                    if ci:
                        cevents.append(("interest", ci, {"base": cbase["cash"], "rate": rate, "days": days}))
                        ccash += ci
                    if div and cbase["shares"] > 1e-9:
                        cevents.append(("dividend", div * cbase["shares"], {"per_share": div,
                                                                            "shares": cbase["shares"]}))
                        ccash += div * cbase["shares"]
                if cevents:
                    self.ledger.add_events(con, T, ORD["CLOSE_BOOK"], "CLOSE_BOOK", control(book), cevents)
                cvalue = ccash + cshares * c
                cprev = self.ledger.last_mark(control(book), before=T)
                cprev_value = float(cprev["value"]) if cprev else self.capital(book)
                cret = cvalue / cprev_value - 1.0
                self.ledger.put_mark(con, T, control(book), cvalue, cret, cret - night, ccash, cshares, None, False, c,
                                     None)
                summary[book] = {"put": put, "mark": mark, "carried": carried, "value": value,
                                 "change": value - prev_value, "control_value": cvalue,
                                 "control_change": cvalue - cprev_value, "lead": value - cvalue, "expiry": expiry,
                                 "shares": shares}
            if record is None:                                        # never 0 for good: looked at again later
                self.ledger.set_flag(f"dividend_pending:{_day(T)}", {"since": _day(T)}, con=con)
            else:
                con.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (f"dividend:{_day(T)}", float(record)))
            self.ledger.set_phase(T, "CLOSE_BOOK", "DONE", {"close": c, "dividend": record, "rate": rate,
                                                             "flags": flags}, con=con)
            if flags:
                self.ledger.not_clean(T, flags, con=con)
        if record is not None:
            self._compare_dividend_guess(T, record)
        rows = [{"card": card, **summary[card.id]} for card in self.cfg.cards]
        self.post(T, "CLOSE_BOOK", "close", messages.close_book(_day(T), c, rows, self.cfg.cards))
        for card in self.cfg.cards:
            self._rule_a(self.cfg.book(card.id), T)
        return {"status": "DONE", "close": c}

    # ================================================================================================ kill rules
    def _levels(self, session, book: str, rule: str, levels: dict) -> None:
        """levels: level -> (active, severity, what, body). Each is said when it starts (kill_active flags)."""
        for level, (active, severity, what, body) in levels.items():
            self._on_start(session, f"kill:{book}:{rule}:{level}", active, severity, what, body)

    def rule_a_fall(self, book: str, until=None) -> float:
        """Kill rule A: the fall from the peak of the book's daily value in excess of cash (the cards: kill rules are
        read on the net return in excess of cash), from the start or the owner's last `resume`."""
        base = (self.ledger.get_flag(f"resumed:{book}") or {}).get("base_session")
        marks = [m for m in self.ledger.marks_of(book, until=until) if base is None or m["session"] > base]
        w = [1.0]
        for m in marks:
            w.append(w[-1] * (1.0 + float(m["excess"])))
        return 1.0 - w[-1] / max(w)

    def _rule_a(self, spec, T) -> dict:
        k = self.cfg.card(spec.card).kill["A"]
        fall = self.rule_a_fall(spec.book, until=T)
        self._levels(T, spec.book, "A", {
            "flag": (fall >= k["flag"], "WARNING", f"{spec.book}: kill rule A flag",
                     f"The book is {fall:.1%} below its peak (the flag is at {k['flag']:.0%}). It keeps running."),
            "review": (fall >= k["review"], "ERROR", f"{spec.book}: kill rule A asks the owner",
                       f"The book is {fall:.1%} below its peak (the owner decides at {k['review']:.0%}). It keeps "
                       "running in shadow until he does.")})
        if fall >= k["suspend"] and not self.ledger.get_flag(f"suspended:{spec.book}"):
            why = f"kill rule A: {fall:.1%} below its peak (the suspension is at {k['suspend']:.0%})"
            self.ledger.set_flag(f"suspended:{spec.book}", {"session": _day(T), "why": why})
            self.alert(T, f"suspend:{spec.book}", "ERROR", f"{spec.book} suspended by its kill rules",
                       f"{why}. From the next decision it only buys back its open put and sells nothing, and its "
                       f"control holds no shares, until the owner restarts it (`qlab optionsbot resume --owner-yes "
                       f"{spec.book}`).")
            self.ledger.incident(T, f"suspend:{spec.book}", f"{spec.book} suspended", {"why": why})
        return {"fall": fall}

    def kill_state(self, spec, T) -> dict:
        """Rules C, K and X for a baseline at session T (no alerts): the numbers and the levels reached."""
        card = self.cfg.card(spec.card)
        kc, kk, kx = card.kill["C"], card.kill["K"], card.kill["X"]
        cycles = self.ledger.cycles(spec.book, until=T)
        sessions = cal.sessions(pd.Timestamp(self.cfg.first_session), _s(T))
        out = {"C": {}, "K": None, "X": None, "levels": {}}
        for w, flag_at, review_at in zip(kc["sessions"], kc["flag"], kc["review"]):
            start = sessions[max(0, len(sessions) - int(w))] if len(sessions) else _s(T)
            total = float(sum(c["lead"] for c in cycles if pd.Timestamp(c["end"]) >= start))
            out["C"][int(w)] = total
            out["levels"][f"C{int(w)}:review"] = total < review_at
            out["levels"][f"C{int(w)}:flag"] = total < flag_at and not total < review_at
        costs = [c["cost"] for c in cycles if c["cost"] is not None]
        if len(costs) >= int(kk["cycles"]):
            med = float(np.median(costs[-int(kk["cycles"]):]))
            out["K"] = med
            out["levels"]["K:review"] = med > kk["review"]
            out["levels"]["K:flag"] = med > kk["flag"] and not med > kk["review"]
        checked = [r for r in self.ledger.fill_checks(spec.book) if r["result"] in ("pass", "fail")
                   and r["session"] <= _day(T)]
        latest = checked[-int(kx["fills"]):]
        fails = sum(r["result"] == "fail" for r in latest)
        out["X"] = {"checked": len(latest), "failed": fails}
        out["levels"]["X:review"] = fails > kx["review"]
        out["levels"]["X:flag"] = fails > kx["flag"] and not fails > kx["review"]
        return out

    def _kill_rules(self, spec, T) -> dict:
        card = self.cfg.card(spec.card)
        st = self.kill_state(spec, T)
        kc, kk, kx = card.kill["C"], card.kill["K"], card.kill["X"]
        lv = st["levels"]
        levels = {}
        for w, flag_at, review_at in zip(kc["sessions"], kc["flag"], kc["review"]):
            w = int(w)
            total = st["C"][w]
            levels[f"C{w}:flag"] = (lv[f"C{w}:flag"], "WARNING", f"{spec.book}: kill rule C flag",
                                    f"Its cycle leads over the last {w} sessions sum to {total:+.2%} (the flag is "
                                    f"below {flag_at:+.0%}).")
            levels[f"C{w}:review"] = (lv[f"C{w}:review"], "ERROR", f"{spec.book}: kill rule C asks the owner",
                                      f"Its cycle leads over the last {w} sessions sum to {total:+.2%} (the owner "
                                      f"decides below {review_at:+.0%}).")
        if st["K"] is not None:
            levels["K:flag"] = (lv["K:flag"], "WARNING", f"{spec.book}: kill rule K flag",
                                f"The median cost of its latest {int(kk['cycles'])} cycles is {st['K']:.4%} of the "
                                f"notional (the flag is above {kk['flag']:.4%}).")
            levels["K:review"] = (lv["K:review"], "ERROR", f"{spec.book}: kill rule K asks the owner",
                                  f"The median cost of its latest {int(kk['cycles'])} cycles is {st['K']:.4%} of the "
                                  f"notional (the owner decides on retiring above {kk['review']:.4%}).")
        x = st["X"]
        levels["X:flag"] = (lv["X:flag"], "WARNING", f"{spec.book}: kill rule X flag",
                            f"{x['failed']} of its latest {x['checked']} checked fills failed the fill check (the flag "
                            f"is above {int(kx['flag'])}).")
        levels["X:review"] = (lv["X:review"], "ERROR", f"{spec.book}: kill rule X asks the owner",
                              f"{x['failed']} of its latest {x['checked']} checked fills failed the fill check (the "
                              f"owner decides above {int(kx['review'])}).")
        for name, item in levels.items():
            rule, level = name.split(":")
            self._on_start(T, f"kill:{spec.book}:{rule}:{level}", *item)
        return st

    # ================================================================================================ CHECK
    def self_check(self, T) -> dict:
        """Section 9: the exact replay of every book's decision from the stored inputs file and the stored
        pre-decision state (actions, prices, sizes, fees and cash to the cent, against the booked fills), the inputs
        file's sha256, and look-ahead (no quote used stamped after the moment, no bar read ending after close - 30)."""
        out = {"compared": False, "differences": [], "notes": []}
        if self.ledger.phase_status(T, "DECIDE") != "DONE":
            out["notes"].append("no decision ran, so there is nothing to replay")
            return out
        row = self.ledger.inputs(T)
        if row is None:
            out["differences"].append("the decision's inputs were not recorded")
            return out
        path = self.paths.inputs / Path(row["file"]).name
        if not path.exists():
            out["differences"].append(f"the decision's inputs file {path.name} is missing")
            return out
        blob = path.read_bytes()
        if hashlib.sha256(blob).hexdigest() != row["sha256"]:
            out["differences"].append("the stored inputs file changed since the decision (its sha256 differs)")
            return out
        rec = json.loads(gzip.decompress(blob))
        inputs = engine.inputs_from_record(rec)
        end = engine.as_utc(rec["close"]) - clock.REFERENCE_BEFORE_CLOSE
        late = [b["t"] for b in rec.get("bars") or [] if engine.as_utc(b["t"]) + pd.Timedelta(minutes=1) > end]
        if late:
            out["differences"].append(f"{len(late)} stored bar(s) end after close - 30 min (first {late[0]})")
        for item in self.ledger.decisions(T):
            book = item["book"]
            spec = engine.spec_from_json(item["spec"])
            state = engine.state_from_json(item["state"])
            replay = engine.decide(spec, state, inputs)
            evs = [e for e in self.ledger.events(book, session=T) if e["ord"] == ORD["DECIDE"]]
            booked = [e["data"] for e in evs if e["kind"] in ("buy", "sale")]
            mine = replay.actions
            if [(a["step"], a["symbol"], a["side"], int(a["n"])) for a in mine] != \
                    [(d["step"], d["symbol"], "sell" if d["step"] == "sale" else "buy", int(d["n"])) for d in booked]:
                out["differences"].append(f"{book}: the replay's actions differ from the booked fills")
            elif any(abs(float(a["price"]) - float(d["price"])) >= CENT for a, d in zip(mine, booked)):
                out["differences"].append(f"{book}: the replay's prices differ from the booked fills")
            for d in booked:
                if engine.as_utc(d["quote_t"]) > engine.as_utc(inputs.moment) + engine.CLOCK_ALLOWANCE:
                    out["differences"].append(f"{book}: a fill used a quote stamped after the decision moment")
            fees_booked = -sum(float(e["cash"]) for e in evs if e["kind"] in ("fee_buy", "fee_sale"))
            if abs(fees_booked - replay.fees.get("total", 0.0)) >= CENT:
                out["differences"].append(f"{book}: the replay's fees ({replay.fees.get('total', 0.0):.2f}) differ "
                                          f"from the booked fees ({fees_booked:.2f})")
            stored = item["decision"]
            if any(abs(float(stored["fees"].get(k, 0.0)) - float(replay.fees.get(k, 0.0))) >= CENT
                   for k in set(stored["fees"]) | set(replay.fees)):
                out["differences"].append(f"{book}: the replay's fee items differ from the recorded decision")
            flow = sum(float(e["cash"]) for e in evs)
            if abs((replay.cash_after - state.cash) - flow) >= CENT:
                out["differences"].append(f"{book}: the replay's cash change ({replay.cash_after - state.cash:+.2f}) "
                                          f"differs from the booked one ({flow:+.2f})")
            if abs(float(stored["cash_after"]) - replay.cash_after) >= CENT:
                out["differences"].append(f"{book}: the replay's cash after the decision differs from the record")
        out["compared"] = True
        return out

    def _fill_check(self, T) -> tuple[list[tuple], list[str]]:
        """Section 7: every option fill of the session against the contract's trades from 5 minutes before to 5
        minutes after its quote's time. A sale passes at or below the highest trade, a buy at or above the lowest; no
        trade is "unchecked". It never changes a fill."""
        rows, errors, seen = [], [], {}
        for e in self.ledger.events(session=T):
            if e["ord"] != ORD["DECIDE"] or e["kind"] not in ("buy", "sale") or e["book"].endswith(".control"):
                continue
            d = e["data"]
            qt = engine.as_utc(d["quote_t"])
            key = (d["symbol"], qt)
            if key not in seen:
                try:
                    seen[key] = (self.provider.option_trades(d["symbol"], qt - FILL_WINDOW, qt + FILL_WINDOW), None)
                except FeedError as exc:
                    seen[key] = (None, str(exc)[:200])
            trades, err = seen[key]
            side = "sell" if e["kind"] == "sale" else "buy"
            price = float(d["price"])
            if err is not None:
                rows.append((e["book"], d["symbol"], side, price, "error", None, None, 0))
                errors.append(f"the fill check of {d['symbol']} could not read its trades ({err})")
                continue
            ps = [float(t["p"]) for t in trades or [] if engine._finite(t.get("p"))]
            if not ps:
                result = "unchecked"
            elif side == "sell":
                result = "pass" if price <= max(ps) + 1e-9 else "fail"
            else:
                result = "pass" if price >= min(ps) - 1e-9 else "fail"
            rows.append((e["book"], d["symbol"], side, price, result, min(ps) if ps else None, max(ps) if ps else None,
                         len(ps)))
        return rows, sorted(set(errors))

    def _boundary(self, spec, T) -> dict | None:
        """The cycle boundary at T's decision, if there is one: a decision that ran on a sale session with the book
        all cash after its close-out (before its sale). Values: the book's cash then; the control's cash and shares
        then, the shares at the close of SPY's bar holding the buy-back quote's time (the sale quote's when no put was
        open; the decision moment when neither)."""
        item = self.ledger.decision(T, spec.book)
        if item is None or not engine.is_sale_session(spec.params["sale_sessions"], T):
            return None
        pre = self._before(spec.book, T, "DECIDE")
        evs = [e for e in self.ledger.events(spec.book, session=T) if e["ord"] == ORD["DECIDE"]]
        buys = [e["data"] for e in evs if e["kind"] == "buy"]
        sales = [e["data"] for e in evs if e["kind"] == "sale"]
        if pre["shares"] > 1e-9:
            return None
        if pre["put"] is not None and not any(b["symbol"] == pre["put"]["symbol"] for b in buys):
            return None
        # SPY's dividend of an ex-date that is also the boundary belongs to the cycle that ends here: SPY's price went
        # ex at that morning's open, and the shares held at the previous close earned it (booked at the close)
        div = sum(float(e["cash"]) for e in self.ledger.events(spec.book, session=T)
                  if e["ord"] == ORD["CLOSE_BOOK"] and e["kind"] == "dividend")
        cdiv = sum(float(e["cash"]) for e in self.ledger.events(control(spec.book), session=T)
                   if e["ord"] == ORD["CLOSE_BOOK"] and e["kind"] == "dividend")
        cash = pre["cash"] + sum(float(e["cash"]) for e in evs if e["kind"] in ("buy", "fee_buy")) + div
        rec = self._record(T)
        ts = buys[-1]["quote_t"] if buys else sales[-1]["quote_t"] if sales else (rec or {}).get("moment")
        ctl = self._before(control(spec.book), T, "CLOSE_BOOK")
        if abs(ctl["shares"]) < 1e-12:
            S = None
            cvalue = ctl["cash"] + cdiv
        else:
            S = self._bar_close(ts) if ts else None
            if S is None:
                return {"dropped": f"{spec.book}: no SPY bar at the boundary's moment, so the boundary was dropped"}
            cvalue = ctl["cash"] + cdiv + ctl["shares"] * S
        return {"book_value": cash, "control_value": cvalue, "S": S, "at": str(ts), "sale": sales[-1] if sales else None}

    def _cycle_cost(self, spec, start: str, T, sale: dict | None) -> float | None:
        """Kill rule K's cost of a cycle: (half the quoted spread at the sale + half at the buy-back) x 100 x n + the
        fees of both, over the notional (strike x 100 x n). None when the cycle sold nothing."""
        if not sale:
            return None
        n, strike = int(sale["n"]), float(sale["strike"])
        q = self._quote_at(start, sale["symbol"])
        half = (float(q["ask"]) - float(q["bid"])) / 2.0 if q and q.get("ask") is not None else 0.0
        fees = -sum(float(e["cash"]) for e in self.ledger.events(spec.book, session=start)
                    if e["ord"] == ORD["DECIDE"] and e["kind"] == "fee_sale")
        for e in self.ledger.events(spec.book):
            if not (start < e["session"] <= _day(T)) or e["kind"] != "buy" or e["data"]["symbol"] != sale["symbol"]:
                continue
            qb = self._quote_at(e["session"], sale["symbol"])
            if qb and qb.get("ask") is not None:
                half += (float(qb["ask"]) - float(qb["bid"])) / 2.0
            fees += -sum(float(x["cash"]) for x in self.ledger.events(spec.book, session=e["session"])
                         if x["ord"] == ORD["DECIDE"] and x["kind"] == "fee_buy")
        return (half * engine.MULTIPLIER * n + fees) / (strike * engine.MULTIPLIER * n)

    def _checkpoint(self, card, T) -> dict | None:
        """Section 10, at every 252nd session from the first (at most ten): the t-statistic of the baseline's cycle
        leads (Newey-West) and the neighbours' agreement."""
        k = len(clock.sessions_since(self.cfg.first_session, clock.times(T)["close"]))
        if k == 0 or k % card.checkpoint_sessions or k // card.checkpoint_sessions > card.checkpoints_max:
            return None
        from ..backtest.stats import hac_tstat
        number = k // card.checkpoint_sessions
        years = k / 252.0
        leads = [c["lead"] for c in self.ledger.cycles(card.id, until=T)]
        t = hac_tstat(np.array(leads)) if leads else float("nan")
        t = None if not math.isfinite(t) else float(t)
        per_year = sum(leads) / years
        neighbours = [sum(c["lead"] for c in self.ledger.cycles(b, until=T)) / years for b in card.books[1:]]
        med = float(np.median(neighbours)) if neighbours else 0.0
        agreement = bool(med > 0 and med >= 0.5 * per_year)
        proven = t is not None and t >= card.checkpoint_t and agreement
        retire = []
        if t is not None and t <= RETIRE_T:
            retire.append(f"t is {t:.2f}, at or below {RETIRE_T:.1f}")
        if number == FUTILITY_CHECKPOINT and t is not None and t < 0:
            retire.append("futility: t below 0 at the third checkpoint")
        if number == card.checkpoints_max and not proven:
            retire.append("the last checkpoint passed without proof (not shown)")
        if proven:
            verdict = ("Proof by the card's forward test. The label stays UNPROVEN until the owner decides; nothing "
                       "else changes.")
        elif retire:
            verdict = ("A retire condition: " + "; ".join(retire) + ". Kill rule F: the baseline is suspended (exits "
                       "only) and the owner decides on retiring the card.")
        else:
            verdict = "Not proven yet; the test runs on."
        return {"number": number, "t": t, "cycles": len(leads), "agreement": agreement, "per_year": per_year,
                "neighbours_median": med, "proven": proven, "retire": retire, "verdict": verdict}

    def check(self, T, now) -> dict:
        """The self-check, the fill check, cycles and their leads, kill rules C, K, X, E and F, the forward-test
        checkpoints, and on the week's last session the week's summary."""
        if self.ledger.phase_status(T, "CLOSE_BOOK") != "DONE":
            return {"status": "RETRY", "why": f"CLOSE_BOOK of {_day(T)} is not done yet"}
        prev = pd.Timestamp(cal.previous_session(T))
        if prev >= pd.Timestamp(self.cfg.first_session) and self.ledger.phase_status(prev, "CHECK") != "DONE":
            return {"status": "RETRY", "why": f"CHECK of {_day(prev)} is not done yet (cycles are closed in order)"}
        if _day(T) in self._resolve_dividends():                      # a boundary counts its own ex-date's dividend
            return {"status": "RETRY", "why": f"SPY's dividend of {_day(T)} is not in the lab's daily file yet"}
        why = []
        sc = self.self_check(T)
        if sc["differences"]:
            why.append("the self-check found a difference: " + "; ".join(sc["differences"])[:300])
        fills, errors = self._fill_check(T)
        why += errors
        bounds = {}
        for spec in self.cfg.books:
            b = self._boundary(spec, T)
            if b and b.get("dropped"):
                why.append(b["dropped"])
                b = None
            bounds[spec.book] = b
        cycles_made, points = {}, {}
        with self.ledger.tx() as con:
            for book, symbol, side, price, result, low, high, n in fills:
                self.ledger.put_fill_check(con, T, book, symbol, side, price, result, low, high, n)
            for spec in self.cfg.books:
                b = bounds[spec.book]
                if b is None:
                    continue
                last = self.ledger.last_boundary(spec.book, T)
                self.ledger.put_boundary(con, spec.book, T, b["book_value"], b["control_value"],
                                         {"S": b["S"], "at": b["at"], "sale": b["sale"]})
                if last is not None:
                    book_ret = b["book_value"] / float(last["book_value"]) - 1.0
                    control_ret = b["control_value"] / float(last["control_value"]) - 1.0
                    cost = self._cycle_cost(spec, last["session"], T, last["detail"].get("sale"))
                    self.ledger.put_cycle(con, spec.book, last["session"], T, book_ret, control_ret,
                                          book_ret - control_ret, cost, {"start_values": [last["book_value"],
                                                                                         last["control_value"]],
                                                                        "end_values": [b["book_value"],
                                                                                       b["control_value"]]})
                    cycles_made[spec.book] = book_ret - control_ret
            retired = {}
            for card in self.cfg.cards:                                  # after the cycles: the day's own counts
                pt = points[card.id] = self._checkpoint(card, T)
                if pt is not None:
                    self.ledger.put_checkpoint(con, card.id, pt["number"], T, pt["t"], pt["cycles"], pt["agreement"],
                                               "proven" if pt["proven"] else "retire" if pt["retire"] else "running",
                                               pt)
                    if pt["retire"] and not self.ledger.get_flag(f"suspended:{card.id}"):
                        # kill rule F: the suspension commits with the checkpoint, so no stop in between can lose it
                        retired[card.id] = "kill rule F: " + "; ".join(pt["retire"])
                        self.ledger.set_flag(f"suspended:{card.id}", {"session": _day(T), "why": retired[card.id]},
                                             con=con)
            self.ledger.set_phase(T, "CHECK", "DONE", {"self_check": sc, "fill_checks": len(fills),
                                                        "cycles": cycles_made}, con=con)
            if why:
                self.ledger.not_clean(T, why, con=con)
            else:
                self.ledger.ensure_session(T, con=con)
        if sc["differences"]:
            self.alert(T, "check:mismatch", "WARNING", f"self-check: the decision of {_day(T)} differed from its replay",
                       "; ".join(sc["differences"])[:800] + ". The decision is not a function of its stored inputs and "
                       "state (a bug), or the ledger or the file changed. Recorded for the improvement bank; the "
                       "session does not count as clean.")
            self.ledger.incident(T, "check:mismatch", "the decision differed from its exact replay", sc)
        if errors:
            self.alert(T, "fill_check:error", "WARNING", f"fill check incomplete on {_day(T)}",
                       "; ".join(errors)[:600] + ". The fills stand; the session does not count as clean.")
        for card in self.cfg.cards:
            self._kill_rules(self.cfg.book(card.id), T)
            pt = points[card.id]
            if pt is None:
                continue
            self.post(T, "CHECK", f"checkpoint:{card.id}", messages.checkpoint(_day(T), card, pt["number"], pt,
                                                                               self.cfg.cards))
            if card.id in retired:
                why_f = retired[card.id]
                self.alert(T, f"suspend:{card.id}", "ERROR", f"{card.id} suspended: a retire condition",
                           f"{why_f}. Exits only until the owner decides (`qlab optionsbot resume --owner-yes "
                           f"{card.id}` restarts it).")
                self.ledger.incident(T, f"retire:{card.id}", f"{card.id}: a retire condition", pt)
        if self._week_ends(T):
            self.post(T, "CHECK", "week", messages.weekly(_day(T), self._week_summary(T), self.cfg.cards))
        return {"status": "DONE", "self_check": not sc["differences"], "fills": len(fills)}

    @staticmethod
    def _week_ends(T) -> bool:
        nxt = pd.Timestamp(cal.next_session(_s(T)))
        return tuple(nxt.isocalendar())[:2] != tuple(_s(T).isocalendar())[:2]

    def _week_summary(self, T) -> dict:
        books = {}
        for spec in self.cfg.books:
            card = self.cfg.card(spec.card)
            m, cm = self.ledger.mark(T, spec.book), self.ledger.mark(T, control(spec.book))
            cyc = self.ledger.cycles(spec.book, until=T)
            costs = [c["cost"] for c in cyc if c["cost"] is not None]
            label = card.neighbors[int(spec.book.split(".n")[-1]) - 1][0] if ".n" in spec.book else "baseline"
            books[spec.book] = {"card": spec.card, "label": label, "start": self.capital(spec.book),
                                "value": float(m["value"]) if m else self.capital(spec.book),
                                "control_value": float(cm["value"]) if cm else self.capital(spec.book),
                                "cycles": len(cyc), "lead_sum": float(sum(c["lead"] for c in cyc)),
                                "median_cost": float(np.median(costs)) if costs else None,
                                "control_costs": self.control_costs(spec.book, T),
                                "below_intrinsic": self.below_intrinsic(spec.book, T)}
        fills, near, kill = {}, {}, {}
        for card in self.cfg.cards:
            fills[card.id] = self._fill_counts(card.books[:1])
            near[card.id] = {**self._fill_counts(card.books[1:]), "books": len(card.books) - 1}
            kill[card.id] = [f"rule {n.split(':')[2]}, {n.split(':')[3]} since {v['since']}"
                             for n, v in self.ledger.flags(f"kill:{card.id}:").items() if v]
        return {"books": books, "fills": fills, "neighbour_fills": near, "kill": kill, "clean": self.ledger.clean_counts(),
                "suspended": [c.id for c in self.cfg.cards if self.ledger.get_flag(f"suspended:{c.id}")],
                "spy": self._spy_summary(T)}

    def _fill_counts(self, books) -> dict:
        """The fill checks of these books so far, by result."""
        counts = {"pass": 0, "fail": 0, "unchecked": 0, "error": 0}
        for book in books:
            for r in self.ledger.fill_checks(book):
                counts[r["result"]] = counts.get(r["result"], 0) + 1
        return counts

    def _spy_summary(self, T) -> dict | None:
        """SPY over the week and since the bot's first close (card O01's forward-test table lists SPY beside the
        books): official closes the bot read, price only."""
        closes = self.ledger.closes()
        day = _day(T)
        if day not in closes:
            return None
        days = sorted(d for d in closes if d <= day)
        week = [s for s in cal.sessions(_s(T) - pd.Timedelta(days=7), _s(T))
                if tuple(s.isocalendar())[:2] == tuple(_s(T).isocalendar())[:2]]
        before = [d for d in days if d < _day(week[0])]
        start = before[-1] if before else days[0]
        return {"close": closes[day], "first": days[0], "first_close": closes[days[0]], "week_from": start,
                "week_from_close": closes[start]}

    def control_costs(self, book: str, until=None) -> dict:
        """O01, "The coin-flip twin": the control pays half a cent a share; the comparison is also reported with the
        control at the lab's 1.5 bp and at zero cost, as description only. Its trading costs so far at each rate (the
        lead at another rate is the lead plus the difference; interest on the difference is left out)."""
        out = {"half_cent": 0.0, "bp_1_5": 0.0, "zero": 0.0}
        for e in self.ledger.events(control(book), until=(_day(until), ORD["CHECK"]) if until else None,
                                    inclusive=True):
            if e["kind"] == "control_trade":
                out["half_cent"] += float(e["data"]["cost"])
                out["bp_1_5"] += abs(float(e["data"]["delta"])) * float(e["data"]["price"]) * 1.5e-4
        return out

    def below_intrinsic(self, book: str, until=None) -> int:
        """The cards' rule 10: how many decisions found the open put's stored bid below its intrinsic value (strike -
        reference), the condition under which a holder would exercise early. Counted and reported; never simulated."""
        q = "SELECT decision FROM decisions WHERE book=?" + (" AND session<=?" if until else "")
        rows = self.ledger.con.execute(q, (book, _day(until)) if until else (book,)).fetchall()
        return sum("bid below intrinsic" in (json.loads(r["decision"]).get("notes") or []) for r in rows)

    # ================================================================================================ status
    def resume(self, book: str, owner_yes: bool, now=None) -> tuple[bool, str]:
        """`qlab optionsbot resume --owner-yes BOOK`: lifts a suspension; kill rule A's peak restarts from that day
        (its last daily value); rule C keeps the whole record."""
        if book not in [c.id for c in self.cfg.cards]:
            return False, f"refused: {book} is not a baseline (only O01 and O02 can be suspended)"
        s = self.ledger.get_flag(f"suspended:{book}")
        if not s:
            return False, f"{book} is not suspended"
        if not owner_yes:
            return False, (f"{book} is suspended since {s['session']} ({s['why']}); refused: pass --owner-yes only "
                           "when the owner has said to restart it")
        last = self.ledger.last_mark(book)
        base = last["session"] if last else None
        self.ledger.set_flag(f"suspended:{book}", None)
        self.ledger.set_flag(f"resumed:{book}", {"after": s, "at": str(clock.as_ny(now)), "base_session": base})
        for name in self.ledger.flags(f"kill:{book}:A:"):
            self.ledger.set_flag(name, None)
        return True, (f"{book} resumed (it was suspended since {s['session']}); it sells again from its next sale "
                      f"session; kill rule A's peak restarts from {base or 'the start'}, rule C keeps the whole record")

    def status(self) -> dict:
        books = []
        for book in self.books():
            st = self.book_state(book)
            cyc = self.ledger.cycles(book) if not book.endswith(".control") else []
            books.append({"book": book, "cash": st["cash"], "put": st["put"], "shares": st["shares"],
                          "value": st["value"], "suspended": st["suspended"], "cycles": len(cyc),
                          "lead_sum": float(sum(c["lead"] for c in cyc)),
                          "below_intrinsic": self.below_intrinsic(book) if not book.endswith(".control") else 0})
        return {"stage": self.cfg.stage, "first_session": _day(self.cfg.first_session) if self.cfg.first_session is not None
                else None,
                "cards": [{"id": c.id, "title": c.title, "matches": c.matches, "mismatch": c.mismatch,
                           "fingerprint": self.fingerprint_state(c), "checkpoint_t": c.checkpoint_t}
                          for c in self.cfg.cards],
                "books": books, "phases": self.ledger.phases(12), "alerts": self.ledger.alerts(limit=10),
                "clean": self.ledger.clean_counts(),
                "suspended": {c.id: self.ledger.get_flag(f"suspended:{c.id}") for c in self.cfg.cards
                              if self.ledger.get_flag(f"suspended:{c.id}")},
                "kill": {c.id: sorted(n for n, v in self.ledger.flags(f"kill:{c.id}:").items() if v)
                         for c in self.cfg.cards},
                "checkpoints": self.ledger.checkpoints(), "incidents": len(self.ledger.incidents())}


def format_status(st: dict) -> str:
    lines = [f"Options bot: stage {st['stage'].upper()} (PAPER: no orders), first session {st['first_session']}"]
    if not st["cards"]:
        lines.append("No cards configured: the bot is idle.")
    for c in st["cards"]:
        lines.append(f"  card {c['title']}: decision code {c['fingerprint']}; configuration "
                     f"{'matches its card' if c['matches'] else 'DIFFERS from its card: ' + str(c['mismatch'])}; "
                     f"proof needs t of {c['checkpoint_t']:.2f} at a checkpoint")
    cl = st.get("clean") or {}
    lines.append(f"Clean sessions: {cl.get('clean', 0)} of {cl.get('sessions', 0)}, {cl.get('clean_in_a_row', 0)} in a row")
    for book, s in (st.get("suspended") or {}).items():
        lines.append(f"SUSPENDED {book} since {s['session']}: {s['why']}. Exits only until the owner restarts it.")
    for b in st["books"]:
        put = b["put"]
        held = (f"{put['n']} {messages.contract(put['symbol'])}" if put else
                f"{b['shares']:,.2f} shares" if b["shares"] else "no put")
        extra = (f", {b['cycles']} cycle(s), lead {b['lead_sum']:+.3%}, bids below intrinsic {b['below_intrinsic']}"
                 if not b["book"].endswith(".control") else "")
        lines.append(f"  {b['book']}: value {messages.money(b['value'])}, cash {messages.money(b['cash'])}, {held}{extra}")
    for card, names in (st.get("kill") or {}).items():
        for n in names:
            lines.append(f"  kill rule active, {card}: {n.split(':', 2)[2]}")
    for cp in st.get("checkpoints") or []:
        t = "n/a" if cp["t"] is None else f"{cp['t']:.2f}"
        lines.append(f"  checkpoint {cp['number']} of {cp['card']} ({cp['session']}): t {t}, {cp['result']}")
    if st.get("incidents"):
        lines.append(f"Incidents recorded: {st['incidents']}")
    if st["phases"]:
        lines.append("Last phases:")
        lines += [f"  {p['session']} {p['phase']}: {p['status']}" for p in st["phases"]]
    if st["alerts"]:
        lines.append("Last alerts:")
        lines += [f"  {a['session']} {a['severity']}: {a['title']}" for a in st["alerts"]]
    return "\n".join(lines)


# ==================================================================================================== entry points
def tick_hook(now, notifier, live_clock=None, deadline: float | None = None, root: Path | None = None) -> dict:
    """Whatever phase is due (the options bot's own run, qlab.optionsbot.runner.run, calls this under the bot's lock
    and time budget)."""
    from .config import load
    cfg = load()
    if not cfg.books:
        return {"idle": True}
    bot = OptionsBot(cfg, BotPaths(Path(root)) if root is not None else BotPaths.live(), notifier,
                     AlpacaProvider(feed=cfg.feed))
    try:
        return bot.run_due(now, live_clock=live_clock, deadline=deadline)
    finally:
        bot.close()
