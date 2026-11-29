# H036: Each month, hold the three sector funds with the highest walk-forward combination forecast built from all nine sectors' last-month returns

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1998-12-22 to 2021-12-31. **Rules:** `sector_combination_forecast` {"sectors": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "top": 3, "training": "expanding", "first_refit_year": 2003} (card 0539bb630b53, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 205 trades, 23.0 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 7.98%/yr, t = 2.24 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.6287 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 7.89%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 6.81%, val 11.31%, 78% of years up, top year 20% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 8.97%/yr over 7.0 years (t = 1.27) | > 0 | yes |
| G7 | Neighbouring settings agree | top 2: 7.67%, rolling 60-month training window: 9.05% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.79%/yr, t = 0.78, beta [0.769] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.789 with 5 trials in the family (0.234 against all 177 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.719 (Holm p = 1.000) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 7.98% a year (before costs 8.07%; costs 0.09% a year), volatility 19.15%, Sharpe ratio 0.42, t-statistic 2.24.
- Average position 78% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 205 trades, 65% winners, average win 6.18%, average loss -4.99%, expectancy 2.312% per trade.
- Worst drawdown 55.5%; longest stretch under water 1174 sessions.
- Average night held: 4.1 bps. Average day held: -0.0 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 7.92% a year; the average twin made 8.26% and the best 5% made 9.90% or more. It beat 37.2% of 500 twins (p = 0.6287).
- 95% range for the yearly mean from resampling: 0.89% to 14.97%; for the Sharpe ratio: 0.04 to 0.83.
- Drawdowns to expect in any one year, from resampling: typical 14.3%, bad (1 in 20) 34.3%, very bad (1 in 100) 43.6%. These set the kill rules if the bot ever runs.
- Development (1998-12-22 to 2015-12-31): mean 6.81%, Sharpe 0.36, t 1.72, 113 trades.
- Validation (2016-01-04 to 2021-12-31): mean 11.31%, Sharpe 0.55, t 1.47, 95 trades.
- Post publication (2015-01-02 to 2021-12-31): mean 8.97%, Sharpe 0.45, t 1.27, 107 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| top 2 | 7.67% | 0.39 | 2.03 | 144 |
| rolling 60-month training window | 9.05% | 0.50 | 2.74 | 184 |

## Year by year (net, excess)

1998: +0.0% | 1999: +0.0% | 2000: +0.0% | 2001: +0.0% | 2002: +0.0% | 2003: +0.0% | 2004: +18.3% | 2005: +20.4% | 2006: +12.4% | 2007: +13.4% | 2008: -40.9% | 2009: +35.9% | 2010: +20.8% | 2011: -3.1% | 2012: +11.6% | 2013: +24.3% | 2014: +6.7% | 2015: -6.5% | 2016: +16.4% | 2017: +9.9% | 2018: -18.3% | 2019: +17.5% | 2020: +12.1% | 2021: +26.3%

Batch check: p = 0.6287, Benjamini-Hochberg q = 0.719, Holm-adjusted p = 1.000 across 8 hypotheses.
