# H028: Own SPY in the session before a CPI or payrolls release, out at that session's close (the owner's "day before")

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `pre_release_run_up` {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "close"} (card 91fca18ef54e, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 662 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean -0.15%/yr, t = -0.14 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.5250 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.84%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -0.76%, val 2.17%, 68% of years up, top year nan% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 3.27%/yr over 3.59 years (t = 1.14) | > 0 | yes |
| G7 | Neighbouring settings agree | run-up of five sessions (one trading week): 4.36%, payrolls only: -0.12% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -1.07%/yr, t = -1.03, beta [0.096] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.012 with 27 trials in the family (0.002 against all 152 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.735 (Holm p = 1.000) across 7 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -0.15% a year (before costs 0.54%; costs 0.69% a year), volatility 5.80%, Sharpe ratio -0.03, t-statistic -0.14.
- Average position 9% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 662 trades, 53% winners, average win 0.75%, average loss -0.87%, expectancy -0.007% per trade.
- Worst drawdown 47.6%; longest stretch under water 5343 sessions.
- Average night held: 1.7 bps. Average day held: 0.7 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made -0.15% a year; the average twin made -0.10% and the best 5% made 1.42% or more. It beat 47.6% of 500 twins (p = 0.5250).
- 95% range for the yearly mean from resampling: -2.36% to 2.03%; for the Sharpe ratio: -0.38 to 0.37.
- Drawdowns to expect in any one year, from resampling: typical 4.4%, bad (1 in 20) 12.5%, very bad (1 in 100) 17.7%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean -0.76%, Sharpe -0.13, t -0.60, 518 trades.
- Validation (2016-01-04 to 2021-12-31): mean 2.17%, Sharpe 0.44, t 1.15, 144 trades.
- Post publication (2018-06-01 to 2021-12-31): mean 3.27%, Sharpe 0.56, t 1.14, 85 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| run-up of five sessions (one trading week) | 4.36% | 0.35 | 2.14 | 663 |
| payrolls only | -0.12% | -0.03 | -0.17 | 331 |

## Year by year (net, excess)

1993: +0.0% | 1994: -2.7% | 1995: +2.4% | 1996: -2.3% | 1997: +6.7% | 1998: +1.2% | 1999: +4.0% | 2000: +8.7% | 2001: -13.0% | 2002: -7.2% | 2003: +2.6% | 2004: -5.1% | 2005: +0.5% | 2006: +1.3% | 2007: +3.2% | 2008: -27.9% | 2009: +1.5% | 2010: -4.3% | 2011: +2.6% | 2012: +5.2% | 2013: +1.6% | 2014: +3.3% | 2015: +3.4% | 2016: -1.4% | 2017: -1.2% | 2018: +0.3% | 2019: +2.6% | 2020: +5.8% | 2021: +6.5%

Batch check: p = 0.5250, Benjamini-Hochberg q = 0.735, Holm-adjusted p = 1.000 across 7 hypotheses.
