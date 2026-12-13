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
    funds        {symbol: {"adj_close": D, "volume": D}} for SPY, IEF, HYG, GLD, USO, UUP and the nine sector funds
    rf           D: ^IRX / 100, forward-filled, floored at 0
    month_ranks  {"YYYY-MM": {key: rank}}: every month of top200.csv up to the last session's month, and the next
                 month's list when the last session is its month's last session (that list is known at its close)
    meta         a plain dict of facts about the build (optional; tests may leave it out)

build_ls_data() builds it from qlab.stocks.panel.build_stock_panel (read-only use), the stored fund files
data/cache/daily/<SYMBOL>.csv.gz and data/reference/sp500/top200.csv, and reads nothing dated after `end` except that
next month's list. It runs the card's B001 volume check (R1) on the sector funds and stops (VolumeScaleError) if the
stored volume is not on one share basis across a split; the check's report is kept in meta["b001"].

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
B001_WEEKS = 26                         # the 26-week volume average N2 reads (card R1, bank B001)
B001_MIN_SESSIONS = 20                  # a side of the check with fewer sessions cannot be judged


class VolumeScaleError(ValueError):
    """A sector fund's stored volume is not on one share basis across a split (card R1, bank B001): the build stops
    and a data fix is needed. No rule changes."""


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
def b001_volume_check(frames: dict, first, until, raw_volume: dict | None = None, weeks: int = B001_WEEKS) -> dict:
    """Card R1's volume check (bank B001): is each sector fund's stored volume on one share basis across every split in
    its `split` column? Only splits inside the data, first < split day <= until, matter; nothing after `until` is read.

    The card's test (it decides): the 26-week volume average must not jump by about the split ratio there. With the
    split on day e (ratio r) and its week starting on Monday ws, the stored volume's mean over the sessions of the 26
    calendar weeks before (ws - 26 weeks <= day < e) and over the 26 weeks from the split (e <= day < ws + 26 weeks)
    give the jump J = after / before. A jump nearer r or 1/r than 1 on the log scale (|ln J| > |ln r| / 2), as in
    stack1.xa09_scale_check, fails; so does a side with fewer than B001_MIN_SESSIONS sessions.

    `raw_volume` ({symbol: pd.Series of shares by session}, e.g. the panel's one-minute bars added up, Alpaca's raw
    count) adds a diagnostic that does not decide: the same comparison for stored / raw volume, which removes the change
    in trading itself. A step there by about r says the stored volume changed share basis at the split.

    Returns {"ok", "until", "splits": [one row per split], "funds_checked"}."""
    first, until = pd.Timestamp(first), pd.Timestamp(until)
    rows = []
    checked = []
    for sym in SECTOR_FUNDS:
        if sym not in frames:
            continue
        checked.append(sym)
        f = frames[sym]
        f = f.loc[f.index <= until]
        split = pd.to_numeric(f.get("split", pd.Series(0.0, index=f.index)), errors="coerce").fillna(0.0)
        vol = pd.to_numeric(f["volume"], errors="coerce")
        events = split[(split != 0) & (split != 1) & (split.index > first)]
        raw = None if raw_volume is None or sym not in raw_volume else raw_volume[sym]
        for day, ratio in events.items():
            day = pd.Timestamp(day)
            ws = day - pd.Timedelta(days=day.weekday())
            b_lo, a_hi = ws - pd.Timedelta(weeks=weeks), ws + pd.Timedelta(weeks=weeks)
            before = vol[(vol.index >= b_lo) & (vol.index < day)].dropna()
            after = vol[(vol.index >= day) & (vol.index < a_hi)].dropna()
            row = {"symbol": sym, "split": str(day.date()), "ratio": float(ratio),
                   "before": _span(before), "after": _span(after), "limit_ln": abs(math.log(float(ratio))) / 2.0}
            if len(before) < B001_MIN_SESSIONS or len(after) < B001_MIN_SESSIONS:
                row.update({"ok": False,
                            "note": f"fewer than {B001_MIN_SESSIONS} sessions on a side: cannot be judged"})
                rows.append(row)
                continue
            jump = float(after.mean()) / float(before.mean())
            row.update({"mean_before": float(before.mean()), "mean_after": float(after.mean()), "jump": jump,
                        "ln_jump": math.log(jump) if jump > 0 else float("nan")})
            row["ok"] = bool(jump > 0 and abs(math.log(jump)) <= row["limit_ln"])
            if raw is not None:
                row["raw_count"] = _raw_diagnostic(vol, raw, b_lo, day, a_hi, row["limit_ln"])
            rows.append(row)
    return {"ok": all(r["ok"] for r in rows), "until": str(until.date()), "funds_checked": checked, "splits": rows,
            "test": "card R1: the 26-week stored volume average must not jump by about the split ratio (|ln jump| <= "
                    "|ln ratio| / 2); raw_count (stored / raw volume, the same windows) is a diagnostic"}


def _span(s: pd.Series) -> list:
    return [str(s.index[0].date()), str(s.index[-1].date()), int(len(s))] if len(s) else [None, None, 0]


def _raw_diagnostic(stored: pd.Series, raw: pd.Series, lo, day, hi, limit: float) -> dict:
    both = pd.concat({"stored": stored, "raw": pd.Series(raw, dtype=float)}, axis=1).dropna()
    both = both[(both["stored"] > 0) & (both["raw"] > 0)]
    b = both[(both.index >= lo) & (both.index < day)]
    a = both[(both.index >= day) & (both.index < hi)]
    out = {"sessions_before": int(len(b)), "sessions_after": int(len(a))}
    if len(b) < B001_MIN_SESSIONS or len(a) < B001_MIN_SESSIONS:
        out["consistent"] = None
        return out
    qb = float(b["stored"].sum() / b["raw"].sum())
    qa = float(a["stored"].sum() / a["raw"].sum())
    step = qa / qb
    out.update({"stored_over_raw_before": qb, "stored_over_raw_after": qa, "step": step,
                "consistent": bool(abs(math.log(step)) <= limit)})
    return out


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

    Runs b001_volume_check on the nine sector funds (with the panel's one-minute fund volumes as the raw-count
    diagnostic) and raises VolumeScaleError if it fails: the card says the build stops and reports a data fix.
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
    extra = {"source": source} if source is not None else {}
    panel = panel_mod.build_stock_panel(HISTORY_FROM, end_ts, bar_minutes=30, history_from=HISTORY_FROM,
                                        verbose=verbose, **extra)
    sessions = pd.DatetimeIndex(panel.days)
    if len(sessions) == 0 or sessions[-1] > end_ts:
        raise ValueError(f"the stock panel runs past {end}")
    D, K = len(sessions), len(panel.keys)

    if funds is not None:
        missing = [sym for sym in FUNDS if sym not in funds]
        if missing:
            raise ValueError(f"build_ls_data: the fund frames given lack {missing}")
    frames = {}
    fund_series = {}
    for sym in FUNDS:
        if funds is None:
            frame = store.load(sym)
        else:
            frame = pd.DataFrame(funds[sym]).copy()
            frame.index = pd.DatetimeIndex(frame.index).tz_localize(None).normalize()
            lack = [c for c in FUND_FIELDS if c not in frame.columns]
            if lack:
                raise ValueError(f"build_ls_data: the fund frame of {sym} has no {lack}")
        frame = frame.loc[frame.index <= end_ts]
        frames[sym] = frame
        f = frame.reindex(sessions)
        fund_series[sym] = {"adj_close": f["adj_close"].to_numpy(dtype=float).copy(),
                            "volume": f["volume"].to_numpy(dtype=float).copy()}

    raw = {}
    for sym in SECTOR_FUNDS:
        if sym in panel.ref:
            raw[sym] = pd.Series(panel.ref[sym].v.sum(axis=1), index=sessions).where(lambda s: s > 0)
    report = b001_volume_check({s: frames[s] for s in SECTOR_FUNDS}, sessions[0], sessions[-1], raw_volume=raw)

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
    if volume_check and not report["ok"]:
        raise VolumeScaleError(_b001_message(report))
    return data


def _b001_message(report: dict) -> str:
    bad = [r for r in report["splits"] if not r["ok"]]
    parts = []
    for r in bad:
        text = (f"{r['symbol']} {r['split']} (ratio {r['ratio']:g}): the 26-week average of the stored volume "
                f"jumps by {r.get('jump', float('nan')):.3f}, nearer the ratio than 1 (limit |ln| {r['limit_ln']:.3f})")
        rc = r.get("raw_count") or {}
        if rc.get("step") is not None:
            text += (f"; stored / raw volume is {rc['stored_over_raw_before']:.3f} before and "
                     f"{rc['stored_over_raw_after']:.3f} after (step {rc['step']:.3f})")
        parts.append(text)
    return ("card H043 R1 (bank B001): a sector fund's stored volume is not shown to be on one share basis across a "
            "split, so the build stops and a data fix is needed (no rule changes): " + "; ".join(parts) + ".")
