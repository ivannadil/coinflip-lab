# H031: Own SPY over the session after the mid-month payday (bought at the payday close, sold at the next close)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G6, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `mid_month_payday` {"symbol": "SPY", "hold_sessions": 1} (card 43c7acf9a6bc, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 347 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.46%/yr, t = 1.80 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0080 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 1.10%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 1.73%, val 0.44%, 66% of years up, top year 27% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | -0.93%/yr over 3.0 years (t = -0.23) | > 0 | **NO** |
| G7 | Neighbouring settings agree | hold two sessions after the payday: 2.16% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.94%/yr, t = 1.12, beta [0.055] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.532 with 13 trials in the family (0.203 against all 164 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.064 (Holm p = 0.064) across 8 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.46% a year (before costs 1.83%; costs 0.36% a year), volatility 4.40%, Sharpe ratio 0.33, t-statistic 1.80.
- Average position 5% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 347 trades, 57% winners, average win 0.82%, average loss -0.79%, expectancy 0.122% per trade.
- Worst drawdown 14.3%; longest stretch under water 2116 sessions.
- Average night held: 1.1 bps. Average day held: 14.1 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 1.47% a year; the average twin made -0.31% and the best 5% made 0.84% or more. It beat 99.4% of 500 twins (p = 0.0080).
- 95% range for the yearly mean from resampling: -0.13% to 2.96%; for the Sharpe ratio: -0.03 to 0.74.
- Drawdowns to expect in any one year, from resampling: typical 2.3%, bad (1 in 20) 7.7%, very bad (1 in 100) 12.9%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 1.73%, Sharpe 0.42, t 2.00, 275 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.44%, Sharpe 0.08, t 0.21, 72 trades.
- Post publication (2019-01-02 to 2021-12-31): mean -0.93%, Sharpe -0.13, t -0.23, 36 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| hold two sessions after the payday | 2.16% | 0.38 | 2.24 | 347 |

## Year by year (net, excess)

1993: -2.1% | 1994: +0.5% | 1995: -1.3% | 1996: +3.2% | 1997: +7.8% | 1998: +6.8% | 1999: +3.8% | 2000: +3.9% | 2001: -8.2% | 2002: -1.8% | 2003: +6.5% | 2004: +2.2% | 2005: +0.4% | 2006: +0.0% | 2007: -1.5% | 2008: +11.4% | 2009: -1.7% | 2010: -1.7% | 2011: -7.2% | 2012: +3.9% | 2013: +3.2% | 2014: +3.2% | 2015: +9.3% | 2016: +2.7% | 2017: +1.8% | 2018: +1.0% | 2019: +2.8% | 2020: -5.0% | 2021: -1.2%

Batch check: p = 0.0080, Benjamini-Hochberg q = 0.064, Holm-adjusted p = 0.064 across 8 hypotheses.
