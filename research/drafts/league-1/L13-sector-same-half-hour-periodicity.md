---
id: L13
title: In each half hour, own the sector fund that has done best in that same half hour over the last 20 sessions
family: intraday_periodicity
status: DRAFT
novelty: transplant
engine: intraday
strategy: sector_same_slot_periodicity
params:
  lookback_sessions: 20
  skip_first_slot: false
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2006-01-01'
neighbors:
- label: yesterday's same half hour only (one-day lag)
  params:
    lookback_sessions: 1
- label: skip the first half hour (flat 09:30 to 10:00)
  params:
    skip_first_slot: true
sources:
- Heston, Korajczyk & Sadka (2010), JF 65(4) (full text)
- Haendler, Heston, Korajczyk & Sadka (2025), Kellogg working paper (abstract)
- Murphy & Thirumalai (2017), JFR 40(4) (abstract)
- Bogousslavsky (2016), JF 71(6) (abstract)
---

## Why this draft exists
"Same-time-of-day continuation across the sector funds" is on the owner's list, and it is the one draft that
trades about every half hour, the frequency he asked for. The pattern is ALIVE in the literature; the authors'
own cost table says it does not pay after spreads. It is in the league to show that difference.

## Originality
Transplant. Heston, Korajczyk and Sadka document that a stock's return in a given half hour continues in the
same half hour on later days, for about 40 days, in NYSE stocks 2001 to 2005. This card moves it to the nine
sector funds and holds only the best one, long-only.

## Mechanism
Who is on the other side: institutions that trade the same amount at the same time each day for many days (VWAP
schedules at the open, market-on-close at the close), per Heston et al., Haendler et al. and Murphy and
Thirumalai. Their predictable flow pushes the same half hour the same way day after day. Liquidity providers
trade against it and are paid only part of the pressure. Why it would persist: large orders are worked over days
on fixed schedules (Bogousslavsky 2016's infrequent rebalancing).

## Prediction
The sector fund with the highest average return in a given half hour over the last 20 sessions, held during that
half hour today, earns more, net of costs, than the same day-patterns of holdings placed on other days of the
same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P_i[m] is fund i's last traded
price at the end of minute m. Universe: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY.

Slots: s = 0 to 12, slot s covering minutes 30s to 30s + 29. The return of fund i in slot s on an earlier day d':
rho[d', s, i] = P_i[d', 29] / o_i[d', 0] - 1 for s = 0, and P_i[d', 30s + 29] / P_i[d', 30s - 1] - 1 for s >= 1.
The overnight move is excluded, as in Heston et al.

Score: S[d, s, i] = the average of rho[d', s, i] over the previous `lookback_sessions` (20) full-length sessions.

Holding: in every minute of slot s on day d, weight 1 in the fund with the highest S[d, s, i] (ties: first in the
list). With `skip_first_slot`, slot 0 is flat.

- All scores use earlier days only, so the day's whole schedule is fixed before the open. The holding for minute
  m uses nothing from day d at all, which the information rule allows.
- When the chosen fund is the same in consecutive slots, it is simply held on (one trade, no cost). When it
  changes, the old fund is sold and the new one bought at the first price of the slot's first minute.
- The last slot's fund is sold at the session's last traded price.

Early-close days: no trade. Early-close sessions are skipped in the 20-session window.

Missing data: a fund is not ranked in slot s unless at least 15 of the 20 earlier sessions give a value of rho.
If no fund can be ranked, the slot is flat. Minutes without a trade are bridged by `px`.

Position size: 100% of capital in the chosen fund in every slot.

## When each input is known
Every score: before the open of day d. Nothing from day d is used.

## Coin-flip twin
`day_shuffle`. Each day's whole schedule (which fund in which half hour) is dealt to a random full session of the
same year. Twins hold the same funds in the same half hours, make the same number of switches and pay the same
costs. What it randomises: the day the schedule meets. It asks whether the schedule chosen from the 20 sessions
just before a day beats a schedule chosen for another day of the year.

Why not `time_shift`, which would test "the same time of day" more directly: this rule is invested all day, and
rotating its pattern splits a holding at the day's end, so each twin would pay an extra round trip a day (see the
README). At a cost close to the size of the edge, that would bias the test toward the strategy. `day_shuffle` keeps
costs equal. Its weakness: schedules from nearby days are similar, so twins are partly informed and the test is
conservative.

## Baseline parameters and why
- 20 sessions: Heston et al. find the effect significant at daily lags for about 40 days and strongest in the
  first weeks; averaging the last 20 uses only lags inside that span and reduces noise.
- All 13 half hours: the effect is strongest in the first and last half hours (Heston et al.), so leaving them out
  would drop the documented part. The first half hour is the neighbour because spreads are widest then.
- One-day lag as the other neighbour: Heston et al.'s headline single-lag result (3.01 bp per half hour, winner
  minus loser decile).
- One fund of nine: the long-only analogue of the winner decile.

## Expected trades and costs
Up to 13 holdings a day; with repeats merged, perhaps 8 to 12 round trips a day (my estimate; not counted). At
about 2.5 bp a sector round trip, about 8 x 252 x 2.5 = 50% to 12 x 252 x 2.5 = 76% of capital a year.

Is the published gross edge larger? No. Heston et al. report 1 to 3 bp per half hour in medium and large stocks
for a winner-minus-loser decile, and negative results in every size group once spreads are paid. A long-only top
fund of nine would earn less than a decile spread. The feasibility rule wants about 7.5 bp a trade. This draft
fails the feasibility rule by a wide margin; it is in the league to show what trading every half hour costs.

## Why it may fail
- Notes' verdict: ALIVE as a pattern, not tradable alone after costs, by the authors' own cost table. Its
  documented use is execution timing.
- Sector funds are not stocks: their flows include hedging and creations, and their periodicity is untested.
- Registry: H009 (hold the three strongest sector funds before month-end, daily) was REJECTED. Different horizon.
- Crowding: well known to execution desks; nothing to sell to retail.

## t hurdle
3.0. A transplant.

## Tombstone
Kill rules from the bootstrap. Retire if live round trips exceed 1.5 times the backtest rate over 20 sessions.

## Sources note
All items are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (2a) and
`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 4). Heston et al. were read in full on
ar5iv. `post_publication_from` is the first date after their 2001-2005 sample.
