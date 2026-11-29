---
id: L08
title: Buy SPY one minute after a large up opening and hold to the close unless the gap is fully given back
family: intraday_momentum
status: DRAFT
novelty: transplant
engine: intraday
strategy: gap_up_follow
params:
  symbol: SPY
  gap_mult: 1.0
  lookback_sessions: 60
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2017-01-01'
neighbors:
- label: only gaps of at least two standard deviations
  params:
    gap_mult: 2.0
- label: QQQ
  params:
    symbol: QQQ
sources:
- Xiao, Yin & Zhao (2020), JFR 43(3) (introduction only)
- Jiang, Li & Wang (2021), JFE 141(2) (abstract)
- Mesfin (2026), arXiv 2605.04004 (abstract)
- Berkman, Koch, Tuttle & Zhang (2012), JFQA 47(4) (abstract; evidence against)
- Gao, Han, Li & Zhou (2018), JFE 129(2) (abstract)
- Rosa (2022), J. Futures Markets 42(12)
---

## Why this draft exists
"Following a large overnight gap" is on the owner's list. Long-only, the only gap that can be followed is a gap
up. It is the opposite bet to L07, on different days, and the notes give it the weakest support of any draft.

## Originality
Transplant. Xiao et al. find that ETF jumps on unscheduled news continue. The only test of gap continuation as a
rule in the notes is Mesfin's on 5-minute MNQ futures (a short version, +16.5 points gross, t = 1.46, failed year
stability). This card moves the long version to SPY.

## Mechanism
Who is on the other side: traders and funds who sold or stayed out overnight and must buy back after good news.
Unscheduled news moves tend to continue (Xiao et al. for ETFs; Jiang, Li and Wang at a horizon of days), and Gao
et al. find the first half hour, which includes the overnight move, predicts the end of the day. Why it would
persist: slow reaction to information. Against it, Berkman et al. find that overnight gains in stocks reverse
during the day, because attention-driven buyers overpay at the open.

## Prediction
When SPY opens at least one standard deviation of its recent overnight moves above the previous close, SPY held
from 09:31 to the close, sold if it trades back at the previous close, earns more, net of costs, than the same
holding patterns on random days of the same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first price
of minute m. g = overnight[d], not usable at minute 0. C0 = o[f] / (1 + g), yesterday's close on today's scale.

sigmaN[d]: the standard deviation (dividing by n) of overnight[d'] over the previous `lookback_sessions` (60)
sessions; defined if at least 50 are known.

- Entry: if the first traded minute is f = 0 and g >= +`gap_mult` x sigmaN[d], hold from minute 1.
- Stop: for m >= 2, if P[m-1] <= C0 (the whole gap given back), sell at minute m. No re-entry.
- Otherwise hold to the close.
- Repeats: one trade a day at most.
- Last usable minute: overnight[d] and o[0] at minute 1; m-1 for the stop.

Early-close days: no trade.

Missing data: no trade if overnight[d] is missing, sigmaN is undefined, or there is no bar at minute 0.

Position size: 100% of capital while held.

## When each input is known
As in L07: the open and overnight[d] at 09:30, the order at 09:31; sigmaN before the open; the stop price one
minute before each check.

## Coin-flip twin
`day_shuffle`, as in L07. What it randomises: which days the "held from 09:31" patterns land on. It asks whether a
large up open picks days that keep rising, beyond SPY's normal drift at those times of day.

## Baseline parameters and why
- One standard deviation of the last 60 overnight moves: the same yardstick as L07, so the two drafts are mirror
  conditions on different days.
- Stop at yesterday's close: if the whole gap is given back, the "news" story has failed for the day.
- QQQ as neighbour: it gaps more on technology news.

## Expected trades and costs
About 0.1 round trips a day (my estimate, not counted). At 1.3 bp, about 0.1 x 252 x 1.3 = 0.3% of capital a year.

Is the published gross edge larger? There is no published long-side number. Mesfin's short continuation on MNQ was
+16.5 points gross with t = 1.46; it does not translate to SPY basis points.

## Why it may fail
- Notes' verdict: no supporting evidence for gap rules on ETFs (UNVERIFIED / untested). Berkman et al. document
  the opposite (reversal) for overnight gains in stocks, and call buying at the open a hidden cost.
- Rosa (2022): the overnight move's predictive power for the last half hour vanished out of sample.
- Without a news flag, most gaps are a mix of news and noise.
- Crowding: "gap and go" is a day-trading staple.
- Registry: no rejected card is close. H001 and H012 (overnight holding) were rejected; that is a different
  segment.

## t hurdle
3.0.

## Tombstone
Kill rules from the bootstrap. Review after any trade losing more than 2%.

## Sources note
Mesfin is in `research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2d); Xiao et al., Jiang-Li-Wang and
Berkman et al. in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (topics 3 and 4); Gao et al. and
Rosa in `research/papers/2026-11-28-half-hour-horizons-and-conditions.md`. `post_publication_from` is the first
date after Xiao et al.'s 2002-2016 sample, the peer-reviewed source of the continuation mechanism.
