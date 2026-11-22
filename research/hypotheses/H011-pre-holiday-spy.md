---
id: H011
title: Own SPY on the session before a market holiday
family: calendar_behavioural
status: CARD
novelty: replication
strategy: event_day
params:
  symbol: SPY
  events: pre_holiday
  segment: both
'null': shift
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: IWM
  params:
    symbol: IWM
- label: QQQ
  params:
    symbol: QQQ
post_publication_from: '1993-01-01'
sources:
- Ariel (1990), JF 45(5)
---

## Mechanism
Ariel (1990) found that a large share of the yearly return came on the handful of days before holidays,
usually explained by short covering and mood. No hard mechanism.

## Prediction
The session before an exchange holiday earns more than an average session, enough for a positive excess
return after costs on about nine trades a year.

## Rules
Buy at the close two sessions before the holiday, sell at the close of the session before it. Calendar only.

## Why it may fail
Thirty-five years old and widely known; weak mechanism; no rigorous recent test found. Our whole sample is
after publication.

## Tombstone
Kill rules from the bootstrap.
