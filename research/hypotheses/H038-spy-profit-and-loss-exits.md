---
id: H038
title: Own SPY, but step aside for a month after a 10% gain or a 5% loss from the price paid
family: trend_following
status: CARD
novelty: new
engine: daily
strategy: profit_loss_exits
params:
  symbol: SPY
  take_profit: 0.10
  stop_loss: 0.05
  pause_sessions: 21
'null': shift
t_hurdle: 3.0
benchmarks:
- SPY
post_publication_from: '2005-01-01'
neighbors:
- label: twice as wide (take profit 20%, stop 10%)
  params:
    take_profit: 0.20
    stop_loss: 0.10
- label: half as wide (take profit 5%, stop 2.5%)
  params:
    take_profit: 0.05
    stop_loss: 0.025
- label: one-week pause
  params:
    pause_sessions: 5
- label: one-quarter pause
  params:
    pause_sessions: 63
sources:
- Kaminski & Lo (2014), "When Do Stop-Loss Rules Stop Losses?", Journal of Financial Markets 18:234-254 (abstract and working-paper record; recorded in research/papers/2026-12-04-options-short-dated-buying-and-exits.md, C1)
- Lo & Remorov (2017), "Stop-Loss Strategies with Serial Correlation, Regime Switching, and Transaction Costs", Journal of Financial Markets 34:1-15 (catalog snippet and a secondary summary; same note, C1)
- The lab's note on exits for options (same file, C2 to C3 and the verdict table): take-profit CONTESTED, stop-loss as a source of return DEAD
memory_checked: [H017, H019, H022, H002, H008, L05, O01]
registered: '2026-12-11'
---

## Why this card exists

The owner asked on 2026-12-04 to sell "when theres a profit, or when the loss is only going to get worse", and the
status file queued it for this sprint (Next 0a): take-profit and cut-loss exits on fund data, judged against
coin-flip twins on the long fund history under the gates as written. His exits already run live on options as O01's
neighbour 4. This card asks the same question of the lab's longest fund history, SPY from 1993.

## Originality and honest prior

New (t hurdle 3.0): the rule is the owner's bracket, not a published rule. What evidence exists points against it:
- **Theory** (Kaminski and Lo): under a random walk a stop always lowers expected return. A stop helps only if losses
  are followed by more losses (momentum at the stop's horizon).
- **Tests:** costed stops lowered returns on US stocks (Lo and Remorov, 1964-2014); stops as a source of return are
  DEAD in the lab's options note; take-profit has no peer-reviewed test (CONTESTED).
- **The two exits bet on opposite things.** The take-profit bets that gains fade (reversal); the stop bets that
  losses continue (momentum). If SPY had neither, the rule would only hold less of SPY.

So the honest prediction from the evidence is that this rule fails G3 or G8. It is run because the owner asked, and
because a clear answer on 29 years of SPY is worth one trial.

## Mechanism (the owner's)

- **Take profit:** after a run-up of two monthly standard deviations, short-term buyers have pushed the price ahead of
  news, and some of the gain is given back (reversal).
- **Stop:** after a fall of one monthly standard deviation from the price paid, selling begets selling (momentum), so
  "the loss is only going to get worse".
- **Who is on the other side:** whoever buys from a seller who exits after a gain, and whoever sells to a buyer who
  returns after the pause. Neither is forced: there is no structural counterparty, which is why the prior is weak.

Scale (T0, arithmetic, not lab data): SPY's long-run volatility of roughly 15-20% a year is about 4.5-5.5% a month,
so the stop of 5% is about one monthly standard deviation and the take-profit of 10% about two. The gain target is
twice the loss limit, the common two-to-one bracket.

## Prediction

Owning SPY with this bracket and pause earns more, after costs and in excess of T-bills, than the same in-and-out
pattern placed at random times (G3), and more than its stake in SPY explains (G8, alpha t at least 2).

## Rules

Strict timing: every decision is made after a session's close and traded at the next session's opening auction.
Prices are SPY's dividend-adjusted prices (the lab's total-return series), so a dividend counts as gain.

1. **Start.** The first decision is made after the close of the test's first session (SPY's first, 1993-01-29): the
   slot (100% of capital) buys SPY at the opening auction of the second session. The **price paid** is that
   session's adjusted open.
2. **While held**, after each session's close (the buying session included), compute the gain since the price paid:
   adjusted close / price paid - 1.
   - At or above +10% (take profit), or at or below -5% (stop): sell at the next session's opening auction. If both
     could apply on one close, it is the one that applies to that close's gain; they cannot both apply to one number.
   - Otherwise keep holding.
3. **Pause.** The session whose opening auction sold the position is pause session 1. The slot holds T-bills for 21
   sessions (pause sessions 1 to 21) and buys SPY again at the opening auction of the next session (the 22nd after
   the sale's session counted from 1). The new price paid is that session's adjusted open. The pause depends only on
   the session count, never on prices.
4. Repeat from 2. No other exit, no filter, no size change.

**Returns earned, stated as segments.** For a holding bought at the open of session b and sold at the open of
session s: day[b], every night and day segment from night[b+1] to day[s-1], and night[s] (the night before the
sale is still held: the sale happens at s's open). The pause: the slot is out of SPY (earning cash) for the day
segments of sessions s to s+20 and the night segments of sessions s+1 to s+21, and holds SPY again from day[s+21]
(bought at the open of s+21, the 22nd session counting s as 1).

(Equivalently, with the lab's helper for strict timing: the target decided after the close of t is 1 or 0, and
day[t+1] and night[t+2] carry it. The decisions after the closes of s-1 to s+19 are 0, and after the close of s+20
it is 1.)

**Expected trades** (counted from the rule's positions on 1993-01-29 to 2021-12-31, no return looked at): 83
purchases; 47 take-profit sales, 35 stop sales. About 2.9 purchases a year; out of SPY roughly a quarter of the time.

## Coin-flip twin

The generic one: the same in-and-out pattern shifted by a random number of whole sessions (2,000 twins). It asks
whether leaving SPY right after a 10% gain or a 5% loss beats leaving it for the same lengths of time at random
moments. Costs and the number of trades are the same in every twin.

## Neighbours (four, declared now; each changes one thing)

1. Twice as wide: take profit 20%, stop 10%.
2. Half as wide: take profit 5%, stop 2.5%.
3. A one-week pause (5 sessions).
4. A one-quarter pause (63 sessions).

A take-profit-only or stop-only neighbour is not declared: measured from the price paid, a stop alone almost never
fires once SPY has risen above the price paid (a count on positions found one purchase in 29 years), so it would be
buy-and-hold, not a neighbour.

## Costs, capacity, standing aside

- Costs: the lab's 1.5 bp a side on every purchase and sale (conventions). About 2.9 round trips a year, so costs are
  under 0.1% a year. G4 doubles them.
- Capacity: SPY's opening auction; no limit at the lab's size.
- Standing aside: the pause is the only time out of SPY. Bad or missing data: no order (the live tick fails closed).

## Competing explanations for any result

- **Beta:** out of SPY about a quarter of the time, so lower return and lower risk, with no skill. G8 asks for alpha.
- **A few crashes:** a stop that happened to sell before 2008 or March 2020 could carry the whole result. G5's
  top-year share and the twins answer that.
- **Momentum by another name:** if the stop side works, it is slow trend following (H022's family, rejected here);
  the card's family is trend_following for that reason, so G9 counts the trend trials.

## Why it may fail

- Everything in "Originality and honest prior".
- About 83 trades in 29 years is a small sample for a t of 3.
- Overnight gaps make a stop sell below -5%; the rule takes the next open, whatever it is.

## Tombstone

Kill rules from the bootstrap if it ever goes live. Review if below its coin-flip twins for twelve months running.
Retire if a checkpoint shows the stop side and the take-profit side both losing to their twins.
