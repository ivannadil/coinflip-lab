# H011: Own SPY on the session before a market holiday

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `event_day` {"symbol": "SPY", "events": "pre_holiday", "segment": "both", "vix_min_pct": null, "vix_window": 252} (card e8f57a4098b7, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 256 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.41%/yr, t = 0.76 | mean > 0 and t >= 2.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.3148 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 0.14%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 0.30%, val 0.81%, 48% of years up, top year 83% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 0.41%/yr over 28.91 years (t = 0.76) | > 0 | yes |
| G7 | Neighbouring settings agree | IWM: 0.60%, QQQ: 0.73% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.17%/yr, t = 0.32, beta [0.025] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.455 with 3 trials in the family (0.059 against all 52 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.378 (Holm p = 0.945) across 12 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.41% a year (before costs 0.67%; costs 0.27% a year), volatility 2.95%, Sharpe ratio 0.14, t-statistic 0.76.
- Average position 4% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 256 trades, 55% winners, average win 0.66%, average loss -0.70%, expectancy 0.046% per trade.
- Worst drawdown 9.2%; longest stretch under water 2014 sessions.
- Average night held: 6.8 bps. Average day held: 0.8 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 0.41% a year; the average twin made 0.08% and the best 5% made 1.14% or more. It beat 68.5% of 2000 twins (p = 0.3148).
- 95% range for the yearly mean from resampling: -0.65% to 1.50%; for the Sharpe ratio: -0.23 to 0.50.
- Drawdowns to expect in any one year, from resampling: typical 1.9%, bad (1 in 20) 5.2%, very bad (1 in 100) 7.3%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.30%, Sharpe 0.10, t 0.49, 202 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.81%, Sharpe 0.31, t 0.77, 54 trades.
- Post publication (1993-01-29 to 2021-12-31): mean 0.41%, Sharpe 0.14, t 0.76, 256 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| IWM | 0.60% | 0.15 | 0.74 | 196 |
| QQQ | 0.73% | 0.16 | 0.79 | 205 |

## Year by year (net, excess)

1993: -1.8% | 1994: -1.4% | 1995: -0.4% | 1996: -3.0% | 1997: -0.6% | 1998: -0.2% | 1999: +9.4% | 2000: -0.6% | 2001: -2.6% | 2002: -0.8% | 2003: +2.1% | 2004: -0.3% | 2005: +0.8% | 2006: -0.2% | 2007: +0.3% | 2008: +4.0% | 2009: +1.6% | 2010: +0.0% | 2011: -1.4% | 2012: +1.7% | 2013: +0.7% | 2014: +0.4% | 2015: -1.2% | 2016: +0.5% | 2017: -0.8% | 2018: -3.7% | 2019: +4.0% | 2020: +2.4% | 2021: +2.4%

Refreshed 2026-11-22T01:15:42+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.3148, Benjamini-Hochberg q = 0.378, Holm-adjusted p = 0.945 across 12 hypotheses.
