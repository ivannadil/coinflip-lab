# H013 clean-room replication (CPI and payrolls release days)

Auditor: independent clean room, 2026-11-28. Built from `research/hypotheses/H013-*.md`, `research/CONVENTIONS.md` and `data/` only, before any file under `qlab/` or `research/reports/` was opened. Code: `research/audits/batch2_cleanroom.py` (engine and strategy), `research/audits/batch2_handcheck.py` (hand check from raw CSV rows with plain floats, no pandas). Saved numbers: `research/audits/batch2_cleanroom_results.json` (written 22:52 local, before the prelock was read) and `research/audits/batch2_cleanroom_sensitivity.json`.

Baseline parameters: `{"symbol": "SPY", "reports": "CPI,EMPSIT", "segment": "both", "vix_min_pct": null, "vix_window": 252}`.

## Verdict
**MATCH.** Every headline number agrees with `research/reports/H013/prelock.json` to floating-point precision (differences of 1e-15 or smaller), well inside the tolerances: mean within 10% relative or 0.10 pt, trades within 2%, t within 0.15. The replication gives no reason to doubt the REJECTED verdict on these numbers. G2 fails on t = 1.39 against the hurdle of 3.0, which this audit confirms independently.

## Comparison
| Quantity | Clean room | Lab prelock | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| First date | 1993-01-29 | 1993-01-29 | 0 | exact | match |
| Last date | 2021-12-31 | 2021-12-31 | 0 | exact | match |
| Sessions | 7285 | 7285 | 0 | exact | match |
| Trades | 652 | 652 | 0 | within 2% | match |
| Net mean excess / yr | 1.4920% | 1.4920% | -9.92e-16 | 10% rel. or 0.10 pt | match |
| Gross mean excess / yr | 2.1687% | 2.1687% | 0.00e+00 | 10% rel. or 0.10 pt | match |
| Cost / yr | 0.6766% | 0.6766% | 0.00e+00 | (not set; 1e-6 used) | match |
| Volatility / yr | 5.7921% | 5.7921% | -1.46e-16 | (not set; 1e-6 used) | match |
| Sharpe | 0.257592 | 0.257592 | -1.65e-14 | (not set; 1e-6 used) | match |
| Newey-West t | 1.386845 | 1.386845 | -8.90e-14 | 0.15 | match |
| Winning trades (net > 0) | 56.9018% | 56.9018% | 0.00e+00 | (not set; 1e-6 used) | match |
| Mean trade return (net) | 0.0662% | 0.0662% | -1.08e-19 | (not set; 1e-6 used) | match |
| Average position | 8.9499% | 8.9499% | 0.00e+00 | (not set; 1e-6 used) | match |

Other clean-room numbers: average position over 2n-1 segments 8.9505%; share of sessions with any position 8.9499%; gross Newey-West t 2.0145; share of trades with gross > 0 58.1288%; Newey-West lags 10.

## First three trades, recomputed by hand
| # | Fund | First segment | Last segment | Segments | Gross excess | Net (engine) |
|---|---|---|---|---|---|---|
| 1 | SPY | night 1994-02-04 | day 1994-02-04 | 2 | -2.2842% | -2.3142% |
| 2 | SPY | night 1994-02-17 | day 1994-02-17 | 2 | -0.6019% | -0.6319% |
| 3 | SPY | night 1994-03-04 | day 1994-03-04 | 2 | 0.2588% | 0.2288% |

Hand check (raw rows):
1. EMPSIT 1994-02-04: buy at the 02-03 close (adj 26.972651), sell at the 02-04 close (26.358833). Night accrual 3.14% x 1/360 = 0.8722 bp. Gross -2.2842%, net -2.3142%.
2. CPI 1994-02-17: 26.621901 to 26.464058, rf 3.27%. Gross -0.6019%, net -0.6319%.
3. EMPSIT 1994-03-04: 26.130838 to 26.200994, rf 3.48%. Gross 0.2588%, net 0.2288%.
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
- H013: rows with report CPI or EMPSIT and `scheduled` not equal to "0" (empty kept). 662 rows to 2021, no date shared by both reports. Weight of night[t] = day[t] = 1 on each release session t. Release dates that are not sessions are dropped (see the ambiguity below). No two release days are consecutive sessions, so 652 trades of two segments each.

## Mismatches and their causes
None. No H013 trade is open on 2021-12-31. The card's own trade count (662) differs from both builds (652). That is a card error or ambiguity, explained below, not a mismatch between builds.

## Things that could be read two ways
- CONVENTIONS.md, Trades: "minus one entry and one exit cost" contradicts Costs: "no exit cost is charged for a position still open at the end". The daily returns follow the Costs rule in both builds. For trade returns, the lab's `qlab/backtest/engine.py::episodes()` always subtracts `2.0 * costs.side_cost(sym)`, while I skipped the exit cost on open trades.
- CONVENTIONS.md, Exposure: "each night and each day as one segment" does not say whether the missing night of the first session counts. The lab divides by 2n, and 2n-1 is equally defensible. The two differ in the 5th decimal.
- H013 card, Rules and Expected trades: "662 usable release days ... from February 1994 to December 2021". 662 rows pass the filter, but 10 of them (EMPSIT on 1994-04-01, 1996-04-05, 1999-04-02, 2007-04-06, 2010-04-02, 2012-04-06, 2015-04-03, 2017-04-14, 2020-04-10, 2021-04-02) fall on Good Friday, when the NYSE is closed. The rule "buy at the close of t-1, sell at the close of t" is undefined for them. Both the lab (`panel.sessions.isin(load_macro_dates(...))` in `qlab/strategies/incubator.py`) and I drop them silently, giving 652 trades. The other reading moves each to the next session, where Monday's night segment carries the reaction: 662 trades, net 1.51%/yr, t 1.39. The verdict does not change. The card's 662 is wrong and should say 652, or state the rule.
- H013: rows with an empty `scheduled` value are kept, and only "0" is dropped. That gives 662 rows to 2021, matching the card. The lab's `fillna(1) != 0` is equivalent.
