#!/usr/bin/env python
"""Clean-room rebuild of league 4's D08 (predicted dividend run-up) on round 2.

Scored sessions 2020-01-02 to 2021-12-31; every session from 2016-01-04 is history; the scored slice starts flat
(runs of weight that began before 2020-01-02 are dropped from the scored weights until they end).

Built only from: research/drafts/league-4/D08-predicted-dividend-run-up.md (and D03's draft for what D08 inherits),
RECONCILIATION.md's reading choices for D03/D08, research/CONVENTIONS-STOCKS.md v1.4 (sections 1-6),
research/CONVENTIONS.md, and the data files. Plain pandas + numpy; qlab is not imported. Every series is cut at
2021-12-31 immediately after it is read.

Usage: .venv/bin/python research/audits/league4_D08_round2_cleanroom.py
Writes research/audits/league4_D08_round2_cleanroom.json (summary, trades, daily series).
"""
from __future__ import annotations

import json
import math
import os
import sys
from fractions import Fraction

import numpy as np
import pandas as pd

ROOT = "/Users/ishanv/coinflip-lab"
LOCK = pd.Timestamp("2021-12-31")          # lockbox: nothing after this date is used
SCORED_START = pd.Timestamp("2020-01-02")
NY = "America/New_York"

# D08 baseline parameters (draft front matter)
LEAD = 10            # lead_sessions
MAX_HOLD = 10        # max_hold_sessions
YEAR = 252           # year_sessions
CYC_MIN, CYC_MAX = 50, 75
MAX_POS = 20
W1 = 1.0 / MAX_POS

# costs (CONVENTIONS-STOCKS 5)
FLOOR_BP = 0.15
EXTRA_BP = 0.35

OUT_JSON = os.path.join(ROOT, "research/audits/league4_D08_round2_cleanroom.json")
INPUTS = os.path.join(ROOT, "research/audits/league4-inputs")


# ----------------------------------------------------------------------------------------------------------------
# loading (every loader truncates at LOCK right after reading)
# ----------------------------------------------------------------------------------------------------------------
def load_sessions():
    s = pd.read_csv(os.path.join(INPUTS, "sessions_2016_2021.csv"), parse_dates=["date"])["date"]
    s = s[s <= LOCK].reset_index(drop=True)
    with open(os.path.join(INPUTS, "early_closes_2016_2021.txt")) as f:
        ec = {pd.Timestamp(x.strip()) for x in f if x.strip()}
    ec = {x for x in ec if x <= LOCK}
    return s, ec


def load_universe(sessions):
    """U (D x K) from top200.csv and the membership spells of components.csv."""
    top = pd.read_csv(os.path.join(ROOT, "data/reference/sp500/top200.csv"))
    top = top[pd.to_datetime(top["month"] + "-01") <= LOCK].copy()
    comp = pd.read_csv(os.path.join(ROOT, "data/reference/sp500/components.csv"), parse_dates=["date"])
    comp = comp[comp["date"] <= LOCK].reset_index(drop=True)
    dates = list(comp["date"])
    members = [set(s.split(",")) for s in comp["tickers"]]
    spells, open_start, prev = {}, {}, set()
    for i, m in enumerate(members):
        for t in m - prev:
            open_start[t] = i
        for t in prev - m:
            spells.setdefault(t, []).append((dates[open_start.pop(t)], dates[i]))  # end = first day not a member
        prev = m
    for t, s in open_start.items():
        spells.setdefault(t, []).append((dates[s], None))                      # still running at the last row
    keys = sorted(top["key"].unique())
    spell_of = {}
    for k in keys:
        if "_" in k:
            tk, ymd = k.rsplit("_", 1)
            last = pd.Timestamp(ymd)
        else:
            tk, last = k, None
        sp = spells.get(tk, [])
        if last is None or last > LOCK:       # spell still running at 2021-12-31 (in the truncated file)
            cand = [s for s in sp if s[1] is None]
        else:                                  # spell whose last member day is the suffix date
            cand = [s for s in sp if s[1] is not None and s[1] - pd.Timedelta(days=1) == last]
        assert len(cand) == 1, (k, sp)
        spell_of[k] = cand[0]
    kidx = {k: j for j, k in enumerate(keys)}
    D, K = len(sessions), len(keys)
    U = np.zeros((D, K), dtype=np.int8)
    month = sessions.dt.strftime("%Y-%m").values
    top_by_month = top.groupby("month")["key"].apply(list).to_dict()
    for i in range(D):
        for k in top_by_month.get(month[i], []):
            st, en = spell_of[k]
            d = sessions.iloc[i]
            if st <= d and (en is None or d < en):
                U[i, kidx[k]] = 1
    return keys, U, spell_of


def load_daily(key):
    df = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/daily/{key}.csv.gz"))
    df["date"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    df = df[df["date"] <= LOCK].copy()
    da = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/daily_all/{key}.csv.gz"))
    da["date"] = pd.to_datetime(da["t"], utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    da = da[da["date"] <= LOCK]
    df = df.merge(da[["date", "c_all"]], on="date", how="left")
    df = df.sort_values("date").reset_index(drop=True)
    return df


def load_corrections():
    cor = pd.read_csv(os.path.join(ROOT, "data/reference/sp500/action_corrections.csv"), parse_dates=["date"])
    cor = cor[cor["date"] <= LOCK].copy()
    return cor


def load_rf(sessions):
    r = pd.read_csv(os.path.join(ROOT, "data/cache/daily/_IRX.csv.gz"), parse_dates=["date"])
    r = r[r["date"] <= LOCK]
    s = r.set_index("date")["close"].sort_index()
    s = s.reindex(s.index.union(sessions)).ffill().reindex(sessions)
    return np.maximum(s.values / 100.0, 0.0)


def load_spreads():
    with open(os.path.join(INPUTS, "half_spread_bps_stocks_round2.json")) as f:
        js = json.load(f)
    out = {}
    for k, v in js["keys"].items():
        rest = {int(y): float(b) for y, b in (v.get("rest") or {}).items() if b is not None and np.isfinite(b)}
        if rest:
            out[k] = rest
    return out


def load_bars15(key, year):
    p = os.path.join(ROOT, f"data/cache/stocks/bars15/{key}/{year}.csv.gz")
    if year > LOCK.year or not os.path.exists(p):
        return None
    b = pd.read_csv(p)
    ts = pd.to_datetime(b["t"], utc=True).dt.tz_convert(NY).dt.tz_localize(None)
    b["date"] = ts.dt.normalize()
    b["mins"] = ts.dt.hour * 60 + ts.dt.minute          # bar start, minutes after midnight New York time
    b = b[b["date"] <= LOCK]
    return b


# ----------------------------------------------------------------------------------------------------------------
# corporate actions (CONVENTIONS-STOCKS 1a, 1b)
# ----------------------------------------------------------------------------------------------------------------
_RATIOS = sorted({Fraction(p, q) for p in range(1, 51) for q in range(1, 51)})
_RATIO_F = np.array([float(x) for x in _RATIOS])


def snap_split(r, noise):
    j = int(np.argmin(np.abs(_RATIO_F - r)))
    pq = _RATIO_F[j]
    if abs(pq - r) <= max(noise, 1e-3 * r):
        return float(pq)
    return float(r)


def corporate_actions(df, corrections_for_key):
    """Returns DataFrame date, split, dividend, spin_value (one row per event day)."""
    c = df["c"].values.astype(float)
    cs = df["c_split"].values.astype(float)
    cd = df["c_div"].values.astype(float)
    ca = df["c_all"].values.astype(float)
    fs, fv, fa = cs / c, cd / c, ca / c
    n = len(df)
    split = np.ones(n)
    div = np.zeros(n)
    spin = np.zeros(n)
    for e in range(1, n):
        rs = fs[e] / fs[e - 1]
        rv = fv[e] / fv[e - 1]
        ra = fa[e] / fa[e - 1]
        if np.isfinite(rs) and abs(rs - 1) > 0.01:
            noise = 0.01 / cs[e] + 0.01 / cs[e - 1]
            split[e] = snap_split(rs, noise)
        if np.isfinite(rv) and rv - 1 > max(2e-4, 3 * 0.01 / cd[e - 1]):
            div[e] = round(c[e - 1] * (1 - fv[e - 1] / fv[e]), 4)
        if np.isfinite(ra) and np.isfinite(rs) and np.isfinite(rv):
            x = ra / (rs * rv)
            if x - 1 > 0.005:
                spin[e] = c[e - 1] * (1 - 1 / x)
    ev = pd.DataFrame({"date": df["date"].values, "split": split, "dividend": div, "spin_value": spin})
    for r in corrections_for_key.itertuples():
        m = ev["date"] == r.date
        if not m.any():
            print(f"  correction for a date without a daily bar: {r.key} {r.date.date()}", file=sys.stderr)
            continue
        ev.loc[m, "split"] = float(r.split)
        ev.loc[m, "spin_value"] = float(r.spin_value)
    ev = ev[(ev["split"] != 1) | (ev["dividend"] > 0) | (ev["spin_value"] > 0)].reset_index(drop=True)
    return ev


# ----------------------------------------------------------------------------------------------------------------
# the panel (daily fields on the session grid)
# ----------------------------------------------------------------------------------------------------------------
class Panel:
    pass


def build_panel():
    pn = Panel()
    sessions, ec = load_sessions()
    keys, U, spell_of = load_universe(sessions)
    cor = load_corrections()
    D, K = len(sessions), len(keys)
    sidx = {d: i for i, d in enumerate(sessions)}
    O = np.full((D, K), np.nan)
    C = np.full((D, K), np.nan)
    split = np.ones((D, K))
    div = np.zeros((D, K))
    spin = np.zeros((D, K))
    has = np.zeros((D, K), dtype=bool)
    applied = []
    for j, k in enumerate(keys):
        df = load_daily(k)
        ii = df["date"].map(sidx)
        assert ii.notna().all(), k            # every daily date is a session
        ii = ii.astype(int).values
        O[ii, j] = df["o"].values
        C[ii, j] = df["c"].values
        has[ii, j] = True
        ck = cor[cor["key"] == k]
        applied += [(k, str(r.date.date())) for r in ck.itertuples() if (df["date"] == r.date).any()]
        ev = corporate_actions(df, ck)
        ei = ev["date"].map(sidx).astype(int).values
        split[ei, j] = ev["split"].values
        div[ei, j] = ev["dividend"].values
        spin[ei, j] = ev["spin_value"].values
    # known["exdate"]: 1 on an event day, 0 on a day with a daily bar and no event, NaN on a day without a daily bar
    flag = np.where(has, ((split != 1) | (div > 0) | (spin > 0)).astype(float), np.nan)
    night = np.full((D, K), np.nan)
    night[1:] = O[1:] / ((C[:-1] - div[1:] - spin[1:]) / split[1:]) - 1
    day = C / O - 1
    rf = load_rf(sessions)
    cal = np.zeros(D)
    cal[1:] = (sessions.values[1:] - sessions.values[:-1]) / np.timedelta64(1, "D")
    rf_night = np.zeros(D)
    rf_night[1:] = rf[:-1] * cal[1:] / 360.0
    early = np.array([d in ec for d in sessions])
    pn.__dict__.update(dict(sessions=sessions, keys=keys, kidx={k: j for j, k in enumerate(keys)}, U=U, O=O, C=C,
                            split=split, div=div, spin=spin, has=has, flag=flag, night=night, day=day, rf=rf,
                            rf_night=rf_night, early=early, D=D, K=K, spell_of=spell_of,
                            corrections_applied=applied))
    return pn


# ----------------------------------------------------------------------------------------------------------------
# 15-minute bars: the 15:30 price P(d,k) and the 30-minute fills of the engine (CONVENTIONS-STOCKS 2 and 4)
# ----------------------------------------------------------------------------------------------------------------
class Bars:
    def __init__(self, pn):
        self.pn = pn
        self.cache = {}

    def day(self, j, i):
        """(mins, o, c) arrays of key j's 15-minute bars on session i, regular session only, or None."""
        pn = self.pn
        k = pn.keys[j]
        d = pn.sessions.iloc[i]
        ck = (k, d.year)
        if ck not in self.cache:
            b = load_bars15(k, d.year)
            if b is None:
                self.cache[ck] = {}
            else:
                g = {}
                for dd, x in b.groupby("date"):
                    x = x.sort_values("mins")
                    g[dd] = (x["mins"].values, x["o"].values.astype(float), x["c"].values.astype(float))
                self.cache[ck] = g
        r = self.cache[ck].get(d)
        if r is None:
            return None
        mins, o, c = r
        end = 13 * 60 if pn.early[i] else 16 * 60
        m = (mins >= 570) & (mins < end)          # after-hours bars on early-close days are not in the session
        if not m.any():
            return None
        return mins[m], o[m], c[m]

    def p1530(self, j, i):
        r = self.day(j, i)
        if r is None:
            return np.nan
        mins, o, c = r
        cut = (12 * 60 + 30 if self.pn.early[i] else 15 * 60 + 30) - 15   # bars ending at or before 15:30 (12:30)
        m = (mins <= cut) & np.isfinite(c)
        if not m.any():
            return np.nan
        return float(c[m][-1])

    def bar_returns(self, j, i):
        """Returns of the 30-minute bars of session i for a weight held through the whole session (section 4)."""
        pn = self.pn
        B = 7 if pn.early[i] else 13
        O, C = pn.O[i, j], pn.C[i, j]
        fills = np.full(B, np.nan)
        fills[0] = O
        r = self.day(j, i)
        if r is None:
            fills[1:] = C                         # no bars that day: filled at the official close (engine note P2)
            no_bars = True
        else:
            no_bars = False
            mins, o, c = r
            for b in range(1, B):
                lo, hi = 570 + 30 * b, 600 + 30 * b
                inb = (mins >= lo) & (mins < hi)
                if inb.any():
                    fills[b] = o[inb][0]          # first trade in the bar
                else:
                    before = mins < lo
                    if before.any():
                        fills[b] = c[before][-1]  # last trade earlier in the day
                    else:
                        fills[b] = o[mins >= hi][0]   # first later trade of the day
        ret = np.empty(B)
        ret[:-1] = fills[1:] / fills[:-1] - 1
        ret[-1] = C / fills[-1] - 1
        return ret, no_bars


# ----------------------------------------------------------------------------------------------------------------
# costs (CONVENTIONS-STOCKS 5)
# ----------------------------------------------------------------------------------------------------------------
class Costs:
    def __init__(self, pn):
        self.pn = pn
        self.rest = load_spreads()

    def half_spread_bp(self, j, i):
        k = self.pn.keys[j]
        y = self.pn.sessions.iloc[i].year
        rest = self.rest.get(k)
        if rest:
            if y in rest:
                return rest[y], "rest"
            ys = sorted(rest)
            best = min(ys, key=lambda z: (abs(z - y), z))   # nearest sampled year, the earlier on a tie
            return rest[best], "rest_nearest"
        return 0.5 * 0.01 / self.pn.O[i, j] * 1e4, "half_cent"

    def rate(self, j, i):
        hs, src = self.half_spread_bp(j, i)
        return (max(FLOOR_BP, hs) + EXTRA_BP) / 1e4, src


# ----------------------------------------------------------------------------------------------------------------
# D08's signals and the rule
# ----------------------------------------------------------------------------------------------------------------
def signals(pn):
    """(i, j, D1, D4) for every session i that is the 242nd session after D4 with D1..D4 as of i, cycle test passed."""
    out = []
    for j in range(pn.K):
        dv = np.flatnonzero(pn.div[:, j] > 0)
        for m in range(3, len(dv)):
            D1, D4 = dv[m], dv[m - 3]
            i = D4 + YEAR - LEAD
            if i >= pn.D:
                continue
            if m + 1 < len(dv) and dv[m + 1] <= i:
                continue                           # a newer dividend is on or before i: D1..D4 as of i differ
            if i < D1:
                continue
            p = D4 + YEAR
            if not (CYC_MIN <= p - D1 <= CYC_MAX):
                continue
            out.append((int(i), j, int(D1), int(D4)))
    return out


def run_rule(pn, bars, restart_at=None, log=None):
    sig_at = {}
    for (i, j, D1, D4) in signals(pn):
        sig_at.setdefault(i, []).append((j, D1, D4))
    held = {}                                       # j -> entry session
    trades = []                                     # dicts
    stats = dict(signals=sum(len(v) for v in sig_at.values()), cand_U0=0, cand_noP=0, cand_flag1=0,
                 cand_flagnan=0, cand_held=0, candidates=0, bought=0, bumped=0, full_sessions=0)
    for i in range(pn.D):
        if restart_at is not None and i == restart_at:
            for j, e in held.items():
                trades.append(dict(j=j, e=e, x=None, how="dropped_at_restart"))
            held = {}
        sold = set()
        last = i == pn.D - 1
        if not last:
            for j in sorted(held):
                e = held[j]
                f = pn.flag[i + 1, j]
                if f == 1.0 or i == e + MAX_HOLD:
                    trades.append(dict(j=j, e=e, x=i, how="exdate_next" if f == 1.0 else "cap"))
                    sold.add(j)
            for j in sold:
                del held[j]
        if last:
            continue                                # no session d+1: nothing bought on the panel's last session
        cands = []
        for (j, D1, D4) in sig_at.get(i, []):
            if pn.U[i, j] != 1:
                stats["cand_U0"] += 1
                continue
            if j in held or j in sold:
                stats["cand_held"] += 1
                continue
            Pv = bars.p1530(j, i)
            if not np.isfinite(Pv):
                stats["cand_noP"] += 1
                continue
            f = pn.flag[i + 1, j]
            if not (f == 0.0):
                stats["cand_flag1" if f == 1.0 else "cand_flagnan"] += 1
                continue
            sp = pn.split[D1 + 1:i + 1, j]
            sp = np.where(np.isfinite(sp) & (sp > 0), sp, 1.0)
            Y = 4 * pn.div[D1, j] / (Pv * float(np.prod(sp)))
            if not np.isfinite(Y):
                continue
            cands.append((-Y, pn.keys[j], j, Y, Pv, D1, D4))
        stats["candidates"] += len(cands)
        free = MAX_POS - len(held)
        cands.sort()
        take = cands[:max(free, 0)]
        if log is not None and cands:
            log.setdefault("_cands", {})[i] = [(k, Y, Pv, n < max(free, 0)) for n, (_, k, j, Y, Pv, D1, D4)
                                               in enumerate(cands)]
        if len(cands) > free:
            stats["full_sessions"] += 1
            stats["bumped"] += len(cands) - max(free, 0)
        for (_, k, j, Y, Pv, D1, D4) in take:
            held[j] = i
            stats["bought"] += 1
            if log is not None:
                log[(j, i)] = dict(Y=Y, P=Pv, D1=D1, D4=D4, n_cands=len(cands), free=free)
    for j, e in held.items():
        trades.append(dict(j=j, e=e, x=None, how="end_of_panel"))
    return trades, stats


# ----------------------------------------------------------------------------------------------------------------
# daily results (CONVENTIONS-STOCKS 4 and 6)
# ----------------------------------------------------------------------------------------------------------------
def held_path(pn, j, e, x):
    """Sessions whose night and bars a trade bought at the close of e holds, and how it ends.

    Section 4: a session without a daily bar carries the weight with return 0; 5 sessions in a row without a bar end
    the holding at the close of the last session with one (at zero if that close is below half the close 20 sessions
    earlier). Returns (list of held sessions with bars, exit session, ended_by)."""
    xe = pn.D - 1 if x is None else x
    out = []
    i = e + 1
    while i <= pn.D - 1:
        if i > xe and pn.has[i - 1, j]:
            break                                   # sold at the close of the rule's exit session
        if pn.has[i, j]:
            if i > xe:                              # the exit was waiting for a fillable moment: sold at this open
                return out, ("open", i), "rule_delayed"
            out.append(i)
            i += 1
            continue
        g = i                                      # a run of sessions without a daily bar starts here
        while g <= pn.D - 1 and not pn.has[g, j]:
            g += 1
        if g - i >= 5 or g > pn.D - 1:
            last = i - 1
            c20 = pn.C[last - 20, j] if last - 20 >= 0 else np.nan
            failed = not (np.isfinite(c20) and pn.C[last, j] >= 0.5 * c20)
            return out, ("close", last), ("failed" if failed else "stopped_trading")
        i = g                                      # short gap: weight carried with return 0, move counted at g's night
    if x is None:
        return out, None, "end_of_panel"
    return out, ("close", xe), "rule"


def daily_results(pn, bars, costs, trades, i0, bar_level=True):
    D = pn.D
    nseg = np.zeros(D)              # night excess before costs
    cost_close = np.zeros(D)        # cost of transitions at the close of session i (charged on the night of i+1)
    cost_open = np.zeros(D)         # cost of transitions at the open of session i (bar 0 of i)
    B = 13
    bseg = np.zeros((D, B))         # bar-segment returns (sum over keys of weight x bar return)
    dseg = np.zeros(D)              # one day segment per session (the plain close-to-close variant)
    wsum_night = np.zeros(D)
    wsum_day = np.zeros(D)
    rows = []
    no_bar_days = 0
    for t in trades:
        j, e, x = t["j"], t["e"], t["x"]
        path, exit_, ended_by = held_path(pn, j, e, x)
        r_entry, src_e = costs.rate(j, e)
        cost_close[e] += W1 * r_entry
        r_exit = np.nan
        src_x = None
        if exit_ is not None:
            kind, xi = exit_
            r_exit, src_x = costs.rate(j, xi)
            (cost_close if kind == "close" else cost_open)[xi] += W1 * r_exit
        gross = 1.0
        prev_close = pn.C[e, j]
        for i in path:
            nr = pn.O[i, j] / ((prev_close - pn.div[i, j] - pn.spin[i, j]) / pn.split[i, j]) - 1
            dr = pn.C[i, j] / pn.O[i, j] - 1
            assert np.isfinite(nr) and np.isfinite(dr), (pn.keys[j], i)
            nseg[i] += W1 * (nr - pn.rf_night[i])
            wsum_night[i] += W1
            wsum_day[i] += W1
            dseg[i] += W1 * dr
            if bar_level:
                br, nob = bars.bar_returns(j, i)
                no_bar_days += int(nob)
                bseg[i, :len(br)] += W1 * br
            gross *= (1 + nr) * (1 + dr)
            prev_close = pn.C[i, j]
        if exit_ is not None and exit_[0] == "open":
            xi = exit_[1]
            nr = pn.O[xi, j] / ((prev_close - pn.div[xi, j] - pn.spin[xi, j]) / pn.split[xi, j]) - 1
            nseg[xi] += W1 * (nr - pn.rf_night[xi])
            wsum_night[xi] += W1
            gross *= 1 + nr
        rows.append(dict(key=pn.keys[j], entry=str(pn.sessions.iloc[e].date()),
                         exit=None if exit_ is None else str(pn.sessions.iloc[exit_[1]].date()),
                         exit_at=None if exit_ is None else exit_[0], rule_exit=t["how"], ended_by=ended_by,
                         sessions_held=len(path), gross=gross - 1,
                         cost_entry_bp=r_entry * 1e4, cost_exit_bp=None if exit_ is None else r_exit * 1e4,
                         cost_src=src_e))
    s = slice(i0, D)
    n = D - i0
    cprev = np.zeros(D)
    cprev[1:] = cost_close[:-1]
    # the slice starts flat; the first scored night carries no weight from the history (checked below)
    night_net = nseg - cprev
    if bar_level:
        bars_net = bseg.copy()
        bars_net[:, 0] -= cost_open
        prod_net = np.prod(1 + bars_net, axis=1)
        prod_gross = np.prod(1 + bseg, axis=1)
    else:
        prod_net = 1 + dseg - cost_open
        prod_gross = 1 + dseg
    net = (1 + night_net) * prod_net - 1
    gross = (1 + nseg) * prod_gross - 1
    cost = cprev + cost_open
    held_any = (wsum_night > 0) | (wsum_day > 0)
    return dict(net=net[s], gross=gross[s], cost=cost[s], held_any=held_any[s], wsum_night=wsum_night[s],
                wsum_day=wsum_day[s], dates=pn.sessions.iloc[s].reset_index(drop=True), n=n,
                trades=pd.DataFrame(rows), no_bar_days=no_bar_days,
                first_night_weight=float(wsum_night[i0]), first_night_cost=float(cprev[i0]))


def nw_t(x):
    x = np.asarray(x, float)
    n = len(x)
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    u = x - x.mean()
    s = (u @ u) / n
    for l in range(1, L + 1):
        s += 2 * (1 - l / (L + 1)) * (u[l:] @ u[:-l]) / n
    return x.mean() / math.sqrt(s / n), L


def summarize(res):
    net, gross, cost = res["net"], res["gross"], res["cost"]
    t, L = nw_t(net)
    sd = net.std(ddof=1)
    return dict(sessions=int(res["n"]), first=str(res["dates"].iloc[0].date()), last=str(res["dates"].iloc[-1].date()),
                trades=int(len(res["trades"])),
                mean_excess_annual=float(net.mean() * 252), gross_mean_excess_annual=float(gross.mean() * 252),
                cost_annual=float(cost.mean() * 252), vol_annual=float(sd * math.sqrt(252)),
                sharpe=float(net.mean() / sd * math.sqrt(252)), t_hac=float(t), nw_lags=L,
                t_hac_gross=float(nw_t(gross)[0]),
                share_sessions_with_position=float(res["held_any"].mean()),
                exposure_nights=float(res["wsum_night"].mean()), mean_positions=float(res["wsum_day"].mean() * 20))


# ----------------------------------------------------------------------------------------------------------------
# hand check: recompute trades from the raw files, without the panel arrays or the derivation functions above
# ----------------------------------------------------------------------------------------------------------------
def hand_check_trade(key, entry, exit_):
    ses = pd.read_csv(os.path.join(INPUTS, "sessions_2016_2021.csv"), parse_dates=["date"])["date"]
    ses = list(ses[ses <= LOCK])
    pos = {d: i for i, d in enumerate(ses)}
    raw = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/daily/{key}.csv.gz"))
    raw["date"] = pd.to_datetime(raw["t"].str[:10])          # 04:00/05:00 UTC = midnight New York: same date
    raw = raw[raw["date"] <= LOCK].reset_index(drop=True)
    alla = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/daily_all/{key}.csv.gz"))
    alla["date"] = pd.to_datetime(alla["t"].str[:10])
    alla = alla[alla["date"] <= LOCK]
    raw = raw.merge(alla[["date", "c_all"]], on="date")
    # dividends, splits, spin-offs by the section-1a ratios, written out again
    r_div = (raw["c_div"] / raw["c"]) / (raw["c_div"] / raw["c"]).shift(1)
    thr = np.maximum(2e-4, 0.03 / raw["c_div"].shift(1))
    raw["is_div"] = (r_div - 1) > thr
    raw["amt"] = (raw["c"].shift(1) * (1 - 1 / r_div)).round(4)
    r_spl = (raw["c_split"] / raw["c"]) / (raw["c_split"] / raw["c"]).shift(1)
    r_all = (raw["c_all"] / raw["c"]) / (raw["c_all"] / raw["c"]).shift(1)
    raw["is_split"] = (r_spl - 1).abs() > 0.01
    raw["is_spin"] = (r_all / (r_spl * r_div) - 1) > 0.005
    raw["event"] = raw["is_div"] | raw["is_split"] | raw["is_spin"]
    e, x = pd.Timestamp(entry), pd.Timestamp(exit_)
    divs = raw[raw["is_div"] & (raw["date"] <= e)].tail(4)
    D4, D1 = divs["date"].iloc[0], divs["date"].iloc[-1]
    n_d4_to_e = pos[e] - pos[D4]
    p = ses[pos[D4] + 252]
    gap_pred = pos[D4] + 252 - pos[D1]
    nxt = raw[raw["event"] & (raw["date"] > e)].iloc[0]
    # universe
    top = pd.read_csv(os.path.join(ROOT, "data/reference/sp500/top200.csv"))
    top = top[pd.to_datetime(top["month"] + "-01") <= LOCK]
    in_top = bool(((top["month"] == e.strftime("%Y-%m")) & (top["key"] == key)).any())
    # the 15:30 price from the raw 15-minute rows
    b = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/bars15/{key}/{e.year}.csv.gz"))
    tt = pd.to_datetime(b["t"], utc=True).dt.tz_convert(NY)
    b = b[(tt.dt.date == e.date()) & (tt.dt.strftime("%H:%M") <= "15:15") & (tt.dt.strftime("%H:%M") >= "09:30")]
    P = float(b["c"].iloc[-1])
    yld = 4 * float(divs["amt"].iloc[-1]) / P
    rows = raw.set_index("date")
    Ce, Cx = float(rows.loc[e, "c"]), float(rows.loc[x, "c"])
    held = [d for d in ses if e < d <= x]
    no_event_inside = not bool(rows.loc[held, "event"].any())
    with open(os.path.join(INPUTS, "half_spread_bps_stocks_round2.json")) as f:
        sp = json.load(f)["keys"].get(key, {}).get("rest", {})
    def side(d):
        if str(d.year) in sp:
            hs = sp[str(d.year)]
        elif sp:
            ys = sorted(int(y) for y in sp)
            hs = sp[str(min(ys, key=lambda z: (abs(z - d.year), z)))]
        else:
            hs = 0.5 * 0.01 / float(rows.loc[d, "o"]) * 1e4
        return max(0.15, hs) + 0.35
    irx = pd.read_csv(os.path.join(ROOT, "data/cache/daily/_IRX.csv.gz"), parse_dates=["date"])
    irx = irx[irx["date"] <= LOCK].set_index("date")["close"]
    d1 = held[0]
    rf_e = max(float(irx[irx.index <= e].iloc[-1]) / 100, 0.0)
    rf_night = rf_e * (d1 - e).days / 360
    r1 = float(rows.loc[d1, "c"]) / Ce - 1
    return dict(key=key, entry=entry, exit=exit_,
                dividends_used={str(d.date()): float(a) for d, a in zip(divs["date"], divs["amt"])},
                D4=str(D4.date()), D1=str(D1.date()), sessions_D4_to_entry=n_d4_to_e, predicted_exdate=str(p.date()),
                predicted_gap_p_minus_D1=gap_pred, in_top200_month=in_top,
                next_event_after_entry=str(nxt["date"].date()),
                next_event_is_dividend=bool(nxt["is_div"]),
                exit_is_session_before_event=ses[pos[nxt["date"]] - 1] == x,
                sessions_held=len(held), no_event_inside_hold=no_event_inside,
                P_1530=P, trailing_yield=yld, close_entry=Ce, close_exit=Cx, gross_close_to_close=Cx / Ce - 1,
                cost_entry_bp=side(e), cost_exit_bp=side(x), first_night_rf=rf_night,
                first_session_contribution=W1 * (r1 - rf_night) - W1 * side(e) / 1e4)


def hand_check_yield(key, d):
    """Y(d,k) from the raw files: 4 x latest dividend (section 1a ratio) / (15:30 price x splits since)."""
    raw = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/daily/{key}.csv.gz"))
    raw["date"] = pd.to_datetime(raw["t"].str[:10])
    raw = raw[(raw["date"] <= LOCK) & (raw["date"] <= d)].reset_index(drop=True)
    fv = raw["c_div"] / raw["c"]
    r = fv / fv.shift(1)
    isd = (r - 1) > np.maximum(2e-4, 0.03 / raw["c_div"].shift(1))
    last = raw[isd].iloc[-1]
    amt = round(float(raw["c"].shift(1)[isd].iloc[-1] * (1 - 1 / r[isd].iloc[-1])), 4)
    fs = raw["c_split"] / raw["c"]
    rs = (fs / fs.shift(1))[raw["date"] > last["date"]]
    spl = float(np.prod(np.where((rs - 1).abs() > 0.01, rs, 1.0)))
    b = pd.read_csv(os.path.join(ROOT, f"data/cache/stocks/bars15/{key}/{d.year}.csv.gz"))
    tt = pd.to_datetime(b["t"], utc=True).dt.tz_convert(NY)
    b = b[(tt.dt.date == d.date()) & (tt.dt.strftime("%H:%M") <= "15:15")]
    P = float(b["c"].iloc[-1])
    return dict(last_div_date=str(last["date"].date()), last_div=amt, splits_since=spl, P=P, Y=4 * amt / (P * spl))


def main():
    pn = build_panel()
    bars = Bars(pn)
    costs = Costs(pn)
    i0 = int(np.flatnonzero(pn.sessions == SCORED_START)[0])
    log = {}
    trades, stats = run_rule(pn, bars, log=log)
    carried = [t for t in trades if t["e"] < i0 and (t["x"] is None or t["x"] >= i0)]
    scored = sorted([t for t in trades if t["e"] >= i0], key=lambda t: (t["e"], pn.keys[t["j"]]))
    res = daily_results(pn, bars, costs, scored, i0, bar_level=True)
    assert res["first_night_weight"] == 0 and res["first_night_cost"] == 0
    summ = summarize(res)
    summ["entries_in_round2_by_rule"] = len(scored)
    summ["carried_into_2020_01_02_and_dropped"] = len(carried)
    summ["open_at_panel_end"] = int(sum(1 for t in scored if t["x"] is None))
    tr = res["trades"]
    summ["exits"] = tr["rule_exit"].value_counts().to_dict()
    summ["ended_by"] = tr["ended_by"].value_counts().to_dict()
    summ["held_sessions_hist"] = tr["sessions_held"].value_counts().sort_index().to_dict()
    summ["cost_sources_entry"] = tr["cost_src"].value_counts().to_dict()
    sc_stats = dict(stats)
    # sessions in round 2 where the 20 places were full (more candidates than free places)
    variants = {}
    r1 = daily_results(pn, bars, costs, scored, i0, bar_level=False)
    variants["one_day_segment_no_bar_compounding"] = summarize(r1)
    # costs doubled
    costs2 = Costs(pn)
    costs2.rate = lambda j, i, _c=costs: (lambda r: (2 * r[0], r[1]))(_c.rate(j, i))
    variants["costs_doubled"] = summarize(daily_results(pn, bars, costs2, scored, i0, bar_level=True))
    # the other reading of "start flat": the rule itself restarts with 20 free places on 2020-01-02
    tr_b, _ = run_rule(pn, bars, restart_at=i0)
    sc_b = sorted([t for t in tr_b if t["e"] >= i0 and t["how"] != "dropped_at_restart"],
                  key=lambda t: (t["e"], pn.keys[t["j"]]))
    variants["rule_restarted_flat_on_2020_01_02"] = summarize(daily_results(pn, bars, costs, sc_b, i0, True))
    # hand checks
    hc = [hand_check_trade(r.key, r.entry, r.exit) for r in tr.head(3).itertuples()]
    # first round-2 session where the places bind: candidates, yields, who was bought
    bind = None
    cl = log.pop("_cands", {})
    for i in range(i0, pn.D - 1):
        got = [(pn.keys[j], v) for (j, e), v in log.items() if e == i]
        if got and got[0][1]["n_cands"] > got[0][1]["free"]:
            bind = dict(date=str(pn.sessions.iloc[i].date()), free=got[0][1]["free"], n_cands=got[0][1]["n_cands"],
                        candidates=[dict(key=k, Y=Y, P=Pv, bought=b, hand=hand_check_yield(k, pn.sessions.iloc[i]))
                                    for (k, Y, Pv, b) in cl[i]])
            break
    daily = pd.DataFrame({"date": res["dates"].dt.strftime("%Y-%m-%d"), "net": res["net"], "gross": res["gross"],
                          "cost": res["cost"], "positions": np.round(res["wsum_day"] * 20).astype(int)})
    out = dict(rule="D08", round="league-4 round 2", scored=[str(SCORED_START.date()), str(LOCK.date())],
               history_from=str(pn.sessions.iloc[0].date()), panel_keys=pn.K,
               corrections_applied=pn.corrections_applied, summary=summ, rule_stats_all_sessions=sc_stats,
               variants=variants, hand_check_first_three=hc, first_binding_session=bind,
               trades=tr.to_dict(orient="records"), daily=daily.to_dict(orient="list"))
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps(summ, indent=1, default=str))
    for k, v in variants.items():
        print(k, {a: round(b, 5) if isinstance(b, float) else b for a, b in v.items()})
    for h in hc:
        print(json.dumps(h, default=str))
    print("first binding session:", bind)
    return out


def compare():
    """Run only after the clean-room numbers are saved: compares the saved JSON with the lab's round-2 files.
    Prints the table; does not change the saved JSON."""
    mine = json.load(open(OUT_JSON))
    lab = json.load(open(os.path.join(ROOT, "research/reports/league-4/round2.json")))["rows"]["D08"]
    s = mine["summary"]
    print(f"{'field':28s} {'clean room':>20s} {'lab':>20s} {'difference':>12s}")
    for k in ["sessions", "trades", "mean_excess_annual", "gross_mean_excess_annual", "cost_annual", "vol_annual",
              "sharpe", "t_hac"]:
        print(f"{k:28s} {s[k]!r:>20} {lab[k]!r:>20} {s[k] - lab[k]:12.3g}")
    rel = abs(s["mean_excess_annual"] - lab["mean_excess_annual"]) / abs(lab["mean_excess_annual"])
    print("mean within 10% relative or 0.10 points:", rel <= 0.10 or abs(s["mean_excess_annual"] - lab["mean_excess_annual"]) <= 0.001)
    print("trades within 2%:", abs(s["trades"] - lab["trades"]) <= 0.02 * lab["trades"])
    print("t within 0.15:", abs(s["t_hac"] - lab["t_hac"]) <= 0.15)
    d = pd.DataFrame(mine["daily"]).set_index("date")["net"]
    d.index = pd.to_datetime(d.index)
    ld = pd.read_csv(os.path.join(ROOT, "research/reports/league-4/round2_daily.csv"), index_col=0, parse_dates=True)
    ld = ld[ld.index <= LOCK]["D08"]
    assert list(ld.index) == list(d.index)
    diff = d - ld
    print("daily: sessions", len(d), "correlation", float(np.corrcoef(d, ld)[0, 1]), "max |difference|",
          float(diff.abs().max()))
    print(pd.DataFrame({"clean_room": d, "lab": ld, "difference": diff}).reindex(
        diff.abs().sort_values(ascending=False).index[:5]).to_string())


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare()
    else:
        main()
