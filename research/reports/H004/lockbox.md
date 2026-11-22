# H004: Lean against month-end rebalancing by balanced funds (SPY vs IEF)

**Stage:** lockbox  |  **Verdict:** PASSED_LOCKBOX
**Evidence tier:** T4 lockbox (one look), with T5 slice after the model's cutoff. Backtest only: not paper or live results.
**Data:** 2022-01-03 to 2026-11-20. **Rules:** `rebalance_flow` {"stock": "SPY", "bond": "IEF", "window": 5, "threshold": 0.0, "lag": 0, "target": 0.6, "skip_last": 0} (card 3bae1cb2af3f, code 16a73ec).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| L1 | Still positive after costs | 4.91%/yr (t = 1.86) over 4.87 years | > 0 | yes |
| L2 | Beats its median coin-flip twin | better than 86% of twins (same timing, the choice made by coin flip) | >= 50% | yes |
| L3 | Drawdown in line with history | 6.0% vs 12.6% before | <= 1.5x pre-lockbox worst | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 4.91% a year (before costs 5.33%; costs 0.42% a year), volatility 6.58%, Sharpe ratio 0.75, t-statistic 1.86.
- Average position 24% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 68 trades, 56% winners, average win 1.20%, average loss -0.73%, expectancy 0.347% per trade.
- Worst drawdown 6.0%; longest stretch under water 190 sessions.
- Average night held: 2.2 bps. Average day held: 6.8 bps (before costs).
- Coin-flip twins (same timing, the choice made by coin flip): the strategy made 4.92% a year; the average twin made 3.38% and the best 5% made 5.75% or more. It beat 85.8% of 500 twins (p = 0.1437).
- 95% range for the yearly mean from resampling: 0.21% to 10.05%; for the Sharpe ratio: 0.03 to 1.57.
- Post publication (2023-04-03 to 2026-11-20): mean 4.04%, Sharpe 0.80, t 1.58, 52 trades.
- After model cutoff (2026-07-01 to 2026-11-20): mean -4.67%, Sharpe -0.89, t -0.78, 6 trades.

## Year by year (net, excess)

2022: +5.6% | 2023: +7.9% | 2024: +5.4% | 2025: +5.9% | 2026: -1.2%
