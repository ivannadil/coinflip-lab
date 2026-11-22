---
id: H005
title: Own SPY from the close before a scheduled FOMC announcement to the close of that day
family: event_risk_premium
status: CARD
novelty: replication
strategy: event_day
params:
  symbol: SPY
  events: fomc
  segment: both
'null': shift
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: night only (close to open)
  params:
    segment: night
- label: day only (open to close)
  params:
    segment: day
- label: QQQ
  params:
    symbol: QQQ
- label: IWM
  params:
    symbol: IWM
post_publication_from: '2012-01-01'
prior_trials: 1
sources:
- Lucca & Moench (2015), JF 70(1)
- Savor & Wilson (2013), JFQA 48(2)
- Kurov, Wolfe & Gilbert (2021), FRL 40
- Ai, Bansal & Guo (2023), NBER w31923
---

## Mechanism
Investors are paid for holding stocks into a scheduled decision that resolves uncertainty. Lucca and Moench
found large returns in the 24 hours before the announcement; Savor and Wilson found a premium on
macro-announcement days in general.

## Prediction
Close-to-close returns on scheduled FOMC announcement days are higher than on other days, enough to earn a
positive excess return after costs on about eight trades a year.

## Rules
Buy at the close of the session before a scheduled announcement day, sell at the close of the announcement
day. Dates come from the Federal Reserve's published calendar; unscheduled meetings are excluded because
they were not known in advance.

## Why it may fail
Daily bars only approximate the original window (2 pm to 2 pm), and include the noisy two hours after the
statement. Kurov, Wolfe and Gilbert (2021) report the drift gone after about 2015. Eight events a year give
little power.

## Tombstone
A change in how or when the FOMC announces decisions; or the kill rules from the bootstrap.

**Disclosure.** While checking that the engine ran, I ran this exact rule once on pre-lockbox data before this card was written, and saw its result. The parameters here are the ones used in that run, unchanged. The run is counted as a trial (`prior_trials: 1`).
