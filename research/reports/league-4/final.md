# League 4, the held-back final: 2022-01-03 to 2026-11-27

Paper trading: pretend money, real past prices. Opened once per rule, under the conditions written before it in `research/drafts/league-4/APPROVED.md` (code 0d52f1d).

3 rules, each scored on the same 1231 sessions with history from 2016-01-04, starting flat. Costs: conventions 1.4 (the open charged like the close), and the same doubled. 500 volatility-matched coin-flip twins a rule.

## Result

**No rule passed the final.**

A rule passes if it passes the look-ahead test, makes money after costs and at double cost, beats its matched twins with p at most 0.05, makes at least 300 trades, and its net t-statistic reaches its own t-hurdle (the owner's choice before the final).

## The field-wide luck test (reported)

- Best Sharpe ratio: 0.58; the best of 3 no-edge rules would show about 0.39 over 4.88 years by luck alone.
- Hansen's SPA test p = 0.147; White's Reality Check p = 0.092.

## The rules

| Rule | Trades | Before costs | Costs | After costs | At double cost | Sharpe | t (hurdle) | Worst fall | Twin p | Unmatched twin p | Beta | Alpha (t) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D06 Second try for D04. Each night hold the 20 top-200 stocks with the highest average overnight return over the last 252 nights, bought in the closing auction and sold in the next opening auction | 24599 | +18.50% | +18.91% | -0.42% | -19.33% | -0.02 | -0.05 (2) | +35.92% | 0.002 | 0.002 | 0.57 | -4.76% (-0.60) | fails: made money after costs, made money at double cost, t of at least 2 |
| D08 Second try for D03. Buy a quarterly dividend payer in the closing auction ten sessions before the ex-dividend date predicted from its own past ex-dates, and sell it at the close of the last session before the actual ex-date, after at most ten sessions | 2235 | +5.47% | +1.43% | +4.04% | +2.61% | 0.32 | 0.78 (2) | +17.53% | 0.391 | 0.315 | 0.58 | -0.34% (-0.10) | fails: beat its coin-flip twins, t of at least 2 |
| D09 Second try for D05. Each session buy the two top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for ten sessions | 2319 | +17.95% | +1.93% | +16.02% | +14.09% | 0.58 | 1.44 (3) | +27.64% | 0.078 | 0.002 | 1.32 | +6.07% (1.03) | fails: beat its coin-flip twins, t of at least 3 |

## After costs, by year

| Rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| D06 | -12.43% | -11.62% | +9.17% | -3.75% | +4.36% |
| D08 | -5.96% | +9.95% | +3.88% | +3.26% | +5.66% |
| D09 | -14.45% | +25.24% | +4.72% | +20.65% | +34.59% |

Every look is recorded in the ledger (lockbox_access) and as a trial; the final is never re-run.
