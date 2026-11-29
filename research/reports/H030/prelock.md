# H030: After a large fall in SPY's day session, own EFA from that close to the next open (Europe trades in between)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2001-08-27 to 2021-12-31. **Rules:** `foreign_night_after_us_fall` {"foreign": "EFA", "us": "SPY", "z_entry": -1.0, "lookback": 60} (card 16b6c4f54e86, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 698 trades, 20.32 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 2.87%/yr, t = 1.87 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0180 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 1.84%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 3.37%, val 1.66%, 70% of years up, top year 39% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 1.40%/yr over 9.0 years (t = 0.71) | > 0 | yes |
| G7 | Neighbouring settings agree | EEM instead of EFA: 5.49%, only falls of at least two standard deviations: 1.12% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 2.26%/yr, t = 1.53, beta [0.156, -0.047] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.823 with 3 trials in the family (0.182 against all 162 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.072 (Holm p = 0.126) across 8 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 2.87% a year (before costs 3.90%; costs 1.03% a year), volatility 7.25%, Sharpe ratio 0.40, t-statistic 1.87.
- Average position 7% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 698 trades, 57% winners, average win 0.76%, average loss -0.81%, expectancy 0.083% per trade.
- Worst drawdown 23.3%; longest stretch under water 1827 sessions.
- Average night held: 11.3 bps. Average day held: n/a bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 2.87% a year; the average twin made 2.00% and the best 5% made 2.62% or more. It beat 98.4% of 500 twins (p = 0.0180).
- 95% range for the yearly mean from resampling: -0.01% to 5.81%; for the Sharpe ratio: -0.00 to 0.81.
- Drawdowns to expect in any one year, from resampling: typical 4.6%, bad (1 in 20) 13.0%, very bad (1 in 100) 16.9%. These set the kill rules if the bot ever runs.
- Development (2001-08-27 to 2015-12-31): mean 3.37%, Sharpe 0.46, t 1.77, 516 trades.
- Validation (2016-01-04 to 2021-12-31): mean 1.66%, Sharpe 0.24, t 0.65, 182 trades.
- Post publication (2013-01-02 to 2021-12-31): mean 1.40%, Sharpe 0.22, t 0.71, 283 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| EEM instead of EFA | 5.49% | 0.62 | 2.96 | 634 |
| only falls of at least two standard deviations | 1.12% | 0.25 | 1.27 | 212 |

## Year by year (net, excess)

2001: +0.0% | 2002: -14.2% | 2003: +0.9% | 2004: +2.9% | 2005: +1.9% | 2006: +0.0% | 2007: +0.4% | 2008: -0.8% | 2009: +18.0% | 2010: +23.0% | 2011: +8.0% | 2012: +7.7% | 2013: -4.0% | 2014: +0.7% | 2015: +5.8% | 2016: -0.9% | 2017: +2.1% | 2018: +1.2% | 2019: -0.5% | 2020: +7.4% | 2021: -0.5%

Batch check: p = 0.0180, Benjamini-Hochberg q = 0.072, Holm-adjusted p = 0.126 across 8 hypotheses.
