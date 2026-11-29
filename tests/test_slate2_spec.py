"""Slate 2 (drafts S01 to S09): tests written from the drafts alone, by an independent tester.

Written from research/drafts/slate-2/S01 to S09 and the slate's README (commit d97e553),
research/CONVENTIONS.md, research/CONVENTIONS-INTRADAY.md (version 1.5, which adds the
ex-dividend-or-split flag S09 needs), the engines' base classes and the existing tests (for how
panels are built). The classes under test were not read, so a mistake in them shows up here as a
disagreement. Every test names the draft lines it checks: "S04 l.101-104" means lines 101 to 104
of S04-pre-release-through-the-number.md as committed.

Each draft is pinned from several sides:
  - hand-built panels whose holdings are worked out in the comments;
  - the draft's rule written again as plain code (an "oracle"), compared with the class over the
    whole history or over messy random panels;
  - the stated property of each custom coin-flip twin;
  - the look-ahead test (every session, or every minute where the rule's weight changes).

Synthetic prices only: no test reads a price file. The daily calendar rules read the lab's own
calendar files (data/reference/fomc_dates.csv and macro_release_dates.csv), which hold dates and
no prices; one fixture swaps in a hand-written calendar for cases the real one does not contain.

night[s] runs from the close of s-1 to the open of s; day[s] from the open of s to its close.
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import leak as daily_leak
from qlab.backtest.engine import run_backtest
from qlab.data.panel import Panel
from qlab.intraday import leak as minute_leak
from qlab.intraday import rules as intraday_rules
from qlab.intraday import twins as minute_twins
from qlab.intraday.panel import MinutePanel
from qlab.strategies import incubator

from .synth import panel_from_prices
from .synth_minute import random_minute_panel

M = 390                                  # minute slots of a full session
Q = 1.0 / 64.0                           # one step of the hand-built zigzags: exact in binary
REFERENCE = Path(config.REFERENCE)       # the lab's calendar files (dates only), as at import
CAL = cal.sessions("1990-01-02", "2027-06-30")
EX = "ex_dividend_or_split_"             # CONVENTIONS-INTRADAY.md section 2 and change 1.5.1


# ================================================================================ helpers
def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def d(text: str) -> pd.Timestamp:
    return pd.Timestamp(text)


def daily(name: str, **params):
    """A daily rule, built the way the runner builds it (qlab.research.runner.make_strategy)."""
    return incubator.make(name, params)


def minute_rule(name: str, **params):
    return intraday_rules.make(name, params)


def flat(start: str, end: str, symbols=("SPY",)) -> Panel:
    """Flat prices on the exchange calendar, for rules that read only the calendar."""
    sess = cal.sessions(start, end)
    prices = {s: np.full(len(sess), 100.0) for s in symbols}
    return panel_from_prices(sess, prices, prices)


def ones_on(panel: Panel, dates) -> pd.Series:
    """1 on the listed sessions and 0 on the others; every listed date must be a session of the panel."""
    idx = pd.DatetimeIndex([pd.Timestamp(x) for x in dates])
    missing = idx.difference(panel.sessions)
    assert len(missing) == 0, f"not sessions of the panel: {list(missing.strftime('%Y-%m-%d'))}"
    out = pd.Series(0.0, index=panel.sessions)
    out.loc[idx] = 1.0
    return out


def held(w: pd.DataFrame, sym: str) -> list[str]:
    """Dates of the sessions whose weight in `sym` is not zero."""
    col = w[sym].to_numpy(dtype=float)
    return [str(x.date()) for x, v in zip(w.index, col) if v != 0.0]


def _diffs(got: pd.Series, want: pd.Series) -> list:
    g, w = got.to_numpy(dtype=float), want.to_numpy(dtype=float)
    bad = ~np.isclose(g, w, rtol=0.0, atol=1e-12)          # a NaN equals nothing
    return [(str(x.date()), float(a), float(b)) for x, a, b in zip(want.index[bad], g[bad], w[bad])][:8]


def check_daily(out, panel: Panel, sym: str, nights, days, label: str = "") -> None:
    """The rule's (night, day) weights in `sym` are 1 exactly on the listed sessions, 0 elsewhere."""
    wn, wd = out
    assert wn.index.equals(panel.sessions) and wd.index.equals(panel.sessions), label
    want_n = nights if isinstance(nights, pd.Series) else ones_on(panel, nights)
    want_d = days if isinstance(days, pd.Series) else ones_on(panel, days)
    bad_n, bad_d = _diffs(wn[sym], want_n), _diffs(wd[sym], want_d)
    assert not bad_n and not bad_d, f"{label}: nights differ (date, got, want) {bad_n}; days differ {bad_d}"


# ---------------------------------------------------------------------- the lab's calendars
def fomc_days() -> pd.DatetimeIndex:
    """S02 l.74-76, S03 l.73, S06 l.73: the rows of fomc_dates.csv with `scheduled` 1."""
    df = pd.read_csv(REFERENCE / "fomc_dates.csv", parse_dates=["date"])
    return pd.DatetimeIndex(df.loc[df["scheduled"] == 1, "date"]).normalize().sort_values()


def release_days(reports=("CPI", "EMPSIT")) -> pd.DatetimeIndex:
    """S04 l.87-90: the rows whose `report` is in `reports` and whose `scheduled` value is not 0 (an empty
    value is kept), as in qlab.strategies.incubator.load_macro_dates."""
    df = pd.read_csv(REFERENCE / "macro_release_dates.csv", parse_dates=["date"])
    keep = df["report"].isin(list(reports)) & (df["scheduled"].fillna(1) != 0)
    return pd.DatetimeIndex(df.loc[keep, "date"]).normalize().unique().sort_values()


def on_or_after(day) -> pd.Timestamp:
    """S04 l.95: N(D), the first session on or after the calendar date D."""
    return CAL[CAL.searchsorted(pd.Timestamp(day), side="left")]


def before(day) -> pd.Timestamp:
    """S04 l.93: P(D), the last session strictly before the calendar date D."""
    return CAL[CAL.searchsorted(pd.Timestamp(day), side="left") - 1]


def step(s, k: int) -> pd.Timestamp:
    """The session k sessions after s (before it for negative k), on the exchange calendar."""
    return CAL[CAL.get_loc(pd.Timestamp(s)) + k]


# ---------------------------------------------------------------------- daily look-ahead
def daily_lookahead(strategy, panel: Panel, positions=None, seed: int = 11) -> list[str]:
    """The lab's daily look-ahead rule (qlab/backtest/leak.py) tried at every listed session, not only at
    a dozen random ones: corrupting (scrambling, then blanking) everything from session `pos` on must not
    change any weight up to and including `pos`; and for a strict rule, also corrupting the closing data
    of pos-1 must not change night[pos]."""
    gen = rng(seed)
    wn0, wd0 = strategy.weights(panel)
    strict = not getattr(strategy, "near_close_proxy", False)
    problems: list[str] = []
    for pos in (range(1, len(panel.sessions)) if positions is None else positions):
        when = panel.sessions[pos].date()
        for blank in (False, True):
            how = "blank" if blank else "scramble"
            p1 = daily_leak._scramble(panel, pos, strict_night=False, rng=gen, blank=blank)
            wn1, wd1 = strategy.weights(p1)
            if not (daily_leak._same(wn0.iloc[:pos + 1], wn1.iloc[:pos + 1])
                    and daily_leak._same(wd0.iloc[:pos + 1], wd1.iloc[:pos + 1])):
                problems.append(f"weights up to {when} change when data from {when} on is corrupted ({how})")
            if strict:
                p2 = daily_leak._scramble(panel, pos, strict_night=True, rng=gen, blank=blank)
                wn2, _ = strategy.weights(p2)
                if not daily_leak._same(wn0.iloc[pos:pos + 1], wn2.iloc[pos:pos + 1]):
                    problems.append(f"night weight of {when} uses the close before it ({how})")
        if len(problems) >= 6:
            break
    return problems


# ---------------------------------------------------------------------- daily trades
def segments(wn: pd.DataFrame, wd: pd.DataFrame, sym: str) -> np.ndarray:
    """night[s0], day[s0], night[s1], day[s1], ... in time order."""
    out = np.empty(2 * len(wn))
    out[0::2] = wn[sym].to_numpy(dtype=float)
    out[1::2] = wd[sym].to_numpy(dtype=float)
    return out


def runs(seq: np.ndarray) -> list[tuple[int, int]]:
    """(first segment, number of segments) of each run of non-zero segments: CONVENTIONS.md, Trades."""
    out, i, n = [], 0, len(seq)
    while i < n:
        if seq[i] != 0:
            j = i
            while j < n and seq[j] != 0:
                j += 1
            out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def touched(panel: Panel, run) -> list[pd.Timestamp]:
    """The sessions whose night or day segment a run holds."""
    a, n = run
    return list(panel.sessions[a // 2:(a + n - 1) // 2 + 1])


def enough_coverage(seen: set, pool: set, draws_per_twin: int, n_twins: int) -> bool:
    """Every pool member drawn when missing one is all but impossible (below one chance in a million);
    otherwise at least 90% of them. Never anything outside the pool."""
    if not seen <= pool:
        return False
    p = min(1.0, draws_per_twin / max(len(pool), 1))
    if len(pool) * (1.0 - p) ** n_twins < 1e-6:
        return seen == pool
    return len(seen) >= math.ceil(0.9 * len(pool))


# ---------------------------------------------------------------------- a hand-written calendar
def _rule_modules() -> list:
    """The modules that hold the slate-2 classes (found from the registries, not read)."""
    mods = {incubator}
    for name in ("expiration_morning_drift", "fomc_cycle", "post_fomc_bond_drift", "pre_release_run_up",
                 "sector_52_week_high", "pre_fomc_bond"):
        cls = incubator.REGISTRY.get(name)
        if cls is not None:
            mods.add(sys.modules[cls.__module__])
    return list(mods)


def _clear_caches() -> None:
    for mod in _rule_modules():
        for attr in list(vars(mod).values()):
            clear = getattr(attr, "cache_clear", None)
            if callable(clear):
                clear()


@pytest.fixture
def own_calendar(tmp_path, monkeypatch):
    """Point the lab's reference folder at hand-written calendar files for one test (dates in 1993, a year
    with no rows in the real files). Rows: fomc [(date, scheduled)], macro [(date, report, scheduled or None)]."""
    def install(fomc_rows, macro_rows):
        folder = tmp_path / "reference"
        folder.mkdir(exist_ok=True)
        (folder / "fomc_dates.csv").write_text(
            "date,scheduled,kind,source_url\n" + "".join(f"{x},{s},meeting,test\n" for x, s in fomc_rows))
        (folder / "macro_release_dates.csv").write_text(
            "date,report,time_et,scheduled,source_url,note\n"
            + "".join(f"{x},{r},08:30,{'' if s is None else s},test,\n" for x, r, s in macro_rows))
        monkeypatch.setattr(config, "REFERENCE", folder)
        for mod in _rule_modules():
            if hasattr(mod, "REFERENCE"):
                monkeypatch.setattr(mod, "REFERENCE", folder)
        _clear_caches()
        return folder

    yield install
    monkeypatch.undo()
    _clear_caches()


# ---------------------------------------------------------------------- minute panels
class Sheet:
    """Hand-written minute bars on real sessions (from 2019-01-02, with no real early closes before April).
    Every bar starts quiet at `price`; a test rewrites the days it is about. known holds early_close (from
    the session lengths), fomc, cpi and empsit (all 0) and the ex-dividend-or-split flag of each symbol
    (0 unless set)."""

    def __init__(self, n_days: int, symbols=("SPY",), price: float = 100.0, start: str = "2019-01-02"):
        self.days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=3 * n_days + 10))[:n_days]
        assert len(self.days) == n_days
        self.symbols = list(symbols)
        D, N = n_days, len(self.symbols)
        self.o, self.h, self.l, self.c = (np.full((D, M, N), float(price)) for _ in range(4))
        self.v = np.full((D, M, N), 1000.0)
        self.n_minutes = np.full(D, M, dtype=np.int64)
        self.split_factor = np.ones((D, N))
        self.flags = {s: np.zeros(D) for s in self.symbols}

    def _i(self, sym) -> int:
        return self.symbols.index(sym) if isinstance(sym, str) else int(sym)

    def path(self, d: int, opening: float, closes, sym=0, first: int = 0) -> None:
        """Bars from minute `first` on that close at `closes` in turn (the last close is kept once they run
        out); each bar opens at the previous close (the first at `opening`); high and low are the larger and
        smaller of open and close."""
        i = self._i(sym)
        closes = np.asarray(closes, dtype=float)
        k = M - first
        full = np.empty(k)
        n = min(len(closes), k)
        full[:n] = closes[:n]
        full[n:] = closes[n - 1] if n else opening
        opens = np.r_[opening, full[:-1]]
        self.o[d, first:, i], self.c[d, first:, i] = opens, full
        self.h[d, first:, i], self.l[d, first:, i] = np.maximum(opens, full), np.minimum(opens, full)
        self.v[d, first:, i] = 1000.0

    def zigzag(self, d: int, base: float = 100.0, size: float = Q, sym=0) -> None:
        """Closes base + size, base, base + size, ... from base: every one-minute move is `size`."""
        self.path(d, base, np.where(np.arange(M) % 2 == 0, base + size, base), sym=sym)

    def bar(self, d: int, m, sym=0, **fields) -> None:
        i = self._i(sym)
        for name, value in fields.items():
            getattr(self, name)[d, m, i] = value

    def no_bar(self, d: int, minutes, sym=0) -> None:
        i = self._i(sym)
        for arr in (self.o, self.h, self.l, self.c):
            arr[d, minutes, i] = np.nan
        self.v[d, minutes, i] = 0.0

    def short(self, d: int, length: int = 210) -> None:
        self.n_minutes[d] = length

    def flag(self, d: int, value: float, sym="SPY") -> None:
        self.flags[sym][d] = value

    def panel(self) -> MinutePanel:
        D, N = len(self.days), len(self.symbols)
        zero = pd.Series(np.zeros(D, dtype=np.int64), index=self.days)
        known = {"early_close": pd.Series((self.n_minutes < M).astype(np.int64), index=self.days),
                 "fomc": zero.copy(), "cpi": zero.copy(), "empsit": zero.copy()}
        for s in self.symbols:
            known[EX + s] = pd.Series(self.flags[s].astype(float), index=self.days)
        return MinutePanel(self.days, self.symbols, self.o.copy(), self.h.copy(), self.l.copy(), self.c.copy(),
                           self.v.copy(), self.n_minutes.copy(), vw=(self.o + self.c) / 2.0,
                           overnight=np.zeros((D, N)), split_factor=self.split_factor.copy(), known=known)


def with_known(panel: MinutePanel, flags: dict | None = None, split_factor=None) -> MinutePanel:
    """The same bars with the calendar facts a built panel carries (CONVENTIONS-INTRADAY.md section 2)."""
    D = len(panel.days)
    zero = pd.Series(np.zeros(D, dtype=np.int64), index=panel.days)
    known = {"early_close": pd.Series((panel.n_minutes < M).astype(np.int64), index=panel.days),
             "fomc": zero.copy(), "cpi": zero.copy(), "empsit": zero.copy()}
    for s in panel.symbols:
        known[EX + s] = pd.Series((flags or {}).get(s, np.zeros(D)), index=panel.days, dtype=float)
    return MinutePanel(panel.days, panel.symbols, panel.o, panel.h, panel.l, panel.c, panel.v, panel.n_minutes,
                       vw=panel.vw, overnight=panel.overnight, day_return=panel.day_return,
                       split_factor=panel.split_factor if split_factor is None else split_factor,
                       aux=panel.aux, known=known)


def minutes_of(rule, panel: MinutePanel) -> np.ndarray:
    """The rule's weights (days x minutes) in its one fund, on the view a runner hands it."""
    W = np.asarray(rule.weights(panel.for_rules()), dtype=float)
    assert W.shape == (len(panel.days), M, 1), W.shape
    return W[:, :, 0]


def spans(W: np.ndarray) -> dict:
    """{day: [(first held minute, first minute no longer held), ...]} for the days with a holding."""
    out = {}
    for d_, row in enumerate(np.asarray(W)):
        nz = np.flatnonzero(row != 0)
        if not len(nz):
            continue
        pieces, start = [], nz[0]
        for a, b in zip(nz[:-1], nz[1:]):
            if b != a + 1:
                pieces.append((int(start), int(a) + 1))
                start = b
        pieces.append((int(start), int(nz[-1]) + 1))
        out[d_] = pieces
    return out


def check_minutes(W: np.ndarray, want: dict, label: str = "") -> None:
    assert set(np.unique(W)) <= {0.0, 1.0}, f"{label}: weights other than 0 and 1: {sorted(set(np.unique(W)))}"
    assert spans(W) == want, f"{label}: held {spans(W)}, want {want}"


def steps(*points, n: int = M) -> np.ndarray:
    """Closes by minute from (minute, price) breakpoints: each price holds from its minute to the next."""
    closes = np.empty(n)
    pts = list(points)
    for (m0, price), nxt in zip(pts, pts[1:] + [(n, None)]):
        closes[m0:nxt[0]] = price
    return closes


# =================================================================================== S01
# expiration_morning_drift: SPY over night[F], F each monthly option expiration.
S01 = {"symbol": "SPY", "months": "all"}                                          # S01 l.8-11


def opex(start, end, months="all") -> list[pd.Timestamp]:
    """S01 l.69 and l.71-73."""
    days = cal.opex_days(start, end)
    if months == "non_quarterly":
        days = days[~days.month.isin([3, 6, 9, 12])]
    return list(days)


def test_s01_holds_exactly_the_night_into_each_monthly_expiration():
    # S01 l.71-73: "F is given by qlab.cal.opex_days: the third Friday of the month, or the session before it
    # when that Friday is a market holiday (Good Friday ...)". April 2019's third Friday, 04-19, was Good
    # Friday, so its F is Thursday 04-18.
    # S01 l.75-78: "the weight of night[F] is 1, and every other night and every day segment is 0."
    p = flat("2019-01-02", "2019-12-31")
    F = ["2019-01-18", "2019-02-15", "2019-03-15", "2019-04-18", "2019-05-17", "2019-06-21",
         "2019-07-19", "2019-08-16", "2019-09-20", "2019-10-18", "2019-11-15", "2019-12-20"]
    assert [str(x.date()) for x in opex("2019-01-01", "2019-12-31")] == F
    check_daily(daily("expiration_morning_drift", **S01).weights(p), p, "SPY", F, [], "S01 2019")
    # S01 l.69 and l.17-19: `non_quarterly` is every month except March, June, September and December.
    nq = [x for x in F if x[5:7] not in ("03", "06", "09", "12")]
    check_daily(daily("expiration_morning_drift", symbol="SPY", months="non_quarterly").weights(p), p, "SPY", nq, [],
                "S01 non_quarterly")


@pytest.mark.parametrize("start, end, F", [
    ("2003-04-01", "2003-04-30", "2003-04-17"),      # third Friday 2003-04-18: Good Friday
    ("2008-03-03", "2008-03-31", "2008-03-20"),      # third Friday 2008-03-21: Good Friday
    ("2026-06-01", "2026-06-30", "2026-06-18"),      # third Friday 2026-06-19: Juneteenth
    ("2027-06-01", "2027-06-30", "2027-06-17"),      # Juneteenth 2027 (a Saturday) is observed on Friday 06-18
])
def test_s01_a_holiday_on_the_third_friday_moves_the_trade_to_the_night_into_thursday(start, end, F):
    # S01 l.71-73: "... or the session before it when that Friday is a market holiday (Good Friday; from 2022
    # also Juneteenth)". The night held is the one into that Thursday (Wednesday's close to Thursday's open).
    p = flat(start, end)
    check_daily(daily("expiration_morning_drift", **S01).weights(p), p, "SPY", [F], [], F)


def test_s01_qqq_neighbour_holds_its_own_fund():
    # S01 l.20-22: the second neighbour sets symbol QQQ and changes nothing else.
    p = flat("2019-01-02", "2019-06-28", symbols=("SPY", "QQQ"))
    rule = daily("expiration_morning_drift", symbol="QQQ", months="all")
    assert set(rule.symbols) == {"QQQ"}
    F = [str(x.date()) for x in opex("2019-01-02", "2019-06-28")]
    check_daily(rule.weights(p), p, "QQQ", F, [], "S01 QQQ")


def test_s01_whole_history_first_trade_and_counts():
    # S01 l.82-84: "SPY's test starts on 1993-01-29; the first trade is the night into 1993-02-19. For QQQ the
    # test starts on 1999-03-10." S01 l.131-132: "347 nights from February 1993 to December 2021 ... The
    # non-quarterly neighbour has 231, QQQ 274."
    p = flat("1993-01-29", "2021-12-31")
    wn, wd = daily("expiration_morning_drift", **S01).weights(p)
    nights = held(wn, "SPY")
    assert nights == [str(x.date()) for x in opex("1993-01-29", "2021-12-31")]       # the rule, every month
    assert nights[0] == "1993-02-19" and len(nights) == 347 and held(wd, "SPY") == []
    assert set(np.unique(wn["SPY"].to_numpy(float))) <= {0.0, 1.0}                     # S01 l.97: 100% of capital
    wn, wd = daily("expiration_morning_drift", symbol="SPY", months="non_quarterly").weights(p)
    assert len(held(wn, "SPY")) == 231 and held(wd, "SPY") == []
    q = flat("1999-03-10", "2021-12-31", symbols=("QQQ",))
    wn, wd = daily("expiration_morning_drift", symbol="QQQ", months="all").weights(q)
    assert len(held(wn, "QQQ")) == 274 and held(wn, "QQQ")[0] == "1999-03-19" and held(wd, "QQQ") == []


def test_s01_a_missing_open_or_close_means_no_trade_for_that_expiration():
    # S01 l.94-95: "If the open of F or the close before it is missing, there is no trade for that F." The rule
    # is calendar only (l.80), so this is judged where the trade would happen, in the backtest: nothing is
    # held on those nights, and the rule does not move the trade to another night either.
    p = flat("2019-03-01", "2019-04-30")
    for name in ("o", "raw_o"):
        p.fields[name].loc[d("2019-03-15"), "SPY"] = np.nan          # the open of March's F
    for name in ("c", "raw_c"):
        p.fields[name].loc[d("2019-04-17"), "SPY"] = np.nan          # the close before April's F (Thu 04-18)
    wn, wd = daily("expiration_morning_drift", **S01).weights(p)
    assert set(held(wn, "SPY")) <= {"2019-03-15", "2019-04-18"} and held(wd, "SPY") == []
    res = run_backtest(wn, wd, p)
    assert not res.W.any(), "a trade was booked on a night whose open or previous close is missing"


def test_s01_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # S01 l.80: "Calendar only. The orders depend on no price, so the rule is strict (no near-close
    # stand-in)." S01 l.99-101: only the calendar is used, and it is known years ahead.
    p = flat("2019-02-01", "2019-05-31")             # three expirations, one of them the Thursday 04-18
    for params in (S01, {"symbol": "SPY", "months": "non_quarterly"}):
        rule = daily("expiration_morning_drift", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []


def opex_pool(panel: Panel, year: int, weekday: int) -> set:
    """S01 l.114-119: every session of year y with F's weekday whose previous session is the previous calendar
    day, that is not an option-expiration session, not a scheduled CPI or Employment Situation release session
    (`scheduled` not 0) and not a scheduled FOMC announcement session."""
    sess = panel.sessions[panel.sessions.year == year]
    expiries = set(cal.opex_days(f"{year}-01-01", f"{year}-12-31"))
    releases, fomc = set(release_days(("CPI", "EMPSIT"))), set(fomc_days())
    return {s for s in sess if s.weekday() == weekday and step(s, -1) == s - pd.Timedelta(days=1)
            and s not in expiries and s not in releases and s not in fomc}


@pytest.mark.parametrize("year, months", [(2019, "all"), (2019, "non_quarterly"), (2003, "all")])
def test_s01_twin_holds_other_ordinary_nights_of_the_same_weekday_and_year(year, months):
    # S01 l.114-119: "For each strategy trade on F (calendar year y), a twin holds night[s] for a session s drawn
    # uniformly without replacement from the pool of year y" (pool: see opex_pool). S01 l.121-122: "What it
    # randomises: which night of that weekday is held."
    # 2019 has eleven Friday expirations and Thursday 04-18; 2003 eleven Fridays and Thursday 04-17. Left out
    # of the pools, for example: (2019) Friday 07-05 (the session before it is Wednesday 07-03), Friday 11-29
    # (after Thanksgiving), the payrolls Fridays, CPI Friday 01-11; (2003) Thursday 01-02 (after New Year's
    # Day), Thursday 07-03 (payrolls), Wednesday-CPI weeks do not matter (the Thursday itself is checked).
    p = flat(f"{year}-01-02", f"{year}-12-31")
    rule = daily("expiration_morning_drift", symbol="SPY", months=months)
    F = opex(f"{year}-01-01", f"{year}-12-31", months)
    want = Counter(x.weekday() for x in F)
    pools = {wd: opex_pool(p, year, wd) for wd in want}
    assert d("2019-07-05") not in pools.get(4, set()) and d("2019-11-29") not in pools.get(4, set())
    seen = {wd: Counter() for wd in want}
    n_twins = 300
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        assert held(td, "SPY") == [], "the twin holds a day segment"
        assert set(np.unique(tn["SPY"].to_numpy(float))) <= {0.0, 1.0}
        nights = [d(x) for x in held(tn, "SPY")]
        assert Counter(x.weekday() for x in nights) == want, (seed, [str(x.date()) for x in nights])
        for x in nights:
            assert x in pools[x.weekday()], f"seed {seed}: {x.date()} is not in the pool"
            seen[x.weekday()][x] += 1
    for wd, pool in pools.items():
        assert enough_coverage(set(seen[wd]), pool, want[wd], n_twins), (wd, sorted(pool - set(seen[wd])))
    # uniform: no Friday of the pool is drawn far more or less often than the others
    fridays = seen.get(4)
    if fridays and len(pools[4]) > want[4]:
        counts = np.array([fridays[s] for s in pools[4]], dtype=float)
        assert counts.min() > 0.5 * counts.mean() and counts.max() < 1.6 * counts.mean(), counts


def test_s01_twin_draws_each_years_nights_from_that_year():
    # S01 l.114-115: "For each strategy trade on F (calendar year y), a twin holds night[s] for a session s drawn
    # uniformly without replacement from the pool of year y." On a two-year panel: 2019 has eleven Friday trades
    # and one Thursday, 2020 twelve Fridays (its Good Friday, 04-10, was not the third Friday).
    p = flat("2019-01-02", "2020-12-31")
    rule = daily("expiration_morning_drift", **S01)
    want = Counter((x.year, x.weekday()) for x in opex("2019-01-01", "2020-12-31"))
    assert want == Counter({(2019, 4): 11, (2019, 3): 1, (2020, 4): 12})
    pools = {key: opex_pool(p, *key) for key in want}
    for seed in range(60):
        tn, td = rule.null_weights(p, rng(seed))
        nights = [d(x) for x in held(tn, "SPY")]
        assert Counter((x.year, x.weekday()) for x in nights) == want, seed
        assert all(x in pools[(x.year, x.weekday())] for x in nights), seed


def test_s01_twin_follows_its_random_generator():
    # The runner seeds the generator it hands null_weights (qlab/research/runner.py, twins): the same
    # generator state gives the same twin.
    p = flat("2019-01-02", "2019-12-31")
    rule = daily("expiration_morning_drift", **S01)
    a, b = rule.null_weights(p, rng(4)), rule.null_weights(p, rng(4))
    assert a[0].equals(b[0]) and a[1].equals(b[1])


# =================================================================================== S02
# fomc_cycle: SPY on the even weeks of the FOMC cycle.
S02 = {"symbol": "SPY", "weeks": [0, 2, 4, 6]}                                    # S02 l.8-15
S02_EVEN_ONLY = {"symbol": "SPY", "weeks": [2, 4, 6]}                             # S02 l.21-26
WEEK_DAYS = {2: set(range(9, 14)), 4: set(range(19, 24)), 6: set(range(29, 34))}  # S02 l.86-90

# From the exchange calendar, January to May 1994 (k = sessions since the latest announcement, j = sessions
# to the next; S02 l.78-84). Announcements: 1994-02-04, 03-22 and 05-17. The conference call of 04-18 has
# `scheduled` 0 and does not restart k (S02 l.74-76). Closed: 02-21 (Presidents' Day), 04-01 (Good Friday),
# 04-27 (President Nixon's funeral).
#   02-03 j=1 (before the first announcement in the file k is undefined, S02 l.100-101)
#   02-04 k0, 02-07 k1, 02-08 k2, 02-09 k3 | 02-17 k9 ... 02-24 k13 | 03-04 k19 ... 03-10 k23 |
#   03-18 k29, 03-21 k30 and j=1 | 03-22 k0 ... 03-25 k3 | 04-05 k9 ... 04-11 k13 | 04-18 k18 (not held) |
#   04-19 k19 ... 04-25 k23 | 05-04 k29 ... 05-10 k33 | 05-11 k34, 05-12 k35, 05-13 k36: "odd week 7",
#   not held (S02 l.91) | 05-16 k37 but j=1 | 05-17 k0 ... 05-20 k3
CYCLE_1994 = ["1994-02-03", "1994-02-04", "1994-02-07", "1994-02-08", "1994-02-09",
              "1994-02-17", "1994-02-18", "1994-02-22", "1994-02-23", "1994-02-24",
              "1994-03-04", "1994-03-07", "1994-03-08", "1994-03-09", "1994-03-10", "1994-03-18",
              "1994-03-21", "1994-03-22", "1994-03-23", "1994-03-24", "1994-03-25",
              "1994-04-05", "1994-04-06", "1994-04-07", "1994-04-08", "1994-04-11",
              "1994-04-19", "1994-04-20", "1994-04-21", "1994-04-22", "1994-04-25",
              "1994-05-04", "1994-05-05", "1994-05-06", "1994-05-09", "1994-05-10",
              "1994-05-16", "1994-05-17", "1994-05-18", "1994-05-19", "1994-05-20"]
CYCLE_1994_EVEN = ["1994-02-17", "1994-02-18", "1994-02-22", "1994-02-23", "1994-02-24",
                   "1994-03-04", "1994-03-07", "1994-03-08", "1994-03-09", "1994-03-10", "1994-03-18", "1994-03-21",
                   "1994-04-05", "1994-04-06", "1994-04-07", "1994-04-08", "1994-04-11",
                   "1994-04-19", "1994-04-20", "1994-04-21", "1994-04-22", "1994-04-25",
                   "1994-05-04", "1994-05-05", "1994-05-06", "1994-05-09", "1994-05-10"]
# 2019-01-25 to 03-25, announcements 2018-12-19, 2019-01-30, 03-20: 01-25 k24, 01-28 k25, 01-29 k26 and j=1 |
#   01-30 k0 ... 02-04 k3 | 02-12 k9 ... 02-19 k13 (02-18 closed) | 02-27 k19 ... 03-05 k23 |
#   03-13 k29 ... 03-19 k33 (and j=1) | 03-20 k0 ... 03-25 k3
CYCLE_2019 = ["2019-01-29", "2019-01-30", "2019-01-31", "2019-02-01", "2019-02-04",
              "2019-02-12", "2019-02-13", "2019-02-14", "2019-02-15", "2019-02-19",
              "2019-02-27", "2019-02-28", "2019-03-01", "2019-03-04", "2019-03-05",
              "2019-03-13", "2019-03-14", "2019-03-15", "2019-03-18", "2019-03-19",
              "2019-03-20", "2019-03-21", "2019-03-22", "2019-03-25"]
CYCLE_2019_EVEN = ["2019-02-12", "2019-02-13", "2019-02-14", "2019-02-15", "2019-02-19",
                   "2019-02-27", "2019-02-28", "2019-03-01", "2019-03-04", "2019-03-05",
                   "2019-03-13", "2019-03-14", "2019-03-15", "2019-03-18", "2019-03-19"]


def cycle_held(panel: Panel, weeks) -> list[str]:
    """S02 l.78-92 written as plain code, counting on the exchange calendar."""
    A = fomc_days()
    apos = np.sort(CAL.get_indexer(A[A <= CAL[-1]]))
    assert (apos >= 0).all()
    ks = set().union(*(WEEK_DAYS[w] for w in weeks if w != 0)) | ({0, 1, 2, 3} if 0 in weeks else set())
    out = []
    for s in panel.sessions:
        i = CAL.get_loc(s)
        past, coming = apos[apos <= i], apos[apos > i]
        k = i - past[-1] if len(past) else None
        j = coming[0] - i if len(coming) else None
        if (0 in weeks and j == 1) or (k is not None and k in ks):
            out.append(str(s.date()))
    return out


@pytest.mark.parametrize("start, end, weeks, want", [
    ("1994-01-25", "1994-05-20", [0, 2, 4, 6], CYCLE_1994),
    ("1994-01-25", "1994-05-20", [2, 4, 6], CYCLE_1994_EVEN),
    ("2019-01-25", "2019-03-25", [0, 2, 4, 6], CYCLE_2019),
    ("2019-01-25", "2019-03-25", [2, 4, 6], CYCLE_2019_EVEN),
])
def test_s02_holds_the_even_weeks_of_the_cycle(start, end, weeks, want):
    # S02 l.88-89: weeks [0, 2, 4, 6]: "held if j(s) = 1, or k(s) is in {0, 1, 2, 3, 9, ..., 13, 19, ..., 23,
    # 29, ..., 33}"; S02 l.90: weeks [2, 4, 6]: "held if k(s) is in {9, ..., 13, 19, ..., 23, 29, ..., 33}";
    # S02 l.91-92: "Days 34 and later ... are not held. When the next announcement comes first, k restarts."
    # S02 l.94-96: "the weight of night[s] and of day[s] is 1"; every other segment is cash.
    p = flat(start, end)
    assert cycle_held(p, weeks) == want                                   # the plain-code version agrees
    check_daily(daily("fomc_cycle", symbol="SPY", weeks=weeks).weights(p), p, "SPY", want, want, f"S02 {weeks}")


def test_s02_counts_from_an_announcement_before_the_panel_starts():
    # S02 l.79-80: "k(s): the number of sessions from the latest announcement session at or before s to s" --
    # the announcement, not the panel. A panel that starts on 2019-02-13 (k10 after 2019-01-30) is in week 2.
    p = flat("2019-02-13", "2019-03-08")
    want = ["2019-02-13", "2019-02-14", "2019-02-15", "2019-02-19",
            "2019-02-27", "2019-02-28", "2019-03-01", "2019-03-04", "2019-03-05"]
    for weeks in ([0, 2, 4, 6], [2, 4, 6]):
        check_daily(daily("fomc_cycle", symbol="SPY", weeks=weeks).weights(p), p, "SPY", want, want, f"S02 {weeks}")


def test_s02_holds_the_session_before_an_announcement_that_comes_after_the_panel():
    # S02 l.81: "j(s): the number of sessions from s to the next announcement session after s. j = 1 on the
    # session before an announcement." 1994-05-16 is held only for j = 1 (k37); the announcement, 05-17, is
    # after the last session of this panel (the live case: tomorrow's announcement is not on the panel yet).
    p = flat("1994-03-01", "1994-05-16")
    want = [x for x in CYCLE_1994 if "1994-03-01" <= x <= "1994-05-16"]
    assert want[-1] == "1994-05-16"
    check_daily(daily("fomc_cycle", **S02).weights(p), p, "SPY", want, want, "S02 panel end")


def test_s02_holds_nothing_in_1993_and_only_the_session_before_the_first_announcement():
    # S02 l.100-101: "Before the first announcement in the file (1994-02-04), k is undefined and only the
    # session before it (j = 1) can be held. The SPY test starts on 1993-01-29 ... and holds nothing in 1993."
    p = flat("1993-01-29", "1994-02-03")
    check_daily(daily("fomc_cycle", **S02).weights(p), p, "SPY", ["1994-02-03"], ["1994-02-03"], "S02 1993")
    check_daily(daily("fomc_cycle", **S02_EVEN_ONLY).weights(p), p, "SPY", [], [], "S02 1993 weeks 2-6")


@pytest.mark.parametrize("params", [S02, S02_EVEN_ONLY])
def test_s02_matches_the_draft_over_the_whole_history(params):
    # S02 l.78-96 over 1993-01-29 to 2021-12-31 (l.100-102), every session, against the plain-code version.
    p = flat("1993-01-29", "2021-12-31")
    want = cycle_held(p, params["weeks"])
    wn, wd = daily("fomc_cycle", **params).weights(p)
    assert held(wn, "SPY") == want and held(wd, "SPY") == want
    assert set(np.unique(wn["SPY"].to_numpy(float))) | set(np.unique(wd["SPY"].to_numpy(float))) <= {0.0, 1.0}
    # S02 l.137: "223 scheduled announcements fall in 1994 to 2021": every one of them is held (week 0)
    A = [x for x in fomc_days() if x.year <= 2021]
    assert len(A) == 223
    if 0 in params["weeks"]:
        assert set(str(x.date()) for x in A) <= set(want)
    else:
        assert not set(str(x.date()) for x in A) & set(want)


def test_s02_qqq_neighbour():
    # S02 l.27-29: the second neighbour is QQQ; QQQ's test starts on 1999-03-10 (l.101).
    p = flat("1999-03-10", "2001-12-31", symbols=("QQQ",))
    want = cycle_held(p, [0, 2, 4, 6])
    rule = daily("fomc_cycle", symbol="QQQ", weeks=[0, 2, 4, 6])
    assert set(rule.symbols) == {"QQQ"}
    check_daily(rule.weights(p), p, "QQQ", want, want, "S02 QQQ")


def test_s02_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # S02 l.98: "Calendar only, so the rule is strict." S02 l.111-112: "No price is read."
    p = flat("2019-01-02", "2019-04-30")
    for params in (S02, S02_EVEN_ONLY):
        rule = daily("fomc_cycle", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []


def test_s02_uses_the_generic_shift_twin():
    # S02 l.16 ('null': shift) and l.123-124: "Shift: the same on/off pattern moved by a random number of whole
    # sessions (the runner's standard 2,000 twins)." A class asks for the generic twins by returning None from
    # null_weights (qlab/strategies/base.py).
    p = flat("2019-01-02", "2019-03-29")
    assert daily("fomc_cycle", **S02).null_weights(p, rng(0)) is None


# =================================================================================== S03
# post_fomc_bond_drift: TLT for 15 sessions after an announcement session on which TLT rose.
S03 = {"symbol": "TLT", "hold_sessions": 15}                                      # S03 l.8-11


def moved_panel(start: str, end: str, moves: dict, symbol: str = "TLT", extra=()) -> Panel:
    """`symbol` flat at 100 except that each session in `moves` closes at the previous close times
    (1 + move); every session opens at the previous close."""
    sess = cal.sessions(start, end)
    close = np.empty(len(sess))
    level = 100.0
    for i, s in enumerate(sess):
        level *= 1.0 + moves.get(str(s.date()), 0.0)
        close[i] = level
    opens = np.r_[100.0, close[:-1]]
    o, c = {symbol: opens}, {symbol: close}
    for x in extra:
        o[x], c[x] = np.full(len(sess), 100.0), np.full(len(sess), 100.0)
    return panel_from_prices(sess, o, c)


def window(A: str, H: int) -> tuple[list, list]:
    """S03 l.80-81: day[s] for s = A+1 to A+H and night[s] for s = A+2 to A+H."""
    i = CAL.get_loc(d(A))
    return list(CAL[i + 2:i + H + 1]), list(CAL[i + 1:i + H + 1])


def windows(panel: Panel, As, H: int):
    nights, days = set(), set()
    for A in As:
        n, dd = window(A, H)
        nights |= set(n)
        days |= set(dd)
    keep = set(panel.sessions)
    return sorted(nights & keep), sorted(days & keep)


# 2019's scheduled announcements, with the move of TLT's close on each (S03 l.75-77: on only if r_A > 0):
MOVES_2019 = {"2019-01-30": 0.0, "2019-03-20": 0.01, "2019-05-01": -0.01, "2019-06-19": -0.01,
              "2019-07-31": 0.01, "2019-09-18": -0.01, "2019-10-30": -0.01, "2019-12-11": 0.01}


def test_s03_holds_the_fifteen_sessions_after_each_announcement_on_which_tlt_rose():
    # S03 l.75-77: "r_A = adjusted close[A] / adjusted close[A-1] - 1 ... The signal is on if r_A > 0. r_A = 0,
    # or a missing close, counts as off." S03 l.79-81: "bought in the opening auction of A+1 and sold in the
    # closing auction of A+H ... the weight of day[s] is 1 for s = A+1 to A+H, and the weight of night[s] is 1
    # for s = A+2 to A+H." So night[A+1] is never held (S03 l.93-95).
    # On: 03-20 -> day 03-21 to 04-10 (the 15th session after), night 03-22 to 04-10; 07-31 -> day 08-01 to
    # 08-21, night 08-02 to 08-21; 12-11 -> day 12-12 to 2020-01-03, cut at the panel's end. 01-30 (flat) and
    # the falls are off.
    p = moved_panel("2019-01-02", "2019-12-31", MOVES_2019)
    nights, days = windows(p, ["2019-03-20", "2019-07-31", "2019-12-11"], 15)
    assert (str(days[0].date()), str(days[14].date()), str(nights[0].date()), str(nights[13].date())) == \
        ("2019-03-21", "2019-04-10", "2019-03-22", "2019-04-10")
    assert "2019-08-21" in [str(x.date()) for x in days] and "2019-08-22" not in [str(x.date()) for x in days]
    check_daily(daily("post_fomc_bond_drift", **S03).weights(p), p, "TLT", nights, days, "S03 2019")
    # S03 l.20-22: the 10-session neighbour.
    nights, days = windows(p, ["2019-03-20", "2019-07-31", "2019-12-11"], 10)
    check_daily(daily("post_fomc_bond_drift", symbol="TLT", hold_sessions=10).weights(p), p, "TLT", nights, days,
                "S03 hold 10")


def test_s03_ief_neighbour_reads_and_holds_its_own_fund():
    # S03 l.17-19: the IEF neighbour. The signal is the fund's own return (S03 l.75): IEF rises on 05-01 only,
    # while TLT (also on the panel) rises on 03-20.
    sess = cal.sessions("2019-02-01", "2019-06-28")
    tlt = moved_panel("2019-02-01", "2019-06-28", {"2019-03-20": 0.01})
    ief = moved_panel("2019-02-01", "2019-06-28", {"2019-05-01": 0.01, "2019-03-20": -0.01}, symbol="IEF")
    p = Panel(sess, {k: pd.concat([tlt.fields[k], ief.fields[k]], axis=1) for k in tlt.fields}, tlt.aux)
    rule = daily("post_fomc_bond_drift", symbol="IEF", hold_sessions=15)
    assert set(rule.symbols) == {"IEF"}
    nights, days = windows(p, ["2019-05-01"], 15)
    check_daily(rule.weights(p), p, "IEF", nights, days, "S03 IEF")


def test_s03_the_signal_is_on_total_return_closes():
    # S03 l.75-76: "on total-return closes, so an ex-dividend drop is not counted as a fall." On 2019-03-20
    # TLT goes ex-dividend (2.00): the raw close falls from 100 to 98.50, but with the dividend the total
    # return is +0.51% (adjusted close 98.00 -> 98.50; factor 0.98 before the ex-date).
    sess = cal.sessions("2019-03-01", "2019-04-30")
    raw = np.where(sess >= d("2019-03-20"), 98.5, 100.0)
    adj = np.where(sess >= d("2019-03-20"), 98.5, 98.0)
    o = pd.DataFrame({"TLT": np.r_[adj[0], adj[:-1]]}, index=sess)
    c = pd.DataFrame({"TLT": adj}, index=sess)
    fields = {"o": o, "c": c, "h": c * 1.001, "l": c * 0.999, "v": pd.DataFrame(1e6, index=sess, columns=["TLT"]),
              "raw_o": pd.DataFrame({"TLT": np.r_[raw[0], raw[:-1]]}, index=sess), "raw_c": pd.DataFrame({"TLT": raw}, index=sess)}
    p = Panel(sess, fields, {"RF": pd.Series(0.0, index=sess), "VIX": pd.Series(20.0, index=sess)})
    nights, days = windows(p, ["2019-03-20"], 15)
    check_daily(daily("post_fomc_bond_drift", **S03).weights(p), p, "TLT", nights, days, "S03 total return")


@pytest.mark.parametrize("blank", ["2019-03-20", "2019-03-19"])
def test_s03_a_missing_close_counts_as_off(blank):
    # S03 l.76-77: "r_A = 0, or a missing close, counts as off." TLT rises 1% on 03-20, but the close of 03-20
    # (or of 03-19, A-1) is missing.
    p = moved_panel("2019-03-01", "2019-04-30", {"2019-03-20": 0.01})
    for name in ("c", "raw_c"):
        p.fields[name].loc[d(blank), "TLT"] = np.nan
    check_daily(daily("post_fomc_bond_drift", **S03).weights(p), p, "TLT", [], [], f"S03 missing close {blank}")


def test_s03_first_announcement_and_the_window_open_at_the_end_of_2021():
    # S03 l.88-90: "TLT and IEF start on 2002-07-30; the first announcement session in the test is 2002-08-13.
    # The window after the announcement of 2021-12-15 runs into January 2022; it is marked to the close of
    # 2021-12-31." From 2021-12-16 (A+1) to 12-31 there are 11 sessions (12-24 was closed).
    p = moved_panel("2002-07-30", "2002-09-30", {"2002-08-13": 0.01})
    nights, days = windows(p, ["2002-08-13"], 15)
    assert str(days[0].date()) == "2002-08-14"
    check_daily(daily("post_fomc_bond_drift", **S03).weights(p), p, "TLT", nights, days, "S03 2002")
    p = moved_panel("2021-11-01", "2021-12-31", {"2021-11-03": -0.01, "2021-12-15": 0.01})
    days = [x for x in p.sessions if x > d("2021-12-15")]
    assert len(days) == 11
    check_daily(daily("post_fomc_bond_drift", **S03).weights(p), p, "TLT", days[1:], days, "S03 2021")


def drift_expected(panel: Panel, sym: str, H: int):
    """S03 l.73-83 as plain code: windows after the scheduled announcements on which the fund's adjusted
    close rose, as a union."""
    sess, c = panel.sessions, panel.fields["c"][sym].to_numpy(float)
    A = set(fomc_days())
    night, day = np.zeros(len(sess)), np.zeros(len(sess))
    for i, s in enumerate(sess):
        if s in A and i > 0 and np.isfinite(c[i]) and np.isfinite(c[i - 1]) and c[i] / c[i - 1] - 1.0 > 0:
            day[i + 1:i + H + 1] = 1.0
            night[i + 2:i + H + 1] = 1.0
    return pd.Series(night, index=sess), pd.Series(day, index=sess)


@pytest.mark.parametrize("params", [S03, {"symbol": "TLT", "hold_sessions": 10}])
def test_s03_matches_the_draft_on_random_prices_over_tlts_history(params):
    # S03 l.73-90 on random TLT prices, 2002-07-30 to 2021-12-31, against the plain-code version. S03 l.129:
    # 155 scheduled announcements fall in that history.
    sess = cal.sessions("2002-07-30", "2021-12-31")
    g = rng(8)
    close = 100.0 * np.cumprod(1.0 + g.normal(0.0002, 0.009, len(sess)))
    p = panel_from_prices(sess, {"TLT": np.r_[100.0, close[:-1]] * (1 + g.normal(0, 0.002, len(sess)))},
                          {"TLT": close})
    assert sum(1 for x in fomc_days() if sess[0] <= x <= sess[-1]) == 155
    night, day = drift_expected(p, "TLT", params["hold_sessions"])
    assert day.sum() > 300                                     # many windows are on: the test is not empty
    check_daily(daily("post_fomc_bond_drift", **params).weights(p), p, "TLT", night, day, "S03 random")


def test_s03_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # S03 l.85-86: "Strict: decided after the close of A, from that close, and traded at the next open. The
    # sale at the close of A+H is fixed when the position is opened."
    p = moved_panel("2019-03-01", "2019-05-31", {"2019-03-20": 0.01, "2019-05-01": 0.004})
    rule = daily("post_fomc_bond_drift", **S03)
    assert not getattr(rule, "near_close_proxy", False)
    assert len(held(rule.weights(p)[1], "TLT")) == 30                # both windows are on: 03-21..04-10, 05-02..05-22
    assert daily_lookahead(rule, p) == []


def test_s03_twin_holds_the_same_windows_after_random_announcements_of_the_same_year():
    # S03 l.115-118: "For each calendar year y in which the strategy has n_y windows among the N_y scheduled
    # announcements of year y in the test, a twin draws n_y of those N_y announcements uniformly at random
    # without replacement and holds the fund over the same H-session windows after them, with the same entry
    # and exit rules. The strategy's own announcements are in the pool."
    # 2019: 3 windows among 8 announcements; 2020: 1 among 7 (TLT rises only on 04-29).
    moves = dict(MOVES_2019)
    moves.update({"2020-01-29": -0.01, "2020-04-29": 0.01, "2020-06-10": -0.01, "2020-07-29": -0.01,
                  "2020-09-16": -0.01, "2020-11-05": -0.01, "2020-12-16": -0.01})
    p = moved_panel("2019-01-02", "2020-12-31", moves)
    rule = daily("post_fomc_bond_drift", **S03)
    by_year = {y: [x for x in fomc_days() if x.year == y] for y in (2019, 2020)}
    assert [len(v) for v in by_year.values()] == [8, 7]
    n_y = {2019: 3, 2020: 1}
    picked = Counter()
    n_twins = 200
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        chosen = [A for y in by_year for A in by_year[y] if td["TLT"].loc[step(A, 1)] != 0]
        assert Counter(A.year for A in chosen) == Counter(n_y), (seed, chosen)
        nights, days = windows(p, [str(A.date()) for A in chosen], 15)
        check_daily((tn, td), p, "TLT", nights, days, f"S03 twin seed {seed}")
        picked.update(chosen)
    every = set(by_year[2019]) | set(by_year[2020])
    assert set(picked) == every, sorted(every - set(picked))      # every announcement, the rule's own included


def test_s03_twin_pool_is_the_announcements_in_the_test():
    # S03 l.115-117: "n_y windows among the N_y scheduled announcements of year y in the test, a twin draws n_y of
    # those N_y". TLT's test starts on 2002-07-30 (l.88), so 2002's pool is 08-13, 09-24, 11-06 and 12-10, not the
    # four earlier ones: every twin holds two whole windows on the panel.
    moves = {"2002-08-13": 0.01, "2002-09-24": -0.01, "2002-11-06": 0.01, "2002-12-10": -0.01}
    p = moved_panel("2002-07-30", "2002-12-31", moves)
    rule = daily("post_fomc_bond_drift", **S03)
    in_test = [x for x in fomc_days() if p.sessions[0] <= x <= p.sessions[-1]]
    assert [str(x.date()) for x in in_test] == ["2002-08-13", "2002-09-24", "2002-11-06", "2002-12-10"]
    picked = Counter()
    for seed in range(100):
        tn, td = rule.null_weights(p, rng(seed))
        chosen = [A for A in in_test if td["TLT"].loc[step(A, 1)] != 0]
        assert len(chosen) == 2, (seed, chosen)
        nights, days = windows(p, [str(A.date()) for A in chosen], 15)
        check_daily((tn, td), p, "TLT", nights, days, f"S03 twin 2002 seed {seed}")
        picked.update(chosen)
    assert set(picked) == set(in_test)


def test_s03_overlapping_windows_are_one_union(own_calendar):
    # S03 l.81-83: "If two windows overlap or touch, the weights are their union and they form one trade. That
    # cannot happen with scheduled meetings ..., but the rule is stated so that the programmer need not ask." On a
    # hand-written calendar two announcements five sessions apart (1993-03-02 and 03-09), TLT up on both.
    own_calendar([("1993-03-02", 1), ("1993-03-09", 1)], [("1993-08-06", "EMPSIT", 1)])
    p = moved_panel("1993-02-01", "1993-05-28", {"1993-03-02": 0.01, "1993-03-09": 0.01})
    i1, i2 = CAL.get_loc(d("1993-03-02")), CAL.get_loc(d("1993-03-09"))
    wn, wd = daily("post_fomc_bond_drift", **S03).weights(p)
    check_daily((wn, wd), p, "TLT", list(CAL[i1 + 2:i2 + 16]), list(CAL[i1 + 1:i2 + 16]), "S03 overlap")
    assert len(runs(segments(wn, wd, "TLT"))) == 1


# =================================================================================== S04, S08
# pre_release_run_up: SPY in the run-up to a CPI or payrolls release; S04 also holds the release night.
S04 = {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "open"}      # S04 l.8-13
S08 = {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "close"}     # S08 l.8-13


def run_up(**params):
    return daily("pre_release_run_up", **params)


def run_up_expected(panel: Panel, reports: str, lead: int, exit_: str) -> tuple[list[str], list[str]]:
    """S04 l.92-104 (exit open) and S08 l.78-82 (exit close) as plain code."""
    rel = release_days(tuple(reports.split(",")))
    lo, hi = panel.sessions[0] - pd.Timedelta(days=40), panel.sessions[-1] + pd.Timedelta(days=40)
    day, night, release_nights = set(), set(), set()
    for D in rel[(rel >= lo) & (rel <= hi)]:
        i = CAL.searchsorted(D, side="left")
        R = CAL[max(i - lead, 0):i]                       # the `lead` sessions ending with P(D)
        day |= set(R)
        night |= set(R)
        release_nights.add(CAL[i])                        # N(D)
    night = night | release_nights if exit_ == "open" else night - release_nights
    keep = set(panel.sessions)
    return sorted(str(x.date()) for x in night & keep), sorted(str(x.date()) for x in day & keep)


# 2021-03-22 to 04-16. Releases: EMPSIT 2021-04-02, Good Friday (P = Thursday 04-01, N = Monday 04-05;
# S04 l.96-97), CPI 2021-04-13 (P = Monday 04-12, N = 04-13).
GOOD_FRIDAY_2021 = [
    # (params, nights, days)
    (S04, ["2021-04-01", "2021-04-05", "2021-04-12", "2021-04-13"], ["2021-04-01", "2021-04-12"]),
    (S08, ["2021-04-01", "2021-04-12"], ["2021-04-01", "2021-04-12"]),
    ({**S04, "reports": "EMPSIT"}, ["2021-04-01", "2021-04-05"], ["2021-04-01"]),
    ({**S08, "reports": "EMPSIT"}, ["2021-04-01"], ["2021-04-01"]),
    # lead 5: R(04-02) = 03-26, 03-29, 03-30, 03-31, 04-01; R(04-13) = 04-06, 04-07, 04-08, 04-09, 04-12
    ({**S04, "lead": 5},
     ["2021-03-26", "2021-03-29", "2021-03-30", "2021-03-31", "2021-04-01", "2021-04-05",
      "2021-04-06", "2021-04-07", "2021-04-08", "2021-04-09", "2021-04-12", "2021-04-13"],
     ["2021-03-26", "2021-03-29", "2021-03-30", "2021-03-31", "2021-04-01",
      "2021-04-06", "2021-04-07", "2021-04-08", "2021-04-09", "2021-04-12"]),
    ({**S08, "lead": 5},
     ["2021-03-26", "2021-03-29", "2021-03-30", "2021-03-31", "2021-04-01",
      "2021-04-06", "2021-04-07", "2021-04-08", "2021-04-09", "2021-04-12"],
     ["2021-03-26", "2021-03-29", "2021-03-30", "2021-03-31", "2021-04-01",
      "2021-04-06", "2021-04-07", "2021-04-08", "2021-04-09", "2021-04-12"]),
]


@pytest.mark.parametrize("params, nights, days", GOOD_FRIDAY_2021)
def test_pre_release_a_good_friday_release_runs_from_thursday_to_monday(params, nights, days):
    # S04 l.92-99: "P(D) is the last session strictly before the calendar date D ... N(D) is the first session
    # on or after D ... When D is not a session (ten releases from 1994 to 2021 fell on Good Friday ...), P(D)
    # is the Thursday before and N(D) the Monday after. The run-up R(D) is the `lead` sessions ending with
    # P(D)." S04 l.101-104 (exit open): day[s] = 1 on run-up sessions; night[s] = 1 on run-up sessions and on
    # N(D). S04 l.106-107: "each trade buys SPY in the closing auction of the session before P, holds night[P],
    # day[P] and night[N], and sells in the opening auction of N" -- here Thursday's close to Monday's open.
    # S08 l.78-82 (exit close): the release night is never held; S08 l.92: "For a Good Friday release, P is
    # the Thursday: the fund is sold at Thursday's close, before the Friday number."
    p = flat("2021-03-22", "2021-04-16")
    assert run_up_expected(p, params["reports"], params["lead"], params["exit"]) == (nights, days)
    check_daily(run_up(**params).weights(p), p, "SPY", nights, days, str(params))


# 2019-03-25 to 04-18 (04-19 was Good Friday). Releases: EMPSIT 04-05 (P 04-04), CPI 04-10 (P 04-09).
# Lead 5: R(04-05) = 03-29, 04-01, 04-02, 04-03, 04-04; R(04-10) = 04-03, 04-04, 04-05, 04-08, 04-09: the
# CPI run-up contains the payrolls session 04-05.
JOIN_2019 = [
    # S04 l.108-109: "a run-up that contains another release's session simply holds through that number too":
    # one trade from night[03-29] to night[04-10].
    ({**S04, "lead": 5},
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04", "2019-04-05", "2019-04-08",
      "2019-04-09", "2019-04-10"],
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04", "2019-04-05", "2019-04-08",
      "2019-04-09"]),
    # S08 l.90-91: "a run-up that contains another release's session is split around that release night: sold
    # in the closing auction before it and bought back in the opening auction after it": night[04-05] is out,
    # day[04-05] is in (it is in R(04-10)).
    ({**S08, "lead": 5},
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04", "2019-04-08", "2019-04-09"],
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04", "2019-04-05", "2019-04-08",
      "2019-04-09"]),
    (S04, ["2019-04-04", "2019-04-05", "2019-04-09", "2019-04-10"], ["2019-04-04", "2019-04-09"]),
    (S08, ["2019-04-04", "2019-04-09"], ["2019-04-04", "2019-04-09"]),
    ({**S04, "lead": 5, "reports": "EMPSIT"},
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04", "2019-04-05"],
     ["2019-03-29", "2019-04-01", "2019-04-02", "2019-04-03", "2019-04-04"]),
]


@pytest.mark.parametrize("params, nights, days", JOIN_2019)
def test_pre_release_five_session_run_ups_join_or_split_around_another_release(params, nights, days):
    p = flat("2019-03-25", "2019-04-18")
    assert run_up_expected(p, params["reports"], params["lead"], params["exit"]) == (nights, days)
    wn, wd = run_up(**params).weights(p)
    check_daily((wn, wd), p, "SPY", nights, days, str(params))
    n_trades = len(runs(segments(wn, wd, "SPY")))
    assert n_trades == {("open", 5): 1, ("close", 5): 2, ("open", 1): 2, ("close", 1): 2}[(params["exit"], params["lead"])]


def test_pre_release_first_trade_of_the_calendar():
    # S04 l.114-116: "The calendar starts with the release of 1994-02-04, so the first trade buys at the close
    # of 1994-02-02. The SPY test starts on 1993-01-29 and holds nothing in 1993." (S08 l.94: as in S04.)
    # Releases: EMPSIT 1994-02-04 (P 02-03), CPI 1994-02-17 (P 02-16).
    p = flat("1993-01-29", "1994-02-28")
    check_daily(run_up(**S04).weights(p), p, "SPY", ["1994-02-03", "1994-02-04", "1994-02-16", "1994-02-17"],
                ["1994-02-03", "1994-02-16"], "S04 1994")
    check_daily(run_up(**S08).weights(p), p, "SPY", ["1994-02-03", "1994-02-16"], ["1994-02-03", "1994-02-16"], "S08 1994")


def test_pre_release_moved_releases_are_left_out_and_unknown_ones_kept():
    # S04 l.87-89: "the rows ... whose `scheduled` value is not 0 ... Rows with `scheduled` 0 (13 delayed or
    # moved releases) are left out." Q4 2013: 10-22, 10-30, 11-08 and 11-20 have scheduled 0; 12-06 (EMPSIT)
    # and 12-17 (CPI) have an empty value and are kept.
    p = flat("2013-10-01", "2013-12-31")
    check_daily(run_up(**S08).weights(p), p, "SPY", ["2013-12-05", "2013-12-16"], ["2013-12-05", "2013-12-16"], "S08 2013")
    check_daily(run_up(**S04).weights(p), p, "SPY", ["2013-12-05", "2013-12-06", "2013-12-16", "2013-12-17"],
                ["2013-12-05", "2013-12-16"], "S04 2013")


def test_pre_release_holds_the_session_before_a_release_that_comes_after_the_panel():
    # S04 l.93 and l.98: P(D) is defined from the calendar date D, whether or not D's session is on the panel.
    # A panel that ends on Monday 2021-04-12, the session before Tuesday's CPI, holds that session (the live
    # case: the number is tomorrow).
    p = flat("2021-03-22", "2021-04-12")
    check_daily(run_up(**S08).weights(p), p, "SPY", ["2021-04-01", "2021-04-12"], ["2021-04-01", "2021-04-12"], "S08 end")
    check_daily(run_up(**S04).weights(p), p, "SPY", ["2021-04-01", "2021-04-05", "2021-04-12"],
                ["2021-04-01", "2021-04-12"], "S04 end")


def test_pre_release_counts_over_1994_to_2021():
    # S04 l.170 and S08 l.133: "662 run-ups from February 1994 to December 2021". No two releases of the real
    # calendar fall on consecutive sessions, so with lead 1 each is one held session; S04 adds 662 release
    # nights (the ten Good Friday ones on the Monday after: S04 l.160-162).
    p = flat("1993-01-29", "2021-12-31")
    wn, wd = run_up(**S08).weights(p)
    assert len(held(wd, "SPY")) == 662 and len(held(wn, "SPY")) == 662
    wn, wd = run_up(**S04).weights(p)
    assert len(held(wd, "SPY")) == 662 and len(held(wn, "SPY")) == 1324
    assert len(runs(segments(wn, wd, "SPY"))) == 662
    for monday in ("1994-04-04", "2010-04-05", "2015-04-06", "2021-04-05"):     # after Good Friday releases
        assert wn["SPY"].loc[monday] == 1.0 and wd["SPY"].loc[monday] == 0.0, monday


@pytest.mark.parametrize("params", [S04, S08, {**S04, "lead": 5}, {**S08, "lead": 5},
                                    {**S04, "reports": "EMPSIT"}, {**S08, "reports": "EMPSIT"},
                                    {**S04, "reports": "CPI"}])
def test_pre_release_matches_the_draft_over_the_whole_history(params):
    # S04 l.81-109 and S08 l.74-92 against the plain-code version, 1993-01-29 to 2026-10-30 (the rows with
    # scheduled 0 in 2025 and 2026 included).
    p = flat("1993-01-29", "2026-10-30")
    nights, days = run_up_expected(p, params["reports"], params["lead"], params["exit"])
    wn, wd = run_up(**params).weights(p)
    check_daily((wn, wd), p, "SPY", nights, days, str(params))


def test_pre_release_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # S04 l.111-112: "Calendar only. Every order ... is fixed by the calendar, so the rule is strict." (S08 l.94)
    p = flat("2021-03-01", "2021-05-14")
    for params in (S04, S08, {**S04, "lead": 5}, {**S08, "reports": "EMPSIT"}):
        rule = run_up(**params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == [], params


def test_pre_release_consecutive_and_weekend_releases_on_a_hand_written_calendar(own_calendar):
    # Cases the real calendar does not contain, on a calendar written for this test (1993 has no real rows):
    #   CPI Thursday 1993-03-11 and payrolls Friday 03-12: P(03-12) = 03-11 = N(03-11);
    #   payrolls on Saturday 1993-05-08: P = Friday 05-07, N = Monday 05-10 (S04 l.93-95);
    #   payrolls 1993-06-04 with scheduled 0 (left out) and CPI 1993-06-15 with an empty value (kept).
    own_calendar([("1993-07-07", 1)],
                 [("1993-03-11", "CPI", 1), ("1993-03-12", "EMPSIT", 1), ("1993-05-08", "EMPSIT", 1),
                  ("1993-06-04", "EMPSIT", 0), ("1993-06-15", "CPI", None)])
    p = flat("1993-03-01", "1993-06-30")
    # S08 l.86-89: "If P is itself the release session of another report in the set ..., night[P] holds that
    # other number and is left out: the fund is bought in the opening auction of P instead and sold at its
    # close." So 03-11: day only.
    wn, wd = run_up(**S08).weights(p)
    check_daily((wn, wd), p, "SPY", ["1993-03-10", "1993-05-07", "1993-06-14"],
                ["1993-03-10", "1993-03-11", "1993-05-07", "1993-06-14"], "S08 own calendar")
    assert [n for _, n in runs(segments(wn, wd, "SPY"))] == [2, 1, 2, 2]
    # S04 l.101-108: "Held segments that join (for example a run-up that ends on the session right after another
    # release) form one trade": night[03-10] to night[03-12] in one piece.
    wn, wd = run_up(**S04).weights(p)
    check_daily((wn, wd), p, "SPY", ["1993-03-10", "1993-03-11", "1993-03-12", "1993-05-07", "1993-05-10",
                                     "1993-06-14", "1993-06-15"],
                ["1993-03-10", "1993-03-11", "1993-05-07", "1993-06-14"], "S04 own calendar")
    assert [n for _, n in runs(segments(wn, wd, "SPY"))] == [5, 3, 3]
    # S08 l.80-81: night[s] is left out only when "s is not N(D') for any release D' in the set". With payrolls
    # only, CPI's 03-11 is not a release of the set, so night[03-11] (the run-up night before Friday's payrolls)
    # is held.
    check_daily(run_up(**{**S08, "reports": "EMPSIT"}).weights(p), p, "SPY", ["1993-03-11", "1993-05-07"],
                ["1993-03-11", "1993-05-07"], "S08 payrolls only, own calendar")
    check_daily(run_up(**{**S04, "reports": "EMPSIT"}).weights(p), p, "SPY",
                ["1993-03-11", "1993-03-12", "1993-05-07", "1993-05-10"], ["1993-03-11", "1993-05-07"],
                "S04 payrolls only, own calendar")


def ordinary(panel: Panel, reports: str, lead: int) -> set:
    """S04 l.145-147: "not a CPI or Employment Situation release session N(D) (any row with `scheduled` not 0,
    whatever `reports` is), not in any run-up R(D) of the run's own calendar, and not a scheduled FOMC
    announcement session." (S08 l.116-118: the same.)"""
    lo, hi = panel.sessions[0] - pd.Timedelta(days=40), panel.sessions[-1] + pd.Timedelta(days=40)
    bad = set(fomc_days())
    for D in release_days(("CPI", "EMPSIT")):
        if lo <= D <= hi:
            bad.add(on_or_after(D))
    for D in release_days(tuple(reports.split(","))):
        if lo <= D <= hi:
            i = CAL.searchsorted(D, side="left")
            bad |= set(CAL[max(i - lead, 0):i])
    return {s for s in panel.sessions if s not in bad}


@pytest.mark.parametrize("params, every_trade_fits", [
    (S04, True), (S08, True), ({**S04, "reports": "EMPSIT"}, True), ({**S08, "reports": "EMPSIT"}, True),
    ({**S04, "lead": 5}, False), ({**S08, "lead": 5}, False),
])
def test_pre_release_twin_moves_each_trade_to_ordinary_sessions_of_the_same_year(params, every_trade_fits):
    # S04 l.143-150: "A trade is a run of consecutive held segments ... For each strategy trade, a twin places the
    # identical sequence of segments at a start session drawn uniformly without replacement from the same
    # calendar year, among the starts for which every session the placed trade touches is ordinary ... Twin
    # trades may not overlap or touch one another; a draw that would is redrawn (at most 100 tries; if none
    # fits, that twin skips the trade ...). A neighbour's twins use that neighbour's own calendar and trade
    # shapes." S08 l.115-119: the same for S08.
    # Checked on 2019-2020: the twin's trades have the strategy's shapes (night or day first, length) year by
    # year; every session they hold is ordinary; they never touch (touching trades would merge into a longer
    # run, a shape the strategy does not have). Five-session run-ups leave few ordinary stretches long enough,
    # so there a twin may skip trades, but never add one.
    p = flat("2019-01-02", "2020-12-31")
    rule = run_up(**params)
    wn, wd = rule.weights(p)
    want = Counter((p.sessions[a // 2].year, a % 2, n) for a, n in runs(segments(wn, wd, "SPY")))
    ok = ordinary(p, params["reports"], params["lead"])
    for seed in range(40):
        tn, td = rule.null_weights(p, rng(seed))
        seq = segments(tn, td, "SPY")
        assert set(np.unique(seq)) <= {0.0, 1.0}
        twin = runs(seq)
        got = Counter((p.sessions[a // 2].year, a % 2, n) for a, n in twin)
        if every_trade_fits:
            assert got == want, (seed, got - want, want - got)
        else:
            assert not (got - want), (seed, got - want)
        for r in twin:
            bad = [str(s.date()) for s in touched(p, r) if s not in ok]
            assert not bad, f"seed {seed}: a twin trade holds sessions that are not ordinary: {bad}"


@pytest.mark.parametrize("reports", ["CPI,EMPSIT", "EMPSIT"])
def test_s08_twin_draws_from_every_ordinary_session_of_the_year(reports):
    # S08 l.115-118: each trade (the night and day of one session) "is moved to a start drawn uniformly without
    # replacement from the same calendar year, among ordinary sessions: not a CPI or Employment Situation release
    # session, not in any run-up of the run's own calendar, and not a scheduled FOMC announcement session."
    # With payrolls only, the run's own calendar has no CPI run-ups, so the sessions before CPI releases are in
    # the pool (while CPI release sessions are not).
    p = flat("2019-01-02", "2019-12-31")
    rule = run_up(**{**S08, "reports": reports})
    pool = ordinary(p, reports, 1)
    cpi_eves = {before(D) for D in release_days(("CPI",)) if D.year == 2019} & set(p.sessions)
    if reports == "EMPSIT":
        assert len(cpi_eves & pool) >= 8
    else:
        assert not cpi_eves & pool
    seen = Counter()
    n_twins = 250
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        seen.update(p.sessions[a // 2] for a, n in runs(segments(tn, td, "SPY")))
    n = 24 if reports == "CPI,EMPSIT" else 12
    assert enough_coverage(set(seen), pool, n, n_twins), \
        (sorted(str(x.date()) for x in set(seen) - pool), sorted(str(x.date()) for x in pool - set(seen)))


# =================================================================================== S05
# sector_52_week_high: the three sector funds nearest their 52-week highs, overlapping six-month cohorts.
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]            # S05 l.10-19
S05 = {"sectors": SECTORS, "top": 3, "lookback": 252, "hold_months": 6}            # S05 l.9-22
T1, T2, T3 = SECTORS[0:3], SECTORS[3:6], SECTORS[6:9]


def sector_panel(sess, raw_close: pd.DataFrame, raw_high: pd.DataFrame, factor: pd.DataFrame | None = None) -> Panel:
    """Nine sector funds plus SPY (the benchmark, flat). The stored prices are the raw ones times the
    dividend factor adj_close / close (CONVENTIONS.md, Data), so h x raw_c / c is the raw high (S05 l.83-86)."""
    f = factor if factor is not None else pd.DataFrame(1.0, index=sess, columns=raw_close.columns)
    c, h = raw_close * f, raw_high * f
    o = c.shift(1).fillna(c.iloc[0])
    fields = {"o": o, "h": h, "l": np.minimum(o, c) * 0.995, "c": c,
              "v": pd.DataFrame(1e6, index=sess, columns=c.columns), "raw_o": o / f, "raw_c": raw_close}
    for k in fields:
        fields[k] = fields[k].copy()
        fields[k]["SPY"] = 100.0 if k != "v" else 1e6
    return Panel(sess, fields, {"RF": pd.Series(0.0, index=sess), "VIX": pd.Series(20.0, index=sess)})


# The hand-built year, lookback 5 (the parameter is the window in sessions, S05 l.80): every close is 100;
# in each month the funds to be picked have their raw high at the close (nearness 1) and the others a higher
# high (nearness 1 / (1 + a), all different), so the pick at each month-end is known. June ties four funds at
# 1: "Ties are broken by the order of the `sectors` list" (S05 l.91), so June picks XLB, XLE and XLF.
PICKS_2019 = {1: T1, 2: T2, 3: T3, 4: T1, 5: T2, 6: ["XLB", "XLE", "XLF", "XLI"], 7: T3, 8: T1, 9: T2, 10: T3,
              11: T1, 12: T2}


def picks_panel(picks=PICKS_2019, start="2019-01-02", end="2019-12-31") -> Panel:
    sess = cal.sessions(start, end)
    close = pd.DataFrame(100.0, index=sess, columns=SECTORS)
    high = close.copy()
    for month, top in picks.items():
        rows = sess.month == month
        others = [s for s in SECTORS if s not in top]
        for rank, s in enumerate(others):
            high.loc[rows, s] = 100.0 * (1.0 + 0.01 * (rank + 1))
    return sector_panel(sess, close, high)


def sector_picks(panel: Panel, top: int, lookback: int, order=SECTORS) -> dict:
    """S05 l.88-92 as plain code: {month-end session: the picked funds}; no entry when any N_i is undefined.
    Ties go to the fund that comes first in `order` (the `sectors` parameter)."""
    order = list(order)
    sess = panel.sessions
    rc = panel.fields["raw_c"][order]
    rh = panel.fields["h"][order] * rc / panel.fields["c"][order]
    ends = np.flatnonzero(cal.month_positions(sess)["from_end"].to_numpy() == 1)
    out = {}
    for t in ends:
        if t < lookback - 1:
            continue
        win, close = rh.iloc[t - lookback + 1:t + 1], rc.iloc[t]
        if win.isna().to_numpy().any() or close.isna().to_numpy().any():
            continue
        N = (close / win.max()).to_numpy()
        ranked = sorted(range(len(order)), key=lambda i: (-N[i], i))[:top]
        out[sess[t]] = [order[i] for i in ranked]
    return out


def cohort_weights(panel: Panel, picks: dict, top: int, hold: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """S05 l.94-103 as plain code: the pick made at the close of month M is held from the opening auction of
    the first session of M+1 to the opening auction of the first session of M+1+hold, with 1 / (hold x top)
    of capital in each of its funds."""
    sess = panel.sessions
    months = sess.to_period("M")
    first = {m: int(np.flatnonzero(months == m)[0]) for m in months.unique()}
    T = len(sess)
    wn, wd = np.zeros((T, len(SECTORS))), np.zeros((T, len(SECTORS)))
    for t, funds in picks.items():
        M_ = pd.Timestamp(t).to_period("M")
        if M_ + 1 not in first:
            continue
        a = first[M_ + 1]
        b = first.get(M_ + 1 + hold, T)
        for f in funds:
            j = SECTORS.index(f)
            wd[a:b, j] += 1.0 / (hold * top)                   # day[first of M+1] ... day[last before M+1+hold]
            wn[a + 1:b + 1, j] += 1.0 / (hold * top)           # night[after first of M+1] ... night[first of M+1+hold]
    return pd.DataFrame(wn, index=sess, columns=SECTORS), pd.DataFrame(wd, index=sess, columns=SECTORS)


def check_sectors(out, want, label=""):
    wn, wd = out
    for got, exp, part in ((wn, want[0], "night"), (wd, want[1], "day")):
        assert got.index.equals(exp.index), label
        g = got.reindex(columns=SECTORS).to_numpy(dtype=float)
        bad = ~np.isclose(g, exp.to_numpy(float), rtol=0.0, atol=1e-12)
        if bad.any():
            i, j = np.argwhere(bad)[0]
            raise AssertionError(f"{label}: {part} weight of {SECTORS[j]} on {exp.index[i].date()} is {g[i, j]}, "
                                 f"want {exp.iloc[i, j]} (first of {int(bad.sum())} differences)")


def test_s05_cohorts_weights_and_tie_break_on_a_hand_built_year():
    # S05 l.88-92 (nearness, pick, ties by list order), l.94-97 (a cohort is held from the opening auction of
    # the first session of M+1 to the opening auction of the first session of M+1+hold_months), l.99-103 (each
    # fund in a cohort weighs 1/18; a fund's weight is the number of live cohorts holding it times 1/18; while
    # fewer than six cohorts exist the missing ones are cash).
    p = picks_panel()
    picks = sector_picks(p, 3, 5)
    assert picks[d("2019-06-28")] == ["XLB", "XLE", "XLF"]                 # the four-way tie, by list order
    assert [picks[t] for t in sorted(picks)] == [T1, T2, T3, T1, T2, T1, T3, T1, T2, T3, T1, T2]
    out = daily("sector_52_week_high", **{**S05, "lookback": 5}).weights(p)
    check_sectors(out, cohort_weights(p, picks, 3, 6), "S05 lookback 5")
    wn, wd = (w.reindex(columns=SECTORS) for w in out)
    w18 = lambda row: [round(x * 18, 9) for x in row]                       # noqa: E731
    # Worked out by hand. Night of Fri 02-01: nothing yet; its day: January's pick (T1) at 1/18 each.
    assert w18(wn.loc["2019-02-01"]) == [0] * 9 and w18(wd.loc["2019-02-01"]) == [1, 1, 1, 0, 0, 0, 0, 0, 0]
    # 03-01: the night still has only January's cohort; the day adds February's (T2).
    assert w18(wn.loc["2019-03-01"]) == [1, 1, 1, 0, 0, 0, 0, 0, 0]
    assert w18(wd.loc["2019-03-01"]) == [1, 1, 1, 1, 1, 1, 0, 0, 0]
    # Day of 07-01: the six cohorts January to June: T1, T2, T3, T1, T2, T1 -> 3, 2 and 1 eighteenths; total 1.
    assert w18(wd.loc["2019-07-01"]) == [3, 3, 3, 2, 2, 2, 1, 1, 1]
    assert w18(wd.loc["2019-07-15"]) == w18(wd.loc["2019-07-01"])          # unchanged inside the month
    # 08-01: January's cohort is sold in that opening auction: the night still has January to June, the day
    # February to July (T2, T3, T1, T2, T1, T3).
    assert w18(wn.loc["2019-08-01"]) == [3, 3, 3, 2, 2, 2, 1, 1, 1]
    assert w18(wd.loc["2019-08-01"]) == [2] * 9
    # Day of 12-02: June to November: T1, T3, T1, T2, T3, T1.
    assert w18(wd.loc["2019-12-02"]) == [3, 3, 3, 1, 1, 1, 2, 2, 2]
    for w in out:                                                           # the benchmark is never held
        assert "SPY" not in w.columns or not w["SPY"].abs().sum()


def test_s05_ties_follow_the_order_of_the_sectors_parameter():
    # S05 l.91: "Ties are broken by the order of the `sectors` list." With the list given in reverse, June's four-
    # way tie (XLB, XLE, XLF and XLI at nearness 1) goes to XLI, XLF and XLE; with top 2, each month's tied triple
    # gives its last two funds of the usual order (XLF and XLE for T1).
    p = picks_panel()
    rev = SECTORS[::-1]
    picks = sector_picks(p, 3, 5, order=rev)
    assert sorted(picks[d("2019-06-28")]) == ["XLE", "XLF", "XLI"]
    check_sectors(daily("sector_52_week_high", **{**S05, "sectors": rev, "lookback": 5}).weights(p),
                  cohort_weights(p, picks, 3, 6), "S05 reversed list")
    picks = sector_picks(p, 2, 5, order=rev)
    assert sorted(picks[d("2019-01-31")]) == ["XLE", "XLF"]
    check_sectors(daily("sector_52_week_high", **{**S05, "sectors": rev, "lookback": 5, "top": 2}).weights(p),
                  cohort_weights(p, picks, 2, 6), "S05 reversed list, top 2")


def test_s05_a_missing_month_end_close_means_no_pick():
    # S05 l.89: "N_i is defined only if all 252 highs and the close exist"; l.117: "A fund with a missing close
    # ... has no N_i that month." XLP's close of 2019-02-28, February's month-end, is missing.
    p = picks_panel(start="2019-01-02", end="2019-05-31")
    for name in ("c", "raw_c"):
        p.fields[name].loc[d("2019-02-28"), "XLP"] = np.nan
    picks = sector_picks(p, 3, 5)
    assert d("2019-02-28") not in picks and len(picks) == 4
    check_sectors(daily("sector_52_week_high", **{**S05, "lookback": 5}).weights(p), cohort_weights(p, picks, 3, 6),
                  "S05 missing close")


def test_s05_neighbours_top_two_and_three_months():
    # S05 l.30-35: "top 2" and "each month's pick held three months"; S05 l.99-100: each cohort carries
    # 1 / hold_months of capital split equally among its `top` funds (1/12 and 1/9 here).
    p = picks_panel()
    check_sectors(daily("sector_52_week_high", **{**S05, "lookback": 5, "top": 2}).weights(p),
                  cohort_weights(p, sector_picks(p, 2, 5), 2, 6), "S05 top 2")
    out = daily("sector_52_week_high", **{**S05, "lookback": 5, "hold_months": 3}).weights(p)
    check_sectors(out, cohort_weights(p, sector_picks(p, 3, 5), 3, 3), "S05 hold 3")
    wn, wd = (w.reindex(columns=SECTORS) for w in out)
    # Day of 07-01 with three-month cohorts: April, May, June = T1, T2, T1; its night: March, April, May.
    assert [round(x * 9, 9) for x in wd.loc["2019-07-01"]] == [2, 2, 2, 1, 1, 1, 0, 0, 0]
    assert [round(x * 9, 9) for x in wn.loc["2019-07-01"]] == [1] * 9
    # Top 2 on the day of 07-01: XLB, XLE three times (January, April, June), XLI, XLK twice, XLU, XLV once.
    wd2 = daily("sector_52_week_high", **{**S05, "lookback": 5, "top": 2}).weights(p)[1].reindex(columns=SECTORS)
    assert [round(x * 12, 9) for x in wd2.loc["2019-07-01"]] == [3, 3, 0, 2, 2, 0, 1, 1, 0]


def test_s05_the_signal_uses_raw_prices_so_an_ex_dividend_drop_counts():
    # S05 l.83-86: "The daily file's `close` and `high`, which are split-adjusted but not dividend-adjusted ...
    # the raw high is h x raw_c / c on the same session." S05 l.113: "The signal ignores dividends on purpose:
    # an ex-dividend drop lowers the raw close, as it does on a chart."
    # Lookback 5, January 2019's month-end (window 01-25 to 01-31). XLB and XLE sit at their highs (N = 1);
    # XLF and the other funds have N = 0.99 except XLU, which goes ex-dividend (2.00) on 01-29: its raw close
    # drops from 100 to 98 and its raw high before that was 100, so N = 0.98, the lowest. On dividend-adjusted
    # prices XLU would be flat at its high (N = 1) and would be picked third, ahead of XLF.
    sess = cal.sessions("2019-01-02", "2019-02-28")
    close = pd.DataFrame(100.0, index=sess, columns=SECTORS)
    high = pd.DataFrame(100.0 / 0.99, index=sess, columns=SECTORS)
    high[["XLB", "XLE"]] = 100.0
    after = sess >= d("2019-01-29")
    close.loc[after, "XLU"] = 98.0
    high["XLU"] = close["XLU"]
    factor = pd.DataFrame(1.0, index=sess, columns=SECTORS)
    factor.loc[~after, "XLU"] = 0.98                              # adj_close / close before the ex-date
    p = sector_panel(sess, close, high, factor)
    assert np.allclose(p.fields["c"]["XLU"], 98.0)                # flat on dividend-adjusted prices
    wn, wd = daily("sector_52_week_high", **{**S05, "lookback": 5}).weights(p)
    assert [round(x * 18, 9) for x in wd.reindex(columns=SECTORS).loc["2019-02-01"]] == [1, 1, 1, 0, 0, 0, 0, 0, 0]


def test_s05_no_pick_in_a_month_with_a_missing_high_and_none_before_the_window_fills():
    # S05 l.89: "N_i is defined only if all 252 highs and the close exist"; l.91-92: "If any fund's N_i is
    # undefined, there is no pick that month"; l.117-118: "A fund with a missing close or high in its window
    # has no N_i that month." XLK's high of 2019-02-26 (inside February's 5-session window) is missing, so
    # February's cohort is cash: on 03-01 only January's T1 is held.
    p = picks_panel(start="2019-01-02", end="2019-05-31")
    p.fields["h"].loc[d("2019-02-26"), "XLK"] = np.nan
    picks = sector_picks(p, 3, 5)
    assert d("2019-02-28") not in picks and d("2019-03-29") in picks
    out = daily("sector_52_week_high", **{**S05, "lookback": 5}).weights(p)
    check_sectors(out, cohort_weights(p, picks, 3, 6), "S05 missing high")
    assert [round(x * 18, 9) for x in out[1].reindex(columns=SECTORS).loc["2019-03-01"]] == [1, 1, 1, 0, 0, 0, 0, 0, 0]
    # S05 l.108-110: "The first pick is at the first month-end with 252 sessions of history". With a 25-session
    # window, January 2019's month-end (21 sessions in) has no pick; February's is the first.
    constant = {m: T1 for m in range(1, 13)}
    p = picks_panel(constant, "2019-01-02", "2019-06-28")
    out = daily("sector_52_week_high", **{**S05, "lookback": 25}).weights(p)
    picks = sector_picks(p, 3, 25)
    assert min(picks) == d("2019-02-28")
    check_sectors(out, cohort_weights(p, picks, 3, 6), "S05 lookback 25")
    assert out[1].reindex(columns=SECTORS).loc[:"2019-02-28"].to_numpy().sum() == 0


def test_s05_baseline_on_random_prices_and_weights_change_only_at_the_first_session_of_a_month():
    # S05 l.88-103 with the baseline 252-session window, on random raw prices with dividends and a missing
    # high, against the plain-code version. S05 l.101-102: "Weights change only at the opening auction of the
    # first session of a month." One missing high (XLV, 2017-12-12) leaves every month-end whose 252 sessions
    # contain it without a pick (S05 l.89 and l.91-92): December 2017 to November 2018.
    sess = cal.sessions("2016-11-01", "2019-12-31")
    g = rng(21)
    raw = pd.DataFrame(100.0 * np.cumprod(1 + g.normal(0.0003, 0.011, (len(sess), 9)), axis=0), index=sess,
                       columns=SECTORS)
    high = raw * (1 + np.abs(g.normal(0, 0.006, raw.shape)))
    factor = pd.DataFrame(np.cumprod(np.where(g.random(raw.shape) < 0.012, 1.006, 1.0)[::-1], axis=0)[::-1],
                          index=sess, columns=SECTORS)
    factor = factor / factor.iloc[-1]
    factor = 1.0 / factor                                        # below 1 before each ex-date, 1 at the end
    p = sector_panel(sess, raw, high, factor)
    p.fields["h"].loc[d("2017-12-12"), "XLV"] = np.nan
    picks = sector_picks(p, 3, 252)
    assert d("2018-03-29") not in picks and d("2018-11-30") not in picks and d("2018-12-31") in picks
    assert len(picks) >= 10
    out = daily("sector_52_week_high", **S05).weights(p)
    check_sectors(out, cohort_weights(p, picks, 3, 6), "S05 baseline")
    seq = np.empty((2 * len(sess), 9))
    seq[0::2], seq[1::2] = out[0].reindex(columns=SECTORS).to_numpy(), out[1].reindex(columns=SECTORS).to_numpy()
    change = np.flatnonzero(np.abs(np.diff(seq, axis=0)).sum(axis=1) > 1e-12) + 1
    firsts = set(np.flatnonzero(cal.month_positions(sess)["from_start"].to_numpy() == 1))
    assert all(i % 2 == 1 and i // 2 in firsts for i in change), "a weight changed away from a month's first open"


def test_s05_is_strict_and_passes_the_look_ahead_test():
    # S05 l.105-106: "Strict: decided after the month-end close, from that close and earlier highs, and traded
    # at the next opening auction." Tried at every month's last and first sessions and their neighbours, and at
    # a sample of the rest.
    p = picks_panel(start="2019-01-02", end="2019-08-30")
    rule = daily("sector_52_week_high", **{**S05, "lookback": 5})
    assert not getattr(rule, "near_close_proxy", False)
    mp = cal.month_positions(p.sessions)
    edge = np.flatnonzero((mp["from_end"].to_numpy() <= 2) | (mp["from_start"].to_numpy() <= 2))
    others = rng(1).choice(np.setdiff1d(np.arange(1, len(p.sessions)), edge), size=25, replace=False)
    assert daily_lookahead(rule, p, positions=sorted(set(edge[edge > 0]) | set(others))) == []
    # and the lab's own test on the baseline window (needs a longer panel)
    q = picks_panel({m: T1 if m % 2 else T2 for m in range(1, 13)}, "2018-01-02", "2019-12-31")
    assert daily_leak.check(daily("sector_52_week_high", **S05), q)["ok"]


def test_s05_twin_picks_random_funds_and_keeps_the_schedule():
    # S05 l.136-139: "Each twin replaces every month's pick with `top` funds drawn uniformly at random without
    # replacement from the nine, and keeps everything else: the cohorts, the six-month holding, the weights and
    # the rebalancing dates." Each twin's picks are rebuilt from its weights (on the first session of month X the
    # day weights minus the night weights are the new cohort minus the one that ends that morning), checked to
    # be three different funds each month the strategy picks, and the twin must equal those picks held the
    # rule's way. Over many twins each fund is picked a third of the time.
    p = picks_panel()
    rule = daily("sector_52_week_high", **{**S05, "lookback": 5})
    months = p.sessions.to_period("M")
    real = {t: v for t, v in sector_picks(p, 3, 5).items() if t.to_period("M") + 1 in set(months)}
    firsts = [int(np.flatnonzero(months == m)[0]) for m in months.unique()]
    count = Counter()
    for seed in range(40):
        tn, td = (w.reindex(columns=SECTORS) for w in rule.null_weights(p, rng(seed)))
        cohorts, rebuilt = {}, {}
        for i in firsts:
            X = p.sessions[i].to_period("M")
            delta = (td.iloc[i] - tn.iloc[i]).to_numpy() * 18 + cohorts.get(X - 7, np.zeros(9))
            assert np.allclose(delta, np.rint(delta), atol=1e-9), (seed, str(X), delta)
            cohorts[X - 1] = np.rint(delta)
        for t in real:
            vec = cohorts.get(t.to_period("M"))
            assert vec is not None and set(np.unique(vec)) <= {0.0, 1.0} and vec.sum() == 3, (seed, t, vec)
            rebuilt[t] = [SECTORS[j] for j in np.flatnonzero(vec)]
            count.update(rebuilt[t])
        check_sectors((tn, td), cohort_weights(p, rebuilt, 3, 6), f"S05 twin seed {seed}")
    total = 40 * len(real)
    for f in SECTORS:
        assert abs(count[f] / total - 1 / 3) < 0.09, (f, count[f], total)


# =================================================================================== S06
# pre_fomc_bond: TLT over the session before each scheduled FOMC announcement.
S06 = {"symbol": "TLT", "exit": "close"}                                          # S06 l.8-11
A_2019 = ["2019-01-30", "2019-03-20", "2019-05-01", "2019-06-19", "2019-07-31", "2019-09-18", "2019-10-30",
          "2019-12-11"]
EVE_2019 = ["2019-01-29", "2019-03-19", "2019-04-30", "2019-06-18", "2019-07-30", "2019-09-17", "2019-10-29",
            "2019-12-10"]


def test_s06_holds_the_session_before_each_announcement():
    # S06 l.75-76 (exit close): "the weight of night[A-1] and of day[A-1] is 1. The fund is bought in the closing
    # auction of A-2 and sold in the closing auction of A-1." S06 l.78-79 (exit open): "also night[A] = 1."
    # 2019's announcements and the sessions before them (the unscheduled 10-11 has scheduled 0 and is not one).
    assert [str(x.date()) for x in fomc_days() if x.year == 2019] == A_2019
    p = flat("2019-01-02", "2019-12-31", symbols=("TLT", "IEF"))
    check_daily(daily("pre_fomc_bond", **S06).weights(p), p, "TLT", EVE_2019, EVE_2019, "S06 close")
    check_daily(daily("pre_fomc_bond", symbol="TLT", exit="open").weights(p), p, "TLT", sorted(EVE_2019 + A_2019),
                EVE_2019, "S06 open")
    rule = daily("pre_fomc_bond", symbol="IEF", exit="close")                     # S06 l.20-22
    assert set(rule.symbols) == {"IEF"}
    check_daily(rule.weights(p), p, "IEF", EVE_2019, EVE_2019, "S06 IEF")


def test_s06_first_trade_count_and_the_live_case():
    # S06 l.83-84: "TLT and IEF start on 2002-07-30; the first trade is before the announcement of 2002-08-13."
    # S06 l.123: "155 trades". And a panel that ends on the session before an announcement holds that session
    # (A-1 is defined from A, whether or not A is on the panel).
    p = flat("2002-07-30", "2021-12-31", symbols=("TLT",))
    wn, wd = daily("pre_fomc_bond", **S06).weights(p)
    eves = [str(step(A, -1).date()) for A in fomc_days() if p.sessions[0] < A <= p.sessions[-1]]
    assert len(eves) == 155 and eves[0] == "2002-08-12"
    check_daily((wn, wd), p, "TLT", eves, eves, "S06 2002-2021")
    assert len(runs(segments(wn, wd, "TLT"))) == 155                    # S06 l.81: trades never touch
    wn, wd = daily("pre_fomc_bond", symbol="TLT", exit="open").weights(p)
    assert len(held(wn, "TLT")) == 310 and len(runs(segments(wn, wd, "TLT"))) == 155
    q = flat("2019-01-02", "2019-01-29", symbols=("TLT",))
    check_daily(daily("pre_fomc_bond", **S06).weights(q), q, "TLT", ["2019-01-29"], ["2019-01-29"], "S06 live")


def test_s06_twin_draws_each_years_sessions_from_that_year():
    # S06 l.103-105: "For each strategy trade (session A-1 in calendar year y), a twin holds the same segments on a
    # session s drawn ... from year y's ordinary sessions with the same month-end status". Two years: 2019 has 4
    # month-end trades and 4 others, 2020 one (04-28) and 6 others.
    p = flat("2019-01-02", "2020-12-31", symbols=("TLT",))
    mp = cal.month_positions(p.sessions)
    month_end = set(p.sessions[(mp["from_end"] <= 3).to_numpy()])
    eves = [step(A, -1) for A in fomc_days() if p.sessions[0] < A <= p.sessions[-1]]
    want = Counter((s.year, s in month_end) for s in eves)
    assert want == Counter({(2019, True): 4, (2019, False): 4, (2020, True): 1, (2020, False): 6})
    for exit_ in ("close", "open"):
        rule = daily("pre_fomc_bond", symbol="TLT", exit=exit_)
        for seed in range(40):
            tn, td = rule.null_weights(p, rng(seed))
            S = [d(x) for x in held(td, "TLT")]
            assert Counter((s.year, s in month_end) for s in S) == want, (exit_, seed)


def test_s06_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # S06 l.81: "Calendar only: strict." S06 l.93: "No price is read."
    p = flat("2019-01-02", "2019-05-10", symbols=("TLT",))
    for params in (S06, {"symbol": "TLT", "exit": "open"}):
        rule = daily("pre_fomc_bond", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []


@pytest.mark.parametrize("exit_", ["close", "open"])
def test_s06_twin_draws_ordinary_sessions_of_the_same_year_and_month_end_status(exit_):
    # S06 l.103-112: "For each strategy trade (session A-1 in calendar year y), a twin holds the same segments on
    # a session s drawn uniformly without replacement from year y's ordinary sessions with the same month-end
    # status: if A-1 is one of the last three sessions of its month ..., s is drawn from the last three sessions
    # of the months of year y; otherwise s is drawn from the other sessions of year y. Ordinary means: not an FOMC
    # announcement session, not the session before one, and not a scheduled CPI or Employment Situation release
    # session. For the `open` neighbour the twin holds night[s], day[s] and night[s+1], and s+1 must also be
    # ordinary."
    # 2019: A-1 is a month-end session for 01-29, 04-30, 07-30 and 10-29, and not for the other four.
    p = flat("2019-01-02", "2019-12-31", symbols=("TLT",))
    rule = daily("pre_fomc_bond", symbol="TLT", exit=exit_)
    mp = cal.month_positions(p.sessions)
    month_end = set(p.sessions[(mp["from_end"] <= 3).to_numpy()])
    assert {x for x in EVE_2019 if d(x) in month_end} == {"2019-01-29", "2019-04-30", "2019-07-30", "2019-10-29"}
    A = {a for a in fomc_days() if a <= CAL[-1]}
    eves = {step(a, -1) for a in A}
    releases = set(release_days(("CPI", "EMPSIT")))

    def is_ordinary(s):
        return s not in A and s not in eves and s not in releases

    pools = {flag: {s for s in p.sessions if (s in month_end) == flag and is_ordinary(s)
                    and (exit_ == "close" or is_ordinary(step(s, 1)))} for flag in (True, False)}
    # Either reading of "an FOMC announcement session" (scheduled ones only, or also the unscheduled 10-11) is
    # accepted; the session whose s+1 lies after the panel is not required either.
    optional = {d("2019-10-11"), d("2019-12-31")}
    seen = {True: Counter(), False: Counter()}
    n_twins = 400
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        S = [d(x) for x in held(td, "TLT")]
        assert len(S) == 8 and Counter(s in month_end for s in S) == Counter({True: 4, False: 4}), (seed, S)
        want_nights = set(S) if exit_ == "close" else set(S) | {step(s, 1) for s in S if step(s, 1) <= p.sessions[-1]}
        assert set(d(x) for x in held(tn, "TLT")) == want_nights, seed
        assert set(np.unique(tn["TLT"].to_numpy(float))) | set(np.unique(td["TLT"].to_numpy(float))) <= {0.0, 1.0}
        for s in S:
            assert s in pools[s in month_end] or s in optional, f"seed {seed}: {s.date()} is not ordinary"
            seen[s in month_end][s] += 1
    for flag in (True, False):
        assert enough_coverage(set(seen[flag]) - optional, pools[flag] - optional, 4, n_twins), \
            (flag, sorted(str(x.date()) for x in (pools[flag] - optional) - set(seen[flag])))


# =================================================================================== S07
# round_number_break: SPY for an hour after it crosses up through a multiple of $5.
S07 = {"symbol": "SPY", "grid": 5.0, "hold_minutes": 60, "last_entry_minute": 329}   # S07 l.8-14
S07_TEN = {**S07, "grid": 10.0}                                                     # S07 l.19-21
S07_TWO_HOURS = {**S07, "hold_minutes": 120, "last_entry_minute": 269}             # S07 l.22-25


def s07(**params):
    return minute_rule("round_number_break", **params)


def s07_oracle(panel: MinutePanel, sym="SPY", grid=5.0, hold=60, last_entry=329, offset=0.0) -> np.ndarray:
    """S07 l.80-102 as plain code (levels k x grid + offset)."""
    i = panel.symbols.index(sym)
    px = panel.px()[:, :, i]
    W = np.zeros((len(panel.days), M))
    for day in range(len(panel.days)):
        if panel.n_minutes[day] < M:                       # early close: no trade
            continue
        opened, last_held = set(), -1
        for m in range(2, last_entry + 1):
            if m - 1 <= last_held:                         # holding: crosses change nothing
                continue
            a, b = px[day, m - 2], px[day, m - 1]
            if not a < b:                                  # also false when either is missing
                continue
            ks = range(math.floor((a - offset) / grid), math.ceil((b - offset) / grid) + 1)
            fresh = [k for k in ks if a < k * grid + offset < b and k not in opened]
            if fresh:
                W[day, m:m + hold] = 1.0
                last_held = m + hold - 1
                opened.update(fresh)
    return W


def s07_sheet() -> Sheet:
    s = Sheet(20, price=397.5)
    days = {
        0: [(0, 399.5), (10, 400.5)],                     # crosses 400 at the end of minute 10
        1: [(0, 399.5), (10, 400.0), (11, 400.5)],        # a print exactly at 400: no break
        2: [(0, 399.5), (1, 400.5), (200, 398.0)],        # crosses at the end of minute 1; closes at 398
        3: [(0, 400.5)],                                  # opens above 400 (yesterday closed at 398): nothing today
        4: [(0, 399.5), (6, 400.5)],                      # bars only from minute 5 (see below)
        5: [(0, 400.5)],                                  # first trade at minute 5 opens 399.5, closes 400.5
        6: [(0, 397.5), (20, 399.5), (25, 400.5)],        # minutes 21-24 have no bar (see below)
        7: [(0, 399.5), (10, 400.5), (80, 399.5), (90, 400.5), (150, 404.5), (151, 405.5)],
        8: [(0, 399.5), (10, 400.5), (30, 404.5), (31, 405.5), (100, 404.5), (120, 405.5)],
        9: [(0, 399.5), (10, 400.5), (40, 404.5), (70, 405.5)],
        10: [(0, 399.5), (11, 405.5)],                    # one minute jumps through 400 and 405
        11: [(0, 399.5), (328, 400.5)],                   # crosses at the end of minute 328
        12: [(0, 399.5), (329, 400.5)],                   # crosses at the end of minute 329
        13: [(0, 399.5), (10, 400.5)],                    # an early close (see below)
        14: [(0, 400.5), (10, 399.5)],                    # falls through 400
        15: [(0, 399.5), (10, 400.5)],                    # the same as day 0, on another day
        16: [(0, 394.5), (10, 395.5)],                    # 395 = 79 x 5, not a multiple of 10
        17: [(0, 409.5), (10, 410.5)],                    # 410: a multiple of 5 and of 10
        18: [(0, 399.5), (268, 400.5)],                   # crosses at the end of minute 268
        19: [(0, 399.5), (269, 400.5)],                   # crosses at the end of minute 269
    }
    for day, pts in days.items():
        s.path(day, pts[0][1], steps(*pts))
    s.no_bar(4, range(0, 5))
    s.no_bar(5, range(0, 5))
    s.bar(5, 5, o=399.5, l=399.5)
    s.no_bar(6, range(21, 25))
    s.short(13)
    return s


# Expected holdings, as {day: [(first minute held, first minute no longer held)]}. Worked out from S07 l.83-91:
# a cross at the end of minute m-1 (P[m-2] < G < P[m-1]) buys at minute m and holds minutes m to m+59.
S07_WANT = {
    0: [(11, 71)],
    # 1: P[9] = 399.5 < 400 but P[10] = 400.0 is not above it; P[10] is not below it: no cross (l.83-85).
    2: [(2, 62)],             # entries from minute 2 (l.88); the fall at minute 200 is a cross down
    # 3: "Only today's prices are compared with the levels; nothing from earlier days is used" (l.80-81).
    4: [(7, 67)],             # P[5] = 399.5 < 400 < P[6] = 400.5: both prices exist (l.85-86)
    # 5: P[4] does not exist (no trade before minute 5), and the open of a bar is not a P (l.76-77): no cross.
    6: [(26, 86)],            # P[24] is 399.5 carried across the missing minutes (l.101-102)
    7: [(11, 71), (152, 212)],   # 400 again at minute 90: it opened a trade today already (l.89, l.95)
    8: [(11, 71), (121, 181)],   # 405 crossed at 31 while holding does not count; crossed again at 120 (l.93-95)
    9: [(11, 71)],            # 405 crossed at the end of minute 70, the last minute held: "no extension" (l.93)
    10: [(12, 72)],           # two levels in one minute: "only one trade can result" (l.86), weight 1 (l.108)
    11: [(329, 389)],         # entry at 329 = last_entry_minute; sold at the first price of minute 389 (l.88-91)
    # 12: entry would be at 330. 13: "Early-close days: no trade" (l.99). 14: only crosses up count.
    15: [(11, 71)],           # "no earlier trade today": every day starts afresh (l.89)
    16: [(11, 71)],
    17: [(11, 71)],
    18: [(269, 329)],
    19: [(270, 330)],
}
S07_TEN_WANT = {0: [(11, 71)], 2: [(2, 62)], 4: [(7, 67)], 6: [(26, 86)], 7: [(11, 71)], 8: [(11, 71)],
                9: [(11, 71)], 10: [(12, 72)], 11: [(329, 389)], 15: [(11, 71)], 17: [(11, 71)],
                18: [(269, 329)], 19: [(270, 330)]}
S07_TWO_HOURS_WANT = {0: [(11, 131)], 2: [(2, 122)], 4: [(7, 127)], 6: [(26, 146)], 7: [(11, 131), (152, 272)],
                      8: [(11, 131)], 9: [(11, 131)], 10: [(12, 132)], 15: [(11, 131)], 16: [(11, 131)],
                      17: [(11, 131)], 18: [(269, 389)]}


@pytest.mark.parametrize("params, want", [(S07, S07_WANT), (S07_TEN, S07_TEN_WANT), (S07_TWO_HOURS, S07_TWO_HOURS_WANT)])
def test_s07_hand_built_days(params, want):
    # S07 l.80-102; the $10 neighbour (l.19-21: only multiples of 10 are levels) and the two-hour neighbour
    # (l.22-25: hold 120, entries up to minute 269) on the same days. For the two-hour neighbour on day 8, the
    # crosses of 405 at minutes 31 and 120 both fall inside the first holding (minutes 11 to 130).
    p = s07_sheet().panel()
    oracle = s07_oracle(p, grid=params["grid"], hold=params["hold_minutes"], last_entry=params["last_entry_minute"])
    assert spans(oracle) == want                          # the plain-code version agrees with the hand work
    check_minutes(minutes_of(s07(**params), p), want, str(params))


def test_s07_has_no_stop_and_no_target():
    # S07 l.97: "No stop and no target: a fixed hold." Day 0 falls back through 400 to 396 at minute 30 and crosses
    # up again at minute 50 (while holding: nothing, l.93); day 1 runs to 404.9 and then falls to 399. Both hold
    # minutes 11 to 70 exactly.
    s = Sheet(2, price=397.5)
    s.path(0, 399.5, steps((0, 399.5), (10, 400.5), (30, 396.0), (50, 404.9)))
    s.path(1, 399.5, steps((0, 399.5), (10, 400.5), (20, 404.9), (40, 399.0)))
    p = s.panel()
    assert spans(s07_oracle(p)) == {0: [(11, 71)], 1: [(11, 71)]}
    check_minutes(minutes_of(s07(**S07), p), {0: [(11, 71)], 1: [(11, 71)]}, "fixed hold")


def test_s07_matches_the_draft_on_messy_random_days():
    # S07 l.80-102 against the plain-code version: random walks around $400 that cross $5 levels several times
    # a day, minutes without a trade, a late first trade and an early close.
    for seed in (1, 2):
        raw = random_minute_panel(n_days=14, symbols=("SPY",), start_price=400.0, vol=1e-3, missing=0.03, seed=seed,
                                  late_first={(3, 0): 25}, early_close={6: 210})
        p = with_known(raw)
        for params in (S07, S07_TEN, S07_TWO_HOURS):
            want = s07_oracle(p, grid=params["grid"], hold=params["hold_minutes"], last_entry=params["last_entry_minute"])
            assert len(runs(want.ravel())) >= 3
            check_minutes(minutes_of(s07(**params), p), spans(want), f"seed {seed} {params}")


def test_s07_passes_the_look_ahead_test():
    # S07 l.77-78: "The holding during minute m may use bars of minutes 0 to m-1 only"; l.110: "Last usable
    # minute of each input: m-1." The lab's look-ahead test tries every minute at which the weight changes.
    p = with_known(random_minute_panel(n_days=30, symbols=("SPY",), start_price=400.0, vol=8e-4, missing=0.02, seed=5,
                                       early_close={12: 210}))
    for params in (S07, S07_TEN, S07_TWO_HOURS):
        rule = s07(**params)
        assert minutes_of(rule, p).any()
        res = minute_leak.check(rule, p)
        assert res["ok"], res["failures"][:3]
        assert res["change_points_tested"] == res["change_points_total"] > 0


ALLOWED5 = {c for c in range(51, 450) if 10 <= c % 50 <= 40}     # S07 l.117-119: 248 offsets
ALLOWED10 = {c for c in range(51, 950) if 10 <= c % 50 <= 40}    # S07 l.120-121: the $10 neighbour


def test_s07_offset_sets_as_the_draft_counts_them():
    # S07 l.117-120: "offsets between 51 and 449 cents whose distance to the nearest multiple of 50 cents is at
    # least 10 cents (248 possible offsets) ... twin levels sit at least 51 cents from every multiple of $5 and
    # at least 10 cents from every whole or half dollar."
    assert len(ALLOWED5) == 248 and min(ALLOWED5) == 60 and max(ALLOWED5) == 440
    assert all(min(c % 50, 50 - c % 50) >= 10 for c in ALLOWED10) and len(ALLOWED10) == 558


def ramp_sheet(starts, early=()) -> Sheet:
    """Days whose last price rises one cent a minute from a half-cent price: P[m] = start + 0.01 m, so a level
    start - 0.005 + c/100 is crossed at the end of minute c - 100 x (start - 400.005) (whole cents)."""
    s = Sheet(len(starts), price=400.0)
    for day, start in enumerate(starts):
        s.path(day, start, start + 0.01 * np.arange(M))
    for day in early:
        s.short(day)
    return s


@pytest.mark.parametrize("params, starts, allowed, n_twins, distinct", [
    (S07, [400.005, 402.005, 400.005, 400.005], ALLOWED5, 300, 140),
    (S07_TEN, [400.005, 402.005, 405.005, 407.005, 400.005], ALLOWED10, 400, 220),
])
def test_s07_twin_runs_the_same_rule_on_one_non_round_offset(params, starts, allowed, n_twins, distinct):
    # S07 l.117-121: "Each twin draws one offset c, in whole cents, uniformly from the offsets ... It then runs the
    # identical rule, for the whole panel, on the levels G + c/100." On these ramps the level 400 + c/100 is crossed
    # at the end of minute c on a day starting at 400.005 (bought at c+1, if that is at most 329), at minute
    # c - 200 on one starting at 402.005, and so on: the entry minute shows c. Day 2 of the $5 panel is a 13:00
    # close (no trade, l.99) and the last day repeats the first: one offset for the whole panel means the same entry.
    early = (2,) if params is S07 else ()
    p = ramp_sheet(starts, early).panel()
    rule = s07(**params)
    assert not minutes_of(rule, p)[0].any()                # the round levels are never crossed on day 0
    view = p.for_rules()
    found = []
    for seed in range(n_twins):
        W = np.asarray(rule.null_weights(view, rng(seed)), dtype=float)[:, :, 0]
        assert set(np.unique(W)) <= {0.0, 1.0}
        got = spans(W)
        if early:
            assert not W[list(early)].any(), f"seed {seed}: a twin trades on an early-close day"
        cs = set()
        for day, pieces in got.items():
            assert len(pieces) == 1 and pieces[0][1] - pieces[0][0] == params["hold_minutes"], (seed, got)
            assert pieces[0][0] <= params["last_entry_minute"], (seed, got)
            cs.add(pieces[0][0] - 1 + int(round(100 * (starts[day] - 400.005))))
        assert len(cs) == 1, f"seed {seed}: the days show different offsets {sorted(cs)}"
        c = cs.pop()
        assert c in allowed, f"seed {seed}: offset {c} cents is not allowed"
        assert spans(W[-1:]) == spans(W[:1]), "the repeated day differs: the offset is not one for the whole panel"
        found.append(c)
    blocks = Counter(c // 50 for c in found)
    assert set(blocks) == {c // 50 for c in allowed}, blocks          # every block of allowed offsets is drawn
    assert len(set(found)) >= distinct, len(set(found))              # spread over the offsets, not a few of them
    per_block = np.array(list(blocks.values()), dtype=float)
    assert per_block.min() > 0.3 * per_block.mean() and per_block.max() < 2.0 * per_block.mean(), blocks


def test_s07_twin_is_the_identical_rule_on_messy_days():
    # S07 l.119: "It then runs the identical rule": on random days with missing minutes, a late first trade and an
    # early close, each twin equals the plain-code rule at one of the allowed offsets.
    raw = random_minute_panel(n_days=8, symbols=("SPY",), start_price=400.0, vol=8e-4, missing=0.03, seed=9,
                              late_first={(2, 0): 30}, early_close={5: 210})
    p = with_known(raw)
    rule = s07(**S07)
    candidates = {c: s07_oracle(p, offset=c / 100.0) for c in sorted(ALLOWED5)}
    for seed in range(3):
        W = np.asarray(rule.null_weights(p.for_rules(), rng(seed)), dtype=float)[:, :, 0]
        assert W.any()
        assert any(np.array_equal(W, V) for V in candidates.values()), f"seed {seed}: no allowed offset gives this twin"


def test_s07_twin_through_the_twin_test():
    # README gap 6: "null_weights gets the rules view of the panel, which is enough". The lab's twin test runs it.
    p = with_known(random_minute_panel(n_days=10, symbols=("SPY",), start_price=400.0, vol=8e-4, seed=3))
    rule = s07(**S07)
    W = rule.weights(p.for_rules())
    assert np.asarray(W).any()
    out = minute_twins.twin_test(W, p, None, "custom", n=20, null_weights=rule.null_weights)
    assert out["applicable"] and out["n_twins"] == 20


# =================================================================================== S09
# prior_day_low_bounce: SPY at its first touch of yesterday's low from above.
S09 = {"symbol": "SPY", "hold_minutes": 60, "last_entry_minute": 329, "stripe_sessions": 20}   # S09 l.8-13
S09_HALF_HOUR = {**S09, "hold_minutes": 30, "last_entry_minute": 359}                         # S09 l.19-22


def s09(**params):
    return minute_rule("prior_day_low_bounce", **params)


def s09_oracle(panel: MinutePanel, sym="SPY", hold=60, last_entry=329, stripe=20, shift=None, eps=0.0) -> np.ndarray:
    """S09 l.73-106 as plain code. shift = (s, u) puts the level at Y + s x u x R (the twin, l.118-121); eps moves
    both edges of the stripe (used to find decisions that sit on a tie)."""
    i = panel.symbols.index(sym)
    o, h, l = panel.o[:, :, i], panel.h[:, :, i], panel.l[:, :, i]
    px = panel.px()[:, :, i]
    n = panel.n_minutes
    D = len(n)
    flag = panel.known.get(EX + sym)
    flag = np.full(D, np.nan) if flag is None else np.asarray(flag, dtype=float)
    sf = panel.split_factor[:, i]
    full = n == M
    W = np.zeros((D, M))
    for day in range(1, D):
        # stand aside: early close; ex-dividend or split (flag 1, or NaN = not known); split_factor changed
        if not full[day] or flag[day] != 0 or sf[day] != sf[day - 1]:
            continue
        lows, highs = l[day - 1, :n[day - 1]], h[day - 1, :n[day - 1]]
        if np.isnan(lows).all():
            continue
        Y = np.nanmin(lows)
        R = np.nanmax(highs) - Y
        moves, present = [], 0
        for e in [e for e in range(day) if full[e]][-stripe:]:
            traded = np.flatnonzero(~np.isnan(o[e, :n[e]]))
            if len(traded):
                present += 1
                moves.append(np.abs(np.diff(px[e, traded[0]:n[e]])))
        if present < 15:
            continue
        gamma = np.concatenate(moves).mean()
        level = Y if shift is None else Y + shift[0] * shift[1] * R
        up, down = level + gamma + eps, level - gamma + eps
        traded = np.flatnonzero(~np.isnan(o[day, :M]))
        if not len(traded) or not o[day, traded[0]] > up:
            continue
        touch = np.flatnonzero(~np.isnan(l[day]) & (l[day] <= up))
        touch = touch[touch >= traded[0]]
        if not len(touch):
            continue
        t = int(touch[0])
        if not px[day, t] >= down or t + 1 > last_entry:
            continue
        m = t + 1
        end = m + hold
        for k in range(m + 1, m + hold):
            if px[day, k - 1] < down:
                end = k
                break
        W[day, m:end] = 1.0
    return W


def s09_sheet(n_history: int = 22, symbols=("SPY",)) -> tuple[Sheet, int]:
    """History days zigzag between 100 and 100 + Q, so every one-minute move is Q and the stripe gamma is
    exactly Q; the last of them (yesterday) also has one bar whose low is 99 (a wick: Y = 99, R = 1 + Q). The
    test day is returned quiet at 100.5. Y + gamma = 99.015625; Y - gamma = 98.984375."""
    s = Sheet(n_history + 2, symbols)
    for sym in s.symbols:
        for day in range(n_history + 1):
            s.zigzag(day, sym=sym)
        s.bar(n_history, 200, sym=sym, l=99.0)
        s.path(n_history + 1, 100.5, [100.5], sym=sym)
    return s, n_history + 1


def touch_day(s: Sheet, day: int, touch: int = 50, opening: float = 100.5, close: float = 99.5, after=None,
              first: int = 0, sym=0) -> None:
    """Quiet at `opening` from minute `first`; the bar of minute `touch` dips to 99.0 (yesterday's low) and
    closes at `close`; quiet at `after` (default: `close`) from then on."""
    after = close if after is None else after
    closes = np.r_[np.full(touch - first, opening), [close], np.full(M - touch - 1, after)]
    s.path(day, opening, closes, sym=sym, first=first)
    s.bar(day, touch, sym=sym, l=min(99.0, close))
    if first:
        s.no_bar(day, range(0, first), sym=sym)


def s09_case(case: str):
    s, T = s09_sheet()
    if case == "base":
        touch_day(s, T)
    elif case == "break":
        touch_day(s, T)
        s.path(T, 100.5, np.r_[np.full(50, 100.5), [99.5], np.full(19, 99.5), np.full(M - 70, 98.9)])
        s.bar(T, 50, l=99.0)
        s.bar(T, 60, l=98.5)                                # a wick below the stripe is not a break
    elif case == "close_through":
        touch_day(s, T, close=98.9, after=99.5)
        s.bar(T, 100, l=99.0)                               # a later touch that would close inside
    elif case == "open_inside":
        # opens at 99.0078 (inside the stripe; that first bar also touches it and closes at 100.5), then the
        # usual touch at minute 50
        s.path(T, 99.0078125, np.r_[np.full(50, 100.5), np.full(M - 50, 99.5)])
        s.bar(T, 50, l=99.0)
    elif case == "first_minute":
        touch_day(s, T, touch=0)
    elif case == "late_first":
        touch_day(s, T, first=10)
    elif case == "late_first_touch":
        touch_day(s, T, touch=10, first=10)
    elif case == "late_first_inside":
        touch_day(s, T, first=10, opening=99.0078125)
        s.bar(T, 10, o=99.0078125)
    elif case == "last_entry":
        touch_day(s, T, touch=328)
    elif case == "too_late":
        touch_day(s, T, touch=329)
    elif case == "no_reentry":
        closes = np.r_[np.full(50, 100.5), [99.5], np.full(99, 99.5), np.full(50, 100.5), [99.5], np.full(M - 201, 99.5)]
        s.path(T, 100.5, closes)
        s.bar(T, 50, l=99.0)
        s.bar(T, 200, l=99.0)
    elif case == "no_reentry_after_break":
        closes = np.r_[np.full(50, 100.5), [99.5], np.full(19, 99.5), np.full(30, 98.9), np.full(50, 100.5), [99.5],
                       np.full(M - 151, 99.5)]
        s.path(T, 100.5, closes)
        s.bar(T, 50, l=99.0)
        s.bar(T, 150, l=99.0)
    elif case == "missing_in_hold":
        touch_day(s, T)
        s.no_bar(T, range(52, 61))
    elif case == "early_close":
        touch_day(s, T)
        s.short(T)
    elif case == "ex_dividend":
        touch_day(s, T)
        s.flag(T, 1.0)
    elif case == "flag_unknown":
        touch_day(s, T)
        s.flag(T, np.nan)
    elif case == "split":
        touch_day(s, T)
        s.split_factor[T:, 0] = 2.0
    elif case == "yesterday_flagged":
        touch_day(s, T)
        s.flag(T - 1, 1.0)
        s.split_factor[T - 1:, 0] = 2.0                     # a split took effect yesterday: today matches it
    elif case == "no_yesterday":
        touch_day(s, T)
        s.no_bar(T - 1, range(M))
    elif case == "early_yesterday":
        touch_day(s, T, opening=100.5)
        s.zigzag(T - 1)
        s.short(T - 1)
        s.bar(T - 1, 100, l=99.0)                           # yesterday closed at 13:00; its low is still Y
    else:
        raise KeyError(case)
    return s.panel(), T


# Expected holdings for each case, from S09 l.82-106 (Y = 99, gamma = Q):
S09_CASES = {
    # base: open 100.5 > 99.015625; minute 50 touches (low 99 <= Y + gamma) and closes at 99.5 >= Y - gamma;
    # bought at minute 51, held 60 minutes (l.89-99). Y is the lowest low of yesterday (a wick), not a close
    # (l.74-75): with Y taken from closes (100) the touch at 50 would close through the stripe and nothing trades.
    "base": [(51, 111)],
    "break": [(51, 71)],                  # P[70] = 98.9 < Y - gamma: sold at the first price of minute 71 (l.98)
    "close_through": [],                  # the first touch closed through the level: "no trade today" (l.92-95)
    "open_inside": [],                    # o[f] = 99.0078 is not above Y + gamma (l.90)
    "first_minute": [(1, 61)],            # "the first minute t >= f": the first bar may touch (l.92)
    "late_first": [(51, 111)],            # first trade at minute 10; o[f] is that bar's open (l.90)
    "late_first_touch": [(11, 71)],
    "late_first_inside": [],              # the first traded minute opens inside the stripe
    "last_entry": [(329, 389)],           # t + 1 = 329 <= last_entry_minute (l.93-94)
    "too_late": [],                       # t + 1 = 330
    "no_reentry": [(51, 111)],            # "One trade a day at most; no re-entry" (l.101)
    "no_reentry_after_break": [(51, 71)],
    "missing_in_hold": [(51, 111)],       # the carried price 99.5 does not break (l.105-106)
    "early_close": [], "ex_dividend": [], "flag_unknown": [], "split": [],     # stand-aside days (l.82-87; 1.5.1)
    "yesterday_flagged": [(51, 111)],     # only today's flag and today's split_factor change matter
    "no_yesterday": [],                   # Y undefined (l.87)
    "early_yesterday": [(51, 111)],       # Y is the previous session's low, whatever its length (l.74-75)
}


@pytest.mark.parametrize("case", list(S09_CASES))
def test_s09_hand_built_days(case):
    p, T = s09_case(case)
    want = {T: S09_CASES[case]} if S09_CASES[case] else {}
    assert spans(s09_oracle(p)) == want                    # the plain-code version agrees with the hand work
    check_minutes(minutes_of(s09(**S09), p), want, case)


def test_s09_half_hour_neighbour():
    # S09 l.19-22: hold 30 minutes, entries up to 15:30 (minute 359).
    p, T = s09_case("base")
    check_minutes(minutes_of(s09(**S09_HALF_HOUR), p), {T: [(51, 81)]}, "base")
    s, T = s09_sheet()
    touch_day(s, T, touch=358)
    check_minutes(minutes_of(s09(**S09_HALF_HOUR), s.panel()), {T: [(359, 389)]}, "entry at 359")
    s, T = s09_sheet()
    touch_day(s, T, touch=359)
    check_minutes(minutes_of(s09(**S09_HALF_HOUR), s.panel()), {}, "entry at 360")


def test_s09_qqq_neighbour_reads_its_own_bars_and_its_own_flag():
    # S09 l.23-25: the QQQ neighbour. On a panel with both funds, QQQ's rule trades on QQQ's bars and stands aside
    # only on QQQ's own ex-dividend days (l.84: "Sessions on which the fund goes ex-dividend").
    s, T = s09_sheet(symbols=("SPY", "QQQ"))
    touch_day(s, T, sym="QQQ")
    s.flag(T, 1.0, sym="SPY")
    p = s.panel()
    rule = s09(**{**S09, "symbol": "QQQ"})
    assert set(rule.symbols) == {"QQQ"}
    W = np.asarray(rule.weights(p.for_rules()), dtype=float)
    assert W.shape == (len(p.days), M, 1)
    check_minutes(W[:, :, 0], {T: [(51, 111)]}, "QQQ")
    check_minutes(minutes_of(s09(**S09), p), {}, "SPY: quiet bars, and its own ex-dividend day")


def test_s09_stripe_counts_carried_minutes_and_only_the_last_twenty_full_sessions():
    # S09 l.76-80: gamma "is the average of |P[d', k] - P[d', k-1]| over every minute k after the first trade of
    # each of the previous `stripe_sessions` (20) full-length sessions d'"; P is the last traded price (px). The
    # test day opens at 99.025 or 99.03 and touches at minute 50 (closing at 99.01): it trades only if gamma is
    # below 0.025 or 0.03.
    def day_after(s, T, opening):
        s.path(T, opening, np.r_[np.full(50, opening), np.full(M - 50, 99.01)])
        s.bar(T, 50, l=99.0)

    # (a) Every other minute of the 20 sessions has no bar: P alternates 100, 100, 100 + 2Q, 100 + 2Q, ...: of the
    # 389 moves, 194 are 2Q and the rest 0 (carried prices), so gamma = 388 Q / 389 = 0.01559. Counting only moves
    # between bars would give 2Q = 0.03125 (> 0.025: no trade).
    s, T = s09_sheet()
    for day in range(T):
        s.path(day, 100.0, np.where(np.arange(M) % 4 < 2, 100.0, 100.0 + 2 * Q))
        s.no_bar(day, range(1, M, 2))
    s.bar(T - 1, 200, l=99.0)
    day_after(s, T, 99.025)
    p = s.panel()
    assert spans(s09_oracle(p)) == {T: [(51, 111)]}
    check_minutes(minutes_of(s09(**S09), p), {T: [(51, 111)]}, "carried minutes")
    # (b) The three oldest history days (outside the last 20) move a whole dollar a minute; with them in the
    # stripe gamma would be about 0.14.
    s, T = s09_sheet()
    for day in range(3):
        s.zigzag(day, size=1.0)
    day_after(s, T, 99.03)
    p = s.panel()
    assert spans(s09_oracle(p)) == {T: [(51, 111)]}
    check_minutes(minutes_of(s09(**S09), p), {T: [(51, 111)]}, "only the last 20 sessions")
    # (c) A 13:00 close inside the window, moving a dollar a minute, is not a full-length session and is left
    # out (gamma stays Q whether the window then reaches one session further back or not).
    s, T = s09_sheet()
    s.zigzag(10, size=1.0)
    s.short(10)
    day_after(s, T, 99.03)
    p = s.panel()
    assert spans(s09_oracle(p)) == {T: [(51, 111)]}
    check_minutes(minutes_of(s09(**S09), p), {T: [(51, 111)]}, "early close in the stripe window")


@pytest.mark.parametrize("n_before, trades", [(15, True), (14, False)])
def test_s09_stripe_needs_fifteen_of_the_twenty_sessions(n_before, trades):
    # S09 l.80: gamma "is defined if at least 15 of the 20 sessions exist"; l.87: no trade on days on which it is
    # not. The test day has 15 (or 14) sessions before it on the panel, yesterday included.
    s, T = s09_sheet(n_history=n_before - 1)
    touch_day(s, T)
    assert T == n_before
    want = {T: [(51, 111)]} if trades else {}
    check_minutes(minutes_of(s09(**S09), s.panel()), want, f"{n_before} sessions")


def s09_random_panel(seed: int, n_days: int = 45) -> MinutePanel:
    raw = random_minute_panel(n_days=n_days, symbols=("SPY",), start_price=100.0, vol=6e-4, overnight_vol=1.5e-3,
                              missing=0.02, seed=seed, late_first={(30, 0): 15})
    flags = np.zeros(n_days)
    flags[25], flags[33] = 1.0, np.nan                     # an ex-dividend day and a day with no daily row
    sf = np.ones((n_days, 1))
    sf[n_days - 1:] = 2.0                                  # a split takes effect on the last day (the draft does not
    return with_known(raw, {"SPY": flags}, sf)             # say how later stripes treat older days, so none follow)


def test_s09_matches_the_draft_on_messy_random_days():
    # S09 l.73-106 against the plain-code version: random walks with minutes without a trade, a late first trade,
    # an ex-dividend day, an unknown flag and a split. Days whose decision sits within a millionth of a stripe
    # edge are left out (CONVENTIONS-INTRADAY 1.4 lets such ties go either way).
    for seed in (1, 4, 6):
        p = s09_random_panel(seed)
        last = len(p.days) - 1
        for params in (S09, S09_HALF_HOUR):
            kw = dict(hold=params["hold_minutes"], last_entry=params["last_entry_minute"])
            want = s09_oracle(p, **kw)
            tie = np.any(s09_oracle(p, eps=3e-5, **kw) != s09_oracle(p, eps=-3e-5, **kw), axis=1)
            got = minutes_of(s09(**params), p)
            assert want[~tie].any(axis=1).sum() >= 3, "too few trades for the comparison to mean anything"
            assert spans(got * ~tie[:, None]) == spans(want * ~tie[:, None]), (seed, params)
            for day in (25, 33, last):
                assert not got[day].any(), f"seed {seed}: trades on stand-aside day {day}"


def test_s09_passes_the_look_ahead_test():
    # S09 l.70-71 and l.103: "The holding during minute m may use bars of minutes 0 to m-1 only, plus earlier
    # days"; "Last usable minute of each input: t (= m-1) for the entry, k-1 for the break. The open o[f] from
    # minute f+1." The flag is in `known`, which may be used on its own day (CONVENTIONS-INTRADAY 1.5).
    p = s09_random_panel(2, n_days=60)
    for params in (S09, S09_HALF_HOUR):
        rule = s09(**params)
        assert minutes_of(rule, p).any()
        res = minute_leak.check(rule, p)
        assert res["ok"], res["failures"][:3]
        assert res["change_points_tested"] == res["change_points_total"] > 0


def s09_twin_sheet() -> tuple[Sheet, list[int], list[int], float]:
    """22 history days, then four pairs (yesterday, test day). Each yesterday rises from 99 to 101 by Q a minute and
    then zigzags under 101 (Y = 99, R = 2, every move Q) and is an ex-dividend day (everyone stands aside); each
    test day falls Q a minute from P0 = 102 + 1/128. The last test day closes at 13:00."""
    s = Sheet(30)
    for day in range(22):
        s.zigzag(day)
    P0 = 102.0 + 1.0 / 128.0
    ys, tests = [22, 24, 26, 28], [23, 25, 27, 29]
    for y, t in zip(ys, tests):
        s.path(y, 99.0, np.r_[99.0 + Q * np.arange(1, 129), np.where(np.arange(M - 128) % 2 == 0, 101.0 - Q, 101.0)])
        s.flag(y, 1.0)
        s.path(t, P0, P0 - Q * np.arange(1, M + 1))
    s.short(29)
    return s, ys, tests, P0


def test_s09_twin_runs_the_same_rule_at_one_level_away_from_yesterdays_low():
    # S09 l.118-122: "Each twin draws a sign s (plus or minus, each with probability one half) and a fraction u
    # uniformly from 0.2 to 0.8, once for the whole panel. On every day it applies the identical rule (open above
    # the stripe, first touch, break exit, the same hold, the same stand-aside days) to the level Y' = Y + s x u x R
    # instead of Y."
    # On the falling test days (gamma = Q) the first touch of Y' + gamma is at t = ceil(64 (P0 - Y') - 2), so the
    # rule buys at t + 1 and the break exit sells two minutes later; Y = 99 gives minute 192. With R = 2, u in
    # [0.2, 0.8] puts Y' in [99.4, 100.6] (s = +1: entries 90 to 166) or [97.4, 98.6] (s = -1: entries 218 to 294).
    s, ys, tests, P0 = s09_twin_sheet()
    p = s.panel()
    rule = s09(**S09)
    check_minutes(minutes_of(rule, p), {t: [(192, 194)] for t in tests[:3]}, "the rule itself")

    def entry(level):
        return math.ceil(64 * (P0 - level) - 2) + 1

    up_band, down_band = (entry(100.6), entry(99.4)), (entry(98.6), entry(97.4))
    assert up_band == (90, 166) and down_band == (218, 294)
    view = p.for_rules()
    signs, fractions = [], []
    for seed in range(300):
        W = np.asarray(rule.null_weights(view, rng(seed)), dtype=float)[:, :, 0]
        got = spans(W)
        assert set(got) == set(tests[:3]), f"seed {seed}: twin trades on {sorted(set(got))} (stand-aside days: {ys} and 29)"
        assert len({tuple(v) for v in got.values()}) == 1, f"seed {seed}: the test days differ: {got}"
        (a, b), = got[tests[0]]
        assert b - a == 2, f"seed {seed}: the twin's exit is not the rule's break exit: {got[tests[0]]}"
        if up_band[0] - 1 <= a <= up_band[1] + 1:
            signs.append(1)
            fractions.append((P0 - (a + 0.5) * Q - 99.0) / 2.0)
        elif down_band[0] - 1 <= a <= down_band[1] + 1:
            signs.append(-1)
            fractions.append((99.0 - (P0 - (a + 0.5) * Q)) / 2.0)
        else:
            raise AssertionError(f"seed {seed}: entry at minute {a} is not 0.2R to 0.8R away from yesterday's low")
    signs, fractions = np.array(signs), np.array(fractions)
    assert 0.40 < (signs == 1).mean() < 0.60
    assert fractions.min() < 0.25 and fractions.max() > 0.75
    assert 0.38 < (fractions < 0.5).mean() < 0.62


def test_s09_twin_through_the_twin_test():
    # README gap 6: the twin works on the rules view; the lab's twin test runs it.
    p = s09_random_panel(3, n_days=40)
    rule = s09(**S09)
    W = rule.weights(p.for_rules())
    assert np.asarray(W).any()
    out = minute_twins.twin_test(W, p, None, "custom", n=20, null_weights=rule.null_weights)
    assert out["applicable"] and out["n_twins"] == 20
