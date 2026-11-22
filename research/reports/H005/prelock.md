# H005: Own SPY from the close before a scheduled FOMC announcement to the close of that day

**Stage:** pre lockbox  |  **Verdict:** PASSED_PRE_LOCKBOX
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `event_day` {"symbol": "SPY", "events": "fomc", "segment": "both", "vix_min_pct": null, "vix_window": 252} (card 49a8c6070fd4, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 223 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 1.84%/yr, t = 3.11 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0005 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 1.61%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 2.29%, val 0.13%, 79% of years up, top year 22% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 0.96%/yr over 9.99 years (t = 1.21) | > 0 | yes |
| G7 | Neighbouring settings agree | night only (close to open): 0.66%, day only (open to close): 0.95%, QQQ: 2.50%, IWM: 2.68% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.56%/yr, t = 2.73, beta [0.029] | alpha t >= 2.0 | yes |
| G9 | Deflated Sharpe Ratio | 0.974 with 6 trials in the family (0.872 against all 28 lab trials) | >= 0.95 | yes |
| G10 | Batch false-discovery control | q = 0.003 (Holm p = 0.006) across 12 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 1.84% a year (before costs 2.07%; costs 0.23% a year), volatility 3.21%, Sharpe ratio 0.57, t-statistic 3.11.
- Average position 3% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 223 trades, 56% winners, average win 0.95%, average loss -0.67%, expectancy 0.239% per trade.
- Worst drawdown 7.6%; longest stretch under water 1066 sessions.
- Average night held: 11.5 bps. Average day held: 15.4 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 1.84% a year; the average twin made 0.07% and the best 5% made 1.07% or more. It beat 100.0% of 2000 twins (p = 0.0005).
- 95% range for the yearly mean from resampling: 0.70% to 3.05%; for the Sharpe ratio: 0.23 to 0.91.
- Drawdowns to expect in any one year, from resampling: typical 1.4%, bad (1 in 20) 4.4%, very bad (1 in 100) 6.2%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 2.29%, Sharpe 0.68, t 3.27, 176 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.13%, Sharpe 0.06, t 0.14, 47 trades.
- Post publication (2012-01-03 to 2021-12-31): mean 0.96%, Sharpe 0.38, t 1.21, 79 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| night only (close to open) | 0.66% | 0.38 | 2.05 | 223 |
| day only (open to close) | 0.95% | 0.34 | 1.85 | 223 |
| QQQ | 2.50% | 0.52 | 2.50 | 182 |
| IWM | 2.68% | 0.57 | 2.67 | 172 |

## Year by year (net, excess)

1993: +0.0% | 1994: -1.0% | 1995: +4.1% | 1996: +2.0% | 1997: -1.8% | 1998: +3.8% | 1999: +4.5% | 2000: +0.1% | 2001: -2.3% | 2002: +0.8% | 2003: +4.0% | 2004: +1.7% | 2005: -0.7% | 2006: +0.7% | 2007: +4.5% | 2008: +11.8% | 2009: +9.3% | 2010: +1.2% | 2011: +1.3% | 2012: +4.9% | 2013: +0.2% | 2014: +1.2% | 2015: +2.5% | 2016: -1.1% | 2017: +0.6% | 2018: -3.5% | 2019: +0.0% | 2020: +4.7% | 2021: +0.1%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.0005, Benjamini-Hochberg q = 0.003, Holm-adjusted p = 0.006 across 12 hypotheses.
