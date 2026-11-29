# H035: Each month, split capital between SPY and IEF by an equal-weight vote of two cross-asset signals (credit and the T-bill rate)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `cross_asset_vote` {"stock": "SPY", "bond": "IEF", "credit": "LQD", "bill_months": 12, "alternative": "bond"} (card 3a4a3d2347d4, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 61 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 8.58%/yr, t = 3.31 | mean > 0 and t >= 3.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.0938 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 8.49%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 7.71%, val 10.52%, 85% of years up, top year 17% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 12.71%/yr over 3.76 years (t = 1.75) | > 0 | yes |
| G7 | Neighbouring settings agree | cash instead of IEF for the unfavourable share: 7.29% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.37%/yr, t = 0.23, beta [0.624, 0.329] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.987 with 2 trials in the family (0.534 against all 174 lab trials) | >= 0.95 | yes |
| G10 | Batch false-discovery control | q = 0.196 (Holm p = 0.563) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 8.58% a year (before costs 8.67%; costs 0.09% a year), volatility 13.46%, Sharpe ratio 0.64, t-statistic 3.31.
- Average position 99% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 61 trades, 75% winners, average win 6.56%, average loss -3.54%, expectancy 4.081% per trade.
- Worst drawdown 37.3%; longest stretch under water 602 sessions.
- Average night held: 1.4 bps. Average day held: 2.1 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 8.52% a year; the average twin made 7.12% and the best 5% made 8.83% or more. It beat 90.8% of 500 twins (p = 0.0938).
- 95% range for the yearly mean from resampling: 3.06% to 13.84%; for the Sharpe ratio: 0.21 to 1.14.
- Drawdowns to expect in any one year, from resampling: typical 8.5%, bad (1 in 20) 23.6%, very bad (1 in 100) 34.8%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 7.71%, Sharpe 0.58, t 2.50, 45 trades.
- Validation (2016-01-04 to 2021-12-31): mean 10.52%, Sharpe 0.75, t 2.17, 17 trades.
- Post publication (2018-04-02 to 2021-12-31): mean 12.71%, Sharpe 0.74, t 1.75, 11 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| cash instead of IEF for the unfavourable share | 7.29% | 0.54 | 2.86 | 31 |

## Year by year (net, excess)

2002: -4.6% | 2003: +14.7% | 2004: +4.1% | 2005: +3.2% | 2006: +5.1% | 2007: +0.5% | 2008: -18.7% | 2009: +27.2% | 2010: +18.2% | 2011: -0.2% | 2012: +10.2% | 2013: +14.8% | 2014: +13.5% | 2015: +15.3% | 2016: +6.9% | 2017: +7.6% | 2018: +4.8% | 2019: +21.5% | 2020: +7.0% | 2021: +13.0%

Batch check: p = 0.0938, Benjamini-Hochberg q = 0.196, Holm-adjusted p = 0.563 across 8 hypotheses.
