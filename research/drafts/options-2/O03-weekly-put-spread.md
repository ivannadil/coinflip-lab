---
id: O03
title: Sell a one-week at-the-money SPY put spread (the put 5% below bought as a wing) at 15:45 on the last session of each week, fully cash-secured as O01, and close both legs at 15:45 on their expiry day
family: volatility_risk_premium
status: DRAFT
novelty: new
engine: options
strategy: cash_secured_put_spread_roll
params:
  underlying: SPY
  moneyness: 0.0
  wing_moneyness: 0.05
  expiry: next_week_last
  sale_sessions: week_last
  decision_before_close_min: 15
  deadline_before_close_min: 5
  reference_bar_end_before_close_min: 30
  quote_max_age_min: 20
  capital: 100000
  dividend_yield: 0.010
  control_cost_per_share: 0.005
  feed: indicative
'null': custom
t_hurdle: 3.0
drafted: '2026-12-11'
universe: SPY standard puts (OCC root SPY, 100 shares a contract)
scored_pre_lockbox: none
scored_lockbox: none
forward_from: not set (it starts only when a session the owner watches builds put spreads into the options bot)
checkpoint_sessions: 252
checkpoints_max: 10
checkpoint_t: 3.64
benchmarks:
- SPY
neighbors:
- label: wing 3% below SPY's price
  params:
    wing_moneyness: 0.03
- label: wing 10% below SPY's price
  params:
    wing_moneyness: 0.10
- label: the monthly spread (O01 neighbour 3's calendar, PUT's design, with the 5% wing)
  params:
    expiry: next_monthly
    sale_sessions: monthly_expiry
- label: the one-session spread (O02's calendar, with the 5% wing)
  params:
    expiry: next_session
    sale_sessions: every
sources:
- research/drafts/options-1/O01-weekly-cash-secured-put.md (every rule not named below is O01's, word for word)
- research/papers/2026-12-04-options-selling-premium.md, Family 4 (defined-risk structures: CONTESTED; the bought wing is the dearest option on the surface)
- research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md (no study compares hedged and naked put-writing after costs; in PPUT 1986-2018 a monthly 5% wing cost about 3.2 points a year and halved the worst month, gross; Cboe's strategy indexes are paid and bar AI use, so no backtest exists or will)
memory_checked: [O01, O02, H010, H021, H033]
registered: '2026-12-11'
---

## Why this card exists

The owner, 2026-12-11: option selling "is only good if you model the tail, else you'll get polarized" (as relayed; most
likely "pulverized"). His live
cards O01 and O02 sell naked puts: their tail is uncapped. This card is the tail modelled in the most direct way, a
bought wing that caps each week's loss, judged the way the lab can judge options honestly: forward, on real quotes,
beside O01 in the same weeks. There is no free history of option prices (Cboe's indexes are paid and their terms
bar AI use), so there is no backtest; the card H040 tests a related idea on a model, and says what a model cannot
show. This card is what would.

## What it would measure, and how fast

- **Fast (weeks):** the wing's real cost on real quotes: the premium given up, the spreads paid on two legs, the
  fills against real trades (O01's fill check on both legs).
- **Only when one comes:** the tail. In a week like 2020-03 or 2008-10 a naked put loses up to the whole fall below
  the strike; this spread loses at most 5% of the strike less the credit. A forward test may run years before such a
  week.
- **Proof** (t of 3.64 at a yearly checkpoint) is out of reach for years, as for O01. It stays UNPROVEN until then.

## Rules: O01's, except these

**Legs.** At each sale (O01 rule 3, step 2) the book sells n puts at O01's strike (rule 4, moneyness 0) **and buys
n puts** of the same expiry at the **wing strike**: the highest listed strike at or below reference price x (1 -
wing_moneyness). If no listed strike lies within 1% below that target, or the wing's quote is not usable, nothing
is sold (fail closed, O01 rule 11): the book never holds a naked put.

**Fills.** The sold put at its bid and the bought wing at its ask (O01 rule 7's usable-quote tests apply to each
leg; for the wing the size test is on the ask side). Fees: Alpaca's, per contract, on both legs.

**Close-out.** At 15:45 on the expiry session (O01 rule 3, step 1) both legs are closed: the sold put bought back at
its ask, the wing sold at its bid. If the wing's bid is zero, the wing expires; if either leg's quote is unusable the
book follows O01 rule 10 for both legs together, never closing one leg alone.

**Capital.** As O01 rule 6: n = the whole part of cash / (100 x the sold strike), fully cash-secured at the sold
strike. So the book uses the same capital as O01, and differs from it only by the wing; a real spread needs only the
width as collateral, which the card does not use (it keeps O01's comparison clean).

**Control.** As O01's coin-flip twin: SPY at the position's delta, here the sold put's delta minus the wing's, plus
T-bills, re-set at each decision.

**Kill rules.** O01's A, C, E, F and X as written. K (costs): the threshold doubled, because two legs trade.

**Messages.** Every message says PAPER, SHADOW and UNPROVEN, as O01's.

## Prediction

Against its control, the spread's lead per cycle is positive (the forward test's t at a checkpoint at or above
3.64, the neighbours agreeing). Against O01 in the same weeks (description only, not a gate): a smaller average
premium, a smaller worst week, and a smaller worst drawdown.

## Neighbours (four, declared now)

1. Wing 3% below. 2. Wing 10% below. 3. The monthly spread on O01 neighbour 3's calendar. 4. The one-session spread
on O02's calendar. Each its own silent shadow book of $100,000 with its own control; never used to pick a winner.

## Why it may fail

- The wing is the dearest option on the surface (Coval and Shumway; Chambers et al.): over most weeks it costs more
  than it pays back, so the spread may trail its control in every calm stretch.
- The variance premium in traded index puts shrank after about 2012 (Dew-Becker and Giglio 2025).
- Free quotes are altered; two legs double the exposure to that noise.

## Order of work (none of it in the sprint that wrote this card)

The options bot has no code for a bought leg. A session the owner watches would: write the code and its tests (as
the options bot was built: SPEC, builder, blind tester, review), add the book to `config/optionsbot.yaml`, and start
it in shadow on his yes. Until then this card waits, registered, with no data opened.
