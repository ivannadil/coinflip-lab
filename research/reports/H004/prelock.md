# H004: Lean against month-end rebalancing by balanced funds (SPY vs IEF)

**Stage:** pre lockbox  |  **Verdict:** PASSED_PRE_LOCKBOX
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `rebalance_flow` {"stock": "SPY", "bond": "IEF", "window": 5, "threshold": 0.0, "lag": 0, "target": 0.6, "skip_last": 0} (card 3bae1cb2af3f, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 313 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 6.51%/yr, t = 3.83 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0020 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 6.03%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 7.42%, val 4.47%, 80% of years up, top year 32% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | signal one close earlier (strict): 5.55%, act only beyond 2 points of drift: 3.66%, TLT as the bond: 8.46%, skip the very last session: 5.09% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 4.16%/yr, t = 2.72, beta [0.161, 0.15] | alpha t >= 2.0 | yes |
| G9 | Deflated Sharpe Ratio | 0.995 with 6 trials in the family (0.970 against all 22 lab trials) | >= 0.95 | yes |
| G10 | Batch false-discovery control | q = 0.008 (Holm p = 0.020) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 6.51% a year (before costs 6.99%; costs 0.48% a year), volatility 7.72%, Sharpe ratio 0.84, t-statistic 3.83.
- Average position 24% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 313 trades, 66% winners, average win 1.09%, average loss -0.93%, expectancy 0.403% per trade.
- Worst drawdown 12.6%; longest stretch under water 334 sessions.
- Average night held: 6.0 bps. Average day held: 5.6 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 6.48% a year; the average twin made 2.68% and the best 5% made 4.34% or more. It beat 100.0% of 500 twins (p = 0.0020).
- 95% range for the yearly mean from resampling: 3.36% to 10.06%; for the Sharpe ratio: 0.44 to 1.23.
- Drawdowns to expect in any one year, from resampling: typical 4.4%, bad (1 in 20) 10.2%, very bad (1 in 100) 13.0%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 7.42%, Sharpe 0.91, t 3.38, 222 trades.
- Validation (2016-01-04 to 2021-12-31): mean 4.47%, Sharpe 0.67, t 1.80, 91 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| signal one close earlier (strict) | 5.55% | 0.72 | 3.37 | 305 |
| act only beyond 2 points of drift | 3.66% | 0.70 | 2.97 | 40 |
| TLT as the bond | 8.46% | 0.97 | 4.43 | 300 |
| skip the very last session | 5.09% | 0.71 | 3.19 | 288 |

## Year by year (net, excess)

2002: -3.2% | 2003: +1.7% | 2004: +9.8% | 2005: +2.6% | 2006: +6.1% | 2007: -0.7% | 2008: +42.4% | 2009: +2.8% | 2010: -2.4% | 2011: +17.0% | 2012: +13.8% | 2013: +2.5% | 2014: +11.0% | 2015: +2.4% | 2016: +3.5% | 2017: +4.0% | 2018: +12.5% | 2019: +3.1% | 2020: +3.7% | 2021: -0.3%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0020, Benjamini-Hochberg q = 0.008, Holm-adjusted p = 0.020 across 12 hypotheses.
