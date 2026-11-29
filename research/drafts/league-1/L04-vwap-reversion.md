---
id: L04
title: Buy SPY when it is well below the session's VWAP and sell when it gets back to VWAP
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: vwap_reversion
params:
  symbol: SPY
  depth_mult: 1.0
  lookback_sessions: 20
  first_entry_minute: 30
  last_entry_minute: 359
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2016-01-04'
neighbors:
- label: enter only twice as far below VWAP
  params:
    depth_mult: 2.0
- label: QQQ
  params:
    symbol: QQQ
sources:
- Heston, Korajczyk & Sadka (2010), JF 65(4) (full text read: previous half-hour reversal, dead after spread)
- Baule, Schlie & Zhou (2025), CESA WP 14 (description page only)
- Kitron & Wengrowicz (2026), arXiv 2608.21888 (abstract)
- Pagani & Zarattini (Feb 2026), Concretum note, PRACTITIONER
- Vlasiuk & Smirnov (2025), arXiv 2511.06177 (abstract)
- Nagel (2012), RFS 25(7)
- Zarattini & Aziz (2023), SSRN 4631351, PRACTITIONER (evidence against)
---

## Why this draft exists
The owner's own mean-reversion idea: buy well below VWAP, sell at VWAP. It is the VWAP form of the band idea he
asked about before (H017), now inside the day.

## Originality
Transplant. The notes found no paper at all on reversion to VWAP. The nearest evidence is short-horizon
reversal as pay for supplying liquidity: the previous half hour reverses slightly in single stocks (Heston et
al.), and reversal in stocks is strongest at about 15 minutes (Baule et al.). This card moves that idea to SPY
and measures "how far it has fallen" against VWAP.

## Mechanism
Who is on the other side: someone selling a large amount quickly, faster than other buyers arrive. The price
dips below where most of today's volume traded. Intermediaries who absorb the selling are paid by a small
rebound once it ends (Nagel 2012; Heston et al.). Why it would persist: urgent sellers exist every day and the
capital to absorb them is limited inside the day.

Why it may not exist in SPY: an index fund has hundreds of constituents and futures that lead it, so a dip is
more often the whole market repricing than one seller pushing.

## Prediction
When SPY trades at least one typical half-hour move below the session VWAP, SPY held from then until it trades
back at VWAP (or the close) earns more, net of costs, than SPY held for the same minutes at other times of the
same day.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first
price of minute m.

VWAP[k] = (sum over minutes j <= k with a bar of ((h[j] + l[j] + c[j]) / 3) x v[j]) / (sum of v[j]).

Typical half-hour move, sigma30[d]: over the previous `lookback_sessions` (20) full-length sessions, the average
of |P[d', 30s + 29] / P[d', 30s - 1] - 1| for s = 1 to 12, and of |P[d', 29] / O[d'] - 1| for s = 0 (13
half-hours a session). Known before the open.

Depth: b[d] = max(`depth_mult` x sigma30[d], 3 x 2 x side[d]), where side[d] is the cost model's cost per side for
SPY on day d. The second term guarantees that the distance back to VWAP is at least three round trips, the lab's
feasibility rule.

For every minute m from `first_entry_minute` (30) to 389:
- Entry, only for m <= `last_entry_minute` (359): if flat and P[m-1] <= VWAP[m-1] x (1 - b[d]), hold from minute m.
- Exit: if holding and P[m-1] >= VWAP[m-1], sell at minute m.
- Otherwise the weight is unchanged. A position still open at the end is sold at the close.
- No stop-loss and no time limit inside the day: "it comes back" is the claim.
- Repeats: after an exit, a new entry is allowed at any later minute up to 359 if the condition holds again. A
  repeat signal while holding changes nothing.
- Last usable minute of every input: m-1. side[d] uses the day's first traded price, known from minute f+1.

Early-close days: no trade.

Missing data: no entry if fewer than 15 of the previous 20 full sessions give sigma30, or if SPY has had fewer
than 27 minutes with a bar in minutes 0 to 29 (a thin VWAP). An open position uses the carried-forward price.

Position size: 100% of capital while held.

## When each input is known
sigma30[d]: before the open. side[d]: after the first trade. VWAP[m-1] and P[m-1]: at the end of minute m-1.

## Coin-flip twin
`time_shift`. Each day's holding pattern is rotated by a random number of minutes within that same day. Twins hold
SPY as many minutes, on the same days, with the same number of trades. What it randomises: the time of day. It
asks whether buying at the moment SPY is far below VWAP beats buying SPY at other moments of the same day.
Because the days are the same, a twin shares the day's overall direction; only the timing is tested.

## Baseline parameters and why
- One typical half-hour move below VWAP (`depth_mult` 1.0): the half hour is the horizon of the only measured
  reversal in the notes (Heston et al.'s lag-1 half-hour reversal), so "well below" is set as one ordinary
  half-hour move. The owner's phrase "well below" is turned into a size the market itself defines.
- 20 sessions: about one month of the market's own recent behaviour, as in the lab's daily cards.
- No entries before minute 30: VWAP rests on too little volume in the first minutes, and spreads are widest then
  (Krause et al., 2026-11-28 scanning note, topic 6).
- No entries after minute 359: fewer than 30 minutes remain for a half-hour reversal.
- Exit at VWAP itself: the owner's rule.

## Expected trades and costs
Roughly 0.3 to 1 round trip a day (my estimate; not counted). At 1.3 bp, about 1.0% to 3.3% of capital a year.

Is the published gross edge larger? There is no published edge. Heston et al.'s half-hour reversal is negative
in every size group after spreads. The 5-minute SPY reversal signal of Pagani and Zarattini has a gross Sharpe
above 2 but is unprofitable net in its authors' own test. The feasibility rule is met only in the sense that
the target is at least three round trips away; whether price gets there is the bet.

## Why it may fail
- No evidence for VWAP reversion at all. The one prominent VWAP paper is a trend rule (L03), which is evidence
  against reversion over its window.
- At 15 minutes only 2.7% of 187 US stocks and ETFs show out-of-sample reversal (Kitron and Wengrowicz). Robust
  tests find intraday returns "rarely autocorrelated" (Li et al.).
- No stop: on a day that keeps falling the trade loses until the close. Losses cluster on crash days.
- The graveyard. H017 (SPY Bollinger band, the owner's daily reversion idea), H018 (sector bands), H008 (buy
  after a sharp fall) and H019 were all REJECTED. This draft is not one of them with a filter: it is a different
  horizon (minutes, flat every night) and a different yardstick (VWAP). But the daily form of "it comes back"
  has failed four times in this lab.
- Crowding: "buy below VWAP" is a staple of day-trading education.

## t hurdle
3.0. No published effect; a new test.

## Tombstone
Kill rules from the bootstrap. Review after any day on which the position loses more than 2%. Retire if the live
share of trades that reach VWAP before the close falls below half of the backtest share over 60 trades.

## Sources note
Heston et al., Baule et al., Kitron-Wengrowicz and Pagani-Zarattini are in
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (topic 1) and
`research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (1b). Vlasiuk-Smirnov and the absence of VWAP
reversion evidence are in `research/papers/2026-11-28-conditional-and-relative-value-reversal.md` (topic 5).
Nagel is in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 5). There is no source
sample to be after, so `post_publication_from` is the first minute-data session and the whole test counts.

## Correction before registration (2026-11-29)
The twin was first declared as `time_shift`. The independent review showed that is unfair to the twins: on
synthetic panels 38 to 51% of this rule's holdings run to the close, and rotating such a day splits them, so
the twins traded 1.33 to 1.40 times as much value as the rule and paid more in costs. The intraday
conventions say a rule that is often invested to the close should use `day_shuffle`, which keeps every
holding intact. The header now says `day_shuffle`. No run had been made.
