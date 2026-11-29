---
id: L01
title: Own SPY in the last half hour when the first half hour (from the previous close) was up
family: options_hedging
status: DRAFT
novelty: decay
engine: intraday
strategy: first_half_hour_momentum
params:
  symbol: SPY
  signal_end_minute: 29
  hold_minutes: 30
  combine_twelfth: false
'null': day_shuffle
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2014-01-01'
neighbors:
- label: also require the twelfth half hour (15:00 to 15:30) to be up
  params:
    combine_twelfth: true
- label: IWM
  params:
    symbol: IWM
sources:
- Gao, Han, Li & Zhou (2018), JFE 129(2) (abstract; R-squared and cost figures UNVERIFIED, versions conflict)
- Temperance (Nov 2026), Substack, PRACTITIONER
- Garcia Arano / Dead Signals Lab (Sept 2026), Substack, PRACTITIONER
- FirmTape (Aug 2026), DEV Community, PRACTITIONER
- Vortex Capital Group (Jul 2026), firm page, PRACTITIONER
- Rosa (2022), J. Futures Markets 42(12)
- Li, Sakkas & Urquhart (2022), JFM 57
- Adams, Dim, Eraker, Fontaine, Ornthanalai & Vilkov (2026), working paper
---

## Why this draft exists
This is the best-known intraday effect in the notes, and the lab already parked it as H015, a stub card with no
rules ("blocked on minute bars"). This draft is the full rule set H015 would need. If the owner adopts it, it
should replace H015's stub under H015's id, not take a new id. It is in the league as the reference entrant:
the effect is famous, peer-reviewed, and the notes say it has died in US data since about 2013.

## Originality
What remains of a published effect after decay. Gao et al. (2018) find that the return from the previous close
to 10:00 predicts the last half hour in SPY, 1993 to 2013. Every pre-lockbox session here (2016 to 2021) is
after their sample. The card tests the long half only, because the lab cannot short.

## Mechanism
Who is on the other side, per Gao et al.: investors who rebalance late in the day and traders who become
informed late. They trade near the close in the direction of the morning's move. A second story (Baltussen et
al., in the 2026-11-21 note, entry 2): option dealers who are short gamma, and leveraged ETFs, must buy into
rallies near the close. Why they would persist: these are mechanical hedging and rebalancing flows that do not
care about price.

Why it may have stopped: since 2022 same-day (0DTE) options expire every weekday, and dealers' positioning in
them appears to dampen late-day moves (Adams et al. 2026).

## Prediction
When SPY's return from the previous close to 10:00 is positive, SPY held from 15:30 to the last trade of the
session earns more, net of costs, than SPY held over the same half hour on randomly chosen days of the same
year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minute m runs from 0 (the bar starting 09:30) to 389 (the bar
starting 15:59). P[m] is SPY's last traded price at the end of minute m (`px`). The holding during minute m may
use bars of minutes 0 to m-1 only, and is traded at the first price of minute m. C0, yesterday's close on
today's price scale, is o[f] / (1 + overnight[d]), where f is the first minute of the day with a trade. C0 is
usable from minute f+1 on, never at minute 0.

Signal: r1 = P[29] / C0 - 1. This is the move from the previous close to the end of the 09:59 bar (10:00). It
includes the overnight gap, as in Gao et al.

Holding: if r1 > 0, the weight is 1 in minutes 360 to 389 (15:30 to 15:59) and 0 at every other minute. The
fund is bought at the first price of minute 360 and sold at the session's last traded price. If r1 <= 0, no
trade that day.

Neighbour `combine_twelfth`: also compute r12 = P[359] / P[329] - 1 (15:00 to 15:30). Hold only if r1 > 0 and
r12 > 0. Gao et al. report that the twelfth half hour adds to the first.

Last usable minute of each input: P[29] (minute 29); overnight[d] (usable from minute 1); for the neighbour,
P[359] (minute 359). The decision for minute 360 therefore uses nothing later than minute 359.

Early-close days (210 minutes): no trade. They are about three a year, their last half hour has an unusual
volume profile, and the generic twin keeps them fixed anyway.

Missing data: if SPY has no trade by minute 29 (f > 29), or overnight[d] is missing, no trade that day. Gaps
inside the day are bridged by `px`, the last traded price.

Repeats: one signal a day at most, so no repeats.

Position size: 100% of the bot's capital in SPY while held; cash otherwise.

## When each input is known
- overnight[d] and the first trade: at the first trade of the day (about 09:30).
- P[29]: at 10:00. The decision is fixed from 10:00 and acted on at 15:30.
- For the neighbour, P[359]: at 15:30, just before the order.

## Coin-flip twin
`day_shuffle`. Within each calendar year the day patterns (held 15:30 to the close, or flat) are dealt to the
full-length sessions in random order. Twins hold SPY in the same half hour, on the same number of days, at the
same cost. What it randomises: which days are held. It asks whether the morning's sign picks better days than
chance. Because the market may drift in the last half hour on all days, beating the twin needs the signal, not
the drift.

## Baseline parameters and why
- Signal window from the previous close to 10:00 (`signal_end_minute` 29): Gao et al.'s definition.
- Threshold 0 (hold when r1 > 0): the published rule trades on the sign. Any other threshold would be ours.
- Hold the last 30 minutes: Gao et al.'s last half hour.
- SPY: the paper's main instrument, and the cheapest fund to trade.
- Neighbours: the twelfth half hour is the paper's own second predictor; IWM is the one fund where the Dead
  Signals replication saw a positive gross effect before 2018.

## Expected trades and costs
About 0.55 round trips a day (SPY rises from the close to 10:00 on somewhat more than half of days; my
estimate, not counted). At about 1.3 bp a round trip (tonight's SPY measurement, 1.2 to 1.4 bp), the cost is
about 0.55 x 252 x 1.3 = 180 bp, about 1.8% of capital a year.

Is the published gross edge larger? Gao et al.'s market-timing return is about 6.5% to 8% a year for a rule that
trades every day (snippet, UNVERIFIED), about 2.6 to 3.2 bp a day (my arithmetic). The lab's feasibility rule
wants three times the round trip, about 3.9 bp. The published edge is at or below that, and that is before the
post-2013 decay.

## Why it may fail
- The notes call it DEAD in US index ETFs after about 2013: flat in 2013 to 2019 (slope t = 0.20, Temperance),
  net negative at 2 bp in SPY, QQQ, IWM and DIA (Dead Signals), flat in SPX 2022 to 2026 (FirmTape), and
  reversed on SPY in 2021 to 2026 (t = -2.3, Vortex). All four are PRACTITIONER. Rosa (2022) finds the overnight
  part vanishes out of sample in futures.
- 0DTE options dampen late moves (Adams et al. 2026). That mostly affects 2022 onward, the lockbox.
- Crowding: the effect is widely written up, and Concretum sells trading tools built on intraday momentum. By
  MASTER-PROMPT section 5 it is assumed competed away until our data says otherwise.
- Long-only keeps only the up-morning half. If the remaining effect is in down mornings, this card misses it.
- The registry: H015 is this idea's parked stub. No rejected card is close. H010 (option-expiration week, a
  hedging story) was rejected on daily bars, which says nothing direct about this rule.
- G1 asks for 10 years of history; minute data starts in 2016. This draft cannot pass G1 as written (see the
  README).

## t hurdle
2.0. The card replicates a published, peer-reviewed effect with the paper's own signal, window and threshold, on
data after the paper's sample. The long-only restriction is the only change. If the lead judges long-only to be
a new rule, the hurdle becomes 3.0.

## Tombstone
Kill rules from the bootstrap (halve size beyond the 95th percentile drawdown, suspend beyond the 99th). Retire
if measured SPY round-trip cost in the last half hour exceeds 1.5 times the model over 60 sessions. Review if a
change in same-day option listings or leveraged-ETF rebalancing practice is announced, since the mechanism rests
on those flows.

## Sources note
Gao et al., Rosa, Li-Sakkas-Urquhart and the four PRACTITIONER re-tests are in
`research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (topic 1a) and
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (topic 1). Adams et al. and Baltussen et al.
are in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 1 and 2). Gao et al. were
read as an abstract only; their sample end (2013) is from the abstract record.
