"""The stack bot's run (BOT-SPEC section 6.3): one run per session, after the close. PAPER ONLY, SHADOW ONLY.

A run starts with the latest due session t and does, each step idempotent (a step already done is skipped):
  1. look: the config, problems(cfg), the label (var/lab.db, read-only);
  2. data: everything through t is stored (the provider), and the live data over [history_from, t+1] are built;
  3. decide, when t is a decision day, the run started before decision_deadline(t), the decision inputs are complete
     and problems(cfg) is empty: the sleeves' decisions on the decision's window, its stored inputs, the control's
     draws (with the generator's state), and the exact replay from the stored file; at the first run, the decisions in
     force instead;
  4. decisions that can no longer be made: SKIPPED (no run tried before the deadline) or FAILED (a run tried with
     incomplete inputs; or the fund inputs were still missing at the fund cutoff); their sleeves carry;
  5. book every session from the first unbooked one to t, oldest first, both books, when its book inputs are complete
     (after the whole path is recomputed and any restatement booked);
  6. queue the targets in force at t+1 against H(t);
  7. checks: the stored-data replay of earlier decision days, revisions, the vendor check, reconciliation and the
     engine identity of the sessions booked, the clean verdicts, the kill levels and the twelve-month notice;
  8. prune the stored inputs beyond the last 20 decision days.
No step starts after the soft budget; the next run continues from that step. Nothing here places an order or sends a
message: the bot has no order code and no notifier.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config as lab_config
from ..stockbot import feed
from . import book, checks, clock, control, data as data_mod, decide as decide_mod, messages
from . import config as config_mod
from .ledger import Ledger

BOOKS = book.BOOKS
EPS = 1e-12
FUND_REASONS = {"NO_DECISION_FUND", "NO_DECISION_SECTORS"}     # the inputs that wait for the fund cutoff (item 2)
RESTATED_FROM = 0.01            # dollars: a smaller restatement is kept in the ledger and not said on the line (B051)
MONTH_END_RECORDS = 12


def default_root() -> Path:
    """var/stackbot under the project home as it is now."""
    return lab_config.VAR / "stackbot"


def _d(s) -> str:
    return f"{pd.Timestamp(s):%Y-%m-%d}"


def _iso(ts) -> str:
    return clock.as_ny(ts).isoformat()


def _hhmm(ts) -> str:
    return f"{clock.as_ny(ts):%H:%M}"


class StackBot:
    """StackBot(cfg, root, provider, *, costs=None, readonly=False, positions_only=False). With positions_only it runs
    the position path only (decisions, choice sets, control draws, held weights): the only way it may run on stored
    research data (rule R5); the config's start check is then skipped."""

    def __init__(self, cfg: config_mod.StackConfig, root, provider, *, costs=None, readonly: bool = False,
                 positions_only: bool = False):
        if cfg is None:
            raise config_mod.StackConfigError("config/stackbot.yaml is not in place")
        if not positions_only:
            config_mod.check_start(cfg)
        self.cfg = cfg
        self.root = Path(root)
        self.provider = provider
        self.positions_only = bool(positions_only)
        self.readonly = bool(readonly)
        self.led = Ledger(self.root / "state.db", readonly=readonly)
        self.cache = feed.BotCache(self.root / "cache")
        self.top200_live = self.root / "top200_live.csv"
        self.inputs_dir = self.root / "inputs"
        self.days_dir = self.root / "days"
        self._costs = costs
        self._top = None
        self._params = None
        self._tickers = None
        self.last_refresh_error = None
        self.notes: list[str] = []

    def close(self) -> None:
        self.led.close()

    # ------------------------------------------------------------------------------------------ lookups
    def params(self) -> dict:
        if self._params is None:
            self._params = self.cfg.params()
        return self._params

    def strategy(self):
        return decide_mod.make_strategy(self.params())

    def costs(self):
        return self._costs if self._costs is not None else book.lab_costs()

    def top(self) -> pd.DataFrame:
        if self._top is None:
            from ..data import stocks
            top = stocks.top200()
            live = feed.load_live_top(self.top200_live)
            if live is not None and len(live):
                top = pd.concat([top, live[~live["month"].astype(str).isin(set(top["month"].astype(str)))]],
                                ignore_index=True)
            self._top = top
        return self._top

    def reset_top(self) -> None:
        self._top = None

    def universe_keys(self, session) -> set:
        month = f"{pd.Timestamp(session):%Y-%m}"
        top = self.top()
        return set(top.loc[top["month"].astype(str) == month, "key"])

    def tickers(self) -> dict:
        if self._tickers is None:
            try:
                from ..data import stocks
                t = stocks.spells()
                self._tickers = dict(zip(t["key"], t["ticker"]))
            except Exception:  # noqa: BLE001 - made-up keys in tests
                self._tickers = {}
        return self._tickers

    def ticker(self, key: str) -> str:
        return self.tickers().get(key, key.split("_")[0])

    def held_or_decided(self) -> set:
        """Keys either book holds at its last booked session, keys queued for the next open, and the legs of each
        sleeve's latest decision in either book."""
        out = set()
        for b in BOOKS:
            marks = self.led.marks(b)
            if marks:
                out |= set(self.led.held(b, marks[-1]["session"]))
        for r in self.led._rows("SELECT DISTINCT key FROM queued WHERE session=(SELECT MAX(session) FROM queued)"):
            out.add(r["key"])
        latest: dict = {}
        for d in self.led.decisions():
            latest[(d["book"], d["sleeve"])] = d
        for d in latest.values():
            out |= set(d["long"]) | set(d["short"])
        return out

    def wanted_keys(self, t) -> set:
        """The keys whose data the run of t downloads (7.3): t's month list, t+1's on a month-end, and every key held,
        queued or in a sleeve's latest decision in either book."""
        keys = set(self.universe_keys(t))
        if clock.is_month_end(t):
            keys |= self.universe_keys(clock.next_session(t))
        return keys | self.held_or_decided()

    # ------------------------------------------------------------------------------------------ the run
    def run(self, now, deadline: float | None = None, started=None) -> dict:
        """One run at `now` (New York): everything due for the latest due session. `deadline` is the soft budget's end
        (time.monotonic()); `started` the run's start (decides whether a decision may still be made)."""
        now = clock.as_ny(now)
        started = clock.as_ny(started) if started is not None else now
        self.notes = []
        quiet = clock.may_start(now)
        if quiet:                                   # the forbidden interval: no work and no record, whoever called
            return {"quiet": quiet}
        t = clock.latest_due_session(now)
        first_session = self._first_session()
        if t < first_session:
            return {"idle": f"the latest due session {_d(t)} is before the start ({_d(first_session)})"}
        meta = self.led.meta()
        row = self.led.session(t)
        if meta.get("first_run") and not self._due_steps(t, now, meta, row):
            return {"session": _d(t), "complete": True}        # nothing downloaded, nothing written (the lead's ruling)
        if not meta.get("first_run") and (row or {}).get("decide_status") == "FAILED":
            return {"session": _d(t), "first_run": "failed", "why": row.get("decide_error")}
        if hasattr(self.provider, "begin_run"):
            self.provider.begin_run(t)
        self._run_id = self._start_run(t, started)
        try:
            probs = config_mod.problems(self.cfg)
            if not self.led.meta().get("first_run"):
                out = self._first_run(t, now, started, deadline, probs)
            else:
                out = self._run(t, now, started, deadline, probs)
            self._finish_run(out, None)
            return out
        except BaseException as exc:
            with self.led.tx() as con:
                self.led.ensure_session(con, t, "SP06" in clock.deciding_sleeves(t), "N2" in clock.deciding_sleeves(t))
                self.led.update_session(con, t, last_error=messages.reason("RUN_ERROR", d=_d(t), error=data_mod._short(
                    f"{type(exc).__name__}: {exc}")))
            self._finish_run({"session": _d(t)}, f"{type(exc).__name__}: {str(exc)[:300]}")
            raise

    def _first_session(self) -> pd.Timestamp:
        s = pd.Timestamp(self.cfg.start).normalize()
        return s if cal.is_session(s) else clock.next_session(s)

    def _start_run(self, t, started) -> int:
        with self.led.tx() as con:
            cur = con.execute("INSERT INTO runs (pid, started, session) VALUES (?, ?, ?)",
                              (os.getpid(), _iso(started), _d(t)))
            return int(cur.lastrowid)

    def _finish_run(self, out: dict, error: str | None) -> None:
        try:
            with self.led.tx() as con:
                con.execute("UPDATE runs SET finished=?, steps=?, result=?, error=? WHERE id=?",
                            (pd.Timestamp.now(tz=clock.NY).isoformat(), json.dumps(self.notes)[:4000],
                             json.dumps(out, default=str)[:4000], error, self._run_id))
        except Exception:  # noqa: BLE001 - the run's record is best-effort
            pass

    def _budget_left(self, deadline) -> bool:
        return deadline is None or time.monotonic() < float(deadline)

    # ------------------------------------------------------------------------------------------ the first run (6.5)
    def _first_run(self, t, now, started, deadline, probs) -> dict:
        deciding = clock.deciding_sleeves(t)
        with self.led.tx() as con:
            self.led.ensure_session(con, t, "SP06" in deciding, "N2" in deciding, first_run=True)
            row = self.led.session(t)
            self.led.update_session(con, t, attempts=int(row["attempts"] or 0) + 1, last_attempt=_iso(now),
                                    problems=json.dumps(probs))
        row = self.led.session(t)
        if row.get("decide_status") == "FAILED":        # failed at its fund cutoff: the start moves to the next session
            return {"session": _d(t), "first_run": "failed", "why": row.get("decide_error")}
        if started >= clock.decision_deadline(t):
            return {"session": _d(t), "first_run": "too late for this session's decisions"}
        me, we = self._in_force_days(t)
        own = bool(deciding) and t in (me, we)          # the first run makes t's own decision too
        past_cutoff = own and clock.as_ny(now) >= clock.fund_cutoff(t)
        if past_cutoff and row.get("fund_wait"):         # its fund inputs were seen missing: never decided after 16:55
            return self._fail_first_run(t, now, deciding)
        history_from = clock.session_back(min(me, we), data_mod.HISTORY_PAD)
        res = self.provider.refresh(self, t, now, first=True)
        errors = list(res.get("errors") or [])
        self.last_refresh_error = errors[0] if errors else None
        self.notes.append(f"data {_d(t)}: {res.get('requests', 0)} requests, {len(errors)} errors")
        try:
            live = self.provider.live_data(self, t, history_from)
        except Exception as exc:  # noqa: BLE001 - (d): the live data could not be built
            why = messages.reason("NOT_BOOKED_PANEL", error=data_mod._short(f"{type(exc).__name__}: {exc}"))
            self._record_wait(t, now, why, data_status="ERROR")
            return {"session": _d(t), "first_run": "waiting", "why": why}
        days = sorted({me, we})
        reasons = []
        own_fund = False
        rep = self._report(t, live, now, None)
        reasons += [r for _, r in rep.book_reasons()]
        if res.get("list_error"):
            rep.list_error = res["list_error"]
        for d in days:
            drep = self._look_back(self._report(d, live, now, None, book_part=False), live)
            if res.get("list_error") and d == t:
                drep.list_error = res["list_error"]
            pairs = drep.decision_reasons(d == me, d == we)
            own_fund = own_fund or (d == t and any(n in FUND_REASONS for n, _ in pairs))
            reasons += [r for _, r in pairs]
            if d == we and drep.volume_gaps:
                reasons.append(messages.reason("NO_DECISION_VOLUME", what=messages.missing("volume", drep.volume_gaps,
                                                                                         "funds")))
        if own_fund and past_cutoff:
            return self._fail_first_run(t, now, deciding)
        if rep.blank:
            reasons.append(messages.REASONS["NO_DECISION_BLANK"])
        reasons += list(probs)
        share = None
        if we in days:
            share = self.provider.share_basis(self, we, live)
            if not share.get("ok", True):
                bad = next((x for x in share.get("splits", []) if not x.get("ok")), {})
                reasons.append(messages.reason("NO_DECISION_SHARE_BASIS", fund=bad.get("fund", "?"),
                                               split=bad.get("split", "?")))
        self._record_data_day(t, live, rep, now)
        if reasons:
            self._record_wait(t, now, reasons[0], data_status="DONE" if not errors else "ERROR", tried=True,
                              fund_wait=own_fund)
            return {"session": _d(t), "first_run": "waiting", "why": reasons[0]}
        self._record_wait(t, now, None, tried=True)
        strategy = self.strategy()
        made = []
        for d in days:
            sleeves = tuple(s for s in clock.SLEEVES if (d == me and s in clock.MONTHLY) or (d == we and s == "N2"))
            made.append(self._decide(strategy, live, d, sleeves, now, first_run=True))
        first_trade = clock.next_session(t)
        with self.led.tx() as con:
            self.led.set_meta(con, first_run=_d(t), first_trade=_d(first_trade), history_from=_d(history_from),
                              card=self.cfg.card, card_sha=self.cfg.card_sha256, fingerprint=self.cfg.fingerprint,
                              start=_d(self.cfg.start), capital=self.cfg.capital,
                              control_seed=json.dumps(list(self.cfg.control_seed)), created=_iso(now),
                              in_force=json.dumps([_d(d) for d in days]), positions_only=int(self.positions_only))
            self.led.update_session(con, t, decide_status="DONE", decided_at=_iso(now), data_status="DONE",
                                    book_status="NONE", last_error=None, decide_error=None,
                                    decide_detail=json.dumps({s: "DONE" for m in made for s in m}))
        live_paths = self._paths(live, t, money=False)
        self._queue(t, live, live_paths)
        self._vendor(t, now, first=True)
        self._verdicts(now)
        self.notes.append(f"first run {_d(t)}: decisions of {', '.join(_d(d) for d in days)} in force; first trade "
                          f"{_d(first_trade)}")
        return {"session": _d(t), "first_run": "done", "in_force": [_d(d) for d in days],
                "first_trade": _d(first_trade)}

    def _record_wait(self, t, now, why: str, data_status: str | None = None, tried: bool = False,
                     fund_wait: bool = False) -> None:
        with self.led.tx() as con:
            vals = {"last_error": why}
            if data_status:
                vals["data_status"] = data_status
            if tried:
                row = self.led.session(t) or {}
                vals["decide_tries"] = int(row.get("decide_tries") or 0) + 1
                vals["decide_error"] = why
            if fund_wait:
                vals["fund_wait"] = 1
            self.led.update_session(con, t, **vals)

    def _in_force_days(self, t) -> tuple[pd.Timestamp, pd.Timestamp]:
        """The first run's decision days in force at t+1: the latest month-end and week-end at or before t, passing over
        a decision day whose decision failed at its fund cutoff (an earlier first run's), as a failed decision carries
        the previous one (8.4)."""
        me, we = clock.latest_month_end(t), clock.latest_week_end(t)
        while (self.led.session(me) or {}).get("decide_status") == "FAILED":
            me = clock.latest_month_end(clock.previous_session(me))
        while (self.led.session(we) or {}).get("decide_status") == "FAILED":
            we = clock.latest_week_end(clock.previous_session(we))
        return me, we

    def _fail_first_run(self, t, now, deciding) -> dict:
        """The first run of a decision day whose fund inputs missed the cutoff (the lead's item 2; review SHOULD FIX 5):
        no decision of t, ever; the first run moves to the next session (6.5), whose decisions in force pass over t."""
        cut = clock.fund_cutoff(t)
        why = messages.reason("FAILED", HH_MM=_hhmm(cut), d=_d(t))
        with self.led.tx() as con:
            self.led.update_session(con, t, decide_status="FAILED", decide_error=why, last_error=why, fund_wait=1,
                                    decide_detail=json.dumps({s: "FAILED" for s in deciding}))
            self.led.incident(con, t, "first_run:cutoff", {"why": why}, _iso(now))
        self.notes.append(f"first run {_d(t)} FAILED at the fund cutoff ({_hhmm(cut)}); it moves to the next session")
        return {"session": _d(t), "first_run": "failed", "why": why}

    # ------------------------------------------------------------------------------------------ an ordinary run
    def _run(self, t, now, started, deadline, probs) -> dict:
        self._held_now = None
        meta = self.led.meta()
        f = pd.Timestamp(meta["first_run"])
        ft = pd.Timestamp(meta["first_trade"])
        hf = pd.Timestamp(meta["history_from"])
        out = {"session": _d(t), "booked": [], "decided": [], "skipped": [], "failed": []}
        with self.led.tx() as con:
            for s in clock.sessions_between(clock.next_session(f), t):
                dec = clock.deciding_sleeves(s)
                self.led.ensure_session(con, s, "SP06" in dec, "N2" in dec)
            row = self.led.session(t)
            self.led.update_session(con, t, attempts=int(row["attempts"] or 0) + 1, last_attempt=_iso(now),
                                    problems=json.dumps(probs))
        # 2. data
        errors, list_error = [], None
        if self._budget_left(deadline):
            res = self.provider.refresh(self, t, now, first=False)
            errors = list(res.get("errors") or [])
            self.last_refresh_error = errors[0] if errors else None
            self.notes.append(f"data {_d(t)}: {res.get('requests', 0)} requests, {len(errors)} errors")
            with self.led.tx() as con:
                self.led.update_session(con, t, data_status="DONE" if not errors else "ERROR")
            list_error = res.get("list_error")
        else:
            return {**out, "stopped": "soft budget (before the data step)"}
        live, panel_error = None, None
        try:
            live = self.provider.live_data(self, t, hf)
        except Exception as exc:  # noqa: BLE001 - (d)
            panel_error = f"{type(exc).__name__}: {exc}"
        # 3. decide t
        dec_t = clock.deciding_sleeves(t)
        rep_t = self._look_back(self._report(t, live, now, panel_error), live)
        if list_error:
            rep_t.list_error = list_error
        if live is not None:
            self._record_data_day(t, live, rep_t, now)
            try:
                self._watch_prices(t, live, rep_t, now)
            except Exception as exc:  # noqa: BLE001 - it only speaks: no decision and no booking waits for it
                self.notes.append(f"looking for missing prices failed ({type(exc).__name__}: {exc})")
        if dec_t and self._budget_left(deadline):
            self._maybe_decide(t, live, rep_t, now, started, probs, out)
        # 4. decisions that can no longer be made
        self._mark_missed(t, started, out)
        # 5. book
        if live is not None:
            if self._budget_left(deadline):
                self._book_all(t, ft, live, now, probs, out, deadline)
        else:
            why = messages.reason("NOT_BOOKED_PANEL", error=data_mod._short(panel_error or "no data"))
            with self.led.tx() as con:
                self.led.update_session(con, t, last_error=why)
        # 6. the queue at t+1, whenever t is booked (again after a decision made in a later run of t)
        row = self.led.session(t)
        if live is not None and row is not None and row["book_status"] == "DONE":
            paths = getattr(self, "_held_now", None)
            if paths is None or out.get("decided"):
                try:
                    paths = self._paths(live, t, money=False)
                except Exception:  # noqa: BLE001 - the queue is information only
                    paths = None
            if paths is not None:
                self._queue(t, live, paths)
        # 7 and 8
        if live is not None and self._budget_left(deadline):
            self._stored_replays(t, live, now)
        if live is not None and self._budget_left(deadline):
            self._revisions(t, live, now)
        if self._budget_left(deadline):
            self._vendor(t, now, first=False)
        if self._budget_left(deadline):
            self._kill_and_notice(now)
        self._verdicts(now)
        if self._budget_left(deadline):
            self._prune()
        return out

    # ------------------------------------------------------------------------------------------ the data report (7.5)
    def _report(self, s, live, now, panel_error, book_part: bool = True) -> data_mod.DataReport:
        s = pd.Timestamp(s).normalize()
        rep = data_mod.DataReport(session=s, at=clock.as_ny(now),
                                  list_expected=int(getattr(self.provider, "list_size", None) or data_mod.LIST_SIZE))
        if book_part:
            rep.complete, rep.feed_error = self.provider.complete(self, s)
            irx = self.provider.irx(self, s)
            rep.irx_retrieved, rep.irx_last = irx.get("retrieved"), irx.get("last")
        rep.panel_error = panel_error
        if live is None:
            return rep
        sess = pd.DatetimeIndex(live.sessions)
        if s not in sess:
            rep.panel_error = rep.panel_error or f"{_d(s)} is not in the live data"
            return rep
        i = int(sess.get_loc(s))
        wanted = self._wanted_in_data(live, i)
        has = np.asarray(live.has_bar)[i]
        col = {str(k): j for j, k in enumerate(live.keys)}
        rep.keys_wanted = len(wanted)
        rep.keys_missing = sorted(k for k in wanted if not has[col[k]])
        rep.funds_missing = data_mod.funds_missing(live, i)
        rep.sector_last = data_mod.sector_last(live, i)
        nxt = clock.next_session(s)
        rep.list_month = f"{nxt:%Y-%m}"
        if nxt.to_period("M") != s.to_period("M"):
            listed = live.month_ranks.get(rep.list_month)
            rep.list_size = len(listed) if listed is not None else 0
            if listed is None:
                rep.list_error = rep.list_error or "it is not in the live data"
        else:
            rep.list_size = rep.list_expected
        if i == live.D - 2:
            rep.blank = data_mod.blank_problems(live)
        return rep

    def _look_back(self, rep: data_mod.DataReport, live) -> data_mod.DataReport:
        """Add to a session's report what earlier days lack (B049): the prices its decisions read, the volumes N2 reads
        and the sessions too few of whose stocks have a bar. Looked at in every run, so that a price that disappears is
        seen before the decision that needs it."""
        if live is None or rep.session not in pd.DatetimeIndex(live.sessions):
            return rep
        i = int(pd.DatetimeIndex(live.sessions).get_loc(rep.session))
        rep.month_gaps = data_mod.price_gaps(live, i, True, False)
        rep.week_gaps = data_mod.price_gaps(live, i, False, True)
        rep.volume_gaps = data_mod.volume_gaps(live, i)
        rep.thin = data_mod.thin_days(live, i)
        return rep

    def _watch_prices(self, t, live, rep: data_mod.DataReport, now) -> None:
        """Speak up when a price is missing or has disappeared (B050). It decides nothing: a decision that needs a
        missing price is refused by decision_reasons.
        Flag `prices_missing`: a signal fund's price or volume, too few stock bars on an earlier session, a stored day
        that cannot be read. A decision will need them, so the line says so as a WARNING every evening until a run finds
        them back. Flag `prices_gone`: single stock bars a day file holds and the data no longer have. The rules go on
        without them, so the line says each once, on the evening it is first missed (incident `price_gone`), and the
        status names them for as long as they are gone."""
        if rep.thin is None:
            return
        i = int(pd.DatetimeIndex(live.sessions).get_loc(rep.session))
        gone, unread = data_mod.gone_bars(live, i, self.days_dir)
        volume = {f: [d for d in v if d not in rep.month_gaps.get(f, [])] for f, v in rep.volume_gaps.items()}
        lasting = messages.joined(messages.missing("price", rep.month_gaps, "funds"), messages.thin(rep.thin),
                                  messages.missing("volume", volume, "funds"), messages.unread(unread))
        flags = self.led.flags()
        known = json.loads(flags.get("prices_gone") or "{}")
        # a bar gone on a session too few of whose own stocks have one is named there, and is not yet said by itself
        thin = data_mod.thin_days(live, i, ahead=False)
        gone = {k: [d for d in v if d not in thin or d in known.get(k, [])] for k, v in gone.items()}
        fresh = {k: days for k, v in gone.items() if (days := [d for d in v if d not in known.get(k, [])])}
        once = messages.missing("price", {self.ticker(k): v for k, v in fresh.items()}, "stocks")
        with self.led.tx() as con:
            if lasting and lasting != flags.get("prices_missing"):
                self.led.incident(con, t, "prices_missing", {"text": lasting, "funds": rep.month_gaps, "thin": rep.thin,
                                                             "volumes": volume, "unread": unread}, _iso(now))
            self.led.set_flag(con, "prices_missing", lasting, _iso(now))
            if once and not self.led.incident(con, t, "price_gone", {"text": once, "stocks": sorted(fresh)}, _iso(now)):
                gone = {k: [d for d in v if d not in fresh.get(k, [])] for k, v in gone.items()}    # said tomorrow
            gone = {k: v for k, v in gone.items() if v}
            self.led.set_flag(con, "prices_gone", json.dumps(gone, sort_keys=True) if gone else None, _iso(now))
        self.notes += [x for x in (lasting, once) if x]

    def _wanted_in_data(self, live, i) -> set:
        """The keys wanted for session index i of the live data: in the universe that session, or held by either book
        there (7.5 b)."""
        keys = [str(k) for k in live.keys]
        U = np.asarray(live.U)[i].astype(bool)
        out = {keys[j] for j in np.flatnonzero(U)}
        held = getattr(self, "_held_now", None)
        if held is not None:
            for b in BOOKS:
                if b in held:
                    nz = np.flatnonzero((np.abs(held[b].night[i]) > EPS) | (np.abs(held[b].day[i]) > EPS))
                    out |= {keys[j] for j in nz}
        return out

    def _record_data_day(self, s, live, rep: data_mod.DataReport, now) -> None:
        with self.led.tx() as con:
            con.execute("INSERT OR REPLACE INTO data_days (session, keys_wanted, keys_with_bar, funds_with_bar, "
                        "irx_last, sector_last, top_month, downloaded_at, day_file_sha, detail) VALUES "
                        "(?, ?, ?, ?, ?, ?, ?, ?, (SELECT day_file_sha FROM data_days WHERE session=?), ?)",
                        (_d(s), rep.keys_wanted, rep.keys_with_bar, 15 - len(rep.funds_missing),
                         _d(rep.irx_last) if rep.irx_last is not None else None,
                         _d(rep.sector_last) if rep.sector_last is not None else None,
                         max(live.month_ranks) if live.month_ranks else None, _iso(now), _d(s),
                         json.dumps(rep.as_dict(), default=str)))

    # ------------------------------------------------------------------------------------------ deciding (8)
    def _maybe_decide(self, t, live, rep, now, started, probs, out) -> None:
        row = self.led.session(t)
        if row["decide_status"] in ("DONE", "SKIPPED", "FAILED"):
            return
        if started >= clock.decision_deadline(t):
            return                                                       # _mark_missed records it
        deciding = clock.deciding_sleeves(t)
        monthly, weekly = any(s in clock.MONTHLY for s in deciding), "N2" in deciding
        reasons = rep.book_reasons() + rep.decision_reasons(monthly, weekly)
        reasons += [("PROBLEM", p) for p in probs]
        # what earlier days lacked, now or when a run of this session first saw it: it names a decision that fails
        earlier = rep.earlier_words(monthly, weekly) or json.loads(row.get("decide_detail") or "{}").get("missing")
        with self.led.tx() as con:
            self.led.update_session(con, t, decide_tries=int(row.get("decide_tries") or 0) + 1)
        fund_missing = bool({n for n, _ in reasons} & FUND_REASONS)
        if clock.as_ny(now) >= clock.fund_cutoff(t) and (fund_missing or row.get("fund_wait")):
            cut = clock.fund_cutoff(t)                   # missing at the cutoff, or seen missing and still undecided
            why = messages.failed(_hhmm(cut), _d(t), earlier)
            with self.led.tx() as con:
                self.led.update_session(con, t, decide_status="FAILED", decide_error=why, fund_wait=1,
                                        decide_detail=json.dumps({s: "FAILED" for s in deciding}))
            out["failed"].append(_d(t))
            self.notes.append(f"decision {_d(t)} FAILED: its fund inputs were not complete by {_hhmm(cut)}")
            return
        if reasons:
            vals = {"decide_error": reasons[0][1]}
            if fund_missing:
                vals["fund_wait"] = 1
            if earlier:
                vals["decide_detail"] = json.dumps({"missing": earlier})
            with self.led.tx() as con:
                self.led.update_session(con, t, **vals)
            return
        sleeves = list(deciding)
        detail = {s: "DONE" for s in sleeves}
        n2_failed = None
        if weekly:
            share = self.provider.share_basis(self, t, live)
            with self.led.tx() as con:
                self.led.add_check(con, t, "share_basis", "ok" if share.get("ok", True) else "differs", share,
                                   _iso(now))
            if not share.get("ok", True):
                bad = next((x for x in share.get("splits", []) if not x.get("ok")), {})
                n2_failed, cause = messages.reason("NO_DECISION_SHARE_BASIS", fund=bad.get("fund", "?"),
                                                   split=bad.get("split", "?")), "decision:share_basis"
            elif rep.volume_gaps:                        # only N2 reads a volume (B049)
                n2_failed, cause = messages.reason("NO_DECISION_VOLUME", what=messages.missing(
                    "volume", rep.volume_gaps, "funds")), "decision:volume"
            if n2_failed:
                sleeves = [s for s in sleeves if s != "N2"]
                detail["N2"] = "FAILED"
        made = {}
        if sleeves:
            made = self._decide(self.strategy(), live, t, tuple(sleeves), now, first_run=False)
        status = "DONE" if n2_failed is None else "FAILED"
        with self.led.tx() as con:
            self.led.update_session(con, t, decide_status=status, decided_at=_iso(now), decide_detail=json.dumps(detail),
                                    decide_error=n2_failed)
            if n2_failed:
                self.led.incident(con, t, cause, {"why": n2_failed}, _iso(now))
        out["decided"].append({"session": _d(t), "sleeves": sorted(made), "n2_failed": bool(n2_failed)})

    def _decide(self, strategy, live, d, sleeves: tuple, now, first_run: bool) -> dict:
        """Make the sleeves' decisions of session d on its window, store the window and the decisions, draw the
        control, and replay both exactly from the stored file (8.2 to 8.6, 9.3, 11.1)."""
        d = pd.Timestamp(d).normalize()
        w = decide_mod.decision_window(live, d)
        decs = decide_mod.decide_at(strategy, live, d, sleeves, window=w)
        facts = decide_mod.leg_facts(strategy, w, decs)
        path = self.inputs_dir / f"{_d(d)}.npz"
        sha = data_mod.save_inputs(path, w)
        content = data_mod.lsdata_sha(w)
        named = {sid: decide_mod.by_name(w, dec, facts[sid]) for sid, dec in decs.items()}
        with self.led.tx() as con:
            con.execute("INSERT OR REPLACE INTO inputs VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
                        (_d(d), str(path.relative_to(self.root)), sha, content, _d(w.sessions[0]), _d(w.sessions[-1]),
                         w.K, path.stat().st_size))
            for sid in sleeves:
                nm = named[sid]
                cur = con.execute("INSERT OR REPLACE INTO decisions (book, sleeve, decide, trade, cash, n_choice, "
                                  "choice, first_run, made_at, inputs_sha) VALUES ('stack', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                  (sid, _d(d), _d(clock.next_session(d)), int(nm["cash"]), len(nm["choice"]),
                                   json.dumps(nm["choice"]), int(first_run), _iso(now), content))
                did = int(cur.lastrowid)
                con.execute("DELETE FROM legs WHERE decision=?", (did,))
                for side in ("long", "short"):
                    for k in nm[side]:
                        con.execute("INSERT INTO legs VALUES (?, ?, ?, ?, ?, NULL)",
                                    (did, side, k, nm["beta"].get(k), nm["weight"].get(k)))
        self._draw_control(strategy, w, d, decs, named, now, first_run)
        self._replay_exact(d, sleeves, now)
        self.notes.append(f"decided {_d(d)}: " + ", ".join(
            f"{sid} {'cash' if named[sid]['cash'] else str(len(named[sid]['long'])) + '/' + str(len(named[sid]['short']))}"
            for sid in sleeves))
        return named

    def _open_spells(self) -> list[control.Spell]:
        return [control.Spell(r["sleeve"], r["side"], r["real_key"], r["control_key"], r["start_decide"],
                              r["end_decide"], int(r["eligible"] or 0), int(r["id"])) for r in self.led.spells(True)]

    def _previous_decide(self, sleeve: str, d) -> str | None:
        rows = self.led._rows("SELECT MAX(decide) AS d FROM decisions WHERE book='stack' AND sleeve=? AND decide<?",
                              (sleeve, _d(d)))
        return rows[0]["d"] if rows and rows[0]["d"] else None

    def _draw_control(self, strategy, w, d, decs, named, now, first_run: bool) -> None:
        """9.2 and 9.3: the day's draws from the stored generator state; the state before is stored first (a run that
        restarts in the middle replays from it), then the draws, the spells and the state after."""
        states = self.led.rng_states()
        if _d(d) in states and states[_d(d)][1]:
            return                                                          # drawn already
        if _d(d) in states and states[_d(d)][0]:
            before = states[_d(d)][0]
        else:
            earlier = [k for k, v in states.items() if k < _d(d) and v[1]]
            before = states[max(earlier)][1] if earlier else control.rng_state(control.new_rng())
            with self.led.tx() as con:
                con.execute("INSERT OR REPLACE INTO control_rng VALUES (?, ?, NULL)", (_d(d), before))
        rng = control.rng_from(before)
        real = [control.RealDecision(sid, _d(d), nm["cash"], nm["choice"], nm["long"], nm["short"])
                for sid, nm in named.items()]
        open_spells = self._open_spells()
        new, ended, legs = control.draw(rng, _d(d), real, open_spells)
        after = control.rng_state(rng)
        cdecs = self._control_decisions_on(w, d, named, legs)
        try:
            cfacts = decide_mod.leg_facts(strategy, w, cdecs)
        except Exception:  # noqa: BLE001 - a control key without a beta in the window: recorded without its sizing
            cfacts = {sid: {"beta": {}, "weight": {}} for sid in cdecs}
        with self.led.tx() as con:
            for sp in ended:
                prev = self._previous_decide(sp.sleeve, d)
                con.execute("UPDATE control_spells SET end_decide=? WHERE id=?", (prev, sp.id))
            for sp in new:
                con.execute("INSERT INTO control_spells (sleeve, side, real_key, control_key, start_decide, end_decide, "
                            "eligible) VALUES (?, ?, ?, ?, ?, NULL, ?)",
                            (sp.sleeve, sp.side, sp.real_key, sp.control_key, sp.start, sp.eligible))
            spells_now = {(r["sleeve"], r["side"], r["control_key"]): r["real_key"]
                          for r in self.led._rows("SELECT * FROM control_spells WHERE end_decide IS NULL")}
            for sid, leg in legs.items():
                nm = named[sid]
                cur = con.execute("INSERT OR REPLACE INTO decisions (book, sleeve, decide, trade, cash, n_choice, "
                                  "choice, first_run, made_at, inputs_sha) VALUES ('control', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                  (sid, _d(d), _d(clock.next_session(d)), int(leg["cash"]), len(nm["choice"]),
                                   json.dumps(nm["choice"]), int(first_run), _iso(now), None))
                did = int(cur.lastrowid)
                con.execute("DELETE FROM legs WHERE decision=?", (did,))
                cf = cfacts.get(sid) or {}
                for side in ("long", "short"):
                    for k in leg[side]:
                        con.execute("INSERT INTO legs VALUES (?, ?, ?, ?, ?, ?)",
                                    (did, side, k, (cf.get("beta") or {}).get(k), (cf.get("weight") or {}).get(k),
                                     spells_now.get((sid, side, k))))
            con.execute("INSERT OR REPLACE INTO control_rng VALUES (?, ?, ?)", (_d(d), before, after))
        self.notes.append(f"control {_d(d)}: {len(new)} new spells ({sum(1 for s in new if s.control_key is None)} "
                          f"dropped), {len(ended)} ended")

    def _control_decisions_on(self, w, d, named, legs) -> dict:
        from ..strategies.stack2 import Decision
        col = {str(k): j for j, k in enumerate(w.keys)}
        pos = int(pd.DatetimeIndex(w.sessions).get_loc(pd.Timestamp(d)))
        out = {}
        for sid, leg in legs.items():
            idx = lambda names: np.array(sorted(col[k] for k in names if k in col), dtype=np.int64)  # noqa: E731
            out[sid] = Decision(sid, pos, pos + 1, w.D, idx(named[sid]["choice"]), idx(leg["long"]),
                                idx(leg["short"]), bool(leg["cash"]))
        return out

    def _replay_exact(self, d, sleeves, now) -> None:
        """11.1: load the stored inputs, check their sha256, decide again with a new instance of the rules, and replay
        the control's draws from the stored state before: legs, cash flags and choice sets equal, betas and weights to
        1e-12."""
        d = pd.Timestamp(d).normalize()
        row = self.led._rows("SELECT * FROM inputs WHERE decide=?", (_d(d),))[0]
        problems, detail = [], {}
        try:
            path = self.root / row["path"]
            if data_mod.file_sha256(path) != row["sha256"]:
                problems.append("the stored inputs' sha256 differs from the ledger's")
            w = data_mod.load_inputs(path)
            strategy = self.strategy()
            decs = decide_mod.decide_at(strategy, w, d, sleeves, window=w)
            facts = decide_mod.leg_facts(strategy, w, decs)
            for sid in sleeves:
                stored = self._stored_decision("stack", sid, d)
                again = decide_mod.by_name(w, decs[sid], facts[sid])
                diff = decide_mod.same_decision(stored, again)
                if diff:
                    problems.append(f"{sid}: {', '.join(diff)}")
            # the control's draws from the stored state before
            st = self.led.rng_states().get(_d(d))
            if st and st[0]:
                rng = control.rng_from(st[0])
                real = [control.RealDecision(sid, _d(d), again_["cash"], again_["choice"], again_["long"],
                                             again_["short"])
                        for sid, again_ in ((s, decide_mod.by_name(w, decs[s])) for s in sleeves)]
                open_before = self._spells_before(d)
                _, _, legs = control.draw(rng, _d(d), real, open_before)
                for sid in sleeves:
                    c = self._stored_decision("control", sid, d)
                    if c is None or c["long"] != legs[sid]["long"] or c["short"] != legs[sid]["short"] \
                            or bool(c["cash"]) != bool(legs[sid]["cash"]):
                        problems.append(f"control {sid}: the draws differ")
                if control.rng_state(rng) != st[1]:
                    problems.append("the control generator's state after the draws differs")
        except Exception as exc:  # noqa: BLE001 - a replay that cannot run is a difference
            problems.append(f"{type(exc).__name__}: {data_mod._short(exc)}")
        detail["problems"] = problems
        with self.led.tx() as con:
            self.led.add_check(con, d, "replay_exact", "ok" if not problems else "differs", detail, _iso(now))
            if problems:
                self.led.incident(con, d, "replay_exact", detail, _iso(now))

    def _spells_before(self, d) -> list[control.Spell]:
        """The control's spells open just before decision day d (for a replay of its draws)."""
        out = []
        for r in self.led.spells(False):
            if r["start_decide"] < _d(d) and (r["end_decide"] is None or r["end_decide"] >= self._prev_any(r, d)):
                out.append(control.Spell(r["sleeve"], r["side"], r["real_key"], r["control_key"], r["start_decide"],
                                         None, int(r["eligible"] or 0), int(r["id"])))
        return out

    def _prev_any(self, r, d) -> str:
        prev = self._previous_decide(r["sleeve"], d)
        return prev or "0000-00-00"

    def _stored_decision(self, book_name: str, sleeve: str, d) -> dict | None:
        rows = self.led._rows("SELECT * FROM decisions WHERE book=? AND sleeve=? AND decide=?",
                              (book_name, sleeve, _d(d)))
        if not rows:
            return None
        r = rows[0]
        legs = self.led._rows("SELECT * FROM legs WHERE decision=?", (r["id"],))
        return {"cash": bool(r["cash"]), "choice": json.loads(r["choice"] or "[]"),
                "long": sorted(x["key"] for x in legs if x["side"] == "long"),
                "short": sorted(x["key"] for x in legs if x["side"] == "short"),
                "beta": {x["key"]: x["beta"] for x in legs}, "weight": {x["key"]: x["weight"] for x in legs}}

    def _mark_missed(self, t, started, out) -> None:
        """Every decision day since the first run whose decision was never committed and whose deadline has passed:
        SKIPPED when no run tried, FAILED when a run tried with incomplete inputs. Its sleeves carry (8.4)."""
        rows = [r for r in self.led.sessions() if not r["first_run"] and (r["monthly"] or r["weekly"])
                and r["decide_status"] in (None, "NONE")]
        for r in rows:
            d = pd.Timestamp(r["session"])
            dl = clock.decision_deadline(d)
            if started < dl:
                continue
            deciding = clock.deciding_sleeves(d)
            if int(r["decide_tries"] or 0) > 0:
                status, why = "FAILED", messages.failed(_hhmm(dl), _d(dl), json.loads(r["decide_detail"] or
                                                                                    "{}").get("missing"))
                out["failed"].append(_d(d))
            else:
                status, why = "SKIPPED", messages.reason("MISSED", HH_MM=_hhmm(dl), d=_d(dl))
                out["skipped"].append(_d(d))
            with self.led.tx() as con:
                self.led.update_session(con, d, decide_status=status, decide_detail=json.dumps({s: status for s in
                                                                                              deciding}),
                                        decide_error=why)
                self.led.incident(con, d, f"decision:{status.lower()}", {"why": why}, _iso(started))
            self.notes.append(f"decision {_d(d)} {status}")

    # ------------------------------------------------------------------------------------------ the books (10)
    def decisions_for(self, live, book_name: str) -> dict:
        """The book's decisions as LSStockStack Decisions on the live data's indices, `until` the next made decision's
        trade (a SKIPPED or FAILED decision is absent: its sleeve carries; 8.4)."""
        from ..strategies.stack2 import Decision
        sess = pd.DatetimeIndex(live.sessions)
        col = {str(k): j for j, k in enumerate(live.keys)}
        out: dict = {}
        for r in self.led.decisions(book_name):
            d = pd.Timestamp(r["decide"])
            if d not in sess:
                continue
            i = int(sess.get_loc(d))
            if i + 1 >= live.D:
                continue
            missing = [k for k in r["long"] + r["short"] if k not in col]
            if missing:
                raise data_mod.DataError(f"{book_name} {r['sleeve']} {r['decide']}: keys not in the live data: "
                                         f"{missing[:5]}")
            idx = lambda names: np.array(sorted(col[k] for k in names if k in col), dtype=np.int64)  # noqa: E731
            out.setdefault(r["sleeve"], []).append(Decision(r["sleeve"], i, i + 1, live.D, idx(r["choice"]),
                                                            idx(r["long"]), idx(r["short"]), bool(r["cash"])))
        for sid, decs in out.items():
            decs.sort(key=lambda x: x.trade)
            for a, b in zip(decs, decs[1:]):
                a.until = b.trade
        return out

    def _paths(self, live, t, money: bool) -> dict:
        """Both books' whole paths on the live data (10.4)."""
        meta = self.led.meta()
        ft = pd.Timestamp(meta["first_trade"]) if meta.get("first_trade") else clock.next_session(t)
        sess = pd.DatetimeIndex(live.sessions)
        ft_i = int(sess.get_loc(ft)) if ft in sess else live.D - 1
        strategy = self.strategy()
        trunc = live.truncate(live.D - 2) if (money and ft_i <= live.D - 2) else None
        out = {}
        for b in BOOKS:
            decs = self.decisions_for(live, b)
            out[b] = book.recompute(strategy, live, decs, ft_i, self.costs(), money=money, trunc=trunc, book=b)
        out["_trunc"] = trunc
        out["_ft"] = ft_i
        out["_strategy"] = strategy
        return out

    def _book_all(self, t, ft, live, now, probs, out, deadline) -> None:
        sess = pd.DatetimeIndex(live.sessions)
        booked = {r["session"] for r in self.led.sessions() if r["book_status"] == "DONE"}
        todo = [s for s in clock.sessions_between(ft, t) if _d(s) not in booked]
        if not todo:
            return
        money = not self.positions_only
        try:
            paths = self._paths(live, t, money)
        except Exception as exc:  # noqa: BLE001 - the rules or the engine refused the path: ERROR, booking waits
            why = messages.reason("NOT_BOOKED_PANEL", error=data_mod._short(f"{type(exc).__name__}: {exc}"))
            with self.led.tx() as con:
                self.led.update_session(con, todo[0], last_error=why)
            self.notes.append(f"book: the path could not be recomputed ({type(exc).__name__})")
            return
        self._held_now = paths
        first_reasons = self._report(todo[0], live, now, None).book_reasons()
        if first_reasons:                    # nothing is restated or booked from incomplete data
            with self.led.tx() as con:
                self.led.update_session(con, todo[0], book_status="PENDING", last_error=first_reasons[0][1])
            self.notes.append(f"book {_d(todo[0])}: waits ({first_reasons[0][0]})")
            return
        self._restate(t, live, paths, now)          # recorded as pending; the booking below applies it (one tx)
        self._record_stops(t, live, paths, now)
        for s in todo:
            if not self._budget_left(deadline):
                with self.led.tx() as con:
                    self.led.update_session(con, s, last_error=messages.reason("NOT_BOOKED_BUDGET", d=_d(s)))
                break
            rep = self._report(s, live, now, None)
            reasons = rep.book_reasons()
            if reasons:
                with self.led.tx() as con:
                    self.led.update_session(con, s, book_status="PENDING", last_error=reasons[0][1])
                self.notes.append(f"book {_d(s)}: waits ({reasons[0][0]})")
                break
            self._book_session(s, int(sess.get_loc(s)), live, paths, now, probs, t)
            out["booked"].append(_d(s))

    def _book_session(self, s, i, live, paths, now, probs, t) -> None:
        """Book session s (index i of the live data) in both books (10.2, 10.3, 10.5, 7.7). Every restatement not yet
        applied (a run that failed after recording it leaves it pending) adjusts E_prev and is marked applied in the
        same transaction as the booking, so none is lost or applied twice (review SHOULD FIX 3)."""
        keys = [str(k) for k in live.keys]
        ft_i = paths["_ft"]
        first = i == ft_i
        money = not self.positions_only
        trunc = paths.get("_trunc")
        mk = None
        open_rate = close_rate = None
        if money:
            from ..stocks.ls_engine import market
            mk = market(trunc)
            open_rate, close_rate = self.costs().rates(trunc)
        queued_prev = {b: {r["key"]: r for r in self.led.queued(clock.previous_session(s), b)} for b in BOOKS}
        restricted = paths["_strategy"].rule201(live)
        stops_known = {(r["book"], r["key"]) for r in self.led.stops() if r["last_bar"] < _d(s)}
        day_rows = data_mod.day_frame(live, i, keys=self._day_keys(live, i, paths))
        day_sha = data_mod.write_day_file(self.days_dir / f"{_d(s)}.csv.gz", day_rows)
        with self.led.tx() as con:
            for b in BOOKS:
                p = paths[b]
                nz = lambda row: {keys[j]: float(row[j]) for j in np.flatnonzero(np.abs(row) > EPS)}  # noqa: E731
                hn, hd = nz(p.night[i]), nz(p.day[i])
                close_w = nz(p.night[i + 1])
                for k in set(hn) | set(hd):
                    con.execute("INSERT OR REPLACE INTO held VALUES (?, ?, ?, ?, ?)",
                                (_d(s), b, k, hn.get(k, 0.0), hd.get(k, 0.0)))
                weights = {k: [hn.get(k, 0.0), hd.get(k, 0.0)] for k in sorted(set(hn) | set(hd))}
                # blocked changes (information only)
                for k, q in queued_prev[b].items():
                    j = keys.index(k) if k in keys else None
                    now_w = hd.get(k, 0.0)
                    if abs(now_w - float(q["target"])) <= EPS:
                        continue
                    why = self._blocked_why(live, i, j, b, k, float(q["target"]), hn.get(k, 0.0), restricted,
                                            stops_known)
                    con.execute("INSERT OR REPLACE INTO blocked VALUES (?, ?, ?, ?, ?, ?)",
                                (_d(s), b, k, why, float(q["target"]), now_w))
                # events of held keys (information only)
                for k, w in hn.items():
                    j = keys.index(k)
                    for kind, val, on in (("dividend", live.dividend[i, j], live.dividend[i, j] > 0),
                                          ("split", live.split[i, j], live.split[i, j] != 1.0),
                                          ("spin_off", live.spin_value[i, j], live.spin_value[i, j] > 0)):
                        if np.isfinite(val) and on:
                            con.execute("INSERT OR REPLACE INTO events VALUES (?, ?, ?, ?, ?, ?)",
                                        (_d(s), b, k, kind, float(val), w))
                pending = self.led._rows("SELECT * FROM restatements WHERE book=? AND applied IS NULL ORDER BY id",
                                         (b,))
                if pending:
                    con.execute("UPDATE restatements SET applied=? WHERE book=? AND applied IS NULL", (_d(s), b))
                if not money:
                    self.led.set_accepted(con, s, b, None, None, None, weights, t)
                    continue
                comp = p.result.components
                r = i - ft_i
                cols = sorted({keys.index(k) for k in set(hn) | set(hd) | set(close_w) |
                               set(nz(p.day[i - 1]) if i > 0 else {})})
                pick = lambda arr: {keys[j]: float(arr[j]) for j in cols}  # noqa: E731
                failed = [keys[j] for j in cols if mk.failed_mask[i, j] and abs(p.day[i, j]) > EPS]
                closes = {}
                for j in cols:
                    c = trunc.C[i, j]
                    if not np.isfinite(c):
                        prev = np.flatnonzero(np.isfinite(trunc.C[:i + 1, j]))
                        c = trunc.C[prev[-1], j] if len(prev) else np.nan
                    closes[keys[j]] = float(c)
                e_prev = self.cfg.capital if first else float(self.led.mark(clock.previous_session(s), b)["e_close"])
                adj = float(np.prod([1.0 + float(r["adjustment"] or 0.0) for r in pending])) - 1.0
                adj_x = float(np.prod([1.0 + float(r["excess_adjustment"] or 0.0) for r in pending])) - 1.0
                e_prev_adj = e_prev * (1.0 + adj)
                dd = book.dollars(s, e_prev_adj, hn, hd, pick(mk.night_r[i]), pick(mk.day_r[i]), float(mk.rfn[i]),
                                  float(mk.cdays[i]), {k: v * 1e4 for k, v in pick(open_rate[i]).items()},
                                  opens=pick(trunc.O[i]), closes=closes, close_weights=close_w,
                                  prev_day=nz(p.day[i - 1]) if (i > 0 and not first) else {},
                                  close_rate_bps={k: v * 1e4 for k, v in pick(close_rate[i - 1]).items()}
                                  if i > 0 else {}, failed=failed, first=first, tickers=self.tickers())
                nn, dn = float(comp.night_net[r]), float(comp.day_net[r])
                rfn_used = 0.0 if first else float(comp.rf_night[r])
                e_open = e_prev_adj * (1.0 + nn + rfn_used)
                e_close = e_open * (1.0 + dn)
                daily = float(p.result.daily_excess.iloc[r])
                mark = {**{k: dd[k] for k in ("positions_night", "interest", "borrow_fee", "bill_charge", "stop_cost",
                                              "trading_cost", "positions_day", "long_value", "short_value",
                                              "idle_cash", "short_proceeds", "cash")},
                        "e_prev": e_prev_adj, "adjustment": adj, "e_open": e_open, "e_close": e_close,
                        "rfn": rfn_used, "night_net": nn, "day_net": dn,
                        "daily_net": (1 + adj_x) * (1 + nn) * (1 + dn) - 1,     # a restated loss counts (NOTE 4)
                        "total_return": e_close / self.cfg.capital - 1.0, "n_long": dd["n_long"],
                        "n_short": dd["n_short"], "gross": dd["gross"], "first": int(first)}
                con.execute("INSERT OR REPLACE INTO marks (session, book, e_prev, adjustment, positions_night, "
                            "interest, borrow_fee, bill_charge, stop_cost, e_open, trading_cost, positions_day, "
                            "e_close, long_value, short_value, idle_cash, short_proceeds, cash, rfn, night_net, "
                            "day_net, daily_net, total_return, n_long, n_short, gross, first) VALUES "
                            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (_d(s), b, mark["e_prev"], mark["adjustment"], mark["positions_night"],
                             mark["interest"], mark["borrow_fee"], mark["bill_charge"], mark["stop_cost"],
                             mark["e_open"], mark["trading_cost"], mark["positions_day"], mark["e_close"],
                             mark["long_value"], mark["short_value"], mark["idle_cash"], mark["short_proceeds"],
                             mark["cash"], mark["rfn"], mark["night_net"], mark["day_net"], mark["daily_net"],
                             mark["total_return"], mark["n_long"], mark["n_short"], mark["gross"], mark["first"]))
                for fl in dd["fills"]:
                    con.execute("INSERT OR REPLACE INTO fills VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (_d(s), b, fl["key"], fl["ticker"], fl["from_w"], fl["to_w"], fl["kind"], fl["open"],
                                 fl["value"], fl["shares"], fl["rate_bps"], fl["cost"]))
                for ps in dd["positions"]:
                    con.execute("INSERT OR REPLACE INTO positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                (_d(s), b, ps["key"], ps["ticker"], ps["weight"], ps["close"], ps["shares"],
                                 ps["value"]))
                self.led.set_accepted(con, s, b, nn, dn, rfn_used, weights, t)
                rec = checks.reconcile(mark, dd["fills"], dd["positions"], hn, hd, close_w)
                self.led.add_check(con, s, "reconcile", "ok" if not rec else "differs", {"book": b, "problems": rec},
                                   _iso(now))
                eng = checks.engine_identity({"night_net": dd["night_net"], "day_net": dd["day_net"],
                                              "trading_cost_frac": dd["trading_cost_frac"]},
                                             {"night_net": nn, "day_net": dn,
                                              "trading_cost_frac": float(comp.trading_cost_day[r])}, daily)
                self.led.add_check(con, s, "engine", "ok" if not eng else "differs", {"book": b, "problems": eng},
                                   _iso(now))
                if rec:
                    self.led.incident(con, s, f"reconcile:{b}", rec, _iso(now))
                if eng:
                    self.led.incident(con, s, f"engine:{b}", eng, _iso(now))
                acc = con.execute("SELECT night_net, day_net, rfn FROM path WHERE book=? AND session<=? ORDER BY "
                                  "session", (b, _d(s))).fetchall()
                pth = checks.path_identity(e_close, self.cfg.capital, [tuple(r) for r in acc])
                self.led.add_check(con, s, "path", "ok" if not pth else "differs", {"book": b, "problems": pth},
                                   _iso(now))
                if pth:
                    self.led.incident(con, s, f"path:{b}", pth, _iso(now))
            con.execute("UPDATE data_days SET day_file_sha=? WHERE session=?", (day_sha, _d(s)))
            con.execute("INSERT OR IGNORE INTO data_days (session, day_file_sha) VALUES (?, ?)", (_d(s), day_sha))
            self.led.update_session(con, s, book_status="DONE", booked_at=_iso(now), booked_by=_d(t),
                                    problems=json.dumps(probs), last_error=None)
        self.notes.append(f"booked {_d(s)}")

    def _day_keys(self, live, i, paths) -> list[str]:
        keys = [str(k) for k in live.keys]
        U = np.asarray(live.U)[i].astype(bool)
        want = U.copy()
        for b in BOOKS:
            want |= (np.abs(paths[b].night[i]) > EPS) | (np.abs(paths[b].day[i]) > EPS)
        return [keys[j] for j in np.flatnonzero(want)]

    @staticmethod
    def _base_before(live, i: int, j: int) -> float:
        """The last close before session i, put on session i's share basis (Rule 201's reference)."""
        C = np.asarray(live.C, dtype=float)
        has = np.asarray(live.has_bar, dtype=bool)
        earlier = np.flatnonzero(has[:i, j] & np.isfinite(C[:i, j]) & (C[:i, j] > 0))
        if not len(earlier):
            return float("nan")
        p = int(earlier[-1])
        base = C[p, j]
        for q in range(p + 1, i + 1):
            base = (base - live.dividend[q, j] - live.spin_value[q, j]) / live.split[q, j]
        return float(base)

    def _blocked_why(self, live, i, j, b, k, target, h_prev, restricted, stops_known) -> str:
        if j is None or not bool(np.asarray(live.has_bar)[i, j]):
            return "no_bar"
        if (b, k) in stops_known:
            return "stopped"
        if restricted[i, j] and target < min(h_prev, 0.0) - EPS:
            if i >= 1 and bool(np.asarray(live.has_bar)[i - 1, j]):
                base = self._base_before(live, i - 1, j)
                low = float(np.asarray(live.L, dtype=float)[i - 1, j])
                if np.isfinite(base) and base > 0 and np.isfinite(low) and low / base - 1.0 <= -0.10 + EPS:
                    return "rule201_A"
            return "rule201_B"
        return "band_or_cap"

    # ------------------------------------------------------------------------------------------ restatements (10.6)
    def _restate(self, t, live, paths, now) -> dict:
        """Compare every booked session with the recomputed path; a difference is a restatement, booked against the
        next session's E_prev (booked rows are never edited). Returns {book: adjustment}."""
        out = {}
        keys = [str(k) for k in live.keys]
        sess = pd.DatetimeIndex(live.sessions)
        ft_i = paths["_ft"]
        money = not self.positions_only
        for b in BOOKS:
            acc = self.led.accepted(b)
            if not acc:
                continue
            p = paths[b]
            comp = p.result.components if (money and p.result is not None) else None
            s0, diff_keys, frac_only = None, set(), []
            last = max(acc)
            for s_text in sorted(acc):
                s = pd.Timestamp(s_text)
                if s not in sess:
                    continue
                i = int(sess.get_loc(s))
                a = acc[s_text]
                wk = set(a["weights"])
                rec = {keys[j]: (float(p.night[i, j]), float(p.day[i, j]))
                       for j in np.flatnonzero((np.abs(p.night[i]) > EPS) | (np.abs(p.day[i]) > EPS))}
                differ = set()
                for k in wk | set(rec):
                    x = a["weights"].get(k, [0.0, 0.0])
                    y = rec.get(k, (0.0, 0.0))
                    if abs(float(x[0]) - y[0]) > book.WEIGHT_TOL or abs(float(x[1]) - y[1]) > book.WEIGHT_TOL:
                        differ.add(k)
                frac = False
                if comp is not None and a["night_net"] is not None:
                    r = i - ft_i
                    if abs(float(comp.night_net[r]) - float(a["night_net"])) > book.RETURN_TOL or \
                            abs(float(comp.day_net[r]) - float(a["day_net"])) > book.RETURN_TOL:
                        frac = True
                if differ or frac:
                    if s0 is None:
                        s0 = s
                    diff_keys |= differ
                    if frac and not differ:
                        frac_only.append(s_text)
            if s0 is None:
                continue
            i0 = int(sess.get_loc(s0))
            i1 = int(sess.get_loc(pd.Timestamp(last)))
            adj = adj_x = 0.0
            booked_eq = restated_eq = None
            if comp is not None:
                g_rec, g_acc, x_rec, x_acc = 1.0, 1.0, 1.0, 1.0
                for i in range(i0, i1 + 1):
                    r = i - ft_i
                    rfn_rec = 0.0 if i == ft_i else float(comp.rf_night[r])
                    g_rec *= (1 + float(comp.night_net[r]) + rfn_rec) * (1 + float(comp.day_net[r]))
                    x_rec *= (1 + float(comp.night_net[r])) * (1 + float(comp.day_net[r]))
                    a = acc[_d(sess[i])]
                    g_acc *= (1 + float(a["night_net"]) + float(a["rfn"] or 0.0)) * (1 + float(a["day_net"]))
                    x_acc *= (1 + float(a["night_net"])) * (1 + float(a["day_net"]))
                adj = g_rec / g_acc - 1.0                  # on equity (applied to E_prev at the next booking)
                adj_x = x_rec / x_acc - 1.0                # on the excess of cash (the kill-level measure, 11.6)
                booked_eq = float(self.led.mark(last, b)["e_close"])
                restated_eq = booked_eq * (1 + adj)
            cause, detail = self._explain(b, live, paths, s0, diff_keys, frac_only, last)
            with self.led.tx() as con:
                for L, k, kind, w in (getattr(self, "_found_stops", None) or {}).get(b, []):   # with its restatement
                    con.execute("INSERT OR IGNORE INTO stops VALUES (?, ?, ?, ?, ?, ?)",
                                (k, b, _d(live.sessions[L]), kind, _d(t), w))
                con.execute("INSERT INTO restatements (found, book, first_session, booked_equity, restated_equity, "
                            "adjustment, cause, detail, excess_adjustment, applied) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
                            "?, NULL)",
                            (_d(t), b, _d(s0), booked_eq, restated_eq, adj, cause,
                             json.dumps({**detail, "keys": sorted(diff_keys)[:30]}, default=str), adj_x))
                for i in range(i0, i1 + 1):
                    s = sess[i]
                    r = i - ft_i
                    weights = {keys[j]: [float(p.night[i, j]), float(p.day[i, j])]
                               for j in np.flatnonzero((np.abs(p.night[i]) > EPS) | (np.abs(p.day[i]) > EPS))}
                    if comp is not None:
                        self.led.set_accepted(con, s, b, float(comp.night_net[r]), float(comp.day_net[r]),
                                          0.0 if i == ft_i else float(comp.rf_night[r]), weights, t)
                    else:
                        self.led.set_accepted(con, s, b, None, None, None, weights, t)
                if cause == "unexplained":
                    self.led.incident(con, t, f"restatement:{b}", {"first": _d(s0), "keys": sorted(diff_keys)[:30]},
                                      _iso(now))
            out[b] = adj
            self.notes.append(f"restated {b} from {_d(s0)} ({cause}, {100 * adj:+.6f}%)")
        return out

    def _new_stops(self, live, paths) -> dict:
        """{book: [(L, key, kind)]}: stopped stocks (R9) the book held at their last close, not yet recorded."""
        from ..stocks import ls_engine
        keys = [str(k) for k in live.keys]
        known = {(r["book"], r["key"], r["last_bar"]) for r in self.led.stops()}
        events = paths["_strategy"].stop_events(live)
        out: dict = {b: [] for b in BOOKS}
        ft_i = paths["_ft"]
        for L, k in events:
            if L < ft_i:
                continue
            for b in BOOKS:
                if abs(paths[b].day[L, k]) > EPS and (b, keys[k], _d(live.sessions[L])) not in known:
                    failed = ls_engine._failed(np.asarray(live.C, dtype=float), np.asarray(live.split, dtype=float),
                                               np.nan_to_num(np.asarray(live.dividend, dtype=float)),
                                               np.nan_to_num(np.asarray(live.spin_value, dtype=float)), L, k)
                    out[b].append((L, keys[k], "failed" if failed else "stopped", float(paths[b].day[L, k])))
        return out

    def _record_stops(self, t, live, paths, now) -> None:
        new = getattr(self, "_found_stops", None)
        if new is None:
            new = self._new_stops(live, paths)
        with self.led.tx() as con:
            for b, items in new.items():
                for L, k, kind, w in items:
                    con.execute("INSERT OR IGNORE INTO stops VALUES (?, ?, ?, ?, ?, ?)",
                                (k, b, _d(live.sessions[L]), kind, _d(t), w))
        self._found_stops = None

    def _explain(self, b, live, paths, s0, diff_keys, frac_only, last) -> tuple[str, dict]:
        """The cause of a restatement: "stopped trading" when a stop found in this run explains every difference,
        "data revised" when the data the booked sessions read changed (their day files, ^IRX, or the betas behind the
        decisions' sizing), otherwise "unexplained" (a bug until shown otherwise)."""
        self._found_stops = self._new_stops(live, paths)
        stops = self._found_stops.get(b, [])
        sess = pd.DatetimeIndex(live.sessions)
        revised = self._inputs_changed(b, live, paths, s0, last)
        detail = {"revised": revised[:20], "stops": [[_d(live.sessions[L]), k, kind] for L, k, kind, _ in stops]}
        if revised:
            return "data revised", detail
        if stops:
            stop_keys = {k for _, k, _, _ in stops}
            first_L = min(L for L, _, _, _ in stops)
            frac_ok = all(int(sess.get_loc(pd.Timestamp(s))) >= first_L for s in frac_only)
            if diff_keys <= stop_keys and int(sess.get_loc(s0)) >= first_L and frac_ok:
                return "stopped trading", detail
        return "unexplained", detail

    def _inputs_changed(self, b, live, paths, s0, last) -> list[str]:
        """What changed in the data behind the booked sessions from s0 - 1 to `last`: day files against the live data,
        and the betas of the decisions whose sizing the path uses."""
        out = []
        sess = pd.DatetimeIndex(live.sessions)
        i0 = max(0, int(sess.get_loc(s0)) - 1)
        i1 = int(sess.get_loc(pd.Timestamp(last)))
        for i in range(i0, i1 + 1):
            old = data_mod.read_day_file(self.days_dir / f"{_d(sess[i])}.csv.gz")
            if old is None:
                continue
            new = data_mod.day_frame(live, i, keys=[n for n in old.loc[old["kind"] == "key", "name"]])
            cmp = data_mod.compare_day(old, new)
            if cmp["revised"]:
                out.append(f"{_d(sess[i])}: " + ", ".join(f"{r['name']} {'/'.join(r['fields'])}"
                                                          for r in cmp["revised"][:5]))
        if any(r["result"] == "differs" for r in self.led.checks() if r["kind"] == "revision" and
               r["session"] >= _d(sess[i0])):
            out.append("a revision recorded earlier")
        strategy = paths["_strategy"]
        betas = strategy.betas(live)
        bs = sorted(betas)
        keys = {str(k): j for j, k in enumerate(live.keys)}
        for dec in self.led.decisions(b):
            d = pd.Timestamp(dec["decide"])
            if d not in sess:
                continue
            di = int(sess.get_loc(d))
            for leg in dec["legs"]:
                if leg["beta"] is None or leg["key"] not in keys:
                    continue
                j = keys[leg["key"]]
                cands = [x for x in bs if x <= di and np.isfinite(betas[x][j])]
                now_beta = float(betas[cands[-1]][j]) if cands else float("nan")
                if not (now_beta == float(leg["beta"])):
                    out.append(f"the beta of {leg['key']} at {dec['decide']} ({dec['sleeve']})")
                    break
            if len(out) > 40:
                break
        return out

    # ------------------------------------------------------------------------------------------ the queue (10.3)
    def _queue(self, t, live, paths) -> None:
        """The targets in force at t+1 against H(t), for both books: the changes the next open would make (at least the
        band) if nothing blocks them. Information only."""
        keys = [str(k) for k in live.keys]
        i = live.D - 2
        band = float(self.params().get("band", 0.0002))
        with self.led.tx() as con:
            con.execute("DELETE FROM queued WHERE session=?", (_d(t),))
            for b in BOOKS:
                p = paths[b]
                h = p.day[i] if i >= p.start else np.zeros(live.K)
                for j in np.flatnonzero(np.abs(p.targets_next - h) >= band - EPS):
                    con.execute("INSERT OR REPLACE INTO queued VALUES (?, ?, ?, ?, ?)",
                                (_d(t), b, keys[j], float(h[j]), float(p.targets_next[j])))

    # ------------------------------------------------------------------------------------------ checks (11)
    def _stored_replays(self, t, live, now) -> None:
        """11.2: for each decision day decided in an earlier run and not yet replayed from the stored data, rebuild its
        window from the data as they now stand and compare it with the stored inputs."""
        done = {r["session"] for r in self.led.checks() if r["kind"] == "replay_stored"}
        sess = pd.DatetimeIndex(live.sessions)
        for row in self.led.inputs():
            d = pd.Timestamp(row["decide"])
            if _d(d) in done or d >= t or d not in sess or not row["kept"]:
                continue
            decs = [x for x in self.led.decisions("stack") if x["decide"] == _d(d)]
            sleeves = tuple(s for s in clock.SLEEVES if s in {x["sleeve"] for x in decs})
            detail, result = {}, "ok"
            try:
                stored = data_mod.load_inputs(self.root / row["path"])
                again = decide_mod.decision_window(live, d)
                diff = data_mod.compare_data(stored, again)
                strategy = self.strategy()
                decs_again = decide_mod.decide_at(strategy, again, d, sleeves, window=again)
                facts = decide_mod.leg_facts(strategy, again, decs_again)
                changed = []
                for sid in sleeves:
                    a = decide_mod.by_name(again, decs_again[sid], facts[sid])
                    if decide_mod.same_decision(self._stored_decision("stack", sid, d), a):
                        changed.append(sid)
                if not diff:
                    if changed:
                        result = "differs"
                    detail = {"arrays": "equal", "decisions_changed": changed}
                else:
                    detail = {"arrays": "revised after the decision", "fields": diff[:20], "decisions_changed": changed}
            except Exception as exc:  # noqa: BLE001
                result, detail = "error", {"error": f"{type(exc).__name__}: {data_mod._short(exc)}"}
            with self.led.tx() as con:
                self.led.add_check(con, d, "replay_stored", result, detail, _iso(now))
                if result != "ok":
                    self.led.incident(con, d, "replay_stored", detail, _iso(now))
                elif detail.get("arrays") != "equal":
                    self.led.incident(con, d, "replay_stored:revised", detail, _iso(now))

    def _revisions(self, t, live, now) -> None:
        """7.7: each booked session's day file against the same session in the run's fresh data, once, at the first run
        after the one that booked it."""
        done = {r["session"] for r in self.led.checks() if r["kind"] == "revision"}
        sess = pd.DatetimeIndex(live.sessions)
        for r in self.led.sessions():
            if r["book_status"] != "DONE" or r["session"] in done or r["booked_by"] == _d(t):
                continue
            s = pd.Timestamp(r["session"])
            if s not in sess:
                continue
            old = data_mod.read_day_file(self.days_dir / f"{_d(s)}.csv.gz")
            if old is None:
                continue
            i = int(sess.get_loc(s))
            new = data_mod.day_frame(live, i, keys=[n for n in old.loc[old["kind"] == "key", "name"]])
            cmp = data_mod.compare_day(old, new)
            with self.led.tx() as con:
                self.led.add_check(con, s, "revision", "differs" if cmp["revised"] else "ok", cmp, _iso(now))
                if cmp["revised"]:
                    self.led.incident(con, s, "revision", cmp["revised"][:20], _iso(now))

    def _vendor(self, t, now, first: bool) -> None:
        frames = self.provider.vendor_frames(self, t) if hasattr(self.provider, "vendor_frames") else None
        if not frames:
            return
        prev = [r for r in self.led.checks() if r["kind"] == "vendor"]
        if any(r["session"] == _d(t) for r in prev):
            return
        alpaca, yahoo = frames
        res = data_mod.vendor_check(alpaca, yahoo, since=data_mod.FUND_FROM)
        with self.led.tx() as con:
            self.led.add_check(con, t, "vendor", res["result"], res, _iso(now))
            if res["result"] == "differs" and (not prev or prev[-1]["result"] != "differs"):
                self.led.incident(con, t, "vendor", res, _iso(now))

    def _kill_and_notice(self, now) -> None:
        if self.positions_only:
            return
        marks = self.led.marks("stack")
        if not marks:
            return
        meta = self.led.meta()
        levels = checks.kill_levels()
        if levels.get("set") and meta.get("kill_sha") != levels.get("sha"):
            with self.led.tx() as con:
                self.led.set_meta(con, kill_p95=levels["p95"], kill_p99=levels["p99"], kill_sha=levels["sha"],
                                  kill_source=levels["source"])
        dd = checks.drawdown([m["daily_net"] for m in marks])
        control_marks = {m["session"]: m for m in self.led.marks("control")}
        records = [(m["session"], m["e_close"] < control_marks[m["session"]]["e_close"]) for m in marks
                   if clock.is_month_end(m["session"]) and m["session"] in control_marks]
        on, _ = checks.notice(records)
        warns = checks.warnings_for(dd, levels, on)
        last = marks[-1]["session"]
        flags = self.led.flags()
        with self.led.tx() as con:
            for name in ("kill_p95", "kill_p99", "notice"):
                text = next((w for n, w in warns if n == name), None)
                if text and name not in flags:
                    self.led.incident(con, last, f"warning:{name}", {"text": text}, _iso(now))
                self.led.set_flag(con, name, text, _iso(now))

    def _verdicts(self, now) -> None:
        """11.5: the clean verdict of every session that has none yet, written once all its checks are done (or as soon
        as it is known not to be clean). The reason kept is the most telling: problems(cfg), then the decision, then the
        self-checks, then an unexplained restatement, then a late booking."""
        meta = self.led.meta()
        if not meta.get("first_run"):
            return
        chk: dict = {}
        for r in self.led.checks():
            chk.setdefault((r["session"], r["kind"]), []).append(r["result"])
        restated = self.led.restatements()
        in_force = json.loads(meta.get("in_force") or "[]")
        with self.led.tx() as con:
            for r in self.led.sessions():
                if r["clean"] is not None or r["session"] < meta["first_run"]:
                    continue                    # before the first run: a first run that failed at its cutoff
                s = r["session"]
                why, pending = [], False
                probs = json.loads(r["problems"] or "[]")
                if probs:
                    why.append(probs[0])
                decision_day = bool(r["monthly"] or r["weekly"])
                if r["first_run"]:
                    days = in_force
                else:
                    days = [s] if decision_day and r["decide_status"] == "DONE" else []
                    if decision_day:
                        if r["decide_status"] in ("SKIPPED", "FAILED"):
                            why.append(r["decide_error"] or r["decide_status"])
                        elif r["decide_status"] != "DONE":
                            pending = True
                for d in days:
                    ex = chk.get((d, "replay_exact"), [])
                    st = chk.get((d, "replay_stored"), [])
                    if any(x != "ok" for x in ex + st):
                        why.append(messages.reason("REPLAY", d=d))
                    elif not ex or not st:
                        pending = True
                if not r["first_run"]:
                    if r["book_status"] != "DONE":
                        pending = True
                    else:
                        if not self.positions_only:
                            for kind in ("reconcile", "engine"):
                                if any(x != "ok" for x in chk.get((s, kind), [])):
                                    why.append(messages.reason("RECONCILE" if kind == "reconcile" else "ENGINE",
                                                               book=self._failed_book(s, kind)))
                        bad = [x for x in restated if x["found"] == s and x["cause"] == "unexplained"]
                        if bad:
                            why.append(messages.reason("UNEXPLAINED", book="card's" if bad[0]["book"] == "stack"
                                                       else "control"))
                        if not self.positions_only and any(x != "ok" for x in chk.get((s, "path"), [])):
                            why.append(messages.reason("PATH", book=self._failed_book(s, "path")))
                        nxt_open = cal.session_open(clock.next_session(s))
                        if r["booked_at"] and clock.as_ny(r["booked_at"]) >= nxt_open:
                            why.append(messages.reason("LATE", d=s, n=_d(clock.next_session(s))))
                if why:
                    self.led.update_session(con, s, clean=0, why_not_clean=why[0], check_status="DONE")
                elif not pending:
                    self.led.update_session(con, s, clean=1, why_not_clean=None, check_status="DONE")

    def _failed_book(self, s, kind) -> str:
        for r in self.led.checks(s):
            if r["kind"] == kind and r["result"] != "ok":
                b = json.loads(r["detail"] or "{}").get("book", "stack")
                return "card's" if b == "stack" else "control"
        return "card's"

    def _prune(self) -> None:
        rows = self.led.inputs()
        kept = [r for r in rows if r["kept"]]
        drop = kept[:-decide_mod.INPUTS_KEPT] if len(kept) > decide_mod.INPUTS_KEPT else []
        if not drop:
            return
        with self.led.tx() as con:
            for r in drop:
                p = self.root / r["path"]
                if p.exists():
                    p.unlink()
                con.execute("UPDATE inputs SET kept=0 WHERE decide=?", (r["decide"],))

    # ------------------------------------------------------------------------------------------ the plan (14.2)
    def plan(self, now) -> list[tuple[str, str]]:
        """What a run would do now (read-only): [] when no run may start, before the start, or while the retry backoff
        applies; otherwise the due steps."""
        now = clock.as_ny(now)
        if clock.may_start(now):
            return []
        t = clock.latest_due_session(now)
        if t < self._first_session():
            return []
        meta = self.led.meta()
        row = self.led.session(t)
        if row is not None and _backoff(row, now):
            return []
        if not meta.get("first_run"):
            if now >= clock.decision_deadline(t) or (row is not None and row.get("decide_status") == "FAILED"):
                return []
            return [("first run", _d(t))]
        return self._due_steps(t, now, meta, row)

    def _due_steps(self, t, now, meta, row) -> list[tuple[str, str]]:
        """The steps still due for the latest due session t once the first run is done; [] when t is complete, and a
        run then is a true no-op (6.3: a step already done is skipped; D9)."""
        steps = []
        dd = self.led.data_day(t)
        if row is None or row["data_status"] in (None, "NONE", "ERROR") or dd is None:
            steps.append((_d(t), "data"))
        if clock.deciding_sleeves(t) and (row is None or row["decide_status"] in (None, "NONE")) \
                and now < clock.decision_deadline(t):
            steps.append((_d(t), "decide"))
        booked = {r["session"] for r in self.led.sessions() if r["book_status"] == "DONE"}
        ft = pd.Timestamp(meta["first_trade"])
        for s in clock.sessions_between(ft, t):
            if _d(s) not in booked:
                steps.append((_d(s), "book"))
        for r in self.led.sessions():
            if (r["monthly"] or r["weekly"]) and not r["first_run"] and r["decide_status"] in (None, "NONE") \
                    and now >= clock.decision_deadline(r["session"]):
                steps.append((r["session"], "skip"))
        if steps:
            steps.append((_d(t), "check"))
        return steps


def _backoff(row: dict, now) -> bool:
    """6.6: after five attempts on a session, one run every 20 minutes; but a decision waiting for its fund inputs
    gets a look every 4 minutes in the 10 minutes before its cutoff, so inputs that arrive then are still used."""
    if int(row.get("attempts") or 0) < 5 or not row.get("last_attempt"):
        return False
    now = clock.as_ny(now)
    since = now - clock.as_ny(row["last_attempt"])
    if row.get("fund_wait") and row.get("decide_status") in (None, "NONE"):
        cut = clock.fund_cutoff(row["session"])
        if cut - pd.Timedelta(minutes=10) <= now < cut and since >= pd.Timedelta(minutes=4):
            return False
    return since < pd.Timedelta(minutes=20)


# ====================================================================================================== the run's entry
def tick_hook(live_clock=None, deadline: float | None = None, root=None, provider=None, now=None) -> dict:
    """One run of whatever is due (`qlab stackbot tick`, inside qlab.stackbot.runner's lock and time budget). Inside
    the forbidden interval it opens nothing."""
    when = now if now is not None else (live_clock() if live_clock is not None else clock.as_ny(None))
    quiet = clock.may_start(when)
    if quiet:
        return {"quiet": quiet}
    cfg = config_mod.load()
    if cfg is None or not cfg.enabled:
        return {"off": True}
    bot = StackBot(cfg, Path(root) if root is not None else default_root(), provider or data_mod.AlpacaProvider())
    try:
        out = bot.run(when, deadline=deadline)
        out["notes"] = list(bot.notes)
        return out
    finally:
        bot.close()


# ====================================================================================================== status (13)
def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _lock_holder(root: Path) -> dict | None:
    from . import runner
    try:
        return runner.holder(root)
    except Exception:  # noqa: BLE001
        return None


def status(now=None, root=None, cfg=None, cfg_state: str | None = None, full: bool = False) -> dict:
    """Everything the line and the full status say, read-only: the config, the ledger, the lock and its run files, and
    var/lab.db for the label. Writes nothing and downloads nothing."""
    now = clock.as_ny(now)
    root = Path(root) if root is not None else default_root()
    lab, research = checks.label()
    out: dict = {"now": now.isoformat(), "label": lab, "research_status": research}
    state = cfg_state
    if cfg is None and state is None:
        try:
            cfg = config_mod.load()
            state = "absent" if cfg is None else ("on" if cfg.enabled else "off")
        except config_mod.StackConfigError as exc:   # in place but unreadable: an ERROR, never "not in place"
            cfg, state = None, "error"
            out["config_error"] = str(exc)
    elif state is None:
        state = "on" if cfg.enabled else "off"
    path = config_mod.config_file()
    out["config"] = {"state": state, "path": "config/stackbot.yaml", "start": _d(cfg.start) if cfg else "-"}
    if cfg is not None:
        try:
            ok = cfg.card_sha256 is not None and config_mod.card_sha256(cfg.card_file()) == cfg.card_sha256
        except OSError:
            ok = False
        out["config"]["card_sha"] = "ok" if ok else "DIFFERS"
        if not cfg.fingerprint:
            out["config"]["rules"] = "not sealed"
        elif full:
            try:
                from .fingerprint import behaviour_sha
                same = behaviour_sha(cfg.params()) == cfg.fingerprint
            except Exception:  # noqa: BLE001 - code that cannot run on the made-up data has changed
                same = False
            out["config"]["rules"] = f"unchanged since sealed (fingerprint {cfg.fingerprint})" if same else "CHANGED"
        else:
            out["config"]["rules"] = f"sealed (fingerprint {cfg.fingerprint})"
        out["start"] = _d(cfg.start)
    db = root / "state.db"
    led = None
    if db.exists():
        try:
            led = Ledger(db, readonly=True)
            out["ledger"] = "ok"
        except Exception:  # noqa: BLE001
            out["ledger"] = "unreadable"
    else:
        out["ledger"] = "absent"
    try:
        _fill_status(out, led, cfg, root, now, path)
    finally:
        if led is not None:
            led.close()
    return out


def _fill_status(out: dict, led, cfg, root: Path, now, path) -> None:
    meta = led.meta() if led is not None else {}
    if led is not None:
        marks = {b: led.marks(b) for b in BOOKS}
        if marks["stack"]:
            m = marks["stack"][-1]
            mc = next((x for x in marks["control"] if x["session"] == m["session"]), None)
            out["last_booked"] = {"session": m["session"], "holds": (m["n_long"], m["n_short"], m["gross"]),
                                  "total": (m["total_return"], mc["total_return"] if mc else 0.0),
                                  "since": meta.get("first_trade"),
                                  "finished": _finished(led, m["session"])}
        elif meta.get("positions_only") == "1":
            held = led._rows("SELECT session FROM held WHERE book='stack' ORDER BY session DESC LIMIT 1")
            if held:
                s = held[0]["session"]
                hs = led.held("stack", s)
                day = [v[1] for v in hs.values()]
                out["last_booked"] = {"session": s, "holds": (sum(1 for v in day if v > EPS),
                                                              sum(1 for v in day if v < -EPS),
                                                              sum(abs(v) for v in day)),
                                      "positions_only": True, "since": meta.get("first_trade"), "finished": None}
    if out["config"]["state"] in ("absent", "off", "error") or out["ledger"] == "unreadable":
        _fill_full(out, led, meta, cfg, root, now)
        return
    t = clock.latest_due_session(now)
    start = pd.Timestamp(cfg.start) if cfg is not None else None
    first_session = (start if cal.is_session(start) else clock.next_session(start)) if start is not None else None
    if led is None or not meta.get("first_run"):
        if first_session is None or t < first_session:
            out["not_started"] = True
            _fill_full(out, led, meta, cfg, root, now)
            return
    d = t
    out["due"] = _d(d)
    out["due_at"] = clock.run_time(d).isoformat()
    row = led.session(d) if led is not None else None
    holder = _lock_holder(root)
    out["lock"] = holder
    if meta.get("first_run") == _d(d):
        q = {b: led.queued(d, b) for b in BOOKS}
        hold = lambda rows: (sum(1 for r in rows if r["target"] > EPS), sum(1 for r in rows if r["target"] < -EPS),  # noqa: E731
                             sum(abs(r["target"]) for r in rows))
        err = None                          # the first run's session is not clean: a self-check or problems(cfg)
        if row is not None and row["clean"] == 0 and row["why_not_clean"]:
            err = row["why_not_clean"]
        elif row is not None and json.loads(row["problems"] or "[]"):
            err = json.loads(row["problems"])[0]
        else:
            for day in json.loads(meta.get("in_force") or "[]"):
                if any(c["kind"] in ("replay_exact", "replay_stored") and c["result"] != "ok" for c in led.checks(day)):
                    err = messages.reason("REPLAY", d=day)
                    break
        out["first_run_line"] = {"next": _d(clock.next_session(d)), "stack": hold(q["stack"]),
                                 "control": hold(q["control"]), "error": err}
    elif row is not None and row["book_status"] == "DONE":
        out["booked"] = _booked_line(led, meta, d)
    else:
        why = None
        if row is not None and row.get("last_error"):
            why = row["last_error"]
        elif row is not None and row.get("decide_error"):
            why = row["decide_error"]
        died = _died_text(root)
        if why is None and died:
            why = died
        out["due_error"] = why or _waits_for(led, root, d)
    _fill_full(out, led, meta, cfg, root, now)


def _waits_for(led, root: Path, d) -> str | None:
    """Sessions are booked in order, so one that waits for its data holds back every later one, and the reason is on its
    own row only. What the line says of session d then, when a run has started since d was due (until 2026-12-25 it said
    that none had)."""
    start = _read_json(root / "last_start.json") or {}
    if led is None or float(start.get("at") or 0.0) < clock.run_time(d).timestamp():
        return None
    for r in led.sessions():
        if r["session"] < _d(d) and r["book_status"] == "PENDING" and r["last_error"]:
            why = r["last_error"]
            if why.startswith("not booked (") and why.endswith(")"):
                why = why[len("not booked ("):-1]
            return messages.reason("NOT_BOOKED_WAITS", d=r["session"], why=why)
    return None


def _finished(led, s) -> str | None:
    rows = led._rows("SELECT booked_at FROM sessions WHERE session=?", (s,))
    if rows and rows[0]["booked_at"]:
        return f"{clock.as_ny(rows[0]['booked_at']):%H:%M:%S}"
    return None


def _died_text(root: Path) -> str | None:
    from . import runner
    start = _read_json(root / "last_start.json")
    if not start or start.get("at") is None:
        return None
    finish = _read_json(root / "last_finish.json") or {}
    when = pd.Timestamp(float(start["at"]), unit="s", tz="UTC").tz_convert(clock.NY)
    if finish.get("at") is not None and float(finish["at"]) >= float(start["at"]):
        if finish.get("killed"):
            return messages.reason("KILLED", HH_MM=f"{when:%H:%M}")
        if finish.get("died"):
            return messages.reason("DIED", HH_MM=f"{when:%H:%M}")
        return None
    if time.time() - float(start["at"]) >= runner.DIED_AFTER and runner.holder(root) is None:
        return messages.reason("DIED", HH_MM=f"{when:%H:%M}")
    return None


def _booked_line(led, meta, d) -> dict:
    """The booked case of the line (13.1) for session d."""
    m = {b: led.mark(d, b) for b in BOOKS}
    if m["stack"] is None:
        hs = led.held("stack", d)
        day = [v[1] for v in hs.values()]
        row = led.session(d)
        return {"holds": (sum(1 for v in day if v > EPS), sum(1 for v in day if v < -EPS), sum(abs(v) for v in day)),
                "positions_only": True, "since": meta.get("first_trade"), "error": _line_error(led, d),
                "rebalance": bool((row["monthly"] or row["weekly"]) and led.queued(d, "stack")), "restated": False,
                "warnings": [], "next": _d(clock.next_session(d))}
    cap = float(meta.get("capital") or 10000.0)

    def today_of(b):
        prev = led.mark(clock.previous_session(d), b)
        e0 = float(prev["e_close"]) if prev is not None and not m[b]["first"] else cap
        return float(m[b]["e_close"]) / e0 - 1.0

    row = led.session(d)
    rebalance = bool((row["monthly"] or row["weekly"]) and led.queued(d, "stack"))
    restated = any(r["found"] == _d(d) and _worth_saying(r) for r in led.restatements())
    error = _line_error(led, d)
    flags = led.flags()
    warnings = [flags[n] for n in ("kill_p99", "kill_p95", "notice", "prices_missing") if flags.get(n)]
    if flags.get("kill_p99") and flags.get("kill_p95"):
        warnings = [w for w in warnings if w != flags["kill_p95"]]
    if error and flags.get("prices_missing") and flags["prices_missing"] in error:      # the ERROR names it already
        warnings.remove(flags["prices_missing"])
    # a single stock's price is said on one evening: that of the session it was missed on or, when that one was booked
    # later, the evening it was
    tonight = {r["session"] for r in led.sessions() if r["booked_by"] == _d(d)}
    warnings += [json.loads(x["detail"])["text"] for x in led.incidents() if x["cause"] == "price_gone" and
                 x["session"] in tonight]
    return {"holds": (m["stack"]["n_long"], m["stack"]["n_short"], m["stack"]["gross"]),
            "today": (today_of("stack"), today_of("control")),
            "total": (m["stack"]["total_return"], m["control"]["total_return"]), "since": meta.get("first_trade"),
            "error": error, "rebalance": rebalance, "restated": restated, "warnings": warnings,
            "next": _d(clock.next_session(d))}


def _missing_now(flags: dict) -> str | None:
    """Every price the status names as missing: the lasting ones and the single stock bars that are gone."""
    gone = {k.split("_")[0]: v for k, v in json.loads(flags.get("prices_gone") or "{}").items()}
    return messages.joined(flags.get("prices_missing"), messages.missing("price", gone, "stocks"))


def _worth_saying(r: dict) -> bool:
    """Whether the line says a restatement: from one cent on that book's equity (B051: a price revised in its last
    digits moved it by less, and the line said "restated" every evening). A row without money (positions only) counts."""
    if r["booked_equity"] is None or r["restated_equity"] is None:
        return True
    return abs(float(r["restated_equity"]) - float(r["booked_equity"])) >= RESTATED_FROM - 1e-9


def _line_error(led, d) -> str | None:
    """The ERROR of the booked case: the reason of the earliest session booked by the same run (the session itself
    included) that is not clean or, for the session itself, already known not to be (its decision SKIPPED or FAILED, a
    check that differed, an unexplained restatement, problems(cfg))."""
    rows = [r for r in led.sessions() if r["booked_by"] == _d(d) and r["book_status"] == "DONE"]
    rows.sort(key=lambda r: r["session"])
    for r in rows:
        if r["clean"] == 0 and r["why_not_clean"]:
            return r["why_not_clean"]
        why = _known_not_clean(led, r)
        if why:
            return why
    return None


def _known_not_clean(led, r) -> str | None:
    s = r["session"]
    probs = json.loads(r["problems"] or "[]")
    if probs:
        return probs[0]
    if r["decide_status"] in ("SKIPPED", "FAILED"):
        return r["decide_error"] or r["decide_status"]
    if (r["monthly"] or r["weekly"]) and r["decide_status"] in (None, "NONE") and r["decide_error"]:
        return r["decide_error"]
    for c in led.checks(s):
        if c["kind"] in ("replay_exact", "replay_stored") and c["result"] != "ok":
            return messages.reason("REPLAY", d=s)
        if c["kind"] in ("reconcile", "engine") and c["result"] != "ok":
            b = json.loads(c["detail"] or "{}").get("book", "stack")
            return messages.reason("RECONCILE" if c["kind"] == "reconcile" else "ENGINE",
                                   book="card's" if b == "stack" else "control")
    for x in led.restatements():
        if x["found"] == s and x["cause"] == "unexplained":
            return messages.reason("UNEXPLAINED", book="card's" if x["book"] == "stack" else "control")
    for c in led.checks(s):
        if c["kind"] == "path" and c["result"] != "ok":
            b = json.loads(c["detail"] or "{}").get("book", "stack")
            return messages.reason("PATH", book="card's" if b == "stack" else "control")
    return None


def _fill_full(out: dict, led, meta, cfg, root: Path, now) -> None:
    """The extra facts of the full status (13.2)."""
    if led is None:
        return
    out["first"] = {"first_run": meta.get("first_run"), "first_trade": meta.get("first_trade"),
                    "history_from": meta.get("history_from"), "in_force": json.loads(meta.get("in_force") or "[]")}
    books = {}
    costs = {}
    for b, name in (("stack", "book"), ("control", "control")):
        ms = led.marks(b)
        if not ms:
            continue
        m = ms[-1]
        prev = ms[-2]["e_close"] if len(ms) > 1 else float(meta.get("capital") or 10000.0)
        books[name] = {"equity": m["e_close"], "since_start": m["total_return"], "today": m["e_close"] / prev - 1.0,
                       "n_long": m["n_long"], "n_short": m["n_short"], "gross": m["gross"], "long": m["long_value"],
                       "short": m["short_value"], "cash": m["cash"], "idle": m["idle_cash"],
                       "proceeds": m["short_proceeds"]}
        costs[b] = {"trading": sum(x["trading_cost"] + (x["stop_cost"] or 0.0) for x in ms),
                    "borrow": sum(x["borrow_fee"] for x in ms), "bill": sum(x["bill_charge"] for x in ms)}
    out["books"], out["costs"] = books, costs
    sleeves = []
    rows = {s: r for s, r in ((r["session"], r) for r in led.sessions())}
    for sid in clock.SLEEVES:
        ds = [x for x in led.decisions("stack") if x["sleeve"] == sid]
        if not ds:
            continue
        x = ds[-1]
        text = f"{sid} {x['decide']} " + ("cash (its rule gave no legs)" if x["cash"] else
                                          f"{len(x['long'])} long / {len(x['short'])} short")
        later = [r for s, r in rows.items() if s > x["decide"] and r["decide_status"] in ("SKIPPED", "FAILED")
                 and json.loads(r["decide_detail"] or "{}").get(sid) in ("SKIPPED", "FAILED")]
        if later:
            text += f" | carried from {x['decide']} ({later[-1]['decide_status']} {later[-1]['session']})"
        sleeves.append(text)
    out["sleeves"] = sleeves
    last_q = led._rows("SELECT MAX(session) AS s FROM queued")[0]["s"]
    if last_q:
        q = led.queued(last_q, "stack")
        out["next_open_day"] = _d(clock.next_session(last_q))
        if q:
            kinds = {"buy": 0, "sell": 0, "short": 0, "cover": 0, "flip": 0}
            for r in q:
                kinds[book.fill_kind(float(r["held"]), float(r["target"]))] += 1
            traded = sum(abs(float(r["target"]) - float(r["held"])) for r in q)
            out["next_open"] = (f"{len(q)} keys change (buys {kinds['buy']}, sells {kinds['sell']}, shorts "
                                f"{kinds['short']}, covers {kinds['cover']}, flips {kinds['flip']}); traded "
                                f"{100 * traded:.1f}% of the book")
    ck = {}
    for r in led.checks():
        ck[r["kind"]] = (r["result"], r["session"])
    out["checks"] = {k: f"{'ok' if v[0] == 'ok' else 'DIFFERS'} ({v[1]})" for k, v in ck.items()}
    out["clean"] = led.clean_counts()
    dd = led._rows("SELECT * FROM data_days WHERE keys_wanted IS NOT NULL ORDER BY session DESC LIMIT 1")
    if dd:
        r = dd[0]
        top_live = feed.load_live_top(root / "top200_live.csv")
        own = str(top_live["month"].astype(str).min()) if top_live is not None and len(top_live) else "-"
        revs = [x for x in led.checks() if x["kind"] == "revision" and x["result"] == "differs"]
        out["data"] = {"session": r["session"], "keys_with_bar": r["keys_with_bar"], "keys_wanted": r["keys_wanted"],
                       "funds": r["funds_with_bar"], "irx_last": r["irx_last"], "lists_to": r["top_month"],
                       "own_from": own, "vendor": (ck.get("vendor") or ("-",))[0],
                       "missing": _missing_now(led.flags()),
                       "revisions": len(revs), "revision_last": revs[-1]["session"] if revs else "-"}
    lv = {"set": meta.get("kill_p95") is not None}
    if lv["set"]:
        ms = led.marks("stack")
        lv.update(p95=float(meta["kill_p95"]), p99=float(meta["kill_p99"]), source=meta.get("kill_source"),
                  drawdown=checks.drawdown([m["daily_net"] for m in ms]))
    out["kill"] = lv
    stack_m = {m["session"]: m for m in led.marks("stack")}
    control_m = {m["session"]: m for m in led.marks("control")}
    recs = [(s, stack_m[s]["e_close"] < control_m[s]["e_close"]) for s in sorted(stack_m)
            if s in control_m and clock.is_month_end(s)]
    out["notice_below"] = checks.notice(recs)[1]
    out["restatements"] = led.restatements()
    spells = led.spells()
    states = led.rng_states()
    out["control_draws"] = {"open": sum(1 for s in spells if s["end_decide"] is None),
                            "dropped": sum(1 for s in spells if s["control_key"] is None),
                            "state_for": max((k for k, v in states.items() if v[1]), default=None)}
    out["runs"] = [f"{r['started']} to {r['finished'] or '-'}: {r['error'] or 'ok'}" for r in led.runs(3)]
    out["incidents"] = [f"{r['session']} {r['cause']}" for r in reversed(led.incidents()[-5:])]
