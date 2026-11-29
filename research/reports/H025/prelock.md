# H025: Own SPY in the session before a CPI or payrolls release and through the night of the number, out at the next open (the owner's "day of")

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `pre_release_run_up` {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "open"} (card 08d227890df6, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 662 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.27%/yr, t = 1.02 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.1896 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 0.58%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 0.72%, val 3.38%, 71% of years up, top year 40% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 5.32%/yr over 3.59 years (t = 1.68) | > 0 | yes |
| G7 | Neighbouring settings agree | run-up of five sessions (one trading week): 5.88%, payrolls only: 0.83% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.03%/yr, t = 0.03, beta [0.129] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.185 with 21 trials in the family (0.053 against all 142 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.332 (Holm p = 0.758) across 7 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.27% a year (before costs 1.96%; costs 0.69% a year), volatility 6.75%, Sharpe ratio 0.19, t-statistic 1.02.
- Average position 14% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 662 trades, 57% winners, average win 0.92%, average loss -1.10%, expectancy 0.055% per trade.
- Worst drawdown 47.2%; longest stretch under water 5358 sessions.
- Average night held: 3.9 bps. Average day held: 0.7 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 1.27% a year; the average twin made 0.36% and the best 5% made 1.93% or more. It beat 81.2% of 500 twins (p = 0.1896).
- 95% range for the yearly mean from resampling: -1.20% to 3.78%; for the Sharpe ratio: -0.17 to 0.59.
- Drawdowns to expect in any one year, from resampling: typical 5.4%, bad (1 in 20) 14.1%, very bad (1 in 100) 18.7%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.72%, Sharpe 0.10, t 0.49, 518 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.38%, Sharpe 0.59, t 1.63, 144 trades.
- Post publication (2018-06-01 to 2021-12-31): mean 5.32%, Sharpe 0.79, t 1.68, 86 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| run-up of five sessions (one trading week) | 5.88% | 0.45 | 2.77 | 564 |
| payrolls only | 0.83% | 0.18 | 0.94 | 331 |

## Year by year (net, excess)

1993: +0.0% | 1994: -4.7% | 1995: +4.2% | 1996: -7.3% | 1997: +12.3% | 1998: +5.8% | 1999: +17.5% | 2000: +17.5% | 2001: -19.1% | 2002: -11.0% | 2003: +3.8% | 2004: -3.6% | 2005: +5.0% | 2006: +5.3% | 2007: +4.5% | 2008: -26.7% | 2009: +5.2% | 2010: -5.5% | 2011: +0.6% | 2012: +6.9% | 2013: +4.5% | 2014: +6.7% | 2015: +1.5% | 2016: -2.6% | 2017: +1.2% | 2018: +1.7% | 2019: +5.3% | 2020: +1.6% | 2021: +13.1%

Batch check: p = 0.1896, Benjamini-Hochberg q = 0.332, Holm-adjusted p = 0.758 across 7 hypotheses.
