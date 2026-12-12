# H040: Sell a monthly at-the-money SPY put (modelled from SPY and VIX), but only while SPY is above its ten-month average

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G1, G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-02-19 to 2021-12-31. **Rules:** `trend_guarded_put_write` {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10} (card d134fad36086, code 7d02c9e).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 22 trades, 28.85 years | >= 60 trades and >= 10 years | **NO** |
| G2 | Positive after costs, beyond chance | mean 4.88%/yr, t = 3.31 | mean > 0 and t >= 3.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.2869 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 4.85%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.65%, val 5.73%, 78% of years up, top year 17% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 5.58%/yr over 9.0 years (t = 1.69) | > 0 | yes |
| G7 | Neighbouring settings agree | 8-month average: 4.39%, 12-month average: 4.71%, strike 5% below SPY (modelled): 1.62%, put spread, ATM sold and 10% below bought (modelled): 4.39% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.60%/yr, t = 1.24, beta [0.538] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.936 with 5 trials in the family (0.488 against all 228 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.743 (Holm p = 1.000) across 4 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.88% a year (before costs 4.90%; costs 0.02% a year), volatility 9.44%, Sharpe ratio 0.52, t-statistic 3.31.
- Average position 74% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 22 trades, 64% winners, average win 13.57%, average loss -4.56%, expectancy 6.976% per trade.
- Worst drawdown 30.7%; longest stretch under water 732 sessions.
- Average night held: -0.9 bps. Average day held: 3.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 4.88% a year; the average twin made 4.45% and the best 5% made 6.10% or more. It beat 71.4% of 2000 twins (p = 0.2869).
- 95% range for the yearly mean from resampling: 1.87% to 7.65%; for the Sharpe ratio: 0.17 to 0.91.
- Drawdowns to expect in any one year, from resampling: typical 6.3%, bad (1 in 20) 16.7%, very bad (1 in 100) 28.8%. These set the kill rules if the bot ever runs.
- Development (1993-02-19 to 2015-12-31): mean 4.65%, Sharpe 0.55, t 3.31, 19 trades.
- Validation (2016-01-04 to 2021-12-31): mean 5.73%, Sharpe 0.46, t 1.26, 4 trades.
- Post publication (2013-01-02 to 2021-12-31): mean 5.58%, Sharpe 0.50, t 1.69, 6 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| 8-month average | 4.39% | 0.45 | 2.91 | 24 |
| 12-month average | 4.71% | 0.49 | 3.08 | 16 |
| strike 5% below SPY (modelled) | 1.62% | 0.26 | 1.70 | 22 |
| put spread, ATM sold and 10% below bought (modelled) | 4.39% | 0.63 | 3.88 | 22 |

## Year by year (net, excess)

1993: +0.2% | 1994: +0.3% | 1995: +12.8% | 1996: +8.7% | 1997: +17.4% | 1998: +7.0% | 1999: +10.7% | 2000: +1.0% | 2001: +0.0% | 2002: -1.3% | 2003: +14.7% | 2004: +3.4% | 2005: -0.7% | 2006: +7.1% | 2007: -2.2% | 2008: +0.0% | 2009: +13.4% | 2010: +4.5% | 2011: -10.8% | 2012: +3.2% | 2013: +11.0% | 2014: +6.1% | 2015: -1.5% | 2016: +3.4% | 2017: +12.0% | 2018: +2.9% | 2019: +10.5% | 2020: -17.6% | 2021: +23.8%

Batch check: p = 0.2869, Benjamini-Hochberg q = 0.743, Holm-adjusted p = 1.000 across 4 hypotheses.
