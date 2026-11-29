"""Clean-room replication of H018, H020, H022, H013 (batch 2, 2026-11-28).

Built only from the hypothesis cards, research/CONVENTIONS.md and data/. Does not import qlab.
Every series is truncated to <= 2021-12-31 immediately after loading.
"""
import json
import math
import sys

import numpy as np
import pandas as pd

ROOT = '/Users/ishanv/coinflip-lab'
END = pd.Timestamp('2021-12-31')
COST = 1.5e-4  # per side, on |change in weight|


def load(sym):
    d = pd.read_csv(f'{ROOT}/data/cache/daily/{sym}.csv.gz', parse_dates=['date']).set_index('date')
    d = d[d.index <= END]  # lockbox seal: truncate immediately
    return d


SPY_RAW = load('SPY')
CAL_ALL = SPY_RAW.index  # session calendar = SPY dates (verified equal to XNYS 1993-01-29..2021-12-31)
IRX = load('_IRX')


def rf_series(cal):
    r = IRX['close'].reindex(IRX.index.union(cal)).ffill().reindex(cal)
    return (r / 100.0).clip(lower=0.0)


def segments(sym, cal):
    d = load(sym).reindex(cal)
    f = d['adj_close'] / d['close']
    ao = d['open'] * f
    ac = d['adj_close']
    night = ao / ac.shift(1) - 1.0
    day = ac / ao - 1.0
    return night, day, ac, d


def run(cal, syms, w_night, w_day, label):
    """cal: test sessions. w_night, w_day: DataFrames (cal x syms) of weights.
    Segment order: day[0], night[1], day[1], ... (night[0] does not exist)."""
    n = len(cal)
    rf = rf_series(cal).values
    caldays = np.r_[np.nan, np.diff(cal.values).astype('timedelta64[D]').astype(float)]
    acc = np.r_[0.0, rf[:-1] * caldays[1:] / 360.0]  # accrual for night[t]
    R_n = np.zeros((n, len(syms)))
    R_d = np.zeros((n, len(syms)))
    for j, s in enumerate(syms):
        nr, dr, _, _ = segments(s, cal)
        R_n[:, j] = nr.fillna(0.0).values
        R_d[:, j] = dr.fillna(0.0).values
    WN = w_night[syms].values.astype(float).copy()
    WD = w_day[syms].values.astype(float).copy()
    WN[0, :] = 0.0  # no night segment on the first session
    # check for missing returns where weight is non-zero
    for j, s in enumerate(syms):
        nr, dr, _, _ = segments(s, cal)
        bad = ((WN[:, j] != 0) & nr.isna().values) | ((WD[:, j] != 0) & dr.isna().values)
        bad[0] = bad[0] and WD[0, j] != 0 and np.isnan(dr.values[0])
        if bad.any():
            print(label, 'WARNING missing return with weight', s, int(bad.sum()))
    # flattened segment sequence, cost at the segment where new weight starts
    seqW = np.empty((2 * n, len(syms)))
    seqW[0::2] = WN
    seqW[1::2] = WD
    seqW = seqW[1:]  # drop night[0]
    prev = np.vstack([np.zeros((1, len(syms))), seqW[:-1]])
    cost_seq = COST * np.abs(seqW - prev).sum(axis=1)
    cost_n = np.r_[0.0, cost_seq[1::2]]
    cost_d = cost_seq[0::2]
    ex_n_gross = (WN * (R_n - acc[:, None])).sum(axis=1)
    ex_d_gross = (WD * R_d).sum(axis=1)
    ex_n_gross[0] = 0.0
    net = (1 + ex_n_gross - cost_n) * (1 + ex_d_gross - cost_d) - 1
    gross = (1 + ex_n_gross) * (1 + ex_d_gross) - 1

    # trades: runs of non-zero weight per symbol over the segment sequence
    trades = []
    seg_ex = np.empty((2 * n, len(syms)))
    seg_ex[0::2] = R_n - acc[:, None]
    seg_ex[1::2] = R_d
    seg_ex = seg_ex[1:]
    seg_label = []
    for t in range(n):
        if t > 0:
            seg_label.append((cal[t], 'night'))
        seg_label.append((cal[t], 'day'))
    for j, s in enumerate(syms):
        on = seqW[:, j] != 0
        i = 0
        L = len(on)
        while i < L:
            if on[i]:
                k = i
                while k + 1 < L and on[k + 1]:
                    k += 1
                g = float(np.prod(1 + seg_ex[i:k + 1, j]) - 1)
                open_at_end = (k == L - 1)
                netr = g - COST - (0.0 if open_at_end else COST)
                trades.append(dict(sym=s, start=str(seg_label[i][0].date()), start_seg=seg_label[i][1],
                                   end=str(seg_label[k][0].date()), end_seg=seg_label[k][1],
                                   nseg=k - i + 1, gross=g, net=netr, open_at_end=open_at_end))
                i = k + 1
            else:
                i += 1

    def stats(x):
        x = np.asarray(x)
        m = x.mean()
        sd = x.std(ddof=1)
        lags = int(math.floor(4 * (len(x) / 100.0) ** (2.0 / 9.0)))
        e = x - m
        g0 = (e @ e) / len(x)
        s = g0
        for l in range(1, lags + 1):
            s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / len(x)
        se = math.sqrt(s / len(x))
        return dict(mean_ann=m * 252, vol_ann=sd * math.sqrt(252), sharpe=m / sd * math.sqrt(252),
                    t_nw=m / se, nw_lags=lags)

    sn = stats(net)
    sg = stats(gross)
    totw = seqW.sum(axis=1)
    res = dict(
        first_date=str(cal[0].date()), last_date=str(cal[-1].date()), sessions=n,
        trades=len(trades),
        net_mean_ann=sn['mean_ann'], gross_mean_ann=sg['mean_ann'], vol_ann=sn['vol_ann'],
        sharpe=sn['sharpe'], t_nw=sn['t_nw'], nw_lags=sn['nw_lags'],
        gross_t_nw=sg['t_nw'], gross_sharpe=sg['sharpe'],
        win_share=float(np.mean([tr['net'] > 0 for tr in trades])) if trades else float('nan'),
        win_share_gross=float(np.mean([tr['gross'] > 0 for tr in trades])) if trades else float('nan'),
        avg_position=float(totw.mean()),  # 2n-1 segments
        avg_position_2n=float(totw.sum() / (2 * n)),  # alt: counting night[0] as a zero segment
        share_sessions_with_position=float(np.mean((WN.sum(1) + WD.sum(1)) > 0)),
        total_cost_ann=float(cost_seq.sum() / n * 252),
        mean_trade_net=float(np.mean([tr['net'] for tr in trades])) if trades else float('nan'),
    )
    detail = dict(net=net, gross=gross, trades=trades, WN=WN, WD=WD, cost_n=cost_n, cost_d=cost_d,
                  acc=acc, R_n=R_n, R_d=R_d)
    return res, detail


# ---------------------------------------------------------------- H018
def h018(length=20, k=2.0, timing='close', max_slots=3,
         sectors=('XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY')):
    sectors = list(sectors)
    start = max(load(s).index[0] for s in sectors)
    cal = CAL_ALL[CAL_ALL >= start]
    state = pd.DataFrame(0, index=cal, columns=sectors)
    for s in sectors:
        ac = segments(s, cal)[2]
        M = ac.rolling(length, min_periods=length).mean()
        S = ac.rolling(length, min_periods=length).std(ddof=0)
        L = M - k * S
        st = 0
        out = []
        for t in range(len(cal)):
            if np.isnan(M.iloc[t]) or np.isnan(ac.iloc[t]):
                out.append(st)
                continue
            c = ac.iloc[t]
            if st == 0 and c < L.iloc[t]:
                st = 1
            elif st == 1 and c >= M.iloc[t]:
                st = 0
            out.append(st)
        state[s] = out
    nOn = state.sum(axis=1)
    w_after = state.div(np.maximum(max_slots, nOn), axis=0).fillna(0.0)
    tot = w_after.sum(axis=1)
    w_after = w_after.div(np.maximum(1.0, tot), axis=0)
    w_day = w_after.shift(1).fillna(0.0)
    if timing == 'close':
        w_night = w_after.shift(1).fillna(0.0)
    else:
        w_night = w_after.shift(2).fillna(0.0)
    res, det = run(cal, sectors, w_night, w_day, 'H018')
    det['state'] = state
    det['w_after'] = w_after
    return res, det


# ---------------------------------------------------------------- H020
def h020(symbol='SPY', window=20, ratio=1.5, hold='day'):
    d = load(symbol)
    cal = CAL_ALL[CAL_ALL >= d.index[0]]
    _, _, ac, raw = segments(symbol, cal)
    V = raw['volume'].where(raw['volume'] > 0)
    med = V.shift(1).rolling(window, min_periods=window).median()
    down = ac < ac.shift(1)
    sig = (down & (V / med > ratio)).fillna(False).astype(float)
    # also require no NaN in window (min_periods ensures full window of non-NaN)
    w_day = pd.DataFrame({symbol: sig.shift(1).fillna(0.0)})
    if hold == 'day':
        w_night = pd.DataFrame({symbol: 0.0}, index=cal)
    else:
        w_night = pd.DataFrame({symbol: sig.shift(2).fillna(0.0)})
    res, det = run(cal, [symbol], w_night, w_day, 'H020')
    res['signals_incl_last'] = int(sig.sum())
    det['sig'] = sig
    det['med'] = med
    det['V'] = V
    det['ac'] = ac
    return res, det


# ---------------------------------------------------------------- H022
def h022(symbols=('SPY', 'EFA', 'EEM', 'IEF', 'GLD'), months=10, history='test'):
    symbols = list(symbols)
    start = max(load(s).index[0] for s in symbols)
    cal = CAL_ALL[CAL_ALL >= start]
    slot = 1.0 / len(symbols)
    per = pd.Series(cal.to_period('M'), index=cal)
    is_me = per.ne(per.shift(-1))  # last session of each month in the calendar
    is_me.iloc[-1] = True  # 2021-12-31 is the last session of December 2021
    is_first = per.ne(per.shift(1))
    is_first.iloc[0] = True
    w_day = pd.DataFrame(0.0, index=cal, columns=symbols)
    w_night = pd.DataFrame(0.0, index=cal, columns=symbols)
    sigs = {}
    for s in symbols:
        if history == 'test':
            ac = segments(s, cal)[2]
            me_dates = cal[is_me.values]
            me_close = ac.reindex(me_dates)
        else:  # use the fund's own full pre-test history for the average
            full = load(s)['adj_close']
            fcal = CAL_ALL[CAL_ALL >= full.index[0]]
            fper = pd.Series(fcal.to_period('M'), index=fcal)
            fme = fcal[fper.ne(fper.shift(-1)).values]
            me_close = full.reindex(fme)
        avg = me_close.rolling(months, min_periods=months).mean()
        on = (me_close > avg) & avg.notna()
        sig_month = pd.Series(on.values.astype(float), index=me_close.index.to_period('M'))
        sigs[s] = sig_month
        # month M position = signal from last close of M-1
        pos_month = per.map(lambda p: sig_month.get(p - 1, 0.0))
        # day[s] carries position of month of s ; night[s] carries position of month of s
        # except night[first session of month] carries previous month's position
        wd = pos_month.values * slot
        prevmonth_pos = per.map(lambda p: sig_month.get(p - 2, 0.0)).values * slot
        wn = np.where(is_first.values, prevmonth_pos, wd)
        w_day[s] = wd
        w_night[s] = wn
    res, det = run(cal, symbols, w_night, w_day, 'H022')
    det['sigs'] = sigs
    return res, det


# ---------------------------------------------------------------- H013
def h013(symbol='SPY', reports='CPI,EMPSIT', segment='both'):
    cal_csv = pd.read_csv(f'{ROOT}/data/reference/macro_release_dates.csv', dtype={'scheduled': 'string'},
                          parse_dates=['date'])
    cal_csv = cal_csv[cal_csv['date'] <= END]  # lockbox seal
    reps = reports.split(',')
    rel = cal_csv[cal_csv['report'].isin(reps) & (cal_csv['scheduled'].fillna('') != '0')]
    d = load(symbol)
    cal = CAL_ALL[CAL_ALL >= d.index[0]]
    rdays = pd.DatetimeIndex(sorted(set(rel['date'])))
    not_session = rdays.difference(cal)
    flag = pd.Series(cal.isin(rdays).astype(float), index=cal)
    wn = flag if segment in ('both', 'night') else flag * 0
    wd = flag if segment in ('both', 'day') else flag * 0
    res, det = run(cal, [symbol], pd.DataFrame({symbol: wn}), pd.DataFrame({symbol: wd}), 'H013')
    res['release_rows_used'] = int(len(rel))
    res['release_days_unique'] = int(len(rdays))
    res['release_days_not_sessions'] = [str(x.date()) for x in not_session]
    res['release_days_in_test'] = int(flag.sum())
    det['flag'] = flag
    return res, det


def counts_h022(det):
    out = {}
    for s, sm in det['sigs'].items():
        out[s] = int(((sm == 1) & (sm.shift(1).fillna(0) == 0)).sum())
    return out


if __name__ == '__main__':
    results = {}
    r, d18 = h018()
    results['H018'] = r
    r, d20 = h020()
    results['H020'] = r
    r, d22 = h022()
    r['entries_per_fund'] = counts_h022(d22)
    results['H022'] = r
    r, d13 = h013()
    results['H013'] = r
    # first three trades of each, from the engine
    for key, det in [('H018', d18), ('H020', d20), ('H022', d22), ('H013', d13)]:
        results[key]['first_trades'] = sorted(det['trades'], key=lambda x: (x['start'], x['sym']))[:3]
    json.dump(results, open(f'{ROOT}/research/audits/batch2_cleanroom_results.json', 'w'), indent=1, default=str)
    for kk, v in results.items():
        print(kk, {a: b for a, b in v.items() if a != 'first_trades'})
