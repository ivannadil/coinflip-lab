# H022 clean-room replication (slow trend sleeve)

Auditor: independent clean room, 2026-11-28. Built from `research/hypotheses/H022-*.md`, `research/CONVENTIONS.md` and `data/` only, before any file under `qlab/` or `research/reports/` was opened. Code: `research/audits/batch2_cleanroom.py` (engine and strategy), `research/audits/batch2_handcheck.py` (hand check from raw CSV rows with plain floats, no pandas). Saved numbers: `research/audits/batch2_cleanroom_results.json` (written 22:52 local, before the prelock was read) and `research/audits/batch2_cleanroom_sensitivity.json`.

Baseline parameters: `{"symbols": ["SPY", "EFA", "EEM", "IEF", "GLD"], "months": 10}`.

## Verdict
**MATCH.** Every headline number agrees with `research/reports/H022/prelock.json` to floating-point precision (differences of 1e-14 or smaller; the only other difference is the H022 per-trade mean, explained under Mismatches), well inside the tolerances: mean within 10% relative or 0.10 pt, trades within 2%, t within 0.15. The replication gives no reason to doubt the REJECTED verdict on these numbers. G2 passes (t 2.81 against 2.0). The rejection rests on G3 (twins, not replicated here), G8 (alpha t 1.44, replicated exactly, see below) and G9.

## Comparison
| Quantity | Clean room | Lab prelock | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| First date | 2004-11-18 | 2004-11-18 | 0 | exact | match |
| Last date | 2021-12-31 | 2021-12-31 | 0 | exact | match |
| Sessions | 4310 | 4310 | 0 | exact | match |
| Trades | 74 | 74 | 0 | within 2% | match |
| Net mean excess / yr | 5.2406% | 5.2406% | 1.73e-16 | 10% rel. or 0.10 pt | match |
| Gross mean excess / yr | 5.2662% | 5.2662% | 0.00e+00 | 10% rel. or 0.10 pt | match |
| Cost / yr | 0.0256% | 0.0256% | 0.00e+00 | (not set; 1e-6 used) | match |
| Volatility / yr | 8.6875% | 8.6875% | 0.00e+00 | (not set; 1e-6 used) | match |
| Sharpe | 0.603234 | 0.603234 | 1.89e-15 | (not set; 1e-6 used) | match |
| Newey-West t | 2.810752 | 2.810752 | 8.88e-15 | 0.15 | match |
| Winning trades (net > 0) | 41.8919% | 41.8919% | 0.00e+00 | (not set; 1e-6 used) | match |
| Mean trade return (net) | 6.5161% | 6.5157% | 4.05e-06 | (not set; 1e-6 used) | differs, see below |
| Average position | 67.0255% | 67.0255% | -1.11e-16 | (not set; 1e-6 used) | match |

Other clean-room numbers: average position over 2n-1 segments 67.0333%; share of sessions with any position 94.4780%; gross Newey-West t 2.8245; share of trades with gross > 0 41.8919%; Newey-West lags 9.

## First three trades, recomputed by hand
| # | Fund | First segment | Last segment | Segments | Gross excess | Net (engine) |
|---|---|---|---|---|---|---|
| 1 | EEM | day 2005-09-01 | night 2006-10-02 | 544 | 18.3022% | 18.2722% |
| 2 | EFA | day 2005-09-01 | night 2008-01-02 | 1172 | 34.4912% | 34.4612% |
| 3 | GLD | day 2005-09-01 | night 2006-10-02 | 544 | 29.7512% | 29.7212% |

Hand check (raw rows; month-ends = the last session of each month in the test calendar, starting 2004-11-30):
- All five funds first switch on at the 10th month-end, 2005-08-31: SPY 83.17 > avg 80.77, EFA 30.11 > 28.50, EEM 17.00 > 15.27, IEF 48.76 > 47.62, GLD 43.40 > 43.22. They are bought at the 2005-09-01 open.
1. EEM off at the 2006-09-29 close (21.2905 < avg 21.3074), sold at the 2006-10-02 open. Compounded excess gross 18.3022%, net 18.2722% (price ratio 24.11%; the difference is the T-bill accrual on 13 months of nights).
2. EFA off at the 2007-12-31 close (44.9985 < 45.0943), sold at the 2008-01-02 open. Gross 34.4912%, net 34.4612%.
3. GLD off at the 2006-09-29 close (59.47 < 59.792), sold at the 2006-10-02 open. Gross 29.7512%, net 29.7212%.
All three agree with the engine to 1e-14.

## Interpretation choices
- Session calendar: the dates in SPY's daily file. Checked equal to `exchange_calendars` XNYS for 1993-01-29 to 2021-12-31 (7,285 sessions each, no differences).
- Lockbox: every file was cut to dates on or before 2021-12-31 right after it was loaded, including the release calendar. Nothing later was computed or printed.
- Adjusted open = open x adj_close / close; adjusted close = adj_close; night[t] = adj open[t] / adj close[t-1] - 1; day[t] = adj close[t] / adj open[t] - 1.
- T-bill: `_IRX` close, put on the session calendar by forward-fill (21 sessions are bond-market holidays with no IRX row: Columbus and Veterans Days), divided by 100 and floored at 0 (7 negative rows). Night accrual = rf[t-1] x calendar days / 360, times the weight held; days accrue nothing.
- Segment order is day[0], night[1], day[1], and so on. The first session has no night. Cost = 1.5 bp x sum of |change in weight| between consecutive segments, charged in the segment where the new weight starts. The weight before day[0] is 0, so a first-session position pays entry. No exit is charged at the end.
- Session excess = (1 + night excess) x (1 + day excess) - 1, over every session including flat ones. Gross is the same with zero cost.
- Annual mean = daily mean x 252. Volatility = sample sd (ddof 1) x sqrt(252). Sharpe = their ratio. Newey-West t: Bartlett weights with floor(4 (n/100)^(2/9)) lags (9 lags for 4,310 to 5,795 sessions, 10 for 7,285), variance divided by n.
- Trade = run of consecutive non-zero-weight segments in one fund. Return = product of (1 + the fund's own per-unit excess segment return) - 1 - 1.5 bp entry - 1.5 bp exit, with no exit cost if still open on 2021-12-31 (my reading of the Costs section). Resizes inside a run do not split the trade, and resize costs are not in the trade return (they are in the daily returns). Winning trade = net trade return > 0.
- Average position = mean total weight over segments. I computed it over 2n-1 segments (the first session has no night) and over 2n (counting night[0] as a zero segment). The lab uses 2n, so the table shows that one. The 2n-1 value is in the notes.
- H022: month-end = the last session of each calendar month in the test calendar, counted from the test start 2004-11-18 (first month-end 2004-11-30). On = adj close at month-end > simple mean of the last 10 month-end adj closes, that month included. Off until 10 month-ends exist, so the first signal is 2005-08-31.
- Month M's slot weight is 0.2 x signal(end of M-1). day[first session of M] and every segment through night[first session of M+1] carry it. So night[first session of M] carries month M-1's weight, and switches happen at the open.

## Mismatches and their causes
No mismatch within tolerance. One difference beyond rounding, found after the comparison: the mean trade return is 6.5161% (mine) vs 6.5157% (lab), a gap of 4.05e-6.
Cause: two trades are still open on 2021-12-31 (SPY from 2020-06-01, net +60.37%; IEF from 2021-12-01, -0.19%). I charged them no exit cost. `qlab/backtest/engine.py::episodes()` always charges two sides (`ret = gross - 2.0 * costs.side_cost(sym)`). Charging both an exit cost reproduces the lab's 0.0651568212397 exactly. Classification: **ambiguity in CONVENTIONS.md** (the Trades and Costs sections disagree), not an error in either build. The win share is unchanged (41.89% both ways), and it affects no gate.
Extra check outside the brief: the G8 regression of daily net excess on the five funds' buy-and-hold session excess returns, with the same Newey-West lags, gives alpha 2.0912%/yr, t 1.4450, betas [0.016, 0.116, 0.072, 0.072, 0.151], R2 0.440. This equals the lab's numbers, so the G8 failure is confirmed.

## Things that could be read two ways
- CONVENTIONS.md, Trades: "minus one entry and one exit cost" contradicts Costs: "no exit cost is charged for a position still open at the end". The daily returns follow the Costs rule in both builds. For trade returns, the lab's `qlab/backtest/engine.py::episodes()` always subtracts `2.0 * costs.side_cost(sym)`, while I skipped the exit cost on open trades.
- CONVENTIONS.md, Exposure: "each night and each day as one segment" does not say whether the missing night of the first session counts. The lab divides by 2n, and 2n-1 is equally defensible. The two differ in the 5th decimal.
- H022 card, Rules: "Until ten month-ends exist the slot is off" can be read as counting month-ends from the test start (2004-11-18, my reading and the lab's), or from each fund's own history (SPY, EFA, EEM and IEF all have earlier data). The card's feasibility counts (SPY 11, EFA 15, EEM 16, IEF 18, GLD 16 = 76) reproduce exactly under the test-start reading, so I treat that as intended. Sensitivity under the other reading: 75 trades, net 5.62%/yr, t 2.97. The verdict does not change, because G2 already passes and the rejection rests on G3, G8 and G9.
- H022 card, "76 entries before the lockbox" vs 74 trades: 76 counts entry signals, including EFA and GLD switching on at the 2021-12-31 month-end, which would trade at the first lockbox open. Only 74 entries trade before the lockbox. Not a bug, but G1's minimum is 60, so the card's count overstates the trades by 2.
- H022 card: the first month (November 2004) is partial (it starts on the 18th), but its last session, 2004-11-30, is counted as a month-end. Both builds treat it the same way.
