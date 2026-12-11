"""Slate 3, daily drafts T01 to T08, as classes. PAPER research only.

Each class is one draft from research/drafts/slate-3/, written to the letter of the draft and of
research/CONVENTIONS.md. Nothing here has been run on real prices. Where a draft left a choice open,
the choice is recorded in research/drafts/slate-3/RECONCILIATION.md.

Calendars computed here, as the drafts' algorithms say: payday (T03), tax dates with the settlement
cycle (T04), VIX settlement Wednesdays (T05), mean new moons (T06; Meeus eq. 49.1). T08 is a
walk-forward fitted model: every fit uses closes up to its own December month-end close and nothing later.

Registration: the classes are added to incubator.REGISTRY at the bottom of this file; incubator (and
slate2) import this module at the bottom, so any module can be imported first.
"""
from __future__ import annotations

import logging
from collections import Counter
from functools import lru_cache

import numpy as np
import pandas as pd

from .. import cal
from ..data.panel import Panel
from . import incubator as _inc
from .base import Strategy
from .slate2 import _OneFundDaily, _all_sessions, _mask, _one_of, _positions, _symbol, _whole

log = logging.getLogger(__name__)


# ------------------------------------------------------------------------------ helpers
def _number(rule: str, name: str, value, low: float, strict: bool = True) -> float:
    ok = (not isinstance(value, (bool, np.bool_)) and isinstance(value, (int, float, np.integer, np.floating))
          and np.isfinite(value) and (value > low if strict else value >= low))
    if not ok:
        raise ValueError(f"{rule}: {name} must be a number {'above' if strict else 'of at least'} {low}, not {value!r}")
    return float(value)


def _tickers(rule: str, name: str, value) -> list[str]:
    if isinstance(value, (str, bytes)) or not len(value) or len(set(value)) != len(value) \
            or not all(isinstance(x, str) and x for x in value):
        raise ValueError(f"{rule}: {name} must be a list of distinct tickers, not {value!r}")
    return list(value)


def _month_ends(panel: Panel) -> np.ndarray:
    """Positions of each month's last session (full calendar months, so a partial last month has none)."""
    return np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())


def _on_panel(panel: Panel, full_positions) -> np.ndarray:
    """Boolean mask over the panel's sessions for sessions given as positions on the whole calendar."""
    full = _all_sessions()
    full_positions = np.asarray(full_positions, dtype=int)
    full_positions = full_positions[(full_positions >= 0) & (full_positions < len(full))]
    return _mask(panel.sessions, full[full_positions])


def _event_mask(sessions: pd.DatetimeIndex) -> np.ndarray:
    """Scheduled FOMC, CPI or Employment Situation sessions (rows with `scheduled` not 0)."""
    return _mask(sessions, _inc.load_fomc_dates()) | _mask(sessions, _inc.load_macro_dates(("CPI", "EMPSIT")))


def _draw_by_group(name: str, rng: np.random.Generator, want: Counter, ok: np.ndarray, key: np.ndarray) -> list[int]:
    """For each group key, n sessions drawn without replacement from the sessions that are `ok` and have the
    key. If a pool is smaller than n, the whole pool is taken and the shortfall is logged."""
    out: list[int] = []
    for k, n in sorted(want.items()):
        pool = np.flatnonzero(ok & (key == k))
        take = min(n, len(pool))
        if take < n:
            log.warning("%s twin: only %d ordinary sessions for %d trades (group %s)", name, len(pool), n, k)
        out.extend(rng.choice(pool, size=take, replace=False).tolist())
    return out


def _held_to_frames_by_month(T: int, me: np.ndarray, weights_by_month: dict, n_cols: int):
    """Monthly decisions made at the close of month-end session me[i] (weights_by_month[i], a vector over the
    columns). Held from the opening auction of the first session after me[i] to the opening auction of the first
    session after me[i+1] (or to the end): day[me[i]+1 .. me[i+1]] and night[me[i]+2 .. me[i+1]+1].
    A weight that does not change from one month to the next does not trade (the engine charges changes only)."""
    wn, wd = np.zeros((T, n_cols)), np.zeros((T, n_cols))
    for i, w in weights_by_month.items():
        a = me[i] + 1
        if a >= T:
            continue
        e = me[i + 1] + 1 if i + 1 < len(me) else T
        wd[a:min(e, T)] = w
        wn[a + 1:min(e + 1, T)] = w
    return wn, wd


def _frame(panel: Panel, columns: list[str], arr: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(arr, index=panel.sessions, columns=columns)


# ------------------------------------------------------------------------------ T01
def _window_sums(sq: np.ndarray, lag: int, n: int) -> np.ndarray:
    """out[t] = sum over k = lag .. lag+n-1 of sq[t-k]; NaN until n values exist and wherever the window holds a NaN."""
    T = len(sq)
    out = np.full(T, np.nan)
    first = lag + n - 1
    if T > first:
        win = np.lib.stride_tricks.sliding_window_view(sq, n)          # win[i] = sq[i .. i+n-1]
        out[first:] = win.sum(axis=1)[:T - first]                      # t = i + lag + n - 1
    return out


class RiskControlRelevering(_OneFundDaily):
    """Draft T01: own the fund from the open to the close (day[t] only) on sessions t where a model volatility-
    control fund must buy at least `threshold` of its capital at the close of t.

    sigma_n(t) = sqrt(252/n x sum_{k=lag}^{lag+n-1} ln(1+r[t-k])^2), sigma = the larger over `windows`,
    E = min(cap, target_vol / sigma), F(t) = E(t) - E(t-1). Strict: uses returns up to the close of t-1."""
    name = "risk_control_relevering"
    defaults = {"symbol": "SPY", "target_vol": 0.10, "cap": 1.25, "windows": (20, 40), "lag": 1, "threshold": 0.05}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _symbol(self.name, p["symbol"])
        _number(self.name, "target_vol", p["target_vol"], 0.0)
        _number(self.name, "cap", p["cap"], 0.0)
        _number(self.name, "threshold", p["threshold"], 0.0)
        _whole(self.name, "lag", p["lag"], 1)
        w = p["windows"]
        if isinstance(w, (str, bytes)) or not len(w) or len(set(w)) != len(w):
            raise ValueError(f"{self.name}: windows must be a non-empty list of distinct whole numbers, not {w!r}")
        for x in w:
            _whole(self.name, "windows", x, 1)

    def _model(self, panel: Panel):
        """(sigma, F) over the panel's sessions."""
        p = self.params
        c = panel.fields["c"][p["symbol"]].to_numpy(dtype=float)
        r = np.full(len(c), np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            r[1:] = c[1:] / c[:-1] - 1.0
            sq = np.log1p(r) ** 2
        lag = int(p["lag"])
        sigma = None
        for n in p["windows"]:
            with np.errstate(invalid="ignore"):
                s = np.sqrt(252.0 / int(n) * _window_sums(sq, lag, int(n)))
            sigma = s if sigma is None else np.maximum(sigma, s)       # NaN if either window is undefined
        with np.errstate(divide="ignore", invalid="ignore"):
            E = np.minimum(float(p["cap"]), float(p["target_vol"]) / sigma)
        F = np.full(len(c), np.nan)
        F[1:] = E[1:] - E[:-1]
        return sigma, F

    def _signal(self, panel: Panel) -> np.ndarray:
        _, F = self._model(panel)
        with np.errstate(invalid="ignore"):
            return F >= float(self.params["threshold"])                # NaN compares False

    def weights(self, panel):
        day = self._signal(panel).astype(float)
        return self._frames(panel, np.zeros(len(day)), day)

    def null_weights(self, panel, rng):
        """Twin: each trade's day moved to a session of the same year with |F| < 0.01, not a trade session, and
        sigma within a factor 1.25 of the trade's; if none, one of the five such sessions of the year whose sigma
        is nearest. Drawn without replacement, in date order."""
        sigma, F = self._model(panel)
        trade = self._signal(panel)
        years = np.asarray(panel.sessions.year)
        with np.errstate(invalid="ignore"):
            quiet = np.isfinite(F) & np.isfinite(sigma) & (np.abs(F) < 0.01) & ~trade
        used = np.zeros(len(trade), dtype=bool)
        day = np.zeros(len(trade))
        skipped = 0
        for t in np.flatnonzero(trade):
            avail = quiet & ~used & (years == years[t])
            pool = np.flatnonzero(avail & (sigma >= sigma[t] / 1.25) & (sigma <= 1.25 * sigma[t]))
            if not len(pool):
                cand = np.flatnonzero(avail)
                pool = cand[np.argsort(np.abs(sigma[cand] - sigma[t]), kind="stable")[:5]]
            if not len(pool):
                skipped += 1
                continue
            u = int(rng.choice(pool))
            used[u] = True
            day[u] = 1.0
        if skipped:
            log.warning("%s twin: %d trades found no session and were skipped", self.name, skipped)
        return self._frames(panel, np.zeros(len(day)), day)


# ------------------------------------------------------------------------------ T02
class ForeignNightAfterUsFall(Strategy):
    """Draft T02: if SPY's day segment on session t is at least `-z_entry` standard deviations below zero
    (z = d(t) / s(t), s = population standard deviation of d over the `lookback` sessions t-lookback .. t-1),
    own the foreign fund from the close of t to the open of t+1 (night[t+1]). Near-close: d(t) is read at the
    close of t to place a closing-auction order."""
    name = "foreign_night_after_us_fall"
    near_close_proxy = True
    defaults = {"foreign": "EFA", "us": "SPY", "z_entry": -1.0, "lookback": 60}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _symbol(self.name, p["foreign"])
        _symbol(self.name, p["us"])
        if p["foreign"] == p["us"]:
            raise ValueError(f"{self.name}: foreign and us must be different funds")
        if not isinstance(p["z_entry"], (int, float, np.integer, np.floating)) or isinstance(p["z_entry"], bool) \
                or not np.isfinite(p["z_entry"]) or p["z_entry"] >= 0:
            raise ValueError(f"{self.name}: z_entry must be a negative number, not {p['z_entry']!r}")
        _whole(self.name, "lookback", p["lookback"], 2)

    @property
    def symbols(self):
        return [self.params["foreign"], self.params["us"]]

    def _signal(self, panel: Panel) -> np.ndarray:
        """True at session t when z(t) <= z_entry (the order is for the close of t)."""
        us, L = self.params["us"], int(self.params["lookback"])
        o = panel.fields["o"][us].to_numpy(dtype=float)
        c = panel.fields["c"][us].to_numpy(dtype=float)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = c / o - 1.0
        T = len(d)
        s = np.full(T, np.nan)
        if T > L:
            win = np.lib.stride_tricks.sliding_window_view(d, L)       # win[i] = d[i .. i+L-1]
            s[L:] = win.std(axis=1)[:T - L]                           # s[t] = std of d[t-L .. t-1]
        with np.errstate(invalid="ignore", divide="ignore"):
            z = np.where(s > 0, d / s, np.nan)
            return z <= float(self.params["z_entry"])

    def _night(self, panel: Panel) -> np.ndarray:
        sig = self._signal(panel)
        night = np.zeros(len(sig))
        night[1:] = sig[:-1]                                           # held night is the one after the signal session
        return night

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        wn[self.params["foreign"]] = self._night(panel)
        return wn, wd

    def null_weights(self, panel, rng):
        """Twin: on exactly the same nights, EFA with probability one half, SPY otherwise."""
        night = self._night(panel)
        wn, wd = self._zeros(panel)
        held = np.flatnonzero(night > 0)
        coin = rng.random(len(held)) < 0.5
        f, u = np.zeros(len(night)), np.zeros(len(night))
        f[held[coin]] = 1.0
        u[held[~coin]] = 1.0
        wn[self.params["foreign"]] = f
        wn[self.params["us"]] = u
        return wn, wd


# ------------------------------------------------------------------------------ T03
def payday_sessions(full: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """(P, I) positions on `full`, for every month whose 15th lies inside it. P = the 15th if it is a session,
    else the last session before it; I = the first session after P."""
    p_out, i_out = [], []
    for m in pd.period_range(full[0], full[-1], freq="M"):
        fifteenth = pd.Timestamp(m.year, m.month, 15)
        if fifteenth < full[0] or fifteenth > full[-1]:
            continue
        p = int(full.searchsorted(fifteenth, side="right")) - 1        # last session on or before the 15th
        if p + 1 < len(full):
            p_out.append(p)
            i_out.append(p + 1)
    return np.array(p_out, dtype=int), np.array(i_out, dtype=int)


@lru_cache(maxsize=1)
def _paydays_all() -> tuple[np.ndarray, np.ndarray]:
    return payday_sessions(_all_sessions())


class MidMonthPayday(_OneFundDaily):
    """Draft T03: own the fund over the session I after the mid-month payday P: night[I] and day[I], and with
    hold_sessions 2 also the next session's night and day. Bought in the closing auction of P."""
    name = "mid_month_payday"
    defaults = {"symbol": "SPY", "hold_sessions": 1}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _whole(self.name, "hold_sessions", self.params["hold_sessions"], 1)

    def _i_positions(self) -> np.ndarray:
        return _paydays_all()[1]

    def _held_full(self) -> np.ndarray:
        i = self._i_positions()
        return np.concatenate([i + j for j in range(int(self.params["hold_sessions"]))])

    def weights(self, panel):
        held = _on_panel(panel, self._held_full()).astype(float)
        return self._frames(panel, held, held)

    def null_weights(self, panel, rng):
        """Twin: per trade (year y, weekday w of I), the same segments on a session drawn without replacement from
        year y's sessions of weekday w that are not among the first or last three of their month, a scheduled
        FOMC / CPI / Employment Situation session, a monthly option-expiration session or an I session of the rule."""
        sess = panel.sessions
        T = len(sess)
        mp = cal.month_positions(sess)
        is_i = _on_panel(panel, self._i_positions())
        bad = ((mp["from_start"] <= 3) | (mp["from_end"] <= 3)).to_numpy() | _event_mask(sess) \
            | _mask(sess, cal.opex_days(sess[0], sess[-1])) | is_i
        year, weekday = np.asarray(sess.year), np.asarray(sess.weekday)
        key = year * 10 + weekday
        want = Counter(key[is_i].tolist())
        night = np.zeros(T)
        for u in _draw_by_group(self.name, rng, want, ~bad, key):
            night[u:u + int(self.params["hold_sessions"])] = 1.0
        return self._frames(panel, night, night.copy())


# ------------------------------------------------------------------------------ T04
def settlement_lag(date) -> int:
    """Sessions between a sale and its settlement, by the date: T+3 before 2017-09-05, T+2 until 2024-05-27, T+1 after."""
    d = pd.Timestamp(date)
    if d < pd.Timestamp("2017-09-05"):
        return 3
    if d < pd.Timestamp("2024-05-28"):
        return 2
    return 1


TAX_MONTHS = {"individual_and_corporate": (1, 4, 6, 9, 12), "corporate": (4, 6, 9, 12)}


def tax_dates(full: pd.DatetimeIndex, kind: str) -> np.ndarray:
    """Positions on `full` of the tax dates T: the 15th of each listed month, or the next session if it is closed."""
    out = []
    for m in pd.period_range(full[0], full[-1], freq="M"):
        if m.month not in TAX_MONTHS[kind]:
            continue
        fifteenth = pd.Timestamp(m.year, m.month, 15)
        if fifteenth < full[0]:
            continue
        pos = int(full.searchsorted(fifteenth, side="left"))          # first session on or after the 15th
        if pos < len(full):
            out.append(pos)
    return np.array(out, dtype=int)


@lru_cache(maxsize=2)
def _tax_dates_all(kind: str) -> np.ndarray:
    return tax_dates(_all_sessions(), kind)


class TaxDateSettlementWindow(_OneFundDaily):
    """Draft T04: own the fund from the close of S* (the session s sessions before the tax date T) to the close of
    T plus `extra_sessions` more sessions: night and day weights on every session after S* up to the last one."""
    name = "tax_date_settlement_window"
    defaults = {"symbol": "SPY", "dates": "individual_and_corporate", "extra_sessions": 0}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _symbol(self.name, p["symbol"])
        _one_of(self.name, "dates", p["dates"], tuple(TAX_MONTHS))
        _whole(self.name, "extra_sessions", p["extra_sessions"], 0)

    def _windows(self) -> list[tuple[int, int]]:
        """(first held session, last held session) on the whole calendar, one per tax date."""
        full = _all_sessions()
        out = []
        for t in _tax_dates_all(self.params["dates"]):
            s = settlement_lag(full[t])
            last = min(t + int(self.params["extra_sessions"]), len(full) - 1)
            out.append((t - s + 1, last))
        return out

    def weights(self, panel):
        held = np.zeros(len(panel.sessions), dtype=bool)
        for a, b in self._windows():
            held |= _on_panel(panel, np.arange(a, b + 1))
        return self._frames(panel, held.astype(float), held.astype(float))

    def null_weights(self, panel, rng):
        """Twin: per trade (a window of L sessions in calendar month M), a window of L consecutive sessions of the
        same month whose first session is drawn uniformly among those that keep the whole window at least four
        sessions from the start and end of the month, outside the rule's windows and free of scheduled FOMC / CPI /
        Employment Situation and monthly option-expiration sessions. If no start qualifies the event condition is
        dropped for that trade (counted in the log)."""
        sess = panel.sessions
        T = len(sess)
        full = _all_sessions()
        mp = cal.month_positions(sess)
        from_start, from_end = mp["from_start"].to_numpy(), mp["from_end"].to_numpy()
        rule = self.weights(panel)[0][self.params["symbol"]].to_numpy() > 0
        events = _event_mask(sess) | _mask(sess, cal.opex_days(sess[0], sess[-1]))
        ym = np.asarray(sess.year) * 100 + np.asarray(sess.month)
        out = np.zeros(T)
        relaxed = skipped = 0
        for a, b in self._windows():
            here = _on_panel(panel, np.arange(a, b + 1))
            if not here.any():
                continue
            L = b - a + 1
            tdate = full[a]
            month = np.flatnonzero(ym == tdate.year * 100 + tdate.month)
            if not len(month):
                continue
            starts = month[month + L - 1 <= month[-1]]
            geometry = (from_start[starts] >= 5) & (from_end[starts + L - 1] >= 5)
            clear = np.array([not rule[s:s + L].any() for s in starts], dtype=bool)
            quiet = np.array([not events[s:s + L].any() for s in starts], dtype=bool)
            pool = starts[geometry & clear & quiet]
            if not len(pool):
                pool = starts[geometry & clear]
                if len(pool):
                    relaxed += 1
            if not len(pool):
                skipped += 1
                continue
            s = int(rng.choice(pool))
            out[s:s + L] = 1.0
        if relaxed or skipped:
            log.warning("%s twin: event condition dropped for %d trades, %d trades skipped", self.name, relaxed, skipped)
        return self._frames(panel, out, out.copy())


# ------------------------------------------------------------------------------ T05
def third_friday(year: int, month: int) -> pd.Timestamp:
    days = pd.date_range(pd.Timestamp(year, month, 1), periods=31, freq="D")
    days = days[days.month == month]
    return days[days.weekday == 4][2]


def vix_settlement_dates(full: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Steps 1 to 4 of draft T05 for every month M whose result lies inside `full`:
    F = third Friday of M+1, or the session before it if closed; W = F - 30 calendar days, or the session before it."""
    out = []
    for m in pd.period_range(full[0], full[-1], freq="M"):
        nxt = m + 1
        f = third_friday(nxt.year, nxt.month)
        if f > full[-1]:
            continue
        f = full[int(full.searchsorted(f, side="right")) - 1]          # F, or the session before it
        w = f - pd.Timedelta(days=30)
        if w < full[0]:
            continue
        out.append(full[int(full.searchsorted(w, side="right")) - 1])  # W, or the session before it
    return pd.DatetimeIndex(sorted(set(out)))


@lru_cache(maxsize=1)
def _vix_dates_all() -> pd.DatetimeIndex:
    return vix_settlement_dates(_all_sessions())


class VixSettlementDay(_OneFundDaily):
    """Draft T05: own the fund from the opening auction to the close on VIX settlement days W from `first_year`
    (day[W]); with hold_sessions 2 also night and day of the next session."""
    name = "vix_settlement_day"
    defaults = {"symbol": "SPY", "first_year": 2007, "hold_sessions": 1}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _symbol(self.name, p["symbol"])
        _whole(self.name, "first_year", p["first_year"], 1990)
        if isinstance(p["hold_sessions"], bool) or p["hold_sessions"] not in (1, 2):
            raise ValueError(f"{self.name}: hold_sessions must be 1 or 2, not {p['hold_sessions']!r}")

    def _w(self) -> pd.DatetimeIndex:
        """The rule's settlement days (year of W at least first_year)."""
        w = _vix_dates_all()
        return w[w.year >= int(self.params["first_year"])]

    def _build(self, panel: Panel, w_positions: np.ndarray):
        T = len(panel.sessions)
        night, day = np.zeros(T), np.zeros(T)
        day[w_positions] = 1.0
        if self.params["hold_sessions"] == 2:
            nxt = w_positions + 1
            nxt = nxt[nxt < T]
            night[nxt] = 1.0
            day[nxt] = 1.0
        return self._frames(panel, night, day)

    def weights(self, panel):
        return self._build(panel, _positions(panel.sessions, self._w()))

    def null_weights(self, panel, rng):
        """Twin: per trade (year y, weekday of W), the same segments on a session drawn without replacement from
        year y's sessions of that weekday that are not settlement days (any), monthly option-expiration days or
        scheduled FOMC / CPI / Employment Situation sessions."""
        sess = panel.sessions
        w_pos = _positions(sess, self._w())
        bad = _mask(sess, _vix_dates_all()) | _mask(sess, cal.opex_days(sess[0], sess[-1])) \
            | _event_mask(sess)
        year, weekday = np.asarray(sess.year), np.asarray(sess.weekday)
        key = year * 10 + weekday
        picked = _draw_by_group(self.name, rng, Counter(key[w_pos].tolist()), ~bad, key)
        return self._build(panel, np.array(sorted(picked), dtype=int))


# ------------------------------------------------------------------------------ T06
def mean_new_moon_jde(k: int) -> float:
    """Meeus (1998) eq. 49.1: Julian Ephemeris Day of the mean new moon number k (k = 0: January 2000)."""
    t = k / 1236.85
    return 2451550.09766 + 29.530588861 * k + 0.00015437 * t ** 2 - 0.000000150 * t ** 3 + 0.00000000073 * t ** 4


def mean_new_moon_utc(k: int) -> pd.Timestamp:
    """The instant as a UTC time (TT - UT is ignored, as the draft says)."""
    return pd.Timestamp("1970-01-01", tz="UTC") + pd.Timedelta(days=mean_new_moon_jde(k) - 2440587.5)


def new_moon_date(k: int) -> pd.Timestamp:
    """N(k): the New York calendar date of the instant."""
    return mean_new_moon_utc(k).tz_convert(cal.NY).tz_localize(None).normalize()


@lru_cache(maxsize=1)
def _new_moon_dates() -> pd.DatetimeIndex:
    """N(k) for k from -250 (about 1979) to 1500 (about 2121); more than the lab's calendar needs."""
    return pd.DatetimeIndex([new_moon_date(k) for k in range(-250, 1501)])


class LunarNewMoonWindow(_OneFundDaily):
    """Draft T06: own the fund (night and day) on every session whose date lies within half_width_days calendar
    days of a mean new moon N(k). Cash otherwise. Calendar only."""
    name = "lunar_new_moon_window"
    defaults = {"symbol": "SPY", "half_width_days": 7}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _whole(self.name, "half_width_days", self.params["half_width_days"], 0)

    def _in_window(self, sessions: pd.DatetimeIndex) -> np.ndarray:
        n = _new_moon_dates().values.astype("datetime64[D]").astype(np.int64)
        d = sessions.values.astype("datetime64[D]").astype(np.int64)
        i = np.searchsorted(n, d)
        before = np.abs(d - n[np.maximum(i - 1, 0)])
        after = np.abs(n[np.minimum(i, len(n) - 1)] - d)
        return np.minimum(before, after) <= int(self.params["half_width_days"])

    def weights(self, panel):
        held = self._in_window(panel.sessions).astype(float)
        return self._frames(panel, held, held.copy())


# ------------------------------------------------------------------------------ T07
class CrossAssetVote(Strategy):
    """Draft T07: at each month-end close, s1 = 1 if the credit fund's month return is above 0, s2 = 1 if the T-bill
    rate is at or below the mean of its `bill_months` previous month-end values; stock weight (s1 + s2) / 2, the rest
    in the bond (or cash). Held from the next month's first open to the open after the following month-end.

    A member that cannot be computed counts as 0. A decision exists from the first month-end that has a month-end
    before it in the panel (the first full month)."""
    name = "cross_asset_vote"
    defaults = {"stock": "SPY", "bond": "IEF", "credit": "LQD", "bill_months": 12, "alternative": "bond"}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        for k in ("stock", "bond", "credit"):
            _symbol(self.name, p[k])
        if len({p["stock"], p["bond"], p["credit"]}) != 3:
            raise ValueError(f"{self.name}: stock, bond and credit must be three different funds")
        _whole(self.name, "bill_months", p["bill_months"], 1)
        _one_of(self.name, "alternative", p["alternative"], ("bond", "cash"))

    @property
    def symbols(self):
        p = self.params
        return [p["stock"], p["bond"], p["credit"]]

    def _decisions(self, panel: Panel) -> dict:
        """{index into the month-end list: stock weight w}."""
        p = self.params
        me = _month_ends(panel)
        c = panel.fields["c"][p["credit"]].to_numpy(dtype=float)
        rf = panel.aux["RF"].to_numpy(dtype=float)
        k = int(p["bill_months"])
        out = {}
        for i in range(1, len(me)):
            if me[i] + 1 >= len(panel.sessions):
                continue                                    # the panel's last session: nothing can be held after it
            with np.errstate(invalid="ignore", divide="ignore"):
                ret = c[me[i]] / c[me[i - 1]] - 1.0
            s1 = 1.0 if np.isfinite(ret) and ret > 0 else 0.0
            s2 = 0.0
            if i >= k:
                hist = rf[me[i - k:i]]
                if np.isfinite(hist).all() and np.isfinite(rf[me[i]]):
                    s2 = 1.0 if rf[me[i]] <= float(np.mean(hist)) else 0.0
            out[i] = (s1 + s2) / 2.0
        return out

    def _build(self, panel: Panel, decisions: dict):
        p = self.params
        vec = {}
        for i, w in decisions.items():
            v = np.zeros(3)
            v[0] = w
            v[1] = (1.0 - w) if p["alternative"] == "bond" else 0.0
            vec[i] = v
        wn, wd = _held_to_frames_by_month(len(panel.sessions), _month_ends(panel), vec, 3)
        return _frame(panel, self.symbols, wn), _frame(panel, self.symbols, wd)

    def weights(self, panel):
        return self._build(panel, self._decisions(panel))

    def null_weights(self, panel, rng):
        """Twin: within each calendar year of the decision month-ends, the monthly weights are dealt to that
        year's decisions in a random order (one permutation per year; partial years permute their own months)."""
        dec = self._decisions(panel)
        me = _month_ends(panel)
        years = np.asarray(panel.sessions.year)[me]
        shuffled = {}
        for y in sorted(set(years[list(dec)].tolist())):
            idx = [i for i in dec if years[i] == y]
            for i, j in zip(idx, rng.permutation(len(idx))):
                shuffled[i] = dec[idx[j]]
        return self._build(panel, shuffled)


# ------------------------------------------------------------------------------ T08
class SectorCombinationForecast(Strategy):
    """Draft T08: each month-end close, forecast every sector's next-month return as the equal-weight average of
    nine one-predictor OLS lines (predictor: each sector's last-month return), hold the `top` sectors with the
    largest forecast for one month, each at 1 / top.

    Walk-forward: the lines are refitted at the close of each December Y from `first_refit_year` on, on target months
    up to that close only (expanding, or the last 60 for rolling60), and used for every forecast made in year Y+1.
    Strict: every fit and forecast uses closes up to the decision's own month-end close."""
    name = "sector_combination_forecast"
    defaults = {"sectors": ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"),
                "top": 3, "training": "expanding", "first_refit_year": 2003}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        s = _tickers(self.name, "sectors", p["sectors"])
        _whole(self.name, "top", p["top"], 1)
        if p["top"] > len(s):
            raise ValueError(f"{self.name}: top ({p['top']}) is more than the {len(s)} sectors")
        _one_of(self.name, "training", p["training"], ("expanding", "rolling60"))
        _whole(self.name, "first_refit_year", p["first_refit_year"], 1990)

    @property
    def symbols(self):
        return list(self.params["sectors"])

    # -- the model
    def _monthly_returns(self, panel: Panel, me: np.ndarray) -> np.ndarray:
        """R[k, i]: sector i's total return over the calendar month ending at month-end k (NaN for k = 0)."""
        C = panel.fields["c"][self.symbols].to_numpy(dtype=float)[me]
        R = np.full(C.shape, np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            R[1:] = C[1:] / C[:-1] - 1.0
        return R

    def _refit(self, R: np.ndarray, k_end: int):
        """Nine times nine OLS lines y = a + b x, y = R_i(m+1), x = R_j(m), on the target months m+1 up to
        month-end index k_end (the last 60 of them for rolling60). Pairs with a missing return are left out.
        Returns (a, b), NaN where a line cannot be fitted (fewer than two pairs, or no spread in x)."""
        lo = max(1, k_end - 59) if self.params["training"] == "rolling60" else 1
        x = R[lo - 1:k_end]                                            # R_j(m)    for targets lo .. k_end
        y = R[lo:k_end + 1]                                            # R_i(m+1)
        n_s = len(self.symbols)
        valid = np.isfinite(y)[:, :, None] & np.isfinite(x)[:, None, :]     # (pairs, i, j)
        n = valid.sum(axis=0).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            xb = np.where(valid, x[:, None, :], 0.0).sum(axis=0) / n
            yb = np.where(valid, y[:, :, None], 0.0).sum(axis=0) / n
            dx = np.where(valid, x[:, None, :] - xb[None], 0.0)
            dy = np.where(valid, y[:, :, None] - yb[None], 0.0)
            sxx = (dx * dx).sum(axis=0)
            b = (dx * dy).sum(axis=0) / sxx
            a = yb - b * xb
        bad = (n < 2) | ~(sxx > 0)
        a[bad] = np.nan
        b[bad] = np.nan
        assert a.shape == (n_s, n_s)
        return a, b

    def _picks(self, panel: Panel) -> dict:
        """{index into the month-end list: picked column indexes}; a decision exists in year Z when the refit of
        December Z-1 exists (Z - 1 >= first_refit_year)."""
        me = _month_ends(panel)
        R = self._monthly_returns(panel, me)
        dates = panel.sessions[me]
        december = {d.year: k for k, d in enumerate(dates) if d.month == 12}
        fits: dict = {}
        top = int(self.params["top"])
        out = {}
        for k, d in enumerate(dates):
            y = d.year - 1
            if y < int(self.params["first_refit_year"]) or y not in december:
                continue
            if y not in fits:
                fits[y] = self._refit(R, december[y])
            a, b = fits[y]
            with np.errstate(invalid="ignore"):
                f = (a + b * R[k][None, :]).mean(axis=1)               # NaN unless all nine terms exist
            ok = np.flatnonzero(np.isfinite(f))
            order = ok[np.argsort(-f[ok], kind="stable")]              # ties: the order of `sectors`
            out[k] = order[:top].tolist()
        return out

    def _build(self, panel: Panel, picks: dict):
        top, n = int(self.params["top"]), len(self.symbols)
        vec = {}
        for k, cols in picks.items():
            v = np.zeros(n)
            v[cols] = 1.0 / top
            vec[k] = v
        wn, wd = _held_to_frames_by_month(len(panel.sessions), _month_ends(panel), vec, n)
        return _frame(panel, self.symbols, wn), _frame(panel, self.symbols, wd)

    def weights(self, panel):
        return self._build(panel, self._picks(panel))

    def null_weights(self, panel, rng):
        """Twin: every month with a real pick gets `top` sectors drawn uniformly without replacement from the
        nine; weights and holding dates unchanged."""
        picks = {k: rng.choice(len(self.symbols), size=int(self.params["top"]), replace=False).tolist()
                 for k, cols in self._picks(panel).items() if cols}
        return self._build(panel, picks)


SLATE3 = (RiskControlRelevering, ForeignNightAfterUsFall, MidMonthPayday, TaxDateSettlementWindow,
          VixSettlementDay, LunarNewMoonWindow, CrossAssetVote, SectorCombinationForecast)
_inc.REGISTRY.update({cls.name: cls for cls in SLATE3})


# Slate 4 (the sprint of 2026-12-12) registers its classes when imported; importing it from here keeps every import order working.
from . import slate4  # noqa: E402,F401
