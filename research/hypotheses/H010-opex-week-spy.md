---
id: H010
title: Own SPY during monthly option-expiration week
family: options_hedging
status: CARD
novelty: replication
strategy: event_day
params:
  symbol: SPY
  events: opex_week
  segment: both
'null': shift
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: QQQ
  params:
    symbol: QQQ
- label: DIA
  params:
    symbol: DIA
post_publication_from: '2014-01-01'
sources:
- Stivers & Sun (2013), JBF 37(11)
---

## Mechanism
Stivers and Sun report higher returns for large stocks in the week of the third Friday, which they tie to
option dealers unwinding hedges and falling implied volatility.

## Prediction
SPY earns more in option-expiration weeks than in other weeks, enough for a positive excess return after
costs on twelve trades a year.

## Rules
Buy at the close of the last session before expiration week, sell at the close of the last session of that
week. Calendar only.

## Why it may fail
The original evidence is for S&P 100 stocks through 2010 or so. No peer-reviewed index-level update was
found. Daily and weekly options have changed how dealer hedging is spread through the month.

## Tombstone
Kill rules from the bootstrap.
