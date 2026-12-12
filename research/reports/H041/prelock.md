# H041: A fixed equal-risk stack of this week's three backtestable cards (H038, H039, H040)

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G8)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2002-07-30 to 2021-12-31. **Rules:** `fixed_risk_stack` {"components": [{"label": "H038 SPY profit and loss exits", "strategy": "profit_loss_exits", "params": {"symbol": "SPY", "take_profit": 0.1, "stop_loss": 0.05, "pause_sessions": 21}, "vol": 0.15}, {"label": "H039 Treasury carry", "strategy": "treasury_carry_slope", "params": {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0}, "vol": 0.065}, {"label": "H040 trend-guarded put-writing (model)", "strategy": "trend_guarded_put_write", "params": {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10}, "vol": 0.1}]} (card 8691281079be, code 4427c79).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 80 trades, 19.41 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs, beyond chance | mean 4.57%/yr, t = 4.35 | mean > 0 and t >= 3.0 | yes |
| G3 | Beats its coin-flip twins | p = 0.7141 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 4.54%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.22%, val 5.35%, 95% of years up, top year 14% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 4.98%/yr over 9.0 years (t = 2.98) | > 0 | yes |
| G7 | Neighbouring settings agree | equal capital instead of equal risk: 5.26% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 0.92%/yr, t = 1.23, beta [0.086, 0.42, 0.172] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.965 with 9 trials in the family (0.875 against all 236 lab trials) | >= 0.95 | yes |
| G10 | Batch false-discovery control | q = 0.743 (Holm p = 1.000) across 4 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.57% a year (before costs 4.60%; costs 0.03% a year), volatility 5.03%, Sharpe ratio 0.91, t-statistic 4.35.
- Average position 83% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 80 trades, 61% winners, average win 10.55%, average loss -6.17%, expectancy 4.069% per trade.
- Worst drawdown 12.5%; longest stretch under water 381 sessions.
- Average night held: 0.6 bps. Average day held: 1.4 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 4.56% a year; the average twin made 4.91% and the best 5% made 5.86% or more. It beat 28.6% of 2000 twins (p = 0.7141).
- 95% range for the yearly mean from resampling: 2.37% to 6.69%; for the Sharpe ratio: 0.45 to 1.42.
- Drawdowns to expect in any one year, from resampling: typical 3.5%, bad (1 in 20) 8.5%, very bad (1 in 100) 13.1%. These set the kill rules if the bot ever runs.
- Development (2002-07-30 to 2015-12-31): mean 4.22%, Sharpe 0.88, t 3.55, 56 trades.
- Validation (2016-01-04 to 2021-12-31): mean 5.35%, Sharpe 0.97, t 2.54, 27 trades.
- Post publication (2013-01-02 to 2021-12-31): mean 4.98%, Sharpe 0.94, t 2.98, 34 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| equal capital instead of equal risk | 5.26% | 0.84 | 3.92 | 80 |

## Year by year (net, excess)

2002: +0.2% | 2003: +12.3% | 2004: +1.8% | 2005: +0.6% | 2006: +3.5% | 2007: +1.8% | 2008: +0.3% | 2009: +3.8% | 2010: +7.8% | 2011: +7.6% | 2012: +4.6% | 2013: +5.1% | 2014: +6.5% | 2015: +1.0% | 2016: +4.5% | 2017: +8.7% | 2018: -1.2% | 2019: +7.6% | 2020: +2.4% | 2021: +10.4%

Batch check: p = 0.7141, Benjamini-Hochberg q = 0.743, Holm-adjusted p = 1.000 across 4 hypotheses.
