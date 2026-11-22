---
id: H002
title: Hold SPY overnight only after a down day
family: overnight_risk_transfer
status: CARD
novelty: conditional
strategy: conditional_overnight
params:
  symbol: SPY
  condition: down_day
'null': shift
t_hurdle: 3.0
registered: '2026-11-21'
neighbors:
- label: high VIX instead
  params:
    condition: high_vix
- label: down day and high VIX
  params:
    condition: down_day_high_vix
- label: QQQ
  params:
    symbol: QQQ
- label: IWM
  params:
    symbol: IWM
sources:
- Hendershott, Livdan & Roesch (2020)
- Boyarchenko, Larsen & Whelan (2023)
---

## Mechanism
If the overnight premium is pay for carrying inventory that sellers pushed onto dealers, it should be larger
on the nights after the market fell during the day, when closing imbalances lean to the sell side and
dealers' capacity is stretched.

## Prediction
Nights that follow a negative open-to-close day earn more than an average night, enough to cover costs and
the T-bill rate. The strategy trades roughly half as often as H001.

## Rules
Near the close, if today's open-to-close return is negative, buy the closing auction and sell the next
opening auction. Otherwise stay in cash. Reads the closing price, so it is a near-close strategy: the live
order uses the price about ten minutes before the close as a stand-in.

## Why it may fail
It is a conditional cut of a famous effect, so the condition may add nothing. If the premium is gone
(see H001), conditioning cannot bring it back. The stand-in price may flip the sign of small moves.

## Tombstone
Retire if the stand-in price disagrees with the official close on the sign of the day in more than 10% of
sessions, or on the kill rules set from the bootstrap.
