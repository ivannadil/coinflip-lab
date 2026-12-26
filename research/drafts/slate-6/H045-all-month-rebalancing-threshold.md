---
id: H045
title: Lean against balanced funds that rebalance on a drift band, all month (SPY or IEF)
family: rebalancing_flows
status: CARD
novelty: transplant
engine: daily
strategy: rebalance_threshold
params:
  stock: SPY
  bond: IEF
  bands: [0.0, 0.005, 0.01, 0.015, 0.02, 0.025]
  threshold: 0.0
  lag: 0
'null': shift
t_hurdle: 2.0
benchmarks:
- SPY
- IEF
post_publication_from: '2023-04-01'
neighbors:
- label: signal one close earlier (strict)
  params:
    lag: 1
- label: act only beyond a quarter point of average drift
  params:
    threshold: 0.0025
- label: bands up to 1.5 points only
  params:
    bands: [0.0, 0.005, 0.01, 0.015]
- label: TLT as the bond
  params:
    bond: TLT
sources:
- Harvey, Mazzoleni & Melone, "The Unintended Consequences of Rebalancing", draft of 14 January 2026 (research/papers/2026-12-26-followed-families-new-evidence.md, section 1)
memory_checked: [H004, H007, H029, H035, H003]
registered: 'draft 2026-12-26 (not committed as a card; power check only)'
---

## Mechanism
Balanced funds that rebalance when their weights drift past a band must sell what has risen and buy what has fallen, on
any day. The paper's "Threshold" signal averages a simulated 60/40 fund's drift over bands from 0% to 2.5%. H004 tests
only the paper's other signal (the last five sessions of the month).

## The edge given to the power check, and why it is generous
The paper earns 10.2% a year long-short in futures with both signals together, before costs, to March 2023. A long-only
switch keeps about half: 5% a year. That is a ceiling: it is in sample, before costs, before any decay, and it counts
the calendar signal too. If the check refuses 5%, it refuses anything honest.

## Failure group most at risk
"costs ate a clear edge": the signal can flip on any day.
