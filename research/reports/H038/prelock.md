# H038: Own SPY, but step aside for a month after a 10% gain or a 5% loss from the price paid

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `profit_loss_exits` {"symbol": "SPY", "take_profit": 0.1, "stop_loss": 0.05, "pause_sessions": 21} (card 145543ad857f, code 7d02c9e).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 83 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 7.39%/yr, t = 3.04 | mean > 0 and t >= 3.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.4503 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 7.31%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 5.19%, val 15.82%, 76% of years up, top year 17% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 8.99%/yr over 16.98 years (t = 2.89) | > 0 | yes |
| G7 | Neighbouring settings agree | twice as wide (take profit 20%, stop 10%): 8.05%, half as wide (take profit 5%, stop 2.5%): 4.93%, one-week pause: 5.37%, one-quarter pause: 4.74% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 2.27%/yr, t = 1.35, beta [0.535] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.880 with 13 trials in the family (0.537 against all 219 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.743 (Holm p = 1.000) across 4 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 7.39% a year (before costs 7.48%; costs 0.09% a year), volatility 13.76%, Sharpe ratio 0.54, t-statistic 3.04.
- Average position 76% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 83 trades, 57% winners, average win 9.47%, average loss -6.40%, expectancy 2.588% per trade.
- Worst drawdown 47.1%; longest stretch under water 1571 sessions.
- Average night held: 4.0 bps. Average day held: -0.1 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 7.38% a year; the average twin made 7.19% and the best 5% made 9.27% or more. It beat 55.0% of 2000 twins (p = 0.4503).
- 95% range for the yearly mean from resampling: 2.57% to 12.16%; for the Sharpe ratio: 0.18 to 0.89.
- Drawdowns to expect in any one year, from resampling: typical 11.1%, bad (1 in 20) 22.7%, very bad (1 in 100) 26.8%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean 5.19%, Sharpe 0.37, t 1.86, 65 trades.
- Validation (2016-01-04 to 2021-12-31): mean 15.82%, Sharpe 1.30, t 3.26, 19 trades.
- Post publication (2005-01-03 to 2021-12-31): mean 8.99%, Sharpe 0.68, t 2.89, 49 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| twice as wide (take profit 20%, stop 10%) | 8.05% | 0.50 | 3.09 | 34 |
| half as wide (take profit 5%, stop 2.5%) | 4.93% | 0.46 | 2.58 | 157 |
| one-week pause | 5.37% | 0.33 | 1.88 | 109 |
| one-quarter pause | 4.74% | 0.43 | 2.55 | 52 |

## Year by year (net, excess)

1993: +5.6% | 1994: -4.6% | 1995: +25.3% | 1996: +10.8% | 1997: +4.7% | 1998: +4.8% | 1999: +5.6% | 2000: -12.9% | 2001: -0.5% | 2002: -16.7% | 2003: +28.1% | 2004: +8.3% | 2005: +5.0% | 2006: +10.5% | 2007: -1.0% | 2008: -30.1% | 2009: +13.5% | 2010: +7.7% | 2011: +17.7% | 2012: +8.2% | 2013: +24.6% | 2014: +0.7% | 2015: +2.4% | 2016: +14.4% | 2017: +20.8% | 2018: -8.8% | 2019: +13.4% | 2020: +37.9% | 2021: +25.3%

Batch check: p = 0.4503, Benjamini-Hochberg q = 0.743, Holm-adjusted p = 1.000 across 4 hypotheses.
