# H005: Own SPY from the close before a scheduled FOMC announcement to the close of that day

**Stage:** lockbox  |  **Verdict:** REJECTED (failed L1, L2)
**Evidence tier:** T4 lockbox (one look), with T5 slice after the model's cutoff. Backtest only: not paper or live results.
**Data:** 2022-01-03 to 2026-11-20. **Rules:** `event_day` {"symbol": "SPY", "events": "fomc", "segment": "both", "vix_min_pct": null, "vix_window": 252} (card 49a8c6070fd4, code 16a73ec).

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| L1 | Still positive after costs | -0.21%/yr (t = -0.12) over 4.87 years | > 0 | **NO** |
| L2 | Beats its median coin-flip twin | better than 48% of twins (same trades, shifted in time) | >= 50% | **NO** |
| L3 | Drawdown in line with history | 9.9% vs 7.6% before | <= 1.5x pre-lockbox worst | yes |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -0.21% a year (before costs 0.03%; costs 0.24% a year), volatility 3.68%, Sharpe ratio -0.06, t-statistic -0.12.
- Average position 3% of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). 39 trades, 44% winners, average win 1.11%, average loss -0.91%, expectancy -0.026% per trade.
- Worst drawdown 9.9%; longest stretch under water 1085 sessions.
- Average night held: 19.3 bps. Average day held: -19.0 bps (before costs).
- Coin-flip twins (same trades, shifted in time): the strategy made -0.21% a year; the average twin made -0.05% and the best 5% made 2.44% or more. It beat 48.0% of 2000 twins (p = 0.5197).
- 95% range for the yearly mean from resampling: -3.42% to 2.96%; for the Sharpe ratio: -0.93 to 0.77.
- After model cutoff (2026-07-01 to 2026-11-20): mean -4.39%, Sharpe -1.67, t -1.08, 3 trades.

## Year by year (net, excess)

2022: +3.8% | 2023: -0.1% | 2024: -1.5% | 2025: +1.2% | 2026: -4.5%
