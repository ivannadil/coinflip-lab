# H017: Own SPY from a close below its lower Bollinger band until a close back at the middle line

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `band_reversion` {"symbol": "SPY", "length": 20, "k": 2.0, "timing": "close"} (card 06d8972798e8, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 127 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 4.58%/yr, t = 2.33 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0035 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 4.44%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.80%, val 3.70%, 79% of years up, top year 18% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 4.06%/yr over 14.99 years (t = 1.32) | > 0 | yes |
| G7 | Neighbouring settings agree | enter and exit at the next open (strict): 4.48%, lower band at 1.5 standard deviations: 4.96%, QQQ: 4.62% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.30%/yr, t = 0.17, beta [0.446] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.653 with 10 trials in the family (0.357 against all 58 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.010 (Holm p = 0.017) across 6 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.58% a year (before costs 4.71%; costs 0.13% a year), volatility 12.51%, Sharpe ratio 0.37, t-statistic 2.33.
- Average position 19% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 127 trades, 76% winners, average win 2.52%, average loss -3.88%, expectancy 0.960% per trade.
- Worst drawdown 40.1%; longest stretch under water 3214 sessions.
- Average night held: 5.7 bps. Average day held: 4.2 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 4.56% a year; the average twin made 1.65% and the best 5% made 3.53% or more. It beat 99.7% of 2000 twins (p = 0.0035).
- 95% range for the yearly mean from resampling: 0.70% to 8.26%; for the Sharpe ratio: 0.05 to 0.73.
- Drawdowns to expect in any one year, from resampling: typical 7.6%, bad (1 in 20) 23.7%, very bad (1 in 100) 31.5%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 4.80%, Sharpe 0.39, t 2.17, 103 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.70%, Sharpe 0.27, t 0.85, 24 trades.
- Post publication (2007-01-03 to 2021-12-31): mean 4.06%, Sharpe 0.28, t 1.32, 66 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| enter and exit at the next open (strict) | 4.48% | 0.36 | 2.27 | 127 |
| lower band at 1.5 standard deviations | 4.96% | 0.37 | 2.43 | 174 |
| QQQ | 4.62% | 0.26 | 1.52 | 100 |

## Year by year (net, excess)

1993: +6.7% | 1994: -0.3% | 1995: +0.0% | 1996: +13.6% | 1997: +16.6% | 1998: +10.5% | 1999: +9.8% | 2000: +22.4% | 2001: -12.3% | 2002: -14.1% | 2003: +9.4% | 2004: +0.7% | 2005: +1.9% | 2006: +7.7% | 2007: +4.4% | 2008: -13.8% | 2009: +6.2% | 2010: -2.8% | 2011: +7.3% | 2012: +0.7% | 2013: +9.7% | 2014: +6.2% | 2015: +13.8% | 2016: +6.9% | 2017: +6.1% | 2018: +3.8% | 2019: +2.3% | 2020: -10.5% | 2021: +9.4%

Batch check: p = 0.0035, Benjamini-Hochberg q = 0.010, Holm-adjusted p = 0.017 across 6 hypotheses.
