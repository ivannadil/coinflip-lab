"""The stack bot's data (BOT-SPEC section 7; BOT-SPEC-DECISIONS items 1 and 2). PAPER only: data, never orders.

Sources (criterion (f) of the card; no new source):
  - stock daily bars (raw, split-, dividend- and all-adjusted) and stock and fund 15-minute bars: Alpaca, through D09's
    own feed functions (qlab/stockbot/feed.py: daily_rows_many, multi_bars, regular_session) and the fence of
    qlab.data.minute._get, stored in the bot's own cache, var/stackbot/cache (D09's BotCache layout);
  - corporate actions: derived from the adjusted closes (qlab.stocks.actions, through the panel source), never asked for;
  - the 15 signal funds: SPY, IEF, HYG, GLD and the nine sector funds from the lab's stored files
    data/cache/daily/<SYMBOL>.csv.gz (Yahoo's, refreshed daily by the fund tick; read only), and USO and UUP from
    Alpaca's daily bars, stored in var/stackbot/funds/<SYMBOL>.csv.gz (the lead's item 2);
  - ^IRX: the lab's stored file and its manifest entry (read only);
  - the top 200: top200.csv (research months) and the bot's own var/stackbot/top200_live.csv (later months), ranked by
    D09's universe.ensure_month with the bot's cache.

The live data of the run of session t is an LSData over [history_from, t+1], whose last session t+1 is blank: no bar,
NaN prices and fund values, split 1, no dividend; its universe, ranks and sector are known in advance; rf forward-filled.
It is assembled exactly as qlab.stocks.ls_data.build_ls_data does (assemble(): the same steps, with the panel built from
history_from, because build_ls_data has no history_from; contract addition A1 as built has source and funds only).

as_of(data, t) turns a complete history into what a run at t sees; window(data, end, n) cuts the decision's inputs.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal
from ..stockbot import feed
from ..stocks import ls_data
from ..stocks.ls_data import LSData
from . import clock

INPUT_SESSIONS = 300            # a decision's window: t+1 back to t-298 (8.2)
HISTORY_PAD = 320               # sessions of history before the first run's earliest decision (7.4)
MISSING_LIMIT = 0.02            # at most this share of the wanted keys may lack a daily bar on a booked session (7.5 b)
SIGNAL_FUNDS = ("SPY", "IEF", "HYG", "GLD", "USO", "UUP", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
ALPACA_FUNDS = ("USO", "UUP")   # the lead's item 2: only these two come from Alpaca's daily bars
YAHOO_FUNDS = tuple(f for f in SIGNAL_FUNDS if f not in ALPACA_FUNDS)
SECTOR_FUNDS = tuple(ls_data.SECTOR_FUNDS)
FUND_FROM = "2016-01-04"
IRX_STALE_DAYS = 5              # ^IRX's last row may be at most this many calendar days before s-1 (7.5 c)
READ_SESSIONS = 252             # the rules read closes this many sessions back from a decision (R5's betas, SP12, N1)
VOLUME_WEEKS = 26               # N2 reads the sector funds' volumes of this many weeks before the decision's own week
FUND_READ_TRIES, FUND_READ_PAUSE = 3, 2.0   # the fund tick may be rewriting a stored file (7.5 f)
LIST_SIZE = 200
MARKET_FIELDS = ("O", "H", "L", "C", "V", "night", "day")
SHARE_BASIS_WEEKS = 27          # (j): splits inside the 26 reference weeks and the decision's own week
SHARE_BASIS_SESSIONS = 20
SHARE_BASIS_MIN = 5             # fewer sessions than this after a split: it cannot be judged yet
SHARE_BASIS_LIMIT = float(np.log(1.15))
VENDOR_SHARE, VENDOR_CLOSE, VENDOR_RETURN = 0.99, 0.0050, 0.0010


class DataError(RuntimeError):
    """The live data could not be read or assembled."""


# ====================================================================================================== windows
def _index(data: LSData, t) -> int:
    if isinstance(t, (int, np.integer)) and not isinstance(t, bool):
        i = int(t)
    else:
        ts = pd.Timestamp(t).normalize()
        pos = pd.DatetimeIndex(data.sessions).get_indexer([ts])[0]
        if pos < 0:
            raise ValueError(f"{ts.date()} is not a session of the data")
        i = int(pos)
    if not 0 <= i < data.D:
        raise ValueError(f"session index {i} is outside the data (0 to {data.D - 1})")
    return i


def _known_through(next_session: pd.Timestamp):
    """A test for "YYYY-MM": True for t+1's month and earlier (what is known at t's close)."""
    limit = str(pd.Timestamp(next_session).to_period("M"))
    return lambda m: str(m) <= limit


def _blank_row(out: LSData, i: int) -> None:
    """Make session i of `out` blank in place: no bar, NaN market fields and fund values, split 1, no dividend or
    spin-off, rf forward-filled from the session before."""
    for name in MARKET_FIELDS:
        getattr(out, name)[i] = np.nan
    out.split[i] = 1.0
    out.dividend[i] = 0.0
    out.spin_value[i] = 0.0
    out.has_bar[i] = False
    for f in out.funds.values():
        for k in f:
            f[k][i] = np.nan
    if i > 0:
        out.rf[i] = out.rf[i - 1]


def as_of(data: LSData, t) -> LSData:
    """Sessions 0 to t+1 of `data`, with t+1 made blank (its universe, ranks and sector kept: they are known in
    advance), and month lists only through t+1's month: what a run after the close of t sees. When `data` ends at t, a
    blank t+1 is appended (qlab.stocks.ls_data.blank_session_after). A copy; `data` is never changed."""
    i = _index(data, t)
    if i + 1 < data.D:
        out = data.truncate(i + 1)
    else:
        if data.has_blank_last():
            raise ValueError("t is the data's own blank session")
        out = ls_data.blank_session_after(data)
        out.split = np.asarray(out.split, dtype=float)
        out.dividend = np.asarray(out.dividend, dtype=float)
        out.spin_value = np.asarray(out.spin_value, dtype=float)
    _blank_row(out, i + 1)
    nxt = pd.Timestamp(out.sessions[i + 1])
    known = _known_through(nxt)
    out.month_ranks = {m: dict(r) for m, r in out.month_ranks.items() if known(m)}
    out.meta = {**dict(out.meta or {}), "as_of": str(pd.Timestamp(out.sessions[i]).date()),
                "blank_session": str(nxt.date())}
    out.meta.pop("truncated_from", None)
    out.meta.pop("end", None)
    return out


def _cut(data: LSData, rows: slice, cols: np.ndarray | None, month_ranks: dict, meta: dict) -> LSData:
    take = (lambda a: np.array(np.asarray(a)[rows], copy=True)) if cols is None else \
        (lambda a: np.array(np.asarray(a)[rows][:, cols], copy=True))
    keys = list(data.keys) if cols is None else [data.keys[j] for j in cols]
    return LSData(sessions=pd.DatetimeIndex(data.sessions[rows]).copy(), keys=keys,
                  **{n: take(getattr(data, n)) for n in ls_data.KEY_ARRAYS},
                  funds={s: {n: np.array(np.asarray(v)[rows], copy=True) for n, v in f.items()}
                         for s, f in data.funds.items()},
                  rf=np.array(np.asarray(data.rf)[rows], copy=True), month_ranks=month_ranks, meta=meta)


def span(data: LSData, first) -> LSData:
    """The sessions of `data` from `first` (a date; the first session on or after it) to the end, every key kept."""
    s = pd.DatetimeIndex(data.sessions)
    a = int(s.searchsorted(pd.Timestamp(first).normalize()))
    if a >= len(s):
        raise ValueError(f"the data end before {pd.Timestamp(first).date()}")
    if a == 0:
        return data
    return _cut(data, slice(a, None), None, {m: dict(r) for m, r in data.month_ranks.items()}, dict(data.meta or {}))


def window(data: LSData, end, n: int = INPUT_SESSIONS, keep=None) -> LSData:
    """The last n sessions of `data` up to `end` (inclusive). Its keys are those in the universe on any of its sessions,
    plus `keep`; its month lists those from three months before end's month through end's month (8.2)."""
    e = _index(data, end)
    a = max(0, e - int(n) + 1)
    rows = slice(a, e + 1)
    U = np.asarray(data.U)[rows].astype(bool)
    want = U.any(axis=0)
    if keep:
        keep = {str(k) for k in keep}
        want |= np.array([str(k) in keep for k in data.keys], dtype=bool)
    cols = np.flatnonzero(want)
    last = pd.Timestamp(data.sessions[e]).to_period("M")
    months = {str(last - i) for i in range(4)}
    ranks = {m: dict(r) for m, r in data.month_ranks.items() if str(m) in months}
    meta = {**dict(data.meta or {}), "window": [str(pd.Timestamp(data.sessions[a]).date()),
                                                str(pd.Timestamp(data.sessions[e]).date()), int(e - a + 1)]}
    return _cut(data, rows, cols, ranks, meta)


def blank_problems(data: LSData) -> list[str]:
    """What is not blank on the last session (h): it must have no bar, NaN prices and fund values, split 1, no
    dividend or spin-off."""
    out = []
    for name in MARKET_FIELDS:
        a = np.asarray(getattr(data, name), dtype=float)[-1]
        if np.isfinite(a).any():
            out.append(name)
    if np.asarray(data.has_bar)[-1].any():
        out.append("has_bar")
    sp = np.asarray(data.split, dtype=float)[-1]
    if (np.isfinite(sp) & (sp != 1.0)).any():
        out.append("split")
    for name in ("dividend", "spin_value"):
        a = np.asarray(getattr(data, name), dtype=float)[-1]
        if (np.isfinite(a) & (a != 0.0)).any():
            out.append(name)
    for sym, f in data.funds.items():
        if any(np.isfinite(np.asarray(v, dtype=float)[-1]) for v in f.values()):
            out.append(f"fund {sym}")
    return out


# ====================================================================================================== stored inputs
def _arrays(data: LSData) -> dict:
    out = {"sessions": np.array([f"{pd.Timestamp(s):%Y-%m-%d}" for s in data.sessions], dtype="<U10"),
           "keys": np.array([str(k) for k in data.keys], dtype=str),
           "rf": np.asarray(data.rf, dtype=float),
           "month_ranks": np.array(json.dumps(data.month_ranks, sort_keys=True)),
           "meta": np.array(json.dumps(data.meta or {}, sort_keys=True, default=str))}
    for name in ls_data.KEY_ARRAYS:
        out[name] = np.asarray(getattr(data, name))
    for sym in sorted(data.funds):
        for name in sorted(data.funds[sym]):
            out[f"fund__{sym}__{name}"] = np.asarray(data.funds[sym][name], dtype=float)
    return out


def save_inputs(path, data: LSData) -> str:
    """Store every field of `data` in one compressed numpy file (keys and sessions as ISO strings, month_ranks and meta
    as JSON; nothing is lost), written whole and put in place; the same data always give the same bytes. Returns the
    file's sha256."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.name + ".tmp")
    with zipfile.ZipFile(scratch, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, arr in sorted(_arrays(data).items()):
            buf = io.BytesIO()
            np.lib.format.write_array(buf, np.asanyarray(arr), allow_pickle=False)
            info = zipfile.ZipInfo(name + ".npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            zf.writestr(info, buf.getvalue())
    os.replace(scratch, path)
    return file_sha256(path)


def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_inputs(path) -> LSData:
    with np.load(Path(path), allow_pickle=False) as z:
        names = set(z.files)
        funds: dict = {}
        for name in names:
            if name.startswith("fund__"):
                _, sym, field_ = name.split("__", 2)
                funds.setdefault(sym, {})[field_] = np.array(z[name], dtype=float)
        arrays = {n: np.array(z[n]) for n in ls_data.KEY_ARRAYS}
        return LSData(sessions=pd.DatetimeIndex(pd.to_datetime(list(z["sessions"]))), keys=[str(k) for k in z["keys"]],
                      **arrays, funds=funds, rf=np.array(z["rf"], dtype=float),
                      month_ranks=json.loads(z["month_ranks"].item()), meta=json.loads(z["meta"].item()))


def lsdata_sha(data: LSData) -> str:
    """The sha256 of an LSData's content (every array, the keys, the sessions and month_ranks; meta left out), with
    every NaN and -0.0 written one way: equal content, equal hash."""
    h = hashlib.sha256()
    for name, arr in sorted(_arrays(data).items()):
        if name == "meta":
            continue
        a = np.asarray(arr)
        h.update(name.encode())
        h.update(str(a.shape).encode())
        if a.dtype.kind == "f":
            a = np.where(np.isnan(a), np.nan, a + 0.0)
            h.update(np.ascontiguousarray(a, dtype=float).tobytes())
        elif a.dtype.kind in "biu":
            h.update(np.ascontiguousarray(a).astype(np.int64).tobytes())
        else:
            h.update(json.dumps(a.tolist(), sort_keys=True).encode())
    return h.hexdigest()


def compare_data(a: LSData, b: LSData) -> list[str]:
    """The fields in which two LSData differ ([] when equal; NaN equals NaN)."""
    out = []
    if list(map(str, a.keys)) != list(map(str, b.keys)):
        out.append("keys")
    if not pd.DatetimeIndex(a.sessions).equals(pd.DatetimeIndex(b.sessions)):
        out.append("sessions")
    if out:
        return out
    for name in (*ls_data.KEY_ARRAYS, "rf"):
        x, y = np.asarray(getattr(a, name)), np.asarray(getattr(b, name))
        if x.shape != y.shape or not np.array_equal(x, y, equal_nan=x.dtype.kind == "f" and y.dtype.kind == "f"):
            out.append(name)
    if set(a.funds) != set(b.funds):
        out.append("funds")
    else:
        for sym in sorted(a.funds):
            for name in sorted(set(a.funds[sym]) | set(b.funds[sym])):
                x = np.asarray(a.funds[sym].get(name), dtype=float)
                y = np.asarray(b.funds[sym].get(name), dtype=float)
                if x.shape != y.shape or not np.array_equal(x, y, equal_nan=True):
                    out.append(f"funds.{sym}.{name}")
    if a.month_ranks != b.month_ranks:
        out.append("month_ranks")
    return out


# ====================================================================================================== the report
@dataclass
class DataReport:
    """What the run of a session knows about the inputs of session s (7.5). Book inputs: (a) the cache holds s complete,
    (b) at most MISSING_LIMIT of the wanted keys lack a daily bar, (c) ^IRX current through s-1, (d) the live data built.
    Decision inputs of t add (e) the 15 signal funds, (f) on a month-end the sector files' row for t, (g) the list of
    t+1's month (B054: on a week-end too), (h) the blank next session, (i) problems(cfg) empty and (j) on a week-end the
    share-basis check (N2 only)."""
    session: pd.Timestamp
    at: pd.Timestamp
    complete: bool = True
    feed_error: str | None = None
    keys_wanted: int = 0
    keys_missing: list = field(default_factory=list)
    irx_retrieved: pd.Timestamp | None = None
    irx_last: pd.Timestamp | None = None
    panel_error: str | None = None
    funds_missing: list = field(default_factory=list)
    sector_last: pd.Timestamp | None = None
    list_month: str | None = None
    list_size: int | None = None
    list_error: str | None = None
    list_expected: int = LIST_SIZE
    blank: list = field(default_factory=list)
    share_basis: dict | None = None
    # what earlier days lack (B049; the owner's yes of 2026-12-25): {fund: [days]} a month-end and a week-end decision
    # read, the volumes N2 reads, and {day: (stocks without a bar, stocks wanted)}; None when nothing was looked at
    month_gaps: dict | None = None
    week_gaps: dict | None = None
    volume_gaps: dict | None = None
    thin: dict | None = None

    @property
    def keys_with_bar(self) -> int:
        return self.keys_wanted - len(self.keys_missing)

    def irx_ok(self) -> bool:
        prev = pd.Timestamp(cal.previous_session(self.session))
        if self.irx_retrieved is None or self.irx_last is None:
            return False
        close_prev = cal.session_close(prev)
        return bool(self.irx_retrieved > close_prev and
                    pd.Timestamp(self.irx_last) >= prev - pd.Timedelta(days=IRX_STALE_DAYS))

    def book_reasons(self) -> list[tuple[str, str]]:
        """(name, text) of every book input that is missing, in the order of 7.5 ([] when complete)."""
        from .messages import REASONS
        prev = pd.Timestamp(cal.previous_session(self.session))
        out = []
        if not self.complete:
            out.append(("NOT_BOOKED_FEED", REASONS["NOT_BOOKED_FEED"].format(error=_short(self.feed_error or
                                                                                    "a request failed"))))
        if self.keys_wanted and len(self.keys_missing) > MISSING_LIMIT * self.keys_wanted + 1e-9:
            out.append(("NOT_BOOKED_BARS", REASONS["NOT_BOOKED_BARS"].format(n=len(self.keys_missing),
                                                                           m=self.keys_wanted,
                                                                           HH_MM=f"{self.at:%H:%M}")))
        if not self.irx_ok():
            out.append(("NOT_BOOKED_IRX", REASONS["NOT_BOOKED_IRX"].format(prev=f"{prev:%Y-%m-%d}")))
        if self.panel_error:
            out.append(("NOT_BOOKED_PANEL", REASONS["NOT_BOOKED_PANEL"].format(error=_short(self.panel_error))))
        return out

    def decision_reasons(self, monthly: bool, weekly: bool) -> list[tuple[str, str]]:
        """(name, text) of every decision input of the session that is missing, beyond the book inputs: the funds
        (e), the sector files (f), the month list (g) and the blank next session (h). (i) and (j) are the bot's."""
        from .messages import REASONS
        day = f"{pd.Timestamp(self.session):%Y-%m-%d}"
        out = []
        sectors_missing = [f for f in self.funds_missing if f in SECTOR_FUNDS]
        if monthly and sectors_missing:
            last = f"{self.sector_last:%Y-%m-%d}" if self.sector_last is not None else "before the data"
            out.append(("NO_DECISION_SECTORS", REASONS["NO_DECISION_SECTORS"].format(last=last, d=day)))
        for f in self.funds_missing:
            if monthly and f in SECTOR_FUNDS:
                continue
            if f in ALPACA_FUNDS:
                out.append(("NO_DECISION_FUND", REASONS["NO_DECISION_FUND"].format(fund=f, d=day)))
            else:                       # the lead's item 2: SPY, IEF, HYG, GLD and the sector funds are the stored files
                out.append(("NO_DECISION_FUND", REASONS["NO_DECISION_STORED_FUND"].format(fund=f, d=day)))
            break
        out += self.earlier_reasons(monthly, weekly)
        if (monthly or weekly) and (self.list_error or (self.list_size or 0) < self.list_expected):
            out.append(("NO_DECISION_LIST", REASONS["NO_DECISION_LIST"].format(
                month=self.list_month, error=_short(self.list_error or f"it has {self.list_size or 0} keys"))))
        if self.blank:
            out.append(("NO_DECISION_BLANK", REASONS["NO_DECISION_BLANK"]))
        return out

    def earlier_reasons(self, monthly: bool, weekly: bool) -> list[tuple[str, str]]:
        """(name, text) of the prices missing on earlier days that these decisions read: first the funds', which wait
        for the fund cutoff as the day's own do, then the sessions too few of whose stocks have a bar."""
        from .messages import REASONS, missing, thin
        out = []
        funds = missing("price", (self.month_gaps if monthly else self.week_gaps if weekly else None) or {}, "funds")
        if funds:
            out.append(("NO_DECISION_FUND", REASONS["NO_DECISION_EARLIER"].format(what=funds)))
        stocks_ = thin(self.thin or {}) if (monthly or weekly) else None
        if stocks_:
            out.append(("NO_DECISION_THIN", REASONS["NO_DECISION_EARLIER"].format(what=stocks_)))
        return out

    def earlier_words(self, monthly: bool, weekly: bool) -> str | None:
        """What earlier_reasons names, in words, for the text of a decision that failed on it."""
        from .messages import joined, missing, thin
        return joined(missing("price", (self.month_gaps if monthly else self.week_gaps if weekly else None) or {},
                              "funds"), thin(self.thin or {}) if (monthly or weekly) else None)

    def as_dict(self) -> dict:
        def few(gaps):
            return {k: [*v[:3], *([f"{len(v) - 3} more"] if len(v) > 3 else [])] for k, v in (gaps or {}).items()}
        return {"session": f"{self.session:%Y-%m-%d}", "at": str(self.at), "complete": self.complete,
                "feed_error": self.feed_error, "keys_wanted": self.keys_wanted, "keys_missing": self.keys_missing[:50],
                "irx_retrieved": str(self.irx_retrieved), "irx_last": str(self.irx_last),
                "panel_error": self.panel_error, "funds_missing": self.funds_missing,
                "sector_last": str(self.sector_last), "list_month": self.list_month, "list_size": self.list_size,
                "list_error": self.list_error, "blank": self.blank, "share_basis": self.share_basis,
                "earlier": None if self.thin is None else {
                    "month_end": few(self.month_gaps), "week_end": few(self.week_gaps),
                    "volume": few(self.volume_gaps),
                    "thin": {k: list(v) for k, v in list(self.thin.items())[:10]}}}


def _short(text) -> str:
    """At most 120 characters of an error's text (Appendix B; it never contains a key)."""
    return str(text).replace("\n", " ")[:120]


def funds_missing(live: LSData, i: int) -> list[str]:
    """The signal funds without a value (adjusted close and volume) on session index i of the live data."""
    out = []
    for sym in SIGNAL_FUNDS:
        f = live.funds.get(sym)
        if f is None:
            out.append(sym)
            continue
        if not (np.isfinite(f["adj_close"][i]) and np.isfinite(f["volume"][i])):
            out.append(sym)
    return out


def _lacking(live: LSData, sym: str, field_: str, rows) -> list[str]:
    """The days among the session indexes `rows` on which a fund has no usable value, a number above zero: a volume the
    source does not have arrives as 0 (yfinance fills it so). A fund that is not in the data lacks them all."""
    f = live.funds.get(sym)
    rows = np.asarray(rows, dtype=np.int64)
    if f is None:
        bad = np.ones(len(rows), dtype=bool)
    else:
        x = np.asarray(f[field_], dtype=float)[rows]
        bad = ~(np.isfinite(x) & (x > 0))
    return [f"{live.sessions[r]:%Y-%m-%d}" for r in rows[bad]]


def price_gaps(live: LSData, i: int, monthly: bool, weekly: bool) -> dict[str, list[str]]:
    """{fund: [days]}: the closes of days before session index i that the decision after i's close reads and the data
    lack ({} when they are all there). A month-end reads every signal fund over the READ_SESSIONS returns that end at i
    (SP12 and N1 regress on them; SP11's and N1's close of the previous month-end lies inside). A week-end reads SPY
    over the same stretch (R5's betas) and the nine sector funds at the previous week-end (N2)."""
    stretch = np.arange(max(0, i - READ_SESSIONS), i)
    if weekly and not monthly:
        week = clock._week(live.sessions[i])
        before = next((r for r in range(i - 1, -1, -1) if clock._week(live.sessions[r]) != week), None)
    out = {}
    for sym in SIGNAL_FUNDS:
        if monthly or (weekly and sym == "SPY"):
            rows = stretch
        elif weekly and sym in SECTOR_FUNDS:
            rows = [] if before is None else [before]
        else:
            continue
        days = _lacking(live, sym, "adj_close", rows)
        if days:
            out[sym] = days
    return out


def volume_gaps(live: LSData, i: int) -> dict[str, list[str]]:
    """{sector fund: [days]}: the volumes N2 reads at session index i (its own week and the VOLUME_WEEKS weeks before)
    and the data lack. Day i itself counts when its price is there: without a price the whole row is missing, and
    funds_missing says so."""
    first = clock._week(live.sessions[i]) - VOLUME_WEEKS
    rows = []
    for r in range(i - 1, -1, -1):
        if clock._week(live.sessions[r]) < first:
            break
        rows.append(r)
    out = {}
    for sym in SECTOR_FUNDS:
        days = _lacking(live, sym, "volume", rows[::-1])
        if not _lacking(live, sym, "adj_close", [i]):
            days += _lacking(live, sym, "volume", [i])
        if days:
            out[sym] = days
    return out


def thin_days(live: LSData, i: int, ahead: bool = True) -> dict[str, tuple[int, int]]:
    """{day: (stocks without a bar, stocks looked at)}: the sessions of the stretch before index i on which more than
    MISSING_LIMIT of the stocks have no bar, the limit a session must meet to be booked (7.5 b). A few halted stocks are
    normal; more means the data, not the market, are missing. Two lists are looked at: that session's own, and the next
    session's, which the decision after i chooses from. On a month's last session that is the new month's list, and the
    stocks new on it can lack days the old list has (2026-12-24 for January's). There a stock counts from its first bar
    on: one that was not trading yet lacks nothing. Without `ahead`, each session's own list only."""
    rows = np.arange(max(0, i - READ_SESSIONS), i)
    U, has = np.asarray(live.U).astype(bool), np.asarray(live.has_bar).astype(bool)
    began = np.maximum.accumulate(has, axis=0)[rows]
    out: dict = {}
    for listed in (U[rows], began & U[min(i + 1, len(U) - 1)])[: 1 + ahead]:
        for r, n, m in zip(rows, (listed & ~has[rows]).sum(axis=1), listed.sum(axis=1)):
            if n > MISSING_LIMIT * m + 1e-9:
                out.setdefault(f"{live.sessions[r]:%Y-%m-%d}", (int(n), int(m)))
    return dict(sorted(out.items()))


def gone_bars(live: LSData, i: int, days_dir) -> tuple[dict[str, list[str]], list[str]]:
    """({key: [days]}, [days]): the stock bars that a day file of the stretch before index i holds and the data no
    longer have, and the day files that could not be read. The run after a booking compares its day file once
    (compare_day); this looks at every day file, so a price that goes later is seen too."""
    col = {str(k): j for j, k in enumerate(live.keys)}
    has = np.asarray(live.has_bar)
    gone: dict = {}
    unread = []
    for r in range(max(0, i - READ_SESSIONS), i):
        day = f"{live.sessions[r]:%Y-%m-%d}"
        path = Path(days_dir) / f"{day}.csv.gz"
        if not path.exists():
            continue
        try:
            old = pd.read_csv(path, usecols=["kind", "name", "has_bar"])
            keys = old.loc[(old["kind"] == "key") & (old["has_bar"] == 1), "name"]
        except Exception:  # noqa: BLE001 - said on the line; a damaged copy of the past stops no booking
            unread.append(day)
            continue
        for k in keys:
            if k not in col or not has[r, col[k]]:
                gone.setdefault(str(k), []).append(day)
    return gone, unread


def sector_last(live: LSData, i: int) -> pd.Timestamp | None:
    """The latest session up to index i on which every sector fund has a value."""
    ok = np.ones(i + 1, dtype=bool)
    for sym in SECTOR_FUNDS:
        f = live.funds.get(sym)
        if f is None:
            return None
        ok &= np.isfinite(np.asarray(f["adj_close"][:i + 1], dtype=float))
    idx = np.flatnonzero(ok)
    return pd.Timestamp(live.sessions[idx[-1]]) if len(idx) else None


# ====================================================================================================== the panel source
def _bar_fields():
    from ..stocks import panel as panel_mod
    return panel_mod.BAR_FIELDS, panel_mod.BAR_COUNT_FIELDS, panel_mod.SESSION_MINUTES, panel_mod.FUNDS


def empty_year(year: int, bar_minutes: int, keys=()) -> dict:
    """A year of the panel's bar cache with no bar at all: every session of the year, the given keys and all 21 funds
    listed, prices NaN and counts 0 (no bar of a session that has not happened can be stored; 6.4)."""
    BAR_FIELDS, COUNTS, SESSION_MINUTES, FUNDS = _bar_fields()
    days = cal.sessions(f"{year}-01-01", f"{year}-12-31")
    days = days[days.year == int(year)]
    B = SESSION_MINUTES // int(bar_minutes)
    keys = sorted(keys)
    out = {"days": days.as_unit("s").asi8, "keys": np.array(keys, dtype=object), "funds": np.array(FUNDS, dtype=object)}
    for f in BAR_FIELDS:
        out["k_" + f] = np.full((len(days), B, len(keys)), 0.0 if f in COUNTS else np.nan)
        if f != "n":
            out["f_" + f] = np.full((len(days), B, len(FUNDS)), 0.0 if f in COUNTS else np.nan)
    return out


class StackSource(feed.LiveSource):
    """The panel's inputs for the live data of the run of session t: the research caches up to their end and the bot's
    own cache after it (D09's LiveSource with no session: an after-close panel, nothing masked), cut at t: nothing
    dated after t is read. A year all of whose sessions are after t is an empty year (empty_year), so the panel can
    reach t+1 across a new year (6.4)."""

    def __init__(self, cache, t, live_top=None):
        super().__init__(cache, session=None, live_top=live_top)
        self.t = pd.Timestamp(t).normalize()

    def daily(self, key):
        frame = super().daily(key)
        return None if frame is None else frame[frame.index <= self.t]

    def actions(self, key, frame, require_spin_offs=True):
        out = super().actions(key, frame, require_spin_offs=require_spin_offs)
        if len(out):
            keep = (pd.to_datetime(out["date"]) <= self.t).to_numpy()
            attrs = dict(out.attrs)
            out = out[keep].reset_index(drop=True)
            out.attrs.update(attrs)
        return out

    def year_bars(self, year, bar_minutes):
        days = cal.sessions(f"{int(year)}-01-01", f"{int(year)}-12-31")
        days = days[days.year == int(year)]
        if len(days) and days[0] > self.t:
            plan = self.minute_plan(self.top200())
            keys = [k for k, ys in zip(plan["key"], plan["years"]) if int(year) in set(ys)] if len(plan) else []
            return empty_year(int(year), bar_minutes, keys)
        data = super().year_bars(year, bar_minutes)
        stamp = pd.to_datetime(data["days"], unit="s")
        later = np.flatnonzero(stamp > self.t)
        if len(later):
            BAR_FIELDS, COUNTS, _, _ = _bar_fields()
            data = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in data.items()}
            for prefix in ("k_", "f_"):
                for f in BAR_FIELDS:
                    if prefix + f in data:
                        data[prefix + f][later] = 0.0 if f in COUNTS else np.nan
        return data

    def fund_daily(self, fund):
        """The stored file with every value after t blanked. The rows after t keep only their `split`: the panel puts the
        file's split-adjusted prices back on the bars' raw scale with every later split (qlab.stocks.panel._later_splits),
        and a split after t is known when the file is read (a dry run on a past session)."""
        frame = super().fund_daily(fund).copy()
        later = frame.index > self.t
        if later.any():
            for col in frame.columns:
                if col != "split":
                    frame.loc[later, col] = np.nan
        return frame

    def aux(self, days):
        from ..data import store
        out = {}
        try:
            vix = store.load("VIX")["close"]
            out["VIX"] = vix[vix.index <= self.t].reindex(days).to_numpy(dtype=float)
        except Exception:  # noqa: BLE001 - optional, as in the panel's own _aux
            out["VIX"] = np.full(len(days), np.nan)
        try:
            irx = store.load("^IRX")["close"]
            irx = irx[irx.index <= self.t]
            grid = cal.sessions(min(irx.index[0], days[0]), days[-1])
            rate = (irx.reindex(grid).ffill() / 100.0).clip(lower=0.0).reindex(days)
            out["rf"] = rate.fillna(0.0).to_numpy(dtype=float)
        except Exception:  # noqa: BLE001 - the book inputs check ^IRX themselves (7.5 c); never a silent zero there
            out["rf"] = np.zeros(len(days))
        return out


def stack_source(cache, t, live_top=None) -> StackSource:
    return StackSource(cache, t, live_top)


def assemble(end, history_from, source, funds: dict) -> LSData:
    """The card's data panel over [history_from, end], exactly as build_ls_data assembles it (the B001 check on the fund
    frames, build_stock_panel, the fund series on the panel's sessions, the month lists), with the panel built from
    history_from instead of 2016-01-04."""
    from ..stocks import panel as panel_mod
    end_ts, first = pd.Timestamp(end).normalize(), pd.Timestamp(history_from).normalize()
    missing = [sym for sym in ls_data.FUNDS if sym not in funds]
    if missing:
        raise ValueError(f"the fund frames given lack {missing}")
    frames = {}
    for sym in ls_data.FUNDS:
        frame = pd.DataFrame(funds[sym]).copy()
        frame.index = pd.DatetimeIndex(frame.index).tz_localize(None).normalize()
        lack = [c for c in ls_data.FUND_FIELDS if c not in frame.columns]
        if lack:
            raise ValueError(f"the fund frame of {sym} has no {lack}")
        frames[sym] = frame.loc[frame.index <= end_ts]
    report, frames = ls_data.b001_volume_check(frames, first, end_ts)
    if not report["ok"]:
        raise ls_data.VolumeScaleError(ls_data._b001_message(report))
    panel = panel_mod.build_stock_panel(first, end_ts, bar_minutes=30, history_from=first, source=source)
    sessions = pd.DatetimeIndex(panel.days)
    if len(sessions) == 0 or sessions[-1] > end_ts:
        raise ValueError(f"the stock panel runs past {end_ts.date()}")
    fund_series = {}
    for sym in ls_data.FUNDS:
        f = frames[sym].reindex(sessions)
        fund_series[sym] = {"adj_close": f["adj_close"].to_numpy(dtype=float).copy(),
                            "volume": pd.to_numeric(f["volume"], errors="coerce").to_numpy(dtype=float).copy()}
    month_ranks = ls_data.month_ranks_table(source.top200(), sessions[-1])
    meta = {"end": str(sessions[-1].date()), "history_from": str(first.date()), "built_with": "stackbot.assemble",
            "panel": {k: panel.meta.get(k) for k in ("start", "history_from", "end", "conventions", "corrections_sha",
                                                     "missing", "spin_offs_checked")},
            "b001": {"ok": report["ok"], "checked": len(report["checked"]), "from_2022": report["from_2022"]},
            "source": type(source).__name__, "month_ranks": [min(month_ranks), max(month_ranks)] if month_ranks else []}
    data = LSData(sessions=sessions, keys=list(panel.keys), O=panel.O.copy(), H=panel.H.copy(), L=panel.L.copy(),
                  C=panel.C.copy(), V=panel.V.copy(), night=panel.night.copy(), day=panel.day.copy(),
                  split=panel.split.copy(), dividend=panel.dividend.copy(), spin_value=panel.spin_value.copy(),
                  has_bar=np.asarray(panel.has_daily(), dtype=bool).copy(), U=(np.asarray(panel.U) == 1).copy(),
                  rank=np.asarray(panel.rank, dtype=float).copy(), sector=np.asarray(panel.sector, dtype=np.int64).copy(),
                  funds=fund_series, rf=np.asarray(panel.aux["rf"], dtype=float).copy(), month_ranks=month_ranks,
                  meta=meta)
    del panel
    data.validate()
    return data


# ====================================================================================================== fund frames
def read_stored_fund(sym: str, tries: int = FUND_READ_TRIES, pause: float = FUND_READ_PAUSE) -> pd.DataFrame:
    """A stored fund file (data/cache/daily, read only), tried up to three times two seconds apart: the fund tick
    rewrites these files in place (7.5 f)."""
    from ..data import store
    last = None
    for attempt in range(int(tries)):
        try:
            return store.load(sym)
        except Exception as exc:  # noqa: BLE001 - a half-written gzip file: wait and read again
            last = exc
            if attempt + 1 < tries:
                time.sleep(pause)
    raise DataError(f"the stored file of {sym} could not be read: {type(last).__name__}: {_short(last)}")


def funds_path(root: Path, sym: str) -> Path:
    return Path(root) / "funds" / f"{sym}.csv.gz"


def read_alpaca_fund(root: Path, sym: str) -> pd.DataFrame | None:
    """The bot's own daily bars of USO or UUP (var/stackbot/funds): t,o,h,l,c,v,c_split,v_split,c_all,v_all, indexed by
    session date."""
    path = funds_path(root, sym)
    if not path.exists():
        return None
    df = pd.read_csv(path)
    if df.empty:
        return None
    df.index = pd.to_datetime(df.pop("t"), utc=True, format="ISO8601").dt.tz_convert("America/New_York") \
        .dt.normalize().dt.tz_localize(None)
    df.index.name = "date"
    return df[~df.index.duplicated(keep="last")].sort_index()


def signal_fund_frames(root: Path, t, stored_only: bool = False) -> dict:
    """{symbol: frame with adj_close and volume (and split where the file has it)} for the 15 signal funds, cut at t:
    the stored files for SPY, IEF, HYG, GLD and the sector funds; Alpaca's `all`-adjusted close and volume for USO and
    UUP (the lead's item 2). stored_only: the stored files for all 15 (the dry run without downloads)."""
    t = pd.Timestamp(t).normalize()
    out = {}
    for sym in SIGNAL_FUNDS:
        if sym in ALPACA_FUNDS and not stored_only:
            df = read_alpaca_fund(root, sym)
            if df is None:
                frame = pd.DataFrame({"adj_close": [], "volume": []}, index=pd.DatetimeIndex([], name="date"))
            else:
                frame = pd.DataFrame({"adj_close": df["c_all"].astype(float), "volume": df["v_all"].astype(float)},
                                     index=df.index)
        else:
            frame = read_stored_fund(sym)
        out[sym] = frame[frame.index <= t]
    return out


# ====================================================================================================== self-checks on data
def vendor_check(alpaca: dict, yahoo: dict, since=None) -> dict:
    """USO and UUP, Alpaca against the stored Yahoo files, on the days both have (7.8; the lead's item 2): the
    split-adjusted close (Alpaca c_split, Yahoo close) as a relative gap, and the daily total return (Alpaca c_all, Yahoo
    adj_close) as an absolute gap. "ok" when at least 99% of the days are within 50 bp on the close and 10 bp on the
    return; otherwise "differs" with the worst days."""
    out = {"result": "ok", "funds": {}}
    for sym in ALPACA_FUNDS:
        a, y = alpaca.get(sym), yahoo.get(sym)
        if a is None or y is None or not len(a) or not len(y):
            out["funds"][sym] = {"days": 0, "note": "no overlap"}
            out["result"] = "differs"
            continue
        both = a.index.intersection(y.index)
        if since is not None:
            both = both[both >= pd.Timestamp(since)]
        a2, y2 = a.reindex(both), y.reindex(both)
        close_gap = (a2["c_split"].astype(float) / y2["close"].astype(float) - 1.0).abs()
        ra = a2["c_all"].astype(float).pct_change()
        ry = y2["adj_close"].astype(float).pct_change()
        ret_gap = (ra - ry).abs()
        ok_close = close_gap <= VENDOR_CLOSE + 1e-12
        ok_ret = ret_gap.iloc[1:] <= VENDOR_RETURN + 1e-12 if len(ret_gap) > 1 else ret_gap.iloc[0:0]
        n = int(close_gap.notna().sum())
        share_close = float(ok_close.mean()) if n else 0.0
        share_ret = float(ok_ret.mean()) if len(ok_ret) else 0.0
        worst = sorted(((float(v), f"{d:%Y-%m-%d}") for d, v in ret_gap.iloc[1:].items() if np.isfinite(v)),
                       reverse=True)[:5]
        worst_close = sorted(((float(v), f"{d:%Y-%m-%d}") for d, v in close_gap.items() if np.isfinite(v)),
                             reverse=True)[:5]
        good = n > 0 and share_close >= VENDOR_SHARE and share_ret >= VENDOR_SHARE
        out["funds"][sym] = {"days": n, "first": f"{both[0]:%Y-%m-%d}" if n else None,
                             "last": f"{both[-1]:%Y-%m-%d}" if n else None, "close_within": round(share_close, 6),
                             "return_within": round(share_ret, 6),
                             "worst_return_days": [[d, round(v * 1e4, 2)] for v, d in worst],
                             "worst_close_days": [[d, round(v * 1e4, 2)] for v, d in worst_close],
                             "result": "ok" if good else "differs"}
        if not good:
            out["result"] = "differs"
    return out


def share_basis_check(stored: dict, raw_volume, t, splits_from=None) -> dict:
    """(j), on a week-end: for each split in the stored file of a sector fund inside the 27 weeks before t (the 26
    reference weeks of N2's volume shock and t's own week), is the stored volume on one share basis across it? The
    stored volume (Yahoo's, split-adjusted) is divided by Alpaca's raw count of the session (`raw_volume(sym, first,
    last)` -> shares by session) put on the post-split basis (a session before the split times the ratio). The median
    ratio over the 20 sessions before the split and over up to 20 from it on (at least SHARE_BASIS_MIN) must agree
    within 15% (|ln| <= ln 1.15), the form of bank B001's check that card R1 sets. Splits found: none (the usual case)
    pass at once."""
    t = pd.Timestamp(t).normalize()
    monday = t - pd.Timedelta(days=int(t.weekday()))
    first = pd.Timestamp(splits_from) if splits_from is not None else monday - pd.Timedelta(weeks=SHARE_BASIS_WEEKS - 1)
    out = {"ok": True, "from": f"{first:%Y-%m-%d}", "splits": []}
    for sym in SECTOR_FUNDS:
        frame = stored.get(sym)
        if frame is None or "split" not in frame.columns:
            continue
        sp = pd.to_numeric(frame["split"], errors="coerce").fillna(0.0)
        events = sp[(sp != 0) & (sp != 1) & (sp.index >= first) & (sp.index <= t)]
        for day, ratio in events.items():
            day = pd.Timestamp(day)
            before = cal.sessions(day - pd.Timedelta(days=3 * SHARE_BASIS_SESSIONS + 10), day - pd.Timedelta(days=1))
            before = before[-SHARE_BASIS_SESSIONS:]
            after = cal.sessions(day, t)[:SHARE_BASIS_SESSIONS]
            item = {"fund": sym, "split": f"{day:%Y-%m-%d}", "ratio": float(ratio), "after_sessions": int(len(after))}
            if len(after) < SHARE_BASIS_MIN or len(before) < SHARE_BASIS_SESSIONS:
                item.update(ok=False, note="too few sessions on one side of the split to judge it yet")
            else:
                raw = pd.Series(raw_volume(sym, before[0], after[-1]), dtype=float)
                raw = raw.copy()
                raw[raw.index < day] = raw[raw.index < day] * float(ratio)
                vol = pd.to_numeric(frame["volume"], errors="coerce").astype(float)
                ratios = {}
                good = True
                for side, days in (("before", before), ("after", after)):
                    s, r = vol.reindex(days), raw.reindex(days)
                    ok = np.isfinite(s) & np.isfinite(r) & (s > 0) & (r > 0)
                    if not ok.all():
                        good = False
                        break
                    ratios[side] = float((s / r).median())
                if not good:
                    item.update(ok=False, note="a session without a stored volume or a raw count")
                else:
                    ln = abs(float(np.log(ratios["before"] / ratios["after"])))
                    item.update(before=ratios["before"], after=ratios["after"], ln=ln,
                                ok=bool(ln <= SHARE_BASIS_LIMIT + 1e-12))
            out["splits"].append(item)
            out["ok"] = out["ok"] and bool(item["ok"])
    return out


# ====================================================================================================== day files (7.7)
DAY_COLUMNS = ["kind", "name", "o", "h", "l", "c", "v", "split", "dividend", "spin_value", "has_bar", "adj_close",
               "adj_close_prev", "volume"]


def day_frame(live: LSData, i: int, keys=None) -> pd.DataFrame:
    """Session index i of the live data as the bot booked and decided on it: each key's o, h, l, c, v, split, dividend,
    spin_value and has_bar (every key of the data, or `keys`), each fund's adjusted close (and the one before, so that
    its return can be compared) and volume, and rf."""
    col = {str(k): j for j, k in enumerate(live.keys)}
    names = [str(k) for k in (keys if keys is not None else live.keys) if str(k) in col]
    j = np.array([col[n] for n in names], dtype=np.int64)
    pick = lambda name: np.asarray(getattr(live, name), dtype=float)[i, j] if len(j) else np.zeros(0)  # noqa: E731
    keys_df = pd.DataFrame({"kind": "key", "name": names, "o": pick("O"), "h": pick("H"), "l": pick("L"),
                            "c": pick("C"), "v": pick("V"), "split": pick("split"), "dividend": pick("dividend"),
                            "spin_value": pick("spin_value"),
                            "has_bar": np.asarray(live.has_bar, dtype=bool)[i, j].astype(int) if len(j) else [],
                            "adj_close": np.nan, "adj_close_prev": np.nan, "volume": np.nan})
    rows = []
    for sym in sorted(live.funds):
        f = live.funds[sym]
        rows.append({"kind": "fund", "name": sym, "adj_close": float(f["adj_close"][i]),
                     "adj_close_prev": float(f["adj_close"][i - 1]) if i > 0 else np.nan,
                     "volume": float(f["volume"][i])})
    rows.append({"kind": "rf", "name": "rf", "c": float(np.asarray(live.rf)[i]),
                 "o": float(np.asarray(live.rf)[i - 1]) if i > 0 else np.nan})
    other = pd.DataFrame(rows, columns=DAY_COLUMNS)
    return pd.concat([keys_df[DAY_COLUMNS], other], ignore_index=True)


def write_day_file(path, frame: pd.DataFrame) -> str:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.name + ".tmp")
    frame.to_csv(scratch, index=False, compression={"method": "gzip", "mtime": 0}, float_format="%.17g")
    os.replace(scratch, path)
    return file_sha256(path)


def read_day_file(path) -> pd.DataFrame | None:
    path = Path(path)
    return pd.read_csv(path) if path.exists() else None


def _same(a, b, rel: float = 0.0) -> bool:
    a, b = float(a), float(b)
    if np.isnan(a) and np.isnan(b):
        return True
    if np.isnan(a) or np.isnan(b):
        return False
    if rel == 0.0:
        return a == b
    return abs(a - b) <= rel * max(abs(a), abs(b), 1e-300)


FUND_RETURN_REL = 1e-7          # funds are compared by their daily return: Yahoo restates adjusted closes at dividends


def compare_day(old: pd.DataFrame, new: pd.DataFrame) -> dict:
    """A day file against the same session in fresh data (7.7): price fields, corporate actions and bars that appear or
    disappear are revisions; a volume that differs with the price fields unchanged is only counted (its median and
    largest relative change). Funds are compared by their daily return, rf exactly."""
    o = old.set_index(["kind", "name"])
    n = new.set_index(["kind", "name"])
    revisions, vol_changes = [], []
    for idx in o.index.union(n.index):
        if idx not in o.index or idx not in n.index:
            if idx[0] == "key":
                had = idx in o.index and int(o.loc[idx, "has_bar"]) == 1
                has = idx in n.index and int(n.loc[idx, "has_bar"]) == 1
                if had != has:
                    revisions.append({"name": idx[1], "fields": ["bar " + ("appeared" if has else "disappeared")]})
            continue
        a, b = o.loc[idx], n.loc[idx]
        if idx[0] == "key":
            fields = []
            if int(a["has_bar"]) != int(b["has_bar"]):
                fields.append("bar " + ("appeared" if int(b["has_bar"]) else "disappeared"))
            for f in ("o", "h", "l", "c", "split", "dividend", "spin_value"):
                if not _same(a[f], b[f]):
                    fields.append(f)
            if fields:
                revisions.append({"name": idx[1], "fields": fields})
            elif not _same(a["v"], b["v"]) and np.isfinite(float(a["v"])) and np.isfinite(float(b["v"])) \
                    and float(a["v"]) > 0:
                vol_changes.append(abs(float(b["v"]) / float(a["v"]) - 1.0))
        elif idx[0] == "fund":
            ra = float(a["adj_close"]) / float(a["adj_close_prev"]) if np.isfinite(float(a["adj_close_prev"])) else np.nan
            rb = float(b["adj_close"]) / float(b["adj_close_prev"]) if np.isfinite(float(b["adj_close_prev"])) else np.nan
            fields = []
            if not _same(ra, rb, FUND_RETURN_REL):
                fields.append("return")
            if np.isfinite(float(a["adj_close"])) != np.isfinite(float(b["adj_close"])):
                fields.append("value " + ("appeared" if np.isfinite(float(b["adj_close"])) else "disappeared"))
            if fields:
                revisions.append({"name": idx[1], "fields": fields})
            elif not _same(a["volume"], b["volume"]) and np.isfinite(float(a["volume"])) and float(a["volume"]) > 0:
                vol_changes.append(abs(float(b["volume"]) / float(a["volume"]) - 1.0))
        else:                                    # rf of s-1: the rate s's night was booked with
            if not _same(a["o"], b["o"]):
                revisions.append({"name": "rf", "fields": ["rf"]})
    return {"revised": revisions, "volume_changes": len(vol_changes),
            "volume_median": float(np.median(vol_changes)) if vol_changes else 0.0,
            "volume_max": float(np.max(vol_changes)) if vol_changes else 0.0}


# ====================================================================================================== providers
def _fail_spec(fail: dict, step: str, s) -> object:
    entry = (fail or {}).get(step)
    if not entry:
        return None
    day = f"{pd.Timestamp(s):%Y-%m-%d}"
    if isinstance(entry, (set, list, tuple)):
        return True if day in {str(x)[:10] for x in entry} else None
    return entry.get(day)


class SyntheticProvider:
    """Made-up or stored data presented as the live feeds would present it (tests and positions-only replays): the run
    of session t gets as_of(full, t) from history_from. It never downloads.

    `fail` makes a step fail, by session ("YYYY-MM-DD"), always (True) or for the first n runs (an int):
      "feed", "irx"                  the session's download or ^IRX, at the runs from that session on;
      "panel", "blank", "list", "share_basis", "sectors"
                                     the live data (or that check) of the runs of that session;
      "bars": {day: [keys]}, "fund": {day: [funds]}   (or ([...], n)): those values blanked on that day in the data
                                     served by that day's runs (later runs see them: a revision)."""
    replay = True

    def __init__(self, full: LSData, fail: dict | None = None, irx_retrieved=None, frames=None):
        self.full = full
        self.fail = dict(fail or {})
        self.runs: list = []
        self.irx_retrieved = irx_retrieved
        self.frames = frames
        sizes = [len(r) for r in full.month_ranks.values()]
        self.list_size = int(max(sizes)) if sizes else LIST_SIZE

    def begin_run(self, t) -> None:
        self.runs.append(pd.Timestamp(t).normalize())

    def _hit(self, step: str, day, same_day: bool):
        spec = _fail_spec(self.fail, step, day)
        if spec is None:
            return None
        payload = None
        if isinstance(spec, tuple) and len(spec) == 2 and isinstance(spec[1], int):
            payload, spec = list(spec[0]), spec[1]
        elif isinstance(spec, (list, set)):
            payload, spec = list(spec), True
        d = pd.Timestamp(day).normalize()
        k = max(1, sum(1 for r in self.runs if (r == d if same_day else r >= d)))
        if spec is True or (isinstance(spec, int) and not isinstance(spec, bool) and k <= spec):
            return payload if payload is not None else True
        return None

    def refresh(self, bot, t, now, first: bool = False) -> dict:
        if self._hit("feed", t, False):
            return {"errors": ["made-up: Alpaca could not be reached"], "requests": 0}
        return {"errors": [], "requests": 0}

    def complete(self, bot, s) -> tuple[bool, str | None]:
        if self._hit("feed", s, False):
            return False, "made-up: Alpaca could not be reached"
        return True, None

    def irx(self, bot, s) -> dict:
        prev = pd.Timestamp(cal.previous_session(pd.Timestamp(s)))
        if self._hit("irx", s, False):
            return {"retrieved": cal.session_close(prev) - pd.Timedelta(hours=1), "last": prev}
        when = self.irx_retrieved if self.irx_retrieved is not None else \
            cal.session_close(pd.Timestamp(s)) + pd.Timedelta(minutes=10)
        return {"retrieved": pd.Timestamp(when), "last": pd.Timestamp(s)}

    def live_data(self, bot, t, history_from) -> LSData:
        t = pd.Timestamp(t).normalize()
        if self._hit("panel", t, True):
            raise DataError("made-up: the panel could not be built")
        out = span(as_of(self.full, t), history_from)
        i = out.D - 2
        keys = self._hit("bars", t, True)
        if keys:
            col = {str(k): j for j, k in enumerate(out.keys)}
            for k in keys:
                if k in col:
                    j = col[k]
                    for name in MARKET_FIELDS:
                        getattr(out, name)[i, j] = np.nan
                    out.has_bar[i, j] = False
        funds = self._hit("fund", t, True)
        for sym in (funds or []):
            for v in out.funds.get(sym, {}).values():
                v[i] = np.nan
        if self._hit("sectors", t, True):
            for sym in SECTOR_FUNDS:
                for v in out.funds.get(sym, {}).values():
                    v[i] = np.nan
        if self._hit("blank", t, True):
            out.C[-1, 0] = 100.0
        if self._hit("list", t, True):
            nxt = f"{pd.Timestamp(out.sessions[-1]).to_period('M')}"
            if nxt != f"{t.to_period('M')}":
                out.month_ranks.pop(nxt, None)
        return out

    def share_basis(self, bot, t, live) -> dict:
        if self._hit("share_basis", t, True):
            return {"ok": False, "splits": [{"fund": "XLK", "split": f"{pd.Timestamp(t):%Y-%m-%d}", "ok": False,
                                             "note": "made-up: the stored volume changes basis at the split"}]}
        return {"ok": True, "splits": []}

    def vendor_frames(self, bot, t):
        return self.frames


def _has_year(path, year: int) -> bool:
    """Whether the bot's own file of 15-minute bars holds what the backfill stores for that year. In the research
    files' last year the nightly download writes the same file from the day after they end, so the file being there says
    nothing: it must hold a session the research files should have had."""
    from ..stockbot import feed
    if not path.exists():
        return False
    if int(year) < feed.RESEARCH_END.year:
        return True
    t = pd.read_csv(path, usecols=["t"])["t"]
    first = pd.to_datetime(t, utc=True, format="ISO8601").min()
    return bool(len(t)) and first.tz_convert("America/New_York").tz_localize(None).normalize() <= feed.RESEARCH_END


def _has_day(path, day) -> bool:
    """Whether the bot's own file of 15-minute bars holds a session. (A bar of the regular session has the same date in
    UTC, as stored, and in New York.)"""
    return path.exists() and bool((pd.read_csv(path, usecols=["t"], dtype=str)["t"].str[:10] == f"{day:%Y-%m-%d}").any())


class AlpacaProvider:
    """The live feeds (7.3): Alpaca's market data through D09's feed functions and the fence, into the bot's own cache;
    the stored fund files and ^IRX read only. `get` replaces qlab.data.minute._get (tests: a fake that records paths)."""
    replay = False
    list_size = LIST_SIZE

    def __init__(self, get=None):
        from ..data import minute
        self._get = get or minute._get
        self.requests = 0
        self.paths: list = []

    def begin_run(self, t) -> None:
        return None

    def get(self, path, params):
        self.requests += 1
        self.paths.append(path)
        return self._get(path, params)

    # ---------------------------------------------------------------- D09's grouping, re-implemented (7.3)
    def _asof(self) -> dict:
        from ..data import stocks
        t = stocks.spells()
        used = stocks._manifest()
        return {k: used.get(f"daily/{k}", {}).get("asof", a) for k, a in zip(t["key"], t["asof"])}

    def _ticker(self) -> dict:
        from ..data import stocks
        t = stocks.spells()
        return dict(zip(t["key"], t["ticker"]))

    def _groups(self, keys) -> dict:
        from ..stockbot import feed
        asof, ticker = self._asof(), self._ticker()
        out: dict = {}
        for k in sorted(keys):
            out.setdefault(feed._asof_or_none(asof.get(k)), []).append((k, ticker.get(k, k.split("_")[0])))
        return out

    # ---------------------------------------------------------------- downloads
    def _store(self, bot, T, keys, now, adjustments=("raw", "split", "dividend", "all"), bars_from=None) -> list[str]:
        """Daily rows (from OVERLAP_FROM, or 2016 for a key without a research file, through T, in one go) and, with
        bars_from, the regular-session 15-minute bars from that session through T, as D09's REFRESH stores them."""
        from ..data import stocks
        from ..stockbot import feed
        if not keys:
            return []
        cap = pd.Timestamp(now) - feed.FEED_DELAY
        errors = []
        batches: dict = {}
        for asof, pairs in self._groups(keys).items():
            for k, tk in pairs:
                start = feed.OVERLAP_FROM if (stocks.DAILY_DIR / f"{k}.csv.gz").exists() else \
                    pd.Timestamp(stocks.DAILY_FROM)
                batches.setdefault((asof, start), []).append((k, tk))
        for (asof, start), pairs in batches.items():
            names = [tk for _, tk in pairs]
            got, bad = {}, set()
            for adj in adjustments:
                got[adj], failed = feed.daily_rows_many(names, asof, start, T, adj, get=self.get, now=now)
                bad |= set(failed)
            bars = {}
            if bars_from is not None:
                bars, failed = feed.multi_bars(names, asof, "15Min", cal.session_open(bars_from), cal.session_close(T),
                                               get=self.get, not_after=cap)
                bad |= set(failed)
            for k, tk in pairs:
                if tk in bad:
                    errors.append(f"{k}: a multi-symbol request failed after retries")
                    continue
                if set(adjustments) == {"raw"}:                       # as D09's REFRESH stores them
                    bot.cache.store_raw(k, got["raw"][tk])
                else:
                    bot.cache.store_daily(k, *(got[adj][tk] for adj in ("raw", "split", "dividend", "all")))
                if bars_from is not None:
                    bot.cache.store_bars(k, feed.regular_session(bars[tk]))
        return errors

    def _fund_bars(self, bot, T, now, bars_from) -> list[str]:
        from ..stockbot import feed
        cap = pd.Timestamp(now) - feed.FEED_DELAY
        b, failed = feed.multi_bars(list(feed.FUNDS), None, "15Min", cal.session_open(bars_from), cal.session_close(T),
                                    get=self.get, not_after=cap)
        errors = []
        for f in feed.FUNDS:
            if f in failed:
                errors.append(f"{f}: a multi-symbol request failed after retries")
            else:
                bot.cache.store_bars(f, feed.regular_session(b[f]))
        return errors

    def _signal_funds(self, bot, T, now) -> list[str]:
        """USO and UUP: daily rows raw, split- and all-adjusted from 2016-01-04 to T in one go, rewritten whole."""
        from ..stockbot import feed
        got, bad = {}, set()
        for adj in ("raw", "split", "all"):
            got[adj], failed = feed.daily_rows_many(list(ALPACA_FUNDS), None, FUND_FROM, T, adj, get=self.get, now=now)
            bad |= set(failed)
        errors = []
        for sym in ALPACA_FUNDS:
            if sym in bad:
                errors.append(f"{sym}: a daily-bars request failed after retries")
                continue
            if not len(got["raw"][sym]):
                errors.append(f"{sym}: no daily rows came back; the stored file was kept")
                continue
            raw = got["raw"][sym][["t", "o", "h", "l", "c", "v"]]
            out = raw.merge(got["split"][sym][["t", "c", "v"]].rename(columns={"c": "c_split", "v": "v_split"}),
                            on="t", how="left") \
                     .merge(got["all"][sym][["t", "c", "v"]].rename(columns={"c": "c_all", "v": "v_all"}), on="t",
                            how="left")
            path = funds_path(bot.root, sym)
            path.parent.mkdir(parents=True, exist_ok=True)
            scratch = path.with_name(path.name + ".tmp")
            out.to_csv(scratch, index=False, compression={"method": "gzip", "mtime": 0})
            os.replace(scratch, path)
        return errors

    def _backfill(self, bot, now) -> list[str]:
        """B032: the years of 15-minute history a returning stock needs that neither the research cache nor the bot's
        cache holds, one request a key and year, stored in the bot's cache (never the research download)."""
        from ..stockbot import feed
        cap = pd.Timestamp(now) - feed.FEED_DELAY
        try:
            plan = feed.missing_history(feed.load_live_top(bot.top200_live))
        except Exception as exc:  # noqa: BLE001
            return [f"history backfill: {type(exc).__name__}: {_short(exc)}"]
        errors = []
        for r in plan.itertuples():
            for year in r.years:
                if _has_year(bot.cache.bars_path(r.key, int(year)), int(year)):
                    continue
                first = cal.sessions(f"{year}-01-01", f"{year}-12-31")
                if not len(first):
                    continue
                got, failed = feed.multi_bars([r.ticker], r.asof, "15Min", cal.session_open(first[0]),
                                              cal.session_close(first[-1]), get=self.get, not_after=cap)
                if failed:
                    errors.append(f"history backfill {r.key} {year}: the request failed")
                    continue
                bot.cache.store_bars(r.key, feed.regular_session(got[r.ticker]))
        return errors

    def refresh(self, bot, t, now, first: bool = False) -> dict:
        """Store everything through t (7.3). On a month-end (and at the first run) the members' raw rows, the ranking of
        the next month(s), the newcomers and the B032 backfill. Returns {"errors", "member_errors", "requests"}."""
        from ..data import stocks
        from ..stockbot import feed, universe
        T = pd.Timestamp(t).normalize()
        nxt = clock_next(T)
        start = self.requests
        wanted = set(bot.wanted_keys(T))
        lacking = [s for s in bot.cache.missing_history(T)]
        first_live = pd.Timestamp(cal.next_session(feed.RESEARCH_END))          # after the research files
        bars_from = max(pd.Timestamp(lacking[0]) if lacking else T, first_live)
        # a listed stock whose bars start later (it joined before B053 was repaired) gets the sessions before them too
        late = {k for k in wanted if bars_from > first_live
                and not _has_day(bot.cache.bars_path(k, first_live.year), first_live)}
        errors = self._store(bot, T, wanted - late, now, bars_from=bars_from)
        errors += self._store(bot, T, late, now, bars_from=first_live)
        errors += self._fund_bars(bot, T, now, bars_from)
        errors += self._signal_funds(bot, T, now)
        member_errors: list = []
        list_error = None
        if first or nxt.to_period("M") != T.to_period("M"):
            members = set(stocks.members_on(T))
            member_errors = self._store(bot, T, members - wanted, now, adjustments=("raw",))
            if errors or member_errors:
                list_error = (errors + member_errors)[0]
            else:
                for month in months_to_rank(T, first):
                    universe.ensure_month(month, bot.cache, bot.top200_live)
                bot.reset_top()
                newcomers = bot.universe_keys(nxt) - wanted
                # every session after the research files, not the month-end alone (7.3): a quiet day without its
                # 15-minute bars counts as a day without a price (B053)
                errors += self._store(bot, T, newcomers, now, bars_from=first_live)
                wanted |= newcomers
                errors += self._backfill(bot, now)
        for s in [*lacking, f"{T:%Y-%m-%d}"]:
            bot.cache.note_session(s, sorted(wanted), list(feed.FUNDS), complete=not errors)
        return {"errors": errors, "member_errors": member_errors[:5], "list_error": list_error,
                "requests": self.requests - start}

    # ---------------------------------------------------------------- what the run reads
    def complete(self, bot, s) -> tuple[bool, str | None]:
        from ..stockbot import feed
        day = pd.Timestamp(s).normalize()
        if day <= feed.RESEARCH_END:
            return True, None
        entry = bot.cache.manifest()["sessions"].get(f"{day:%Y-%m-%d}")
        if entry and entry.get("complete"):
            return True, None
        return False, (bot.last_refresh_error or "the bot's cache does not hold the session complete")

    def irx(self, bot, s) -> dict:
        from ..data import store
        entry = store.manifest().get("^IRX") or {}
        retrieved = entry.get("retrieved_at")
        when = pd.Timestamp(retrieved).tz_convert("America/New_York") if retrieved else None
        try:
            last = pd.Timestamp(read_stored_fund("^IRX").index[-1])
        except Exception:  # noqa: BLE001
            last = None
        return {"retrieved": when, "last": last}

    def source(self, bot, t):
        from ..stockbot import feed
        return stack_source(bot.cache, t, feed.load_live_top(bot.top200_live))

    def fund_frames(self, bot, t) -> dict:
        return signal_fund_frames(bot.root, t)

    def live_data(self, bot, t, history_from) -> LSData:
        T = pd.Timestamp(t).normalize()
        nxt = clock_next(T)
        return assemble(nxt, history_from, self.source(bot, T), self.fund_frames(bot, T))

    def raw_volume(self, sym, first, last, cache=None) -> pd.Series:
        """Alpaca's raw count of a fund's regular-session volume by session: the bot's own 15-minute bars after the
        research caches end, the research one-minute files before (both without the 16:00 closing print)."""
        from ..data import minute
        from ..stockbot import feed
        out = {}
        a, b = pd.Timestamp(first), pd.Timestamp(last)
        for year in range(a.year, b.year + 1):
            parts = []
            if cache is not None:
                p = cache.bars_path(sym, year)
                if p.exists():
                    parts.append(pd.read_csv(p))
            p = minute.MINUTE_DIR / sym / f"{year}.csv.gz"
            if p.exists():
                df = pd.read_csv(p)
                ts = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert("America/New_York")
                df = df[(ts.dt.tz_localize(None).dt.normalize() <= feed.RESEARCH_END).to_numpy()]
                parts.append(df)
            for df in parts:
                if df.empty:
                    continue
                df = feed.regular_session(df)
                ts = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert("America/New_York")
                day = ts.dt.tz_localize(None).dt.normalize()
                for d, v in pd.to_numeric(df["v"], errors="coerce").groupby(day.to_numpy()).sum().items():
                    out.setdefault(pd.Timestamp(d), float(v))
        s = pd.Series(out, dtype=float).sort_index()
        return s[(s.index >= a) & (s.index <= b)]

    def share_basis(self, bot, t, live) -> dict:
        stored = {sym: read_stored_fund(sym) for sym in SECTOR_FUNDS}
        stored = {k: v[v.index <= pd.Timestamp(t)] for k, v in stored.items()}
        return share_basis_check(stored, lambda sym, a, b: self.raw_volume(sym, a, b, bot.cache), t)

    def vendor_frames(self, bot, t):
        alpaca = {sym: read_alpaca_fund(bot.root, sym) for sym in ALPACA_FUNDS}
        yahoo = {}
        for sym in ALPACA_FUNDS:
            try:
                yahoo[sym] = read_stored_fund(sym)
            except DataError:
                yahoo[sym] = None
        return alpaca, yahoo


class StoredProvider(AlpacaProvider):
    """A run from stored data only (`qlab stackbot run --dry-run --no-download`): the research caches, the bot's copied
    cache and, for all 15 signal funds, the lab's stored files (the research build's own inputs). It never downloads.
    own_funds: USO and UUP from the bot's own Alpaca files (var/stackbot/funds) instead, as the live runs read them (a
    dry run on a copy that has them, and a rebuild of the books after a lost ledger; docs/STACK-BOT.md)."""
    replay = True

    def __init__(self, own_funds: bool = False):
        super().__init__(get=self._never)
        self.own_funds = bool(own_funds)

    @staticmethod
    def _never(*args, **kwargs):
        raise DataError("the stored replay never downloads")

    def refresh(self, bot, t, now, first: bool = False) -> dict:
        return {"errors": [], "requests": 0, "source": "stored data: nothing downloaded"}

    def complete(self, bot, s) -> tuple[bool, str | None]:
        from ..stockbot import feed
        if pd.Timestamp(s) <= feed.RESEARCH_END:
            return True, None
        return super().complete(bot, s)

    def fund_frames(self, bot, t) -> dict:
        return signal_fund_frames(bot.root, t, stored_only=not self.own_funds)

    def vendor_frames(self, bot, t):
        return None


def clock_next(T) -> pd.Timestamp:
    return pd.Timestamp(cal.next_session(pd.Timestamp(T).normalize())).normalize()


def months_to_rank(T, first: bool) -> list[str]:
    """The months the run of T ranks: on a month-end, t+1's month; at the first run, every month from top200.csv's
    last month plus one through t+1's month, oldest first (7.3)."""
    from ..data import stocks
    nxt = clock_next(T).to_period("M")
    if not first:
        return [str(nxt)]
    last = pd.Period(str(stocks.top200()["month"].max()), freq="M")
    out, m = [], last + 1
    while m <= nxt:
        out.append(str(m))
        m += 1
    return out
