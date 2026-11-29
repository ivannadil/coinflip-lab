# H032: Own SPY over the sessions between the last sale that settles before a quarterly tax date and the tax date's close

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G6, G7, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 1993-01-29 to 2021-12-31. **Rules:** `tax_date_settlement_window` {"symbol": "SPY", "dates": "individual_and_corporate", "extra_sessions": 0} (card cb205e41826b, code e8b3c15).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 144 trades, 28.91 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean -0.23%/yr, t = -0.33 | mean > 0 and t >= 3.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.4990 (same timing, the choice made by coin flip) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.38%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time | dev -0.30%, val 0.04%, 52% of years up, top year nan% of profit | both periods > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | -0.33%/yr over 26.98 years (t = -0.45) | > 0 | **NO** |
| G7 | Neighbouring settings agree | hold one session more (through the close after the tax date): 1.27%, corporate dates only (15 Apr, Jun, Sep, Dec): -0.08% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -0.70%/yr, t = -0.99, beta [0.049] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.017 with 16 trials in the family (0.001 against all 167 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.665 (Holm p = 1.000) across 8 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -0.23% a year (before costs -0.08%; costs 0.15% a year), volatility 4.14%, Sharpe ratio -0.06, t-statistic -0.33.
- Average position 6% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 144 trades, 58% winners, average win 0.98%, average loss -1.45%, expectancy -0.050% per trade.
- Worst drawdown 27.7%; longest stretch under water 5801 sessions.
- Average night held: -2.9 bps. Average day held: 2.4 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made -0.22% a year; the average twin made -0.22% and the best 5% made 0.43% or more. It beat 50.2% of 500 twins (p = 0.4990).
- 95% range for the yearly mean from resampling: -1.72% to 1.14%; for the Sharpe ratio: -0.38 to 0.29.
- Drawdowns to expect in any one year, from resampling: typical 2.9%, bad (1 in 20) 8.5%, very bad (1 in 100) 11.3%. These set the kill rules if the bot ever runs.
- Development (1993-01-29 to 2015-12-31): mean -0.30%, Sharpe -0.07, t -0.36, 114 trades.
- Validation (2016-01-04 to 2021-12-31): mean 0.04%, Sharpe 0.01, t 0.03, 30 trades.
- Post publication (1995-01-03 to 2021-12-31): mean -0.33%, Sharpe -0.08, t -0.45, 135 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| hold one session more (through the close after the tax date) | 1.27% | 0.27 | 1.67 | 144 |
| corporate dates only (15 Apr, Jun, Sep, Dec) | -0.08% | -0.02 | -0.13 | 116 |

## Year by year (net, excess)

1993: -0.5% | 1994: +2.7% | 1995: +4.5% | 1996: +1.1% | 1997: +3.4% | 1998: +3.1% | 1999: -6.1% | 2000: -6.4% | 2001: -7.8% | 2002: -2.5% | 2003: +4.0% | 2004: -0.1% | 2005: -2.9% | 2006: +2.2% | 2007: +2.4% | 2008: -8.1% | 2009: -3.8% | 2010: +4.9% | 2011: +2.9% | 2012: +3.3% | 2013: +0.0% | 2014: -2.0% | 2015: -1.7% | 2016: -3.6% | 2017: -0.1% | 2018: -3.6% | 2019: +1.2% | 2020: +5.7% | 2021: +0.7%

Batch check: p = 0.4990, Benjamini-Hochberg q = 0.665, Holm-adjusted p = 1.000 across 8 hypotheses.
