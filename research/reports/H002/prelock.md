# H002: Hold SPY overnight only after a down day

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `conditional_overnight` {"symbol": "SPY", "condition": "down_day", "vix_window": 252} (card 0a5a9209a00d, code afdd7a5).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 3414 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.81%/yr, t = 0.64 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.3598 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -2.74%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev 0.18%, val 3.19%, 59% of years up, top year 72% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | n/a | > 0 | n/a |
| G7 | Neighbouring settings agree | high VIX instead: 1.01%, down day and high VIX: 0.24%, QQQ: 2.01%, IWM: 2.46% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha -0.71%/yr, t = -0.60, beta [0.158] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.162 with 10 trials in the family (0.162 against all 10 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.393 (Holm p = 0.945) across 12 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.81% a year (before costs 4.35%; costs 3.54% a year), volatility 7.41%, Sharpe ratio 0.11, t-statistic 0.64.
- Average position 23% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 3414 trades, 55% winners, average win 0.40%, average loss -0.47%, expectancy 0.007% per trade.
- Worst drawdown 32.9%; longest stretch under water 3513 sessions.
- Average night held: 3.7 bps. Average day held: n/a bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 0.81% a year; the average twin made 0.41% and the best 5% made 1.95% or more. It beat 64.0% of 2000 twins (p = 0.3598).
- 95% range for the yearly mean from resampling: -1.86% to 3.29%; for the Sharpe ratio: -0.25 to 0.45.
- Drawdowns to expect in any one year, from resampling: typical 6.3%, bad (1 in 20) 13.9%, very bad (1 in 100) 18.8%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.18%, Sharpe 0.03, t 0.13, 2735 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.19%, Sharpe 0.39, t 1.10, 679 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| high VIX instead | 1.01% | 0.11 | 0.67 | 3395 |
| down day and high VIX | 0.24% | 0.04 | 0.22 | 1795 |
| QQQ | 2.01% | 0.20 | 0.94 | 2689 |
| IWM | 2.46% | 0.26 | 1.23 | 2617 |

## Year by year (net, excess)

1993: +2.7% | 1994: -1.3% | 1995: -4.2% | 1996: -5.2% | 1997: +2.7% | 1998: +3.2% | 1999: +16.2% | 2000: +8.9% | 2001: -12.7% | 2002: -9.0% | 2003: -0.5% | 2004: +11.2% | 2005: +9.6% | 2006: +4.3% | 2007: +5.6% | 2008: -14.1% | 2009: -10.2% | 2010: +2.1% | 2011: -2.5% | 2012: -5.1% | 2013: +6.1% | 2014: +1.3% | 2015: -4.2% | 2016: -2.8% | 2017: +7.5% | 2018: +2.2% | 2019: +3.8% | 2020: +0.5% | 2021: +6.5%

Refreshed 2026-11-22T01:15:41+00:00: drawdown_1y recomputed. The first version resampled only the first year of history (a bug in bootstrap_max_drawdown, fixed 2026-11-21). No gate uses this number.

Batch check: p = 0.3598, Benjamini-Hochberg q = 0.393, Holm-adjusted p = 0.945 across 12 hypotheses.
