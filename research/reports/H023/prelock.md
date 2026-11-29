# H023: Own SPY in the even weeks of the FOMC cycle

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `fomc_cycle` {"symbol": "SPY", "weeks": [0, 2, 4, 6]} (card 7090e7c8bf65, code d5f7cbe).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 682 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 8.96%/yr, t = 3.88 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0025 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 8.26%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 10.42%, val 3.41%, 86% of years up, top year 12% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 0.84%/yr over 5.0 years (t = 0.16) | > 0 | yes |
| G7 | Neighbouring settings agree | weeks 2, 4 and 6 only (week 0, which holds every announcement day, left out): 6.54%, QQQ: 12.39% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 3.65%/yr, t = 2.12, beta [0.555] | alpha t >= 2.0 | yes |
| G9 | Deflated Sharpe Ratio | 0.945 with 18 trials in the family (0.794 against all 136 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.017 (Holm p = 0.017) across 7 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 8.96% a year (before costs 9.67%; costs 0.71% a year), volatility 13.94%, Sharpe ratio 0.64, t-statistic 3.88.
- Average position 51% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 682 trades, 59% winners, average win 1.88%, average loss -1.79%, expectancy 0.373% per trade.
- Worst drawdown 27.2%; longest stretch under water 990 sessions.
- Average night held: 4.5 bps. Average day held: 2.9 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 8.93% a year; the average twin made 4.24% and the best 5% made 7.20% or more. It beat 99.8% of 2000 twins (p = 0.0025).
- 95% range for the yearly mean from resampling: 4.37% to 13.29%; for the Sharpe ratio: 0.31 to 0.98.
- Drawdowns to expect in any one year, from resampling: typical 9.6%, bad (1 in 20) 20.8%, very bad (1 in 100) 27.0%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 10.42%, Sharpe 0.74, t 3.88, 535 trades.
- Validation (2016-01-04 to 2021-12-31): mean 3.41%, Sharpe 0.26, t 0.75, 148 trades.
- Post publication (2017-01-03 to 2021-12-31): mean 0.84%, Sharpe 0.06, t 0.16, 123 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| weeks 2, 4 and 6 only (week 0, which holds every announcement day, left out) | 6.54% | 0.54 | 3.23 | 584 |
| QQQ | 12.39% | 0.60 | 3.23 | 557 |

## Year by year (net, excess)

1993: +0.0% | 1994: +5.3% | 1995: +5.3% | 1996: +9.6% | 1997: +17.3% | 1998: +30.5% | 1999: +19.3% | 2000: +12.5% | 2001: +6.9% | 2002: -7.4% | 2003: +30.8% | 2004: +1.9% | 2005: +2.8% | 2006: -3.4% | 2007: +2.1% | 2008: +3.7% | 2009: +18.1% | 2010: +27.4% | 2011: +6.1% | 2012: +10.0% | 2013: +12.2% | 2014: +6.7% | 2015: +18.8% | 2016: +17.1% | 2017: +9.0% | 2018: -15.6% | 2019: +14.9% | 2020: -14.4% | 2021: +10.0%

Batch check: p = 0.0025, Benjamini-Hochberg q = 0.017, Holm-adjusted p = 0.017 across 7 hypotheses.
