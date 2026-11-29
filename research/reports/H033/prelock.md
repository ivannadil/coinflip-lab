# H033: Own SPY from the opening auction to the close on VIX settlement Wednesdays

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `vix_settlement_day` {"symbol": "SPY", "first_year": 2007, "hold_sessions": 1} (card 79c6d9b9dafc, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 180 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean -0.16%/yr, t = -0.36 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.7186 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.35%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -0.35%, val 0.56%, 47% of years up, top year nan% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 0.56%/yr over 4.0 years (t = 0.49) | > 0 | yes |
| G7 | Neighbouring settings agree | hold through the close of the next session: -0.73% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -0.32%/yr, t = -0.70, beta [0.017] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.000 with 17 trials in the family (0.001 against all 169 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.719 (Holm p = 1.000) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -0.16% a year (before costs 0.03%; costs 0.19% a year), volatility 2.39%, Sharpe ratio -0.07, t-statistic -0.36.
- Average position 1% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 180 trades, 51% winners, average win 0.61%, average loss -0.67%, expectancy -0.026% per trade.
- Worst drawdown 18.8%; longest stretch under water 3684 sessions.
- Average night held: n/a bps. Average day held: 0.4 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made -0.16% a year; the average twin made 0.07% and the best 5% made 0.73% or more. It beat 28.2% of 500 twins (p = 0.7186).
- 95% range for the yearly mean from resampling: -1.07% to 0.71%; for the Sharpe ratio: -0.41 to 0.32.
- Drawdowns to expect in any one year, from resampling: typical 1.3%, bad (1 in 20) 5.2%, very bad (1 in 100) 7.7%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean -0.35%, Sharpe -0.14, t -0.68, 108 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.56%, Sharpe 0.26, t 0.64, 72 trades.
- Post publication (2018-01-02 to 2021-12-31): mean 0.56%, Sharpe 0.24, t 0.49, 48 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| hold through the close of the next session | -0.73% | -0.19 | -0.96 | 180 |

## Year by year (net, excess)

1993: +0.0% | 1994: +0.0% | 1995: +0.0% | 1996: +0.0% | 1997: +0.0% | 1998: +0.0% | 1999: +0.0% | 2000: +0.0% | 2001: +0.0% | 2002: +0.0% | 2003: +0.0% | 2004: +0.0% | 2005: +0.0% | 2006: +0.0% | 2007: +0.3% | 2008: -12.1% | 2009: +6.6% | 2010: -0.1% | 2011: -7.4% | 2012: -0.3% | 2013: -0.6% | 2014: +2.4% | 2015: +4.0% | 2016: +3.3% | 2017: -2.1% | 2018: +0.7% | 2019: -1.9% | 2020: -1.2% | 2021: +4.7%

Batch check: p = 0.7186, Benjamini-Hochberg q = 0.719, Holm-adjusted p = 1.000 across 8 hypotheses.
