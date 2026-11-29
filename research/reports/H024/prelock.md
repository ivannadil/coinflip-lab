# H024: After an FOMC announcement day on which long Treasuries rose, own TLT for the next 15 sessions

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `post_fomc_bond_drift` {"symbol": "TLT", "hold_sessions": 15} (card 844a098b2493, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 81 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean -1.26%/yr, t = -0.89 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.9940 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -1.39%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -1.80%, val -0.05%, 45% of years up, top year nan% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | IEF: -0.51%, hold 10 sessions: -0.02% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -2.58%/yr, t = -2.04, beta [0.212] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.041 with 3 trials in the family (0.000 against all 139 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.994 (Holm p = 1.000) across 7 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -1.26% a year (before costs -1.14%; costs 0.13% a year), volatility 6.37%, Sharpe ratio -0.20, t-statistic -0.89.
- Average position 24% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 81 trades, 48% winners, average win 1.98%, average loss -2.43%, expectancy -0.308% per trade.
- Worst drawdown 30.8%; longest stretch under water 3395 sessions.
- Average night held: -1.0 bps. Average day held: -0.9 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made -1.28% a year; the average twin made 0.82% and the best 5% made 2.35% or more. It beat 0.6% of 500 twins (p = 0.9940).
- 95% range for the yearly mean from resampling: -4.01% to 1.41%; for the Sharpe ratio: -0.62 to 0.23.
- Drawdowns to expect in any one year, from resampling: typical 6.3%, bad (1 in 20) 13.6%, very bad (1 in 100) 17.4%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean -1.80%, Sharpe -0.29, t -1.13, 50 trades.
- Validation (2016-01-04 to 2021-12-31): mean -0.05%, Sharpe -0.01, t -0.02, 31 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| IEF | -0.51% | -0.17 | -0.75 | 82 |
| hold 10 sessions | -0.02% | -0.00 | -0.02 | 81 |

## Year by year (net, excess)

2002: -3.6% | 2003: +3.5% | 2004: -5.3% | 2005: +2.8% | 2006: +2.9% | 2007: +0.7% | 2008: -0.8% | 2009: -8.3% | 2010: +5.8% | 2011: -5.2% | 2012: +0.1% | 2013: -9.5% | 2014: -0.4% | 2015: -7.5% | 2016: -2.0% | 2017: +5.4% | 2018: -8.1% | 2019: +8.7% | 2020: +4.5% | 2021: -8.7%

Batch check: p = 0.9940, Benjamini-Hochberg q = 0.994, Holm-adjusted p = 1.000 across 7 hypotheses.
