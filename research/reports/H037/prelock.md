# H037: Own a top-200 stock from five sessions before its predicted earnings report through the session that carries the report

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G5, G8, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. PAPER research: a backtest on past prices, not paper or live trading results.
**Data:** each month's 200 most traded S&P 500 stocks (370 stocks over the years), 30-minute bars, history from 2016-01-04, scored from 2017-01-03 to 2021-12-31, with the SEC 8-K filing flags (data 6736eac5e5f4). **Rules:** `predicted_earnings_window` {"bar_minutes": 30, "predict_days": 364, "lead_sessions": 5, "late_cap_sessions": 5, "cluster_gap": 20, "quiet_sessions": 40, "cycle_min": 50, "cycle_max": 75, "places": 40} (card 7a0eb282b435, code 12e9f59).
**Costs:** each stock's measured half-spread for its year, or the nearest year measured up to 2021 (none measured later is used), plus 0.35 bp a side (conventions 1.4); 2.22 bp a side on average over this run's trades. **Twins:** 500 stock-swap twins matched on volatility measured with history (conventions 1.7).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 1095 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history (stocks) | 2829 trades, 2017-01-03 to 2021-12-31 | >= 60 trades from 2017-01-03 to 2021-12-31 | yes |
| G2 | Positive after costs, beyond chance | mean 6.28%/yr, t = 1.79 | mean > 0 and t >= 2.0 | **NO** |
| G3 | Beats its coin-flip twins | p = 0.3673 (stock_swap) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | 5.66%/yr at 2x costs | > 0 | yes |
| G5 | Stable through time (stocks) | first half 2.30% (2017-01-03 to 2019-12-31), second half 12.24% (2020-01-01 to 2021-12-31), 80% of years up, top year 52% of profit | halves 2017-01-03 to 2019-12-31 and 2020-01-01 to 2021-12-31 (fixed by date), both > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | 6.28%/yr over 5.0 years (t = 1.79) | > 0 | yes |
| G7 | Neighbouring settings agree | enter two sessions before the predicted report: 2.17%, enter ten sessions before the predicted report: 9.85%, give up two sessions after the predicted report: 6.57%, give up ten sessions after the predicted report: 6.51% | all > 0 and median >= 50% of baseline | yes |
| G8 | More than a stake in the market | alpha 1.79%/yr, t = 0.59, beta [0.255] | alpha t >= 2.0 | **NO** |
| G9 | Deflated Sharpe Ratio | 0.348 with 32 trials in the family (0.142 against all 214 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.367 (Holm p = 0.367) across 1 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 6.28% a year (before costs 6.91%; costs 0.63% a year), volatility 8.23%, Sharpe ratio 0.76, t-statistic 1.79, over 1259 sessions (2017-01-03 to 2021-12-31).
- 2829 trades in 302 stocks, each held 6.1 nights on average; 54% winners, average win 4.75%, average loss -4.50%, expectancy 0.454% per trade. On average 34% of capital was invested.
- Worst drawdown 16.1%; longest stretch under water 552 sessions. At double costs the mean was 5.66% a year.
- Coin-flip twins (the same trades in other top-200 stocks of the same volatility): the rule made 6.28% a year; the average twin made 5.98% and the best 5% made 7.48% or more. It beat 63.4% of 500 twins (p = 0.3673). Without the volatility match (reported, not deciding): p = 0.4731.
- Against SPY (reported in G8): beta 0.26, alpha 1.79% a year (t = 0.59).
- 95% range for the yearly mean from resampling: -0.67% to 13.29%; for the Sharpe ratio: -0.10 to 1.62.
- Drawdowns to expect in any one year, from resampling: typical 6.3%, bad (1 in 20) 13.4%, very bad (1 in 100) 17.4%.
- First half (fixed as 2017-01-03 to 2019-12-31), 2017-01-03 to 2019-12-31: mean 2.30% a year, Sharpe 0.34, t 0.55, 1749 trades.
- Second half (fixed as 2020-01-01 to 2021-12-31), 2020-01-02 to 2021-12-31: mean 12.24% a year, Sharpe 1.23, t 1.97, 1080 trades.
- After the source paper's sample, 2017-01-03 to 2021-12-31: mean 6.28% a year, Sharpe 0.76, t 1.79, 2829 trades.
- Look-ahead test: passed at 1095 decision points (1015 of the rule's 1015 changes of holding among them).

## Neighbouring settings (declared on the card before the run; metrics only)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| enter two sessions before the predicted report | 2.17% | 0.34 | 0.79 | 3096 |
| enter ten sessions before the predicted report | 9.85% | 0.96 | 2.30 | 2224 |
| give up two sessions after the predicted report | 6.57% | 0.85 | 2.03 | 2909 |
| give up ten sessions after the predicted report | 6.51% | 0.77 | 1.80 | 2799 |

## Year by year (net, excess)

2017: +3.2% | 2018: -11.4% | 2019: +16.4% | 2020: +17.2% | 2021: +8.0%

Batch check: p = 0.3673, Benjamini-Hochberg q = 0.367, Holm-adjusted p = 0.367 across 1 hypotheses.

A stock card is never promoted on the top 200 alone: after its one lockbox look it needs one replication look on S&P 500 ranks 201 to 400 (research/drafts/stock-gates/APPROVED.md).
