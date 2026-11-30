#!/usr/bin/env python
"""Clean-room rebuild of league-4 rule D09 on round 2 (scored 2020-01-02 .. 2021-12-31).

Written from the draft cards only (D09, D05, RECONCILIATION.md items for D01/D05), research/CONVENTIONS-STOCKS.md
(sections 1 to 6; version 1.4 first, then the data rules of versions 1.5 and 1.6 from the page's change lists),
research/CONVENTIONS.md and the raw files in data/ plus research/audits/league4-inputs/.
Plain pandas + numpy; qlab is not imported; nothing after 2021-12-31 is read into any computation (every series is
truncated right after loading).  Paper trading only.

Usage:
    .venv/bin/python research/audits/league4_D09_round2_cleanroom.py            # build under 1.6 + save own numbers
    .venv/bin/python research/audits/league4_D09_round2_cleanroom.py --compare  # (after saving) compare with lab
    .venv/bin/python research/audits/league4_D09_round2_cleanroom.py --compare-1.5  # vs round2-withdrawn-1.5/
    .venv/bin/python research/audits/league4_D09_round2_cleanroom.py --compare-1.4  # vs round2-withdrawn/
"""
import json
import math
import os
import re
import sys
import time
from fractions import Fraction

import numpy as np
import pandas as pd

ROOT = "/Users/ishanv/coinflip-lab"
INP = f"{ROOT}/research/audits/league4-inputs"
OUT_JSON = f"{ROOT}/research/audits/league4_D09_round2_cleanroom.json"
CACHE = "/private/tmp/claude-501/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/scratchpad/d09cache"
LOCK = pd.Timestamp("2021-12-31")
SCORE_START = pd.Timestamp("2020-01-02")
FUNDS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
NY = "America/New_York"

# D09 = D05 with hold 10 and 2 picks (draft params)
FORMATION = 5
HOLD = 10
PICKS = 2
MAXPOS = 20
WEIGHT = 1.0 / 20
BETA_WIN = 120
BETA_MIN = 80
FLOOR_BP = 0.15
EXTRA_BP = 0.35
VERSION = "1.6"  # conventions version; "1.4" and "1.5" reproduce the earlier audits


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ----------------------------------------------------------------------------------------------------------------
# Calendar
# ----------------------------------------------------------------------------------------------------------------
def load_calendar():
    S = pd.to_datetime(pd.read_csv(f"{INP}/sessions_2016_2021.csv").date)
    S = S[S <= LOCK].reset_index(drop=True)
    early = {pd.Timestamp(x) for x in open(f"{INP}/early_closes_2016_2021.txt").read().split()}
    early = {d for d in early if d <= LOCK}
    assert early <= set(S)
    nb = np.array([7 if d in early else 13 for d in S])
    return S, early, nb


# ----------------------------------------------------------------------------------------------------------------
# Universe: top200 lists + membership spells from components.csv
# ----------------------------------------------------------------------------------------------------------------
def load_universe(S):
    t2 = pd.read_csv(f"{ROOT}/data/reference/sp500/top200.csv")
    t2 = t2[t2.month <= "2021-12"].copy()
    keys = sorted(t2.key.unique())
    comp = pd.read_csv(f"{ROOT}/data/reference/sp500/components.csv", parse_dates=["date"])
    comp = comp[comp.date <= LOCK].sort_values("date").reset_index(drop=True)
    spells = {}
    prev = set()
    for d, s in zip(comp.date, comp.tickers):
        cur = set(s.split(","))
        for t in cur - prev:
            spells.setdefault(t, []).append([d, None])
        for t in prev - cur:
            spells[t][-1][1] = d  # first change date without the ticker (exclusive end)
        prev = cur
    key_spell = {}
    for k in keys:
        m = re.match(r"^(.*)_(\d{8})$", k)
        if m and pd.Timestamp(m.group(2)) <= LOCK:
            tk, last = m.group(1), pd.Timestamp(m.group(2))
            cand = [sp for sp in spells.get(tk, []) if sp[1] is not None and sp[1] - pd.Timedelta(days=1) == last]
        else:
            tk = m.group(1) if m else k
            cand = [sp for sp in spells.get(tk, []) if sp[1] is None]  # running at the (truncated) last row
        assert len(cand) == 1, (k, spells.get(tk))
        key_spell[k] = tuple(cand[0])
    K = len(keys)
    kidx = {k: i for i, k in enumerate(keys)}
    month_of = S.dt.strftime("%Y-%m").values
    U = np.zeros((len(S), K), dtype=bool)
    lists = {m: set(g.key) for m, g in t2.groupby("month")}
    for i, d in enumerate(S):
        lst = lists.get(month_of[i])
        if not lst:
            continue
        for k in lst:
            st, en = key_spell[k]
            if st <= d and (en is None or d < en):
                U[i, kidx[k]] = True
    # sanity: every listed key's spell covers its month's first session
    fs = t2.groupby("month").first_session.first()
    for m, g in t2.groupby("month"):
        d0 = pd.Timestamp(fs[m])
        for k in g.key:
            st, en = key_spell[k]
            assert st <= d0 and (en is None or d0 < en), (m, k)
    return keys, U, key_spell, t2


# ----------------------------------------------------------------------------------------------------------------
# Stock daily bars and corporate actions (conventions 1a, corrections 1b)
# ----------------------------------------------------------------------------------------------------------------
def snap_ratio(r, tol):
    """Nearest p/q (p, q in 1..50); kept only if within tol (relative) of r, else r itself (A3)."""
    best, bd = None, None
    for q in range(1, 51):
        p = round(r * q)
        for pp in (p - 1, p, p + 1):
            if 1 <= pp <= 50:
                v = pp / q
                dd = abs(v / r - 1)
                if bd is None or dd < bd:
                    best, bd = v, dd
    return best if bd <= tol else r


def rounding_unit(x):
    # Alpaca adjusted closes: 2 decimals at or above $1, 4 decimals below (seen in the files)
    return np.where(np.abs(x) < 1.0, 0.00005, 0.005)


def corporate_actions(df):
    """df: one key's daily rows (consecutive rows), columns c, c_split, c_div, c_all. Returns split, div, spin."""
    c = df.c.values
    fs = df.c_split.values / c
    fv = df.c_div.values / c
    fa = df.c_all.values / c
    n = len(df)
    split = np.ones(n)
    div = np.zeros(n)
    spin = np.zeros(n)
    events = []
    for e in range(1, n):
        rs = fs[e] / fs[e - 1]
        rv = fv[e] / fv[e - 1]
        ra = fa[e] / fa[e - 1]
        if not (np.isfinite(rs) and np.isfinite(rv) and np.isfinite(ra)):
            continue
        if abs(rs - 1) > 0.01:
            cs = df.c_split.values
            noise = float(rounding_unit(cs[e]) / abs(cs[e]) + rounding_unit(cs[e - 1]) / abs(cs[e - 1]))
            split[e] = snap_ratio(rs, max(0.001, noise))
            events.append(("split", e, split[e]))
        thr = max(2e-4, 3 * 0.01 / df.c_div.values[e - 1])
        if rv - 1 > thr:
            div[e] = round(c[e - 1] * (1 - fv[e - 1] / fv[e]), 4)
            events.append(("div", e, div[e]))
        x = ra / (rs * rv)
        if x - 1 > 0.005:
            spin[e] = c[e - 1] * (1 - 1 / x)
            events.append(("spin", e, spin[e]))
    return split, div, spin, events


def load_stock_daily(keys, S, drop_zero_volume=False, outage=None):
    D, K = len(S), len(keys)
    sidx = pd.Series(np.arange(D), index=S)
    O = np.full((D, K), np.nan)
    C = np.full((D, K), np.nan)
    SPL = np.ones((D, K))
    DIV = np.zeros((D, K))
    SPIN = np.zeros((D, K))
    has_bar = np.zeros((D, K), dtype=bool)
    ev_rows = []
    zero_rows = []
    outage_rows = []
    nonsession = 0
    for j, k in enumerate(keys):
        a = pd.read_csv(f"{ROOT}/data/cache/stocks/daily/{k}.csv.gz")
        b = pd.read_csv(f"{ROOT}/data/cache/stocks/daily_all/{k}.csv.gz")
        for x in (a, b):
            x["date"] = pd.to_datetime(x.t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
        a = a[a.date <= LOCK]
        b = b[b.date <= LOCK]
        df = a.merge(b[["date", "c_all"]], on="date", how="left").sort_values("date").reset_index(drop=True)
        ins = df.date.isin(S)
        nonsession += int((~ins).sum())
        df = df[ins].reset_index(drop=True)
        if drop_zero_volume:
            zv = (df.v <= 0).values
            for dz in df.date[zv]:
                zero_rows.append((k, dz.strftime("%Y-%m-%d")))
            df = df[~zv].reset_index(drop=True)  # no daily bar; events are derived across the gap
        if outage is not None:
            ov = outage[sidx[df.date].values, j]
            for dz in df.date[ov]:
                outage_rows.append((k, dz.strftime("%Y-%m-%d")))
            df = df[~ov].reset_index(drop=True)  # 1.6: an outage day is no daily bar either
        if len(df) == 0:
            continue
        sp, dv, sv, events = corporate_actions(df)
        ii = sidx[df.date].values
        O[ii, j] = df.o.values
        C[ii, j] = df.c.values
        SPL[ii, j] = sp
        DIV[ii, j] = dv
        SPIN[ii, j] = sv
        has_bar[ii, j] = True
        for kind, e, val in events:
            ev_rows.append((k, df.date[e].strftime("%Y-%m-%d"), kind, float(val)))
    # corrections (override split and spin_value, never the dividend)
    corr = pd.read_csv(f"{ROOT}/data/reference/sp500/action_corrections.csv", parse_dates=["date"])
    corr = corr[corr.date <= LOCK]
    kidx = {k: i for i, k in enumerate(keys)}
    applied = []
    for r in corr.itertuples():
        if r.key in kidx and r.date in set(S):
            i, j = sidx[r.date], kidx[r.key]
            applied.append((r.key, r.date.strftime("%Y-%m-%d"), float(SPL[i, j]), float(SPIN[i, j]), r.split, r.spin_value))
            SPL[i, j] = r.split
            SPIN[i, j] = r.spin_value
    return (dict(O=O, C=C, SPL=SPL, DIV=DIV, SPIN=SPIN, has_bar=has_bar), ev_rows, applied, nonsession, zero_rows,
            outage_rows)


# ----------------------------------------------------------------------------------------------------------------
# Stock 15-minute bars -> 30-minute bars' first-trade open and last-trade close per (session, bar, key)
# ----------------------------------------------------------------------------------------------------------------
def load_stock_bars(keys, S, nb):
    D, K = len(S), len(keys)
    sidx = pd.Series(np.arange(D), index=S)
    sess_len = np.where(nb == 13, 390, 210)
    o30 = np.full((D, 13, K), np.nan)
    c30 = np.full((D, 13, K), np.nan)
    years_present = {}
    for j, k in enumerate(keys):
        yrs = []
        for y in range(2016, 2022):
            p = f"{ROOT}/data/cache/stocks/bars15/{k}/{y}.csv.gz"
            if not os.path.exists(p):
                continue
            yrs.append(y)
            b = pd.read_csv(p)
            if len(b) == 0:
                continue
            t = pd.to_datetime(b.t, utc=True).dt.tz_convert(NY)
            date = t.dt.tz_localize(None).dt.normalize()
            b = b[(date <= LOCK).values]
            t = t[(date <= LOCK).values]
            date = date[(date <= LOCK).values]
            ok = date.isin(S).values
            b, t, date = b[ok], t[ok], date[ok]
            si = sidx[date].values
            mins = (t.dt.hour * 60 + t.dt.minute).values - 570
            keep = (mins >= 0) & (mins < sess_len[si]) & (b.n.values > 0)
            b = b[keep]
            si = si[keep]
            mins = mins[keep]
            bb = mins // 30
            order = np.lexsort((mins, si))
            si, bb, oo, cc = si[order], bb[order], b.o.values[order], b.c.values[order]
            key = si * 13 + bb
            # first open and last close per (session, 30-min bar)
            first = np.ones(len(key), dtype=bool)
            first[1:] = key[1:] != key[:-1]
            last = np.ones(len(key), dtype=bool)
            last[:-1] = key[1:] != key[:-1]
            o30[si[first], bb[first], j] = oo[first]
            c30[si[last], bb[last], j] = cc[last]
        years_present[k] = yrs
    return o30, c30, years_present


# ----------------------------------------------------------------------------------------------------------------
# Sector funds: Yahoo daily (split-adjusted to today) + one-minute bars (raw)
# ----------------------------------------------------------------------------------------------------------------
def load_funds(S, nb):
    D = len(S)
    sidx = pd.Series(np.arange(D), index=S)
    sess_len = np.where(nb == 13, 390, 210)
    lastmin = np.where(nb == 13, 359, 179)  # bars ending at or before 15:30 / 12:30
    out = {}
    for f in FUNDS:
        d = pd.read_csv(f"{ROOT}/data/cache/daily/{f}.csv.gz", parse_dates=["date"])
        d = d[d.date <= LOCK].set_index("date").sort_index()
        # split factor between each date and the last loaded row (Yahoo split column, ratio > 0 and != 1)
        spl = d.split.where((d.split > 0) & (d.split != 1), 1.0)
        later = spl[::-1].cumprod()[::-1].shift(-1).fillna(1.0)  # product of splits strictly after the date
        dd = d.reindex(S)
        O = dd.open.values
        Cc = dd.close.values
        dv = dd.dividend.fillna(0).values
        prevC = np.r_[np.nan, Cc[:-1]]
        night = O / (prevC - dv) - 1
        # minute bars (raw): P_f(d) = last trade in bars ending at or before 15:30 (12:30); first minute open
        Pf = np.full(D, np.nan)
        firsto = np.full(D, np.nan)
        for y in range(2016, 2022):
            m = pd.read_csv(f"{ROOT}/data/cache/minute/{f}/{y}.csv.gz")
            t = pd.to_datetime(m.t, utc=True).dt.tz_convert(NY)
            date = t.dt.tz_localize(None).dt.normalize()
            ok = (date <= LOCK).values & date.isin(S).values
            m, t, date = m[ok], t[ok], date[ok]
            si = sidx[date].values
            mins = (t.dt.hour * 60 + t.dt.minute).values - 570
            keep = (mins >= 0) & (mins < sess_len[si])
            m, si, mins = m[keep], si[keep], mins[keep]
            order = np.lexsort((mins, si))
            si, mins, oo, cc = si[order], mins[order], m.o.values[order], m.c.values[order]
            first = np.ones(len(si), dtype=bool)
            first[1:] = si[1:] != si[:-1]
            firsto[si[first]] = oo[first]
            sel = mins <= lastmin[si]
            s2, c2 = si[sel], cc[sel]
            last = np.ones(len(s2), dtype=bool)
            last[:-1] = s2[1:] != s2[:-1]
            Pf[s2[last]] = c2[last]
        # Yahoo-to-raw scale: the splits after each date visible up to 2021 times the later splits, which are
        # estimated from the data (median ratio of the raw first-minute open to Yahoo's open, 2017-2021)
        later_s = later.reindex(S).values
        ratio = firsto / (O * later_s)
        S_post = float(np.nanmedian(ratio[(S >= "2017-01-01").values]))
        S_post_snap = float(Fraction(S_post).limit_denominator(4))
        assert abs(S_post / S_post_snap - 1) < 2e-3, (f, S_post)
        scale = later_s * S_post_snap
        out[f] = dict(O=O, C=Cc, div=dv, night=night, Pf=Pf, firsto=firsto, scale=scale, post_split=S_post_snap)
    return out


# ----------------------------------------------------------------------------------------------------------------
def stop_early_mask(o30, has_bar, nb):
    """1.5, change 1: key-days with a daily bar but no traded bar at or after bar n_bars - 2 (the last bar that ends
    by the 15:45 decision)."""
    D, B, K = o30.shape
    bad = np.zeros((D, K), dtype=bool)
    for d in range(D):
        late = np.isfinite(o30[d, nb[d] - 2: nb[d], :]).any(axis=0)
        anyb = np.isfinite(o30[d, : nb[d], :]).any(axis=0)
        bad[d] = has_bar[d] & anyb & ~late  # (a key-day with no traded bar at all is already all-missing)
    return bad


def outage_mask(keys, S, nb, o30, years_present, reading="year_file"):
    """1.6, change 1: a key-day whose bars stop early (1.5, change 1) and whose daily volume is below 40% of its median
    daily volume over the 20 sessions before (zero-volume placeholder rows not counted).
    reading "year_file": the stop-early test applies where the key has a bar file for the year (a key-day without any
    bar in such a year counts, e.g. AXP 2021-10-25); "all": also key-years without a bar file."""
    D, K = len(S), len(keys)
    sidx = pd.Series(np.arange(D), index=S)
    V = np.full((D, K), np.nan)
    for j, k in enumerate(keys):
        a = pd.read_csv(f"{ROOT}/data/cache/stocks/daily/{k}.csv.gz", usecols=["t", "v"])
        a["date"] = pd.to_datetime(a.t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
        a = a[(a.date <= LOCK) & a.date.isin(S)]
        V[sidx[a.date].values, j] = a.v.values
    real = np.isfinite(V) & (V > 0)
    Vr = np.where(real, V, np.nan)
    med = np.full((D, K), np.nan)
    for d in range(1, D):
        w = Vr[max(0, d - 20): d]
        ok = np.isfinite(w).any(axis=0)
        if ok.any():
            med[d, ok] = np.nanmedian(w[:, ok], axis=0)
    yfile = np.zeros((D, K), dtype=bool)
    yrs = S.dt.year.values
    for j, k in enumerate(keys):
        for y in years_present[k]:
            yfile[yrs == y, j] = True
    stop = np.zeros((D, K), dtype=bool)
    for d in range(D):
        late = np.isfinite(o30[d, nb[d] - 2: nb[d], :]).any(axis=0)
        anyb = np.isfinite(o30[d, : nb[d], :]).any(axis=0)
        scope = (anyb | yfile[d]) if reading == "year_file" else np.ones(K, dtype=bool)
        stop[d] = real[d] & ~late & scope
    with np.errstate(invalid="ignore"):
        out = stop & np.isfinite(med) & (V < 0.4 * med)
    ratio = np.where(stop, V / med, np.nan)
    return out, ratio


def build_panel(version=None):
    version = version or VERSION
    assert version in ("1.4", "1.5", "1.6", "1.6A")
    os.makedirs(CACHE, exist_ok=True)
    S, early, nb = load_calendar()
    keys, U, key_spell, t2 = load_universe(S)
    p = f"{CACHE}/panel_v{version}.npz"
    if os.path.exists(p):
        z = np.load(p, allow_pickle=True)
        if list(z["keys"]) == keys:
            log(f"panel {version} from cache")
            daily = {n: z[n] for n in ("O", "C", "SPL", "DIV", "SPIN", "has_bar")}
            meta = json.loads(str(z["meta"]))
            funds = json.loads(str(z["funds_json"]))
            funds = {f: {k: (np.array(v, dtype=float) if isinstance(v, list) else v) for k, v in d.items()}
                     for f, d in funds.items()}
            return dict(S=S, early=early, nb=nb, keys=keys, U=U, key_spell=key_spell, t2=t2, o30=z["o30"],
                        c30=z["c30"], funds=funds, meta=meta, version=version, **daily)
    log("loading stock 15-minute bars")
    o30, c30, years_present = load_stock_bars(keys, S, nb)
    outage, ratio, outage_list = None, None, []
    if version in ("1.6", "1.6A"):
        outage, ratio = outage_mask(keys, S, nb, o30, years_present,
                                    reading="year_file" if version == "1.6" else "all")
        for d, k in zip(*np.nonzero(outage)):
            outage_list.append((S[d].strftime("%Y-%m-%d"), keys[k], bool(U[d, k]), float(ratio[d, k])))
    log(f"loading stock daily bars ({version})")
    daily, ev_rows, applied, nonsession, zero_rows, outage_rows = load_stock_daily(
        keys, S, drop_zero_volume=(version != "1.4"), outage=outage)
    blanked = []
    if version != "1.4":
        real_or_outage = daily["has_bar"] | (outage if outage is not None else False)
        bad = stop_early_mask(o30, real_or_outage, nb)
        for d, k in zip(*np.nonzero(bad)):
            blanked.append((S[d].strftime("%Y-%m-%d"), keys[k], bool(U[d, k])))
        o30 = np.where(bad[:, None, :], np.nan, o30)
        c30 = np.where(bad[:, None, :], np.nan, c30)
    log("loading funds")
    funds = load_funds(S, nb)
    meta = dict(events=ev_rows, corrections_applied=applied, nonsession_rows=nonsession, years_present=years_present,
                zero_volume_rows_dropped=zero_rows, stop_early_keydays_blanked=blanked, outage_keydays=outage_list)
    fj = {f: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in d.items()} for f, d in funds.items()}
    np.savez_compressed(p, keys=np.array(keys), o30=o30, c30=c30, meta=json.dumps(meta), funds_json=json.dumps(fj),
                        **daily)
    return dict(S=S, early=early, nb=nb, keys=keys, U=U, key_spell=key_spell, t2=t2, o30=o30, c30=c30, funds=funds,
                meta=meta, version=version, **daily)


# ----------------------------------------------------------------------------------------------------------------
# Returns used by the sector map and the beta (total close-to-close), and the trading-hours pieces
# ----------------------------------------------------------------------------------------------------------------
def stock_night(P):
    O, C, SPL, DIV, SPIN = P["O"], P["C"], P["SPL"], P["DIV"], P["SPIN"]
    prevC = np.vstack([np.full((1, O.shape[1]), np.nan), C[:-1]])
    return O / ((prevC - DIV - SPIN) / SPL) - 1


def fifteen_thirty_price(P):
    """P(d,k): last finite 30-minute close among bars 0..L(d), L(d) = n_bars - 2 (11 full, 5 early)."""
    c30 = P["c30"]
    D, B, K = c30.shape
    Lb = P["nb"] - 2
    Pd = np.full((D, K), np.nan)
    for d in range(D):
        blk = c30[d, : Lb[d] + 1, :]
        fin = np.isfinite(blk)
        anyf = fin.any(axis=0)
        lastb = Lb[d] - np.argmax(fin[::-1], axis=0)
        Pd[d, anyf] = blk[lastb[anyf], np.nonzero(anyf)[0]]
    return Pd


def sector_and_beta(P, r, rf_fund):
    """For each month: sector fund (max correlation of total returns over the 120 sessions before the month's
    first session, >= 80 in common; ties to the earlier fund in XLB..XLY order) and the OLS beta on it."""
    S, keys, t2 = P["S"], P["keys"], P["t2"]
    kidx = {k: i for i, k in enumerate(keys)}
    D, K = r.shape
    months = sorted(t2.month.unique())
    month_of = S.dt.strftime("%Y-%m").values
    sector = np.full((D, K), -1, dtype=int)
    beta = np.full((D, K), np.nan)
    rows = []
    for m in months:
        ii = np.nonzero(month_of == m)[0]
        i0 = ii[0]
        assert pd.Timestamp(t2[t2.month == m].first_session.iloc[0]) == S[i0]
        w = np.arange(max(0, i0 - BETA_WIN), i0)
        F = rf_fund[w]  # (n, 9)
        for k in t2[t2.month == m].key:
            j = kidx[k]
            y = r[w, j]
            best, bc, bn = -1, -np.inf, 0
            for fi in range(9):
                ok = np.isfinite(y) & np.isfinite(F[:, fi])
                n = int(ok.sum())
                if n < BETA_MIN:
                    continue
                cc = np.corrcoef(y[ok], F[ok, fi])[0, 1]
                if np.isfinite(cc) and cc > bc:
                    best, bc, bn = fi, cc, n
            if best < 0:
                rows.append((m, k, -1, np.nan, np.nan, 0))
                continue
            ok = np.isfinite(y) & np.isfinite(F[:, best])
            xx, yy = F[ok, best], y[ok]
            b = np.sum((xx - xx.mean()) * (yy - yy.mean())) / np.sum((xx - xx.mean()) ** 2)
            sector[ii, j] = best
            beta[ii, j] = b
            rows.append((m, k, best, bc, b, int(ok.sum())))
    return sector, beta, pd.DataFrame(rows, columns=["month", "key", "sector", "corr", "beta", "n"])


def signal(P, sector, beta, fund_variant="official_open"):
    O, C = P["O"], P["C"]
    D, K = O.shape
    Pd = fifteen_thirty_price(P)
    a = C / O - 1
    x = Pd / O - 1
    prod = np.ones((D, K))
    for lag in range(1, FORMATION):
        sh = np.vstack([np.full((lag, K), np.nan), a[:-lag]])
        prod = prod * (1 + sh)
    Rd = (1 + x) * prod - 1
    # funds
    Rdf = np.full((D, 9), np.nan)
    for fi, f in enumerate(FUNDS):
        fd = P["funds"][f]
        Of, Cf = fd["O"], fd["C"]
        af = Cf / Of - 1
        if fund_variant == "official_open":
            xf = fd["Pf"] / (Of * fd["scale"]) - 1  # both on the raw scale
        elif fund_variant == "first_minute_open":
            xf = fd["Pf"] / fd["firsto"] - 1
        elif fund_variant == "unscaled_bug":
            xf = fd["Pf"] / Of - 1  # deliberately wrong: Yahoo's split-adjusted open against raw minute prices
        else:
            raise ValueError(fund_variant)
        pf = np.ones(D)
        for lag in range(1, FORMATION):
            pf = pf * (1 + np.r_[np.full(lag, np.nan), af[:-lag]])
        Rdf[:, fi] = (1 + xf) * pf - 1
    sec_ok = (sector >= 0) & (sector <= 8)
    Rdf_k = np.where(sec_ok, Rdf[np.arange(D)[:, None], np.clip(sector, 0, 8)], np.nan)
    ed = Rd - beta * Rdf_k
    elig = P["U"] & sec_ok & np.isfinite(beta) & np.isfinite(ed)
    return dict(ed=ed, elig=elig, Rd=Rd, Rdf=Rdf, Rdf_k=Rdf_k, Pd=Pd, x=x, a=a)


def run_rule(P, sig, hold=HOLD, picks=PICKS, start_index=0):
    """D05/D09 state machine over every session from start_index. Returns N (D x K weights after each close),
    the list of decisions and per-session picks."""
    keys = P["keys"]
    D, K = sig["ed"].shape
    ed, elig = sig["ed"], sig["elig"]
    held = {}  # key index -> exit session index
    N = np.zeros((D, K))
    log_rows = []
    order_name = np.argsort(np.array(keys))  # key-name order
    name_rank = np.empty(K, dtype=int)
    name_rank[order_name] = np.arange(K)
    for d in range(start_index, D):
        blocked = {j for j, ex in held.items() if ex > d}
        cand = [j for j in np.nonzero(elig[d])[0] if j not in blocked]
        cand.sort(key=lambda j: (ed[d, j], name_rank[j]))
        today = cand[:picks]
        renewed, sold, bought = [], [], []
        for j, ex in list(held.items()):
            if ex == d:
                if j in today:
                    held[j] = d + hold
                    renewed.append(j)
                else:
                    del held[j]
                    sold.append(j)
        for j in today:
            if j not in held:
                held[j] = d + hold
                bought.append(j)
        assert len(held) <= MAXPOS
        for j in held:
            N[d, j] = WEIGHT
        log_rows.append(dict(d=d, picks=[keys[j] for j in today], ed=[float(ed[d, j]) for j in today],
                             renewed=[keys[j] for j in renewed], sold=[keys[j] for j in sold],
                             bought=[keys[j] for j in bought], n_eligible=int(elig[d].sum()),
                             n_cand=len(cand), n_held=len(held)))
    return N, log_rows


# ----------------------------------------------------------------------------------------------------------------
# Scored slice: start flat (drop runs of weight that began before the scored start, until they end)
# ----------------------------------------------------------------------------------------------------------------
def runs_of(N):
    """List of (k, start, end) with N[start..end, k] > 0 and N[start-1], N[end+1] == 0 (session indices)."""
    D, K = N.shape
    out = []
    pos = N > 0
    for k in range(K):
        col = pos[:, k]
        if not col.any():
            continue
        dcol = np.diff(np.r_[0, col.astype(int), 0])
        starts = np.nonzero(dcol == 1)[0]
        ends = np.nonzero(dcol == -1)[0] - 1
        out += [(k, s, e) for s, e in zip(starts, ends)]
    return out


def scored_weights(N, i0):
    """Zero everything before the scored start, and every run of weight bought before it (start s < i0) that is
    still held at the first scored session (end e >= i0 - 1), until the run ends (renewals included)."""
    Ns = N.copy()
    Ns[:i0] = 0
    dropped = []
    for k, s, e in runs_of(N):
        if s < i0 and e >= i0 - 1:
            Ns[s : e + 1, k] = 0
            dropped.append((k, s, e))
    return Ns, dropped


# ----------------------------------------------------------------------------------------------------------------
# Costs
# ----------------------------------------------------------------------------------------------------------------
def load_spreads():
    j = json.load(open(f"{INP}/half_spread_bps_stocks_round2.json"))["keys"]
    return {k: {int(y): float(v) for y, v in d.get("rest", {}).items()} for k, d in j.items()}


def half_spread_bp(spreads, key, year, open_price):
    tab = spreads.get(key)
    if tab:
        ys = sorted(tab)
        y = min(ys, key=lambda yy: (abs(yy - year), yy))  # nearest, earlier on a tie
        return tab[y], f"rest[{y}]"
    return 0.5 * 0.01 / open_price * 1e4, "half_cent_over_open"


def side_cost(spreads, key, year, open_price, mult=1.0):
    hs, src = half_spread_bp(spreads, key, year, open_price)
    return (max(FLOOR_BP, hs) + EXTRA_BP) * 1e-4 * mult, src


# ----------------------------------------------------------------------------------------------------------------
# Daily returns, segment by segment (conventions-stocks 1.4, sections 4 and 6)
# ----------------------------------------------------------------------------------------------------------------
def rf_series(S):
    r = pd.read_csv(f"{ROOT}/data/cache/daily/_IRX.csv.gz", parse_dates=["date"])
    r = r[r.date <= LOCK].set_index("date").close.sort_index()
    rf = r.reindex(r.index.union(S)).ffill().reindex(S) / 100.0
    rf = rf.clip(lower=0).values
    gap = np.r_[np.nan, (S.values[1:] - S.values[:-1]) / np.timedelta64(1, "D")]
    rf_night = np.r_[np.nan, rf[:-1]] * gap / 360.0
    return rf, rf_night


def bar_fills(P, d, k):
    """fill[d, b] for b = 0..nb-1 (30-minute bars): b=0 official open, b>=1 first trade in bar b, else the last
    trade earlier in the day, else the first later trade; with no trade at all that day, the official open (P2)."""
    nbd = P["nb"][d]
    o30, c30 = P["o30"][d, :nbd, k], P["c30"][d, :nbd, k]
    f = np.full(nbd, np.nan)
    f[0] = P["O"][d, k]
    anytrade = np.isfinite(o30).any()
    for b in range(1, nbd):
        if np.isfinite(o30[b]):
            f[b] = o30[b]
        else:
            prev = [c30[x] for x in range(b - 1, -1, -1) if np.isfinite(c30[x])]
            if prev:
                f[b] = prev[0]
            else:
                nxt = [o30[x] for x in range(b + 1, nbd) if np.isfinite(o30[x])]
                f[b] = nxt[0] if nxt else (f[0] if not anytrade else np.nan)
    return f


def held_weights(P, Ns, i0, void_last_session_buys=True):
    """What the engine can actually hold (section 4; 1.2 clarification; 1.5 change 2; 1.6 change 3). On a session
    without a daily bar nothing is bought or sold and the held weight is carried; at the next session with a bar the
    open (bar 0) moves to the rule's target for that session's bars, W[d, b] = N[d-1]. A purchase at the close of a
    key's last real session (no daily bar on the 5 sessions after it) is no trade, and the rule's run is void.
    hn[d]: held over the night into d; hd[d]: held in the bars of d; eff[d]: held after the close of d."""
    hb = P["has_bar"]
    D, K = Ns.shape
    hn = np.zeros((D, K))
    hd = np.zeros((D, K))
    eff = np.zeros((D, K))
    last_real = np.zeros((D, K), dtype=bool)
    for d in range(D - 5):
        last_real[d] = hb[d] & ~hb[d + 1: d + 6].any(axis=0)
    void = np.zeros(K, dtype=bool)
    voided = []
    for d in range(i0, D):
        tgt = np.where(void, 0.0, Ns[d])
        prev = eff[d - 1] if d - 1 >= i0 else np.zeros(K)
        hn[d] = prev
        hd[d] = np.where(hb[d], np.where(void, 0.0, Ns[d - 1]), prev)
        if void_last_session_buys:
            buy_last = hb[d] & last_real[d] & (tgt > hd[d])
            for k in np.nonzero(buy_last)[0]:
                voided.append((P["S"][d].strftime("%Y-%m-%d"), P["keys"][k]))
            void = void | buy_last
            tgt = np.where(buy_last, hd[d], tgt)
        eff[d] = np.where(hb[d], tgt, prev)
        void = void & (Ns[d] > 0)  # the rule's run is over once its target is back to 0
    held_weights.voided = voided
    return hn, hd, eff


def segment_runs(hn, hd, i0):
    """Trades: runs of non-zero weight over the segments (night, then the session's bars) of the scored stretch."""
    D, K = hn.shape
    n = 0
    for k in range(K):
        seq = np.empty(2 * (D - i0))
        seq[0::2] = hn[i0:, k]
        seq[1::2] = hd[i0:, k]
        pos = (seq > 0).astype(int)
        n += int(np.sum(np.diff(np.r_[0, pos]) == 1))
    return n


def daily_returns(P, Ns, i0, spreads, cost_mult=1.0, compounding="bars"):
    S, keys, nb = P["S"], P["keys"], P["nb"]
    O, C, SPL, DIV, SPIN, hb = P["O"], P["C"], P["SPL"], P["DIV"], P["SPIN"], P["has_bar"]
    D, K = Ns.shape
    rf, rf_night = rf_series(S)
    hn, hd, eff = held_weights(P, Ns, i0)
    out = []
    issues = [(d_, k_, "purchase at the last real session: no trade") for d_, k_ in held_weights.voided]
    for d in range(i0, D):
        # cost of the transition at the close of d-1 (from the bars' weight of d-1 to what is held after its close)
        cost_close = 0.0
        if d - 1 >= i0:
            for k in np.nonzero(np.abs(eff[d - 1] - hd[d - 1]) > 0)[0]:
                sc, _ = side_cost(spreads, keys[k], S[d - 1].year, O[d - 1, k], cost_mult)
                cost_close += abs(eff[d - 1, k] - hd[d - 1, k]) * sc
        # cost of a transition at the open of d (only after a session without a daily bar)
        cost_open = 0.0
        for k in np.nonzero(np.abs(hd[d] - hn[d]) > 0)[0]:
            sc, _ = side_cost(spreads, keys[k], S[d].year, O[d, k], cost_mult)
            cost_open += abs(hd[d, k] - hn[d, k]) * sc
            issues.append((S[d].strftime("%Y-%m-%d"), keys[k], f"open trade after a gap {hn[d, k]:.3f}->{hd[d, k]:.3f}"))
        g_night = 0.0
        gb = np.zeros(nb[d])
        day_simple = 0.0
        for k in np.nonzero((hn[d] > 0) | (hd[d] > 0))[0]:
            if not hb[d, k]:
                # carried with return 0 for the day (and no cash interest on the money in the stock)
                g_night += hn[d, k] * (0.0 - rf_night[d])
                issues.append((S[d].strftime("%Y-%m-%d"), keys[k], "held on a session without a daily bar"))
                continue
            if hn[d, k] > 0:
                if hb[d - 1, k]:
                    pc = C[d - 1, k]
                else:  # the move across the gap is counted in the first night after it
                    j = d - 1
                    while j >= 0 and not hb[j, k]:
                        j -= 1
                    pc = C[j, k]
                    issues.append((S[d].strftime("%Y-%m-%d"), keys[k], f"night across a gap from {S[j].date()}"))
                nt = O[d, k] / ((pc - DIV[d, k] - SPIN[d, k]) / SPL[d, k]) - 1
                g_night += hn[d, k] * (nt - rf_night[d])
            if hd[d, k] > 0:
                f = bar_fills(P, d, k)
                seg = np.r_[f[1:], C[d, k]] / f - 1
                if not np.all(np.isfinite(seg)):
                    issues.append((S[d].strftime("%Y-%m-%d"), keys[k], "non-finite bar return"))
                    seg = np.where(np.isfinite(seg), seg, 0.0)
                gb += hd[d, k] * seg
                day_simple += hd[d, k] * (C[d, k] / O[d, k] - 1)
        # a key without a bar for five sessions in a row while held would stop trading (section 4): flag it
        for k in np.nonzero(hd[d] > 0)[0]:
            if d - 4 >= 0 and not hb[d - 4: d + 1, k].any():
                issues.append((S[d].strftime("%Y-%m-%d"), keys[k], "STOPPED TRADING (5 sessions without a bar)"))
        gb_net = gb.copy()
        gb_net[0] -= cost_open
        if compounding == "bars":
            gross = (1 + g_night) * np.prod(1 + gb) - 1
            net = (1 + g_night - cost_close) * np.prod(1 + gb_net) - 1
        elif compounding == "night_day":
            gross = (1 + g_night) * (1 + day_simple) - 1
            net = (1 + g_night - cost_close) * (1 + day_simple - cost_open) - 1
        else:
            raise ValueError(compounding)
        expo = (hn[d].sum() + nb[d] * hd[d].sum()) / (1 + nb[d])
        out.append(dict(date=S[d], net=net, gross=gross, cost=cost_close + cost_open, exposure=float(expo),
                        n_held=int(((hn[d] > 0) | (hd[d] > 0)).sum())))
    return pd.DataFrame(out).set_index("date"), issues, segment_runs(hn, hd, i0)


def nw_t(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    xc = x - x.mean()
    s = xc @ xc / n
    for l in range(1, L + 1):
        s += 2 * (1 - l / (L + 1)) * (xc[l:] @ xc[:-l]) / n
    return float(x.mean() / math.sqrt(s / n)), L


def summarize(df, n_trades):
    net, gross, cost = df.net.values, df.gross.values, df.cost.values
    t, L = nw_t(net)
    sd = net.std(ddof=1)
    return dict(sessions=int(len(df)), first=str(df.index[0].date()), last=str(df.index[-1].date()),
                trades=int(n_trades), mean_excess_annual=float(net.mean() * 252),
                gross_mean_excess_annual=float(gross.mean() * 252), cost_annual=float(cost.mean() * 252),
                vol_annual=float(sd * math.sqrt(252)), sharpe=float(net.mean() / sd * math.sqrt(252)),
                sharpe_ddof0=float(net.mean() / net.std(ddof=0) * math.sqrt(252)), t_hac=t, nw_lags=L,
                exposure=float(df.exposure.mean()), share_sessions_with_position=float((df.exposure > 0).mean()))


# ----------------------------------------------------------------------------------------------------------------
# Trade table (runs of non-zero weight in the scored slice)
# ----------------------------------------------------------------------------------------------------------------
def trade_table(P, Ns, i0, spreads, rf_night):
    S, keys = P["S"], P["keys"]
    O, C, SPL, DIV, SPIN = P["O"], P["C"], P["SPL"], P["DIV"], P["SPIN"]
    D = len(S)
    rows = []
    for k, s, e in runs_of(Ns):
        if s < i0:
            continue
        last_day = min(e + 1, D - 1)
        g = 1.0
        for d in range(s + 1, last_day + 1):
            nt = O[d, k] / ((C[d - 1, k] - DIV[d, k] - SPIN[d, k]) / SPL[d, k]) - 1
            g *= (1 + nt) * C[d, k] / O[d, k]
        c_in, src_in = side_cost(spreads, keys[k], S[s].year, O[s, k])
        sold = e + 1 <= D - 1
        c_out, src_out = side_cost(spreads, keys[k], S[last_day].year, O[last_day, k])
        rows.append(dict(key=keys[k], entry_day=str(S[s].date()), entry_close=float(C[s, k]),
                         exit_day=str(S[last_day].date()) if sold else None,
                         exit_close=float(C[last_day, k]), sessions_held=int(last_day - s),
                         renewals=int((e - s + 1) // HOLD - 1) if sold else None,
                         gross=float(g - 1), ret=float(g - 1 - c_in - c_out), cost_in_bp=c_in * 1e4,
                         cost_out_bp=c_out * 1e4, cost_src=src_in,
                         ended_by="rule" if sold else "end_of_panel"))
    return pd.DataFrame(rows).sort_values(["entry_day", "key"]).reset_index(drop=True)


# ----------------------------------------------------------------------------------------------------------------
def build_all(fund_variant="official_open", version=None):
    P = build_panel(version)
    S = P["S"]
    night = stock_night(P)
    r = (1 + night) * P["C"] / P["O"] - 1
    rff = np.column_stack([(1 + P["funds"][f]["night"]) * P["funds"][f]["C"] / P["funds"][f]["O"] - 1
                           for f in FUNDS])
    sector, beta, sb = sector_and_beta(P, r, rff)
    sig = signal(P, sector, beta, fund_variant=fund_variant)
    i0 = int(np.nonzero((S == SCORE_START).values)[0][0])
    return P, night, r, rff, sector, beta, sb, sig, i0


def run_version(version, with_hand_checks=True):
    t0 = time.time()
    P, night, r, rff, sector, beta, sb, sig, i0 = build_all(version=version)
    S, keys = P["S"], P["keys"]
    spreads = load_spreads()
    rf, rf_night = rf_series(S)
    N, lg = run_rule(P, sig)
    Ns, dropped = scored_weights(N, i0)
    df, issues, n_seg = daily_returns(P, Ns, i0, spreads)
    tt = trade_table(P, Ns, i0, spreads, rf_night)
    base = summarize(df, n_seg)
    base["trades_with_a_scored_segment"] = n_seg
    base["runs_including_purchases_at_the_last_close"] = len(tt)
    base["renewals_in_scored_runs"] = int(np.nansum(tt.renewals.astype(float)))
    base["dropped_history_runs"] = [(keys[k], str(S[s].date()), str(S[e].date())) for k, s, e in dropped]
    base["data_issues_on_held_days"] = issues
    res = dict(rule="D09", round="league-4 round 2", conventions=version, baseline=base)
    sens = {}
    df2, _, n2 = daily_returns(P, Ns, i0, spreads, compounding="night_day")
    sens["compounding_night_day_only"] = summarize(df2, n2)
    df3, _, n3 = daily_returns(P, Ns, i0, spreads, cost_mult=2.0)
    sens["double_costs"] = summarize(df3, n3)
    Nf, _ = run_rule(P, sig, start_index=i0)  # fresh book at the scored start (history ignored by the rule)
    Nf[:i0] = 0
    dff, _, nf = daily_returns(P, Nf, i0, spreads)
    sens["fresh_state_at_scored_start"] = summarize(dff, nf)
    for fv in ("first_minute_open", "unscaled_bug"):
        sigv = signal(P, sector, beta, fund_variant=fv)
        Nv, _ = run_rule(P, sigv)
        Nsv, _ = scored_weights(Nv, i0)
        dfv, _, nv = daily_returns(P, Nsv, i0, spreads)
        sens[f"fund_open_{fv}"] = summarize(dfv, nv)
        sens[f"fund_open_{fv}"]["daily_corr_with_baseline"] = float(np.corrcoef(dfv.net, df.net)[0, 1])
    res["sensitivities"] = sens
    res["first_trades"] = tt.head(10).to_dict(orient="records")
    if with_hand_checks:
        hc = hand_check(tt.head(3).to_dict(orient="records"), 3)
        kidx = {k: i for i, k in enumerate(keys)}
        for h in hc:
            d = int(np.nonzero((S == pd.Timestamp(h["entry_day"])).values)[0][0])
            j = kidx[h["key"]]
            h["pipeline_ed"] = float(sig["ed"][d, j])
            h["pipeline_beta"] = float(beta[d, j])
            row = tt[(tt.key == h["key"]) & (tt.entry_day == h["entry_day"])].iloc[0]
            h["pipeline_gross"] = float(row.gross)
            h["pipeline_ret"] = float(row.ret)
            el = np.nonzero(sig["elig"][d])[0]
            lowest = sorted(el, key=lambda q: (sig["ed"][d, q], keys[q]))[:5]
            h["lowest_ed_that_session"] = [(keys[q], float(sig["ed"][d, q]), bool(N[d - 1, q] > 0)) for q in lowest]
        days = []
        for day in df.index[df.n_held > 0][:2]:
            dd = int(np.nonzero((S == day).values)[0][0])
            held = [keys[k] for k in np.nonzero(Ns[dd - 1] > 0)[0]]
            traded = [keys[k] for k in np.nonzero(np.abs(Ns[dd - 1] - Ns[dd - 2]) > 0)[0]]
            h = hand_day(day, held, spreads, traded)
            h["pipeline_net"] = float(df.loc[day, "net"])
            days.append(h)
        res["hand_check_trades"] = hc
        res["hand_check_days"] = days
    res["daily"] = {d.strftime("%Y-%m-%d"): [float(a), float(b), float(c)]
                    for d, a, b, c in zip(df.index, df.net, df.gross, df.cost)}
    res["daily_columns"] = ["net", "gross", "cost"]
    res["decisions"] = {S[x["d"]].strftime("%Y-%m-%d"): [x["picks"], x["renewed"], x["sold"], x["bought"]]
                        for x in lg}
    res["seconds"] = round(time.time() - t0, 1)
    return res, dict(P=P, sig=sig, N=N, Ns=Ns, tt=tt, df=df, beta=beta, sector=sector, i0=i0, lg=lg)


SHA_14 = "501156401864030b35bde7d22bff2c7922461b6b82c3ad25cc162c62ed08ddc2"  # the 1.4 file as saved, 21:03 PST


SHA_15 = "133189d4475f04b513ac2a5f8662ff951ab22ecde92075b656ab76446cbbaaf9"  # the 1.5 file as saved, 21:48:30 PST


def _version_changes(ra, rb, Pb, la, lb):
    da, db = ra["decisions"], rb["decisions"]
    na = pd.Series({k: v[0] for k, v in ra["daily"].items()})
    nb_ = pd.Series({k: v[0] for k, v in rb["daily"].items()})
    dd = nb_ - na
    return dict(
        first_session_whose_decision_differs=next((d for d in sorted(db) if da.get(d) != db[d]), None),
        sessions_whose_decision_differs=sum(1 for d in db if da.get(d) != db[d]),
        decisions_that_differ={d: {la: da.get(d), lb: db[d]} for d in sorted(db) if da.get(d) != db[d]},
        scored_days_with_a_different_net=int((dd.abs() > 1e-15).sum()),
        daily_changes={k: float(v) for k, v in dd[dd.abs() > 1e-15].items()},
        mean_change_annual=float(dd.mean() * 252))


def main():
    prev = json.load(open(OUT_JSON))
    assert "under_1.4" in prev and "under_1.5" in prev, "the 1.4 and 1.5 results must be kept"
    old14, old15 = prev["under_1.4"], prev["under_1.5"]
    old15.setdefault("saved", f"2026-11-29 21:48:30 PST, before the 1.5 re-run's files existed; file sha256 {SHA_15}")
    old15.setdefault("comparison_with_lab_1.5", (
        "research/reports/league-4/round2.json (run 2026-11-30T05:56:51Z, code f701432, since moved to "
        "round2-withdrawn-1.5/): every field equal to floating-point precision (mean 0.340824471496342, gross "
        "0.356522097906720, cost 0.015707091957672, trades 951, t 1.226377088126184, sharpe 0.861801290361858); "
        "daily correlation 1.0, largest daily difference 4.6e-11; the lab's 1.4-to-1.5 change on the same 12 days"))
    rechecks = {}
    for v, old in (("1.4", old14), ("1.5", old15)):
        r_, _ = run_version(v, with_hand_checks=False)
        rechecks[v] = dict(identical_to_saved=bool(r_["baseline"]["mean_excess_annual"] ==
                                                   old["baseline"]["mean_excess_annual"]
                                                   and r_["baseline"]["t_hac"] == old["baseline"]["t_hac"]
                                                   and r_["daily"] == old["daily"]))
        if v == "1.5":
            res15 = r_
    res16, w16 = run_version("1.6")
    P16 = w16["P"]
    changes = _version_changes(res15, res16, P16, "1.5", "1.6")
    changes["outage_keydays"] = P16["meta"]["outage_keydays"]
    changes["outage_keydays_in_universe"] = sum(1 for x in P16["meta"]["outage_keydays"] if x[2])
    res16["hand_check_v16"] = hand_check_v16(w16)
    # reading A of the outage test (key-years without a bar file included): sensitivity only
    resA, _ = run_version("1.6A", with_hand_checks=False)
    res16["sensitivities"]["outage_test_also_where_no_bar_file"] = dict(
        summary={k: resA["baseline"][k] for k in ("mean_excess_annual", "gross_mean_excess_annual", "cost_annual",
                                                  "trades", "t_hac", "sharpe")},
        daily_identical=resA["daily"] == res16["daily"],
        decisions_that_differ=sum(1 for d in res16["decisions"] if resA["decisions"].get(d) != res16["decisions"][d]))
    out = dict(rule="D09", round="league-4 round 2", current="under_1.6",
               note="under_1.6 = conventions-stocks 1.6 (saved before the 1.6 re-run's files were read); under_1.5 "
                    "and under_1.4 = the earlier audits, kept as saved",
               **{"under_1.6": res16, "under_1.5": old15, "under_1.4": old14,
                  "recheck_earlier_versions_with_updated_code": rechecks,
                  "changes_1.5_to_1.6": changes,
                  "changes_1.4_to_1.5": prev.get("changes_1.4_to_1.5")})
    with open(OUT_JSON, "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    log("saved", OUT_JSON)
    b = res16["baseline"]
    print(json.dumps({k: v for k, v in b.items() if k not in ("dropped_history_runs",)}, indent=1, default=str))
    print("rechecks:", rechecks)
    print(json.dumps({k: v for k, v in changes.items() if k not in ("outage_keydays",)}, indent=1, default=str)[:5000])
    for k, v in res16["sensitivities"].items():
        vv = v.get("summary", v)
        print(k, {x: (round(y, 5) if isinstance(y, float) else y) for x, y in vv.items()
                  if x in ("mean_excess_annual", "gross_mean_excess_annual", "cost_annual", "trades", "t_hac",
                           "sharpe", "daily_corr_with_baseline")},
              {x: v[x] for x in ("daily_identical", "decisions_that_differ") if x in v})
    return out


# ----------------------------------------------------------------------------------------------------------------
# Hand check of the first trades: a separate path that reads the raw files directly (no panel arrays)
# ----------------------------------------------------------------------------------------------------------------
def _raw_daily(key):
    a = pd.read_csv(f"{ROOT}/data/cache/stocks/daily/{key}.csv.gz")
    b = pd.read_csv(f"{ROOT}/data/cache/stocks/daily_all/{key}.csv.gz")
    for x in (a, b):
        x["date"] = pd.to_datetime(x.t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    a = a[a.date <= LOCK].merge(b[b.date <= LOCK][["date", "c_all"]], on="date").set_index("date")
    return a


def _raw_bar_1530(key, day, early=False):
    b = pd.read_csv(f"{ROOT}/data/cache/stocks/bars15/{key}/{day.year}.csv.gz")
    t = pd.to_datetime(b.t, utc=True).dt.tz_convert(NY)
    b = b[(t.dt.tz_localize(None).dt.normalize() == day).values]
    t = t[(t.dt.tz_localize(None).dt.normalize() == day).values]
    end = "12:30" if early else "15:30"
    sel = ((t + pd.Timedelta(minutes=15)).dt.strftime("%H:%M") <= end).values & (t.dt.strftime("%H:%M") >= "09:30").values
    return float(b[sel].c.iloc[-1]), str(t[sel].iloc[-1].strftime("%H:%M"))


def _raw_fund(f):
    d = pd.read_csv(f"{ROOT}/data/cache/daily/{f}.csv.gz", parse_dates=["date"])
    return d[d.date <= LOCK].set_index("date")


def _raw_fund_1530(f, day, early=False):
    m = pd.read_csv(f"{ROOT}/data/cache/minute/{f}/{day.year}.csv.gz")
    t = pd.to_datetime(m.t, utc=True).dt.tz_convert(NY)
    keep = (t.dt.tz_localize(None).dt.normalize() == day).values
    m, t = m[keep], t[keep]
    end = "12:29" if early else "15:29"
    sel = (t.dt.strftime("%H:%M") >= "09:30").values & (t.dt.strftime("%H:%M") <= end).values
    first = m[(t.dt.strftime("%H:%M") >= "09:30").values].o.iloc[0]
    return float(m[sel].c.iloc[-1]), float(first)


def _hand_total_returns(a):
    """close-to-close total returns from the raw daily file by the section 1a formulas (written out again)."""
    c, cs, cd, ca, o = a.c.values, a.c_split.values, a.c_div.values, a.c_all.values, a.o.values
    out = [np.nan]
    for e in range(1, len(a)):
        rs = (cs[e] / c[e]) / (cs[e - 1] / c[e - 1])
        rv = (cd[e] / c[e]) / (cd[e - 1] / c[e - 1])
        ra = (ca[e] / c[e]) / (ca[e - 1] / c[e - 1])
        s = rs if abs(rs - 1) > 0.01 else 1.0
        dv = round(c[e - 1] * (1 - 1 / rv), 4) if rv - 1 > max(2e-4, 0.03 / cd[e - 1]) else 0.0
        x = ra / (rs * rv)
        sv = c[e - 1] * (1 - 1 / x) if x - 1 > 0.005 else 0.0
        night = o[e] / ((c[e - 1] - dv - sv) / s) - 1
        out.append((1 + night) * c[e] / o[e] - 1)
    return pd.Series(out, index=a.index)


def _div_on(a, e):
    i = a.index.get_loc(e)
    c, cd = a.c.values, a.c_div.values
    rv = (cd[i] / c[i]) / (cd[i - 1] / c[i - 1])
    return round(c[i - 1] * (1 - 1 / rv), 4) if rv - 1 > max(2e-4, 0.03 / cd[i - 1]) else 0.0


def hand_day(day, held_keys, spreads, prev_close_trades):
    """One session's net excess return by hand: night (weight 1/20 each, minus cash accrual, minus the cost of the
    trades at the previous close), then the 30-minute bars with constant weights, compounded."""
    S, early, nb = load_calendar()
    i = int(np.nonzero((S == day).values)[0][0])
    pday = S.iloc[i - 1]
    irx = pd.read_csv(f"{ROOT}/data/cache/daily/_IRX.csv.gz", parse_dates=["date"]).set_index("date").close
    irx = irx[irx.index <= LOCK]
    rf_prev = max(float(irx[irx.index <= pday].iloc[-1]) / 100, 0.0)
    rfn = rf_prev * (day - pday).days / 360
    cost = 0.0
    for k in prev_close_trades:
        a = _raw_daily(k)
        cost += WEIGHT * side_cost(spreads, k, pday.year, float(a.loc[pday].o))[0]
    g_night = 0.0
    nbars = 7 if day in early else 13
    gb = np.zeros(nbars)
    for k in held_keys:
        a = _raw_daily(k)
        dv = _div_on(a, day)
        nt = float(a.loc[day].o) / (float(a.loc[pday].c) - dv) - 1
        g_night += WEIGHT * (nt - rfn)
        b = pd.read_csv(f"{ROOT}/data/cache/stocks/bars15/{k}/{day.year}.csv.gz")
        t = pd.to_datetime(b.t, utc=True).dt.tz_convert(NY)
        b = b[(t.dt.tz_localize(None).dt.normalize() == day).values].copy()
        t = t[(t.dt.tz_localize(None).dt.normalize() == day).values]
        mins = (t.dt.hour * 60 + t.dt.minute).values - 570
        b = b[(mins >= 0) & (mins < nbars * 30)]
        mins = mins[(mins >= 0) & (mins < nbars * 30)]
        fills = [float(a.loc[day].o)]
        for bb in range(1, nbars):
            inbar = b[(mins // 30) == bb]
            fills.append(float(inbar.o.iloc[0]) if len(inbar) else float(b[(mins // 30) < bb].c.iloc[-1]))
        fills.append(float(a.loc[day].c))
        gb += WEIGHT * (np.array(fills[1:]) / np.array(fills[:-1]) - 1)
    net = (1 + g_night - cost) * np.prod(1 + gb) - 1
    return dict(day=str(day.date()), held=held_keys, rf_night=rfn, night_part=g_night, cost=cost,
                bars_part=float(np.prod(1 + gb) - 1), net=float(net))


def _raw_bars_day(key, day):
    """Raw 15-minute bars of one key on one session (regular session only), New York start times."""
    b = pd.read_csv(f"{ROOT}/data/cache/stocks/bars15/{key}/{day.year}.csv.gz")
    t = pd.to_datetime(b.t, utc=True).dt.tz_convert(NY)
    keep = (t.dt.tz_localize(None).dt.normalize() == day).values
    b, t = b[keep], t[keep]
    hm = t.dt.strftime("%H:%M")
    keep = ((hm >= "09:30") & (hm < "16:00")).values
    return b[keep], hm[keep]


def hand_check_v15(w):
    """Independent checks of what 1.5 changes, from the raw files."""
    P, sig, N = w["P"], w["sig"], w["N"]
    S, keys = P["S"], P["keys"]
    kidx = {k: i for i, k in enumerate(keys)}
    out = {}
    # (1) 2021-10-25: the 1.4 picks had no bar from 15:00 on; the 1.5 picks by hand
    day = pd.Timestamp("2021-10-25")
    d = int(np.nonzero((S == day).values)[0][0])
    rows = []
    for k in ("NCLH", "AMZN"):
        b, hm = _raw_bars_day(k, day)
        rows.append(dict(key=k, raw_bars=len(b), last_bar_start=hm.iloc[-1] if len(b) else None,
                         any_bar_from_1500=bool((hm >= "15:00").any()), eligible_under_1_5=bool(sig["elig"][d, kidx[k]])))
    out["2021-10-25_1.4_picks"] = rows
    el = np.nonzero(sig["elig"][d])[0]
    held_after = {keys[q] for q in np.nonzero(N[d - 1] > 0)[0]}
    order = sorted(el, key=lambda q: (sig["ed"][d, q], keys[q]))
    out["2021-10-25_eligible_count"] = int(len(el))
    out["2021-10-25_lowest_ed"] = [(keys[q], float(sig["ed"][d, q]), keys[q] in held_after) for q in order[:8]]
    x = w["lg"][d]
    out["2021-10-25_decision_1.5"] = dict(picks=x["picks"], renewed=x["renewed"], sold=x["sold"], bought=x["bought"],
                                          n_eligible=x["n_eligible"], n_candidates=x["n_cand"])
    hand = []
    for k in [x for x in order[:8]]:
        kk = keys[k]
        b, hm = _raw_bars_day(kk, day)
        h = hand_check([dict(key=kk, entry_day="2021-10-25")], 1)[0]
        hand.append(dict(key=kk, raw_last_bar_start=hm.iloc[-1] if len(b) else None,
                         any_bar_from_1500=bool((hm >= "15:00").any()), ed_hand=h["ed"],
                         ed_pipeline=float(sig["ed"][d, k]), sector_fund=h["sector_fund"], beta=h["beta"],
                         held_before=kk in held_after))
    out["2021-10-25_lowest_eight_by_hand"] = hand
    # (2) RCL 2020-03-13: bars stop early; the held position earns night x (C/O) with all bar fills at the open
    day = pd.Timestamp("2020-03-13")
    b, hm = _raw_bars_day("RCL", day)
    d = int(np.nonzero((S == day).values)[0][0])
    j = kidx["RCL"]
    out["RCL_2020-03-13"] = dict(raw_bars=len(b), last_bar_start=hm.iloc[-1] if len(b) else None,
                                 held_into_the_day=bool(w["Ns"][d - 1, j] > 0), fills=bar_fills(P, d, j).tolist(),
                                 official_open=float(P["O"][d, j]), official_close=float(P["C"][d, j]))
    # (3) BIIB 2020-11-06: zero-volume placeholder in the raw daily file; not eligible 11-06 to 11-12
    a = pd.read_csv(f"{ROOT}/data/cache/stocks/daily/BIIB.csv.gz")
    a = a[a.t.str[:10].isin(["2020-11-05", "2020-11-06", "2020-11-09"])]
    out["BIIB_raw_rows"] = a[["t", "o", "c", "v", "n"]].values.tolist()
    j = kidx["BIIB"]
    out["BIIB_eligible"] = {str(S[i].date()): bool(sig["elig"][i, j])
                            for i in np.nonzero(((S >= "2020-11-05") & (S <= "2020-11-13")).values)[0]}
    out["BIIB_held"] = {str(S[i].date()): bool(w["Ns"][i, j] > 0)
                        for i in np.nonzero(((S >= "2020-11-02") & (S <= "2020-11-13")).values)[0]}
    return out


def _raw_volume_ratio(key, day):
    """By hand: the day's raw volume over the median raw volume of the 20 sessions before (zero-volume rows not
    counted)."""
    S, early, nb = load_calendar()
    a = pd.read_csv(f"{ROOT}/data/cache/stocks/daily/{key}.csv.gz")
    a["date"] = pd.to_datetime(a.t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    a = a[a.date <= LOCK].set_index("date")
    i = int(np.nonzero((S == day).values)[0][0])
    prev = S.iloc[max(0, i - 20): i]
    vols = [float(a.loc[x].v) for x in prev if x in a.index and a.loc[x].v > 0]
    return float(a.loc[day].v), float(np.median(vols)), float(a.loc[day].v) / float(np.median(vols)), len(vols)


def hand_check_v16(w):
    """Independent checks of what 1.6 changes (raw files), and the held outage keys' treatment."""
    P, sig, N, Ns, lg, df = w["P"], w["sig"], w["N"], w["Ns"], w["lg"], w["df"]
    S, keys = P["S"], P["keys"]
    kidx = {k: i for i, k in enumerate(keys)}
    out = {}
    day = pd.Timestamp("2021-10-25")
    d = int(np.nonzero((S == day).values)[0][0])
    outk = [x for x in P["meta"]["outage_keydays"] if x[0] == "2021-10-25" and x[2]]
    out["2021-10-25_outage_keys_in_universe"] = len(outk)
    out["2021-10-25_largest_volume_ratio_among_them"] = max(x[3] for x in outk)
    held = [k for k in (x[1] for x in outk) if Ns[d - 1, kidx[k]] > 0]
    checks = []
    for k in ["AXP", "NCLH"] + held:
        v, med, ratio, n = _raw_volume_ratio(k, day)
        b, hm = _raw_bars_day(k, day)
        checks.append(dict(key=k, volume=v, median_20=med, ratio=ratio, sessions_in_median=n, raw_bars=len(b),
                           last_bar_start=hm.iloc[-1] if len(b) else None, held_into_the_day=k in held))
    out["2021-10-25_by_hand"] = checks
    # held outage keys: carried on 10-25; night of 10-26 from the 10-22 close; exits due 10-25 move to the 10-26 open
    d1 = d + 1
    rows = []
    for k in held:
        j = kidx[k]
        a = _raw_daily(k)
        night_hand = float(a.loc[S[d1]].o) / float(a.loc[S[d - 1]].c) - 1
        exit_due = bool(N[d - 1, j] > 0 and N[d, j] == 0)
        rows.append(dict(key=k, rule_sells_at_close_of_10_25=exit_due, close_10_22=float(a.loc[S[d - 1]].c),
                         raw_close_10_25_not_used=float(a.loc[day].c), open_10_26=float(a.loc[S[d1]].o),
                         night_10_26_across_the_gap=night_hand))
    out["held_outage_keys"] = rows
    out["decisions_10_25_to_10_29"] = {S[i].strftime("%Y-%m-%d"): dict(picks=lg[i]["picks"], ed=lg[i]["ed"],
                                                                     n_eligible=lg[i]["n_eligible"])
                                       for i in range(d, d + 5)}
    # by hand: ed of the picks on 10-26 .. 10-29 (non-outage keys; formation includes their 10-25 bar)
    hand = []
    for i in range(d + 1, d + 5):
        for k in lg[i]["picks"]:
            h = hand_check([dict(key=k, entry_day=S[i].strftime("%Y-%m-%d"))], 1)[0]
            hand.append(dict(day=S[i].strftime("%Y-%m-%d"), key=k, ed_hand=h["ed"],
                             ed_pipeline=float(sig["ed"][i, kidx[k]])))
    out["picks_10_26_to_10_29_by_hand"] = hand
    out["daily_net_10_25_to_10_29"] = {k.strftime("%Y-%m-%d"): float(v)
                                       for k, v in df.net.iloc[d - w["i0"]: d - w["i0"] + 5].items()}
    k = "K_20251210"
    v, med, ratio, n = _raw_volume_ratio(k, pd.Timestamp("2018-03-26"))
    out["K_2018-03-26"] = dict(volume=v, median_20=med, ratio=ratio)
    return out


def hand_check(trades, n=3):
    S, early, nb = load_calendar()
    spreads = load_spreads()
    t2 = pd.read_csv(f"{ROOT}/data/reference/sp500/top200.csv")
    checks = []
    for tr in trades[:n]:
        key, day = tr["key"], pd.Timestamp(tr["entry_day"])
        i = int(np.nonzero((S == day).values)[0][0])
        m0 = S[S.dt.strftime("%Y-%m") == day.strftime("%Y-%m")].iloc[0]
        im0 = int(np.nonzero((S == m0).values)[0][0])
        win = S.iloc[max(0, im0 - 120): im0]
        a = _raw_daily(key)
        rk = _hand_total_returns(a).reindex(win)
        # in the month's top-200 list?
        listed = key in set(t2[t2.month == day.strftime("%Y-%m")].key)
        cors = {}
        frets = {}
        for f in FUNDS:
            fd = _raw_fund(f)
            fr = (fd.open / (fd.close.shift(1) - fd.dividend) * fd.close / fd.open).reindex(S) - 1
            frets[f] = fr
            ok = rk.notna() & fr.reindex(win).notna()
            cors[f] = float(np.corrcoef(rk[ok], fr.reindex(win)[ok])[0, 1]) if ok.sum() >= 80 else np.nan
        fund = max(FUNDS, key=lambda f: (cors[f], -FUNDS.index(f)))
        ok = rk.notna() & frets[fund].reindex(win).notna()
        beta = float(np.polyfit(frets[fund].reindex(win)[ok].values, rk[ok].values, 1)[0])
        # formation: sessions d-4..d-1 open-to-close, today open to 15:30
        prev = S.iloc[i - 4: i]
        a_prev = [(float(a.loc[j].c), float(a.loc[j].o)) for j in prev]
        p1530, bar = _raw_bar_1530(key, day, day in early)
        Rd = (p1530 / float(a.loc[day].o)) * np.prod([c_ / o_ for c_, o_ in a_prev]) - 1
        fd = _raw_fund(fund)
        pf, firsto = _raw_fund_1530(fund, day, day in early)
        scale = firsto / float(fd.loc[day].open)  # ~2 or ~1; snapped below
        scale = 2.0 if abs(scale - 2) < 0.05 else 1.0
        Rdf = (pf / (float(fd.loc[day].open) * scale)) * np.prod([float(fd.loc[j].close) / float(fd.loc[j].open)
                                                                  for j in prev]) - 1
        ed = Rd - beta * Rdf
        # holding: close of entry to close of exit (10 sessions later), total return; costs both sides
        ex = S.iloc[i + HOLD] if i + HOLD < len(S) else None
        tr_rets = _hand_total_returns(a)
        hold_days = S.iloc[i + 1: i + HOLD + 1]
        gross = float(np.prod(1 + tr_rets.reindex(hold_days).values) - 1)
        c_in, _ = side_cost(spreads, key, day.year, float(a.loc[day].o))
        c_out, _ = side_cost(spreads, key, ex.year, float(a.loc[ex].o))
        checks.append(dict(key=key, entry_day=str(day.date()), listed_in_top200=listed, sector_fund=fund,
                           corr={f: round(v, 4) for f, v in cors.items()}, beta=beta,
                           window=f"{win.iloc[0].date()}..{win.iloc[-1].date()} ({int(ok.sum())} sessions)",
                           formation_sessions=[str(j.date()) for j in prev] + [f"{day.date()} to 15:30"],
                           stock_open_close_prev=a_prev, stock_open=float(a.loc[day].o), stock_1530=p1530,
                           last_bar_start=bar, Rd=Rd, fund_open_raw=float(fd.loc[day].open) * scale,
                           fund_1530=pf, Rd_f=Rdf, ed=ed, entry_close=float(a.loc[day].c),
                           exit_day=str(ex.date()), exit_close=float(a.loc[ex].c),
                           dividend_days_in_hold=int(sum(1 for e in hold_days if _div_on(a, e) > 0)),
                           gross_hold=gross, cost_in_bp=c_in * 1e4, cost_out_bp=c_out * 1e4,
                           net_trade=gross - c_in - c_out))
    return checks



# ----------------------------------------------------------------------------------------------------------------
# Comparison with the lab (run only after the own numbers above were saved) and two after-the-fact diagnostics
# ----------------------------------------------------------------------------------------------------------------
def _variant(P, sector, beta, i0, spreads, edit):
    import copy
    P2 = dict(P)
    P2["funds"] = copy.deepcopy(P["funds"])
    edit(P2)
    sig = signal(P2, sector, beta)
    N, _ = run_rule(P2, sig)
    Ns, _ = scored_weights(N, i0)
    df, _, nseg = daily_returns(P2, Ns, i0, spreads)
    return summarize(df, nseg), df


def compare(block="under_1.6", lab_dir=f"{ROOT}/research/reports/league-4", diagnostics=True):
    """Compare a saved block of my JSON with the lab's round-2 row D09 and its daily column."""
    mine = json.load(open(OUT_JSON))
    mb = mine[block] if block in mine else mine
    b = mb["baseline"]
    labj = json.load(open(f"{lab_dir}/round2.json"))
    lab = labj["rows"]["D09"]
    print("lab file:", f"{lab_dir}/round2.json", "run_at", labj.get("run_at"), "code", labj.get("code_sha"),
          "conventions", labj.get("conventions", lab.get("conventions")))
    ld = pd.read_csv(f"{lab_dir}/round2_daily.csv", index_col=0, parse_dates=True)
    ld = ld[ld.index <= LOCK]["D09"]
    md = pd.Series({pd.Timestamp(k): v[0] for k, v in mb["daily"].items()})
    assert ld.index.equals(md.index)
    rows = []
    for f, tol in (("mean_excess_annual", "mean"), ("gross_mean_excess_annual", "mean"), ("cost_annual", "mean"),
                   ("trades", "trades"), ("t_hac", "t"), ("sharpe", None), ("vol_annual", None), ("exposure", None)):
        m = b["trades_with_a_scored_segment"] if f == "trades" else b[f]
        l = lab[f]
        if tol == "mean":
            ok = abs(m - l) <= max(0.10 * abs(l), 0.0010)  # 10% relative or 0.10 points (0.0010) absolute
        elif tol == "trades":
            ok = abs(m - l) <= 0.02 * l
        elif tol == "t":
            ok = abs(m - l) <= 0.15
        else:
            ok = None
        rows.append((f, m, l, m - l, ok))
    print(f"{'field':26s} {'clean room':>20s} {'lab':>20s} {'diff':>10s}  within tolerance")
    for f, m, l, d, ok in rows:
        print(f"{f:26s} {m:20.15f} {l:20.15f} {d:10.2e}  {ok}")
    print("double cost: mine %.15f lab %.15f" % (mb["sensitivities"]["double_costs"]["mean_excess_annual"],
                                                  lab.get("mean_at_double_cost", float("nan"))))
    diff = md - ld
    print("daily: n", len(md), "corr %.15f" % np.corrcoef(md, ld)[0, 1], "max |diff| %.2e" % diff.abs().max(),
          "days |diff| > 1e-9:", int((diff.abs() > 1e-9).sum()))
    print(diff.abs().sort_values(ascending=False).head(5).to_string())
    w = (1 + md).cumprod()
    print("lab by_year", lab["by_year"], "mine", {y: round(float(np.prod(1 + md[md.index.year == y]) - 1), 5)
                                                 for y in (2020, 2021)},
          "max drawdown mine %.6f lab %.6f" % (-(w / w.cummax() - 1).min(), lab.get("max_drawdown", float("nan"))))
    for f in ("dropped_at_start", "beta_spy", "alpha_annual", "alpha_t", "twin_p", "trades_scored"):
        print(f, lab.get(f))
    if not diagnostics:
        return
    P, night, r, rff, sector, beta, sb, sig, i0 = build_all(version=mb.get("conventions", "1.4"))
    spreads = load_spreads()
    S = P["S"]

    def all_times_two(P2):
        for f in FUNDS:
            # the brief's literal claim: every fund split 2-for-1 after 2021 (data say only five of the nine did)
            P2["funds"][f]["scale"] = 2.0 * np.asarray(P2["funds"][f]["scale"]) / P2["funds"][f]["post_split"]

    def xlb_0316_first_trade(P2):
        i = int(np.nonzero((S == pd.Timestamp("2020-03-16")).values)[0][0])
        fd = P2["funds"]["XLB"]
        fd["O"] = np.array(fd["O"], dtype=float)
        fd["O"][i] = fd["firsto"][i] / fd["scale"][i]

    for name, ed in (("brief_reading_all_nine_funds_x2", all_times_two), ("XLB_open_2020-03-16_first_trade",
                                                                          xlb_0316_first_trade)):
        out, df = _variant(P, sector, beta, i0, spreads, ed)
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()
                     if k in ("mean_excess_annual", "gross_mean_excess_annual", "cost_annual", "trades", "t_hac",
                              "sharpe")}, "daily corr with baseline %.4f" % np.corrcoef(df.net, md)[0, 1])


# ----------------------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    if "--load-only" in sys.argv:
        P = build_panel()
        print(len(P["S"]), len(P["keys"]), P["U"].sum(axis=1)[-5:])
    elif "--compare-1.5" in sys.argv:
        compare("under_1.5", f"{ROOT}/research/reports/league-4/round2-withdrawn-1.5", diagnostics=False)
    elif "--compare-1.4" in sys.argv:
        compare("under_1.4", f"{ROOT}/research/reports/league-4/round2-withdrawn", diagnostics=False)
    elif "--compare" in sys.argv:
        compare()
    else:
        main()
