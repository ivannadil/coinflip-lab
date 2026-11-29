# H026: Own the three sector funds closest to their 52-week highs, each month's pick held for six months

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1998-12-22 to 2021-12-31. **Rules:** `sector_52_week_high` {"sectors": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "top": 3, "lookback": 252, "hold_months": 6} (card dc1fdfb91e93, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 86 trades, 23.0 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 7.77%/yr, t = 2.56 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.9321 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 7.73%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 5.45%, val 14.34%, 82% of years up, top year 20% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 13.80%/yr over 11.99 years (t = 3.54) | > 0 | yes |
| G7 | Neighbouring settings agree | top 2: 7.57%, each month's pick held three months: 7.95% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.65%/yr, t = 1.32, beta [0.76] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.786 with 8 trials in the family (0.343 against all 146 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.994 (Holm p = 1.000) across 7 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 7.77% a year (before costs 7.80%; costs 0.03% a year), volatility 16.51%, Sharpe ratio 0.47, t-statistic 2.56.
- Average position 95% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 86 trades, 62% winners, average win 37.19%, average loss -10.97%, expectancy 18.710% per trade.
- Worst drawdown 47.1%; longest stretch under water 1149 sessions.
- Average night held: 3.9 bps. Average day held: -0.7 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 7.82% a year; the average twin made 8.50% and the best 5% made 9.25% or more. It beat 6.8% of 500 twins (p = 0.9321).
- 95% range for the yearly mean from resampling: 2.09% to 13.56%; for the Sharpe ratio: 0.11 to 0.87.
- Drawdowns to expect in any one year, from resampling: typical 12.4%, bad (1 in 20) 28.6%, very bad (1 in 100) 36.2%. These set the kill rules if the bot ever runs.
- Development (1998-12-22 to 2015-12-31): mean 5.45%, Sharpe 0.34, t 1.56, 64 trades.
- Validation (2016-01-04 to 2021-12-31): mean 14.34%, Sharpe 0.82, t 2.34, 27 trades.
- Post publication (2010-01-04 to 2021-12-31): mean 13.80%, Sharpe 0.87, t 3.54, 50 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| top 2 | 7.57% | 0.46 | 2.54 | 97 |
| each month's pick held three months | 7.95% | 0.48 | 2.60 | 151 |

## Year by year (net, excess)

1998: +0.0% | 1999: +0.0% | 2000: +5.3% | 2001: -14.7% | 2002: -15.2% | 2003: +23.3% | 2004: +11.4% | 2005: +4.7% | 2006: +7.5% | 2007: +1.6% | 2008: -31.3% | 2009: +17.9% | 2010: +10.5% | 2011: +8.6% | 2012: +11.0% | 2013: +35.8% | 2014: +11.1% | 2015: +3.8% | 2016: +11.8% | 2017: +18.9% | 2018: -7.6% | 2019: +25.2% | 2020: +14.8% | 2021: +22.0%

Batch check: p = 0.9321, Benjamini-Hochberg q = 0.994, Holm-adjusted p = 1.000 across 7 hypotheses.
