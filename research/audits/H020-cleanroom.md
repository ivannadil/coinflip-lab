# H020 clean-room replication (high-volume down-day reversal)

Auditor: independent clean room, 2026-11-28. Built from `research/hypotheses/H020-*.md`, `research/CONVENTIONS.md` and `data/` only, before any file under `qlab/` or `research/reports/` was opened. Code: `research/audits/batch2_cleanroom.py` (engine and strategy), `research/audits/batch2_handcheck.py` (hand check from raw CSV rows with plain floats, no pandas). Saved numbers: `research/audits/batch2_cleanroom_results.json` (written 22:52 local, before the prelock was read) and `research/audits/batch2_cleanroom_sensitivity.json`.

Baseline parameters: `{"symbol": "SPY", "window": 20, "ratio": 1.5, "hold": "day"}`.

## Verdict
**MATCH.** Every headline number agrees with `research/reports/H020/prelock.json` to floating-point precision (differences of 1e-15 or smaller), well inside the tolerances: mean within 10% relative or 0.10 pt, trades within 2%, t within 0.15. The replication gives no reason to doubt the REJECTED verdict on these numbers. G2 fails on t = 0.26 against the hurdle of 3.0, which this audit confirms independently.

## Comparison
| Quantity | Clean room | Lab prelock | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| First date | 1993-01-29 | 1993-01-29 | 0 | exact | match |
| Last date | 2021-12-31 | 2021-12-31 | 0 | exact | match |
| Sessions | 7285 | 7285 | 0 | exact | match |
| Trades | 632 | 632 | 0 | within 2% | match |
| Net mean excess / yr | 0.2566% | 0.2566% | 0.00e+00 | 10% rel. or 0.10 pt | match |
| Gross mean excess / yr | 0.9126% | 0.9126% | 0.00e+00 | 10% rel. or 0.10 pt | match |
| Cost / yr | 0.6559% | 0.6559% | 0.00e+00 | (not set; 1e-6 used) | match |
| Volatility / yr | 6.7446% | 6.7446% | 0.00e+00 | (not set; 1e-6 used) | match |
| Sharpe | 0.038043 | 0.038043 | 0.00e+00 | (not set; 1e-6 used) | match |
| Newey-West t | 0.255091 | 0.255091 | 0.00e+00 | 0.15 | match |
| Winning trades (net > 0) | 53.6392% | 53.6392% | 0.00e+00 | (not set; 1e-6 used) | match |
| Mean trade return (net) | 0.0117% | 0.0117% | -3.52e-19 | (not set; 1e-6 used) | match |
| Average position | 4.3377% | 4.3377% | 0.00e+00 | (not set; 1e-6 used) | match |

Other clean-room numbers: average position over 2n-1 segments 4.3380%; share of sessions with any position 8.6754%; gross Newey-West t 0.9098; share of trades with gross > 0 54.4304%; Newey-West lags 10.

## First three trades, recomputed by hand
| # | Fund | First segment | Last segment | Segments | Gross excess | Net (engine) |
|---|---|---|---|---|---|---|
| 1 | SPY | day 1993-03-10 | day 1993-03-10 | 1 | 0.2056% | 0.1756% |
| 2 | SPY | day 1993-03-15 | day 1993-03-15 | 1 | 0.5548% | 0.5248% |
| 3 | SPY | day 1993-03-23 | day 1993-03-23 | 1 | -0.0696% | -0.0996% |

Hand check (raw rows, `statistics.median` of the 20 earlier volumes):
1. 1993-03-09: down close, volume 169,300 against a median of 105,800 (ratio 1.600 > 1.5). Holds day[1993-03-10]: gross 0.2056%, net 0.1756%.
2. 1993-03-12: volume 643,600 against 80,200 (ratio 8.03). Holds day[1993-03-15]: gross 0.5548%, net 0.5248%.
3. 1993-03-22: volume 183,400 against 68,900 (ratio 2.66). Holds day[1993-03-23]: gross -0.0696%, net -0.0996%.
All three agree with the engine to 1e-15.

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
- H020: down day = adj close[t] < adj close[t-1]. Ratio = V[t] / median(V[t-20..t-1]) on raw share volume, with a full 20-session window inside the test (zero or missing volume counts as missing). Signal when the ratio is strictly above 1.5. Weight of day[s] = signal[s-1]; every night is 0. Back-to-back signals are separate one-day trades, each paying entry and exit. 632 signals in all, none on 2021-12-31, so all 632 trade.

## Mismatches and their causes
None. No H020 trade is open on 2021-12-31.

## Things that could be read two ways
- CONVENTIONS.md, Trades: "minus one entry and one exit cost" contradicts Costs: "no exit cost is charged for a position still open at the end". The daily returns follow the Costs rule in both builds. For trade returns, the lab's `qlab/backtest/engine.py::episodes()` always subtracts `2.0 * costs.side_cost(sym)`, while I skipped the exit cost on open trades.
- CONVENTIONS.md, Exposure: "each night and each day as one segment" does not say whether the missing night of the first session counts. The lab divides by 2n, and 2n-1 is equally defensible. The two differ in the 5th decimal.
- H020 card: the card is fully specified for the baseline. The median window, the zero/missing-volume rule (SPY has no zero-volume rows to 2021) and the strict "unchanged close is not a down day" rule have no other reasonable reading. My 632 signals equal the card's feasibility count.
