---
id: D09
title: Second try for D05. Each session buy the two top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for ten sessions
family: liquidity_provision
status: DRAFT
second_try: true
responds_to: D05
novelty: intersection
engine: stocks
strategy: trading_hours_residual_reversal
params:
  bar_minutes: 30
  component: trading_hours
  signal: residual
  formation_sessions: 5
  hold_sessions: 10
  picks_per_session: 2
  max_positions: 20
  beta_window: 120
  beta_min_sessions: 80
'null': stock_swap
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2020-01-01'
neighbors: []
sources:
- As D05 (research/drafts/league-4/D05-trading-hours-residual-fall.md), unchanged
---

## Why this second try exists (what the corrected round 1 showed)

Written by the lead on 2026-11-29, after round 1 was re-run on the fixed panel (`APPROVED.md`, the panel-bug section)
and before any 2020-2021 result exists. Round 1 (2016-04 to 2019-12, `research/reports/league-4/round1.md`):
- D05's baseline (five-session hold) made 15.6% a year over cash after costs but did not beat its volatility-matched
  twins often enough: p = 0.072. It is not a finalist.
- Its ten-session neighbour (D05.n3, two picks a session, at most 20 positions) made 19.1% a year after costs (17.9% at
  double cost) and beat its matched twins with p = 0.016 (0.004 against unmatched twins); its alpha against SPY was
  +4.2% a year (t 0.92). A neighbour cannot go through on its own.
- The README's first reason for giving D05 no second try ("it shares D01's machinery and its result") was a product of
  the panel bug: on the fixed panel D01 shows nothing (p 0.34 to 0.76 in all five runs) while D05 differs. So D05 takes
  its own second try under the owner's method, one per draft.

## The one big change, and why it is one change

The holding time doubles, from five sessions to ten, with two picks a session instead of four so that the book stays
at 20 positions of 5%: exactly D05.n3's declared settings, nothing else changed. As with D06, the second try is the
round-1 variant that chose better than chance, kept exactly as declared before round 1, so that round 2 is a clean test
of that finding on years it was not found in. No other change is made: anything else would be a setting picked from
round 1's numbers.

## Rules

D05's rules exactly (`D05-trading-hours-residual-fall.md`, section "Rules", and `RECONCILIATION.md`'s D05 items), with
`hold_sessions: 10` and `picks_per_session: 2`: each session's two lowest trading-hours residuals (at most 20 held) are
bought in the closing auction and held ten sessions (renewed for ten more if picked again at their exit close).
Everything else (formation of five sessions to 15:30 with the nights left out, the monthly beta against the sector fund
over 120 sessions with at least 80, eligibility, ties by key name, 1/20 weights, corporate actions, early closes, halts
and the universe) is D05's. The class is `trading_hours_residual_reversal`, already built and tested for D05.n3.

## Coin-flip twin, judging and expected trades

- Twin: `stock_swap`, volatility quintile (conventions 1.4, section 9).
- Judged in round 2 (2020-2021) and, if it holds up there and is audited, in the held-back final (2022 on). Round 1 is
  not evidence for it. Rounds start flat (`APPROVED.md`).
- Expected trades: D05.n3 made 1,750 entries in round 1 (about 470 a year), so about 940 in round 2, above the 300 the
  history rule asks.
- Costs: both sides in the closing auction, about 1.7 bp a round trip on a $100 stock (conventions 1.4); about 0.4% of
  capital a year.

## t hurdle

3.0, as D05: the trading-hours residual is a new combination.

## Why it may fail

As D05. And: of round 1's nineteen runs, the best twin result is the most likely to be luck (its p of 0.016 among 19
runs is about what the best of 19 no-edge rules shows by chance a quarter of the time); round 2 is the test of that.
