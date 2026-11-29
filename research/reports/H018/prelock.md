# H018: Own each sector fund from a close below its own lower Bollinger band until a close back at its middle line

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1998-12-22 to 2021-12-31. **Rules:** `sector_band_reversion` {"sectors": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "length": 20, "k": 2.0, "timing": "close", "max_slots": 3} (card f027adeb8f7f, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 892 trades, 23.0 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 5.82%/yr, t = 1.98 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.1138 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 5.45%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.83%, val 8.60%, 78% of years up, top year 23% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 6.17%/yr over 14.99 years (t = 1.68) | > 0 | yes |
| G7 | Neighbouring settings agree | enter and exit at the next open (strict): 6.76%, lower band at 1.5 standard deviations: 6.34%, fixed one-ninth slot per sector: 3.87% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.75%/yr, t = 0.37, beta [0.63] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.505 with 14 trials in the family (0.273 against all 62 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.171 (Holm p = 0.408) across 6 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 5.82% a year (before costs 6.18%; costs 0.36% a year), volatility 15.93%, Sharpe ratio 0.37, t-statistic 1.98.
- Average position 40% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 892 trades, 72% winners, average win 2.86%, average loss -4.66%, expectancy 0.752% per trade.
- Worst drawdown 41.9%; longest stretch under water 3093 sessions.
- Average night held: 3.5 bps. Average day held: 2.1 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 5.80% a year; the average twin made 5.02% and the best 5% made 6.00% or more. It beat 88.8% of 500 twins (p = 0.1138).
- 95% range for the yearly mean from resampling: 0.53% to 11.56%; for the Sharpe ratio: 0.03 to 0.77.
- Drawdowns to expect in any one year, from resampling: typical 11.7%, bad (1 in 20) 30.4%, very bad (1 in 100) 37.6%. These set the kill rules if the bot ever runs.
- Development (1998-12-22 to 2015-12-31): mean 4.83%, Sharpe 0.30, t 1.41, 654 trades.
- Validation (2016-01-04 to 2021-12-31): mean 8.60%, Sharpe 0.54, t 1.50, 239 trades.
- Post publication (2007-01-03 to 2021-12-31): mean 6.17%, Sharpe 0.37, t 1.68, 596 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| enter and exit at the next open (strict) | 6.76% | 0.42 | 2.27 | 892 |
| lower band at 1.5 standard deviations | 6.34% | 0.38 | 2.07 | 1243 |
| fixed one-ninth slot per sector | 3.87% | 0.34 | 1.93 | 892 |

## Year by year (net, excess)

1998: +0.0% | 1999: +15.6% | 2000: +27.5% | 2001: -5.4% | 2002: -13.3% | 2003: +5.0% | 2004: +2.0% | 2005: +5.3% | 2006: +2.0% | 2007: +0.1% | 2008: -17.6% | 2009: +12.7% | 2010: +4.0% | 2011: +5.1% | 2012: +1.4% | 2013: +20.3% | 2014: +0.6% | 2015: +5.8% | 2016: +11.2% | 2017: +10.7% | 2018: -1.0% | 2019: +5.8% | 2020: -0.1% | 2021: +20.3%

Batch check: p = 0.1138, Benjamini-Hochberg q = 0.171, Holm-adjusted p = 0.408 across 6 hypotheses.
