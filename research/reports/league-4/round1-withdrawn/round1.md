# League 4, round 1: 2016-04-01 to 2019-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/league-4/APPROVED.md` (code 7755981).

19 runs, each scored on the same 945 sessions; rules were handed the history from 2016-01-04. Costs are the stocks' sampled bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

**No rule met all four conditions. Nothing goes to round 2.**

A finalist must pass the look-ahead test, make money after costs, still make money at double cost, and beat its own coin-flip twins (p at most 0.05).

## The field-wide luck test

- Best Sharpe ratio in the field: 1.07. The best of 19 rules with no edge would show about 0.97 over 3.75 years by luck alone.
- Hansen's SPA test, p = 0.047 (deciding; at most 0.05 passes). White's Reality Check, p = 0.060.
- The 5 baselines alone: SPA p = 0.082, Reality Check p = 0.040.

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| D01 Each session buy the four top-200 stocks that fell most against their sector fund over the last five sessions, and hold each for five sessions | 0.55 | +18.34% | +0.35% | +17.99% | +17.64% | 0.79 | 0.130 | ok | fails: beat its coin-flip twins |
| D05 New idea. Each session buy the four top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for five sessions | 0.51 | +17.10% | +0.32% | +16.77% | +16.45% | 0.74 | 0.172 | ok | fails: beat its coin-flip twins |
| D03 Buy a quarterly dividend payer in the closing auction five sessions before its ex-dividend date, and sell it at the close of the last session before that date | 2.36 | +7.08% | +1.12% | +5.96% | +4.84% | 0.78 | 0.192 | ok | fails: beat its coin-flip twins |
| D02 Buy top-200 stocks above their 200-session average after a two-session RSI of 5 or less, in the closing auction; sell at the first close above the 5-session average or after ten sessions | 1.83 | +3.71% | +1.00% | +2.71% | +1.72% | 0.29 | 0.226 | ok | fails: beat its coin-flip twins |
| D04 Each night hold the 20 top-200 stocks with the highest average overnight return over the last 21 nights, bought in the closing auction and sold in the next opening auction | 19.98 | +10.74% | +29.99% | -19.26% | -49.24% | -2.10 | 0.421 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |

## Neighbouring settings (counted as trials; cannot go through on their own)

| Run | Setting | Trades a day | After costs | At double cost | Sharpe | Twin p | Look-ahead |
|---|---|---|---|---|---|---|---|
| D01.n1 | plain reversal (the raw five-session return, no sector adjustment) | 3.58 | +11.38% | +9.16% | 0.66 | 0.719 | ok |
| D01.n2 | hold ten sessions (two picks a session, still at most 20 positions) | 0.43 | +17.63% | +17.36% | 0.77 | 0.188 | ok |
| D01.n3 | picks only after a VIX close above its one-year median (the stress condition on) | 0.63 | +9.61% | +9.17% | 0.54 | 0.082 | ok |
| D01.n4 | only stocks whose sector fund is among the four strongest of the nine over the last 21 sessions | 1.12 | +17.53% | +16.83% | 0.80 | 0.226 | ok |
| D02.n1 | no 200-session trend filter (same 200-session history requirement) | 2.63 | +0.78% | -0.75% | 0.07 | 0.904 | ok |
| D02.n2 | signals from the official close, every trade in the next opening auction | 1.82 | -1.49% | -6.34% | -0.16 | 0.156 | ok |
| D02.n3 | only when the 15:30 price is in the bottom quarter of the day's range so far (IBS below 0.25) | 1.38 | +2.55% | +1.81% | 0.32 | 0.116 | ok |
| D03.n1 | hold through the ex-dividend date, sold at its close | 2.25 | +8.10% | +7.04% | 0.95 | 0.419 | ok |
| D03.n2 | only payers whose trailing yield is at or above that session's median among top-200 payers | 1.19 | +4.38% | +3.86% | 1.07 | 0.058 | ok |
| D04.n1 | one-year window (252 nights) | 16.19 | -8.21% | -33.65% | -0.85 | 0.002 | ok |
| D04.n2 | one-week window (5 nights) | 19.98 | -18.16% | -47.68% | -1.85 | 0.064 | ok |
| D05.n1 | raw trading-hours return, no sector adjustment (the published day-return sort) | 3.58 | +15.65% | +13.39% | 0.93 | 0.080 | ok |
| D05.n2 | today's session only (open to 15:30), a one-session formation | 0.39 | +17.07% | +16.82% | 0.75 | 0.134 | ok |
| D05.n3 | hold ten sessions (two picks a session, still at most 20 positions) | 0.40 | +17.72% | +17.47% | 0.78 | 0.104 | ok |

## Baselines after costs, by year

| Rule | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|
| D01 | +23.52% | +12.77% | -5.39% | +35.18% |
| D02 | +5.35% | +10.75% | -11.73% | +5.76% |
| D03 | +6.96% | +6.64% | -1.31% | +9.88% |
| D04 | -17.27% | -5.67% | -27.02% | -16.07% |
| D05 | +26.52% | +13.00% | -9.42% | +31.36% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
