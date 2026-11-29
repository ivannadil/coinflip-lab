# H027: Own long Treasuries (TLT) in the session before a scheduled FOMC announcement, out at that session's close

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `pre_fomc_bond` {"symbol": "TLT", "exit": "close"} (card a30af3fa78d1, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 155 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.01%/yr, t = 1.97 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0339 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 0.77%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 1.12%, val 0.75%, 55% of years up, top year 48% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | hold through the night and sell in the opening auction of the announcement session (still hours before the afternoon statement): 1.15%, IEF: 0.38% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.84%/yr, t = 1.73, beta [0.027] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.489 with 24 trials in the family (0.212 against all 149 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.079 (Holm p = 0.170) across 7 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.01% a year (before costs 1.25%; costs 0.24% a year), volatility 2.27%, Sharpe ratio 0.44, t-statistic 1.97.
- Average position 3% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 155 trades, 52% winners, average win 0.66%, average loss -0.45%, expectancy 0.126% per trade.
- Worst drawdown 3.9%; longest stretch under water 2106 sessions.
- Average night held: 12.4 bps. Average day held: 3.2 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 1.00% a year; the average twin made -0.02% and the best 5% made 0.83% or more. It beat 96.8% of 500 twins (p = 0.0339).
- 95% range for the yearly mean from resampling: 0.07% to 2.08%; for the Sharpe ratio: 0.04 to 0.82.
- Drawdowns to expect in any one year, from resampling: typical 1.2%, bad (1 in 20) 3.0%, very bad (1 in 100) 4.0%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 1.12%, Sharpe 0.45, t 1.66, 108 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.75%, Sharpe 0.45, t 1.12, 47 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| hold through the night and sell in the opening auction of the announcement session (still hours before the afternoon statement) | 1.15% | 0.42 | 1.84 | 155 |
| IEF | 0.38% | 0.36 | 1.62 | 155 |

## Year by year (net, excess)

2002: +1.5% | 2003: -1.6% | 2004: +1.7% | 2005: -1.0% | 2006: +0.1% | 2007: -1.3% | 2008: +3.5% | 2009: +1.0% | 2010: +4.2% | 2011: +9.5% | 2012: -2.5% | 2013: +1.4% | 2014: -0.0% | 2015: -1.3% | 2016: +0.2% | 2017: -0.1% | 2018: -0.4% | 2019: +1.9% | 2020: +3.6% | 2021: -0.6%

Batch check: p = 0.0339, Benjamini-Hochberg q = 0.079, Holm-adjusted p = 0.170 across 7 hypotheses.
