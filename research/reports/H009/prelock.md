# H009: Hold the three strongest sector funds from D-10 to D-5 before month-end

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1998-12-22 to 2021-12-31. **Rules:** `sector_intramonth_momentum` {"top": 3, "lookback": 252, "first": 10, "last": 5, "sectors": null} (card 487302c6321a, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 792 trades, 23.0 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.01%/yr, t = 0.56 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0299 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 0.67%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 1.01%, val 1.02%, 68% of years up, top year 72% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | top 2: 1.31%, 126-day ranking: 0.00%, window D-9 to D-4: -1.20%, top 4: 0.68% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -0.72%/yr, t = -0.43, beta [0.216] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.132 with 11 trials in the family (0.041 against all 46 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.045 (Holm p = 0.155) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.01% a year (before costs 1.36%; costs 0.34% a year), volatility 9.62%, Sharpe ratio 0.11, t-statistic 0.56.
- Average position 27% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 792 trades, 57% winners, average win 1.93%, average loss -2.35%, expectancy 0.073% per trade.
- Worst drawdown 35.2%; longest stretch under water 3713 sessions.
- Average night held: 3.1 bps. Average day held: -1.0 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 1.07% a year; the average twin made -0.24% and the best 5% made 0.89% or more. It beat 97.2% of 500 twins (p = 0.0299).
- 95% range for the yearly mean from resampling: -2.58% to 4.58%; for the Sharpe ratio: -0.26 to 0.48.
- Drawdowns to expect in any one year, from resampling: typical 8.5%, bad (1 in 20) 18.4%, very bad (1 in 100) 23.7%. These set the kill rules if the bot ever runs.
- Development (1998-12-22 to 2015-12-31): mean 1.01%, Sharpe 0.11, t 0.46, 576 trades.
- Validation (2016-01-04 to 2021-12-31): mean 1.02%, Sharpe 0.11, t 0.32, 216 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| top 2 | 1.31% | 0.13 | 0.67 | 528 |
| 126-day ranking | 0.00% | 0.00 | 0.00 | 810 |
| window D-9 to D-4 | -1.20% | -0.13 | -0.65 | 792 |
| top 4 | 0.68% | 0.07 | 0.37 | 1056 |

## Year by year (net, excess)

1998: +0.0% | 1999: +0.0% | 2000: -18.9% | 2001: -11.5% | 2002: -4.0% | 2003: +0.2% | 2004: +1.0% | 2005: +6.7% | 2006: +0.1% | 2007: +15.6% | 2008: -10.3% | 2009: +6.6% | 2010: -5.5% | 2011: +7.3% | 2012: +4.8% | 2013: +6.3% | 2014: +14.7% | 2015: +2.6% | 2016: +8.0% | 2017: +2.2% | 2018: -15.0% | 2019: +9.7% | 2020: +5.0% | 2021: -4.3%

Refreshed 2026-11-22T01:15:42+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0299, Benjamini-Hochberg q = 0.045, Holm-adjusted p = 0.155 across 12 hypotheses.
