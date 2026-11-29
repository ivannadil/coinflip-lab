# H019: Own SPY for the next session when a declining-weight sum of its last four daily returns is negative

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `weighted_reversal_index` {"symbol": "SPY", "weights": [4, 3, 2, 1], "lag": 0} (card 282102c67442, code f60060f).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 953 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 7.74%/yr, t = 3.54 | mean > 0 and t >= 2.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0020 (same trades, shifted in time) | p <= 0.05 | yes |
| G4 | Survives doubled costs | 6.75%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 6.99%, val 10.58%, 83% of years up, top year 11% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 10.42%/yr over 5.0 years (t = 2.10) | > 0 | yes |
| G7 | Neighbouring settings agree | signal one close earlier (strict): 7.80%, equal weights on the last four returns: 6.79%, QQQ: 12.40% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.96%/yr, t = 1.25, beta [0.603] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.845 with 18 trials in the family (0.686 against all 66 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.010 (Holm p = 0.012) across 6 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 7.74% a year (before costs 8.72%; costs 0.99% a year), volatility 14.53%, Sharpe ratio 0.53, t-statistic 3.54.
- Average position 41% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 953 trades, 70% winners, average win 1.00%, average loss -1.64%, expectancy 0.220% per trade.
- Worst drawdown 34.7%; longest stretch under water 1580 sessions.
- Average night held: 6.1 bps. Average day held: 2.3 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 7.73% a year; the average twin made 2.91% and the best 5% made 5.64% or more. It beat 99.9% of 2000 twins (p = 0.0020).
- 95% range for the yearly mean from resampling: 3.44% to 11.94%; for the Sharpe ratio: 0.23 to 0.84.
- Drawdowns to expect in any one year, from resampling: typical 10.0%, bad (1 in 20) 23.4%, very bad (1 in 100) 28.0%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 6.99%, Sharpe 0.48, t 2.75, 751 trades.
- Validation (2016-01-04 to 2021-12-31): mean 10.58%, Sharpe 0.75, t 2.41, 203 trades.
- Post publication (2017-01-03 to 2021-12-31): mean 10.42%, Sharpe 0.70, t 2.10, 164 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| signal one close earlier (strict) | 7.80% | 0.54 | 3.43 | 953 |
| equal weights on the last four returns | 6.79% | 0.46 | 3.05 | 802 |
| QQQ | 12.40% | 0.60 | 3.45 | 743 |

## Year by year (net, excess)

1993: +2.2% | 1994: -6.5% | 1995: +9.5% | 1996: -1.1% | 1997: +24.3% | 1998: +3.8% | 1999: +1.5% | 2000: +2.4% | 2001: -9.9% | 2002: -11.4% | 2003: +17.0% | 2004: +9.9% | 2005: +9.3% | 2006: +9.3% | 2007: +7.2% | 2008: +17.7% | 2009: +17.0% | 2010: +17.2% | 2011: +4.9% | 2012: +8.0% | 2013: +14.5% | 2014: +0.3% | 2015: +1.4% | 2016: +11.6% | 2017: +15.7% | 2018: -15.4% | 2019: +16.8% | 2020: +15.3% | 2021: +20.8%

Batch check: p = 0.0020, Benjamini-Hochberg q = 0.010, Holm-adjusted p = 0.012 across 6 hypotheses.
