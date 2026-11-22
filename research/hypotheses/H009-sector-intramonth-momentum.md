---
id: H009
title: Hold the three strongest sector funds from D-10 to D-5 before month-end
family: month_payment_cycle
status: CARD
novelty: transplant
strategy: sector_intramonth_momentum
params:
  top: 3
  lookback: 252
  first: 10
  last: 5
'null': custom
t_hurdle: 3.0
registered: '2026-11-21'
neighbors:
- label: top 2
  params:
    top: 2
- label: 126-day ranking
  params:
    lookback: 126
- label: window D-9 to D-4
  params:
    first: 9
    last: 4
- label: top 4
  params:
    top: 4
benchmarks:
- SPY
sources:
- Nathan, Suominen & Tasa (2026), SSRN 6426026
- Quantpedia (Aug 2026), sectoral intramonth momentum cycle
---

## Mechanism
Nathan, Suominen and Tasa describe an intramonth momentum cycle: month-end cash needs make institutions
sell, and they sell losers first, so past winners do relatively well in the stretch before the selling
window. A 2026 practitioner note applies it to the nine Select Sector SPDR funds.

## Prediction
In sessions D-10 to D-5 before the last session D of the month, the three sector funds with the best
trailing one-year return beat three sectors picked at random over the same sessions.

## Rules
Rank the nine sector funds by 252-day return using closes two sessions before the window opens. Hold the
top three, equal weight, from the close of D-11 to the close of D-5. Strict.

## Coin-flip twin
Same window, three sectors drawn at random. Tests the selection, not the calendar window. The generic
time-shift twins are reported too.

## Why it may fail
The source results are in sample, long-short, and without costs. Long-only sector momentum is mostly market
exposure. Next-day settlement moved the selling window by a day in 2024.

## Tombstone
A change to settlement rules; or the kill rules from the bootstrap.
