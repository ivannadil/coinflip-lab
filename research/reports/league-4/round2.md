# League 4, round 2: 2020-01-02 to 2021-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/league-4/APPROVED.md` (code f701432).

4 runs, each scored on the same 505 sessions; rules were handed the history from 2016-01-04. Costs are the stocks' sampled bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

Held up in round 2: D06, D08, D09. Of those, meeting the history rule (at least 300 trades over rounds 1 and 2): D06, D08, D09. Round 1's field-wide SPA p-value was 0.032. A champion is not named.

## The field-wide luck test

- Best Sharpe ratio in the field: 1.17. The best of 4 rules with no edge would show about 0.74 over 2.0 years by luck alone.
- Hansen's SPA test, p = 0.073 (deciding; at most 0.05 passes). White's Reality Check, p = 0.097.

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| D09 Second try for D05. Each session buy the two top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for ten sessions | 1.88 | +35.65% | +1.57% | +34.08% | +32.51% | 0.86 | 0.032 | ok | passes |
| D08 Second try for D03. Buy a quarterly dividend payer in the closing auction ten sessions before the ex-dividend date predicted from its own past ex-dates, and sell it at the close of the last session before the actual ex-date, after at most ten sessions | 1.79 | +26.71% | +1.02% | +25.69% | +24.68% | 1.17 | 0.024 | ok | passes |
| D07 Second try for D01. Each session buy the four top-200 stocks whose five-session fall against their sector fund is largest in units of their own residual volatility, and hold each for five sessions | 3.74 | +25.27% | +2.49% | +22.78% | +20.29% | 0.67 | 0.200 | ok | fails: beat its coin-flip twins |
| D06 Second try for D04. Each night hold the 20 top-200 stocks with the highest average overnight return over the last 252 nights, bought in the closing auction and sold in the next opening auction | 19.96 | +36.81% | +15.49% | +21.31% | +5.81% | 0.80 | 0.002 | ok | passes |

## Baselines after costs, by year

| Rule | 2020 | 2021 |
|---|---|---|
| D06 | +22.92% | +16.15% |
| D07 | +21.98% | +15.13% |
| D08 | +16.90% | +36.38% |
| D09 | +38.64% | +22.08% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
