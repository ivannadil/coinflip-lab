#!/usr/bin/env python
"""Clean-room rebuild of league 4's D06 (night winners over 252 nights) on round 2.

Scored sessions 2020-01-02 .. 2021-12-31, history from 2016-01-04, starting flat.
Written from: research/drafts/league-4/D06-night-winners-one-year.md, D04-night-winners-at-night.md,
RECONCILIATION.md (D04 items 1-4, D06 item 1 only), research/CONVENTIONS-STOCKS.md sections 1-6 and its change
lists (v1.4; v1.5 adds two data rules, implemented from the page's 1.4-to-1.5 list only),
research/CONVENTIONS.md (T-bill, Newey-West). Plain pandas/numpy; qlab is not imported.
Lockbox: every table is cut at 2021-12-31 straight after it is read.

Usage: .venv/bin/python research/audits/league4_D06_round2_cleanroom.py [--conventions 1.4|1.5|1.6] [--twins N]
  default 1.6. Writes research/audits/league4_D06_round2_cleanroom.json: the 1.6 results at the top level,
  the earlier audits under "under_1_5" and "under_1_4". Reading switches (1.6 alternatives, rebuilt data):
  --outage-strict, --outage-median-rows.
v1.5 rule 1: a key-day with a daily bar but no traded bar at or after 30-minute bar n_bars-2 (15:00; 12:00 on an
  early close) has all its bars missing, so P(d,k) is undefined; daily open and close stay.
v1.5 rule 2: a daily bar with zero volume is no daily bar (no trade that day; a held weight is carried; the move
  across the gap is counted at the next real session; section 4's stopped-trading rule applies).
v1.6 item 1: a key-day whose bars stop early (1.5 rule 1) and whose volume is below 40% of its median over the 20
  sessions before (zero-volume rows not counted) is no daily bar either. Read here only where the key has a
  15-minute file for that year ("its bars stop early" needs bars); --outage-strict tests file-less years too.
v1.6 item 2 (the fill inside a session with no trade) never applies: D06 trades only at the open and the close.
v1.6 item 3: a purchase at the close of a key's last real session is no trade (nothing bought, charged, counted).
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
CONV = sys.argv[sys.argv.index('--conventions') + 1] if '--conventions' in sys.argv else '1.6'
assert CONV in ('1.4', '1.5', '1.6'), CONV
V15 = CONV in ('1.5', '1.6')                # zero-volume bars are no bar; bars that stop early are missing
V16 = CONV == '1.6'                         # outage days are no daily bar; a last-session purchase is no trade
OUT_STRICT = '--outage-strict' in sys.argv  # alternative: a year without a bar file counts as "bars stop early"
OUT_ROWS = '--outage-median-rows' in sys.argv   # alternative: median over the key's previous 20 rows
BAR_YEARS = (2019, 2020, 2021)              # bars: P on 2020-2021 decisions; the outage test on the signal's nights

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
# P(d,k): any trade in 30-minute bars 0..L(d) = 15-minute bars starting before 15:30 (12:30 early)
# --------------------------------------------------------------------------------------------
PFIN = np.zeros((D, K), dtype=bool)      # a trade in 30-minute bars 0..L(d), L(d) = n_bars - 2
LATE = np.zeros((D, K), dtype=bool)      # a trade in 30-minute bar n_bars-2 or later (v1.5 rule 1)
HASFILE = np.zeros((D, K), dtype=bool)   # the key has a 15-minute file for the session's year
YEAR_OF = np.array([d.year for d in DAYS])
for k in KEYS:
    j = kpos[k]
    for y in BAR_YEARS:
        fn = os.path.join(ROOT, f'data/cache/stocks/bars15/{k}/{y}.csv.gz')
        if not os.path.exists(fn):
            continue
        HASFILE[YEAR_OF == y, j] = True
        b = pd.read_csv(fn)
        ts = pd.to_datetime(b['t'], utc=True).dt.tz_convert('America/New_York')
        b['date'] = ts.dt.tz_localize(None).dt.normalize()
        b['mins'] = ts.dt.hour * 60 + ts.dt.minute
        b = b[(b['date'] <= LOCK) & b['c'].notna() & (b['v'] > 0)]
        b = b[b['date'].isin(day_pos.keys())]
        b = b[b['mins'] >= 570]
        nb = np.where(b['date'].isin(early), 7, 13)
        endP = 570 + 30 * (nb - 1)               # end of bar L(d): 15:30 (12:30 on an early close)
        late0 = 570 + 30 * (nb - 2)              # start of bar n_bars - 2: 15:00 (12:00)
        sess_end = 570 + 30 * nb                 # 16:00 (13:00); later prints are outside the session
        m = b['mins'].values
        for d in b.loc[m < endP, 'date'].unique():
            PFIN[day_pos[d], j] = True
        for d in b.loc[(m >= late0) & (m < sess_end), 'date'].unique():
            LATE[day_pos[d], j] = True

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
HASBAR0 = np.zeros((D, K), dtype=bool)  # daily bars after rule 2, before the 1.6 outage test
events = []
ZERO_VOL = []
OUTAGE = []                              # (key, date, volume, median, ratio)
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
    if V15:                                   # rule 2: a zero-volume daily bar is no daily bar
        zv = dd['v'] == 0
        for x in dd.loc[zv, 'date']:
            ZERO_VOL.append((k, str(x.date())))
        dd = dd[~zv].reset_index(drop=True)
    pos = dd['date'].map(day_pos)
    assert pos.notna().all(), k
    pos = pos.astype(int).values
    HASBAR0[pos, j] = True
    if V16:                                   # 1.6 item 1: an outage key-day is no daily bar
        early_stop = ~LATE[pos, j] & (HASFILE[pos, j] | OUT_STRICT)
        vol = dd['v'].values.astype(float)
        vpos = pd.Series(vol, index=pos)
        out_mask = np.zeros(len(dd), dtype=bool)
        for r in np.where(early_stop)[0]:
            if OUT_ROWS:
                win = vol[max(0, r - 20):r]
            else:
                win = vpos.loc[pos[r] - 20:pos[r] - 1].values
            if len(win) == 0:
                continue
            med = float(np.median(win))
            if vol[r] < 0.4 * med:
                out_mask[r] = True
                OUTAGE.append((k, str(dd['date'].iloc[r].date()), int(vol[r]), med, vol[r] / med))
        dd = dd[~out_mask].reset_index(drop=True)
        pos = pos[~out_mask]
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

PFIN_14 = PFIN.copy()
RULE1 = HASBAR0 & ~LATE                  # 1.5 rule 1 (bars stop early); read on 2020-2021 decision days
if V15:
    PFIN = PFIN & ~RULE1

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
def make_picks(exflag, pfin=None, s_arr=None):
    pfin = PFIN if pfin is None else pfin
    s_arr = S if s_arr is None else s_arr
    picks = {}
    elig_n = {}
    for i in range(i_s0, i_s1 + 1):
        if i + 1 >= D:            # no session d+1 in the panel: no pick on the last session
            picks[i] = []
            elig_n[i] = 0
            continue
        el = U[i] & pfin[i] & np.isfinite(s_arr[i]) & (exflag[i + 1] == 0)
        idx = np.where(el)[0]
        order = sorted(idx, key=lambda j: (-s_arr[i, j], KEYS[j]))
        picks[i] = [KEYS[j] for j in order[:PICKS]]
        elig_n[i] = len(idx)
    return picks, elig_n


def signal(nightx):
    finx = np.isfinite(nightx)
    nzx = np.where(finx, nightx, 0.0)
    cn = np.vstack([np.zeros((1, K)), np.cumsum(finx, axis=0)])
    cs_ = np.vstack([np.zeros((1, K)), np.cumsum(nzx, axis=0)])
    out_ = np.full((D, K), np.nan)
    for i in range(D):
        a = max(0, i - WINDOW + 1)
        c_ = cn[i + 1] - cn[a]
        out_[i] = np.where(c_ >= MIN_PRESENT, (cs_[i + 1] - cs_[a]) / np.where(c_ > 0, c_, 1), np.nan)
    return out_


STOP_DEFAULT = 'no_trade' if V16 else 'buy_cost_only'     # 1.6 item 3 settles the 1.5 ambiguity


def run(picks, cost_mult=1.0, stop_rule=None, buy_cost=None, sell_cost=None, rf_on=True,
        sell_side=True, first_buy=None, gap_rf='deduct'):
    """Book every pick: bought at the close of session i, sold at the next official open it can be filled at.
    Section 4 (with the 1.2 notes): a new weight in a key with no daily bar that day is zeroed; a held weight on a
    session without a daily bar is carried with return 0 and the move across the gap is counted at the next real
    session; no daily bar on 5 sessions in a row ends the holding at the close of its last day with a bar (cash from
    then; at zero if that close is below half the close 20 sessions earlier, on the same share basis).
    stop_rule says how such an ending is charged (the page does not say): 'buy_cost_only' (default: the purchase was
    filled and is charged, the ending is not a fill), 'round_trip' (the ending also pays a sale), 'no_trade'
    (1.6 item 3: nothing is bought, charged or counted; the default from 1.6 on).
    gap_rf says how a carried weight pays the T-bill: 'deduct' (default: every night of the gap, as cash would
    earn), 'none' (only the night of the next real session), 'whole_at_m' (the whole gap's T-bill at that night)."""
    stop_rule = STOP_DEFAULT if stop_rule is None else stop_rule
    first_buy = i_s0 if first_buy is None else first_buy
    bc = buy_cost or (lambda k, i: side_cost(k, i)[0])
    sc = sell_cost or (lambda k, i: side_cost(k, i)[0])
    rfn = RF_NIGHT if rf_on else np.zeros(D)
    n = i_s1 - i_s0 + 1
    g = np.zeros(n)
    cb = np.zeros(n)
    cs = np.zeros(n)
    nh = np.zeros(n, dtype=int)
    bw = np.zeros(n)                     # weight carried through the bars of a day (positions that could not be sold)
    nw = np.zeros(n)                     # weight held in the night segment of a day
    notes = []
    trades = 0
    w = 1.0 / PICKS
    for i in range(first_buy, i_s1):
        for k in picks.get(i, []):
            j = kpos[k]
            t = i + 1 - i_s0
            if not HASBAR[i, j]:
                notes.append((str(DAYS[i].date()), k, 'no daily bar on the buy day: new weight zeroed'))
                continue
            if HASBAR[i + 1, j]:
                assert np.isfinite(NIGHT[i + 1, j]), (k, DAYS[i + 1])
                trades += 1
                g[t] += w * (NIGHT[i + 1, j] - rfn[i + 1])
                cb[t] += w * bc(k, i) * cost_mult
                if sell_side:
                    cs[t] += w * sc(k, i + 1) * cost_mult
                nh[t] += 1
                nw[t] += w
                continue
            nxt = [x for x in range(i + 1, min(i + 6, D)) if HASBAR[x, j]]
            if nxt:                                       # carried over the gap, sold at the next real open
                m = nxt[0]
                trades += 1
                gap = O[m, j] / ((C[i, j] - DIV[m, j] - SPIN[m, j]) / SPLIT[m, j]) - 1
                for x in range(i + 1, m):
                    if gap_rf == 'deduct':
                        g[x - i_s0] += w * (0.0 - rfn[x])
                    nh[x - i_s0] += 1
                    nw[x - i_s0] += w
                    bw[x - i_s0] += w
                rf_m = rfn[i + 1:m + 1].sum() if gap_rf == 'whole_at_m' else rfn[m]
                g[m - i_s0] += w * (gap - rf_m)
                nh[m - i_s0] += 1
                nw[m - i_s0] += w
                cb[t] += w * bc(k, i) * cost_mult
                if sell_side:
                    cs[m - i_s0] += w * sc(k, m) * cost_mult
                notes.append((str(DAYS[i].date()), k, f'carried over a session without a daily bar; sold at the '
                              f'open of {DAYS[m].date()}, gap return {gap:.6f}'))
                continue
            if i + 5 >= D:                                # the gap runs into the panel's end: held to the end
                trades += 1
                for x in range(i + 1, D):
                    g[x - i_s0] += w * (0.0 - rfn[x])
                    nh[x - i_s0] += 1
                cb[t] += w * bc(k, i) * cost_mult
                notes.append((str(DAYS[i].date()), k, 'no daily bar to the end of the panel: held to the end'))
                continue
            spl = float(np.prod(SPLIT[i - 19:i + 1, j])) if i >= 20 else np.nan
            c20 = C[i - 20, j] / spl if i >= 20 else np.nan
            failed = not (np.isfinite(c20) and C[i, j] >= 0.5 * c20)
            notes.append((str(DAYS[i].date()), k, 'stopped trading: no daily bar on the next 5 sessions; the holding '
                          f'ends at the close of {DAYS[i].date()} ' + ('at zero (failure)' if failed else
                          f'at that close ({C[i, j]:.2f}; 20 sessions earlier {c20:.2f})') + f'; booked {stop_rule}'))
            if stop_rule == 'no_trade':
                continue
            trades += 1
            cb[t] += w * bc(k, i) * cost_mult
            if failed:
                g[t] += w * (-1.0)
            if stop_rule == 'round_trip' and sell_side:
                cs[t] += w * sc(k, i) * cost_mult
    net = (1 + (g - cb)) * (1 + (-cs)) - 1        # same order of operations as the first (1.4) audit
    nbs = n_bars[i_s0:i_s1 + 1]
    expo = (nw + nbs * bw) / (1 + nbs)    # mean total weight over the day's segments (night and bars)
    df = pd.DataFrame({'net': net, 'gross': g, 'cost': cb + cs, 'n_held': nh, 'exposure': expo},
                      index=DAYS[i_s0:i_s1 + 1])
    df.index.name = 'date'
    return df, notes, trades


def nw_t(x):
    x = np.asarray(x, float)
    n = len(x)
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    u = x - x.mean()
    s = u @ u / n
    for l in range(1, L + 1):
        s += 2 * (1 - l / (L + 1)) * (u[l:] @ u[:-l]) / n
    return x.mean() / math.sqrt(s / n), L


def summary(df, picks, trades):
    n = len(df)
    t, L = nw_t(df['net'].values)
    tg, _ = nw_t(df['gross'].values)
    m = df['net'].mean()
    sd1 = df['net'].std(ddof=1)
    sd0 = df['net'].std(ddof=0)
    return {
        'first_session': str(df.index[0].date()), 'last_session': str(df.index[-1].date()),
        'sessions': n,
        'sessions_with_a_position': int((df['n_held'] > 0).sum()),
        'share_sessions_with_position': float((df['n_held'] > 0).mean()),
        'trades': trades,
        'picks_made': int(sum(len(v) for v in picks.values())),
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
        'exposure_mean_weight_over_segments': float(df['exposure'].mean()),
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
            if r['t'][:10] <= '2021-12-31' and not (V15 and float(r['v']) == 0):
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


def _variant(flags, conv='1.6'):
    """Load a second copy of this script with other reading switches (the data are rebuilt)."""
    import importlib.util as ilu
    saved = sys.argv
    sys.argv = ['x', '--conventions', conv] + list(flags)
    try:
        spec_ = ilu.spec_from_file_location('cr_variant_' + conv.replace('.', '') + ''.join(f.strip('-') for f in flags),
                                            os.path.abspath(__file__))
        mod = ilu.module_from_spec(spec_)
        spec_.loader.exec_module(mod)
    finally:
        sys.argv = saved
    pk_v, _ = mod.make_picks(mod.EXDATE)
    return mod, pk_v, mod.run(pk_v)


def compute():
    """Everything saved for one conventions version."""
    picks, elig_n = make_picks(EXDATE)
    df, notes, trades = run(picks)
    summ = summary(df, picks, trades)
    df2, _, _ = run(picks, cost_mult=2.0)
    summ['mean_excess_annual_costs_doubled'] = df2['net'].mean() * 252
    summ['t_hac_costs_doubled'] = nw_t(df2['net'].values)[0]

    picks_nan, _ = make_picks(EXDATE_NAN)
    diff_days = [str(DAYS[i].date()) for i in picks if set(picks[i]) != set(picks_nan[i])]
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
    r1 = (U & RULE1)[i_s0:i_s1 + 1]
    r1_days = {str(DAYS[i_s0 + i].date()): int(v) for i, v in enumerate(r1.sum(1)) if v}
    out = {
        'rule': 'D06 night_winners_night_only, window 252, min 240, picks 20, ex-date nights skipped',
        'round': 'league-4 round 2 (scored 2020-01-02..2021-12-31, history from 2016-01-04, starting flat)',
        'conventions': f'CONVENTIONS-STOCKS.md v{CONV} (open side charged like the close: max(0.15, rest)+0.35 bp)'
                       + ('; v1.5 rules 1 and 2 and v1.6 items 1 and 3 applied' if V16 else
                          '; v1.5 rules 1 and 2 applied' if V15 else ''),
        'summary': summ,
        'diagnostics': {
            'keys_in_scored_lists': K,
            'universe_size_min_max': [int(U[i_s0:i_s1 + 1].sum(1).min()), int(U[i_s0:i_s1 + 1].sum(1).max())],
            'eligible_min_max': [int(min(v for i, v in elig_n.items() if i < i_s1)), int(max(elig_n.values()))],
            'eligible_on_2021_10_25': int(elig_n[day_pos[pd.Timestamp('2021-10-25')]]),
            'picks_per_session_counts': n_picks.value_counts().to_dict(),
            'booking_notes': notes,
            'cost_source_counts_buy_side': cost_src,
            'universe_keys_with_bar_but_no_1530_price': pf_missing_with_bar,
            'v15_rule1_universe_key_days_2020_2021_by_date': r1_days if V15 else 'not applied (1.4)',
            'v15_rule2_zero_volume_bars_dropped': ({k: sum(1 for x in ZERO_VOL if x[0] == k) for k in sorted({x[0] for x in ZERO_VOL})}
                                                   if V15 else 'not applied (1.4)'),
            'v15_rule2_zero_volume_bars_from_2019': [x for x in ZERO_VOL if x[1] >= '2019-01-01' and x[0] != 'LB_20210802']
                                                    + ([('LB_20210802', '2021-08-03 .. 2021-12-31')] if any(x[0] == 'LB_20210802' for x in ZERO_VOL) else []),
            'top20_slots_blocked_by_exdate': exdate_blocked,
            'pick_days_that_change_if_no_bar_flag_is_nan': diff_days,
            'distinct_keys_picked': len(distinct),
            'most_picked_keys': key_counts.head(25).to_dict(),
            'corrections_applied': [e for e in events if e[5] == 'corrected'],
            'splits_and_spinoffs_2018_12_to_2021': [e for e in events if e[1] >= '2018-12-01' and (e[2] != 1.0 or e[4] > 0)],
        },
        'daily': {str(d.date()): [float(a), float(b), float(c)] for d, a, b, c in
                  zip(df.index, df['net'], df['gross'], df['cost'])},
        'daily_columns': ['net_excess', 'gross_excess', 'cost'],
        'picks': {str(DAYS[i].date()): v for i, v in picks.items()},
    }

    # ---- alternative readings (computed before the comparison of this version) ----
    sens = {}

    def _q(name, res, pk):
        dfx, _, tr = res
        sens[name] = {'mean_excess_annual': dfx['net'].mean() * 252, 'gross_mean_excess_annual': dfx['gross'].mean() * 252,
                      'cost_annual': dfx['cost'].mean() * 252, 't_hac': nw_t(dfx['net'].values)[0], 'trades': tr}

    def side_cost_open_quoted(key, i):
        op = spreads.get(key, {}).get('open', {})
        yrs = sorted(int(y) for y in op)
        if yrs:
            best = min(yrs, key=lambda y: (abs(y - DAYS[i].year), y))
            hs = float(op[str(best)])
        else:
            hs = half_spread_bp(key, DAYS[i].year, O[i, kpos[key]])[0]
        return (max(FLOOR_BP, hs) + EXTRA_BP) * 1e-4
    _q('open_side_quoted_0931_spread_v1.2', run(picks, sell_cost=side_cost_open_quoted), picks)
    pk_b, _ = make_picks(np.zeros_like(EXDATE))
    _q('no_exdate_skip', run(pk_b), pk_b)
    pk_c = dict(picks)
    i_prev = i_s0 - 1
    el = U[i_prev] & np.isfinite(S[i_prev]) & (EXDATE[i_prev + 1] == 0)
    pk_c[i_prev] = [KEYS[j] for j in sorted(np.where(el)[0], key=lambda j: (-S[i_prev, j], KEYS[j]))[:PICKS]]
    _q('carried_in_from_2019_12_31_close_(P not checked on 2019-12-31)', run(pk_c, first_buy=i_prev), pk_c)
    _q('close_side_only', run(picks, sell_side=False), picks)
    _q('no_rf_subtraction', run(picks, rf_on=False), picks)
    pk_f = {}
    for i in range(i_s0, i_s1 + 1):
        if i + 1 >= D:
            pk_f[i] = []
            continue
        el = U[i] & np.isfinite(S[i]) & (EXDATE[i + 1] == 0) & HASBAR[i]
        pk_f[i] = [KEYS[j] for j in sorted(np.where(el)[0], key=lambda j: (-S[i, j], KEYS[j]))[:PICKS]]
    _q('P_not_required', run(pk_f), pk_f)
    if V15:
        _q('v15_stopped_holding_booked_no_trade', run(picks, stop_rule='no_trade'), picks)
        _q('v15_exdate_flag_nan_on_days_without_a_daily_bar', run(picks_nan), picks_nan)
        _q('v15_stopped_holding_booked_round_trip', run(picks, stop_rule='round_trip'), picks)
        pk_r2, _ = make_picks(EXDATE, pfin=PFIN_14)
        _q('v15_rule_2_only_(rule 1 off)', run(pk_r2), pk_r2)
        # rule 2 read for the signal as a gap night: the first real session after a zero-volume gap gets
        # O / (last real close, adjusted) - 1 instead of NaN
        ng = NIGHT.copy()
        zv_set = {(kpos[k], day_pos[pd.Timestamp(x)]) for k, x in ZERO_VOL if k in kpos and pd.Timestamp(x) in day_pos}
        if V16:                                   # 1.6: an outage day is a gap of the same kind
            zv_set |= {(kpos[k], day_pos[pd.Timestamp(x)]) for k, x, *_ in OUTAGE if pd.Timestamp(x) in day_pos}
        for (j, i) in zv_set:
            m = i + 1
            while m < D and (j, m) in zv_set:
                m += 1
            p_ = i - 1
            while p_ >= 0 and (j, p_) in zv_set:
                p_ -= 1
            if m < D and p_ >= 0 and HASBAR[m, j] and HASBAR[p_, j] and not np.isfinite(ng[m, j]):
                ng[m, j] = O[m, j] / ((C[p_, j] - DIV[m, j] - SPIN[m, j]) / SPLIT[m, j]) - 1
        s_g = signal(ng)
        pk_g, _ = make_picks(EXDATE, s_arr=s_g)
        _q('v15_zero_volume_gap_counted_as_one_night_in_the_signal' + ('_(1.6: and outage gaps)' if V16 else ''), run(pk_g), pk_g)
        out['diagnostics']['pick_days_changed_by_gap_night_reading'] = [str(DAYS[i].date()) for i in picks if set(picks[i]) != set(pk_g[i])]
        out['diagnostics']['pick_days_changed_by_rule_1'] = {str(DAYS[i].date()): {'out': sorted(set(pk_r2[i]) - set(picks[i])),
                                                              'in': sorted(set(picks[i]) - set(pk_r2[i]))}
                                                             for i in picks if set(picks[i]) != set(pk_r2[i])}
    if V16:
        uo = [x for x in OUTAGE if x[1] >= '2019-01-01']
        by_date = {}
        for k_, d_, *_ in uo:
            i_ = day_pos[pd.Timestamp(d_)]
            e_ = by_date.setdefault(d_, {'keys': 0, 'universe_keys': 0})
            e_['keys'] += 1
            e_['universe_keys'] += int(U[i_, kpos[k_]])
        out['diagnostics']['v16_outage_key_days_2019_2021_by_date'] = by_date
        out['diagnostics']['v16_outage_key_days_2019_2021'] = uo
        _q('v16_stopped_holding_charged_buy_(my 1.5 reading)', run(picks, stop_rule='buy_cost_only'), picks)
        _q('v16_carried_weight_pays_no_T_bill_on_the_gap_night', run(picks, gap_rf='none'), picks)
        _q('v16_carried_weight_pays_the_whole_gap_T_bill_at_the_next_session', run(picks, gap_rf='whole_at_m'), picks)
        if not (OUT_STRICT or OUT_ROWS):
            for flag, name in (('--outage-strict', 'v16_outage_test_also_on_years_without_a_bar_file'),
                               ('--outage-median-rows', 'v16_outage_median_over_the_previous_20_rows')):
                mod, pk_v, res_v = _variant([flag])
                _q(name, res_v, pk_v)
                sens[name]['pick_days_that_differ'] = {str(DAYS[i].date()): {'out': sorted(set(picks[i]) - set(pk_v.get(i, []))),
                                                       'in': sorted(set(pk_v.get(i, [])) - set(picks[i]))}
                                                      for i in picks if set(picks[i]) != set(pk_v.get(i, []))}
                sens[name]['outage_key_days_2019_2021'] = len([x for x in mod.OUTAGE if x[1] >= '2019-01-01'])
            mod15, pk15, _ = _variant([], conv='1.5')
            _q('v16_outage_test_off_(1.5 data, stop as no trade = the lab 1.5 reading)', mod15.run(pk15, stop_rule='no_trade'), pk15)
            out['diagnostics']['pick_days_changed_vs_1_5'] = {str(DAYS[i].date()): {'out': sorted(set(pk15[i]) - set(picks[i])),
                                                              'in': sorted(set(picks[i]) - set(pk15[i]))}
                                                             for i in picks if set(picks[i]) != set(pk15[i])}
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
    return out


def save(out):
    """1.6 results go to the top level; 1.5 under 'under_1_5', 1.4 under 'under_1_4'. Sections appended after a
    comparison (comparison_after_saving, extra_twin_check_after_comparison) are kept on a rerun."""
    old = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    keep_keys = ('comparison_after_saving', 'extra_twin_check_after_comparison')
    slot = {'1.4': 'under_1_4', '1.5': 'under_1_5'}.get(CONV)
    if slot is None:
        new = {'conventions_version_of_top_level': '1.6', **out}
        if old.get('conventions_version_of_top_level') == '1.6':
            for k_ in keep_keys:
                if k_ in old:
                    new[k_] = old[k_]
        for u in ('under_1_5', 'under_1_4'):
            if u in old:
                new[u] = old[u]
    else:
        prev = old.get(slot, {})
        for k_ in keep_keys:
            if k_ in prev:
                out[k_] = prev[k_]
        new = dict(old)
        new[slot] = out
    with open(OUT_JSON, 'w') as f:
        json.dump(new, f, indent=1, default=str)


# --------------------------------------------------------------------------------------------
# EXTRA (added after the first comparison; not deciding): an independent stock-swap twin, written from
# CONVENTIONS-STOCKS.md section 9 only (qlab/stocks/twins.py was not read).
#   python league4_D06_round2_cleanroom.py [--conventions 1.4|1.5] --twins 200
# --------------------------------------------------------------------------------------------
def twin_check(n_twins=200, seed=11):
    picks, _ = make_picks(EXDATE)
    tot = (1 + NIGHT) * (1 + (C / O - 1)) - 1                       # close-to-close total return
    VOL = np.full((D, K), np.nan)
    for i in range(60, D):
        w = tot[i - 60:i]
        ok = np.isfinite(w).sum(0) >= 40
        with np.errstate(all='ignore'):
            sd = np.nanstd(w, axis=0, ddof=1)
        VOL[i] = np.where(ok, sd, np.nan)
    rule_daily, _, _ = run(picks)
    rule_mean = rule_daily['net'].mean()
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
    no_next_bar = 0
    for t in range(n_twins):
        gd = np.zeros(i_s1 - i_s0 + 1)
        cbd = np.zeros(i_s1 - i_s0 + 1)
        csd = np.zeros(i_s1 - i_s0 + 1)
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
            for j in keys_t:                                       # section 4 booking, as for the rule
                t_ = i + 1 - i_s0
                if V16 and not any(HASBAR[x, j] for x in range(i + 1, min(i + 6, D))) and i + 5 < D:
                    no_next_bar += 1                               # 1.6 item 3: a last-session purchase is no trade
                    continue
                cbd[t_] += side_cost(KEYS[j], i)[0] / PICKS
                if HASBAR[i + 1, j]:
                    gd[t_] += (NIGHT[i + 1, j] - RF_NIGHT[i + 1]) / PICKS
                    csd[t_] += side_cost(KEYS[j], i + 1)[0] / PICKS
                    continue
                no_next_bar += 1
                nxt = [x for x in range(i + 1, min(i + 6, D)) if HASBAR[x, j]]
                if nxt:                                            # carried; the gap is counted at the next bar
                    m = nxt[0]
                    for x in range(i + 1, m):
                        gd[x - i_s0] += (0.0 - RF_NIGHT[x]) / PICKS
                    gap = O[m, j] / ((C[i, j] - DIV[m, j] - SPIN[m, j]) / SPLIT[m, j]) - 1
                    gd[m - i_s0] += (gap - RF_NIGHT[m]) / PICKS
                    csd[m - i_s0] += side_cost(KEYS[j], m)[0] / PICKS
                elif i + 5 < D:                                     # stopped trading: ends at the close of i
                    c20 = C[i - 20, j] / float(np.prod(SPLIT[i - 19:i + 1, j]))
                    if not (np.isfinite(c20) and C[i, j] >= 0.5 * c20):
                        gd[t_] += -1.0 / PICKS
        net = (1 + (gd - cbd)) * (1 + (-csd)) - 1
        means.append(net.mean())
    means = np.array(means)
    return {'conventions': CONV, 'n_twins': n_twins, 'seed': seed, 'rule_mean_annual': rule_mean * 252,
            'twin_mean_annual': float(means.mean() * 252), 'twin_p95_annual': float(np.quantile(means, 0.95) * 252),
            'twin_max_annual': float(means.max() * 252),
            'p_value': float((1 + (means >= rule_mean).sum()) / (1 + n_twins)), 'quintile_fallbacks': fallback,
            'twin_nights_without_a_next_bar': no_next_bar,
            'rule_picks_by_quintile_1_to_5_unknown': [sum(n_.count(g) for _, (gr, n_) in plan.items()) for g in (0, 1, 2, 3, 4, -1)]}


if __name__ == '__main__':
    if '--twins' in sys.argv:
        res = twin_check(int(sys.argv[sys.argv.index('--twins') + 1]))
        o = json.load(open(OUT_JSON))
        slot = {'1.4': 'under_1_4', '1.5': 'under_1_5'}.get(CONV)
        if slot is None:
            o['extra_twin_check_after_comparison'] = res
        else:
            o.setdefault(slot, {})['extra_twin_check_after_comparison'] = res
        with open(OUT_JSON, 'w') as f:
            json.dump(o, f, indent=1, default=str)
        print(json.dumps(res, indent=1))
    else:
        out = compute()
        save(out)
        print(json.dumps(out['summary'], indent=1))
        print(json.dumps({k: v for k, v in out['diagnostics'].items()
                          if k not in ('most_picked_keys', 'corrections_applied', 'splits_and_spinoffs_2018_12_to_2021')},
                         indent=1, default=str)[:5000])
