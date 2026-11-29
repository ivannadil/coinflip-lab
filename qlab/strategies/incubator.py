"""Incubator strategies: one class per hypothesis family.

Nothing in this file is approved for anything. A class earns a place in
strategies/approved.py only by passing the gates in research/gates.py, and only a
frozen copy (name + version + parameters) is promoted.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal, config
from ..data.panel import Panel
from .base import Strategy


def _flag_frame(flags, sessions, symbol) -> pd.DataFrame:
    return pd.DataFrame({symbol: np.asarray(flags, dtype=float)}, index=sessions)


class OvernightHold(Strategy):
    """Own the asset from every close to the next open; hold cash during the day."""
    name = "overnight_hold"
    always_on = True
    defaults = {"symbol": "SPY"}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        wn[:] = 1.0
        return wn, wd


class ConditionalOvernight(Strategy):
    """Own the asset overnight only when the condition held at the close.

    down_day: today's open-to-close return was negative.
    high_vix: VIX closed above its trailing one-year median.
    Both read the closing value, so the order goes in near the close using the
    price a few minutes before it (near_close_proxy).
    """
    name = "conditional_overnight"
    near_close_proxy = True
    defaults = {"symbol": "SPY", "condition": "down_day", "vix_window": 252}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        sym = self.params["symbol"]
        wn, wd = self._zeros(panel)
        if self.params["condition"] == "down_day":
            cond = panel.r_day()[sym] < 0
        elif self.params["condition"] == "high_vix":
            vix = panel.aux["VIX"]
            cond = vix > vix.rolling(self.params["vix_window"], min_periods=60).median()
        elif self.params["condition"] == "down_day_high_vix":
            vix = panel.aux["VIX"]
            cond = (panel.r_day()[sym] < 0) & (vix > vix.rolling(self.params["vix_window"], min_periods=60).median())
        else:
            raise ValueError(self.params["condition"])
        # condition observed at the close of t-1 sets the night that ends at the open of t
        wn[sym] = cond.shift(1).fillna(False).astype(float).to_numpy()
        return wn, wd


class TurnOfMonth(Strategy):
    """Own the asset for the last `pre` and first `post` sessions of each month."""
    name = "turn_of_month"
    defaults = {"symbol": "SPY", "pre": 1, "post": 3}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        mp = cal.month_positions(panel.sessions)
        flags = (mp["from_end"] <= self.params["pre"]) | (mp["from_start"] <= self.params["post"])
        w = _flag_frame(flags, panel.sessions, self.params["symbol"])
        return w.copy(), w.copy()


class MonthEndWindow(Strategy):
    """Own the asset for the last `window` sessions of each month, optionally
    leaving out the final `skip_last` sessions. Entered at the close before the
    window, exited at a close."""
    name = "month_end_window"
    defaults = {"symbol": "TLT", "window": 3, "skip_last": 0}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        mp = cal.month_positions(panel.sessions)
        flags = (mp["from_end"] <= self.params["window"]) & (mp["from_end"] > self.params["skip_last"])
        w = _flag_frame(flags, panel.sessions, self.params["symbol"])
        return w.copy(), w.copy()


def load_fomc_dates(scheduled_only: bool = True) -> pd.DatetimeIndex:
    df = pd.read_csv(config.REFERENCE / "fomc_dates.csv", parse_dates=["date"])
    if scheduled_only:
        df = df[df["scheduled"] == 1]   # unscheduled actions were not known in advance
    return pd.DatetimeIndex(df["date"]).normalize()


class EventDay(Strategy):
    """Own the asset from the close before a scheduled event to the close of the event day.

    events: "fomc" (scheduled announcement days), "opex_week", "pre_holiday".
    segment: "both", "night" (close to open only) or "day" (open to close only).
    vix_min_pct: if set, trade only when VIX two closes earlier was above that
        percentile of its trailing year (two closes earlier is known for certain
        when the order is sent, so the strategy stays strict).
    """
    name = "event_day"
    defaults = {"symbol": "SPY", "events": "fomc", "segment": "both", "vix_min_pct": None, "vix_window": 252}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def _flags(self, panel: Panel) -> pd.Series:
        sess = panel.sessions
        ev = self.params["events"]
        if ev == "fomc":
            return pd.Series(sess.isin(load_fomc_dates()), index=sess)
        if ev == "opex_week":
            return cal.opex_week_flags(sess)
        if ev == "pre_holiday":
            return cal.pre_holiday_flags(sess)
        raise ValueError(ev)

    def weights(self, panel):
        flags = self._flags(panel)
        pct = self.params["vix_min_pct"]
        if pct is not None:
            vix = panel.aux["VIX"].shift(2)
            level = vix.rolling(self.params["vix_window"], min_periods=60).quantile(pct)
            flags = flags & (vix > level).fillna(False)
        w = _flag_frame(flags, panel.sessions, self.params["symbol"])
        wn, wd = w.copy(), w.copy()
        if self.params["segment"] == "night":
            wd[:] = 0.0
        elif self.params["segment"] == "day":
            wn[:] = 0.0
        return wn, wd


class RebalanceFlow(Strategy):
    """Lean against month-end rebalancing by balanced funds (Harvey, Mazzoleni & Melone).

    A simulated 60/40 stock/bond portfolio drifts with returns and is reset to 60/40
    at each month-end close. In the last `window` sessions of the month, if stocks
    are overweight (funds must sell stocks and buy bonds) hold the bond fund for the
    next session; if stocks are underweight hold the stock fund. `threshold` is the
    minimum drift, in weight points, needed to act. The signal is read at the close
    (lag=0, near-close) or one close earlier (lag=1, strict).
    """
    name = "rebalance_flow"
    near_close_proxy = True
    defaults = {"stock": "SPY", "bond": "IEF", "window": 5, "threshold": 0.0, "lag": 0, "target": 0.60,
                "skip_last": 0}

    def __init__(self, **params):
        super().__init__(**params)
        self.near_close_proxy = self.params["lag"] == 0

    @property
    def symbols(self):
        return [self.params["stock"], self.params["bond"]]

    def drift_signal(self, panel: Panel) -> pd.Series:
        """Stock weight minus target at each close, for the simulated balanced fund."""
        st, bd, target = self.params["stock"], self.params["bond"], self.params["target"]
        rcc = panel.r_cc()
        rs, rb = rcc[st].to_numpy(), rcc[bd].to_numpy()
        last_of_month = (cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy()
        w = np.full(len(rs), np.nan)
        cur = target
        for i in range(len(rs)):
            if np.isnan(rs[i]) or np.isnan(rb[i]):
                cur = target
                continue
            grown = cur * (1.0 + rs[i])
            cur = grown / (grown + (1.0 - cur) * (1.0 + rb[i]))
            w[i] = cur
            if last_of_month[i]:
                cur = target
        return pd.Series(w - target, index=panel.sessions)

    def _active(self, panel: Panel) -> pd.Series:
        mp = cal.month_positions(panel.sessions)
        return (mp["from_end"] <= self.params["window"]) & (mp["from_end"] > self.params["skip_last"])

    def weights(self, panel):
        st, bd = self.params["stock"], self.params["bond"]
        wn, wd = self._zeros(panel)
        sig = self.drift_signal(panel).shift(1 + self.params["lag"])   # known before the close of t-1
        active = self._active(panel)
        thr = self.params["threshold"]
        hold_bond = active & (sig > thr)
        hold_stock = active & (sig < -thr)
        for frame in (wn, wd):
            frame[bd] = hold_bond.astype(float).to_numpy()
            frame[st] = hold_stock.astype(float).to_numpy()
        return wn, wd

    def null_weights(self, panel, rng):
        """Coin-flip twin: same sessions in the market, but each month a coin decides
        which of the two funds is held. Tests the signal, not the calendar window."""
        st, bd = self.params["stock"], self.params["bond"]
        wn, wd = self.weights(panel)
        held = (wn[st] + wn[bd]) > 0
        months = panel.sessions.to_period("M")
        flip = pd.Series(rng.random(len(months.unique())) < 0.5, index=months.unique())
        pick_stock = pd.Series(flip.reindex(months).to_numpy(), index=panel.sessions)
        for frame in (wn, wd):
            frame[st] = (held & pick_stock).astype(float).to_numpy()
            frame[bd] = (held & ~pick_stock).astype(float).to_numpy()
        return wn, wd


class DipBuy(Strategy):
    """Buy after a sharp short-run fall and hold a few sessions: being paid to supply
    liquidity when sellers are in a hurry (Nagel 2012). Optionally only when VIX is high.

    Trigger at the close of s: the `lookback`-day return is below -z times its usual
    size. Enter at the next open, exit at the close `hold` sessions later.
    """
    name = "dip_buy"
    defaults = {"symbol": "SPY", "lookback": 3, "z": 1.5, "hold": 3, "vol_window": 63, "vix_min": None}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        sym, L, hold = self.params["symbol"], self.params["lookback"], self.params["hold"]
        c = panel.fields["c"][sym]
        ret_l = c / c.shift(L) - 1.0
        vol = c.pct_change().rolling(self.params["vol_window"], min_periods=40).std()
        trig = ret_l <= -self.params["z"] * vol * np.sqrt(L)
        if self.params["vix_min"] is not None:
            trig = trig & (panel.aux["VIX"] >= self.params["vix_min"])
        trig = trig.fillna(False)
        wn, wd = self._zeros(panel)
        day = pd.Series(False, index=panel.sessions)
        night = pd.Series(False, index=panel.sessions)
        for k in range(1, hold + 1):
            day |= trig.shift(k, fill_value=False)
            if k >= 2:
                night |= trig.shift(k, fill_value=False)
        wd[sym] = day.astype(float).to_numpy()
        wn[sym] = night.astype(float).to_numpy()
        return wn, wd


SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLU", "XLP", "XLY", "XLI", "XLB"]


class SectorIntramonthMomentum(Strategy):
    """Hold the strongest sectors in the stretch before month-end selling pressure.

    From session D-`first` to D-`last` before the last session D of the month, hold
    the `top` sector funds with the best trailing `lookback`-day return, equal
    weight. Ranking uses closes two sessions before the window opens (strict).
    """
    name = "sector_intramonth_momentum"
    defaults = {"top": 3, "lookback": 252, "first": 10, "last": 5, "sectors": None}

    @property
    def symbols(self):
        return list(self.params["sectors"] or SECTORS)

    def _window(self, panel: Panel) -> pd.Series:
        mp = cal.month_positions(panel.sessions)
        # D-k is the session with from_end == k+1
        return (mp["from_end"] <= self.params["first"] + 1) & (mp["from_end"] >= self.params["last"] + 1)

    def _picks(self, panel: Panel, rng: np.random.Generator | None = None) -> pd.DataFrame:
        syms, top = self.symbols, self.params["top"]
        c = panel.fields["c"][syms]
        mom = (c / c.shift(self.params["lookback"]) - 1.0).shift(2)
        window = self._window(panel)
        w = pd.DataFrame(0.0, index=panel.sessions, columns=syms)
        months = panel.sessions.to_period("M")
        for m in months.unique():
            in_m = (months == m) & window.to_numpy()
            if not in_m.any():
                continue
            first_pos = int(np.argmax(in_m))
            ranks = mom.iloc[first_pos].dropna()
            if len(ranks) < top:
                continue
            chosen = list(rng.choice(ranks.index, size=top, replace=False)) if rng is not None \
                else list(ranks.sort_values(ascending=False).index[:top])
            w.loc[in_m, chosen] = 1.0 / top
        return w

    def weights(self, panel):
        w = self._picks(panel)
        return w.copy(), w.copy()

    def null_weights(self, panel, rng):
        """Coin-flip twin: same window, sectors drawn at random."""
        w = self._picks(panel, rng)
        return w.copy(), w.copy()


class RandomWindows(Strategy):
    """No-edge strategy for calibrating the gates: each month, hold the asset for a
    randomly placed block of `k` consecutive sessions. It has market exposure and
    therefore earns part of the equity premium, but it has no timing skill."""
    name = "random_windows"
    defaults = {"symbol": "SPY", "k": 4, "seed": 0}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        rng = np.random.default_rng(self.params["seed"])
        k = self.params["k"]
        flags = np.zeros(len(panel.sessions), dtype=bool)
        months = panel.sessions.to_period("M")
        # draw once per calendar month in a fixed order so truncating the panel
        # cannot change earlier draws
        all_months = pd.period_range("1990-01", months[-1], freq="M")
        draws = dict(zip(all_months, rng.random(size=len(all_months))))
        month_len = cal.month_positions(panel.sessions)["n"].to_numpy()
        for m in months.unique():
            idx = np.where(months == m)[0]
            n_m = int(month_len[idx[0]])                      # sessions in the full calendar month
            first_pos = n_m - int(cal.month_positions(panel.sessions)["from_end"].iloc[idx[0]])  # 0-based position of idx[0]
            start = int(draws[m] * (n_m - k + 1))            # uniform over every placement that fits
            sel = [i for i in idx if start <= first_pos + (i - idx[0]) < start + k]
            flags[sel] = True
        w = _flag_frame(flags, panel.sessions, self.params["symbol"])
        return w.copy(), w.copy()


class CoinFlipControl(Strategy):
    """Control bot: each session a seeded coin decides whether to own the asset from
    the previous close to that session's close. Same instruments, costs and holding
    period as a typical real bot, and no information at all."""
    name = "coin_flip_control"
    defaults = {"symbol": "SPY", "p": 0.2, "seed": 1}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        import hashlib
        seed, p = self.params["seed"], self.params["p"]
        draws = [int(hashlib.sha256(f"{seed}:{d.date()}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
                 for d in panel.sessions]
        flags = np.array(draws) < p
        w = _flag_frame(flags, panel.sessions, self.params["symbol"])
        return w.copy(), w.copy()


# ---------------------------------------------------------------- added 2026-11-28 (weekly sprint)
# New classes only. Nothing above this line changed: a listed bot's class is frozen.

class RebalanceFlowOneSide(RebalanceFlow):
    """One side of the month-end rebalancing rule, the other side held in cash.

    Same simulated 60/40 drift signal and window as RebalanceFlow. side="stock" owns
    the stock fund only on the sessions where the parent rule would own it (stocks
    underweight); side="bond" owns the bond fund only where the parent would own it
    (stocks overweight). Every other session is cash.
    """
    name = "rebalance_flow_side"
    defaults = {**RebalanceFlow.defaults, "side": "stock"}

    def _drop_other(self, wn, wd):
        side = self.params["side"]
        if side not in ("stock", "bond"):
            raise ValueError(side)
        other = self.params["bond"] if side == "stock" else self.params["stock"]
        wn[other] = 0.0
        wd[other] = 0.0
        return wn, wd

    def weights(self, panel):
        return self._drop_other(*super().weights(panel))

    def null_weights(self, panel, rng):
        """Coin-flip twin: the parent's twin (same window sessions, a monthly coin picks
        stock or bond), with the other side's picks left in cash. So in each month the
        coin decides whether this side is held over the whole window. Tests the drift
        signal against the plain month-end calendar.

        Built from the parent's two-sided holdings on purpose. Until 2026-11-29 it called
        the parent's twin, which reads `self.weights`, here already one-sided: the twin was
        then a random half of this strategy's own trades and could never hold a session the
        strategy did not (found in review before any card used this class)."""
        st, bd = self.params["stock"], self.params["bond"]
        wn, wd = RebalanceFlow.weights(self, panel)
        held = (wn[st] + wn[bd]) > 0
        months = panel.sessions.to_period("M")
        flip = pd.Series(rng.random(len(months.unique())) < 0.5, index=months.unique())
        pick_stock = pd.Series(flip.reindex(months).to_numpy(), index=panel.sessions)
        for frame in (wn, wd):
            frame[st] = (held & pick_stock).astype(float).to_numpy()
            frame[bd] = (held & ~pick_stock).astype(float).to_numpy()
        return self._drop_other(wn, wd)


def load_macro_dates(reports=("CPI", "EMPSIT")) -> pd.DatetimeIndex:
    """BLS release dates. Rows marked scheduled == 0 (delayed or moved releases) are
    left out: their dates were not on the calendar a month ahead. Empty means 'not
    known to be moved' (1994 to 1996, all opened and read) and is kept."""
    if isinstance(reports, str):                 # a bare "CPI" would otherwise be read letter by letter
        reports = (reports,)
    unknown = set(reports) - {"CPI", "EMPSIT"}
    if unknown or not reports:
        raise ValueError(f"unknown report name(s) {sorted(unknown)}; known: CPI, EMPSIT")
    df = pd.read_csv(config.REFERENCE / "macro_release_dates.csv", parse_dates=["date"])
    df = df[df["report"].isin(list(reports))]
    df = df[df["scheduled"].fillna(1) != 0]
    return pd.DatetimeIndex(df["date"]).normalize().unique()


class MacroEventDay(EventDay):
    """Own the asset from the close before a scheduled CPI or Employment Situation
    release (08:30 New York, before the open) to the close of the release day.
    reports: "CPI", "EMPSIT" or "CPI,EMPSIT". segment and VIX filter as EventDay."""
    name = "macro_event_day"
    defaults = {"symbol": "SPY", "reports": "CPI,EMPSIT", "segment": "both", "vix_min_pct": None,
                "vix_window": 252}

    def _flags(self, panel):
        reports = tuple(r.strip() for r in str(self.params["reports"]).split(","))
        unknown = set(reports) - {"CPI", "EMPSIT"}
        if unknown or not reports:
            raise ValueError(f"macro_event_day: unknown report name(s) {sorted(unknown)}; known: CPI, EMPSIT")
        return pd.Series(panel.sessions.isin(load_macro_dates(reports)), index=panel.sessions)


class MonthlyTrend(Strategy):
    """Slow trend reference (a benchmark, not an original edge): at each month-end
    close compare the asset's adjusted close with the mean of its last `months`
    month-end closes (that month included). If above, own the asset from the next
    open to the open after the following month-end; otherwise cash. Decided after
    the close, acted on at the next open, so no near-close assumption is needed."""
    name = "monthly_trend"
    defaults = {"symbol": "SPY", "months": 10}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        sym, k = self.params["symbol"], int(self.params["months"])
        c = panel.fields["c"][sym]
        me = (cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy()
        me_close = c[me]
        sig_me = (me_close > me_close.rolling(k, min_periods=k).mean()).astype(float)
        sig_me[me_close.rolling(k, min_periods=k).mean().isna()] = 0.0
        day = sig_me.reindex(panel.sessions).shift(1).ffill().fillna(0.0)
        night = day.shift(1).fillna(0.0)
        wn, wd = self._zeros(panel)
        wd[sym] = day.to_numpy()
        wn[sym] = night.to_numpy()
        return wn, wd


class MonthlyTrendBasket(Strategy):
    """Slow trend sleeve over several funds, each in its own equal slot (card H022).

    Per fund, the MonthlyTrend rule: at each month-end close compare the adjusted
    close with the mean of its last `months` month-end closes (that month included).
    If above, the fund's slot (1 / number of funds) owns it from the next open to the
    open after the following month-end; otherwise the slot is cash. Slots never lend
    to each other. Decided after the close, acted on at the next open (strict)."""
    name = "monthly_trend_basket"
    defaults = {"symbols": ("SPY", "EFA", "EEM", "IEF", "GLD"), "months": 10}

    @property
    def symbols(self):
        return list(self.params["symbols"])

    def weights(self, panel):
        syms, k = self.symbols, int(self.params["months"])
        me = (cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy()
        slot = 1.0 / len(syms)
        wn, wd = self._zeros(panel)
        for sym in syms:
            me_close = panel.fields["c"][sym][me]
            avg = me_close.rolling(k, min_periods=k).mean()
            sig = (me_close > avg).astype(float)
            sig[avg.isna()] = 0.0
            day = sig.reindex(panel.sessions).shift(1).ffill().fillna(0.0)
            wd[sym] = (slot * day).to_numpy()
            wn[sym] = (slot * day.shift(1).fillna(0.0)).to_numpy()
        return wn, wd


# Mean-reversion batch of 2026-11-28 (cards H017 to H020). New classes only.

def _band_state(close: pd.Series, length: int, k: float) -> pd.Series:
    """On/off state after each close for the lower-band rule (cards H017 and H018).

    At the close of t the band uses the last `length` closes, t included: the middle
    line M is their mean and S their population standard deviation (divide by
    `length`). Off turns on at a close below M - k*S; on turns off at the first later
    close at or above M. A second close below the band while on changes nothing.
    No stop and no time limit. If the close, or any close in its window, is missing,
    the state is carried unchanged. Each band depends only on its own window."""
    c = close.to_numpy(dtype=float)
    mid = np.full(len(c), np.nan)
    low = np.full(len(c), np.nan)
    if len(c) >= length:
        win = np.lib.stride_tricks.sliding_window_view(c, length)
        m = win.mean(axis=1)                      # NaN when any close in the window is missing
        mid[length - 1:] = m
        low[length - 1:] = m - k * win.std(axis=1)   # numpy's default is the population figure
    state = np.zeros(len(c), dtype=bool)
    on = False
    for i in range(len(c)):
        if np.isfinite(c[i]) and np.isfinite(mid[i]) and np.isfinite(low[i]):
            if not on and c[i] < low[i]:
                on = True
            elif on and c[i] >= mid[i]:
                on = False
        state[i] = on
    return pd.Series(state, index=close.index)


def _timed(target: pd.DataFrame, timing: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Turn weights decided after each close into (night, day) weights.

    close: traded in that same closing auction (near-close), so night[s] and day[s]
           both carry the decision made after the close of s-1.
    open:  traded in the next opening auction (strict), so day[s] carries the decision
           made after the close of s-1 and night[s] the one made after the close of s-2."""
    day = target.shift(1).fillna(0.0)
    if timing == "close":
        return day.copy(), day
    if timing == "open":
        return target.shift(2).fillna(0.0), day
    raise ValueError(f"timing must be 'close' or 'open', not {timing!r}")


class BandReversion(Strategy):
    """Card H017: own the fund from a close below its lower Bollinger band until the
    first close at or above the band's middle line. 100% of capital while on."""
    name = "band_reversion"
    near_close_proxy = True
    defaults = {"symbol": "SPY", "length": 20, "k": 2.0, "timing": "close"}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["timing"] not in ("close", "open"):
            raise ValueError(f"timing must be 'close' or 'open', not {self.params['timing']!r}")
        self.near_close_proxy = self.params["timing"] == "close"

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        sym = self.params["symbol"]
        state = _band_state(panel.fields["c"][sym], int(self.params["length"]), float(self.params["k"]))
        target = pd.DataFrame({sym: state.astype(float)}, index=panel.sessions)
        return _timed(target, self.params["timing"])


BAND_SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")


class SectorBandReversion(Strategy):
    """Card H018: the H017 band rule run separately on each sector fund's own price.

    After each close, with n sectors on, every sector that is on gets weight
    1 / max(max_slots, n); the rest is cash. When n changes, every held sector is
    resized at the same auction."""
    name = "sector_band_reversion"
    near_close_proxy = True
    defaults = {"sectors": BAND_SECTORS, "length": 20, "k": 2.0, "timing": "close", "max_slots": 3}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["timing"] not in ("close", "open"):
            raise ValueError(f"timing must be 'close' or 'open', not {self.params['timing']!r}")
        self.near_close_proxy = self.params["timing"] == "close"

    @property
    def symbols(self):
        return list(self.params["sectors"])

    def _target(self, panel: Panel) -> pd.DataFrame:
        """Weight per sector decided after each close (row t is after the close of t)."""
        length, k = int(self.params["length"]), float(self.params["k"])
        on = pd.DataFrame({s: _band_state(panel.fields["c"][s], length, k) for s in self.symbols},
                          index=panel.sessions).astype(float)
        n = on.sum(axis=1)
        w = on.div(np.maximum(float(self.params["max_slots"]), n), axis=0)
        total = w.sum(axis=1)
        over = total > 1.0                         # rounding only: n * (1/n) can land a hair above 1
        w.loc[over] = w.loc[over].div(total[over], axis=0)
        return w

    def weights(self, panel):
        return _timed(self._target(panel), self.params["timing"])

    def null_weights(self, panel, rng):
        """Coin-flip twin: one random relabelling of the sectors. The twin's weight for
        sector p(i) is the strategy's weight for sector i on every segment, so timing,
        the number held, exposure and cost are identical; only which sector is held
        changes."""
        wn, wd = self.weights(panel)
        p = rng.permutation(len(self.symbols))
        tn, td = np.empty_like(wn.to_numpy()), np.empty_like(wd.to_numpy())
        tn[:, p], td[:, p] = wn.to_numpy(), wd.to_numpy()
        return (pd.DataFrame(tn, index=wn.index, columns=wn.columns),
                pd.DataFrame(td, index=wd.index, columns=wd.columns))


class WeightedReversalIndex(Strategy):
    """Card H019: own the fund for the next close-to-close session when a weighted sum
    of its last daily returns is negative (weights listed most recent first).

    X[t] = w1*r[t] + w2*r[t-1] + ...; on when X[t] < 0, and X[t] == 0 is off.
    lag 0: the signal at the close of t is traded in that closing auction (near-close).
    lag 1: the same holding decided one close earlier (strict)."""
    name = "weighted_reversal_index"
    near_close_proxy = True
    defaults = {"symbol": "SPY", "weights": (4, 3, 2, 1), "lag": 0}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["lag"] not in (0, 1):
            raise ValueError(f"lag must be 0 or 1, not {self.params['lag']!r}")
        self.near_close_proxy = self.params["lag"] == 0

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def signal(self, panel: Panel) -> pd.Series:
        """1.0 when on, 0.0 when off, after each close. Undefined values (the first
        sessions) are off; a later missing close carries the previous signal."""
        c = panel.fields["c"][self.params["symbol"]]
        r = c / c.shift(1) - 1.0
        x = sum(float(w) * r.shift(i) for i, w in enumerate(self.params["weights"]))
        return (x < 0).astype(float).where(x.notna()).ffill().fillna(0.0)

    def weights(self, panel):
        sym = self.params["symbol"]
        held = self.signal(panel).shift(1 + int(self.params["lag"])).fillna(0.0)
        wn, wd = self._zeros(panel)
        wn[sym] = held.to_numpy()
        wd[sym] = held.to_numpy()
        return wn, wd


class HighVolumeDownDay(Strategy):
    """Card H020: after a session that closed down on unusually high volume, own the
    fund from the next open. Strict: the day's volume is known only after the close.

    Signal at t: adjusted close[t] < adjusted close[t-1], and volume[t] strictly
    above `ratio` times the median volume of the previous `window` sessions (t not
    included). A missing or zero volume anywhere in that span means no signal.
    hold "day": day[t+1] only. hold "open_to_open": day[t+1] and night[t+2]."""
    name = "high_volume_down_day"
    defaults = {"symbol": "SPY", "window": 20, "ratio": 1.5, "hold": "day"}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["hold"] not in ("day", "open_to_open"):
            raise ValueError(f"hold must be 'day' or 'open_to_open', not {self.params['hold']!r}")

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def _parts(self, panel: Panel) -> tuple[pd.Series, pd.Series]:
        """(down day, volume ratio). The ratio is NaN where it is not defined."""
        sym, window = self.params["symbol"], int(self.params["window"])
        c = panel.fields["c"][sym]
        v = panel.fields["v"][sym].astype(float)
        v = v.where(v > 0)                         # zero volume is treated as missing
        median = v.shift(1).rolling(window, min_periods=window).median()
        return (c < c.shift(1)), v / median

    def signal(self, panel: Panel) -> pd.Series:
        down, ratio = self._parts(panel)
        return (down & (ratio > float(self.params["ratio"]))).fillna(False).astype(bool)

    def _hold(self, panel: Panel, sig: pd.Series):
        sym = self.params["symbol"]
        wn, wd = self._zeros(panel)
        wd[sym] = sig.shift(1, fill_value=False).astype(float).to_numpy()
        if self.params["hold"] == "open_to_open":
            wn[sym] = sig.shift(2, fill_value=False).astype(float).to_numpy()
        return wn, wd

    def weights(self, panel):
        return self._hold(panel, self.signal(panel))

    def null_weights(self, panel, rng):
        """Coin-flip twin: keep "down day", choose among down days by chance. The pool
        is every down day with a defined volume ratio that is followed by another
        session. For each calendar year the twin draws as many pool sessions as the
        strategy has signals there, without replacement, and holds after each exactly
        as the strategy does."""
        down, ratio = self._parts(panel)
        pool = (down & ratio.notna()).fillna(False).astype(bool)
        pool.iloc[-1] = False                      # nothing can be held after the last session
        sig = self.signal(panel) & pool
        years = panel.sessions.year
        pick = pd.Series(False, index=panel.sessions)
        for y in np.unique(years[sig.to_numpy()]):
            in_year = np.flatnonzero((years == y) & pool.to_numpy())
            n = int((sig.to_numpy() & (years == y)).sum())
            pick.iloc[rng.choice(in_year, size=n, replace=False)] = True
        return self._hold(panel, pick)


REGISTRY = {cls.name: cls for cls in (
    OvernightHold, ConditionalOvernight, TurnOfMonth, MonthEndWindow, EventDay, RebalanceFlow, DipBuy,
    SectorIntramonthMomentum, RandomWindows, CoinFlipControl,
    RebalanceFlowOneSide, MacroEventDay, MonthlyTrend, MonthlyTrendBasket,
    BandReversion, SectorBandReversion, WeightedReversalIndex, HighVolumeDownDay,
)}


def make(name: str, params: dict | None = None) -> Strategy:
    if name not in REGISTRY:
        raise KeyError(f"unknown strategy {name!r}; known: {sorted(REGISTRY)}")
    return REGISTRY[name](**(params or {}))


# Slate 2 (2026-11-29): the classes live in slate2.py, which registers them in REGISTRY when imported.
from . import slate2  # noqa: E402,F401
