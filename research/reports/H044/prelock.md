# H044: Stack 3: own five equity index funds from November to April only (the Halloween effect), cash from May to October

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2001-08-27 to 2021-12-31. **Rules:** `halloween_funds` {"funds": ["SPY", "DIA", "QQQ", "IWM", "EFA"], "first_month": 11, "last_month": 4} (card 68751b572bdd, code 25b931f).
**Gates:** v2, approved by the owner on 2026-12-12 (research/drafts/stack-1/RULES-V2.md): G2 needs only a positive mean after costs, with no t-hurdle; G8 is reported, not a gate (n/a in the table); every other gate and every threshold is v1's.

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 105 trades, 20.32 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs | mean 7.20%/yr, t = 2.55 | mean > 0 (v2: no t-hurdle) | yes |
| G3 | Beats its coin-flip twins | p = 0.0775 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 7.17%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 6.51%, val 8.87%, 76% of years up, top year 17% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 8.29%/yr over 4.67 years (t = 1.16) | > 0 | yes |
| G7 | Neighbouring settings agree | EEM added (six funds, 1/6 each; scored on its own window, which starts 2003-04-14): 7.61%, SPY only (scored on its own window, which starts 1993-01-29): 6.73%, October to April (in one month earlier: bought at the close of the last session of September): 8.92%, November to March (out one month earlier: sold at the close of the last session of March): 4.79% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 2.49%/yr, t = 1.13, beta [0.473, 0.04] | alpha t >= 2.0 | n/a |
| G9 | Deflated Sharpe Ratio | 0.744 with 11 trials in the family (0.293 against all 251 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.077 (Holm p = 0.077) across 1 hypotheses | q <= 0.1 | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 7.20% a year (before costs 7.23%; costs 0.03% a year), volatility 14.19%, Sharpe ratio 0.51, t-statistic 2.55.
- Average position 49% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 105 trades, 79% winners, average win 10.27%, average loss -7.57%, expectancy 6.529% per trade.
- Worst drawdown 37.6%; longest stretch under water 914 sessions.
- Average night held: 3.8 bps. Average day held: 2.0 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 7.13% a year; the average twin made 4.79% and the best 5% made 7.44% or more. It beat 92.3% of 2000 twins (p = 0.0775).
- 95% range for the yearly mean from resampling: 1.70% to 12.71%; for the Sharpe ratio: 0.11 to 0.94.
- Drawdowns to expect in any one year, from resampling: typical 9.8%, bad (1 in 20) 26.2%, very bad (1 in 100) 34.2%. These set the kill rules if the bot ever runs.
- Development (2001-08-27 to 2015-12-31): mean 6.51%, Sharpe 0.48, t 2.09, 75 trades.
- Validation (2016-01-04 to 2021-12-31): mean 8.87%, Sharpe 0.57, t 1.46, 35 trades.
- Post publication (2017-05-01 to 2021-12-31): mean 8.29%, Sharpe 0.49, t 1.16, 25 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| EEM added (six funds, 1/6 each; scored on its own window, which starts 2003-04-14) | 7.61% | 0.52 | 2.57 | 120 |
| SPY only (scored on its own window, which starts 1993-01-29) | 6.73% | 0.51 | 3.15 | 30 |
| October to April (in one month earlier: bought at the close of the last session of September) | 8.92% | 0.55 | 2.81 | 105 |
| November to March (out one month earlier: sold at the close of the last session of March) | 4.79% | 0.36 | 1.78 | 105 |

## Year by year (net, excess)

2001: +9.9% | 2002: -3.3% | 2003: +11.7% | 2004: +7.6% | 2005: -3.7% | 2006: +10.4% | 2007: -2.6% | 2008: -10.4% | 2009: +8.5% | 2010: +13.3% | 2011: +8.8% | 2012: +15.1% | 2013: +17.5% | 2014: +1.8% | 2015: +1.9% | 2016: +6.0% | 2017: +11.9% | 2018: -7.9% | 2019: +23.8% | 2020: +4.4% | 2021: +12.1%

Batch check: p = 0.0775, Benjamini-Hochberg q = 0.077, Holm-adjusted p = 0.077 across 1 hypotheses.
