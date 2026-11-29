# H022: Hold each of five asset-class funds only while it is above its ten-month average

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2004-11-18 to 2021-12-31. **Rules:** `monthly_trend_basket` {"symbols": ["SPY", "EFA", "EEM", "IEF", "GLD"], "months": 10} (card de240a02e479, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 74 trades, 17.1 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 5.24%/yr, t = 2.81 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.3558 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 5.21%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 5.03%, val 5.63%, 71% of years up, top year 22% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 3.37%/yr over 11.99 years (t = 1.67) | > 0 | yes |
| G7 | Neighbouring settings agree | 12-month average: 5.01%, 8-month average: 6.13%, four funds (without EEM): 5.16% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 2.09%/yr, t = 1.44, beta [0.016, 0.116, 0.072, 0.072, 0.151] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.924 with 4 trials in the family (0.528 against all 74 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.356 (Holm p = 0.519) across 6 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 5.24% a year (before costs 5.27%; costs 0.03% a year), volatility 8.69%, Sharpe ratio 0.60, t-statistic 2.81.
- Average position 67% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 74 trades, 42% winners, average win 21.98%, average loss -4.63%, expectancy 6.516% per trade.
- Worst drawdown 14.5%; longest stretch under water 695 sessions.
- Average night held: 2.5 bps. Average day held: 0.4 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 5.22% a year; the average twin made 5.13% and the best 5% made 8.32% or more. It beat 64.5% of 2000 twins (p = 0.3558).
- 95% range for the yearly mean from resampling: 1.62% to 8.67%; for the Sharpe ratio: 0.19 to 1.01.
- Drawdowns to expect in any one year, from resampling: typical 6.6%, bad (1 in 20) 13.1%, very bad (1 in 100) 16.7%. These set the kill rules if the bot ever runs.
- Development (2004-11-18 to 2015-12-31): mean 5.03%, Sharpe 0.53, t 1.99, 44 trades.
- Validation (2016-01-04 to 2021-12-31): mean 5.63%, Sharpe 0.80, t 2.09, 32 trades.
- Post publication (2010-01-04 to 2021-12-31): mean 3.37%, Sharpe 0.43, t 1.67, 63 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| 12-month average | 5.01% | 0.59 | 2.77 | 68 |
| 8-month average | 6.13% | 0.73 | 3.36 | 79 |
| four funds (without EEM) | 5.16% | 0.70 | 3.19 | 58 |

## Year by year (net, excess)

2004: +0.0% | 2005: +6.4% | 2006: +12.1% | 2007: +12.8% | 2008: -1.1% | 2009: +19.7% | 2010: +4.7% | 2011: +0.9% | 2012: -1.2% | 2013: +7.9% | 2014: -1.8% | 2015: -5.5% | 2016: +0.9% | 2017: +14.9% | 2018: -3.1% | 2019: +3.8% | 2020: +13.8% | 2021: +4.0%

Batch check: p = 0.3558, Benjamini-Hochberg q = 0.356, Holm-adjusted p = 0.519 across 6 hypotheses.
