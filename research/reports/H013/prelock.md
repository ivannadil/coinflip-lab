# H013: Own SPY into CPI and payrolls releases

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `macro_event_day` {"symbol": "SPY", "reports": "CPI,EMPSIT", "segment": "both", "vix_min_pct": null, "vix_window": 252} (card e1d0a7a75a62, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 652 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.49%/yr, t = 1.39 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.1019 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 0.82%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 1.51%, val 1.41%, 50% of years up, top year 32% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 0.40%/yr over 11.99 years (t = 0.28) | > 0 | yes |
| G7 | Neighbouring settings agree | CPI days only: 0.26%, payrolls days only: 1.23%, night only (close to open): 0.91%, day only (open to close): -0.09% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha 0.57%/yr, t = 0.56, beta [0.096] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.363 with 14 trials in the family (0.147 against all 79 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.171 (Holm p = 0.408) across 6 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.49% a year (before costs 2.17%; costs 0.68% a year), volatility 5.79%, Sharpe ratio 0.26, t-statistic 1.39.
- Average position 9% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 652 trades, 57% winners, average win 0.82%, average loss -0.93%, expectancy 0.066% per trade.
- Worst drawdown 28.6%; longest stretch under water 5468 sessions.
- Average night held: 7.0 bps. Average day held: 2.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 1.49% a year; the average twin made 0.22% and the best 5% made 1.90% or more. It beat 89.8% of 2000 twins (p = 0.1019).
- 95% range for the yearly mean from resampling: -0.75% to 3.64%; for the Sharpe ratio: -0.12 to 0.63.
- Drawdowns to expect in any one year, from resampling: typical 4.3%, bad (1 in 20) 10.9%, very bad (1 in 100) 14.8%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 1.51%, Sharpe 0.25, t 1.21, 511 trades.
- Validation (2016-01-04 to 2021-12-31): mean 1.41%, Sharpe 0.30, t 0.71, 141 trades.
- Post publication (2010-01-04 to 2021-12-31): mean 0.40%, Sharpe 0.08, t 0.28, 278 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| CPI days only | 0.26% | 0.07 | 0.35 | 329 |
| payrolls days only | 1.23% | 0.30 | 1.59 | 323 |
| night only (close to open) | 0.91% | 0.27 | 1.47 | 652 |
| day only (open to close) | -0.09% | -0.02 | -0.11 | 652 |

## Year by year (net, excess)

1993: +0.0% | 1994: -1.1% | 1995: +6.6% | 1996: -1.3% | 1997: +14.6% | 1998: +12.8% | 1999: +9.7% | 2000: -2.6% | 2001: -12.4% | 2002: -0.7% | 2003: -0.7% | 2004: -0.7% | 2005: +0.1% | 2006: +2.3% | 2007: -6.0% | 2008: +8.2% | 2009: +10.4% | 2010: -5.6% | 2011: -10.4% | 2012: -0.6% | 2013: +5.0% | 2014: +5.9% | 2015: +2.4% | 2016: -1.2% | 2017: +4.6% | 2018: -2.8% | 2019: +12.3% | 2020: -7.3% | 2021: +3.3%

Batch check: p = 0.1019, Benjamini-Hochberg q = 0.171, Holm-adjusted p = 0.408 across 6 hypotheses.
