# H012: Hold gold (GLD) overnight only

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G4, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2004-11-18 to 2021-12-31. **Rules:** `overnight_hold` {"symbol": "GLD"} (card 9293a7e741fa, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 4309 trades, 17.1 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.43%/yr, t = 0.15 | mean > 0 and t >= 2.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0259 (held nights vs the days not held) | p <= 0.05 | yes |
| G4 | Survives doubled costs | -7.13%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -0.97%, val 3.03%, 50% of years up, top year 286% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 6.14%/yr over 3.0 years (t = 0.99) | > 0 | yes |
| G7 | Neighbouring settings agree | n/a | no neighbours declared | n/a |
| G8 | More than a stake in the market | alpha -3.79%/yr, t = -1.91, beta [0.507] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.069 with 11 trials in the family (0.016 against all 53 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.044 (Holm p = 0.155) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.43% a year (before costs 7.99%; costs 7.56% a year), volatility 12.59%, Sharpe ratio 0.03, t-statistic 0.15.
- Average position 50% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 4309 trades, 51% winners, average win 0.56%, average loss -0.57%, expectancy 0.002% per trade.
- Worst drawdown 58.1%; longest stretch under water 2598 sessions.
- Average night held: 3.2 bps. Average day held: n/a bps (before costs).
- Paired test (held nights vs the days not held): nights 3.17 bps vs days 0.11 bps, t = 1.94, p = 0.0259.
- 95% range for the yearly mean from resampling: -5.14% to 6.21%; for the Sharpe ratio: -0.41 to 0.49.
- Drawdowns to expect in any one year, from resampling: typical 12.2%, bad (1 in 20) 23.2%, very bad (1 in 100) 28.0%. These set the kill rules if the bot ever runs.
- Development (2004-11-18 to 2015-12-31): mean -0.97%, Sharpe -0.07, t -0.25, 2798 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.03%, Sharpe 0.29, t 0.74, 1511 trades.
- Post publication (2019-01-02 to 2021-12-31): mean 6.14%, Sharpe 0.54, t 0.99, 757 trades.

## Year by year (net, excess)

2004: -3.8% | 2005: -1.5% | 2006: +11.2% | 2007: +9.7% | 2008: +4.5% | 2009: +12.2% | 2010: +13.6% | 2011: +7.8% | 2012: -9.2% | 2013: -29.8% | 2014: -9.7% | 2015: -15.1% | 2016: +9.6% | 2017: -5.6% | 2018: -5.0% | 2019: +2.6% | 2020: +21.7% | 2021: -5.6%

Refreshed 2026-11-22T01:15:43+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0259, Benjamini-Hochberg q = 0.044, Holm-adjusted p = 0.155 across 12 hypotheses.
