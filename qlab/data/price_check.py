"""A second price source, to catch a wrong one: the funds' stored prices (Yahoo's, which every bot reads) beside
Alpaca's daily bars, read through the paper keys the stock bot already uses.

It raises a flag and does nothing else. No bot reads from it, and of Alpaca's prices it keeps only the one beside a
disagreement. The nightly job (qlab.backup, 21:30) runs it once the backup is complete, in a process of its own with a
time limit, so it can hold up neither the backup nor a bot.

A disagreement, over the last SESSIONS finished sessions, is one of these:
- a fund has a whole day at one source and not at the other;
- an open or a close is more than LEVEL apart. In 2016 to 2021 that was so on 2 to 28 days a year over the 21 funds; on
  the bots' first 23 live sessions never (the widest was 0.05%, a close stored minutes after the bell);
- a dividend is at one source only, or its two amounts are more than DIVIDEND_LEVEL of the price apart. One that only
  the lab's file has is given a night, since Alpaca may list it later.

A disagreement is told on the first night it is seen, and again only when it changes (the other source lacks the day, or
it grows past BIG). A session is compared on each of the ten nights after it; when the Mac is off for longer than that,
the ones in between never are. Every night adds a line of figures to reports/ops/price-check.jsonl; the daily message
says so when no line came for four days."""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal
from . import minute, store

SESSIONS = 10
LEVEL = 0.0025
DIVIDEND_LEVEL = 0.0002
TENTH = 0.001                                   # counted in the figures, not a disagreement
BIG = 0.05                                      # a disagreement told as a small one is told again when it is over this
READY = pd.Timedelta(minutes=30)                # after the close: from then on a session is compared
PAID_WITHIN = pd.Timedelta(days=120)            # Alpaca lists a dividend by the day it is paid, six weeks after the ex-date for SPY
LIMIT = 120                                     # seconds of asking; a source that does not answer is left for the next night
NIGHTS_LOST = 3                                 # this many nights without a comparison are told
FILE = "price-check.jsonl"


class PriceCheckError(RuntimeError):
    """The second source could not be read."""


@dataclass(frozen=True)
class Gap:
    """One disagreement: `ours` is the figure in the lab's file, `theirs` Alpaca's. None: that source has none."""
    fund: str
    day: str
    what: str                                   # prices (a day at one source only), open, close or dividend
    ours: float | None
    theirs: float | None


class _Ask:
    """Alpaca's guarded request, refused once LIMIT seconds have passed: after a failure the feed asks for each fund by
    itself, and each of those would wait in turn. It keeps the last refusal, which the feed does not pass on."""

    def __init__(self, get=None):
        self.get, self.stop, self.why = get or minute._get, time.monotonic() + LIMIT, ""

    def __call__(self, path: str, params: dict) -> dict:
        try:
            if time.monotonic() > self.stop:
                raise minute.MinuteDataError(self.why or "no answer in time")
            return self.get(path, params)
        except minute.MinuteDataError as exc:
            self.why = str(exc)
            raise


def finished(now=None, sessions: int = SESSIONS) -> pd.DatetimeIndex:
    """The last `sessions` sessions whose close is at least READY ago."""
    now = pd.Timestamp.now(tz=cal.NY) if now is None else pd.Timestamp(now).tz_convert(cal.NY)
    today = now.tz_localize(None).normalize()
    days = cal.sessions(today - pd.Timedelta(days=2 * sessions + 14), today)
    if days[-1] == today and now < cal.session_close(today) + READY:
        days = days[:-1]
    return days[-sessions:]


def _ours(fund: str) -> pd.DataFrame:
    """The whole days of the lab's file; none when nobody can read it."""
    try:
        df = store.load(fund)
        return df.loc[store._usable(df), ["open", "close", "dividend"]]
    except Exception:  # noqa: BLE001 - every day of that fund is then a disagreement, and is named
        return pd.DataFrame(columns=["open", "close", "dividend"], dtype=float)


def _theirs(bars: pd.DataFrame) -> pd.DataFrame:
    """Alpaca's opens and closes by session; the later bar when it sends two for one day."""
    day = pd.to_datetime(bars["t"], utc=True, format="ISO8601").dt.tz_convert(cal.NY).dt.tz_localize(None).dt.normalize()
    out = bars.assign(day=day).set_index("day")[["o", "c"]].astype(float)
    out = out[(np.isfinite(out) & (out > 0)).all(axis=1)]
    return out[~out.index.duplicated(keep="last")]


def _paid(items: list[dict], last: pd.Timestamp) -> dict[pd.Timestamp, float]:
    """Alpaca's dividends by ex-date, in today's shares as Yahoo has them: one from before a split is divided by it."""
    splits = [(pd.Timestamp(x["date"]), float(x["value"])) for x in items if x["kind"] == "split" and x["value"] > 0]
    out: dict[pd.Timestamp, float] = {}
    for x in items:
        if x["kind"] == "dividend":
            day = pd.Timestamp(x["date"])
            shares = float(np.prod([n for at, n in splits if day < at <= last]))
            out[day] = out.get(day, 0.0) + float(x["value"]) / shares
    return out


def compare(days: pd.DatetimeIndex, get=None, now=None) -> dict:
    """The two sources side by side on `days` (sessions in a row): the disagreements, and how close they are. A fund
    Alpaca refuses, or has no price of on any of the days, is named under `refused`, and the others are compared."""
    from ..stockbot import feed

    ask, now = _Ask(get), pd.Timestamp.now(tz=cal.NY) if now is None else pd.Timestamp(now)
    bars, refused = feed.daily_rows_many(list(store.UNIVERSE), None, days[0], days[-1], "split", get=ask, now=now)
    funds = [f for f in store.UNIVERSE if f not in refused]
    alpaca = {f: _theirs(bars[f]) for f in funds}
    if not any(len(x) for x in alpaca.values()):
        raise PriceCheckError(f"Alpaca gave no prices: {ask.why or 'its answer held none'}")
    refused = [*refused, *(f for f in funds if not len(alpaca[f]))]
    funds = [f for f in funds if len(alpaca[f])]
    try:
        paid = feed.declared_actions(funds, days[0], days[-1] + PAID_WITHIN, get=ask)
    except feed.FeedError as exc:
        raise PriceCheckError(str(exc)) from None
    lab = {f: _ours(f) for f in funds}
    stored = [x for x in lab.values() if len(x)]
    days = days if stored else days[-1:]        # none of the lab's files can be read: one line says it
    while len(days) and stored and not any(days[-1] in x.index for x in stored):
        days = days[:-1]                        # not fetched yet (the Mac just woke up): the tick does that, and says so
    if not len(days):                           # when it cannot
        raise PriceCheckError("the lab has fetched none of these sessions yet")
    gaps, apart, dividends = [], [], 0
    for fund in funds:
        ours, theirs, cash = lab[fund], alpaca[fund], _paid(paid.get(fund, []), days[-1])
        for day in days:
            a = ours.loc[day] if day in ours.index else None
            b = theirs.loc[day] if day in theirs.index else None
            date = f"{day:%Y-%m-%d}"
            if a is None or b is None:
                gaps.append(Gap(fund, date, "prices", None if a is None else float(a["close"]),
                                None if b is None else float(b["c"])))
            else:
                for what, x, y in (("open", a["open"], b["o"]), ("close", a["close"], b["c"])):
                    apart.append((abs(float(x) / float(y) - 1.0), date, fund, what))
                    if apart[-1][0] > LEVEL:
                        gaps.append(Gap(fund, date, what, float(x), float(y)))
            if a is None:
                continue                        # the missing day is the news, not its dividend
            x, y = float(np.nan_to_num(a["dividend"])), cash.get(day, 0.0)
            dividends += x > 0 or y > 0
            if abs(x - y) > DIVIDEND_LEVEL * float(a["close"]) and not (y == 0 and day == days[-1]):
                gaps.append(Gap(fund, date, "dividend", x or None, y or None))
    by_day = {f"{d:%Y-%m-%d}": [x for x in apart if x[1] == f"{d:%Y-%m-%d}"] for d in days}
    return {"first": f"{days[0]:%Y-%m-%d}", "last": f"{days[-1]:%Y-%m-%d}", "sessions": len(days), "funds": len(funds),
            "prices": len(apart), "over_a_tenth": sum(x[0] > TENTH for x in apart), "widest": _widest(apart),
            "dividends": dividends, "gaps": [asdict(g) for g in gaps], "refused": list(refused),
            "by_session": {d: {"prices": len(rows), "widest": _widest(rows)} for d, rows in by_day.items()}}


def _widest(apart: list[tuple]) -> dict | None:
    if not apart:
        return None
    x, date, fund, what = max(apart)
    return {"apart": round(x, 6), "day": date, "fund": fund, "what": what}


# ------------------------------------------------------------------------------------------------- in words
def _names(funds: list[str]) -> str:
    funds = list(dict.fromkeys(funds))
    if len(funds) > 4:
        return f"{', '.join(funds[:3])} and {len(funds) - 3} more"
    return funds[0] if len(funds) == 1 else f"{', '.join(funds[:-1])} and {funds[-1]}"


def _day(date: str) -> str:
    return f"{pd.Timestamp(date):%-d %b}"


def words(gaps: list[dict]) -> list[str]:
    """A line for each disagreement; more than two funds with the same trouble on the same day share one, and so do more
    than two days of one fund's prices (a split that one source has not made yet)."""
    groups, funds, out = {}, {}, []
    gaps = [Gap(**g) for g in gaps]
    for g in gaps:
        if g.what in ("open", "close"):
            funds.setdefault(g.fund, []).append(g)
    many = {f: sorted(x, key=lambda g: g.day) for f, x in funds.items() if len({g.day for g in x}) > 2}
    for fund, mine in many.items():
        g = max(mine, key=_apart)
        out.append(f"{fund}'s prices differ between the two price sources on {len({x.day for x in mine})} days, "
                   f"{_day(mine[0].day)} to {_day(mine[-1].day)}, its {g.what} on {_day(g.day)} most: {_two(g)}.")
    for g in gaps:
        if not (g.fund in many and g.what in ("open", "close")):
            groups.setdefault((g.day, g.what, g.ours is None, g.theirs is None), []).append(g)
    for (day, what, we_lack, they_lack), group in groups.items():
        on, names = _day(day), _names([g.fund for g in group])
        if what == "prices":
            out.append(f"Neither source has a price of {names} for {on}." if we_lack and they_lack else
                       f"The lab's file has no price of {names} for {on}; Alpaca has." if we_lack else
                       f"Alpaca has no price of {names} for {on}; the lab's file has.")
        elif len(group) > 2:
            g = max(group, key=_apart)
            out.append(f"The {what}s of {names} on {on} differ between the two price sources, {g.fund}'s most: {_two(g)}.")
        else:
            out += [f"{g.fund}'s {what} on {on} differs between the two price sources: {_two(g)}." for g in group]
    return out


def _apart(g: Gap) -> float:
    """How far apart the two figures are; 1 or more when one source has none."""
    return abs((g.ours or 0.0) - (g.theirs or 0.0)) / (g.theirs or g.ours or 1.0)


def _two(g: Gap) -> str:
    def figure(x: float | None) -> str:
        return "none" if x is None else f"${x:,.3f}" if g.what == "dividend" else f"{x:,.2f}"
    gap = f" ({abs(g.ours / g.theirs - 1.0):.1%} apart)" if g.what != "dividend" and g.ours and g.theirs else ""
    return f"{figure(g.ours)} in the lab's file, {figure(g.theirs)} at Alpaca{gap}"


def summary(line: dict) -> str:
    """One night, or one span, in a line."""
    if "error" in line:
        return f"the fund prices were not compared with Alpaca's: {line['error']}"
    w = line["widest"]
    widest = f", the widest {w['apart']:.2%} apart ({w['fund']}'s {w['what']}, {_day(w['day'])})" if w else ""
    found, refused = len(line["gaps"]), line.get("refused")
    return (f"{line['funds']} funds over {line['sessions']} sessions to {_day(line['last'])}: {line['prices']} opens and closes "
            f"compared with Alpaca's{widest}; {line['dividends']} dividends; "
            + (f"Alpaca gave no prices for {_names(refused)}; " if refused else "")
            + (f"{found} disagreement{'s' if found > 1 else ''}: {' '.join(words(line['gaps']))}" if found else "no disagreement"))


# ------------------------------------------------------------------------------------------------- the nightly run
def records(path: Path) -> list[dict]:
    """The nights recorded so far, oldest first. A line nobody can read, or whose contents tonight's run could not use,
    is left out."""
    out = []
    for text in (path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []):
        try:
            line = json.loads(text)
            pd.Timestamp(line["at"]), list(line.get("refused", []))
            for g in (*line.get("gaps", []), *line.get("new", [])):
                _key(g)
            out.append(line)
        except (ValueError, KeyError, TypeError):
            continue
    return out


def lost(nights: list[dict], fund: str | None = None) -> int:
    """How many of the latest nights in a row had no comparison, at all or of one fund. Runs on one day (in UTC, so from
    a Pacific afternoon to the next) are one night."""
    days = set()
    for line in reversed(nights):
        if "error" not in line and (fund is None or fund not in line.get("refused", [])):
            break
        days.add(str(line["at"])[:10])
    return len(days)


def silent(nights: list[dict], known: list[dict] | None = None) -> dict[str, int]:
    """What has not been compared for NIGHTS_LOST nights or more: {"The fund prices", or "The prices of XLB": nights}.
    With `known`, an earlier state of the record: only what was not so then. For one fund the nights on which it was
    refused itself count towards that, so a night without any comparison neither makes it late nor tells it again."""
    def late(record: list[dict] | None, fund: str | None = None) -> bool:
        return lost([r for r in record or [] if fund is None or "error" not in r], fund) >= NIGHTS_LOST
    if late(nights):
        return {} if late(known) else {"The fund prices": lost(nights)}
    groups: dict[int, list[str]] = {}
    for fund in (nights[-1].get("refused", []) if nights else []):
        if late(nights, fund) and not late(known, fund):
            groups.setdefault(lost(nights, fund), []).append(fund)
    return {f"The prices of {_names(funds)}": n for n, funds in groups.items()}


def _key(g: dict) -> tuple:
    """What makes a disagreement a new one: the fund, the day and the price; which source has none; whether it is big."""
    gap = Gap(**g)
    return gap.fund, gap.day, gap.what, gap.ours is None, gap.theirs is None, _apart(gap) > BIG


def nightly(paths=None, now=None, get=None, notifier=None) -> dict:
    """Compare, tell what is new, and record the night. A source that cannot be read is a recorded night too. It tells
    before it records: a run that dies in between tells it twice, and never not at all."""
    from ..live.paths import Paths
    from ..notify.discord import Notifier

    paths = paths or Paths.live()
    path = paths.reports / "ops" / FILE
    before = records(path)
    try:
        found = compare(finished(now), get, now)
        found.pop("by_session")
    except Exception as exc:  # noqa: BLE001 - a night without a comparison is recorded, and told if it goes on
        found = {"error": f"{exc if isinstance(exc, PriceCheckError) else f'{type(exc).__name__}: {exc}'}"[:300]}
    done = datetime.now(timezone.utc) if now is None else pd.Timestamp(now).tz_convert("UTC")
    line = {"at": done.isoformat(timespec="seconds"), **found}      # when it was done: a message made meanwhile lacks it
    told = {_key(g) for r in before for g in r.get("gaps", [])}
    line["new"] = [g for g in line.get("gaps", []) if _key(g) not in told]
    tell = notifier or Notifier(paths.ensure())
    if line["new"]:
        tell.send("WARNING", "The two price sources disagree", "\n".join(words(line["new"])) +
                  "\nNothing was changed: the bots read the lab's file, and no bot reads Alpaca's fund prices.")
    for what, n in silent([*before, line], known=before).items():
        tell.send("WARNING", f"{what} have not been checked for {n} nights",
                  f"The second source could not be read: {line.get('error', 'Alpaca gave none')}")
    path.parent.mkdir(parents=True, exist_ok=True)
    cut = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
    with path.open("a", encoding="utf-8") as fh:
        fh.write(("\n" if cut else "") + json.dumps(line) + "\n")        # after a line that was cut off: one of its own
    return line
