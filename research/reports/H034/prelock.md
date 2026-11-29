# H034: Own SPY on the sessions within seven days of each new moon, cash around full moons

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `lunar_new_moon_window` {"symbol": "SPY", "half_width_days": 7} (card 8f70bbc013fd, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 359 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 6.09%/yr, t = 2.90 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.1904 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 5.72%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 6.06%, val 6.22%, 69% of years up, top year 16% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 8.25%/yr over 12.99 years (t = 2.54) | > 0 | yes |
| G7 | Neighbouring settings agree | EEM (effects reported larger in less developed markets): 7.06%, within two days of each new moon only: 2.78% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.53%/yr, t = 0.97, beta [0.475] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.892 with 6 trials in the family (0.429 against all 172 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.305 (Holm p = 0.762) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 6.09% a year (before costs 6.46%; costs 0.37% a year), volatility 12.91%, Sharpe ratio 0.47, t-statistic 2.90.
- Average position 51% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 359 trades, 64% winners, average win 2.10%, average loss -2.47%, expectancy 0.472% per trade.
- Worst drawdown 40.7%; longest stretch under water 1523 sessions.
- Average night held: 3.7 bps. Average day held: 1.3 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 6.09% a year; the average twin made 4.50% and the best 5% made 7.20% or more. It beat 81.0% of 2000 twins (p = 0.1904).
- 95% range for the yearly mean from resampling: 1.89% to 10.23%; for the Sharpe ratio: 0.14 to 0.79.
- Drawdowns to expect in any one year, from resampling: typical 9.7%, bad (1 in 20) 21.4%, very bad (1 in 100) 27.4%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 6.06%, Sharpe 0.46, t 2.54, 284 trades.
- Validation (2016-01-04 to 2021-12-31): mean 6.22%, Sharpe 0.54, t 1.39, 75 trades.
- Post publication (2009-01-02 to 2021-12-31): mean 8.25%, Sharpe 0.68, t 2.54, 162 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| EEM (effects reported larger in less developed markets) | 7.06% | 0.36 | 1.79 | 232 |
| within two days of each new moon only | 2.78% | 0.38 | 2.03 | 358 |

## Year by year (net, excess)

1993: +1.6% | 1994: -0.4% | 1995: +14.8% | 1996: +15.2% | 1997: +25.9% | 1998: +27.5% | 1999: -1.9% | 2000: -0.5% | 2001: -4.3% | 2002: -14.4% | 2003: +10.6% | 2004: +1.7% | 2005: -5.4% | 2006: +14.2% | 2007: +5.1% | 2008: -21.5% | 2009: +6.5% | 2010: +16.1% | 2011: -0.1% | 2012: +5.5% | 2013: +19.8% | 2014: +14.5% | 2015: +6.4% | 2016: -6.3% | 2017: +11.6% | 2018: +0.3% | 2019: +9.1% | 2020: +2.9% | 2021: +18.6%

Batch check: p = 0.1904, Benjamini-Hochberg q = 0.305, Holm-adjusted p = 0.762 across 8 hypotheses.
