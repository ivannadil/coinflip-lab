# League 2, round 1: 2016-04-01 to 2019-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/slate-2/APPROVED.md` (code d5f7cbe).

6 runs, each scored on the same 945 sessions; rules were handed the history from 2016-01-04. Costs are the measured bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

**No rule met all four conditions. Nothing goes to round 2.**

A finalist must pass the look-ahead test, make money after costs, still make money at double cost, and beat its own coin-flip twins (p at most 0.05).

## The field-wide luck test

- Best Sharpe ratio in the field: -0.43. The best of 6 rules with no edge would show about 0.67 over 3.75 years by luck alone.
- Hansen's SPA test, p = 1.000 (deciding; at most 0.05 passes). White's Reality Check, p = 1.000.
- The 2 baselines alone: SPA p = 1.000, Reality Check p = 1.000.
- All 53 intraday round-1 runs of leagues 1 and 2 together: best Sharpe 0.96 against about 1.19 for the best of that many no-edge rules; SPA p = 0.421, Reality Check p = 0.648 (reported, not deciding).

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| S09 Buy SPY at its first touch of yesterday's low from above; sell after an hour, at a break below the level, or at the close | 0.21 | -1.64% | +0.60% | -2.23% | -2.83% | -2.33 | 1.000 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| S07 Own SPY for an hour after it crosses up through a multiple of $5 | 0.33 | -2.17% | +0.92% | -3.09% | -4.00% | -0.99 | 0.992 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |

## Neighbouring settings (counted as trials; cannot go through on their own)

| Run | Setting | Trades a day | After costs | At double cost | Sharpe | Twin p | Look-ahead |
|---|---|---|---|---|---|---|---|
| S07.n1 | multiples of $10 only | 0.15 | -1.06% | -1.49% | -0.54 | 0.754 | ok |
| S07.n2 | hold 120 minutes (entries up to 14:00) | 0.31 | -1.62% | -2.48% | -0.43 | 0.651 | ok |
| S09.n1 | hold 30 minutes (entries up to 15:30) | 0.22 | -2.02% | -2.64% | -2.26 | 1.000 | ok |
| S09.n2 | QQQ | 0.22 | -2.55% | -3.35% | -1.86 | 1.000 | ok |

## Baselines after costs, by year

| Rule | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|
| S07 | -1.68% | -1.31% | -8.09% | -0.29% |
| S09 | -0.28% | -1.92% | -2.82% | -3.26% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
