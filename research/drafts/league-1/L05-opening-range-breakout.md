---
id: L05
title: Own QQQ from 09:35 to the close when its first five minutes closed up, with a stop at the five-minute low
family: intraday_momentum
status: DRAFT
novelty: decay
engine: intraday
strategy: opening_range_breakout
params:
  symbol: QQQ
  range_minutes: 5
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2023-03-01'
neighbors:
- label: SPY
  params:
    symbol: SPY
- label: fifteen-minute opening range
  params:
    range_minutes: 15
sources:
- Zarattini & Aziz (2023/2024), "Can Day Trading Really Be Profitable?", SSRN 4416622, PRACTITIONER
- Concretum, "Improving the Opening Range Breakout Strategy on SPY" (undated), PRACTITIONER, paywalled preview
- Krueger (Sept 2026), MQL5 blog, PRACTITIONER
- Mesfin (2026), arXiv 2605.04004 (abstract)
- Arrabito (Mar 2026), Substack, PRACTITIONER
- Tsai et al. (2019), IEEE Access 7 (abstract; cost figure UNVERIFIED)
- Holmberg, Lonnbark & Lundstrom (2013), FRL 10(1) (abstract)
---

## Why this draft exists
The opening-range breakout is the most-taught day-trading rule and the plan's step 3 names it. The notes rate the
plain version on index funds DEAD after realistic costs; it is in the league so the owner sees that tested.

## Originality
What remains of a published effect after decay. The QQQ paper's sample is January 2016 to February 2023, with
zero slippage and four times leverage. This card is unlevered, long-only, at the lab's cost.

## Mechanism
The claimed story: the first minutes show the day's order-flow imbalance, and institutions keep working that
imbalance through the day (Zarattini and Aziz; Tsai et al. find ORB signals line up with institutional flow in
Taiwan). Who is on the other side: liquidity providers who sell to the early buyers and are run over as the
imbalance continues. Why it would persist: large orders are split over the day by design.

## Prediction
When QQQ's first five-minute bar closes above its open, QQQ held from 09:35 to the close, sold early if it trades
below the five-minute low, earns more, net of costs, than the same holding patterns on random days of the same
year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first
price of minute m. R = `range_minutes` (5).

Opening range: minutes 0 to R-1. Its open is o[0]; its close is P[R-1]; its low is LOW = the minimum of l[j] over
the minutes j <= R-1 that have a bar.

- Entry: if P[R-1] > o[0], hold from minute R (09:35). If P[R-1] <= o[0], no trade today (in the paper that day
  would be a short).
- Stop: for each minute m >= R+1, if holding and P[m-1] < LOW, sell at minute m. No re-entry that day.
- Otherwise hold to the close.
- Repeats: at most one trade a day.
- Last usable minute: R-1 for the entry; m-1 for the stop.

The stop is a rule on the close of a minute bar, filled at the next minute's first price, not a resting stop
order. See the README.

Early-close days: no trade.

Missing data: no trade if minute 0 has no bar (o[0] unknown) or if fewer than R-1 of the first R minutes have a
bar.

Position size: 100% of capital while held. No leverage (the paper uses up to four times).

## When each input is known
o[0], LOW and P[R-1]: at 09:35 (09:45 for the neighbour). The stop uses P[m-1], one minute before the order.

## Coin-flip twin
`day_shuffle`. Each day's pattern (held from 09:35 until its stop or the close, or flat) is dealt to a random full
session of the same year. What it randomises: which day the pattern meets. It asks whether an up first five
minutes picks better days than chance, given the same exposure at the same times of day.

## Baseline parameters and why
- Five minutes: the paper's opening range, and the one the re-testers used.
- Stop at the other side of the range: the paper's stop.
- QQQ: the paper's instrument. SPY is the neighbour because Concretum's own later note tests SPY.
- Fifteen minutes as the second neighbour: a slower range, which pays the opening spread less often.

## Expected trades and costs
About 0.5 round trips a day (up first bars on about half of days; my estimate). At about 1.3 bp a round trip, the
cost is about 1.6% of capital a year.

Is the published gross edge larger? No, by the notes. Krueger: the first-candle edge of about 0.1 R is roughly
what the spread costs. Concretum's own note: the plain rule on SPY over 2008 to 2025 earns a net CAGR of 1.0%
(Sharpe 0.14), which is about 0.8 bp a trade net at about 126 trades a year (my arithmetic). The feasibility rule
wants about 3.9 bp gross a trade. Below.

## Why it may fail
- Notes' verdict: DEAD for the plain ORB on index ETFs, CFDs and futures net of realistic spread and slippage.
  Krueger, Mesfin (0 of 14 signal families passed) and the authors' own later note agree; only a commission-only
  test (Arrabito) is positive.
- The pre-lockbox years are inside the paper's sample.
- Spreads are widest at 09:35; the cost model's single daily cost does not see that.
- Live stops trigger more often than minute-bar backtests show (QuantConnect forum, in the notes).
- Crowding: a staple of trading videos and courses. Assumed competed away.
- Registry: no rejected card is close. L06 is the same rule on a different selection; the two are correlated.

## t hurdle
3.0. Not peer-reviewed in this form; Tsai et al. (peer-reviewed) tested a different ORB on index futures.

## Tombstone
Kill rules from the bootstrap. Retire if measured cost at 09:35 exceeds the model by 1.5 times over 40 trades.

## Sources note
All items are in `research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2a) and
`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 3). Most were read as firm pages,
abstracts or blog posts. `post_publication_from` is the month after the QQQ paper's sample end (February 2023).
