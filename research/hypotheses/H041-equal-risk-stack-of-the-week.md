---
id: H041
title: A fixed equal-risk stack of this week's three backtestable cards (H038, H039, H040)
family: forecast_combination
status: CARD
novelty: intersection
engine: daily
strategy: fixed_risk_stack
params:
  components:
  - label: H038 SPY profit and loss exits
    strategy: profit_loss_exits
    params: {symbol: SPY, take_profit: 0.10, stop_loss: 0.05, pause_sessions: 21}
    vol: 0.15
  - label: H039 Treasury carry
    strategy: treasury_carry_slope
    params: {fund: IEF, spread: T10Y3M, threshold: 0.0}
    vol: 0.065
  - label: H040 trend-guarded put-writing (model)
    strategy: trend_guarded_put_write
    params: {series: PUTMODEL_ATM, signal: SPY, months: 10}
    vol: 0.10
'null': shift
t_hurdle: 3.0
benchmarks:
- SPY
- IEF
- PUTMODEL_ATM
post_publication_from: '2013-01-01'
neighbors:
- label: equal capital instead of equal risk
  params:
    components:
    - label: H038 SPY profit and loss exits
      strategy: profit_loss_exits
      params: {symbol: SPY, take_profit: 0.10, stop_loss: 0.05, pause_sessions: 21}
      vol: 1.0
    - label: H039 Treasury carry
      strategy: treasury_carry_slope
      params: {fund: IEF, spread: T10Y3M, threshold: 0.0}
      vol: 1.0
    - label: H040 trend-guarded put-writing (model)
      strategy: trend_guarded_put_write
      params: {series: PUTMODEL_ATM, signal: SPY, months: 10}
      vol: 1.0
sources:
- research/papers/2026-12-11-signal-stacking-and-realistic-sharpe.md (the fundamental law; long/flat rules on one market correlate at about the square root of the product of their shares of days in the market; streams of Sharpe 0.3 reach 3 only with pairwise correlation under 0.01 and 100 or more streams; 1/N against optimised weights CONTESTED; no record of a net Sharpe of 2 or more for long-only unlevered daily ETF trading)
- research/papers/2026-11-29-combination-forecasts-and-votes.md (forecast combination CONTESTED)
- the cards H038, H039 and H040, committed with this one
memory_checked: [H035, H036, H022, H004, H007]
registered: '2026-12-11'
---

## Why this card exists

The owner: signal stacking is "S tier ... having a lot of uncorrelated weak signals to make like a 3 plus sharp
ratio strategy". This card is the honest test of that idea with what the lab can build this week: the three cards
that can be backtested (H038, H039, H040), combined with weights fixed now, before any of them has been run. The
stack is judged once, as its own hypothesis. Its components are never chosen or reweighted after their results.

## What the evidence says to expect (written before any result)

- **Stacking only helps if each part has real edge.** Stacked noise is noise: combining components with zero alpha
  gives zero alpha with lower variance.
- **The three parts are not uncorrelated.** Two are mostly long the stock market (H038 holds SPY about three-quarters
  of the time; a put-writer has a beta of about 0.5) and the third holds Treasuries most of the time. The scout's
  arithmetic: long/flat rules on one market correlate at least at the square root of the product of their shares of
  days in the market. Three streams at a pairwise correlation of 0.3 lift a common Sharpe by at most about 30%
  (Sharpe x sqrt(3 / 1.6)).
- **A Sharpe of 3 is out of reach here.** No published record of a net Sharpe of 2 or more exists for long-only,
  unlevered daily trading of liquid funds; streams of Sharpe 0.3 reach 3 only with 100 or more of them at near-zero
  correlation. Realistic for a long-only multi-premium stack: about 0.4 to 0.8 before decay (the note's table).

## Mechanism

Diversification across return sources: the equity premium with the owner's exits (H038), the term premium as carry
(H039), and the variance risk premium with a trend guard (H040). Their bad years differ in part (equity crashes,
rate shocks, volatility spikes), so the combination's drawdowns should be shallower than its parts'.

## Prediction

The stack earns more, after costs and over T-bills, than the same combined position pattern shifted in time (G3,
generic twins), and more than its stakes in SPY, IEF and the always-on modelled put-write explain (G8).

## Rules

- **Components:** each component's baseline rule exactly as its card states, run on the stack's own panel and test
  window (all three need their data: the window starts when SPY, IEF, T10Y3M and PUTMODEL_ATM all exist, 2002-07-30;
  each component's own warm-up applies inside it).
- **Weights, fixed now, equal risk:** each component's share of capital is proportional to 1 / its declared
  volatility, with the shares summing to 1. The volatilities are declared from the assets, never measured on the
  components' results: SPY about 15% a year (T1: the S&P 500's 15.3% over mid-1986 to 2015, Bondarenko 2016 via
  CXO, in the 12-04 options note); 7-10 year Treasuries about 6.5% (T0, the author's figure); the put-write about 10%
  (T1: PUT's 10.16% over the same years). Shares: H038 20.8%, H039 48.0%, H040 31.2%.
- **Positions:** the stack's weight in each fund at each segment = the sum over components of share x the
  component's weight. Each component is long-only and at most fully invested, so the stack is too. A component's
  idle share earns T-bills. No rebalancing beyond that: the shares apply to the components' weights at every segment.

## Coin-flip twin

The generic one: the stack's whole position pattern shifted in time (2,000 twins).

## Neighbour (one, declared now)

Equal capital (one-third each) instead of equal risk. Nothing else is varied: the components' own neighbours belong
to their cards.

## Expected activity

The components' trades added: H038 about 3 a year, H039 a handful in 20 years, H040 a few switches a year.

## Why it may fail

Everything above: weak or absent component edges, correlated components, and three streams is far too few for
stacking to do much. And the modelled put-write's premium is an assumption (H040's card).

## Tombstone

A stack can only be promoted if every component it holds has passed on its own; otherwise it is a record of what
combining did, not a candidate.
