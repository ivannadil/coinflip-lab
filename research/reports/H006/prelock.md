# H006: FOMC announcement day, only when VIX is above its one-year median

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `event_day` {"symbol": "SPY", "events": "fomc", "segment": "both", "vix_min_pct": 0.5, "vix_window": 252} (card ba9ee6ca13e3, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 102 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.15%/yr, t = 2.29 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0030 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 1.05%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 1.27%, val 0.71%, 73% of years up, top year 27% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | VIX above its 67th percentile: 0.89%, QQQ: 1.20% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.95%/yr, t = 1.96, beta [0.021] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.798 with 9 trials in the family (0.582 against all 31 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.009 (Holm p = 0.027) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.15% a year (before costs 1.26%; costs 0.11% a year), volatility 2.73%, Sharpe ratio 0.42, t-statistic 2.29.
- Average position 1% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 102 trades, 56% winners, average win 1.26%, average loss -0.86%, expectancy 0.327% per trade.
- Worst drawdown 7.1%; longest stretch under water 1409 sessions.
- Average night held: 14.5 bps. Average day held: 21.2 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 1.16% a year; the average twin made 0.02% and the best 5% made 0.68% or more. It beat 99.8% of 2000 twins (p = 0.0030).
- 95% range for the yearly mean from resampling: 0.22% to 2.24%; for the Sharpe ratio: 0.09 to 0.74.
- Drawdowns to expect in any one year, from resampling: typical 0.8%, bad (1 in 20) 3.6%, very bad (1 in 100) 5.4%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 1.27%, Sharpe 0.44, t 2.11, 81 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.71%, Sharpe 0.36, t 0.88, 21 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| VIX above its 67th percentile | 0.89% | 0.34 | 1.85 | 78 |
| QQQ | 1.20% | 0.31 | 1.47 | 77 |

## Year by year (net, excess)

1993: +0.0% | 1994: +1.0% | 1995: +1.8% | 1996: +0.9% | 1997: -1.8% | 1998: +2.2% | 1999: +0.7% | 2000: -0.9% | 2001: -1.8% | 2002: -0.8% | 2003: +1.3% | 2004: +1.3% | 2005: +0.4% | 2006: +1.4% | 2007: +3.9% | 2008: +9.1% | 2009: +5.6% | 2010: -0.3% | 2011: +1.5% | 2012: +0.0% | 2013: +0.2% | 2014: +0.3% | 2015: +2.9% | 2016: -1.4% | 2017: +0.0% | 2018: -3.2% | 2019: +1.8% | 2020: +4.6% | 2021: +2.5%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0030, Benjamini-Hochberg q = 0.009, Holm-adjusted p = 0.027 across 12 hypotheses.
