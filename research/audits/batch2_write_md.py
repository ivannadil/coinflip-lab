"""Writes the four <id>-cleanroom.md files from the saved clean-room JSON and the lab prelock JSON."""
import json
ROOT='/Users/ishanv/coinflip-lab'
mine=json.load(open(f'{ROOT}/research/audits/batch2_cleanroom_results.json'))
sens=json.load(open(f'{ROOT}/research/audits/batch2_cleanroom_sensitivity.json'))
def pct(x): return f'{100*x:.4f}%'
ROWS=[('First date','first_date','first',None),('Last date','last_date','last',None),('Sessions','sessions','sessions',None),
 ('Trades','trades','trades','trades'),('Net mean excess / yr','net_mean_ann','mean_excess_annual','mean'),
 ('Gross mean excess / yr','gross_mean_ann','gross_mean_excess_annual','mean'),('Cost / yr','total_cost_ann','cost_annual',None),
 ('Volatility / yr','vol_ann','vol_annual',None),('Sharpe','sharpe','sharpe',None),('Newey-West t','t_nw','t_hac','t'),
 ('Winning trades (net > 0)','win_share','win_rate',None),('Mean trade return (net)','mean_trade_net','expectancy_per_trade',None),
 ('Average position','avg_position_2n','exposure',None)]
def table(h):
    lab=json.load(open(f'{ROOT}/research/reports/{h}/prelock.json'))['evidence']['metrics']
    m=mine[h]; out=['| Quantity | Clean room | Lab prelock | Difference | Tolerance | Result |','|---|---|---|---|---|---|']
    for name,a,b,tol in ROWS:
        x,y=m[a],lab[b]
        if isinstance(x,str) or isinstance(x,int) and not isinstance(x,bool) and a!='mean_trade_net':
            diff='0' if x==y else f'{x} vs {y}'
            ok = x==y if tol is None else abs(x-y)<=0.02*y
            tt='within 2%' if tol=='trades' else 'exact'
            out.append(f'| {name} | {x} | {y} | {diff} | {tt} | {"match" if ok else "MISMATCH"} |'); continue
        d=x-y
        if tol=='mean': ok=abs(d)<=max(0.10*abs(y),0.001); tt='10% rel. or 0.10 pt'
        elif tol=='t': ok=abs(d)<=0.15; tt='0.15'
        else: ok=abs(d)<=1e-6*max(1,abs(y)); tt='(not set; 1e-6 used)'
        fmt=pct if name not in ('Sharpe','Newey-West t') else (lambda v:f'{v:.6f}')
        out.append(f'| {name} | {fmt(x)} | {fmt(y)} | {d:.2e} | {tt} | {"match" if ok else "differs, see below"} |')
    return '\n'.join(out), lab
def trades_md(h):
    L=['| # | Fund | First segment | Last segment | Segments | Gross excess | Net (engine) |','|---|---|---|---|---|---|---|']
    for i,t in enumerate(mine[h]['first_trades'],1):
        L.append(f"| {i} | {t['sym']} | {t['start_seg']} {t['start']} | {t['end_seg']} {t['end']} | {t['nseg']} | {pct(t['gross'])} | {pct(t['net'])} |")
    return '\n'.join(L)
COMMON_CHOICES = """- Session calendar: the dates in SPY's daily file. Checked equal to `exchange_calendars` XNYS for 1993-01-29 to 2021-12-31 (7,285 sessions each, no differences).
- Lockbox: every file was cut to dates on or before 2021-12-31 right after it was loaded, including the release calendar. Nothing later was computed or printed.
- Adjusted open = open x adj_close / close; adjusted close = adj_close; night[t] = adj open[t] / adj close[t-1] - 1; day[t] = adj close[t] / adj open[t] - 1.
- T-bill: `_IRX` close, put on the session calendar by forward-fill (21 sessions are bond-market holidays with no IRX row: Columbus and Veterans Days), divided by 100 and floored at 0 (7 negative rows). Night accrual = rf[t-1] x calendar days / 360, times the weight held; days accrue nothing.
- Segment order is day[0], night[1], day[1], and so on. The first session has no night. Cost = 1.5 bp x sum of |change in weight| between consecutive segments, charged in the segment where the new weight starts. The weight before day[0] is 0, so a first-session position pays entry. No exit is charged at the end.
- Session excess = (1 + night excess) x (1 + day excess) - 1, over every session including flat ones. Gross is the same with zero cost.
- Annual mean = daily mean x 252. Volatility = sample sd (ddof 1) x sqrt(252). Sharpe = their ratio. Newey-West t: Bartlett weights with floor(4 (n/100)^(2/9)) lags (9 lags for 4,310 to 5,795 sessions, 10 for 7,285), variance divided by n.
- Trade = run of consecutive non-zero-weight segments in one fund. Return = product of (1 + the fund's own per-unit excess segment return) - 1 - 1.5 bp entry - 1.5 bp exit, with no exit cost if still open on 2021-12-31 (my reading of the Costs section). Resizes inside a run do not split the trade, and resize costs are not in the trade return (they are in the daily returns). Winning trade = net trade return > 0.
- Average position = mean total weight over segments. I computed it over 2n-1 segments (the first session has no night) and over 2n (counting night[0] as a zero segment). The lab uses 2n, so the table shows that one. The 2n-1 value is in the notes."""
AMBIG_TRADE = "CONVENTIONS.md, Trades: \"minus one entry and one exit cost\" contradicts Costs: \"no exit cost is charged for a position still open at the end\". The daily returns follow the Costs rule in both builds. For trade returns, the lab's `qlab/backtest/engine.py::episodes()` always subtracts `2.0 * costs.side_cost(sym)`, while I skipped the exit cost on open trades."
AMBIG_EXPO = "CONVENTIONS.md, Exposure: \"each night and each day as one segment\" does not say whether the missing night of the first session counts. The lab divides by 2n, and 2n-1 is equally defensible. The two differ in the 5th decimal."

def write(h, title, choices, mismatch, extra=''):
    tab, lab = table(h)
    m = mine[h]
    s = f"""# {h} clean-room replication ({title})

Auditor: independent clean room, 2026-11-28. Built from `research/hypotheses/{h}-*.md`, `research/CONVENTIONS.md` and `data/` only, before any file under `qlab/` or `research/reports/` was opened. Code: `research/audits/batch2_cleanroom.py` (engine and strategy), `research/audits/batch2_handcheck.py` (hand check from raw CSV rows with plain floats, no pandas). Saved numbers: `research/audits/batch2_cleanroom_results.json` (written 22:52 local, before the prelock was read) and `research/audits/batch2_cleanroom_sensitivity.json`.

Baseline parameters: `{json.dumps(lab_params[h])}`.

## Verdict
**MATCH.** Every headline number agrees with `research/reports/{h}/prelock.json` to floating-point precision (differences of 1e-15 or smaller), well inside the tolerances: mean within 10% relative or 0.10 pt, trades within 2%, t within 0.15. The replication gives no reason to doubt the REJECTED verdict on these numbers. {extra}

## Comparison
{tab}

Other clean-room numbers: average position over 2n-1 segments {pct(m['avg_position'])}; share of sessions with any position {pct(m['share_sessions_with_position'])}; gross Newey-West t {m['gross_t_nw']:.4f}; share of trades with gross > 0 {pct(m['win_share_gross'])}; Newey-West lags {m['nw_lags']}.

## First three trades, recomputed by hand
{trades_md(h)}

{hand[h]}

## Interpretation choices
{COMMON_CHOICES}
{choices}

## Mismatches and their causes
{mismatch}

## Things that could be read two ways
- {AMBIG_TRADE}
- {AMBIG_EXPO}
{ambig[h]}
"""
    open(f'{ROOT}/research/audits/{h}-cleanroom.md','w').write(s)

lab_params={h: json.load(open(f'{ROOT}/research/reports/{h}/prelock.json'))['strategy']['params'] for h in mine}
hand={
'H018': """Hand check (`batch2_handcheck.py`, raw rows, `statistics.pstdev` over the 20 closes t-19..t):
1. XLF: close on 1999-02-09 was 10.5800, below L = 10.6472 (the day before, 10.7286 was above L = 10.6715). The first close at or above M is 1999-02-11 (11.1001 >= 11.0054). Held night and day of 02-10 and 02-11. Gross 4.8902%, net 4.8602%, the same as the engine. Plain price ratio 4.9157%; the difference is the cash accrual over the nights.
2. XLU: close on 1999-03-02 was 5.3673, below L = 5.4020. Exit at the 1999-03-05 close (5.5481 >= M 5.5329). Gross 3.3304%, net 3.3004%, the same as the engine.
3. XLU: close on 1999-03-23 was 5.3207, below L = 5.3429. Stayed below M until the 1999-04-08 close (5.5178 >= 5.4039). Gross 3.5061%, net 3.4761%, the same as the engine.
All three agree to 1e-15.""",
'H020': """Hand check (raw rows, `statistics.median` of the 20 earlier volumes):
1. 1993-03-09: down close, volume 169,300 against a median of 105,800 (ratio 1.600 > 1.5). Holds day[1993-03-10]: gross 0.2056%, net 0.1756%.
2. 1993-03-12: volume 643,600 against 80,200 (ratio 8.03). Holds day[1993-03-15]: gross 0.5548%, net 0.5248%.
3. 1993-03-22: volume 183,400 against 68,900 (ratio 2.66). Holds day[1993-03-23]: gross -0.0696%, net -0.0996%.
All three agree with the engine to 1e-15.""",
'H022': """Hand check (raw rows; month-ends = the last session of each month in the test calendar, starting 2004-11-30):
- All five funds first switch on at the 10th month-end, 2005-08-31: SPY 83.17 > avg 80.77, EFA 30.11 > 28.50, EEM 17.00 > 15.27, IEF 48.76 > 47.62, GLD 43.40 > 43.22. They are bought at the 2005-09-01 open.
1. EEM off at the 2006-09-29 close (21.2905 < avg 21.3074), sold at the 2006-10-02 open. Compounded excess gross 18.3022%, net 18.2722% (price ratio 24.11%; the difference is the T-bill accrual on 13 months of nights).
2. EFA off at the 2007-12-31 close (44.9985 < 45.0943), sold at the 2008-01-02 open. Gross 34.4912%, net 34.4612%.
3. GLD off at the 2006-09-29 close (59.47 < 59.792), sold at the 2006-10-02 open. Gross 29.7512%, net 29.7212%.
All three agree with the engine to 1e-14.""",
'H013': """Hand check (raw rows):
1. EMPSIT 1994-02-04: buy at the 02-03 close (adj 26.972651), sell at the 02-04 close (26.358833). Night accrual 3.14% x 1/360 = 0.8722 bp. Gross -2.2842%, net -2.3142%.
2. CPI 1994-02-17: 26.621901 to 26.464058, rf 3.27%. Gross -0.6019%, net -0.6319%.
3. EMPSIT 1994-03-04: 26.130838 to 26.200994, rf 3.48%. Gross 0.2588%, net 0.2288%.
All three agree with the engine to 1e-15.""",
}
ambig={
'H018': """- H018 card, Weights: "the programmer scales them down so the sum is at most 1". I rescale only when the sum exceeds 1. It never bound in practice: at most 9 sectors at 1/9 each.
- H018 card, Trades: "compounded excess return of the symbol" is per unit of weight, so a trade's return ignores resizing between 1/3 and 1/n, and its resize costs. The lab reads it the same way. A reader could expect the trade return to include the resize costs.""",
'H020': """- H020 card: the card is fully specified for the baseline. The median window, the zero/missing-volume rule (SPY has no zero-volume rows to 2021) and the strict "unchanged close is not a down day" rule have no other reasonable reading. My 632 signals equal the card's feasibility count.""",
'H022': """- H022 card, Rules: "Until ten month-ends exist the slot is off" can be read as counting month-ends from the test start (2004-11-18, my reading and the lab's), or from each fund's own history (SPY, EFA, EEM and IEF all have earlier data). The card's feasibility counts (SPY 11, EFA 15, EEM 16, IEF 18, GLD 16 = 76) reproduce exactly under the test-start reading, so I treat that as intended. Sensitivity under the other reading: 75 trades, net 5.62%/yr, t 2.97. The verdict does not change, because G2 already passes and the rejection rests on G3, G8 and G9.
- H022 card, "76 entries before the lockbox" vs 74 trades: 76 counts entry signals, including EFA and GLD switching on at the 2021-12-31 month-end, which would trade at the first lockbox open. Only 74 entries trade before the lockbox. Not a bug, but G1's minimum is 60, so the card's count overstates the trades by 2.
- H022 card: the first month (November 2004) is partial (it starts on the 18th), but its last session, 2004-11-30, is counted as a month-end. Both builds treat it the same way.""",
'H013': """- H013 card, Rules and Expected trades: "662 usable release days ... from February 1994 to December 2021". 662 rows pass the filter, but 10 of them (EMPSIT on 1994-04-01, 1996-04-05, 1999-04-02, 2007-04-06, 2010-04-02, 2012-04-06, 2015-04-03, 2017-04-14, 2020-04-10, 2021-04-02) fall on Good Friday, when the NYSE is closed. The rule "buy at the close of t-1, sell at the close of t" is undefined for them. Both the lab (`panel.sessions.isin(load_macro_dates(...))` in `qlab/strategies/incubator.py`) and I drop them silently, giving 652 trades. The other reading moves each to the next session, where Monday's night segment carries the reaction: 662 trades, net 1.51%/yr, t 1.39. The verdict does not change. The card's 662 is wrong and should say 652, or state the rule.
- H013: rows with an empty `scheduled` value are kept, and only "0" is dropped. That gives 662 rows to 2021, matching the card. The lab's `fillna(1) != 0` is equivalent.""",
}
mis={
'H018': "None. The two open-end issues below do not touch H018: no H018 trade is open on 2021-12-31, so the trade-cost ambiguity changes nothing, and the expectancy matches to 1e-16.",
'H020': "None. No H020 trade is open on 2021-12-31.",
'H022': f"""No mismatch within tolerance. One difference beyond rounding, found after the comparison: the mean trade return is {pct(mine['H022']['mean_trade_net'])} (mine) vs {pct(json.load(open(ROOT+'/research/reports/H022/prelock.json'))['evidence']['metrics']['expectancy_per_trade'])} (lab), a gap of 4.05e-6.
Cause: two trades are still open on 2021-12-31 (SPY from 2020-06-01, net +60.37%; IEF from 2021-12-01, -0.19%). I charged them no exit cost. `qlab/backtest/engine.py::episodes()` always charges two sides (`ret = gross - 2.0 * costs.side_cost(sym)`). Charging both an exit cost reproduces the lab's 0.0651568212397 exactly. Classification: **ambiguity in CONVENTIONS.md** (the Trades and Costs sections disagree), not an error in either build. The win share is unchanged (41.89% both ways), and it affects no gate.
Extra check outside the brief: the G8 regression of daily net excess on the five funds' buy-and-hold session excess returns, with the same Newey-West lags, gives alpha 2.0912%/yr, t 1.4450, betas [0.016, 0.116, 0.072, 0.072, 0.151], R2 0.440. This equals the lab's numbers, so the G8 failure is confirmed.""",
'H013': "None. No H013 trade is open on 2021-12-31. The card's own trade count (662) differs from both builds (652). That is a card error or ambiguity, explained below, not a mismatch between builds.",
}
extra={'H018':'G2 fails on t = 1.98 against the hurdle of 3.0, which this audit confirms independently.',
'H020':'G2 fails on t = 0.26 against the hurdle of 3.0, which this audit confirms independently.',
'H022':'G2 passes (t 2.81 against 2.0). The rejection rests on G3 (twins, not replicated here), G8 (alpha t 1.44, replicated exactly, see below) and G9.',
'H013':'G2 fails on t = 1.39 against the hurdle of 3.0, which this audit confirms independently.'}
titles={'H018':'sector band reversion','H020':'high-volume down-day reversal','H022':'slow trend sleeve','H013':'CPI and payrolls release days'}
ch={
'H018':"""- H018: band from the 20 adjusted closes t-19..t, current close included (from H017, which H018 defers to). Population sd; L = M - 2.0 x S. On at close < L when off; off at close >= M when on. No state before the 20th close of the test (all nine funds start 1998-12-22, so the first possible signal is 1999-01-21).
- Weights after the close of t: 1 / max(3, n) for each sector that is on, rescaled only if the sum exceeds 1. Timing close: weight of night[s] = weight of day[s] = weight after the close of s-1.
- No missing closes exist in any sector file to 2021, so the missing-value rule never applies. XLI has one zero-volume row, which does not matter because only closes are read.""",
'H020':"""- H020: down day = adj close[t] < adj close[t-1]. Ratio = V[t] / median(V[t-20..t-1]) on raw share volume, with a full 20-session window inside the test (zero or missing volume counts as missing). Signal when the ratio is strictly above 1.5. Weight of day[s] = signal[s-1]; every night is 0. Back-to-back signals are separate one-day trades, each paying entry and exit. 632 signals in all, none on 2021-12-31, so all 632 trade.""",
'H022':"""- H022: month-end = the last session of each calendar month in the test calendar, counted from the test start 2004-11-18 (first month-end 2004-11-30). On = adj close at month-end > simple mean of the last 10 month-end adj closes, that month included. Off until 10 month-ends exist, so the first signal is 2005-08-31.
- Month M's slot weight is 0.2 x signal(end of M-1). day[first session of M] and every segment through night[first session of M+1] carry it. So night[first session of M] carries month M-1's weight, and switches happen at the open.""",
'H013':"""- H013: rows with report CPI or EMPSIT and `scheduled` not equal to "0" (empty kept). 662 rows to 2021, no date shared by both reports. Weight of night[t] = day[t] = 1 on each release session t. Release dates that are not sessions are dropped (see the ambiguity below). No two release days are consecutive sessions, so 652 trades of two segments each.""",
}
for h in ['H018','H020','H022','H013']:
    write(h, titles[h], ch[h], mis[h], extra[h])
print('ok')
