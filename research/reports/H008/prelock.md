# H008: Buy SPY after a sharp three-day fall and hold three sessions

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `dip_buy` {"symbol": "SPY", "lookback": 3, "z": 1.5, "hold": 3, "vol_window": 63, "vix_min": null} (card b35f3dbe8dde, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 239 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 2.83%/yr, t = 1.94 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0210 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 2.58%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 3.35%, val 0.83%, 83% of years up, top year 21% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | only when VIX >= 20: 2.83%, z = 2.0: 0.77%, 5-day fall: 3.53%, QQQ: 5.18% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.01%/yr, t = 0.01, beta [0.293] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.580 with 6 trials in the family (0.241 against all 41 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.042 (Holm p = 0.147) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 2.83% a year (before costs 3.07%; costs 0.25% a year), volatility 10.12%, Sharpe ratio 0.28, t-statistic 1.94.
- Average position 11% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 239 trades, 60% winners, average win 1.74%, average loss -1.85%, expectancy 0.315% per trade.
- Worst drawdown 27.5%; longest stretch under water 1126 sessions.
- Average night held: 9.0 bps. Average day held: 2.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 2.82% a year; the average twin made 0.73% and the best 5% made 2.39% or more. It beat 98.0% of 2000 twins (p = 0.0210).
- 95% range for the yearly mean from resampling: -0.02% to 5.54%; for the Sharpe ratio: -0.00 to 0.60.
- Drawdowns to expect in any one year, from resampling: typical 6.1%, bad (1 in 20) 18.3%, very bad (1 in 100) 24.3%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 3.35%, Sharpe 0.35, t 2.08, 196 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.83%, Sharpe 0.07, t 0.22, 43 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| only when VIX >= 20 | 2.83% | 0.29 | 2.02 | 152 |
| z = 2.0 | 0.77% | 0.09 | 0.64 | 109 |
| 5-day fall | 3.53% | 0.36 | 2.29 | 172 |
| QQQ | 5.18% | 0.36 | 2.18 | 194 |

## Year by year (net, excess)

1993: +5.1% | 1994: +1.0% | 1995: +4.6% | 1996: +15.4% | 1997: +2.6% | 1998: +1.9% | 1999: +7.2% | 2000: +0.1% | 2001: +5.8% | 2002: +2.8% | 2003: -1.8% | 2004: +0.9% | 2005: +2.7% | 2006: +0.9% | 2007: -6.2% | 2008: +6.2% | 2009: +0.3% | 2010: +4.7% | 2011: -0.1% | 2012: +4.2% | 2013: +3.2% | 2014: +5.8% | 2015: +1.4% | 2016: +2.8% | 2017: +4.1% | 2018: -8.0% | 2019: +2.5% | 2020: -12.4% | 2021: +13.9%

Refreshed 2026-11-22T01:15:42+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0210, Benjamini-Hochberg q = 0.042, Holm-adjusted p = 0.147 across 12 hypotheses.
