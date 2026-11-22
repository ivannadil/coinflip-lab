---
id: H006
title: FOMC announcement day, only when VIX is above its one-year median
family: event_risk_premium
status: CARD
novelty: conditional
strategy: event_day
params:
  symbol: SPY
  events: fomc
  segment: both
  vix_min_pct: 0.5
'null': shift
t_hurdle: 3.0
registered: '2026-11-21'
neighbors:
- label: VIX above its 67th percentile
  params:
    vix_min_pct: 0.67
- label: QQQ
  params:
    symbol: QQQ
sources:
- Lucca & Moench (2015)
- Kurov, Wolfe & Gilbert (2021)
---

## Mechanism
If the FOMC-day return is pay for bearing risk that the decision resolves, it should be larger when the
market is more uncertain going in. The literature reports the pre-FOMC drift is stronger when VIX is high.

## Prediction
FOMC days that follow a VIX reading above its trailing one-year median earn more than FOMC days in general.

## Rules
As H005, but trade only if VIX two closes before the announcement day was above its median of the previous
252 sessions. Two closes earlier is known for certain when the order is sent, so the rule is strict.

## Why it may fail
Halves an already small sample (about four trades a year). A conditional cut of an effect that may itself be
gone.

## Tombstone
As H005.
