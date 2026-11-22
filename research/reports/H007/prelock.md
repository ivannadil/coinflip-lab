# H007: Own long Treasuries (TLT) for the last three sessions of the month

**Stage:** pre lockbox  |  **Verdict:** PASSED_PRE_LOCKBOX
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `month_end_window` {"symbol": "TLT", "window": 3, "skip_last": 0} (card f9aef59a752a, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 234 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 4.42%/yr, t = 4.17 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0005 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 4.06%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.38%, val 4.50%, 90% of years up, top year 14% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 4.36%/yr over 3.0 years (t = 1.64) | > 0 | yes |
| G7 | Neighbouring settings agree | IEF: 2.22%, last 2 sessions: 3.59%, last 5 sessions: 4.72% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 3.61%/yr, t = 3.66, beta [0.129] | alpha t >= 2.0 | yes |
| G9 | Deflated Sharpe Ratio | 0.998 with 4 trials in the family (0.965 against all 35 lab trials) | >= 0.95 | yes |
| G10 | Batch false-discovery control | q = 0.003 (Holm p = 0.006) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.42% a year (before costs 4.78%; costs 0.36% a year), volatility 4.98%, Sharpe ratio 0.89, t-statistic 4.17.
- Average position 14% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 234 trades, 63% winners, average win 1.12%, average loss -0.93%, expectancy 0.365% per trade.
- Worst drawdown 12.5%; longest stretch under water 545 sessions.
- Average night held: 6.0 bps. Average day held: 7.2 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 4.41% a year; the average twin made 0.53% and the best 5% made 2.73% or more. It beat 100.0% of 2000 twins (p = 0.0005).
- 95% range for the yearly mean from resampling: 2.54% to 6.48%; for the Sharpe ratio: 0.51 to 1.29.
- Drawdowns to expect in any one year, from resampling: typical 3.1%, bad (1 in 20) 7.0%, very bad (1 in 100) 9.9%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 4.38%, Sharpe 0.85, t 3.25, 162 trades.
- Validation (2016-01-04 to 2021-12-31): mean 4.50%, Sharpe 0.99, t 2.71, 72 trades.
- Post publication (2019-01-02 to 2021-12-31): mean 4.36%, Sharpe 0.84, t 1.64, 36 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| IEF | 2.22% | 0.93 | 4.24 | 234 |
| last 2 sessions | 3.59% | 0.90 | 4.01 | 234 |
| last 5 sessions | 4.72% | 0.75 | 3.73 | 234 |

## Year by year (net, excess)

2002: +6.1% | 2003: +0.8% | 2004: -0.3% | 2005: +4.6% | 2006: -0.0% | 2007: +6.9% | 2008: +7.2% | 2009: +0.4% | 2010: +12.2% | 2011: +6.1% | 2012: +5.6% | 2013: +1.2% | 2014: +6.2% | 2015: +2.1% | 2016: +5.4% | 2017: +2.5% | 2018: +6.0% | 2019: +7.4% | 2020: +2.2% | 2021: +3.4%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0005, Benjamini-Hochberg q = 0.003, Holm-adjusted p = 0.006 across 12 hypotheses.
