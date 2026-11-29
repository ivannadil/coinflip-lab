---
id: L16
title: Own SPY in the last half hour after an up first half hour, only on unusually volatile mornings
family: options_hedging
status: DRAFT
novelty: conditional
engine: intraday
strategy: first_half_hour_momentum_volatile
params:
  symbol: SPY
  vol_ratio: 1.5
  lookback_sessions: 20
  measure: volatility
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2014-01-01'
neighbors:
- label: unusual volume instead of unusual volatility
  params:
    measure: volume
- label: ratio 2.0
  params:
    vol_ratio: 2.0
sources:
- Gao, Han, Li & Zhou (2018), JFE 129(2) (abstract; the low-volatility snippet is UNVERIFIED)
- Li, Sakkas & Urquhart (2022), JFM 57 (abstract)
- Jin, Kearney, Li & Yang (2020), J. Futures Markets 40(4) (abstract)
- Yang (2021), China Finance Rev. Int. 12(1) (abstract)
- Huddleston, Liu & Stentoft (2023), J. Financial Econometrics 21(2) (abstract)
- Rosa (2022), J. Futures Markets 42(12)
- Lundstrom (2013, rev. 2017), Umea working paper (abstract)
- Temperance (Nov 2026), Substack, PRACTITIONER
---

## Why this draft exists
"Depending on the situation": the notes say high volatility is the one situation with consistent support across
papers, markets and decades. This draft is L01 with that situation fixed in advance, written at the same time as
L01, before any run. It is not a filter added after seeing L01.

## Originality
A conditional refinement. Gao et al. report the first-to-last half-hour effect is stronger on high-volatility days;
Li, Sakkas and Urquhart, Jin et al. and Huddleston et al. report the same in other markets. Rosa (2022) finds the
only high-predictability stretch in 2014-2020 was March to December 2020, a volatile period.

## Mechanism
The same flows as L01 (late rebalancers and hedgers trading in the morning's direction). On a volatile morning
those flows are larger, and liquidity providers are more stretched, so less of the flow is absorbed before the
close. Why it would persist: hedging needs grow with volatility by construction.

## Prediction
When SPY's return from the previous close to 10:00 is positive and its realised volatility in the first half hour
is at least 1.5 times its median of the last 20 sessions, SPY held from 15:30 to the last trade earns more, net of
costs, than SPY held in the last half hour on random days of the same year.

## Rules
Everything as in L01 (the signal r1 = P[29] / C0 - 1, the holding in minutes 360 to 389, no trade on early-close
days, no trade if overnight[d] is missing or there is no trade by minute 29, 100% of capital), plus one condition
computed from minutes 0 to 29:
- `measure` volatility: RV[d] = the square root of the sum over k = 1 to 29 of ln(P[k] / P[k-1])^2. The
  condition is RV[d] >= `vol_ratio` x the median of RV over the previous 20 full-length sessions.
- `measure` volume: VOL[d] = the sum of v[0..29]; the condition is VOL[d] >= `vol_ratio` x the median of VOL over
  the previous 20 full-length sessions.
- Hold only if r1 > 0 and the condition holds.
- Last usable minute: 29 for every input. The order at 360 uses nothing later than 359.
- Missing data: the median needs at least 15 of the 20 earlier sessions; no trade otherwise.

RV leaves out the overnight move and the first minute's open-to-close, so it measures how rough the morning was,
not the size of the gap.

## When each input is known
At 10:00, as in L01. The 20-session medians: before the open.

## Coin-flip twin
`day_shuffle`: the same number of "held 15:30 to the close" days, dealt at random within each year. What it
randomises: the days. Note that volatile days cluster in a few months; within-year shuffling keeps twins in the
same years but not the same weeks, so a year with one volatile month gives twins an easier comparison. The report
should show the result by year.

## Baseline parameters and why
- Realised volatility of the first half hour: the notes' strongest documented situation, measurable from the
  same 30 minutes as the signal.
- 1.5 times the 20-session median: "half again as much as normal", the same plain setting H020 used for volume,
  chosen before any return was seen. The median ignores one wild day.
- Volume as the neighbour: Gao et al., Jin et al. and Yang also report a stronger effect on high-volume days.

## Expected trades and costs
About 0.1 round trips a day (a volatile morning on perhaps one day in five, up on about half of those; my
estimate). At 1.3 bp, about 0.1 x 252 x 1.3 = 0.3% of capital a year.

Is the published gross edge larger? Unknown at this threshold. Temperance's 2008 alone (a volatile year) had an R²
of 7.0%, against 1.39% over 2000 to 2019; the size of the move is not given.

## Why it may fail
- Every volatility split in the notes is the original authors' own in-sample split. The notes found no
  independent out-of-sample test of any of them as a filter.
- The unconditional effect is DEAD in US ETFs after 2013 (see L01). A condition cannot rescue an effect that is
  gone; it can only find where a remnant lives.
- Volatile mornings cluster in crises (2018, 2020); a handful of weeks may decide the result.
- Crowding: as L01.
- Registry: H006 (FOMC day only when VIX is high) was REJECTED; that is a different effect with a volatility
  condition. Correlated with L01 and L11 (the same holding window).

## t hurdle
3.0. The threshold is ours.

## Tombstone
As L01. Also retire if the live share of days meeting the condition is below half or above double the backtest
share over a year (a sign the morning's volatility means something different now).

## Sources note
All items are in `research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (topics 1a, 2 and 4) and
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (topic 1). `post_publication_from` is the first
date after Gao et al.'s 1993-2013 sample.
