"""The data panel of card H043 (Stack 2, long-short stocks): LSData and build_ls_data. PAPER research only.

Written to research/hypotheses/H043-long-short-stock-stack.md (rule R1 and R10) and the build contract
(research/drafts/stack-2/BUILD-CONTRACT.md, section 1). One plain dataclass carries everything the stack's signals read
(the daily stock fields of the stock panel, the fund series as data-only columns, and the T-bill rate), so that G0's
scramble test reaches every input. Nothing here computes a return of any rule.

    sessions     D XNYS sessions (from 2016-01-04 for research)
    keys         K keys of qlab.data.stocks.spells() that are ever in the universe in the data
    O H L C V    D x K official open, high, low, official close (raw prices) and shares; NaN without a daily bar
    night, day   D x K the stock panel's segment returns (night: total return from the close of t-1; NaN if none)
    split, dividend, spin_value   D x K corporate actions on their dates (1, 0, 0 otherwise)
    has_bar      D x K bool: a daily bar exists (conventions 1.5 and 1.6: no-volume and outage days have none)
    U            D x K bool universe (card R2: the month's top 200 and a running spell)
    rank         D x K float: rank on the session's month list, NaN if not listed
    sector       D x K int: 0..8 for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY; -1 none
    funds        {symbol: {"adj_close": D, "volume": D}} for SPY, IEF, HYG, GLD, USO, UUP and the nine sector funds;
                 the volume as the B001 check leaves it (XLF's before 2016-09-19 divided by 1.231)
    rf           D: ^IRX / 100, forward-filled, floored at 0
    month_ranks  {"YYYY-MM": {key: rank}}: every month of top200.csv up to the last session's month, and the next
                 month's list when the last session is its month's last session (that list is known at its close)
    meta         a plain dict of facts about the build (optional; tests may leave it out)

build_ls_data() builds it from qlab.stocks.panel.build_stock_panel (read-only use), the stored fund files
data/cache/daily/<SYMBOL>.csv.gz and data/reference/sp500/top200.csv, and reads nothing dated after `end` except that
next month's list. Before the panel it runs the volume check of card R1 (bank B001, as the lead resolved it on
2026-12-12): one dated correction (XLF's volume before 2016-09-19, xlf_2016_09_19), then a comparison of the stored
volume with Alpaca's raw one-minute count at every split before 2022 of a fund whose volume a rule reads. It stops
(VolumeScaleError) if a split still fails; the report is kept in meta["b001"]. The stored files are never changed.

LSData arrays must not be changed in place after a stack method has read them: the stack caches what it derives from
them on the object. Change a copy (copy() or truncate()) before handing it over.

Live use (the shadow bot's contract additions A1 and A2): build_ls_data(end, source=..., funds=...) reads a caller's
stored live bars (a qlab.stocks.panel.PanelSource) and fund frames instead of the research caches; and an LSData may end
with one trailing blank session (blank_session_after), the next session after the last real close, with no bar and
NaN prices, whose universe, ranks and sector are known in advance. A decision made at the last real close then trades
at that blank session.
"""
from __future__ import annotations

import copy as _copy
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HISTORY_FROM = "2016-01-04"            # the first stored stock session (card R2)
SECTOR_FUNDS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
N1_FUNDS = ("SPY", "IEF", "HYG", "GLD", "USO", "UUP")
FUNDS = N1_FUNDS + SECTOR_FUNDS         # every fund series the stack reads (data only, never held)
FUND_FIELDS = ("adj_close", "volume")
KEY_ARRAYS = ("O", "H", "L", "C", "V", "night", "day", "split", "dividend", "spin_value", "has_bar", "U", "rank",
              "sector")
VOLUME_READ = SECTOR_FUNDS              # the funds whose volume a rule reads (N2's volume shock); the check's funds
SPLIT_CHECK_BEFORE = "2022-01-01"       # the check covers the splits before 2022 (the research data)
SPLIT_CHECK_SESSIONS = 20               # the 20 sessions before a split and the 20 from it on
SPLIT_CHECK_LIMIT = math.log(1.15)      # the two median stored / raw ratios agree within 15%: |ln(before / after)|


class VolumeScaleError(ValueError):
    """A sector fund's stored volume is not shown to be on one share basis across a split before 2022, even after the
    correction (card H043 R1, bank B001): the build stops. No rule changes."""


# ====================================================================================================== the dataclass
@dataclass
class LSData:
    sessions: pd.DatetimeIndex
    keys: list
    O: np.ndarray
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    night: np.ndarray
    day: np.ndarray
    split: np.ndarray
    dividend: np.ndarray
    spin_value: np.ndarray
    has_bar: np.ndarray
    U: np.ndarray
    rank: np.ndarray
    sector: np.ndarray
    funds: dict
    rf: np.ndarray
    month_ranks: dict
    meta: dict = field(default_factory=dict)

    @property
    def D(self) -> int:
        return len(self.sessions)

    @property
    def K(self) -> int:
        return len(self.keys)

    def __repr__(self) -> str:
        span = f"{self.sessions[0].date()} .. {self.sessions[-1].date()}" if len(self.sessions) else "empty"
        return f"LSData({self.D} sessions x {self.K} keys, {span}, {len(self.funds)} funds)"

    def has_blank_last(self) -> bool:
        """True when the last session is a trailing blank session: no key has a bar and no open or close is known."""
        if self.D < 2:
            return False
        last = np.asarray(self.has_bar)[-1]
        return (not last.any()) and bool(np.isnan(np.asarray(self.O, dtype=float)[-1]).all()) \
            and bool(np.isnan(np.asarray(self.C, dtype=float)[-1]).all())

    def validate(self) -> None:
        """Shapes and kinds (ValueError on the first problem). The stack calls this before it derives anything."""
        D, K = self.D, self.K
        s = pd.DatetimeIndex(self.sessions)
        if s.tz is not None or not (s.is_monotonic_increasing and s.is_unique):
            raise ValueError("LSData.sessions must be increasing, unique and without a time zone")
        if len(set(map(str, self.keys))) != K:
            raise ValueError("LSData.keys must not repeat")
        for name in KEY_ARRAYS:
            arr = np.asarray(getattr(self, name))
            if arr.shape != (D, K):
                raise ValueError(f"LSData.{name} has shape {arr.shape}; expected ({D}, {K})")
        if np.asarray(self.rf).shape != (D,):
            raise ValueError(f"LSData.rf has shape {np.asarray(self.rf).shape}; expected ({D},)")
        for sym, f in self.funds.items():
            for name in FUND_FIELDS:
                if name not in f:
                    raise ValueError(f"LSData.funds[{sym!r}] has no {name!r}")
                if np.asarray(f[name]).shape != (D,):
                    raise ValueError(f"LSData.funds[{sym!r}][{name!r}] has shape {np.asarray(f[name]).shape}; "
                                     f"expected ({D},)")
        sp = np.asarray(self.split, dtype=float)
        if self.has_blank_last():
            sp = sp[:-1]                                  # a trailing blank session may leave its actions NaN
        if not (np.isfinite(sp) & (sp > 0)).all():
            raise ValueError("LSData.split must be finite and positive (1.0 on days without a split)")
        if not isinstance(self.month_ranks, dict):
            raise ValueError("LSData.month_ranks must be a dict of 'YYYY-MM' -> {key: rank}")

    def copy(self) -> "LSData":
        """A deep copy: changing it leaves this one untouched (and it carries none of this one's derived caches)."""
        return LSData(pd.DatetimeIndex(self.sessions).copy(), list(self.keys),
                      *(np.array(getattr(self, n), copy=True) for n in KEY_ARRAYS),
                      funds={s: {n: np.array(v, copy=True) for n, v in f.items()} for s, f in self.funds.items()},
                      rf=np.array(self.rf, copy=True), month_ranks=_copy.deepcopy(self.month_ranks),
                      meta=_copy.deepcopy(self.meta))

    def truncate(self, end_pos: int) -> "LSData":
        """The sessions up to and including index end_pos, as a new LSData (copies). The keys are kept, so arrays of the
        two line up; month_ranks keeps what build_ls_data would have read with that last session (its month and the
        months before, plus the next month when the last session ends its month)."""
        end_pos = int(end_pos)
        if not 0 <= end_pos < self.D:
            raise ValueError(f"end_pos {end_pos} is not a session index of this LSData (0 to {self.D - 1})")
        b = end_pos + 1
        last = pd.Timestamp(self.sessions[end_pos])
        months = _known_months(last)
        meta = _copy.deepcopy(self.meta)
        meta["end"] = str(last.date())
        meta["truncated_from"] = str(pd.Timestamp(self.sessions[-1]).date())
        return LSData(pd.DatetimeIndex(self.sessions[:b]).copy(), list(self.keys),
                      *(np.array(getattr(self, n)[:b], copy=True) for n in KEY_ARRAYS),
                      funds={s: {n: np.array(v[:b], copy=True) for n, v in f.items()} for s, f in self.funds.items()},
                      rf=np.array(self.rf[:b], copy=True),
                      month_ranks={m: dict(r) for m, r in self.month_ranks.items() if months(m)}, meta=meta)


def _known_months(last: pd.Timestamp):
    """A test for "YYYY-MM": True for the month of `last` and earlier months, and for the next month only when `last`
    is the last session of its month (that month's list is fixed from the 60 sessions before its first session)."""
    from .. import cal
    this = last.to_period("M")
    nxt = this + 1 if cal.next_session(last).to_period("M") != this else this
    limit = str(nxt)
    return lambda m: str(m) <= limit


def blank_session_after(data: LSData, U=None, rank=None, sector=None, month_ranks: dict | None = None) -> LSData:
    """A copy of `data` with one trailing blank session appended (contract addition A2): the next XNYS session after
    the last real close, no bar for any key (prices, volumes, segment returns, corporate actions, fund series and rf
    NaN). Its universe, ranks and sector are known in advance: give them (K arrays), or by default U and rank come from
    that session's month list in month_ranks (a key listed there is in the universe) and the sector from the last real
    session's row when the month does not change, -1 otherwise. month_ranks may add lists known in advance."""
    from .. import cal
    if data.has_blank_last():
        raise ValueError("this LSData already ends with a blank session")
    nxt = cal.next_session(pd.Timestamp(data.sessions[-1]))
    ranks = dict(data.month_ranks)
    ranks.update(month_ranks or {})
    listed = ranks.get(str(nxt.to_period("M")), {})
    keys = [str(k) for k in data.keys]
    if U is None:
        U = np.array([k in listed for k in keys], dtype=bool)
    if rank is None:
        rank = np.array([float(listed[k]) if k in listed else np.nan for k in keys])
    if sector is None:
        same = nxt.to_period("M") == pd.Timestamp(data.sessions[-1]).to_period("M")
        sector = np.asarray(data.sector)[-1] if same else np.full(data.K, -1)
    nan_row = lambda a: np.vstack([np.asarray(a, dtype=float), np.full((1, data.K), np.nan)])   # noqa: E731
    out = LSData(pd.DatetimeIndex(list(data.sessions) + [nxt]), list(data.keys),
                 *(nan_row(getattr(data, n)) for n in ("O", "H", "L", "C", "V", "night", "day", "split", "dividend",
                                                       "spin_value")),
                 has_bar=np.vstack([np.asarray(data.has_bar, dtype=bool), np.zeros((1, data.K), dtype=bool)]),
                 U=np.vstack([np.asarray(data.U, dtype=bool), np.asarray(U, dtype=bool)[None, :]]),
                 rank=np.vstack([np.asarray(data.rank, dtype=float), np.asarray(rank, dtype=float)[None, :]]),
                 sector=np.vstack([np.asarray(data.sector, dtype=np.int64),
                                   np.asarray(sector, dtype=np.int64)[None, :]]),
                 funds={s: {n: np.r_[np.asarray(v, dtype=float), np.nan] for n, v in f.items()}
                        for s, f in data.funds.items()},
                 rf=np.r_[np.asarray(data.rf, dtype=float), np.nan], month_ranks=ranks,
                 meta={**_copy.deepcopy(data.meta), "blank_session": str(nxt.date())})
    return out


# ====================================================================================================== the B001 check
def xlf_2016_09_19(frame: pd.DataFrame) -> pd.DataFrame | None:
    """Dated correction of 2026-12-12 (card H043 R1, bank B001; the lead's resolution): XLF's stored volume on the
    sessions before 2016-09-19 is divided by 1.231. The stored file is never changed; the build corrects its own copy.

    What happened: on 2016-09-19 XLF's holders received shares of the new real-estate fund XLRE, a distribution. No XLF
    share was split. Yahoo booked it as a 1.231 split in XLF's `split` column and, as for a split, multiplied every
    earlier XLF volume by 1.231, so the stored volume before that day counts 1.231 times too many shares.

    Evidence (builder A, 2026-12-12; Alpaca's raw one-minute volume of XLF, data/cache/minute/XLF, read-only):
    - stored / raw volume was 1.34 over the 26 weeks before the event and 1.05 over the 26 weeks after it (sums of the
      sessions; the raw count from the panel's 30-minute fund bars, which leave out the 16:00 closing print);
    - the medians over the 20 sessions on each side (b001_volume_check, the one-minute bars with the closing print) are
      1.220 before and 0.993 after, 0.206 apart on the log scale against a limit of ln 1.15 = 0.140; with this
      correction they are 0.991 and 0.993, 0.002 apart.
    The stored / raw ratio steps at the event by about 1.231, so it is the stored series that changes share basis.
    Only N2 reads fund volume; with and without this correction every decision of the card is the same (BUILD-A-NOTES).

    Applied only when the frame's `split` column books 1.231 on 2016-09-19, the booking that scaled the volume (the
    stored file does). Otherwise it returns None and the frame is used as it is."""
    event, ratio = pd.Timestamp("2016-09-19"), 1.231
    if "split" not in frame.columns or event not in frame.index:
        return None
    booked = pd.to_numeric(pd.Series([frame.loc[event, "split"]]), errors="coerce").iloc[0]
    if not (np.isfinite(booked) and abs(float(booked) - ratio) < 1e-9):
        return None
    return _divide_before(frame, event, ratio)


DATED_VOLUME_CORRECTIONS = {("XLF", "2016-09-19"): xlf_2016_09_19}


def _divide_before(frame: pd.DataFrame, event, ratio: float) -> pd.DataFrame:
    """A copy of `frame` whose `volume` on every row dated before `event` is divided by `ratio`."""
    out = frame.copy()
    vol = pd.to_numeric(out["volume"], errors="coerce").astype(float)
    early = out.index < pd.Timestamp(event)
    vol[early] = vol[early] / float(ratio)
    out["volume"] = vol
    return out


def minute_daily_volume(symbol: str, start, end) -> pd.Series:
    """Alpaca's raw daily volume of `symbol` from `start` to `end` (dates, inclusive): the sum of the held one-minute
    bars of each session (qlab.data.minute.load: raw shares, the regular session with the 16:00 bar that carries the
    closing print), indexed by the session's date. Empty when no bars are held."""
    from ..data import minute
    try:
        bars = minute.load(symbol, str(pd.Timestamp(start).date()), str(pd.Timestamp(end).date()))
    except FileNotFoundError:
        return pd.Series(dtype=float)
    if bars.empty:
        return pd.Series(dtype=float)
    day = bars.index.tz_localize(None).normalize()
    return pd.to_numeric(bars["v"], errors="coerce").groupby(day).sum(min_count=1).astype(float)


def _split_events(frame: pd.DataFrame, first, until) -> list:
    """(day, ratio) of the splits in the frame's `split` column inside the data: first < day <= until."""
    if "split" not in frame.columns:
        return []
    split = pd.to_numeric(frame["split"], errors="coerce").fillna(0.0)
    split = split[(split != 0) & (split != 1) & (split.index > first) & (split.index <= until)]
    return [(pd.Timestamp(d), float(r)) for d, r in split.items()]


def _windows(day: pd.Timestamp):
    """The SPLIT_CHECK_SESSIONS XNYS sessions before `day` and the SPLIT_CHECK_SESSIONS from `day` on."""
    from .. import cal
    n = SPLIT_CHECK_SESSIONS
    before = cal.sessions(day - pd.Timedelta(days=3 * n), day - pd.Timedelta(days=1))[-n:]
    after = cal.sessions(day, day + pd.Timedelta(days=3 * n))[:n]
    return pd.DatetimeIndex(before), pd.DatetimeIndex(after)


def _measure(volume: pd.Series, raw: pd.Series, before: pd.DatetimeIndex, after: pd.DatetimeIndex) -> dict:
    """The median stored / raw ratio on each side and the test. Every session of both sides needs a positive stored
    volume and a positive raw count; otherwise the split cannot be judged and the test fails."""
    stored = pd.to_numeric(volume, errors="coerce").astype(float)
    sides = {}
    for name, days in (("before", before), ("after", after)):
        s, r = stored.reindex(days), pd.Series(raw, dtype=float).reindex(days)
        good = np.isfinite(s) & np.isfinite(r) & (s > 0) & (r > 0)
        if len(days) < SPLIT_CHECK_SESSIONS or not good.all():
            return {"before": None, "after": None, "ln": None, "ok": False,
                    "note": f"{int((~good).sum()) + SPLIT_CHECK_SESSIONS - len(days)} of the {SPLIT_CHECK_SESSIONS} "
                            f"sessions {name} the split have no stored volume or no raw count: cannot be judged"}
        sides[name] = float((s / r).median())
    ln = abs(math.log(sides["before"] / sides["after"]))
    return {"before": sides["before"], "after": sides["after"], "ln": ln, "ok": bool(ln <= SPLIT_CHECK_LIMIT + 1e-12)}


def b001_volume_check(frames: dict, first, until, raw_volume=None) -> tuple[dict, dict]:
    """Card R1's volume check (bank B001), in the form the lead set on 2026-12-12 in place of the card's 26-week test:
    is each fund's stored volume on one share basis across every split in its `split` column?

    Splits inside the data count (first < split day <= until; nothing after `until` is read):
    - a fund whose volume no rule reads (SPY, IEF, HYG, GLD, USO, UUP) is not checked: its splits are listed as not
      read;
    - a split from SPLIT_CHECK_BEFORE (2022) on is listed and not checked (the check covers the research data);
    - every other split of a fund in VOLUME_READ (the nine sector funds, for N2) is checked.

    The check of a split on day e (recorded ratio r):
    1. Every dated correction in DATED_VOLUME_CORRECTIONS for a split inside the data is applied first (it may decline;
       see xlf_2016_09_19).
    2. On the 20 sessions before e and the 20 sessions from e on, the stored daily volume is divided by Alpaca's raw
       daily volume (raw_volume; by default minute_daily_volume, the sum of the held one-minute bars). It passes if the
       median ratio before and the median ratio after agree within 15%: |ln(before / after)| <= ln 1.15.
    3. If it fails, the stored volume before e is divided by r and step 2 is run again. If that passes, the corrected
       volume is used; if not, the check fails and build_ls_data stops. A dated correction of the split takes the
       place of this step (XLF's is that same division), so a split that fails after one is not divided again.
    Both ratios are reported for every checked split: as stored, as checked (after any correction) and, when tried,
    after step 3. A split that cannot be judged (a session of either side without a stored volume or a raw count, or
    fewer than 20 sessions from e up to `until`) fails.

    The comparison takes the raw count as being on one share basis across e. That holds when the event changed no share
    count, as at XLF 2016-09-19. At a real split it does not: Alpaca's raw count changes basis by the ratio (the stored
    volume, adjusted for splits, keeps one basis), and step 3 would then undo a right adjustment. No fund the check
    reads has a real split before 2022; the five 2-for-1 splits of 2025-12-05 are after it.

    `raw_volume`: None (the held one-minute bars), {symbol: pd.Series of shares by session} or a function
    (symbol, start, end) -> that Series. Returns (report, frames): frames are the given frames with the corrections
    applied (new objects where corrected; the given ones are never changed)."""
    first, until = pd.Timestamp(first), pd.Timestamp(until)
    limit_day = pd.Timestamp(SPLIT_CHECK_BEFORE)
    if raw_volume is None:
        raw_of = minute_daily_volume
    elif callable(raw_volume):
        raw_of = raw_volume
    else:
        raw_of = lambda sym, a, b: raw_volume.get(sym, pd.Series(dtype=float))     # noqa: E731
    events = {sym: _split_events(frame, first, until) for sym, frame in frames.items()}
    out = dict(frames)
    dated = {}
    for sym, found in events.items():
        for day, _ in found:
            fix = DATED_VOLUME_CORRECTIONS.get((sym, str(day.date())))
            fixed = fix(out[sym]) if fix is not None else None
            if fixed is not None:
                out[sym] = fixed
                dated[(sym, str(day.date()))] = fix.__name__
    checked, not_read, later = [], [], []
    for sym, found in events.items():
        for day, ratio in found:
            item = {"symbol": sym, "event": str(day.date()), "ratio": ratio}
            if sym not in VOLUME_READ:
                not_read.append(item)
                continue
            if day >= limit_day:
                later.append(item)
                continue
            before, after = _windows(day)
            name = dated.get((sym, item["event"]))
            row = dict(item, sessions_before=_span(before), sessions_after=_span(after), dated_correction=name,
                       step3=False, rechecked=None)
            if len(after) < SPLIT_CHECK_SESSIONS or after[-1] > until:
                note = (f"fewer than {SPLIT_CHECK_SESSIONS} sessions from the split up to {until.date()}: "
                        "cannot be judged")
                row["as_stored"] = row["checked"] = {"before": None, "after": None, "ln": None, "ok": False,
                                                     "note": note}
                row["ok"], row["how"] = False, None
                checked.append(row)
                continue
            raw = raw_of(sym, before[0], after[-1])
            row["as_stored"] = _measure(frames[sym]["volume"], raw, before, after)
            row["checked"] = _measure(out[sym]["volume"], raw, before, after)
            how = ("dated correction" if name else "as stored") if row["checked"]["ok"] else None
            if not row["checked"]["ok"] and row["checked"]["before"] is not None and name is None:
                trial = _divide_before(out[sym], day, ratio)
                row["step3"] = True
                row["rechecked"] = _measure(trial["volume"], raw, before, after)
                if row["rechecked"]["ok"]:
                    out[sym], how = trial, "earlier volume divided by the ratio"
            row["ok"], row["how"] = how is not None, how
            checked.append(row)
    report = {"ok": all(r["ok"] for r in checked), "until": str(until.date()), "funds_read": list(VOLUME_READ),
              "checked": checked, "not_read": not_read, "from_2022": later,
              "dated_corrections": [f"{k[0]} {k[1]}: {v}" for k, v in dated.items()],
              "test": "the lead's form of card R1 (2026-12-12): at each split before 2022 of a fund whose volume a "
                      "rule reads, the median stored / raw volume (raw: Alpaca's one-minute bars added up) of the "
                      "20 sessions before and of the 20 from the split on agree within 15% (|ln| <= ln 1.15); on a "
                      "failure the earlier stored volume is divided by the ratio and checked again"}
    return report, out


def _span(days: pd.DatetimeIndex) -> list:
    return [str(days[0].date()), str(days[-1].date()), int(len(days))] if len(days) else [None, None, 0]


# ====================================================================================================== building
def month_ranks_table(top: pd.DataFrame, last_session) -> dict:
    """{"YYYY-MM": {key: rank}} for the months of top200.csv known at the close of `last_session`."""
    known = _known_months(pd.Timestamp(last_session))
    out: dict = {}
    for month, group in top.groupby("month"):
        if known(month):
            out[str(month)] = {str(k): int(r) for k, r in zip(group["key"], group["rank"])}
    return out


def build_ls_data(end: str = "2021-12-31", *, volume_check: bool = True, verbose: bool = False, source=None,
                  funds: dict | None = None) -> LSData:
    """The card's one data panel (R10) from HISTORY_FROM to `end`: the stock panel's daily fields (built by
    qlab.stocks.panel.build_stock_panel from the research caches, conventions 1.6), the fund series and rf.

    First, before the panel, runs b001_volume_check on the fund frames: the dated correction of XLF's volume before
    2016-09-19, then the comparison with Alpaca's raw one-minute count at every split before 2022 of a sector fund.
    The fund series carry the corrected volume. If a split still fails, it raises VolumeScaleError: the build stops.
    volume_check=False builds anyway for diagnostics of positions and data (never for a counted run); meta records it.

    `source` (contract addition A1): a qlab.stocks.panel.PanelSource passed through to build_stock_panel (the stock
    bot's mechanism for its own stored live bars); the month lists then come from source.top200() too, so that
    month_ranks agrees with the panel's universe. `funds`: {symbol: DataFrame with adj_close and volume (and split if
    known)} used instead of reading data/cache/daily; every fund of FUNDS must be there. Both None: the research caches,
    exactly as before."""
    from .. import cal
    from ..data import stocks as stockdata
    from ..data import store
    from . import panel as panel_mod

    end_ts = pd.Timestamp(end)
    if end_ts < pd.Timestamp(HISTORY_FROM):
        raise ValueError(f"end {end} is before the first stored session {HISTORY_FROM}")
    if funds is not None:
        missing = [sym for sym in FUNDS if sym not in funds]
        if missing:
            raise ValueError(f"build_ls_data: the fund frames given lack {missing}")
    frames = {}
    for sym in FUNDS:
        if funds is None:
            frame = store.load(sym)
        else:
            frame = pd.DataFrame(funds[sym]).copy()
            frame.index = pd.DatetimeIndex(frame.index).tz_localize(None).normalize()
            lack = [c for c in FUND_FIELDS if c not in frame.columns]
            if lack:
                raise ValueError(f"build_ls_data: the fund frame of {sym} has no {lack}")
        frames[sym] = frame.loc[frame.index <= end_ts]
    report, frames = b001_volume_check(frames, HISTORY_FROM, end_ts)
    if volume_check and not report["ok"]:
        raise VolumeScaleError(_b001_message(report))

    extra = {"source": source} if source is not None else {}
    panel = panel_mod.build_stock_panel(HISTORY_FROM, end_ts, bar_minutes=30, history_from=HISTORY_FROM,
                                        verbose=verbose, **extra)
    sessions = pd.DatetimeIndex(panel.days)
    if len(sessions) == 0 or sessions[-1] > end_ts:
        raise ValueError(f"the stock panel runs past {end}")
    D = len(sessions)
    fund_series = {}
    for sym in FUNDS:
        f = frames[sym].reindex(sessions)
        fund_series[sym] = {"adj_close": f["adj_close"].to_numpy(dtype=float).copy(),
                            "volume": pd.to_numeric(f["volume"], errors="coerce").to_numpy(dtype=float).copy()}

    top = source.top200() if source is not None else stockdata.top200()
    month_ranks = month_ranks_table(top, sessions[-1])

    keep_meta = ("start", "history_from", "end", "conventions", "corrections_sha", "missing", "spin_offs_checked")
    meta = {"end": str(sessions[-1].date()), "history_from": HISTORY_FROM, "built_with": "build_ls_data",
            "panel": {k: panel.meta.get(k) for k in keep_meta},
            "panel_counts": {name: {"key_days": (panel.meta.get(name) or {}).get("key_days"),
                                    "universe_key_days": (panel.meta.get(name) or {}).get("universe_key_days")}
                             for name in ("no_volume_days", "bars_stopped_early", "outage_days")},
            "funds": {s: {"first": str(frames[s].index[0].date()), "rows_to_end": int(len(frames[s]))} for s in FUNDS},
            "b001": report, "volume_check": "passed" if report["ok"] else ("skipped" if not volume_check else "failed"),
            "source": type(source).__name__ if source is not None else "research caches",
            "fund_source": "frames given" if funds is not None else "data/cache/daily",
            "month_ranks": [min(month_ranks), max(month_ranks)] if month_ranks else []}
    data = LSData(sessions=sessions, keys=list(panel.keys),
                  O=panel.O.copy(), H=panel.H.copy(), L=panel.L.copy(), C=panel.C.copy(), V=panel.V.copy(),
                  night=panel.night.copy(), day=panel.day.copy(), split=panel.split.copy(),
                  dividend=panel.dividend.copy(), spin_value=panel.spin_value.copy(),
                  has_bar=np.asarray(panel.has_daily(), dtype=bool).copy(), U=(np.asarray(panel.U) == 1).copy(),
                  rank=np.asarray(panel.rank, dtype=float).copy(),
                  sector=np.asarray(panel.sector, dtype=np.int64).copy(),
                  funds=fund_series, rf=np.asarray(panel.aux["rf"], dtype=float).copy(), month_ranks=month_ranks,
                  meta=meta)
    del panel
    data.validate()
    if D and not cal.is_session(sessions[0]):
        raise ValueError("the first session is not an XNYS session")
    return data


def _fmt(x) -> str:
    return "none" if x is None else f"{x:.3f}"


def _b001_message(report: dict) -> str:
    parts = []
    for r in (r for r in report["checked"] if not r["ok"]):
        c = r["checked"]
        text = f"{r['symbol']} {r['event']} (ratio {r['ratio']:g})"
        if c["before"] is None:
            text += f": {c.get('note', 'cannot be judged')}"
        else:
            text += (f": median stored / raw volume {_fmt(c['before'])} in the {SPLIT_CHECK_SESSIONS} sessions before "
                     f"and {_fmt(c['after'])} from the split on (|ln| {_fmt(c['ln'])} > ln 1.15 = "
                     f"{SPLIT_CHECK_LIMIT:.3f})")
            if r["dated_correction"]:
                text += f", after the dated correction {r['dated_correction']}"
        rc = r.get("rechecked")
        if rc and rc["before"] is not None:
            text += (f"; with the earlier volume divided by {r['ratio']:g}: {_fmt(rc['before'])} and "
                     f"{_fmt(rc['after'])} (|ln| {_fmt(rc['ln'])})")
        parts.append(text)
    return ("card H043 R1 (bank B001): a sector fund's stored volume is not shown to be on one share basis across a "
            "split before 2022, even after the correction, so the build stops (no rule changes): " + "; ".join(parts)
            + ".")
