# H029: Own SPY from the open to the close on sessions when a model risk-control fund must buy because an old volatile day leaves its window

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `risk_control_relevering` {"symbol": "SPY", "target_vol": 0.1, "cap": 1.25, "windows": [20, 40], "lag": 1, "threshold": 0.05} (card b24146a21276, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 274 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 0.04%/yr, t = 0.10 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.0978 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.25%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -0.14%, val 0.71%, 52% of years up, top year 371% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 0.26%/yr over 3.0 years (t = 0.20) | > 0 | yes |
| G7 | Neighbouring settings agree | only predicted purchases of at least 10% of the model fund's capital: -0.20%, volatility measured with a two-session lag: -0.31% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -0.07%/yr, t = -0.17, beta [0.011] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.000 with 10 trials in the family (0.005 against all 159 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.196 (Holm p = 0.563) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.04% a year (before costs 0.32%; costs 0.28% a year), volatility 2.03%, Sharpe ratio 0.02, t-statistic 0.10.
- Average position 2% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 274 trades, 52% winners, average win 0.48%, average loss -0.51%, expectancy 0.004% per trade.
- Worst drawdown 13.0%; longest stretch under water 6114 sessions.
- Average night held: n/a bps. Average day held: 3.4 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 0.04% a year; the average twin made -0.44% and the best 5% made 0.16% or more. It beat 90.4% of 500 twins (p = 0.0978).
- 95% range for the yearly mean from resampling: -0.76% to 0.83%; for the Sharpe ratio: -0.37 to 0.42.
- Drawdowns to expect in any one year, from resampling: typical 1.4%, bad (1 in 20) 4.2%, very bad (1 in 100) 5.4%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean -0.14%, Sharpe -0.07, t -0.33, 203 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.71%, Sharpe 0.30, t 0.67, 71 trades.
- Post publication (2019-01-02 to 2021-12-31): mean 0.26%, Sharpe 0.11, t 0.20, 40 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| only predicted purchases of at least 10% of the model fund's capital | -0.20% | -0.24 | -1.26 | 61 |
| volatility measured with a two-session lag | -0.31% | -0.15 | -0.82 | 274 |

## Year by year (net, excess)

1993: -1.2% | 1994: +1.0% | 1995: +1.1% | 1996: +0.9% | 1997: -0.2% | 1998: +0.8% | 1999: -0.2% | 2000: -2.6% | 2001: +0.0% | 2002: -0.6% | 2003: +1.5% | 2004: -1.1% | 2005: -4.2% | 2006: -4.0% | 2007: -1.2% | 2008: +3.4% | 2009: +1.4% | 2010: +0.6% | 2011: +0.9% | 2012: -0.5% | 2013: -1.2% | 2014: -1.3% | 2015: +3.7% | 2016: +3.9% | 2017: +1.3% | 2018: -1.7% | 2019: -0.7% | 2020: +0.1% | 2021: +1.3%

Batch check: p = 0.0978, Benjamini-Hochberg q = 0.196, Holm-adjusted p = 0.563 across 8 hypotheses.
