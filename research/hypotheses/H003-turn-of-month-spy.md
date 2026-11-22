---
id: H003
title: Turn of the month in SPY (last session plus first three)
family: month_payment_cycle
status: CARD
novelty: replication
strategy: turn_of_month
params:
  symbol: SPY
  pre: 1
  post: 3
'null': shift
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: IWM
  params:
    symbol: IWM
- label: last 2 + first 3
  params:
    pre: 2
- label: last 1 + first 2
  params:
    post: 2
- label: QQQ
  params:
    symbol: QQQ
post_publication_from: '2009-01-01'
prior_trials: 1
sources:
- McConnell & Xu (2008), FAJ 64(2)
- Etula, Rinne, Suominen & Vaittinen (2020), RFS 33(1)
- Han, Han & Tian (2025), FRL 71
- Nathan, Suominen & Tasa (2026), SSRN 6426026
---

## Mechanism
Wages, pensions and other month-start payments need settled cash, so institutions sell before month-end and
money is reinvested as the new month begins.

## Prediction
The last session of the month and the first three of the next earn more than other days, enough that owning
SPY only on those four sessions has positive excess return after costs.

## Rules
Buy at the close of the second-to-last session of the month. Sell at the close of the third session of the
new month. Calendar only.

## Why it may fail
Published since 1988 and in every seasonality book. Han, Han and Tian (2025) report it vanished at index
level after 2001. Next-day settlement (May 2024) appears to have moved the selling pressure by a day.

## Tombstone
A change to settlement rules; or the kill rules set from the bootstrap.

**Disclosure.** While checking that the engine ran, I ran this exact rule once on pre-lockbox data before this card was written, and saw its result. The parameters here are the ones used in that run, unchanged. The run is counted as a trial (`prior_trials: 1`).
