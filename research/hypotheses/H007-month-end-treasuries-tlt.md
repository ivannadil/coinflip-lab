---
id: H007
title: Own long Treasuries (TLT) for the last three sessions of the month
family: bond_index_flows
status: CARD
novelty: transplant
strategy: month_end_window
params:
  symbol: TLT
  window: 3
  skip_last: 0
'null': shift
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: IEF
  params:
    symbol: IEF
- label: last 2 sessions
  params:
    window: 2
- label: last 5 sessions
  params:
    window: 5
post_publication_from: '2019-01-01'
sources:
- Hartley & Schwarz (2019), working paper
- Dyer, Fleming & Shachar, NY Fed Liberty Street, Sept 2026
---

## Mechanism
Bond indexes extend duration at month-end, and index funds, insurers and window-dressers buy the bonds
being added into the month-end close. Hartley and Schwarz find Treasury excess returns concentrated in the
last few days of the month, rising with maturity. New York Fed data shows month-end Treasury trading
concentrating more at the 4 pm close through 2025.

## Prediction
TLT earns more in the last three sessions of the month than in an average three-session window, enough for
a positive excess return after costs on twelve trades a year.

## Rules
Buy TLT at the close of the fourth-to-last session of the month, sell at the month-end close. Calendar only.

## Why it may fail
The paper studies cash Treasuries, not ETFs; a practitioner check on TLT since 2002 reportedly did not
confirm it. TLT trades until 4 pm ET while bond index pricing is struck at 3 pm, so the ETF may miss part
of the move. Long bonds lost heavily in 2022, which sits in the lockbox.

## Tombstone
A change in index rebalancing dates or methodology; or the kill rules from the bootstrap.
