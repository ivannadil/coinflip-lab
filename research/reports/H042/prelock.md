# H042: Stack 1: a fixed equal-risk stack of the eleven ALIVE and WEAKENED cross-asset fund signals whose data the lab holds

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G3, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. Backtest only: not paper or live results.
**Data:** 2007-11-01 to 2021-12-31. **Rules:** `cross_asset_stack` {"weighting": "equal_risk", "rebalance": "sleeve_timing", "band": 0.0025, "added_funds": ["USO", "DBA", "UUP", "FXY", "TIP", "BWX"], "added_fund_cost_bps": 10.0, "sleeves": [{"id": "XA01", "label": "slow time-series momentum", "rule": "ts_momentum", "funds": ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": true, "months": 12, "vol": 0.11}, {"id": "XA02", "label": "fast time-series momentum", "rule": "ts_momentum", "funds": ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": true, "months": 1, "vol": 0.11}, {"id": "XA03", "label": "cross-asset relative momentum, 12-1", "rule": "xs_momentum", "funds": ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": true, "months": 12, "skip_months": 1, "hold": "third", "vol": 0.11}, {"id": "XA05", "label": "country momentum", "rule": "xs_momentum", "funds": ["SPY", "EFA", "EEM"], "with_added_funds": false, "months": 12, "skip_months": 1, "hold": "third", "vol": 0.18}, {"id": "XA08", "label": "five-year reversal", "rule": "long_reversal", "funds": ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": true, "from_months": 66, "to_months": 54, "hold": "third", "vol": 0.11}, {"id": "XA09", "label": "equity yield", "rule": "dividend_yield", "funds": ["SPY", "EFA", "EEM"], "with_added_funds": false, "months": 12, "hold": 1, "vol": 0.18}, {"id": "XA11", "label": "curve-slope timing", "rule": "slope_timing", "fund": "IEF", "spread": "T10Y3M", "threshold": 0.0, "lag_sessions": 1, "vol": 0.065}, {"id": "XA14", "label": "same-calendar-month seasonality", "rule": "same_month_seasonality", "funds": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "with_added_funds": false, "years": 20, "min_years": 5, "hold": 3, "vol": 0.18}, {"id": "XA15", "label": "November to April", "rule": "halloween", "funds": ["SPY", "EFA", "EEM"], "first_month": 11, "last_month": 4, "vol": 0.18}, {"id": "XA20", "label": "FOMC cycle, even weeks", "rule": "fomc_cycle", "fund": "SPY", "weeks": [0, 2, 4, 6], "vol": 0.15}, {"id": "XA23", "label": "relative T-bill rate", "rule": "bill_rate_timing", "fund": "SPY", "months": 12, "vol": 0.15}], "extra_sleeves": []} (card 5ab8b2e0ace4, code 01008e4).
**Gates:** v2, approved by the owner on 2026-12-12 (research/drafts/stack-1/RULES-V2.md): G2 needs only a positive mean after costs, with no t-hurdle; G8 is reported, not a gate (n/a in the table); every other gate and every threshold is v1's.

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 13 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history | 498 trades, 14.15 years | >= 60 trades and >= 10 years | yes |
| G2 | Positive after costs | mean 4.70%/yr, t = 2.15 | mean > 0 (v2: no t-hurdle) | yes |
| G3 | Beats its coin-flip twins | p = 0.4158 (same trades, shifted in time) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 4.57%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time | dev 4.16%, val 5.43%, 80% of years up, top year 20% of profit | both periods > 0, >= 55% of years up, top year <= 40% | yes |
| G6 | Holds after the source paper's sample | 5.76%/yr over 5.0 years (t = 1.68) | > 0 | yes |
| G7 | Neighbouring settings agree | equal capital instead of equal risk (each sleeve 1/11): 5.34%, adding the CONTESTED catalog signals whose data is held (XA04, XA06, XA07, XA13, XA16, XA21, XA22, XA24, XA25): 5.34%, monthly rebalancing only (each sleeve takes its state for the first session of the month): 4.49%, without the six added ETFs (sleeves restricted to the 21 held funds): 5.99% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha -1.60%/yr, t = -1.98, beta [0.452, 0.265] | alpha t >= 2.0 | n/a |
| G9 | Deflated Sharpe Ratio | 0.571 with 14 trials in the family (0.183 against all 241 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.416 (Holm p = 0.416) across 1 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.70% a year (before costs 4.84%; costs 0.13% a year), volatility 9.22%, Sharpe ratio 0.51, t-statistic 2.15.
- Average position 81% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 498 trades, 58% winners, average win 9.98%, average loss -5.91%, expectancy 3.311% per trade.
- Worst drawdown 26.4%; longest stretch under water 478 sessions.
- Average night held: 1.6 bps. Average day held: 0.6 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 4.67% a year; the average twin made 4.53% and the best 5% made 5.99% or more. It beat 58.5% of 2000 twins (p = 0.4158).
- 95% range for the yearly mean from resampling: 0.42% to 9.04%; for the Sharpe ratio: 0.05 to 1.03.
- Drawdowns to expect in any one year, from resampling: typical 6.8%, bad (1 in 20) 16.0%, very bad (1 in 100) 20.2%. These set the kill rules if the bot ever runs.
- Development (2007-11-01 to 2015-12-31): mean 4.16%, Sharpe 0.41, t 1.34, 304 trades.
- Validation (2016-01-04 to 2021-12-31): mean 5.43%, Sharpe 0.71, t 1.80, 210 trades.
- Post publication (2017-01-03 to 2021-12-31): mean 5.76%, Sharpe 0.72, t 1.68, 181 trades.

## Neighbouring settings (declared on the card before the run)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| equal capital instead of equal risk (each sleeve 1/11) | 5.34% | 0.46 | 1.99 | 498 |
| adding the CONTESTED catalog signals whose data is held (XA04, XA06, XA07, XA13, XA16, XA21, XA22, XA24, XA25) | 5.34% | 0.61 | 2.57 | 426 |
| monthly rebalancing only (each sleeve takes its state for the first session of the month) | 4.49% | 0.47 | 1.98 | 498 |
| without the six added ETFs (sleeves restricted to the 21 held funds) | 5.99% | 0.62 | 2.59 | 410 |

## Year by year (net, excess)

2007: -1.9% | 2008: -12.3% | 2009: +13.3% | 2010: +11.0% | 2011: +2.1% | 2012: +8.1% | 2013: +7.8% | 2014: +4.0% | 2015: +0.5% | 2016: +3.7% | 2017: +9.2% | 2018: -6.7% | 2019: +11.5% | 2020: +5.3% | 2021: +9.8%

Batch check: p = 0.4158, Benjamini-Hochberg q = 0.416, Holm-adjusted p = 0.416 across 1 hypotheses.
