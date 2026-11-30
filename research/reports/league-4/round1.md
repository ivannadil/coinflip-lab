# League 4, round 1: 2016-04-01 to 2019-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/league-4/APPROVED.md` (code 960728b).

19 runs, each scored on the same 945 sessions; rules were handed the history from 2016-01-04. Costs are the stocks' sampled bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

**No rule met all four conditions. Nothing goes to round 2.**

A finalist must pass the look-ahead test, make money after costs, still make money at double cost, and beat its own coin-flip twins (p at most 0.05).

## The field-wide luck test

- Best Sharpe ratio in the field: 1.16. The best of 19 rules with no edge would show about 0.97 over 3.75 years by luck alone.
- Hansen's SPA test, p = 0.032 (deciding; at most 0.05 passes). White's Reality Check, p = 0.024.
- The 5 baselines alone: SPA p = 0.049, Reality Check p = 0.029.

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| D05 New idea. Each session buy the four top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for five sessions | 3.55 | +17.89% | +2.27% | +15.62% | +13.36% | 0.93 | 0.072 | ok | fails: beat its coin-flip twins |
| D01 Each session buy the four top-200 stocks that fell most against their sector fund over the last five sessions, and hold each for five sessions | 3.55 | +15.04% | +2.23% | +12.81% | +10.59% | 0.78 | 0.489 | ok | fails: beat its coin-flip twins |
| D03 Buy a quarterly dividend payer in the closing auction five sessions before its ex-dividend date, and sell it at the close of the last session before that date | 2.36 | +7.08% | +1.12% | +5.96% | +4.84% | 0.78 | 0.192 | ok | fails: beat its coin-flip twins |
| D02 Buy top-200 stocks above their 200-session average after a two-session RSI of 5 or less, in the closing auction; sell at the first close above the 5-session average or after ten sessions | 1.83 | +3.71% | +1.00% | +2.71% | +1.72% | 0.29 | 0.226 | ok | fails: beat its coin-flip twins |
| D04 Each night hold the 20 top-200 stocks with the highest average overnight return over the last 21 nights, bought in the closing auction and sold in the next opening auction | 19.98 | +10.74% | +29.99% | -19.26% | -49.24% | -2.10 | 0.421 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |

## Neighbouring settings (counted as trials; cannot go through on their own)

| Run | Setting | Trades a day | After costs | At double cost | Sharpe | Twin p | Look-ahead |
|---|---|---|---|---|---|---|---|
| D01.n1 | plain reversal (the raw five-session return, no sector adjustment) | 3.58 | +11.38% | +9.16% | 0.66 | 0.719 | ok |
| D01.n2 | hold ten sessions (two picks a session, still at most 20 positions) | 1.85 | +13.17% | +11.98% | 0.80 | 0.463 | ok |
| D01.n3 | picks only after a VIX close above its one-year median (the stress condition on) | 1.51 | +3.72% | +2.72% | 0.28 | 0.756 | ok |
| D01.n4 | only stocks whose sector fund is among the four strongest of the nine over the last 21 sessions | 3.55 | +12.65% | +10.55% | 0.82 | 0.339 | ok |
| D02.n1 | no 200-session trend filter (same 200-session history requirement) | 2.63 | +0.78% | -0.75% | 0.07 | 0.904 | ok |
| D02.n2 | signals from the official close, every trade in the next opening auction | 1.82 | -1.49% | -6.34% | -0.16 | 0.156 | ok |
| D02.n3 | only when the 15:30 price is in the bottom quarter of the day's range so far (IBS below 0.25) | 1.38 | +2.55% | +1.81% | 0.32 | 0.116 | ok |
| D03.n1 | hold through the ex-dividend date, sold at its close | 2.25 | +8.10% | +7.04% | 0.95 | 0.419 | ok |
| D03.n2 | only payers whose trailing yield is at or above that session's median among top-200 payers | 1.19 | +4.38% | +3.86% | 1.07 | 0.058 | ok |
| D04.n1 | one-year window (252 nights) | 16.19 | -8.21% | -33.65% | -0.85 | 0.002 | ok |
| D04.n2 | one-week window (5 nights) | 19.98 | -18.16% | -47.68% | -1.85 | 0.064 | ok |
| D05.n1 | raw trading-hours return, no sector adjustment (the published day-return sort) | 3.58 | +15.65% | +13.39% | 0.93 | 0.080 | ok |
| D05.n2 | today's session only (open to 15:30), a one-session formation | 3.69 | +11.93% | +9.50% | 0.69 | 0.573 | ok |
| D05.n3 | hold ten sessions (two picks a session, still at most 20 positions) | 1.85 | +19.12% | +17.90% | 1.16 | 0.016 | ok |

## Baselines after costs, by year

| Rule | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|
| D01 | +15.86% | +16.14% | -10.73% | +27.87% |
| D02 | +5.35% | +10.75% | -11.73% | +5.76% |
| D03 | +6.96% | +6.64% | -1.31% | +9.88% |
| D04 | -17.27% | -5.67% | -27.02% | -16.07% |
| D05 | +11.92% | +23.48% | -10.69% | +38.07% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
