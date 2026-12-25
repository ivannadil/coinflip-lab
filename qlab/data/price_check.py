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

A disagreement is told on the first night it is seen and not again. Every night adds a line of figures to
reports/ops/price-check.jsonl."""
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
    """Alpaca's opens and closes by session."""
    day = pd.to_datetime(bars["t"], utc=True, format="ISO8601").dt.tz_convert(cal.NY).dt.tz_localize(None).dt.normalize()
    out = bars.assign(day=day).set_index("day")[["o", "c"]].astype(float)
    return out[(np.isfinite(out) & (out > 0)).all(axis=1)]


def compare(days: pd.DatetimeIndex, get=None) -> dict:
    """The two sources side by side on `days` (sessions in a row): the disagreements, and how close they are."""
    from ..stockbot import feed

    funds, ask = list(store.UNIVERSE), _Ask(get)
    bars, failed = feed.daily_rows_many(funds, None, days[0], days[-1], "split", get=ask)
    if failed:
        raise PriceCheckError(f"Alpaca gave no prices for {_names(failed)}: {ask.why}")
    try:
        paid = feed.declared_actions(funds, days[0], days[-1] + PAID_WITHIN, get=ask)
    except feed.FeedError as exc:
        raise PriceCheckError(str(exc)) from None
    gaps, apart, dividends = [], [], 0
    for fund in funds:
        ours, theirs = _ours(fund), _theirs(bars[fund])
        cash: dict[pd.Timestamp, float] = {}
        for item in paid.get(fund, []):
            if item["kind"] == "dividend":
                day = pd.Timestamp(item["date"])
                cash[day] = cash.get(day, 0.0) + float(item["value"])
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
            "dividends": dividends, "gaps": [asdict(g) for g in gaps],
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
    """A line for each disagreement; more than two funds with the same trouble on the same day share one."""
    groups: dict[tuple, list[Gap]] = {}
    for g in (Gap(**g) for g in gaps):
        groups.setdefault((g.day, g.what, g.ours is None, g.theirs is None), []).append(g)
    out = []
    for (day, what, we_lack, they_lack), group in groups.items():
        on, names = _day(day), _names([g.fund for g in group])
        if what == "prices":
            out.append(f"Neither source has a price of {names} for {on}." if we_lack and they_lack else
                       f"The lab's file has no price of {names} for {on}; Alpaca has." if we_lack else
                       f"Alpaca has no price of {names} for {on}; the lab's file has.")
        elif len(group) > 2:
            g = max(group, key=lambda g: abs(((g.ours or 0.0) - (g.theirs or 0.0)) / (g.theirs or g.ours)))
            out.append(f"The {what}s of {names} on {on} differ between the two price sources, {g.fund}'s most: {_two(g)}.")
        else:
            out += [f"{g.fund}'s {what} on {on} differs between the two price sources: {_two(g)}." for g in group]
    return out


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
    found = len(line["gaps"])
    return (f"{line['funds']} funds over {line['sessions']} sessions to {_day(line['last'])}: {line['prices']} opens and closes "
            f"compared with Alpaca's{widest}; {line['dividends']} dividends; "
            + (f"{found} disagreement{'s' if found > 1 else ''}: {' '.join(words(line['gaps']))}" if found else "no disagreement"))


# ------------------------------------------------------------------------------------------------- the nightly run
def records(path: Path) -> list[dict]:
    """The nights recorded so far, oldest first. A line nobody can read is left out."""
    out = []
    for text in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []):
        try:
            line = json.loads(text)
            pd.Timestamp(line["at"])
            out.append(line)
        except (ValueError, KeyError, TypeError):
            continue
    return out


def lost(nights: list[dict]) -> int:
    """How many of the latest nights in a row had no comparison."""
    n = 0
    for line in reversed(nights):
        if "error" not in line:
            break
        n += 1
    return n


def nightly(paths=None, now=None, get=None, notifier=None) -> dict:
    """Compare, record the night, and tell what is new. A source that cannot be read is a recorded night too."""
    from ..live.paths import Paths
    from ..notify.discord import Notifier

    paths = paths or Paths.live()
    path = paths.reports / "ops" / FILE
    before = records(path)
    line = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds") if now is None
            else pd.Timestamp(now).tz_convert("UTC").isoformat(timespec="seconds")}
    try:
        line |= compare(finished(now), get)
        line.pop("by_session")
    except Exception as exc:  # noqa: BLE001 - a night without a comparison is recorded, and told if it goes on
        line["error"] = f"{exc if isinstance(exc, PriceCheckError) else f'{type(exc).__name__}: {exc}'}"[:300]
    told = {(g["fund"], g["day"], g["what"]) for r in before for g in r.get("gaps", [])}
    line["new"] = [g for g in line.get("gaps", []) if (g["fund"], g["day"], g["what"]) not in told]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")
    tell = notifier or Notifier(paths.ensure())
    if line["new"]:
        tell.send("WARNING", "The two price sources disagree", "\n".join(words(line["new"])) +
                  "\nNothing was changed: the bots read the lab's file, and no bot reads Alpaca's fund prices.")
    elif lost([*before, line]) == NIGHTS_LOST:
        tell.send("WARNING", f"The fund prices have not been checked for {NIGHTS_LOST} nights",
                  f"The second source could not be read: {line['error']}")
    return line
