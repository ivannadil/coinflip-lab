---
id: L07
title: Buy SPY one minute after a large down opening and hold until the gap is filled or the close
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: gap_down_fade
params:
  symbol: SPY
  gap_mult: 1.0
  lookback_sessions: 60
  exit_on_fill: true
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2009-01-01'
neighbors:
- label: only gaps of at least two standard deviations
  params:
    gap_mult: 2.0
- label: hold to the close, no exit at the fill
  params:
    exit_on_fill: false
sources:
- Berkman, Koch, Tuttle & Zhang (2012), JFQA 47(4) (abstract; sample 1996-2008 from a snippet, UNVERIFIED)
- Mesfin (2026), arXiv 2605.04004 (abstract)
- Lou, Polk & Skouras (2019), JFE 134(1) (abstract)
- Rosa (2022), J. Futures Markets 42(12)
- Xiao, Yin & Zhao (2020), JFR 43(3)
---

## Why this draft exists
"Fading a large overnight gap" is on the owner's list. Long-only, the only gap that can be faded is a gap down.

## Originality
Transplant. Berkman et al. show that overnight moves in stocks reverse during the day (for gains: the open is
too high). This card moves the mirror case, a large overnight loss, to SPY. The notes found no peer-reviewed test
of a gap rule on ETFs (UNVERIFIED as a negative).

## Mechanism
Who is on the other side: holders who sell at the open whatever the price, such as stop orders triggered
overnight, funds that must cut risk after a bad night abroad, and market-on-open sell orders. They push the open
below fair value, and daytime liquidity providers are paid as the price recovers. Xiao et al. find no-news and
scheduled-news jumps in ETFs reverse, and negative jumps reverse more. Why it would persist: overnight risk is
taken at the open by people who did not choose the timing.

## Prediction
When SPY opens at least one standard deviation of its recent overnight moves below the previous close, SPY held
from 09:31 until it trades back at the previous close (or the close) earns more, net of costs, than the same
holding patterns on random days of the same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first
price of minute m. g = overnight[d], the total-return move from the previous close to today's open. It may not
be used at minute 0. C0 = o[f] / (1 + g), yesterday's close on today's scale.

sigmaN[d]: the standard deviation (dividing by n) of overnight[d'] over the previous `lookback_sessions` (60)
sessions. Defined if at least 50 are known.

- Entry: if the first traded minute is f = 0 and g <= -`gap_mult` x sigmaN[d], hold from minute 1 (bought at the
  first price of minute 1).
- Exit (`exit_on_fill` true): for m >= 2, if P[m-1] >= C0, sell at minute m. No re-entry.
- Otherwise hold to the close.
- Repeats: one trade a day at most.
- Last usable minute: overnight[d] and o[0] for the entry (usable at minute 1); m-1 for the exit.

Early-close days: no trade.

Missing data: no trade if overnight[d] is missing, sigmaN is undefined, or SPY has no bar at minute 0.

Position size: 100% of capital while held.

## When each input is known
overnight[d] and o[0]: at the first trade, 09:30. The order goes in at the start of minute 1 (09:31). The
conventions forbid using the open at minute 0, so the first minute's move is missed. sigmaN: before the open.

## Coin-flip twin
`day_shuffle`. Each day's pattern (held from 09:31 until the fill or the close) is dealt to a random full session
of the same year. What it randomises: the day. It asks whether a large down open picks days that recover after
09:31 more than chance.

## Baseline parameters and why
- One standard deviation of the last 60 overnight moves: "large" relative to the market's own recent nights.
  Sixty sessions (about three months) keeps the yardstick steady through a single stormy week.
- Exit at yesterday's close: the gap is "filled". That is the claim of a gap fade.
- Neighbours: a stricter gap (two standard deviations), and holding to the close.

## Expected trades and costs
About 0.1 round trips a day (overnight falls beyond one standard deviation on roughly 10% of days; my estimate,
not counted). At 1.3 bp, about 0.1 x 252 x 1.3 = 0.3% of capital a year.

Is the published gross edge larger? There is no published number for SPY gaps. The feasibility bar is about 3.9 bp
a trade; a one-standard-deviation gap is typically tens of bp, so a partial recovery would clear it.

## Why it may fail
- Notes' verdict on gap rules for ETFs and futures: no supporting evidence, UNVERIFIED and untested. Mesfin's
  gap-fill fade failed on MNQ futures 2021 to 2025.
- At index level the overnight move's link to later intraday returns disappeared out of sample in futures
  (Rosa 2022). Lou, Polk and Skouras's tug of war is a stock-level, long-horizon effect.
- Gaps on real news (unscheduled) are more likely to continue (Xiao et al.); bars cannot tell them apart.
- The registry: H002 (hold SPY overnight after a down day) and H001 (overnight premium) were REJECTED. This draft
  holds a different segment (inside the day, after a down night), so it is not H002 with a filter. But the lab
  has no evidence yet of any SPY reversal effect.
- Crowding: "gap fill" is a staple of trading videos. Assumed competed away.
- The open is when spreads are widest; the first minute's recovery, if any, is lost by rule.

## t hurdle
3.0. A transplant with no published ETF result.

## Tombstone
Kill rules from the bootstrap. Review after any trade losing more than 2%.

## Sources note
Berkman et al. and Lou-Polk-Skouras are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (2c and 4)
and `research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (topic 2). Mesfin is in
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2d). Xiao et al. are in the scanning note, topic 3.
`post_publication_from` is the first date after Berkman et al.'s sample (1996 to 2008, from a snippet).
