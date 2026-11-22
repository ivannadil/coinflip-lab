# H007: Own long Treasuries (TLT) for the last three sessions of the month

**Stage:** lockbox  |  **Verdict:** PASSED_LOCKBOX
**Evidence tier:** T4 lockbox (one look), with T5 slice after the model's cutoff. Backtest only: not paper or live results.
**Data:** 2022-01-03 to 2026-11-20. **Rules:** `month_end_window` {"symbol": "TLT", "window": 3, "skip_last": 0} (card f9aef59a752a, code 16a73ec).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| L1 | Still positive after costs | 0.96%/yr (t = 0.44) over 4.87 years | > 0 | yes |
| L2 | Beats its median coin-flip twin | better than 90% of twins (same trades, shifted in time) | >= 50% | yes |
| L3 | Drawdown in line with history | 9.3% vs 12.5% before | <= 1.5x pre-lockbox worst | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return 0.96% a year (before costs 1.32%; costs 0.36% a year), volatility 5.10%, Sharpe ratio 0.19, t-statistic 0.44.
- Average position 14% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 58 trades, 55% winners, average win 1.06%, average loss -1.13%, expectancy 0.079% per trade.
- Worst drawdown 9.3%; longest stretch under water 459 sessions.
- Average night held: -0.3 bps. Average day held: 4.0 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made 0.96% a year; the average twin made -2.03% and the best 5% made 1.69% or more. It beat 90.5% of 2000 twins (p = 0.0955).
- 95% range for the yearly mean from resampling: -3.10% to 5.26%; for the Sharpe ratio: -0.61 to 1.03.
- After model cutoff (2026-07-01 to 2026-11-20): mean -13.25%, Sharpe -3.40, t -1.86, 4 trades.

## Year by year (net, excess)

2022: +1.7% | 2023: +1.3% | 2024: +4.0% | 2025: +3.1% | 2026: -5.7%
