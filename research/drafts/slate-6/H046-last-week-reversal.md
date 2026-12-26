---
id: H046
title: Own SPY for the month after a falling last week of the month
family: month_payment_cycle
status: CARD
novelty: replication
engine: daily
strategy: last_week_reversal
params:
  symbol: SPY
  friday: 4
'null': shift
t_hurdle: 2.0
benchmarks:
- SPY
post_publication_from: '2020-01-01'
neighbors:
- label: measured from the third Friday
  params:
    friday: 3
- label: DIA instead of SPY
  params:
    symbol: DIA
- label: QQQ instead of SPY
  params:
    symbol: QQQ
- label: IWM instead of SPY
  params:
    symbol: IWM
sources:
- Graziani (2024), "Time Series Reversal, An End-of-the-Month Perspective" (research/papers/2026-12-26-followed-families-new-evidence.md, section 2)
memory_checked: [H003, H009, H031, H032, H004, H019]
registered: 'draft 2026-12-26 (not committed as a card; power check only)'
---

## Mechanism
Pension funds sell stocks near month-end to pay benefits. The price dip they leave comes back over the next month.

## The edge given to the power check, and why it is generous
In sample (1975-2019, before costs) the long leg made 4.69% a year while invested 44% of the time; the same exposure to
the index made about 1.7%. So the timing earned about 3.0% a year. Nothing was taken off for costs, for decay or for the
weaker longer sample (its alpha falls from 2.8% to 2.1%).

## Failure group most at risk
"no better than its coin-flip twins": about half the months in SPY earns the market's return whatever the timing.
