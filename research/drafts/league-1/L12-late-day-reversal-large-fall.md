---
id: L12
title: Own SPY in the last half hour after a large fall from yesterday's close to 15:30
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: late_day_reversal_large_fall
params:
  symbol: SPY
  move_mult: 1.0
  lookback_sessions: 20
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2025-01-01'
neighbors:
- label: fall of at least half a daily standard deviation
  params:
    move_mult: 0.5
- label: IWM
  params:
    symbol: IWM
sources:
- Baltussen, Da & Soebhag, "End-of-Day Reversal", SSRN 5039009, working paper (abstract and summaries)
- Vidovich & Zerjal (Nov 2026), arXiv 2611.09286, preprint (abstract plus secondary summary)
- Baltussen, Da, Lammers & Martens (2021), JFE 142(1) (evidence against)
- Nagel (2012), RFS 25(7)
---

## Why this draft exists
"Late-day reversal at index level", the opposite bet to L11. On a large down day two documented stories collide:
dip-buying into the close (reversal) and hedging flows that sell into the close (continuation). The contest shows
which one SPY follows now.

## Originality
Transplant. The end-of-day reversal is documented in single stocks, carried mainly by the day's losers. This card
moves the losers' leg to the index fund itself, on days the whole market is a loser.

## Mechanism
Who is on the other side: per Baltussen, Da and Soebhag, retail investors buy the dip near the close and short
sellers cover before the night. At index level, intermediaries who absorbed the day's selling are paid to hold it
overnight, so prices firm into the close (Nagel 2012: liquidity provision pays most when markets fall). Against
it: leveraged ETFs and short-gamma dealers must sell into the close after a fall (Baltussen et al. 2021), which is
the opposite flow.

## Prediction
When SPY's return from the previous close to 15:30 is at most minus one standard deviation of its last 20 daily
returns, SPY held from 15:30 to the last trade earns more, net of costs, than SPY held in the last half hour on
random days of the same year.

## Rules
The same terms, inputs and handling as L11, with the sign reversed:
- sigmaD[d]: the standard deviation (dividing by n) of the previous 20 daily returns R[d'] = (1 + overnight[d']) x
  L[d'] / o[d', f'] - 1.
- Signal: r = P[359] / C0 - 1, with C0 = o[f] / (1 + overnight[d]).
- Holding: if r <= -`move_mult` x sigmaD[d], weight 1 in minutes 360 to 389 (bought at the first price of minute
  360, sold at the last traded price). Otherwise flat.
- Last usable minute: 359. The holding during minute m uses bars of minutes 0 to m-1 only.
- One trade a day at most. No trade on early-close days. No trade if overnight[d] is missing or fewer than 15 of
  the 20 earlier daily returns are known.
- Position size: 100% of capital while held.

## When each input is known
sigmaD: before the open. C0: from 09:31. P[359]: at 15:30, one minute before the order.

## Coin-flip twin
`day_shuffle`: the same number of "held 15:30 to the close" days, dealt at random within each year. What it
randomises: the days. It asks whether large down days have a better last half hour than random days.

## Baseline parameters and why
The same as L11, so the two drafts are exact mirrors on opposite days: one daily standard deviation from the last
20 sessions, measured from the previous close to 15:30. IWM is the neighbour because the end-of-day reversal is
stronger outside the largest names (Vidovich and Zerjal).

## Expected trades and costs
About 0.15 round trips a day (my estimate). At 1.3 bp (IWM about 1.4), about 0.5% of capital a year.

Is the published gross edge larger? Unknown at index level. In stocks the long-short effect is about 3 bp a day
gross; the feasibility bar is about 3.9 bp a trade.

## Why it may fail
- Notes' verdict on the end-of-day reversal: WEAKENED, and weakest in the largest, most traded names; SPY is the
  most traded security there is. At index level the hedging literature predicts the opposite sign.
- Large down days cluster in crises; a few sessions in 2018, 2020 may decide the result.
- Registry: H008 (buy SPY after a sharp three-day fall) and H020 (after a high-volume down day) were REJECTED on
  daily bars. This draft holds a different segment (the last half hour of the same day) for a different reason
  (end-of-day flows), so it is not H008 with a filter. But "buy SPY after it fell" has failed twice in this lab.
- Crowding: "buy the close on a red day" is common retail lore.

## t hurdle
3.0. A transplant from single stocks to the index.

## Tombstone
Kill rules from the bootstrap. Review after any trade losing more than 1.5% in the last half hour.

## Sources note
Baltussen-Da-Soebhag and Vidovich-Zerjal are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (2b);
Baltussen et al. (2021) and Nagel in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entries
2 and 5). `post_publication_from` follows the end-of-day paper's 1993-2024 sample.
