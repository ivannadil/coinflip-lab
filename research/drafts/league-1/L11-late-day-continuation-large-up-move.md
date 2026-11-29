---
id: L11
title: Own SPY in the last half hour after a large rise from yesterday's close to 15:30
family: options_hedging
status: DRAFT
novelty: conditional
engine: intraday
strategy: late_day_continuation_large_move
params:
  symbol: SPY
  move_mult: 1.0
  lookback_sessions: 20
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2021-01-01'
neighbors:
- label: rise of at least half a daily standard deviation
  params:
    move_mult: 0.5
- label: QQQ
  params:
    symbol: QQQ
sources:
- Baltussen, Da, Lammers & Martens (2021), JFE 142(1)
- Barbon, Beckmeyer, Buraschi & Moerke (2022), SSRN 3925725, working paper
- Gao, Han, Li & Zhou (2018), JFE 129(2) (abstract)
- Temperance (Nov 2026), Substack, PRACTITIONER
- FirmTape (Aug 2026), DEV Community, PRACTITIONER
- Vortex Capital Group (Jul 2026), PRACTITIONER
- Adams et al. (2026), working paper
---

## Why this draft exists
"Late-day continuation at index level", with the situation the notes support most consistently fixed in
advance: a large move. It is the hedging-flow bet; L12 is its opposite (a reversal bet) on large down days.

## Originality
A conditional refinement. Baltussen et al. find market intraday momentum in 60+ futures and tie it to hedging by
option dealers who are short gamma and by leveraged ETFs. Their hedging trades are proportional to the size of
the day's move, so the mechanism says the effect should be concentrated on days with large moves. The card
tests only those days, long side.

## Mechanism
Who is on the other side: leveraged and inverse ETFs must rebalance near the close by an amount proportional to
the day's return, buying after up days; dealers short gamma must buy as prices rise. Both are forced, scheduled
and price-insensitive. Liquidity providers sell to them in the last half hour at a premium. Why it would persist:
leveraged-ETF rebalancing is in the funds' prospectus. Why it may have faded: Barbon et al. find the
leveraged-ETF channel declined, and Adams et al. (2026) find 0DTE positioning now dampens late moves.

## Prediction
When SPY's return from the previous close to 15:30 is at least one standard deviation of its last 20 daily
returns, SPY held from 15:30 to the last trade earns more, net of costs, than SPY held in the last half hour on
random days of the same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first price
of minute m. C0 = o[f] / (1 + overnight[d]).

sigmaD[d]: the standard deviation (dividing by n) of the previous `lookback_sessions` (20) daily close-to-close
returns, each computed as R[d'] = (1 + overnight[d']) x L[d'] / o[d', f'] - 1 (night times day, on each day's own
price scale). Early-close sessions count here: a daily return is a daily return.

- Signal: r = P[359] / C0 - 1 (the previous close to 15:30).
- Holding: if r >= `move_mult` x sigmaD[d], weight 1 in minutes 360 to 389. Otherwise flat.
- Last usable minute: 359.
- Repeats: one trade a day.

Early-close days: no trade.

Missing data: no trade if overnight[d] is missing or fewer than 15 of the 20 earlier daily returns are known.

Position size: 100% of capital while held.

## When each input is known
sigmaD: before the open. C0: from 09:31. P[359]: at 15:30, one minute before the order.

## Coin-flip twin
`day_shuffle`. The "held 15:30 to the close" pattern is dealt to random full sessions of the same year, as many
as the strategy used. What it randomises: which days are held. It asks whether large up days have a better last
half hour than random days. It does not credit the strategy for any general last-half-hour drift.

## Baseline parameters and why
- From the previous close to 15:30: the hedging amount depends on the whole day's return, overnight included
  (leveraged ETFs reset to the previous close).
- One daily standard deviation: "large" relative to the market's own recent days; the hedging need grows with
  the size of the move, so the threshold names the days the mechanism points to.
- 20 sessions: about a month.
- Neighbours: a looser threshold, and QQQ, where leveraged-fund assets are large.

## Expected trades and costs
About 0.15 round trips a day (SPY is up more than one standard deviation by 15:30 on roughly one day in six or
seven; my estimate). At 1.3 bp, about 0.15 x 252 x 1.3 = 0.5% of capital a year.

Is the published gross edge larger? Unknown at this threshold. The mean absolute last-half-hour move in SPY was
about 20 bp in 2000-2019 (Temperance), so a modest continuation would clear the 3.9 bp feasibility bar. FirmTape
finds the rest-of-day slope into the last 30 minutes at +0.006 (t = 0.6) since 2022, which would not.

## Why it may fail
- Notes' verdict on the hedging channel: WEAKENED; on unconditional market intraday momentum in US ETFs after
  2013: DEAD. The 15:00-15:30 into the close cell flipped from t = +5.4 (2021-22) to -0.2 (2023-26) (Vortex).
- FirmTape finds continuation only on short-gamma closes measured with its own proprietary book; a public gamma
  measure shows nothing. A large move is a weak stand-in for dealer gamma.
- Crowding: leveraged-ETF rebalancing flows are well known and pre-positioned for.
- Registry: H010 (option-expiration week, a hedging story) was REJECTED on daily bars. Shares the holding window
  of L01 and L16, so the three are correlated trials.

## t hurdle
3.0. The threshold and long-only form are ours.

## Tombstone
Kill rules from the bootstrap. Review if leveraged-ETF rebalancing rules change (for example, a move to
rebalancing at another time), which would remove the mechanism.

## Sources note
Baltussen et al., Barbon et al. and Adams et al. are in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md`
(entries 1, 2). Gao et al., FirmTape, Temperance and Vortex are in
`research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (1a). `post_publication_from` is the first date
after Baltussen et al.'s 1974-2020 sample.
