# H020: Own SPY from the next open to the next close after a down day on unusually high volume

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `high_volume_down_day` {"symbol": "SPY", "window": 20, "ratio": 1.5, "hold": "day"} (card 4a2109ae2523, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 632 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.26%/yr, t = 0.26 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.2595 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.40%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev 0.61%, val -1.08%, 48% of years up, top year 284% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 0.26%/yr over 28.91 years (t = 0.26) | > 0 | yes |
| G7 | Neighbouring settings agree | volume above 2.0 times its median: 1.05%, 60-session median: 1.84%, hold from the next open to the open after (adds one night): 1.13% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha -0.94%/yr, t = -0.90, beta [0.125] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.041 with 22 trials in the family (0.014 against all 70 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.311 (Holm p = 0.519) across 6 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.26% a year (before costs 0.91%; costs 0.66% a year), volatility 6.74%, Sharpe ratio 0.04, t-statistic 0.26.
- Average position 4% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 632 trades, 54% winners, average win 0.87%, average loss -0.98%, expectancy 0.012% per trade.
- Worst drawdown 25.5%; longest stretch under water 3010 sessions.
- Average night held: n/a bps. Average day held: 4.2 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 0.26% a year; the average twin made -0.29% and the best 5% made 0.98% or more. It beat 74.2% of 500 twins (p = 0.2595).
- 95% range for the yearly mean from resampling: -1.71% to 2.12%; for the Sharpe ratio: -0.24 to 0.32.
- Drawdowns to expect in any one year, from resampling: typical 4.8%, bad (1 in 20) 12.6%, very bad (1 in 100) 17.6%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 0.61%, Sharpe 0.09, t 0.53, 495 trades.
- Validation (2016-01-04 to 2021-12-31): mean -1.08%, Sharpe -0.19, t -0.48, 137 trades.
- Post publication (1993-01-29 to 2021-12-31): mean 0.26%, Sharpe 0.04, t 0.26, 632 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| volume above 2.0 times its median | 1.05% | 0.23 | 1.50 | 245 |
| 60-session median | 1.84% | 0.25 | 1.74 | 721 |
| hold from the next open to the open after (adds one night) | 1.13% | 0.14 | 0.85 | 490 |

## Year by year (net, excess)

1993: -3.3% | 1994: -3.7% | 1995: +5.1% | 1996: +1.1% | 1997: -2.0% | 1998: +1.2% | 1999: -5.2% | 2000: -0.9% | 2001: +2.3% | 2002: +10.4% | 2003: +0.8% | 2004: -1.4% | 2005: +0.2% | 2006: -2.4% | 2007: +1.6% | 2008: +6.1% | 2009: +6.2% | 2010: -1.3% | 2011: -3.5% | 2012: -2.9% | 2013: +4.5% | 2014: -2.3% | 2015: -0.7% | 2016: -0.5% | 2017: +0.2% | 2018: -13.5% | 2019: -0.5% | 2020: +5.6% | 2021: +2.5%

Batch check: p = 0.2595, Benjamini-Hochberg q = 0.311, Holm-adjusted p = 0.519 across 6 hypotheses.
