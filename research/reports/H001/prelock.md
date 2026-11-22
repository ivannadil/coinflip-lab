# H001: Hold SPY overnight only (close to next open)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G4, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `overnight_hold` {"symbol": "SPY"} (card 72253af8ce6e, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 7284 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.86%/yr, t = 0.49 | mean > 0 and t >= 2.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0113 (held nights vs the days not held) | p <= 0.05 | yes |
| G4 | Survives doubled costs | -6.70%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev 0.14%, val 3.62%, 52% of years up, top year 116% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 2.44%/yr over 9.99 years (t = 0.76) | > 0 | yes |
| G7 | Neighbouring settings agree | QQQ: 5.75%, IWM: 5.26%, DIA: -0.89% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -2.28%/yr, t = -1.44, beta [0.328] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.135 with 5 trials in the family (0.225 against all 5 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.027 (Holm p = 0.090) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.86% a year (before costs 8.42%; costs 7.56% a year), volatility 10.61%, Sharpe ratio 0.08, t-statistic 0.49.
- Average position 50% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 7284 trades, 52% winners, average win 0.40%, average loss -0.43%, expectancy 0.003% per trade.
- Worst drawdown 65.4%; longest stretch under water 5270 sessions.
- Average night held: 3.3 bps. Average day held: n/a bps (before costs).
- Paired test (held nights vs the days not held): nights 3.34 bps vs days 0.45 bps, t = 2.28, p = 0.0113.
- 95% range for the yearly mean from resampling: -2.68% to 4.29%; for the Sharpe ratio: -0.25 to 0.43.
- Drawdowns to expect in any one year, from resampling: typical 8.6%, bad (1 in 20) 20.1%, very bad (1 in 100) 30.6%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.14%, Sharpe 0.01, t 0.08, 5773 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.62%, Sharpe 0.30, t 0.74, 1511 trades.
- Post publication (2012-01-03 to 2021-12-31): mean 2.44%, Sharpe 0.23, t 0.76, 2517 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| QQQ | 5.75% | 0.40 | 2.12 | 5742 |
| IWM | 5.26% | 0.40 | 2.04 | 5434 |
| DIA | -0.89% | -0.08 | -0.46 | 6028 |

## Year by year (net, excess)

1993: +3.1% | 1994: -3.3% | 1995: -5.8% | 1996: +5.4% | 1997: +17.8% | 1998: +13.2% | 1999: +28.7% | 2000: +10.7% | 2001: -22.8% | 2002: -17.7% | 2003: -1.6% | 2004: -2.6% | 2005: +4.2% | 2006: -2.6% | 2007: +2.3% | 2008: -21.2% | 2009: -0.5% | 2010: -0.4% | 2011: -2.7% | 2012: -1.8% | 2013: +5.9% | 2014: +2.9% | 2015: -5.2% | 2016: -10.6% | 2017: +5.8% | 2018: +4.3% | 2019: +4.4% | 2020: +5.8% | 2021: +9.0%

Refreshed 2026-11-22T01:15:40+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0113, Benjamini-Hochberg q = 0.027, Holm-adjusted p = 0.090 across 12 hypotheses.
