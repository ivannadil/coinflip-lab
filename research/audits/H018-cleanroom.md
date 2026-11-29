# H018 clean-room replication (sector band reversion)

Auditor: independent clean room, 2026-11-28. Built from `research/hypotheses/H018-*.md`, `research/CONVENTIONS.md` and `data/` only, before any file under `qlab/` or `research/reports/` was opened. Code: `research/audits/batch2_cleanroom.py` (engine and strategy), `research/audits/batch2_handcheck.py` (hand check from raw CSV rows with plain floats, no pandas). Saved numbers: `research/audits/batch2_cleanroom_results.json` (written 22:52 local, before the prelock was read) and `research/audits/batch2_cleanroom_sensitivity.json`.

Baseline parameters: `{"sectors": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "length": 20, "k": 2.0, "timing": "close", "max_slots": 3}`.

## Verdict
**MATCH.** Every headline number agrees with `research/reports/H018/prelock.json` to floating-point precision (differences of 1e-15 or smaller), well inside the tolerances: mean within 10% relative or 0.10 pt, trades within 2%, t within 0.15. The replication gives no reason to doubt the REJECTED verdict on these numbers. G2 fails on t = 1.98 against the hurdle of 3.0, which this audit confirms independently.

## Comparison
| Quantity | Clean room | Lab prelock | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| First date | 1998-12-22 | 1998-12-22 | 0 | exact | match |
| Last date | 2021-12-31 | 2021-12-31 | 0 | exact | match |
| Sessions | 5795 | 5795 | 0 | exact | match |
| Trades | 892 | 892 | 0 | within 2% | match |
| Net mean excess / yr | 5.8153% | 5.8153% | -9.99e-16 | 10% rel. or 0.10 pt | match |
| Gross mean excess / yr | 6.1777% | 6.1777% | 0.00e+00 | 10% rel. or 0.10 pt | match |
| Cost / yr | 0.3623% | 0.3623% | 0.00e+00 | (not set; 1e-6 used) | match |
| Volatility / yr | 15.9321% | 15.9321% | 0.00e+00 | (not set; 1e-6 used) | match |
| Sharpe | 0.365005 | 0.365005 | -6.27e-15 | (not set; 1e-6 used) | match |
| Newey-West t | 1.975244 | 1.975244 | -3.35e-14 | 0.15 | match |
| Winning trades (net > 0) | 71.9731% | 71.9731% | 0.00e+00 | (not set; 1e-6 used) | match |
| Mean trade return (net) | 0.7518% | 0.7518% | 1.73e-18 | (not set; 1e-6 used) | match |
| Average position | 39.7757% | 39.7757% | 0.00e+00 | (not set; 1e-6 used) | match |

Other clean-room numbers: average position over 2n-1 segments 39.7791%; share of sessions with any position 55.4443%; gross Newey-West t 2.0968; share of trades with gross > 0 72.3094%; Newey-West lags 9.

## First three trades, recomputed by hand
| # | Fund | First segment | Last segment | Segments | Gross excess | Net (engine) |
|---|---|---|---|---|---|---|
| 1 | XLF | night 1999-02-10 | day 1999-02-11 | 4 | 4.8902% | 4.8602% |
| 2 | XLU | night 1999-03-03 | day 1999-03-05 | 6 | 3.3304% | 3.3004% |
| 3 | XLU | night 1999-03-24 | day 1999-04-08 | 22 | 3.5061% | 3.4761% |

Hand check (`batch2_handcheck.py`, raw rows, `statistics.pstdev` over the 20 closes t-19..t):
1. XLF: close on 1999-02-09 was 10.5800, below L = 10.6472 (the day before, 10.7286 was above L = 10.6715). The first close at or above M is 1999-02-11 (11.1001 >= 11.0054). Held night and day of 02-10 and 02-11. Gross 4.8902%, net 4.8602%, the same as the engine. Plain price ratio 4.9157%; the difference is the cash accrual over the nights.
2. XLU: close on 1999-03-02 was 5.3673, below L = 5.4020. Exit at the 1999-03-05 close (5.5481 >= M 5.5329). Gross 3.3304%, net 3.3004%, the same as the engine.
3. XLU: close on 1999-03-23 was 5.3207, below L = 5.3429. Stayed below M until the 1999-04-08 close (5.5178 >= 5.4039). Gross 3.5061%, net 3.4761%, the same as the engine.
All three agree to 1e-15.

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
- H018: band from the 20 adjusted closes t-19..t, current close included (from H017, which H018 defers to). Population sd; L = M - 2.0 x S. On at close < L when off; off at close >= M when on. No state before the 20th close of the test (all nine funds start 1998-12-22, so the first possible signal is 1999-01-21).
- Weights after the close of t: 1 / max(3, n) for each sector that is on, rescaled only if the sum exceeds 1. Timing close: weight of night[s] = weight of day[s] = weight after the close of s-1.
- No missing closes exist in any sector file to 2021, so the missing-value rule never applies. XLI has one zero-volume row, which does not matter because only closes are read.

## Mismatches and their causes
None. The two open-end issues below do not touch H018: no H018 trade is open on 2021-12-31, so the trade-cost ambiguity changes nothing, and the expectancy matches to 1e-16.

## Things that could be read two ways
- CONVENTIONS.md, Trades: "minus one entry and one exit cost" contradicts Costs: "no exit cost is charged for a position still open at the end". The daily returns follow the Costs rule in both builds. For trade returns, the lab's `qlab/backtest/engine.py::episodes()` always subtracts `2.0 * costs.side_cost(sym)`, while I skipped the exit cost on open trades.
- CONVENTIONS.md, Exposure: "each night and each day as one segment" does not say whether the missing night of the first session counts. The lab divides by 2n, and 2n-1 is equally defensible. The two differ in the 5th decimal.
- H018 card, Weights: "the programmer scales them down so the sum is at most 1". I rescale only when the sum exceeds 1. It never bound in practice: at most 9 sectors at 1/9 each.
- H018 card, Trades: "compounded excess return of the symbol" is per unit of weight, so a trade's return ignores resizing between 1/3 and 1/n, and its resize costs. The lab reads it the same way. A reader could expect the trade return to include the resize costs.
