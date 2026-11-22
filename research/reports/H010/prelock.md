# H010: Own SPY during monthly option-expiration week

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `event_day` {"symbol": "SPY", "events": "opex_week", "segment": "both", "vix_min_pct": null, "vix_window": 252} (card 270e4d21bbb5, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 347 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 2.24%/yr, t = 1.42 | mean > 0 and t >= 2.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.3953 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 1.88%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 2.79%, val 0.16%, 62% of years up, top year 45% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 1.86%/yr over 8.0 years (t = 0.70) | > 0 | yes |
| G7 | Neighbouring settings agree | QQQ: 1.96%, DIA: 2.05% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha -0.03%/yr, t = -0.02, beta [0.237] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.680 with 3 trials in the family (0.172 against all 49 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.395 (Holm p = 0.945) across 12 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 2.24% a year (before costs 2.60%; costs 0.36% a year), volatility 9.12%, Sharpe ratio 0.25, t-statistic 1.42.
- Average position 23% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 347 trades, 58% winners, average win 1.59%, average loss -1.78%, expectancy 0.182% per trade.
- Worst drawdown 28.9%; longest stretch under water 2113 sessions.
- Average night held: 2.8 bps. Average day held: 1.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 2.25% a year; the average twin made 1.91% and the best 5% made 4.22% or more. It beat 60.5% of 2000 twins (p = 0.3953).
- 95% range for the yearly mean from resampling: -0.87% to 5.47%; for the Sharpe ratio: -0.09 to 0.62.
- Drawdowns to expect in any one year, from resampling: typical 7.0%, bad (1 in 20) 17.3%, very bad (1 in 100) 23.4%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 2.79%, Sharpe 0.30, t 1.54, 275 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.16%, Sharpe 0.02, t 0.05, 72 trades.
- Post publication (2014-01-02 to 2021-12-31): mean 1.86%, Sharpe 0.24, t 0.70, 96 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| QQQ | 1.96% | 0.15 | 0.77 | 274 |
| DIA | 2.05% | 0.22 | 1.11 | 287 |

## Year by year (net, excess)

1993: +2.1% | 1994: +4.6% | 1995: +3.3% | 1996: +10.4% | 1997: +2.4% | 1998: +28.0% | 1999: -6.1% | 2000: +0.3% | 2001: -15.3% | 2002: -0.6% | 2003: +11.5% | 2004: -0.0% | 2005: -1.3% | 2006: +8.3% | 2007: +2.5% | 2008: -1.3% | 2009: -3.7% | 2010: +1.3% | 2011: -9.5% | 2012: +4.8% | 2013: +6.2% | 2014: +11.8% | 2015: +2.4% | 2016: +5.8% | 2017: +5.0% | 2018: -3.9% | 2019: +9.6% | 2020: -10.2% | 2021: -6.0%

Refreshed 2026-11-22T01:15:42+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.3953, Benjamini-Hochberg q = 0.395, Holm-adjusted p = 0.945 across 12 hypotheses.
