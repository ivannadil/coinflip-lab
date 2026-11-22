---
id: H004
title: Lean against month-end rebalancing by balanced funds (SPY vs IEF)
family: rebalancing_flows
status: CARD
novelty: transplant
strategy: rebalance_flow
params:
  stock: SPY
  bond: IEF
  window: 5
  threshold: 0.0
  lag: 0
'null': custom
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: signal one close earlier (strict)
  params:
    lag: 1
- label: act only beyond 2 points of drift
  params:
    threshold: 0.02
- label: TLT as the bond
  params:
    bond: TLT
- label: skip the very last session
  params:
    skip_last: 1
post_publication_from: '2023-04-01'
prior_trials: 1
sources:
- Harvey, Mazzoleni & Melone (2025), NBER w33554
---

## Mechanism
Balanced funds and pensions hold stocks and bonds near fixed weights. When stocks have beaten bonds during
the month the funds are overweight stocks and must sell stocks and buy bonds, and many do it in the last
days of the month. Harvey, Mazzoleni and Melone show this flow is predictable from a simulated 60/40
portfolio's drift and that it moves prices, reverting within about two weeks.

## Prediction
In the last five sessions of the month, the asset the funds must buy does better over the next session than
the asset they must sell. Long-only version: hold IEF when the simulated fund is overweight stocks, hold SPY
when it is underweight. Choosing by the signal beats choosing by coin flip.

## Rules
Simulate a 60/40 SPY/IEF portfolio that drifts with returns and resets to 60/40 at each month-end close. In
the last five sessions of a month, near the close: if the stock weight is above 60%, own IEF until the next
close; if below, own SPY. Near-close strategy (reads the closing prices).

## Coin-flip twin
Same sessions in the market; each month a coin picks SPY or IEF. This isolates the signal from the plain
month-end calendar effect.

## Why it may fail
The paper's strategy is long-short in futures; long-only ETFs capture about half of the spread. The paper is
public (2025) and pension funds know about the cost. The sample ends March 2023, so nothing after that has
been tested by anyone: the lockbox is the first look. Signal direction usually equals "bonds after an up
month for stocks", which may just be a bond month-end effect (see H007).

## Tombstone
Retire if large funds publicly move away from calendar rebalancing, or on the kill rules from the bootstrap.

**Disclosure.** While checking that the engine ran, I ran this exact rule once on pre-lockbox data before this card was written, and saw its result. The parameters here are the ones used in that run, unchanged. The run is counted as a trial (`prior_trials: 1`).
