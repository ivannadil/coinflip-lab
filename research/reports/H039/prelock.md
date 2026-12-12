# H039: Hold 7-10 year Treasuries (IEF) while the 10-year minus 3-month yield spread is positive, T-bills otherwise

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G1, G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `treasury_carry_slope` {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0} (card bf0c1d2374d2, code 4427c79).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 7 trades, 19.41 years | >= 60 trades and >= 10 years | **NO** |
| G2 | Positive after costs, beyond chance | mean 3.11%/yr, t = 2.35 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.7431 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 3.10%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.25%, val 0.55%, 70% of years up, top year 27% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 0.84%/yr over 9.0 years (t = 0.54) | > 0 | yes |
| G7 | Neighbouring settings agree | long Treasuries (TLT) instead of IEF: 5.17%, hold only while the spread is above 0.5 points: 2.56%, hold only while the spread is above 1.0 point: 2.70% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha -0.26%/yr, t = -0.66, beta [0.914] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.744 with 8 trials in the family (0.268 against all 234 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.743 (Holm p = 1.000) across 4 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 3.11% a year (before costs 3.12%; costs 0.01% a year), volatility 6.23%, Sharpe ratio 0.50, t-statistic 2.35.
- Average position 91% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 7 trades, 71% winners, average win 14.88%, average loss -2.40%, expectancy 9.943% per trade.
- Worst drawdown 10.8%; longest stretch under water 1024 sessions.
- Average night held: 0.1 bps. Average day held: 1.2 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 3.10% a year; the average twin made 3.36% and the best 5% made 3.94% or more. It beat 25.7% of 2000 twins (p = 0.7431).
- 95% range for the yearly mean from resampling: 0.63% to 5.62%; for the Sharpe ratio: 0.10 to 0.90.
- Drawdowns to expect in any one year, from resampling: typical 5.1%, bad (1 in 20) 10.1%, very bad (1 in 100) 12.6%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 4.25%, Sharpe 0.62, t 2.44, 4 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.55%, Sharpe 0.12, t 0.31, 4 trades.
- Post publication (2013-01-02 to 2021-12-31): mean 0.84%, Sharpe 0.17, t 0.54, 4 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| long Treasuries (TLT) instead of IEF | 5.17% | 0.40 | 1.92 | 7 |
| hold only while the spread is above 0.5 points | 2.56% | 0.42 | 1.98 | 5 |
| hold only while the spread is above 1.0 point | 2.70% | 0.46 | 2.18 | 3 |

## Year by year (net, excess)

2002: +5.9% | 2003: +4.2% | 2004: +2.7% | 2005: -0.6% | 2006: -1.9% | 2007: +5.1% | 2008: +16.3% | 2009: -6.7% | 2010: +9.2% | 2011: +15.6% | 2012: +3.6% | 2013: -6.1% | 2014: +9.0% | 2015: +1.5% | 2016: +0.7% | 2017: +1.6% | 2018: -1.0% | 2019: +3.0% | 2020: +1.8% | 2021: -3.4%

Batch check: p = 0.7431, Benjamini-Hochberg q = 0.743, Holm-adjusted p = 1.000 across 4 hypotheses.
