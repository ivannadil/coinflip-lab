# H021: Own SPY from the close before monthly option expiration to the opening auction of expiration day

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `expiration_morning_drift` {"symbol": "SPY", "months": "all"} (card 7e7a320c63ef, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 347 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.72%/yr, t = 1.59 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0060 (same timing, the choice made by coin flip) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 0.36%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 0.78%, val 0.49%, 59% of years up, top year 47% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | non-quarterly months only (no SPY ex-dividend night, no triple-witching day): 0.13%, QQQ: 0.30% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha 0.60%/yr, t = 1.34, beta [0.013] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.000 with 15 trials in the family (0.140 against all 133 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.021 (Holm p = 0.036) across 7 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.72% a year (before costs 1.08%; costs 0.36% a year), volatility 2.46%, Sharpe ratio 0.29, t-statistic 1.59.
- Average position 2% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 347 trades, 57% winners, average win 0.44%, average loss -0.45%, expectancy 0.060% per trade.
- Worst drawdown 13.7%; longest stretch under water 2221 sessions.
- Average night held: 9.0 bps. Average day held: n/a bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 0.72% a year; the average twin made -0.28% and the best 5% made 0.23% or more. It beat 99.6% of 500 twins (p = 0.0060).
- 95% range for the yearly mean from resampling: -0.15% to 1.59%; for the Sharpe ratio: -0.07 to 0.63.
- Drawdowns to expect in any one year, from resampling: typical 1.3%, bad (1 in 20) 4.3%, very bad (1 in 100) 6.1%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.78%, Sharpe 0.31, t 1.47, 275 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.49%, Sharpe 0.24, t 0.60, 72 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| non-quarterly months only (no SPY ex-dividend night, no triple-witching day) | 0.13% | 0.07 | 0.39 | 231 |
| QQQ | 0.30% | 0.09 | 0.42 | 274 |

## Year by year (net, excess)

1993: +0.2% | 1994: -1.6% | 1995: -0.7% | 1996: +1.6% | 1997: -0.7% | 1998: +3.0% | 1999: +1.0% | 2000: -2.2% | 2001: -7.7% | 2002: -2.2% | 2003: +1.5% | 2004: +0.9% | 2005: +2.6% | 2006: +1.0% | 2007: +5.5% | 2008: +10.1% | 2009: +2.8% | 2010: -2.7% | 2011: +4.3% | 2012: -0.0% | 2013: +1.3% | 2014: +3.9% | 2015: -3.2% | 2016: -3.0% | 2017: +0.2% | 2018: -0.4% | 2019: +2.4% | 2020: +4.4% | 2021: -0.7%

Batch check: p = 0.0060, Benjamini-Hochberg q = 0.021, Holm-adjusted p = 0.036 across 7 hypotheses.
