#!/usr/bin/env python
"""Clean-room rebuild of league 4's D06 (night winners over 252 nights) on round 2.

Scored sessions 2020-01-02 .. 2021-12-31, history from 2016-01-04, starting flat.
Written from: research/drafts/league-4/D06-night-winners-one-year.md, D04-night-winners-at-night.md,
RECONCILIATION.md (D04 items 1-4, D06 item 1 only), research/CONVENTIONS-STOCKS.md v1.4 sections 1-6,
research/CONVENTIONS.md (T-bill, Newey-West). Plain pandas/numpy; qlab is not imported.
Lockbox: every table is cut at 2021-12-31 straight after it is read.

Usage: .venv/bin/python research/audits/league4_D06_round2_cleanroom.py
Writes research/audits/league4_D06_round2_cleanroom.json
"""
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = '/Users/ishanv/coinflip-lab'
OUT_JSON = os.path.join(ROOT, 'research/audits/league4_D06_round2_cleanroom.json')
LOCK = pd.Timestamp('2021-12-31')
HIST_FROM = pd.Timestamp('2016-01-04')
SCORE_START = pd.Timestamp('2020-01-02')
SCORE_END = pd.Timestamp('2021-12-31')
WINDOW = 252
PICKS = 20
MIN_PRESENT = math.ceil(0.95 * WINDOW - 1e-9)   # 240 (RECONCILIATION D04 item 2: guard against fp error)
FLOOR_BP = 0.15
EXTRA_BP = 0.35

# --------------------------------------------------------------------------------------------
# Sessions, early closes
# --------------------------------------------------------------------------------------------
sess = pd.to_datetime(pd.read_csv(os.path.join(ROOT, 'research/audits/league4-inputs/sessions_2016_2021.csv'))['date'])
sess = sess[(sess >= HIST_FROM) & (sess <= LOCK)].reset_index(drop=True)
DAYS = pd.DatetimeIndex(sess)
D = len(DAYS)
day_pos = {d: i for i, d in enumerate(DAYS)}
with open(os.path.join(ROOT, 'research/audits/league4-inputs/early_closes_2016_2021.txt')) as f:
    early = {pd.Timestamp(x.strip()) for x in f if x.strip()}
early = {d for d in early if d <= LOCK}
n_bars = np.array([7 if d in early else 13 for d in DAYS])
i_s0 = day_pos[SCORE_START]
i_s1 = day_pos[SCORE_END]

# --------------------------------------------------------------------------------------------
# Universe: monthly top-200 lists and membership spells
# --------------------------------------------------------------------------------------------
t200 = pd.read_csv(os.path.join(ROOT, 'data/reference/sp500/top200.csv'))
t200 = t200[t200['month'] <= '2021-12']
comp = pd.read_csv(os.path.join(ROOT, 'data/reference/sp500/components.csv'), parse_dates=['date'])
comp = comp[comp['date'] <= LOCK].reset_index(drop=True)
comp_rows = [set(s.split(',')) for s in comp['tickers']]
comp_dates = list(comp['date'])

scored_months = sorted({d.strftime('%Y-%m') for d in DAYS[i_s0:i_s1 + 1]})
t200s = t200[t200['month'].isin(scored_months)]
KEYS = sorted(t200s['key'].unique())
K = len(KEYS)
kpos = {k: j for j, k in enumerate(KEYS)}

# one ticker under two keys in the scored lists would make the truncated spell search ambiguous
_tick = t200s.groupby('ticker')['key'].nunique()
assert (_tick <= 1).all(), _tick[_tick > 1]


def spell(key):
    """(start, last) of the key's membership spell; last None = still running at the cut table's end."""
    m = re.match(r'^(.*)_(\d{8})$', key)
    tic, last = (m.group(1), pd.Timestamp(m.group(2))) if m else (key, None)
    if last is not None and last <= LOCK:
        idx = [i for i, d in enumerate(comp_dates) if d <= last and tic in comp_rows[i]]
        i = idx[-1]
        # the run must end on this row: next change row is last + 1 day and lacks the ticker
        assert i + 1 < len(comp_dates) and comp_dates[i + 1] - pd.Timedelta(days=1) == last \
            and tic not in comp_rows[i + 1], key
    else:
        i = len(comp_dates) - 1
        assert tic in comp_rows[i], key   # spell ends after the lockbox (or never): must be running
        last = None
    j = i
    while j - 1 >= 0 and tic in comp_rows[j - 1]:
        j -= 1
    return comp_dates[j], last


SPELLS = {k: spell(k) for k in KEYS}
month_sets = t200.groupby('month')['key'].apply(set).to_dict()
U = np.zeros((D, K), dtype=bool)
for i, d in enumerate(DAYS):
    ms = month_sets.get(d.strftime('%Y-%m'), set())
    for k in ms:
        if k in kpos:
            st, la = SPELLS[k]
            if st <= d and (la is None or d <= la):
                U[i, kpos[k]] = True

# --------------------------------------------------------------------------------------------
# Daily bars and corporate actions (section 1a), corrections (1b)
# --------------------------------------------------------------------------------------------
corr = pd.read_csv(os.path.join(ROOT, 'data/reference/sp500/action_corrections.csv'), parse_dates=['date'])
corr = corr[corr['date'] <= LOCK]

_RATIOS = sorted({(p / q, p, q) for p in range(1, 51) for q in range(1, 51)})
_RV = np.array([r[0] for r in _RATIOS])


def snap(r, noise):
    """nearest p/q (p, q in 1..50); kept only if within max(noise, 0.1%) of the observed ratio (A3)."""
    j = int(np.argmin(np.abs(_RV / r - 1)))
    v = _RV[j]
    return float(v) if abs(v / r - 1) <= max(noise, 1e-3) else float(r)


O = np.full((D, K), np.nan)
C = np.full((D, K), np.nan)
SPLIT = np.ones((D, K))
DIV = np.zeros((D, K))
SPIN = np.zeros((D, K))
HASBAR = np.zeros((D, K), dtype=bool)
events = []
for k in KEYS:
    j = kpos[k]
    dd = pd.read_csv(os.path.join(ROOT, f'data/cache/stocks/daily/{k}.csv.gz'))
    dd['date'] = pd.to_datetime(dd['t'].str[:10])
    dd = dd[dd['date'] <= LOCK]
    aa = pd.read_csv(os.path.join(ROOT, f'data/cache/stocks/daily_all/{k}.csv.gz'))
    aa['date'] = pd.to_datetime(aa['t'].str[:10])
    aa = aa[aa['date'] <= LOCK]
    dd = dd.merge(aa[['date', 'c_all']], on='date', how='left').sort_values('date').reset_index(drop=True)
    dd = dd[dd['date'] >= HIST_FROM].reset_index(drop=True)
    pos = dd['date'].map(day_pos)
    assert pos.notna().all(), k
    pos = pos.astype(int).values
    O[pos, j] = dd['o'].values
    C[pos, j] = dd['c'].values
    HASBAR[pos, j] = True
    c = dd['c'].values
    csp = dd['c_split'].values
    cdv = dd['c_div'].values
    fs = csp / c
    fv = cdv / c
    fa = dd['c_all'].values / c
    for r in range(1, len(dd)):
        rs = fs[r] / fs[r - 1]
        rv = fv[r] / fv[r - 1]
        ra = fa[r] / fa[r - 1]
        s = 1.0
        if abs(rs - 1) > 0.01:
            noise = 0.005 / csp[r] + 0.005 / csp[r - 1]
            s = snap(rs, noise)
        dv = 0.0
        if rv - 1 > max(2e-4, 3 * 0.01 / cdv[r - 1]):
            dv = round(c[r - 1] * (1 - fv[r - 1] / fv[r]), 4)
        x = ra / (rs * rv)
        sv = c[r - 1] * (1 - 1 / x) if x - 1 > 0.005 else 0.0
        if s != 1.0 or dv > 0 or sv > 0:
            SPLIT[pos[r], j] = s
            DIV[pos[r], j] = dv
            SPIN[pos[r], j] = sv
            events.append((k, str(dd['date'].iloc[r].date()), s, dv, sv, 'derived'))
for _, row in corr.iterrows():
    if row['key'] in kpos and row['date'] in day_pos:
        i, j = day_pos[row['date']], kpos[row['key']]
        SPLIT[i, j] = float(row['split'])
        SPIN[i, j] = float(row['spin_value'])
        events.append((row['key'], str(row['date'].date()), float(row['split']), DIV[i, j],
                       float(row['spin_value']), 'corrected'))

# night[d] = O[d] / ((C[d-1] - dividend[d] - spin[d]) / split[d]) - 1
NIGHT = np.full((D, K), np.nan)
NIGHT[1:] = O[1:] / ((C[:-1] - DIV[1:] - SPIN[1:]) / SPLIT[1:]) - 1
EXDATE = ((SPLIT != 1) | (DIV > 0) | (SPIN > 0)).astype(float)
EXDATE_NAN = EXDATE.copy()
EXDATE_NAN[~HASBAR] = np.nan     # alternative reading: no daily bar -> unknown flag

# --------------------------------------------------------------------------------------------
# P(d,k): any trade in 30-minute bars 0..L(d) = 15-minute bars starting before 15:30 (12:30 early)
# --------------------------------------------------------------------------------------------
PFIN = np.zeros((D, K), dtype=bool)
for k in KEYS:
    j = kpos[k]
    for y in (2020, 2021):
        fn = os.path.join(ROOT, f'data/cache/stocks/bars15/{k}/{y}.csv.gz')
        if not os.path.exists(fn):
            continue
        b = pd.read_csv(fn)
        ts = pd.to_datetime(b['t'], utc=True).dt.tz_convert('America/New_York')
        b['date'] = ts.dt.tz_localize(None).dt.normalize()
        b['mins'] = ts.dt.hour * 60 + ts.dt.minute
        b = b[(b['date'] <= LOCK) & b['c'].notna() & (b['v'] > 0)]
        b = b[b['date'].isin(day_pos.keys())]
        b = b[b['mins'] >= 570]
        cut = np.where(b['date'].isin(early), 570 + 30 * (7 - 1), 570 + 30 * (13 - 1))   # bars 0..L(d)
        b = b[b['mins'] < cut]
        for d in b['date'].unique():
            PFIN[day_pos[d], j] = True

# --------------------------------------------------------------------------------------------
# T-bill
# --------------------------------------------------------------------------------------------
irx = pd.read_csv(os.path.join(ROOT, 'data/cache/daily/_IRX.csv.gz'), parse_dates=['date'])
irx = irx[irx['date'] <= LOCK].set_index('date')['close'].sort_index()
rf = irx.reindex(irx.index.union(DAYS)).ffill().reindex(DAYS)
RF = np.maximum(rf.values / 100.0, 0.0)
RF_NIGHT = np.full(D, np.nan)
cal = np.array([(DAYS[i] - DAYS[i - 1]).days for i in range(1, D)])
RF_NIGHT[1:] = RF[:-1] * cal / 360.0

# --------------------------------------------------------------------------------------------
# Signal S(d,k): mean of finite nights j = d-251..d, defined if >= 240 finite
# --------------------------------------------------------------------------------------------
fin = np.isfinite(NIGHT)
nz = np.where(fin, NIGHT, 0.0)
cs_n = np.vstack([np.zeros((1, K)), np.cumsum(fin, axis=0)])
cs_s = np.vstack([np.zeros((1, K)), np.cumsum(nz, axis=0)])
CNT = np.full((D, K), np.nan)
SUM = np.full((D, K), np.nan)
for i in range(D):
    a = max(0, i - WINDOW + 1)
    CNT[i] = cs_n[i + 1] - cs_n[a]
    SUM[i] = cs_s[i + 1] - cs_s[a]
S = np.where(CNT >= MIN_PRESENT, SUM / np.where(CNT > 0, CNT, 1), np.nan)

# --------------------------------------------------------------------------------------------
# Spread table and per-side cost
# --------------------------------------------------------------------------------------------
spreads = json.load(open(os.path.join(ROOT, 'research/audits/league4-inputs/half_spread_bps_stocks_round2.json')))['keys']


def half_spread_bp(key, year, open_price):
    rest = spreads.get(key, {}).get('rest', {})
    yrs = sorted(int(y) for y in rest if int(y) <= LOCK.year)
    if not yrs:
        return 0.5 * 0.01 / open_price * 1e4, 'half_cent'
    best = min(yrs, key=lambda y: (abs(y - year), y))   # nearest, earlier on a tie
    return float(rest[str(best)]), f'rest_{best}'


def side_cost(key, i):
    hs, src = half_spread_bp(key, DAYS[i].year, O[i, kpos[key]])
    return (max(FLOOR_BP, hs) + EXTRA_BP) * 1e-4, src


# --------------------------------------------------------------------------------------------
# Picks at the close of each scored session with a next session
# --------------------------------------------------------------------------------------------
def make_picks(exflag):
    picks = {}
    elig_n = {}
    for i in range(i_s0, i_s1 + 1):
        if i + 1 >= D:            # no session d+1 in the panel: no pick on the last session
            picks[i] = []
            elig_n[i] = 0
            continue
        el = U[i] & PFIN[i] & np.isfinite(S[i]) & (exflag[i + 1] == 0)
        idx = np.where(el)[0]
        order = sorted(idx, key=lambda j: (-S[i, j], KEYS[j]))
        picks[i] = [KEYS[j] for j in order[:PICKS]]
        elig_n[i] = len(idx)
    return picks, elig_n


def run(picks, cost_mult=1.0):
    rows = []
    anomalies = []
    for i in range(i_s0, i_s1 + 1):
        g = 0.0
        cb = 0.0
        cs = 0.0
        held = picks.get(i - 1, []) if i - 1 >= i_s0 else []
        for k in held:
            j = kpos[k]
            w = 1.0 / PICKS
            if not HASBAR[i - 1, j]:
                anomalies.append((str(DAYS[i - 1].date()), k, 'no daily bar on the buy day'))
            if not HASBAR[i, j] or not np.isfinite(NIGHT[i, j]):
                anomalies.append((str(DAYS[i].date()), k, 'no bar or no night on the sale day'))
                continue
            g += w * (NIGHT[i, j] - RF_NIGHT[i])
            cb += w * side_cost(k, i - 1)[0] * cost_mult
            cs += w * side_cost(k, i)[0] * cost_mult
        night_net = g - cb
        bar0 = -cs
        net = (1 + night_net) * (1 + bar0) - 1
        rows.append((DAYS[i], net, g, cb + cs, len(held)))
    df = pd.DataFrame(rows, columns=['date', 'net', 'gross', 'cost', 'n_held']).set_index('date')
    return df, anomalies


def nw_t(x):
    x = np.asarray(x, float)
    n = len(x)
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    u = x - x.mean()
    s = u @ u / n
    for l in range(1, L + 1):
        s += 2 * (1 - l / (L + 1)) * (u[l:] @ u[:-l]) / n
    return x.mean() / math.sqrt(s / n), L


def summary(df, picks):
    n = len(df)
    t, L = nw_t(df['net'].values)
    tg, _ = nw_t(df['gross'].values)
    m = df['net'].mean()
    sd1 = df['net'].std(ddof=1)
    sd0 = df['net'].std(ddof=0)
    trades = sum(len(v) for v in picks.values())
    return {
        'first_session': str(df.index[0].date()), 'last_session': str(df.index[-1].date()),
        'sessions': n,
        'sessions_with_a_position': int((df['n_held'] > 0).sum()),
        'share_sessions_with_position': float((df['n_held'] > 0).mean()),
        'trades': trades,
        'pick_sessions': int(sum(1 for v in picks.values() if v)),
        'mean_excess_annual': m * 252,
        'gross_mean_excess_annual': df['gross'].mean() * 252,
        'cost_annual_sum_of_sides': df['cost'].mean() * 252,
        'cost_annual_gross_minus_net': (df['gross'] - df['net']).mean() * 252,
        'vol_annual_ddof1': sd1 * math.sqrt(252), 'vol_annual_ddof0': sd0 * math.sqrt(252),
        'sharpe_ddof1': m / sd1 * math.sqrt(252), 'sharpe_ddof0': m / sd0 * math.sqrt(252),
        't_hac': t, 't_hac_gross': tg, 'nw_lags': L,
        'mean_daily_net_bp': m * 1e4, 'mean_daily_gross_bp': df['gross'].mean() * 1e4,
        'exposure_night_share_of_sessions': float((df['n_held'] / PICKS).mean()),
    }



# --------------------------------------------------------------------------------------------
# Hand check of the first three trades (csv/gzip only; does not use the panel arrays above)
# --------------------------------------------------------------------------------------------
def hand_check(keys3, d0='2020-01-02', d1='2020-01-03'):
    import csv
    import gzip
    sessions = [r['date'] for r in csv.DictReader(open(os.path.join(ROOT, 'research/audits/league4-inputs/sessions_2016_2021.csv')))]
    sessions = [x for x in sessions if x <= '2021-12-31']
    i0 = sessions.index(d0)
    win = sessions[i0 - 251: i0 + 1]                      # the 252 nights j = d-251 .. d
    irx = {}
    for r in csv.DictReader(gzip.open(os.path.join(ROOT, 'data/cache/daily/_IRX.csv.gz'), 'rt')):
        if r['date'] <= '2021-12-31':
            irx[r['date']] = float(r['close'])
    rf_d0 = max(irx[max(x for x in irx if x <= d0)] / 100.0, 0.0)
    days_between = (pd.Timestamp(d1) - pd.Timestamp(d0)).days
    rf_n = rf_d0 * days_between / 360.0
    sp = json.load(open(os.path.join(ROOT, 'research/audits/league4-inputs/half_spread_bps_stocks_round2.json')))['keys']
    res = []
    for k in keys3:
        rows = {}
        for r in csv.DictReader(gzip.open(os.path.join(ROOT, f'data/cache/stocks/daily/{k}.csv.gz'), 'rt')):
            if r['t'][:10] <= '2021-12-31':
                rows[r['t'][:10]] = r
        alls = {}
        for r in csv.DictReader(gzip.open(os.path.join(ROOT, f'data/cache/stocks/daily_all/{k}.csv.gz'), 'rt')):
            if r['t'][:10] <= '2021-12-31':
                alls[r['t'][:10]] = float(r['c_all'])
        nights = []
        events = []
        for j in win:
            pj = sessions[sessions.index(j) - 1]
            if j not in rows or pj not in rows:
                continue
            a, b = rows[pj], rows[j]
            ca, cb_ = float(a['c']), float(b['c'])
            fs = (float(b['c_split']) / cb_) / (float(a['c_split']) / ca)
            fv = (float(b['c_div']) / cb_) / (float(a['c_div']) / ca)
            fa = (alls[j] / cb_) / (alls[pj] / ca)
            split = fs if abs(fs - 1) > 0.01 else 1.0
            div = round(ca * (1 - 1 / fv), 4) if fv - 1 > max(2e-4, 3 * 0.01 / float(a['c_div'])) else 0.0
            x = fa / (fs * fv)
            spin = ca * (1 - 1 / x) if x - 1 > 0.005 else 0.0
            if split != 1.0 or div or spin:
                events.append((j, split, div, spin))
            nights.append(float(b['o']) / ((ca - div - spin) / split) - 1)
        S_hand = sum(nights) / len(nights)
        a, b = rows[d0], rows[d1]
        fs = (float(b['c_split']) / float(b['c'])) / (float(a['c_split']) / float(a['c']))
        fv = (float(b['c_div']) / float(b['c'])) / (float(a['c_div']) / float(a['c']))
        night = float(b['o']) / float(a['c']) - 1
        rest = sp[k]['rest']
        yr = min((int(y) for y in rest), key=lambda y: (abs(y - 2020), y))
        side = (max(0.15, rest[str(yr)]) + 0.35) * 1e-4
        res.append({
            'key': k, 'window_first_night': win[0], 'nights_finite': len(nights), 'S_bp': S_hand * 1e4,
            'events_in_window': events,
            'close_d0': float(a['c']), 'open_d1': float(b['o']),
            'split_ratio_d1': fs, 'div_ratio_d1': fv, 'exdate_d1': int(abs(fs - 1) > 0.01 or fv - 1 > 2e-4),
            'night_d1': night, 'rf_d0': rf_d0, 'rf_night_d1': rf_n,
            'half_spread_bp': rest[str(yr)], 'spread_year': yr, 'side_cost_bp': side * 1e4,
            'trade_gross_excess': night - rf_n, 'trade_net_excess': night - rf_n - 2 * side,
            'contribution_to_day_net_approx': (night - rf_n - 2 * side) / 20,
        })
    return res

if __name__ == '__main__':
    picks, elig_n = make_picks(EXDATE)
    df, anomalies = run(picks)
    summ = summary(df, picks)
    df2, _ = run(picks, cost_mult=2.0)
    summ['mean_excess_annual_costs_doubled'] = df2['net'].mean() * 252
    summ['t_hac_costs_doubled'] = nw_t(df2['net'].values)[0]

    # sensitivity: NaN exdate flag on days with no daily bar
    picks_nan, _ = make_picks(EXDATE_NAN)
    diff_days = [str(DAYS[i].date()) for i in picks if picks[i] != picks_nan[i]]

    # diagnostics
    cost_src = {}
    for i, ks in picks.items():
        for k in ks:
            src = half_spread_bp(k, DAYS[i].year, O[i, kpos[k]])[1]
            cost_src[src.split('_')[0]] = cost_src.get(src.split('_')[0], 0) + 1
    pf_missing_with_bar = int(((U & HASBAR & ~PFIN)[i_s0:i_s1 + 1]).sum())
    exdate_blocked = 0
    for i in range(i_s0, i_s1):
        el0 = U[i] & PFIN[i] & np.isfinite(S[i])
        top = sorted(np.where(el0)[0], key=lambda j: (-S[i, j], KEYS[j]))[:PICKS]
        exdate_blocked += int(sum(EXDATE[i + 1, j] != 0 for j in top))
    n_picks = pd.Series({str(DAYS[i].date()): len(v) for i, v in picks.items()})
    distinct = sorted({k for v in picks.values() for k in v})
    key_counts = pd.Series([k for v in picks.values() for k in v]).value_counts()

    out = {
        'rule': 'D06 night_winners_night_only, window 252, min 240, picks 20, ex-date nights skipped',
        'round': 'league-4 round 2 (scored 2020-01-02..2021-12-31, history from 2016-01-04, starting flat)',
        'conventions': 'CONVENTIONS-STOCKS.md v1.4 (open side charged like the close: max(0.15, rest)+0.35 bp)',
        'summary': summ,
        'diagnostics': {
            'keys_in_scored_lists': K,
            'universe_size_min_max': [int(U[i_s0:i_s1 + 1].sum(1).min()), int(U[i_s0:i_s1 + 1].sum(1).max())],
            'eligible_min_max': [int(min(v for i, v in elig_n.items() if i < i_s1)),
                                 int(max(elig_n.values()))],
            'picks_per_session_counts': n_picks.value_counts().to_dict(),
            'anomalies_no_bar_on_sale_day': anomalies,
            'cost_source_counts_buy_side': cost_src,
            'universe_keys_with_bar_but_no_1530_price': pf_missing_with_bar,
            'top20_slots_blocked_by_exdate': exdate_blocked,
            'pick_days_that_change_if_no_bar_flag_is_nan': diff_days,
            'distinct_keys_picked': len(distinct),
            'most_picked_keys': key_counts.head(25).to_dict(),
            'derived_events_2019_2021': [e for e in events if e[1] >= '2018-12-01'][:0],  # filled below
            'corrections_applied': [e for e in events if e[5] == 'corrected'],
        },
        'daily': {str(d.date()): [float(a), float(b), float(c)] for d, a, b, c in
                  zip(df.index, df['net'], df['gross'], df['cost'])},
        'daily_columns': ['net_excess', 'gross_excess', 'cost'],
        'picks': {str(DAYS[i].date()): v for i, v in picks.items()},
    }
    ev = [e for e in events if e[1] >= '2018-12-01' and (e[2] != 1.0 or e[4] > 0)]
    out['diagnostics']['splits_and_spinoffs_2018_12_to_2021'] = ev
    del out['diagnostics']['derived_events_2019_2021']
    # ---- alternative readings, computed before any lab number was read ----
    sens = {}

    def _q(name, dfx, pk):
        t_, _ = nw_t(dfx['net'].values)
        sens[name] = {'mean_excess_annual': dfx['net'].mean() * 252, 'gross_mean_excess_annual': dfx['gross'].mean() * 252,
                      'cost_annual': dfx['cost'].mean() * 252, 't_hac': t_,
                      'trades': sum(len(v) for v in pk.values())}

    # (a) open side at the quoted 09:31 'open' half-spread (conventions 1.0-1.2), close side at 'rest'
    def side_cost_open_quoted(key, i):
        op = spreads.get(key, {}).get('open', {})
        yrs = sorted(int(y) for y in op)
        if yrs:
            best = min(yrs, key=lambda y: (abs(y - DAYS[i].year), y))
            hs = float(op[str(best)])
        else:
            hs = half_spread_bp(key, DAYS[i].year, O[i, kpos[key]])[0]
        return (max(FLOOR_BP, hs) + EXTRA_BP) * 1e-4, 'open'
    _sc = side_cost
    def _run_open_quoted(pk):
        rows = []
        for i in range(i_s0, i_s1 + 1):
            held = pk.get(i - 1, []) if i - 1 >= i_s0 else []
            g = sum((NIGHT[i, kpos[k]] - RF_NIGHT[i]) / PICKS for k in held)
            cb = sum(_sc(k, i - 1)[0] / PICKS for k in held)
            cs = sum(side_cost_open_quoted(k, i)[0] / PICKS for k in held)
            rows.append((DAYS[i], (1 + g - cb) * (1 - cs) - 1, g, cb + cs, len(held)))
        return pd.DataFrame(rows, columns=['date', 'net', 'gross', 'cost', 'n_held']).set_index('date')
    _q('open_side_quoted_0931_spread_v1.2', _run_open_quoted(picks), picks)
    # (b) no ex-date skip
    pk_b, _ = make_picks(np.zeros_like(EXDATE))
    _q('no_exdate_skip', run(pk_b)[0], pk_b)
    # (c) a position carried into 2020-01-02 (bought at the 2019-12-31 close), i.e. not starting flat
    pk_c = dict(picks)
    i_prev = i_s0 - 1
    el = U[i_prev] & np.isfinite(S[i_prev]) & (EXDATE[i_prev + 1] == 0)
    pk_c[i_prev] = [KEYS[j] for j in sorted(np.where(el)[0], key=lambda j: (-S[i_prev, j], KEYS[j]))[:PICKS]]
    def _run_from(pk, start_hold):
        rows = []
        for i in range(i_s0, i_s1 + 1):
            held = pk.get(i - 1, []) if i - 1 >= start_hold else []
            g = sum((NIGHT[i, kpos[k]] - RF_NIGHT[i]) / PICKS for k in held)
            cb = sum(side_cost(k, i - 1)[0] / PICKS for k in held)
            cs = sum(side_cost(k, i)[0] / PICKS for k in held)
            rows.append((DAYS[i], (1 + g - cb) * (1 - cs) - 1, g, cb + cs, len(held)))
        return pd.DataFrame(rows, columns=['date', 'net', 'gross', 'cost', 'n_held']).set_index('date')
    _q('carried_in_from_2019_12_31_close_(P not checked on 2019-12-31)', _run_from(pk_c, i_prev), pk_c)
    # (d) one side only (sale at the open free)
    rows = []
    for i in range(i_s0, i_s1 + 1):
        held = picks.get(i - 1, []) if i - 1 >= i_s0 else []
        g = sum((NIGHT[i, kpos[k]] - RF_NIGHT[i]) / PICKS for k in held)
        cb = sum(side_cost(k, i - 1)[0] / PICKS for k in held)
        rows.append((DAYS[i], g - cb, g, cb, len(held)))
    _q('close_side_only', pd.DataFrame(rows, columns=['date', 'net', 'gross', 'cost', 'n_held']).set_index('date'), picks)
    # (e) no T-bill subtraction (raw night returns)
    rows = []
    for i in range(i_s0, i_s1 + 1):
        held = picks.get(i - 1, []) if i - 1 >= i_s0 else []
        g = sum(NIGHT[i, kpos[k]] / PICKS for k in held)
        cb = sum(side_cost(k, i - 1)[0] / PICKS for k in held)
        cs = sum(side_cost(k, i)[0] / PICKS for k in held)
        rows.append((DAYS[i], (1 + g - cb) * (1 - cs) - 1, g, cb + cs, len(held)))
    _q('no_rf_subtraction', pd.DataFrame(rows, columns=['date', 'net', 'gross', 'cost', 'n_held']).set_index('date'), picks)
    # (f) sessions with no 15:30 price allowed (P not required)
    def _picks_noP():
        pk = {}
        for i in range(i_s0, i_s1 + 1):
            if i + 1 >= D:
                pk[i] = []
                continue
            el = U[i] & np.isfinite(S[i]) & (EXDATE[i + 1] == 0) & HASBAR[i]
            pk[i] = [KEYS[j] for j in sorted(np.where(el)[0], key=lambda j: (-S[i, j], KEYS[j]))[:PICKS]]
        return pk
    pk_f = _picks_noP()
    _q('P_not_required', run(pk_f)[0], pk_f)
    out['sensitivities_before_comparison'] = sens

    first = picks[i_s0]
    hc = hand_check(first[:3])
    for h in hc:
        j = kpos[h['key']]
        h['panel_S_bp'] = S[i_s0, j] * 1e4
        h['panel_night_d1'] = NIGHT[i_s0 + 1, j]
        h['panel_side_cost_bp'] = side_cost(h['key'], i_s0)[0] * 1e4
        h['rank_on_d0'] = first.index(h['key']) + 1
    out['hand_check_first_three_trades'] = hc
    out['first_session_picks_with_S_bp'] = [(k, S[i_s0, kpos[k]] * 1e4) for k in first]
    if os.path.exists(OUT_JSON):                 # keep the sections appended after the comparison
        _old = json.load(open(OUT_JSON))
        for _k in ('comparison_after_saving', 'extra_twin_check_after_comparison'):
            if _k in _old:
                out[_k] = _old[_k]
    with open(OUT_JSON, 'w') as f:
        json.dump(out, f, indent=1, default=str)
    print(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in out['diagnostics'].items() if k not in ('most_picked_keys',)}, indent=1, default=str)[:6000])


# --------------------------------------------------------------------------------------------
# EXTRA (added after the comparison; does not change any number above): an independent stock-swap twin,
# written from CONVENTIONS-STOCKS.md section 9 only (qlab/stocks/twins.py was not read). Not deciding.
#   python league4_D06_round2_cleanroom.py --twins 200
# --------------------------------------------------------------------------------------------
def twin_check(n_twins=200, seed=11):
    picks, _ = make_picks(EXDATE)
    tot = (1 + NIGHT) * (1 + (C / O - 1)) - 1                       # close-to-close total return
    VOL = np.full((D, K), np.nan)
    for i in range(60, D):
        w = tot[i - 60:i]
        ok = np.isfinite(w).sum(0) >= 40
        sd = np.nanstd(w, axis=0, ddof=1)
        VOL[i] = np.where(ok, sd, np.nan)
    rule_daily, _ = run(picks)
    rule_mean = rule_daily['net'].mean()
    # per scored decision day: eligible keys by quintile, the rule's demand per quintile
    plan = {}
    for i in range(i_s0, i_s1):
        uni = np.where(U[i])[0]
        known = uni[np.isfinite(VOL[i, uni])]
        order = known[np.argsort(VOL[i, known], kind='stable')]
        q = np.full(K, -1)
        n = len(order)
        q[order] = (np.arange(n) * 5) // n                         # 0 = calmest quintile
        elig = uni[HASBAR[i, uni]]
        groups = {g: list(elig[q[elig] == g]) for g in range(-1, 5)}
        need = [int(q[kpos[k]]) for k in picks[i]]
        plan[i] = (groups, need)
    rng = np.random.default_rng(seed)
    means = []
    fallback = 0
    for t in range(n_twins):
        net = np.zeros(i_s1 - i_s0 + 1)
        for i in range(i_s0, i_s1):
            groups, need = plan[i]
            taken = set()
            keys_t = []
            for g in need:
                cand = [k for k in groups.get(g, []) if k not in taken] if g >= 0 else \
                       [k for k in groups[-1] if k not in taken]
                if not cand:
                    fallback += 1
                    for g2 in sorted(range(5), key=lambda x: (abs(x - g), x)):
                        cand = [k for k in groups[g2] if k not in taken]
                        if cand:
                            break
                k2 = cand[int(rng.integers(len(cand)))]
                taken.add(k2)
                keys_t.append(k2)
            g_ = cb = cs = 0.0
            for k2 in keys_t:
                j = k2
                nt = NIGHT[i + 1, j]
                g_ += ((nt if np.isfinite(nt) else 0.0) - RF_NIGHT[i + 1]) / PICKS
                cb += side_cost(KEYS[j], i)[0] / PICKS
                cs += side_cost(KEYS[j], i + 1)[0] / PICKS if HASBAR[i + 1, j] else 0.0
            net[i + 1 - i_s0] = (1 + g_ - cb) * (1 - cs) - 1
        means.append(net.mean())
    means = np.array(means)
    return {'n_twins': n_twins, 'seed': seed, 'rule_mean_annual': rule_mean * 252,
            'twin_mean_annual': float(means.mean() * 252), 'twin_p95_annual': float(np.quantile(means, 0.95) * 252),
            'twin_max_annual': float(means.max() * 252),
            'p_value': float((1 + (means >= rule_mean).sum()) / (1 + n_twins)), 'quintile_fallbacks': fallback,
            'rule_picks_by_quintile_1_to_5_unknown': [sum(n_.count(g) for _, (gr, n_) in plan.items()) for g in (0, 1, 2, 3, 4, -1)]}


if __name__ == '__main__' and '--twins' in sys.argv:
    res = twin_check(int(sys.argv[sys.argv.index('--twins') + 1]))
    o = json.load(open(OUT_JSON))
    o['extra_twin_check_after_comparison'] = res
    with open(OUT_JSON, 'w') as f:
        json.dump(o, f, indent=1, default=str)
    print(json.dumps(res, indent=1))
