# H003: Turn of the month in SPY (last session plus first three)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `turn_of_month` {"symbol": "SPY", "pre": 1, "post": 3} (card 5a8ab627d01f, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 348 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 3.18%/yr, t = 2.28 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0850 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 2.82%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 3.12%, val 3.38%, 62% of years up, top year 19% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 3.40%/yr over 12.99 years (t = 1.66) | > 0 | yes |
| G7 | Neighbouring settings agree | IWM: 1.55%, last 2 + first 3: 3.96%, last 1 + first 2: 2.15%, QQQ: 4.68% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.45%/yr, t = 1.09, beta [0.18] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.798 with 6 trials in the family (0.634 against all 16 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.113 (Holm p = 0.340) across 12 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 3.18% a year (before costs 3.54%; costs 0.36% a year), volatility 7.95%, Sharpe ratio 0.40, t-statistic 2.28.
- Average position 19% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 348 trades, 57% winners, average win 1.68%, average loss -1.59%, expectancy 0.261% per trade.
- Worst drawdown 18.8%; longest stretch under water 1531 sessions.
- Average night held: 4.7 bps. Average day held: 2.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 3.16% a year; the average twin made 1.45% and the best 5% made 3.53% or more. It beat 91.5% of 2000 twins (p = 0.0850).
- 95% range for the yearly mean from resampling: 0.50% to 5.79%; for the Sharpe ratio: 0.06 to 0.74.
- Drawdowns to expect in any one year, from resampling: typical 6.1%, bad (1 in 20) 13.4%, very bad (1 in 100) 17.5%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 3.12%, Sharpe 0.39, t 1.95, 276 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.38%, Sharpe 0.46, t 1.21, 73 trades.
- Post publication (2009-01-02 to 2021-12-31): mean 3.40%, Sharpe 0.45, t 1.66, 157 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| IWM | 1.55% | 0.15 | 0.72 | 260 |
| last 2 + first 3 | 3.96% | 0.44 | 2.56 | 348 |
| last 1 + first 2 | 2.15% | 0.31 | 1.81 | 348 |
| QQQ | 4.68% | 0.38 | 1.88 | 274 |

## Year by year (net, excess)

1993: -0.5% | 1994: -2.8% | 1995: +12.8% | 1996: +6.4% | 1997: +18.1% | 1998: -12.1% | 1999: +15.4% | 2000: +7.6% | 2001: +4.1% | 2002: -13.5% | 2003: +15.7% | 2004: +6.7% | 2005: +1.9% | 2006: +1.4% | 2007: -1.4% | 2008: -9.9% | 2009: +1.8% | 2010: +15.3% | 2011: -1.9% | 2012: +8.3% | 2013: +3.9% | 2014: -1.7% | 2015: -2.4% | 2016: -1.5% | 2017: +4.1% | 2018: -2.3% | 2019: +2.4% | 2020: +15.7% | 2021: +1.5%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0850, Benjamini-Hochberg q = 0.113, Holm-adjusted p = 0.340 across 12 hypotheses.
