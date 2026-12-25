"""The daily message: every bot in one small table, beside the account it must beat and the market; then what each bot
did, what went wrong, and whether anything needs the owner. Short enough to read on a phone in half a minute.

`qlab brief` prints it and only reads. With `--send` it is also recorded in reports/ops/notes.md and sent to Discord;
the two weekday check-ins run that, so no figure in a note is typed by hand (12 of the 19 evening notes written since
D09 started had a wrong one, and none had D09's result).

A warning is told once, in the first message after it happened. It is told again only while it is still true (the kill
switch is on, a price is still missing), never because it is still in a log. What cannot be read or checked is said,
and never hides anything else.

The figures are the bots' own records, but for the fund bots and their copies: H004 and H007 are recorded, not traded,
so theirs is what the rules would have made since the promotion, a missed order window included.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import re
import shutil
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

from .. import cal
from ..data import price_check
from ..live.paths import Paths

NY = "America/New_York"
LEVELS = ("INFO", "WARNING", "ERROR", "CRITICAL")
FUNDS = {"IEF": "IEF (Treasuries)", "TLT": "TLT (long Treasuries)"}
EVENING_FROM = pd.Timedelta(minutes=20)         # after the close: no evening message before it
LATE_AFTER = pd.Timedelta(minutes=35)           # after the close: a close that is still not booked by then is late
MORNING_FROM = pd.Timedelta(minutes=50)         # before the open: no morning message before the decision for it is due
MAX_TICK_AGE_MIN = 15
MIN_FREE_GB = 5.0
MAX_ITEMS = 6
BACKUP_AGE = pd.Timedelta(days=2)               # one night may be missed (the Mac was off); two are told
UNSENT_AGE = pd.Timedelta(hours=1)              # the tick offers a message again every two minutes
PRICE_CHECK_AGE = pd.Timedelta(days=4)


@dataclass
class Item:
    """One thing that went wrong or is still wrong. `owner`: only the owner can end it. `stops`: the lab is not ready
    for the open while it lasts."""
    text: str
    level: str = "WARNING"
    owner: bool = False
    stops: bool = False


@dataclass
class Row:
    """A line of the table. The returns are fractions, after costs and with the interest on idle cash; None: unknown."""
    name: str
    today: float | None = None
    so_far: float | None = None
    rival: float | None = None
    market: float | None = None
    holds: str = ""


@dataclass
class Part:
    """What one family of bots adds to the message."""
    rows: list[Row] = field(default_factory=list)
    did: list[str] = field(default_factory=list)            # what they did in the session
    ahead: list[str] = field(default_factory=list)          # what they are due to do next (the morning message)
    items: list[Item] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)         # bots that did not do all of the session's work
    running: list[str] = field(default_factory=list)        # those of them that may still be at it


@dataclass
class Message:
    """`at`: when the records were read; the next message takes over from there. `running`: the bots that may still be
    working on the session."""
    level: str
    title: str
    text: str
    at: pd.Timestamp | None = None
    running: list[str] = field(default_factory=list)


@dataclass
class Look:
    """What a message is about: the session, the moment it is written, the last time the owner was told anything, and
    whether it is about now (a past day has no scheduler or disk to check)."""
    paths: Paths
    session: pd.Timestamp
    at: pd.Timestamp
    told: pd.Timestamp
    live: bool
    market: "Market"


# --------------------------------------------------------------------------------------------- the market
class Market:
    """SPY, dividends included, from the lab's stored daily file. A file nobody can read gives no figure, and `trouble`
    names the error."""

    def __init__(self, frame: pd.DataFrame | None = None):
        self.trouble = None
        if frame is None:
            from ..data import store
            try:
                frame = store.load("SPY")
            except Exception as exc:  # noqa: BLE001 - the message must go out
                self.trouble = type(exc).__name__
                frame = pd.DataFrame(columns=["open", "close", "dividend"], index=pd.DatetimeIndex([]), dtype=float)
        self.px = frame[frame["close"].notna()]

    def day(self, session) -> float | None:
        """The session's move from the close before it; None when either close is missing."""
        s = _naive(session)
        before = _naive(cal.previous_session(s))
        if s not in self.px.index or before not in self.px.index:
            return None
        row = self.px.loc[s]
        return float((row["close"] + _number(row["dividend"])) / self.px.loc[before, "close"] - 1.0)

    def since(self, first, how: str, until) -> float | None:
        """From the open (`how` "open") or the close ("close") of `first` to the close of `until`."""
        first, until = _naive(first), _naive(until)
        px = self.px.loc[:until]
        if first not in px.index or until not in px.index:
            return None
        after = px[px.index > first]
        growth = float(((after["close"] + after["dividend"].fillna(0.0))
                        / px["close"].shift(1).loc[after.index]).prod())
        if how == "open":
            growth *= float(px.loc[first, "close"] / px.loc[first, "open"])
        return growth - 1.0

    def close(self, session) -> float | None:
        s = _naive(session)
        return float(self.px.loc[s, "close"]) if s in self.px.index else None


# --------------------------------------------------------------------------------------------- small helpers
def _naive(day) -> pd.Timestamp:
    ts = pd.Timestamp(day)
    return (ts.tz_convert(NY).tz_localize(None) if ts.tzinfo is not None else ts).normalize()


def _ny(t) -> pd.Timestamp:
    ts = pd.Timestamp(t)
    return ts.tz_localize(NY) if ts.tzinfo is None else ts.tz_convert(NY)


def _utc(t) -> pd.Timestamp:
    ts = pd.Timestamp(t)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _iso(day) -> str:
    return f"{_naive(day):%Y-%m-%d}"


def day_words(day, weekday: bool = False) -> str:
    d = _naive(day)
    return (f"{d:%a} " if weekday else "") + f"{d.day} {d:%b}"


def _number(x) -> float:
    return 0.0 if x is None or x != x else float(x)


def _dates(text: str) -> str:
    """2026-12-23 -> 23 Dec, wherever it stands in a sentence."""
    return re.sub(r"\b\d{4}-\d{2}-\d{2}\b", lambda m: day_words(m[0]), text)


def _and(names) -> str:
    names = list(names)
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _few(names, most: int = 4) -> str:
    names = list(names)
    return ", ".join(names) if len(names) <= most else f"{', '.join(names[:most - 1])} and {len(names) - most + 1} more"


def _count(n: int, total: int) -> str:
    if not total:
        return "no bot is on"
    words = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    say = lambda k: words[k] if k < len(words) else str(k)          # noqa: E731
    return f"all {say(total)} bots ran" if n == total else f"{say(n)} of {'the ' if n == 0 else ''}{say(total)} bots ran"


def _stocks(n) -> str:
    return f"{int(n)} stock{'' if int(n) == 1 else 's'}"


def pct(x: float | None) -> str:
    """0.0128 -> +1.3; what rounds to zero has no sign; an unknown figure is a question mark. At most five characters
    below 1,000%, so that the table's columns stay apart."""
    if x is None or x != x:
        return "?"
    text = f"{100.0 * x:+.{0 if abs(x) >= 0.9995 else 1}f}"
    return "0.0" if float(text) == 0.0 else text


def dollars(x: float, signed: bool = False) -> str:
    sign = ("-" if x < 0 else "+") if signed else ("-" if x < 0 else "")
    return f"{sign}${abs(x):,.0f}"


def _settings_of(path: Path) -> dict:
    return (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}


def _open(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def _growth(book: list[tuple], coin: list[tuple], start: float, coin_start: float, how: str, look: Look, name: str) -> Row:
    """A row from two books' values by session: [(session, value)], oldest first, and the capital each started with."""
    if not book:
        return Row(name)
    last, value = book[-1]
    row = Row(name, so_far=value / start - 1.0, market=look.market.since(book[0][0], how, last))
    other = dict(coin)
    if last in other:
        row.rival = other[last] / coin_start - 1.0
    if last == _iso(look.session):
        row.today = value / (book[-2][1] if len(book) > 1 else start) - 1.0
    return row


def _not_booked(look: Look, what: str) -> list[Item]:
    """The morning after a close that never got booked."""
    return [Item(f"{what}: the close of {day_words(cal.previous_session(look.session))} is not booked.", "ERROR", stops=True)]


def _unfinished(out: Part, look: Look, names: list[str], who: str | None = None, why: str | None = None) -> None:
    """A session's close that `names` have not booked: no fault while they may still be at it (a run that failed is
    tried again every two minutes), and then told, with the reason when there is one."""
    out.missed += names
    if look.at < cal.session_close(look.session) + LATE_AFTER:
        out.running += names
    elif why:
        out.items.append(Item(f"{who or _and(names)}: {_dates(why)}.", "ERROR"))
    else:
        of = "today's close" if _naive(look.at) == look.session else f"the close of {day_words(look.session)}"
        out.items.append(Item(f"{who or _and(names)}: {of} is not booked."))


# --------------------------------------------------------------------------------------------- the fund bots
LISTED = ("shadow", "paper", "suspended")


def _short(bot_id: str) -> str:
    return str(bot_id).split("_")[0].upper()


def _fund_names(paths: Paths) -> list[str]:
    bots = _settings_of(paths.config_dir / "bots.yaml").get("bots") or []
    return [_short(b["id"]) for b in bots if b.get("stage") in LISTED]


WAITS = (("quotes", "the live quotes came late"), ("stale", "the prices came late"), ("last bar", "the prices came late"),
         ("refresh failed", "the price download failed"))


def _why(reason: str | None) -> str:
    text = str(reason or "")
    return next((say for key, say in WAITS if key in text), _dates(text) or "no run started in time")


def _held(rows: list[dict]) -> str:
    """What a fund bot's rules hold, from its decisions for one part of the day."""
    held = [(r["symbol"], float(r["strategy_weight"] or 0.0)) for r in rows if float(r["strategy_weight"] or 0.0) > 0]
    if not held:
        return "cash"
    return ", ".join(FUNDS.get(s, s) if w > 0.995 else f"{w:.0%} {s}" for s, w in held)


def _named(text, names: dict[str, str]) -> list[str]:
    """The fund bots that one of the lab's own warnings names, or their coin-flip copies when it names only those."""
    words = set(re.findall(r"\w+", str(text or "")))
    return [n for i, n in names.items() if i in words] or \
        [f"{n}'s coin-flip copy" for i, n in names.items() if f"{i}_coin" in words]


def _fund_returns(entry: dict, promoted: str | None, until):
    from ..research.monitor import total_returns
    return total_returns(entry, promoted, until)


def _fund(look: Look, morning: bool = False) -> Part:
    from ..research.monitor import promoted_date
    bots = _settings_of(look.paths.config_dir / "bots.yaml").get("bots") or []
    mine = [b for b in bots if b.get("stage") in LISTED]
    out = Part()
    if not mine:
        return out
    names = {b["id"]: _short(b["id"]) for b in mine}
    con = _open(look.paths.paper_db)
    try:
        S = _iso(look.session)
        phases = {r["phase"]: dict(r) for r in con.execute("SELECT * FROM phases WHERE session=?", (S,))}
        alerts = [dict(r) for r in con.execute("SELECT * FROM alerts ORDER BY id")]
        decided = [dict(r) for r in con.execute("SELECT * FROM decisions WHERE session IN (?, ?) ORDER BY id",
                                                (S, _iso(cal.previous_session(look.session))))]
        booked_before = con.execute("SELECT 1 FROM phases WHERE session=? AND phase='POST_CLOSE' AND status='DONE'",
                                    (_iso(cal.previous_session(look.session)),)).fetchone() is not None
        idle = con.execute("SELECT COUNT(*) FROM orders WHERE session=? AND state IN ('rejected', 'expired')",
                           (S,)).fetchone()[0]
        risk = {r["bot_id"]: dict(r) for r in con.execute("SELECT * FROM bot_risk")}
        flags = {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM flags")}
    finally:
        con.close()

    until = cal.previous_session(look.session) if morning else look.session
    holding = []
    for b in mine:
        coin = next((c for c in bots if c.get("stage") == "control" and
                     (c["id"] == f"{b['id']}_coin" or (c.get("card") and c.get("card") == b.get("card")))), None)
        r, whole = _fund_returns(b, promoted_date(b, bots), until)
        row = Row(names[b["id"]])
        if len(r):
            first = r.index[0]
            row.so_far = float((1.0 + r).prod() - 1.0)
            row.market = look.market.since(cal.previous_session(first) if whole else first, "close" if whole else "open",
                                           r.index[-1])
            if _naive(r.index[-1]) == _naive(look.session):
                row.today = float(r.iloc[-1])
            if coin is not None:
                c, _ = _fund_returns(coin, promoted_date(coin, bots), r.index[-1])
                row.rival = float((1.0 + c).prod() - 1.0) if len(c) else None
        own = [d for d in decided if d["bot_id"] == b["id"]]
        today = [d for d in own if d["session"] == S]
        if b["stage"] == "suspended":
            row.holds = "suspended"
            out.did.append(f"{row.name}: suspended in config/bots.yaml, so it holds nothing.")
            out.missed.append(row.name)
        elif morning:                        # what it holds today, or what it was to hold overnight
            now = [d for d in today if d["segment"] == "day"] or [d for d in own if d["session"] != S
                                                                  and d["segment"] == "night"]
            row.holds = _held(now) if now else "?"
        else:
            night = [d for d in today if d["segment"] == "night"]
            holding.append((row.name, _held(night) if night else None))
        out.rows.append(row)
    if not morning:
        said: dict[str, list[str]] = {}
        for name, what in holding:
            if what:
                said.setdefault(what, []).append(name)
        out.did += [f"{_and(who)}: in {what}." for what, who in said.items()]

    who = _and(names.values())
    out.items += _missed_windows(who, alerts, look)
    if morning:
        out.items += _before_the_open(who, phases, alerts, look) + ([] if booked_before else _not_booked(look, who))
    else:
        if phases.get("POST_CLOSE", {}).get("status") != "DONE":
            _unfinished(out, look, list(names.values()))
        elif any(phases.get(p, {}).get("status") != "DONE" for p in WINDOWS):
            out.missed += names.values()
    if idle and not morning:
        out.items.append(Item(f"{idle} of the coin-flip copies' paper orders did not trade."))
    out.missed += [n for a in alerts if a["session"] == S and str(a["key"] or "").startswith("stale:")
                   for n in _named(a["body"], names)]                                  # also when the morning told it
    for a in alerts:                         # a phase's own trouble is told above, by how it ended
        key = str(a["key"] or "")
        if a["severity"] == "INFO" or not look.told < _utc(a["at"]) <= look.at or \
                key.startswith(("retry:", "skip:", "dd:")):
            continue
        about = _named(a["body"], names)
        if key == "parity" and about:
            out.items.append(Item(f"{_and(about)}: decided otherwise on {day_words(a['session'])} than the final prices "
                                  "give.", a["severity"]))
        elif key.startswith("stale:") and about:
            at, why = WINDOWS.get(key[6:], key[6:]), _why(a["body"].split(": ", 1)[-1])
            out.items.append(Item(f"{_and(about)}: stood aside at {at} on {day_words(a['session'])} ({why}).",
                                  a["severity"]))
        else:
            out.items.append(Item(f"{_dates(a['title'])}.", a["severity"], owner=a["severity"] == "CRITICAL"))
    for bot, state in risk.items():
        for name in _named(bot, names) if state.get("state") not in (None, "ok") else []:
            out.items.append(Item(f"{name} is {state['state']}: {_number(state.get('dd')):.0%} below its peak.",
                                  "WARNING", owner=bool(state.get("suspended"))))
    if look.live:
        out.items += _checked("range of results", lambda _: _ranges(names), look)
        if flags.get("portfolio_review"):
            out.items.append(Item("The account's fall from its peak waits for your review.", "ERROR", owner=True))
        out.items += _tick(flags.get("last_tick"), look.at)
    return out


WINDOWS = {"PRE_OPEN": "the open", "PRE_CLOSE": "the close"}


def _missed_windows(who: str, alerts: list[dict], look: Look) -> list[Item]:
    """The order windows that closed without a decision since the owner was last told, a sentence for each session."""
    ended: dict[str, list[tuple]] = {}
    for a in alerts:
        kind, _, phase = str(a["key"] or "").partition(":")
        if kind == "skip" and look.told < _utc(a["at"]) <= look.at:
            waits = _waits(alerts, a["session"], phase)
            ended.setdefault(a["session"], []).append(
                (f"at {WINDOWS.get(phase, phase)} ({_why(waits[-1] if waits else None)})", " failed " in a["title"]))
    out = []
    for session, windows in sorted(ended.items()):
        day = "" if session == _iso(look.session) else f" on {day_words(session)}"
        out.append(Item(f"{who}: no decision{day} {' or '.join(w for w, _ in windows)}.",
                        "ERROR" if any(failed for _, failed in windows) else "WARNING",
                        stops=session == _iso(look.session)))
    return out


def _waits(alerts: list[dict], session: str, phase: str) -> list[str]:
    """What a phase of a session waited for, in order."""
    start = f"retry:{phase}:"
    return [str(a["key"])[len(start):] for a in alerts if a["session"] == session and str(a["key"] or "").startswith(start)]


def _before_the_open(who: str, phases: dict, alerts: list[dict], look: Look) -> list[Item]:
    """Whether this morning's decision is made: its window runs from 60 to 12 minutes before the open."""
    status = phases.get("PRE_OPEN", {}).get("status")
    if status == "RETRY":
        waits = _waits(alerts, _iso(look.session), "PRE_OPEN")
        return [Item(f"{who}: no decision for the open yet ({_why(waits[-1] if waits else None)}).", "ERROR")]
    if status is None and look.live and look.at >= cal.session_open(look.session) - MORNING_FROM:
        return [Item(f"{who}: the decision for the open has not run yet.", stops=True)]
    return []


def _ranges(names: dict) -> list[Item]:
    """The written rule: a bot outside the range its own history gives is suspected as a bug or luck first."""
    from ..research import monitor
    out = []
    for r in monitor.check_all():
        flags = [f for f in r.get("flags") or [] if "percentile" in f]
        if r["id"] in names and flags:
            side = "above" if flags[0].startswith("above") else "below"
            out.append(Item(f"{names[r['id']]} is {side} the range its own history gives: a bug or luck until shown "
                            "otherwise."))
    return out


def _tick(last: str | None, at: pd.Timestamp) -> list[Item]:
    age = (at - _ny(last)).total_seconds() / 60.0 if last else None
    if age is not None and age <= MAX_TICK_AGE_MIN:
        return []
    return [Item("The lab's scheduler has " + ("never run." if age is None else f"not run for {age:.0f} minutes."),
                 stops=True)]


# --------------------------------------------------------------------------------------------- the stock bot
def _tickers() -> dict:
    try:
        from ..data import stocks
        t = stocks.spells()
        return dict(zip(t["key"], t["ticker"]))
    except Exception:  # noqa: BLE001 - the key itself starts with the ticker
        return {}


def _stock_names(paths: Paths) -> list[str]:
    return [r["id"] for r in _settings_of(paths.config_dir / "stockbot.yaml").get("rules") or []]


def _stock(look: Look, morning: bool = False) -> Part:
    from ..stockbot.ledger import Ledger
    rules = _stock_names(look.paths)
    out = Part()
    if not rules:
        return Part(did=["The stock bot is stopped: config/stockbot.yaml lists no rule."])
    session = cal.previous_session(look.session) if morning else look.session
    names = _tickers()
    led = Ledger(look.paths.var / "stockbot" / "state.db", readonly=True)
    try:
        fills = [] if morning else led.fills(session)
        for rule in rules:
            marks, coin = (led.marks_of(rule, book, until=session) for book in ("rule", "control"))
            base = [float(m[0]["equity"]) / (1.0 + float(m[0]["ret"])) if m else 1.0 for m in (marks, coin)]
            row = _growth([(m["session"], m["equity"]) for m in marks], [(m["session"], m["equity"]) for m in coin],
                          *base, "close", look, rule)
            row.holds = _stocks(marks[-1]["held"]) if marks else "nothing yet"
            out.rows.append(row)
            if morning:
                if led.phase_status(session, "CLOSE_BOOK") != "DONE":
                    out.items += _not_booked(look, rule)
                continue
            mine = {side: [names.get(f["key"], f["key"].split("_")[0]) for f in fills
                           if f["rule"] == rule and f["book"] == "rule" and f["side"] == side] for side in ("buy", "sell")}
            did = [f"{verb} {_few(mine[side])}" for side, verb in (("buy", "bought"), ("sell", "sold")) if mine[side]]
            if marks and marks[-1]["session"] == _iso(session):
                out.did.append(f"{rule}: {'; '.join([*did, f'holds {row.holds}']) if did else f'no trades; holds {row.holds}'}.")
        if not morning:
            _finished(out, look, rules, led)
        out.items += _told_once(led.alerts(limit=200), look, rules)
        for name in ("suspended", *(f"stop_active:{r}:{k}" for r in rules for k in ("review", "flag"))):
            if led.get_flag(name):
                out.items.append(Item(f"{_and(rules)}: suspended, sells only." if name == "suspended" else
                                      f"{name.split(':')[1]}: a stop rule asks for your review.", owner=True))
    finally:
        led.close()
    return out


def _finished(out: Part, look: Look, names: list[str], led) -> None:
    """Whether the stock or the options bot decided in the session and booked its close. One without its close is not
    asked about its decision: the close tells that too."""
    if led.phase_status(look.session, "CLOSE_BOOK") != "DONE":
        _unfinished(out, look, names)
    elif led.phase_status(look.session, "DECIDE") != "DONE":
        out.missed += names
        out.items.append(Item(SHORT["skip:DECIDE"].format(who=_and(names), day=day_words(look.session))))


SHORT = {"check:mismatch": "{who}'s decision of {day} did not match a replay, so that day does not count as clean.",
         "skip:DECIDE": "{who}: no decision on {day}, so everything was kept."}


def _told_once(alerts: list[dict], look: Look, names: list[str]) -> list[Item]:
    """The bot's own warnings since the owner was last told anything."""
    out, who = [], _and(names)
    for a in sorted(alerts, key=lambda a: (a["at"], a["session"], a["cause"])):
        if a["severity"] == "INFO" or not look.told < _utc(a["at"]) <= look.at:
            continue
        if a["cause"] in SHORT:
            text = SHORT[a["cause"]].format(who=who, day=day_words(a["session"]))
        else:
            title = _dates(re.sub(r"^(Stock|Options) bot \[[A-Z]+\]: ", "", a["title"]))
            why = str(a["body"] or "").split("\n")[0].split(". ")[0].rstrip(".")
            text = title if title.startswith(tuple(names)) else f"{who}: {title}"
            text += f": {_dates(why)}." if a["cause"].startswith("fail_closed") and len(why) <= 120 else "."
        out.append(Item(text, a["severity"], owner=a["cause"].startswith(("suspend:", "stop:review", "stop:retire",
                                                                           "stop:suspend", "retire:"))))
    return out


# --------------------------------------------------------------------------------------------- the options bot
def _put(symbol: str) -> str:
    from ..optionsbot.engine import parse_occ
    o = parse_occ(symbol)
    return f"{o.strike:g} put to {day_words(o.expiry)}"


def _card_names(paths: Paths) -> list[str]:
    return [c["id"] for c in _settings_of(paths.config_dir / "optionsbot.yaml").get("cards") or []]


def _options(look: Look, morning: bool = False) -> Part:
    from ..optionsbot import engine
    from ..optionsbot.ledger import Ledger
    cards = _card_names(look.paths)
    out = Part()
    if not cards:
        return Part(did=["The options bot is stopped: config/optionsbot.yaml lists no card."])
    session = cal.previous_session(look.session) if morning else look.session
    S = _iso(session)
    led = Ledger(look.paths.var / "optionsbot" / "state.db", readonly=True)
    try:
        for card in cards:
            marks, coin = (led.marks_of(book, until=session) for book in (card, f"{card}.control"))
            base = [float(m[0]["value"]) / (1.0 + float(m[0]["ret"])) if m else 1.0 for m in (marks, coin)]
            row = _growth([(m["session"], m["value"]) for m in marks], [(m["session"], m["value"]) for m in coin],
                          *base, "close", look, card)
            symbol = marks[-1]["symbol"] if marks else None
            row.holds = _put(symbol) if symbol else "cash" if marks else "nothing yet"
            out.rows.append(row)
            if morning:
                if led.phase_status(session, "CLOSE_BOOK") != "DONE":
                    out.items += _not_booked(look, card)
                if symbol and _naive(engine.parse_occ(symbol).expiry) == _naive(look.session):
                    out.ahead.append(f"{card}'s put ends today")
                continue
            if marks and marks[-1]["session"] == S:
                out.did.append(f"{card}: {_put_story(led.events(card), S, row.holds)}")
        if not morning:
            _finished(out, look, cards, led)
        out.did += _early_exits(led, look, session)
        out.items += _told_once(led.alerts(), look, cards)
        for name, since in led.flags().items():
            kind, _, rest = name.partition(":")
            if since and kind in ("suspended", "kill", "config", "fingerprint", "nofit"):
                what = {"suspended": "suspended, only buys back", "kill": "a kill rule's warning is on",
                        "config": "its settings differ from its card", "fingerprint": "its decision code changed",
                        "nofit": "one contract no longer fits"}[kind]
                out.items.append(Item(f"{rest.split(':')[0]}: {what}.",
                                      "ERROR" if kind in ("suspended", "config", "fingerprint") else "WARNING",
                                      owner=kind != "nofit"))
    finally:
        led.close()
    return out


def _credit(events: list[dict], symbol: str, before: int) -> float | None:
    """What the put `symbol` was sold for, from the book's events before position `before`."""
    return next((float(e["cash"]) for e in reversed(events[:before]) if e["kind"] == "sale" and
                 e["data"].get("symbol") == symbol), None)


def _put_story(events: list[dict], S: str, holds: str) -> str:
    """What a card's book did in session S: how its last put ended and what it sold next."""
    said = []
    for i, e in enumerate(events):
        if e["session"] != S:
            continue
        if e["kind"] in ("buy", "expired"):
            got = _credit(events, e["data"]["symbol"], i)
            said.append("its put ended" + (f" {dollars(got + float(e['cash']), signed=True)}" if got is not None else ""))
        elif e["kind"] == "assigned":
            said.append(f"its put was assigned: it bought {int(e['data'].get('n', 1)) * 100} SPY at "
                        f"{float(e['data']['strike']):g} and sells them at the next open")
        elif e["kind"] == "sale":
            said.append(f"sold a {_put(e['data']['symbol'])} for {dollars(float(e['cash']))}")
    return ("; ".join(said) if said else f"no trade; {'in cash' if holds == 'cash' else f'keeps its {holds}'}") + "."


def _early_exits(led, look: Look, until) -> list[str]:
    """A copy of a card with the owner's own exits (take the profit at half the credit, stop at twice it) that bought
    its put back early, in a session up to `until` whose close no message has covered yet. Its card's book holds to the
    last day, so nothing else says so."""
    out = []
    for e in led.events():
        step = e["data"].get("step")
        if e["kind"] != "buy" or step not in ("take_profit", "stop") or e["session"] > _iso(until) or \
                _utc(cal.session_close(e["session"])) < look.told:
            continue
        past = led.events(e["book"])
        got = _credit(past, e["data"]["symbol"], len(past))
        paid = -float(e["cash"])
        on = "" if e["session"] == _iso(look.session) else f" on {day_words(e['session'])}"
        did = "took its profit" if step == "take_profit" else "stopped its loss"
        out.append(f"Your exit rule {did} early{on} on the copy of {e['book'].split('.')[0]}: bought back for {dollars(paid)}"
                   + (f", sold for {dollars(got)} ({dollars(got - paid, signed=True)})." if got is not None else "."))
    return out


# --------------------------------------------------------------------------------------------- the stack bot
def _stack_status(look: Look) -> dict:
    from ..stackbot.bot import status
    return status(look.at, root=look.paths.var / "stackbot")


def _stack(look: Look, morning: bool = False) -> Part:
    from ..stackbot.ledger import Ledger
    out = Part()
    path = look.paths.var / "stackbot" / "state.db"
    st = _stack_status(look)
    state = (st.get("config") or {}).get("state")
    if state in ("absent", "off"):
        return Part(did=["Stack 2 is stopped: config/stackbot.yaml is not there or says so."]) if path.exists() else out
    if state == "error":
        return _stack_lost("its settings file (config/stackbot.yaml) cannot be read")
    session = cal.previous_session(look.session) if morning else look.session
    S = _iso(session)
    if st.get("not_started") or (st.get("start") and S < st["start"]):
        return out
    if not path.exists():
        return _stack_lost("its records (var/stackbot/state.db) are gone")
    led = Ledger(path, readonly=True)
    try:
        marks, coin = ([m for m in led.marks(book) if m["session"] <= S] for book in ("stack", "control"))
        base = [float(m[0]["e_prev"]) if m else 1.0 for m in (marks, coin)]
        row = _growth([(m["session"], m["e_close"]) for m in marks], [(m["session"], m["e_close"]) for m in coin],
                      *base, "open", look, "Stack")
        row.holds = f"{marks[-1]['n_long']} long, {marks[-1]['n_short']} short" if marks else "nothing yet"
        out.rows.append(row)
        changed = len(led.fills(session, "stack"))
        incidents = led.incidents()
    finally:
        led.close()
    booked, first = (st.get(k) if st.get("due") == S else None for k in ("booked", "first_run_line"))
    told = _evening_text(look, session) if morning else ""
    if booked or first:
        out.items += _failed_runs(incidents, look)
    if first:                                # its first day: it decided, and has nothing to book yet
        out.did += [] if morning else [f"Stack 2: made its first decision; it buys at {_naive(first['next']):%A}'s open."]
        out.ahead += ["Stack 2 makes its first purchases at the open"] if morning else []
        out.items += [Item(f"Stack 2: {_dates(first['error'])}.", "ERROR")] if first.get("error") else []
    elif booked:
        if not morning:
            did = [f"changed {changed} holdings at the open"] if changed else []
            if booked.get("rebalance"):
                did.append(f"changes its holdings at {_naive(booked['next']):%A}'s open")
            if booked.get("restated"):
                did.append("corrected an earlier day's result")
            if did:
                out.did.append(f"Stack 2: {'; '.join(did)}.")
        elif booked.get("rebalance") and _naive(booked["next"]) == _naive(look.session):
            out.ahead.append("Stack 2 changes its holdings at the open")
        if booked.get("error"):
            out.missed.append("Stack")
            out.items.append(Item(f"Stack 2: {_dates(booked['error'])}.", "ERROR"))
        out.items += [Item(f"Stack 2: {_dates(w)}.", owner="review is due" in w) for w in booked.get("warnings") or []]
    elif morning:
        out.items += _not_booked(look, "Stack 2")
    else:
        _unfinished(out, look, ["Stack"], "Stack 2", st.get("due_error") if st.get("due") == S else None)
    out.items = [i for i in out.items if i.owner or i.stops or i.text not in told]      # the evening message had the rest
    return out


def _evening_text(look: Look, session) -> str:
    """What the evening message of `session` said, as it was recorded; "" when there was none. That bot sends no message
    of its own, and may give up on a decision after the evening message has gone out."""
    from_ = _utc(cal.session_close(session))
    return "\n".join(text for t, kind, text in _messages(look.paths) if kind == "evening" and from_ <= t < _utc(look.at))


def _stack_lost(why: str) -> Part:
    return Part(rows=[Row("Stack")], missed=["Stack"], items=[Item(f"Stack 2: {why}.", "ERROR", owner=True)])


FAILED_RUNS = {"runner:error": "a run failed", "runner:died": "a run died", "runner:killed": "a run hung and was ended",
               "runner:over_budget": "a run took too long and was ended"}


def _failed_runs(incidents: list[dict], look: Look) -> list[Item]:
    """The stack bot sends no message of its own: a run that failed after the day was booked stands in its ledger only."""
    out = []
    for x in incidents:
        if x["cause"] in FAILED_RUNS and look.told < _utc(x["at"]) <= look.at:
            why = (json.loads(x["detail"] or "{}") or {}).get("error")
            out.append(Item(f"Stack 2: {FAILED_RUNS[x['cause']]} on {day_words(x['at'])}"
                            + (f" ({_dates(str(why)[:120])})." if why else ".")))
    return out


# --------------------------------------------------------------------------------------------- the machine
def _checked(what: str, look_at, look: Look) -> list[Item]:
    """One look at the lab itself. One that fails is told, and hides none of the others."""
    try:
        return look_at(look)
    except Exception as exc:  # noqa: BLE001 - the message must go out
        return [Item(f"The lab's {what} could not be checked ({type(exc).__name__}).", "ERROR", owner=True)]


def _kill_switch(look: Look) -> list[Item]:
    return [Item("The kill switch is on: nothing new is bought until you turn it off (`qlab unkill`).", owner=True,
                 stops=True)] if look.paths.kill_file.exists() else []


def _rule_code(look: Look) -> list[Item]:
    from ..research import promote
    changed = {_short(i) for i, state in promote.frozen_report(look.paths.config_dir / "bots.yaml").items()
               if state == "CHANGED"}
    return [Item(f"The rule code of {_and(sorted(changed))} changed after it was promoted.", "ERROR", owner=True)] \
        if changed else []


def _scheduler(look: Look) -> list[Item]:
    from ..live import cli_live
    return [Item("The lab's scheduler is not loaded: no bot runs until `ops/install.sh --yes`.", "ERROR", owner=True)] \
        if "not" in cli_live._scheduler_line().lower() else []


def _stored_prices(look: Look) -> list[Item]:
    from ..live import cli_live
    from ..live.settings import load
    settings = load(look.paths)
    _, expected = cli_live._calendar_lines(look.at, settings.system["schedule"])
    line = cli_live._data_line(settings, expected)
    return [] if "(current)" in line else \
        [Item("The stored prices are not whole: " + _dates(line.split(":", 1)[1].strip()) + ".", "ERROR")]


def _disk(look: Look) -> list[Item]:
    free = shutil.disk_usage(look.paths.root).free / 1e9
    return [Item(f"The disk has {free:.1f} GB free; the lab needs {MIN_FREE_GB:.0f}.", owner=True)] \
        if free < MIN_FREE_GB else []


def _backup(look: Look) -> list[Item]:
    """The nightly backup warns on the night it fails; one that never runs warns nobody. It writes a line for each run."""
    log = look.paths.logs / "backup.log"
    whole = re.findall(r"^(\d{4}-\d\d-\d\dT\S+) OK ", log.read_text(encoding="utf-8", errors="replace"), re.M) \
        if log.exists() else []
    if whole and _utc(look.at) - _utc(whole[-1]) <= BACKUP_AGE:
        return []
    return [Item(f"The last complete backup is from {day_words(whole[-1][:10])}." if whole else
                 "No complete backup is on record.")]


def _unsent(look: Look) -> list[Item]:
    """Messages Discord did not take. The tick offers them again on every run, and gives them up after two days."""
    path, waiting = look.paths.logs / "unsent.jsonl", []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []:
        try:
            waiting.append(_utc(json.loads(line)["first_tried"]))
        except (ValueError, KeyError, TypeError):
            continue
    n = sum(_utc(look.at) - t > UNSENT_AGE for t in waiting)
    return [Item(f"Discord has not taken {n} earlier message{'' if n == 1 else 's'} (var/logs/unsent.jsonl).")] if n else []


def _price_check_runs(look: Look) -> list[Item]:
    """The nightly comparison counts its own failures; a night that leaves no record at all is seen here only."""
    nights = _price_checks(look)
    age = _utc(look.at) - _utc(nights[-1]["at"]) if nights else None
    if age is not None and age <= PRICE_CHECK_AGE:
        return []
    return [Item("The nightly comparison with the second price source has "
                 + (f"not run for {age.days} days." if nights else "never run."))]


def _notes(look: Look) -> list[Item]:
    """Without its own notes a message does not know what was told before, nor the next one whether it was sent."""
    if notes_file(look.paths).exists():
        notes_file(look.paths).read_bytes()
    return []


HEALTH = (("kill switch", _kill_switch), ("rule code", _rule_code), ("scheduler", _scheduler),
          ("stored prices", _stored_prices), ("disk", _disk), ("backup", _backup), ("list of unsent messages", _unsent),
          ("second price source", _price_check_runs), ("notes", _notes))


def _machine(look: Look) -> list[Item]:
    """What the check-ins look at besides the bots. Only for a message about now."""
    return [i for what, look_at in HEALTH for i in _checked(what, look_at, look)] if look.live else []


def _price_checks(look: Look) -> list[dict]:
    return [r for r in price_check.records(look.paths.reports / "ops" / price_check.FILE) if _utc(r["at"]) <= _utc(look.at)]


def _price_sources(look: Look) -> list[Item]:
    """What the nightly comparison with the second price source found since the last message, and whether it still works."""
    nights = _price_checks(look)
    out = [Item(t) for r in nights if _utc(r["at"]) > look.told for t in price_check.words(r.get("new", []))]
    return out + [Item(f"{what} have not been compared with the second source for {n} nights.")
                  for what, n in price_check.silent(nights).items()]


# --------------------------------------------------------------------------------------------- the two messages
def notes_file(paths: Paths) -> Path:
    return paths.reports / "ops" / "notes.md"


def _messages(paths: Paths) -> list[tuple[pd.Timestamp, str, str]]:
    """The morning and evening messages in the lab's notes: [(UTC time, kind, text)], oldest first. A heading without a
    real time (one written by hand) is no message. Notes nobody can read hold none (the message says so: `_notes`)."""
    path, out = notes_file(paths), []
    try:
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    except OSError:
        text = ""
    heads = list(re.finditer(r"^## (.*)$", text, re.M))
    for head, end in zip(heads, [*(h.start() for h in heads[1:]), len(text)]):
        about = re.match(r"(\S+) (morning|evening) \[", head[1])
        if about:
            with contextlib.suppress(ValueError):
                out.append((_utc(pd.Timestamp(datetime.fromisoformat(about[1]))), about[2], text[head.end():end].strip()))
    return sorted(out)


def recorded(paths: Paths) -> list[tuple[pd.Timestamp, str]]:
    """When each morning and evening message was recorded: [(UTC time, kind)], oldest first."""
    return [(t, kind) for t, kind, _ in _messages(paths)]


def _look(paths: Paths, session, now, kind: str, frame) -> Look:
    session, now = _naive(session), _ny(now)
    today = now.tz_localize(None).normalize()
    if kind == "evening":                    # about now until the next close, however late it comes
        cut = cal.session_close(session)
        live = session == latest_close(now)
        at = now if live else cut + pd.Timedelta(hours=3)
    else:
        cut = pd.Timestamp(session).tz_localize(NY)
        live = session == today
        at = now if live else cal.session_open(session) - pd.Timedelta(minutes=44)
    before = [t for t, k in recorded(paths) if t < at and not (k == kind and t >= cut)]     # all but this one itself
    fallback = cal.session_close(cal.previous_session(session))
    told = max(before) if before and max(before) > fallback - pd.Timedelta(days=5) else fallback
    return Look(paths, session, at, _utc(told), live, Market(frame))


FAMILIES = (("the fund bots", "Funds", _fund_names, _fund), ("the stock bot", "Stock", _stock_names, _stock),
            ("the options bot", "Puts", _card_names, _options), ("the stack bot", "Stack", lambda paths: ["Stack"], _stack))


def _gather(look: Look, morning: bool) -> Part:
    """Every family's part. A family that cannot be read keeps its rows, with question marks, and the message says so."""
    out = Part()
    if look.market.trouble:
        out.items.append(Item(f"SPY's stored prices could not be read ({look.market.trouble}).", "ERROR", owner=True))
    for words, short, names, build in FAMILIES:
        try:
            part = build(look, morning)
        except Exception as exc:  # noqa: BLE001 - the message must go out, and say which part it lacks
            try:
                who = names(look.paths) or [short]
            except Exception:  # noqa: BLE001 - not even its settings can be read
                who = [short]
            lost = Item(f"The records of {words} could not be read ({type(exc).__name__}).", "ERROR", owner=True)
            part = Part([Row(n) for n in who], items=[lost], missed=list(who))
        for f in ("rows", "did", "ahead", "items", "missed", "running"):
            getattr(out, f).extend(getattr(part, f))
    out.items += _checked("record of the price check", _price_sources, look) + _machine(look)
    return out


def _level(items: list[Item]) -> str:
    return max((i.level for i in items), key=LEVELS.index, default="INFO")


def _closing(items: list[Item]) -> list[str]:
    """What went wrong, once each and the worst first; then whether anything needs the owner."""
    seen: dict[str, Item] = {}
    for i in sorted(items, key=lambda i: -LEVELS.index(i.level)):
        seen.setdefault(i.text, i)
    items = list(seen.values())
    wrong, mine = [i.text for i in items if not i.owner], [i.text for i in items if i.owner]
    out = []
    for title, texts in (("Went wrong", wrong), ("Needs you", mine)):
        if len(texts) == 1:
            out.append(f"{title}: {texts[0]}")
        elif texts:
            more = [f"- and {len(texts) - MAX_ITEMS} more (`qlab status`)"] if len(texts) > MAX_ITEMS else []
            out.append("\n".join([f"{title}:", *(f"- {t}" for t in texts[:MAX_ITEMS]), *more]))
    return out + ([] if mine else ["Nothing needs you."])


def table(rows: list[Row], market_today: float | None) -> str:
    """At most 30 characters wide with names of up to five letters, so that a phone does not wrap it. A longer name is
    cut to eight, and the columns move with it."""
    w = min(8, max([5, *(len(r.name) for r in rows)]))
    out = [f"{'':{w}}{'':6}{'So':>6}{'Must':>6}{'':6}".rstrip(), f"{'':{w}}{'Today':>6}{'far':>6}{'beat':>6}{'SPY':>6}"]
    out += [f"{r.name[:8]:{w}}{pct(r.today):>6}{pct(r.so_far):>6}{pct(r.rival):>6}{pct(r.market):>6}" for r in rows]
    return "\n".join([*out, f"{'SPY':{w}}{pct(market_today):>6}"])


def _standing(rows: list[Row]) -> str:
    """Who leads the account it must beat, by the figures as the table shows them."""
    known = [r for r in rows if r.so_far is not None and r.rival is not None]
    ahead = [r.name for r in known if round(100.0 * r.so_far, 1) > round(100.0 * r.rival, 1)]
    if not known:
        return "Too early for a comparison."
    who = "None" if not ahead else "All" if len(ahead) == len(known) else f"Only {_and(ahead)}" if len(ahead) == 1 else _and(ahead)
    return f"{who} {'is' if len(ahead) < 2 else 'are'} ahead of the account it must beat. None is proven yet." \
        if len(ahead) < 2 else f"{who} are ahead of the accounts they must beat. None is proven yet."


def evening(paths: Paths | None = None, session=None, now=None, spy: pd.DataFrame | None = None) -> Message:
    """The message after a session's close."""
    paths = paths or Paths.live()
    now = _ny(now) if now is not None else pd.Timestamp.now(tz=NY)
    session = _naive(session) if session is not None else latest_close(now)
    look = _look(paths, session, now, "evening", spy)
    p = _gather(look, morning=False)
    moved = look.market.day(session)
    idle = ["Stack 2" if r.name == "Stack" else r.name for r in p.rows if r.name in set(p.missed)]
    ran = _count(len(p.rows) - len(idle), len(p.rows)) + (f" (not {' or '.join(idle)})" if 0 < len(idle) < 3 else "")
    short = " (short day)" if cal.is_early_close(session) else ""
    title = f"{day_words(session, True)}{short}: {ran}, " + (f"SPY {pct(moved)}%" if moved is not None else
                                                            "SPY's close is missing")
    still = [f"Still working on the close: {_and(p.running)}."] if p.running else []
    body = ["```\n" + table(p.rows, moved) + "\n```\nPercent, after costs. SPY is the market over the same days.\n"
            + _standing(p.rows), "\n".join([*p.did, *still]), "\n".join(_closing(p.items))]
    return Message(_level(p.items), title, "\n\n".join(x for x in body if x), look.at, p.running)


def morning(paths: Paths | None = None, session=None, now=None, spy: pd.DataFrame | None = None) -> Message:
    """The message before a session's open: is everything ready, what each bot holds, what is due today."""
    paths = paths or Paths.live()
    now = _ny(now) if now is not None else pd.Timestamp.now(tz=NY)
    session = _naive(session) if session is not None else _naive(now)
    look = _look(paths, session, now, "morning", spy)
    p = _gather(look, morning=True)
    ready = _level(p.items) in ("INFO", "WARNING") and not any(i.stops for i in p.items)
    until = f"{cal.session_close(session):%H:%M}"
    short = f" (short day, to {until} New York)" if cal.is_early_close(session) else ""
    title = f"{day_words(session, True)}{short}: {'ready for the open' if ready else 'NOT ready for the open'}"
    before = cal.previous_session(session)
    close = look.market.close(before)
    lines = [f"{r.name:6}{r.holds or '?'}" for r in p.rows]
    lines.append(f"{'SPY':6}" + (f"{close:,.2f} on {day_words(before)}" if close is not None else "?"))
    body = ["Each bot now, on paper:\n```\n" + "\n".join(lines) + "\n```", "Today: " + "; ".join(p.ahead) + "." if p.ahead else "",
            "\n".join(p.did), "\n".join(_closing(p.items))]
    return Message(_level(p.items), title, "\n\n".join(x for x in body if x), look.at)


def latest_close(now) -> pd.Timestamp:
    """The latest session whose close has passed."""
    today = _naive(now)
    if cal.is_session(today) and _ny(now) >= cal.session_close(today):
        return today
    return _naive(cal.previous_session(today))


def not_now(kind: str, paths: Paths, now, again: bool = False) -> str | None:
    """Why a message is not to be sent at `now`, or None. Each session has one evening message, which may come late (the
    Mac was asleep), and one morning message, which may not."""
    now = _ny(now)
    today = now.tz_localize(None).normalize()
    if kind == "evening":
        session = latest_close(now)
        from_ = cal.session_close(session) + EVENING_FROM
        if now < from_:
            return f"Today's close is booked from {from_:%H:%M} New York time."
    else:
        session = today
        from_ = pd.Timestamp(today).tz_localize(NY)
        if not cal.is_session(today):
            return f"The market is closed today; the next session is {day_words(cal.next_session(today), True)}."
        opens = cal.session_open(today)
        if now < opens - MORNING_FROM:
            return f"The morning message is made from {opens - MORNING_FROM:%H:%M} New York time, when the decision for the " \
                   "open is due."
        if now >= opens:
            return "The market has opened: the evening message covers today."
    sent = [t for t, k in recorded(paths) if k == kind and _utc(from_) <= t]
    if sent and not again:
        closed = "" if cal.is_session(today) else "The market is closed today. "
        return (f"{closed}The {kind} message for {day_words(session, True)} was already sent "
                f"({sent[-1].tz_convert(NY):%-d %b, %H:%M} New York time).")
    return None


def record(kind: str, m: Message, paths: Paths, notifier=None) -> dict:
    """Append the message to reports/ops/notes.md, then send it. Neither stops the other: a note that cannot be written
    is `unnoted` in what comes back. The heading has the moment the records were read, so that a warning raised while
    the message was made belongs to the next one."""
    unnoted, path = None, notes_file(paths)
    stamp = _utc(m.at if m.at is not None else pd.Timestamp.now(tz="UTC")).isoformat(timespec="seconds")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## {stamp} {kind} [{m.level}] (PAPER)\n\n{m.title}\n\n{m.text}\n")
    except OSError as exc:
        unnoted = type(exc).__name__
    if notifier is None:
        from ..notify.discord import Notifier
        notifier = Notifier(paths.ensure())
    return {**notifier.send(m.level, m.title, m.text), "unnoted": unnoted}


@contextlib.contextmanager
def _alone(paths: Paths):
    """One sending at a time: a second one waits, and then finds the first one's note."""
    paths.var.mkdir(parents=True, exist_ok=True)
    with (paths.var / "brief.lock").open("w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def send(kind: str, paths: Paths, now=None, again: bool = False, notifier=None) -> tuple[int, str]:
    """Make, record and send the session's message, once. Returns the exit code and what to print: 0 when it was sent,
    or when there is nothing to send now; 1 when Discord or the notes did not get it."""
    now = _ny(now) if now is not None else pd.Timestamp.now(tz=NY)
    with _alone(paths):
        why = not_now(kind, paths, now, again)
        if why:
            return 0, why
        m = {"evening": evening, "morning": morning}[kind](paths, None, now)
        if m.running and not again:
            return 0, (f"Not sent yet: {_and(m.running)} may still be working on the close. Run this again in five "
                       f"minutes; from {cal.session_close(latest_close(now)) + LATE_AFTER:%H:%M} New York time it is sent "
                       "as it stands.")
        res = record(kind, m, paths, notifier)
    if res["delivered"]:
        how = "sent to Discord"
    elif res["kept"]:
        how = "Discord did not take it yet: the tick offers it again every two minutes"
    else:
        how = f"NOT sent: {'Discord refused it, HTTP ' + str(res['status']) if res['attempts'] else 'no Discord address'}"
    if res["unnoted"]:
        how += f"; NOT recorded in {notes_file(paths).name} ({res['unnoted']}), so a second run would send it again"
    return int("NOT" in how), f"[{m.level}] {m.title}\n\n{m.text}\n\n({how})"
