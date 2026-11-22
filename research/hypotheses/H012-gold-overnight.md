---
id: H012
title: Hold gold (GLD) overnight only
family: overnight_risk_transfer
status: CARD
novelty: replication
strategy: overnight_hold
params:
  symbol: GLD
'null': paired_night_day
t_hurdle: 2.0
registered: '2026-11-21'
post_publication_from: '2019-01-01'
sources:
- Blose, Gondhalekar & Kort (2018), J. Economics and Finance 42(3)
---

## Mechanism
Blose, Gondhalekar and Kort report gold rising outside US trading hours and falling inside them, across
futures, the London fix and gold funds, usually tied to Asian physical demand.

## Prediction
GLD's close-to-open return is positive and above its open-to-close return, enough to survive two auction
trades a day and the T-bill rate.

## Rules
Buy GLD at every closing auction, sell at the next opening auction.

## Why it may fail
Same cost and cash-rate problem as H001. No post-publication evidence was found. The mechanism is vague.

## Tombstone
Not applicable unless it passes.
