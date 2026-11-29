---
id: S09
title: Buy SPY at its first touch of yesterday's low from above; sell after an hour, at a break below the level, or at the close
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: prior_day_low_bounce
params:
  symbol: SPY
  hold_minutes: 60
  last_entry_minute: 329
  stripe_sessions: 20
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2019-01-01'
neighbors:
- label: hold 30 minutes (entries up to 15:30)
  params:
    hold_minutes: 30
    last_entry_minute: 359
- label: QQQ
  params:
    symbol: QQQ
sources:
- Kavajecz & Odders-White (2004), RFS 17(4) (abstract; co-author confirmed by search results only)
- Osler (2000), FRBNY Economic Policy Review 6(2) (abstract)
- Garzarelli, Cristelli, Pompa, Zaccaria & Pietronero (2014), Scientific Reports 4 (full text of the arXiv version)
- Chung & Bellotti (2021), arXiv 2101.07410 (full text, preprint)
- Osler (2003), JF 58(5) (abstract; the risk at a break)
- Marshall, Cahan & Cahan (2008), JEF 15(2) (CXO summary; evidence against)
---

## Why this draft exists
The owner asked for support and resistance, and yesterday's low is the support level every day trader's chart shows.
The notes found no return test of prior-day levels at all. They do record a mechanism: support and resistance levels
are where resting buy and sell orders pile up, and prices tend to stop at levels they turned at before. This draft is
the plainest long-only test of that: buy the first touch of yesterday's low from above.

## Originality
Transplant. The evidence is about where orders sit (Kavajecz and Odders-White: support and resistance levels
coincide with peaks in limit-order depth), about firms' published levels interrupting intraday trends in currencies
(Osler 2000, a hit-rate study), and about bounce statistics at levels the price made itself, in 2002 London stock
ticks and 2018 minute data (Garzarelli et al.; Chung and Bellotti). None is a trading test, and none is on US ETFs.
This draft moves the bounce claim to SPY's previous-day low, and judges it against the same rule at levels nobody
watches.

## Mechanism
- **Who is on the other side:** sellers pushing the price down into a level where buy orders are already resting:
  dip-buyers' limit orders and short sellers' take-profit orders placed at yesterday's low, the number on everyone's
  chart. When the selling meets that depth, the fall stops, at least for a while.
- **The statistics behind it:** at self-made support and resistance levels, the chance that price bounces rather than
  crosses is above one half and rises with the number of earlier bounces (Garzarelli et al., significant at 45 to 90
  seconds; Chung and Bellotti, in minute data, decaying to one half within about 300 to 900 minutes). Yesterday's
  low is a level where the price already turned up once.
- **Why it would persist:** the level is printed on every chart, so the habit of placing orders there renews itself
  every day.
- **The risk:** stop-loss orders cluster just beyond levels (Osler 2003). If the support breaks, sell stops just below
  it can push the price down fast. The rule therefore sells as soon as a minute closes through the level.

## Prediction
When SPY opens above yesterday's low and later trades down to it, SPY bought at the next minute and held for up to 60
minutes, sold at once if a minute closes below the level, earns more, net of costs, than the same rule applied to a
level placed at random away from yesterday's low.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`, version 1.3). Minutes m = 0 (09:30) to 389 (15:59). P[m] is the last
traded price at the end of minute m (`px`). h, l are a minute bar's high and low. The holding during minute m may use
bars of minutes 0 to m-1 only, plus earlier days, and is traded at the first price of minute m. f is today's first
traded minute.

The level and the stripe, known before the open:
- Y: yesterday's low on the minute grid, the lowest l over the minutes of the previous session that have a bar, in
  that session's raw prices.
- R: yesterday's range on the minute grid, the highest h minus Y (used only by the twin).
- gamma: the stripe half-width, the typical one-minute move. It is the average of |P[d', k] - P[d', k-1]| over every
  minute k after the first trade of each of the previous `stripe_sessions` (20) full-length sessions d', in dollars.
  This follows Chung and Bellotti, whose stripe is the series' average absolute price change. It is defined if at
  least 15 of the 20 sessions exist.

Days the rule stands aside (weight 0 all day):
- Early-close sessions.
- Sessions on which the fund goes ex-dividend or a split takes effect (`split_factor` differs from the previous
  session's). On those mornings yesterday's raw prices are not on today's price scale (`CONVENTIONS-INTRADAY.md`,
  section 2: raw prices of different days must not be mixed), so Y would be wrong by about the dividend.
- Days on which Y or gamma is undefined.

Entry:
- The open must be above the stripe: o[f] > Y + gamma, where o[f] is the first traded price today. It is usable from
  minute f+1.
- The first touch is the first minute t >= f whose low l[t] <= Y + gamma.
- If P[t] >= Y - gamma (the touching minute did not close through the level) and t + 1 <= `last_entry_minute` (329),
  the weight is 1 from minute m = t + 1: SPY is bought at the first price of minute m.
- Otherwise there is no trade today.

Exit, whichever comes first:
- A break: at the first minute k > m with P[k-1] < Y - gamma, sell at the first price of minute k.
- Time: sell at the first price of minute m + `hold_minutes` (at most minute 389, inside the session).

One trade a day at most; no re-entry. Position size: 100% of the bot's capital while held.

Last usable minute of each input: t (= m-1) for the entry, k-1 for the break. The open o[f] from minute f+1.

Missing minutes: `px` carries the last traded price; touches use the bars that exist (a minute with no bar cannot
touch). An open position follows its exit rules on the carried price and is sold by the close at the latest.

Dividends. The rule never holds overnight, so it never earns or loses a dividend. It stands aside on ex-dividend
sessions, the only days on which yesterday's raw low is not on today's scale. The daily file's `dividend` column marks
those days (ex-dates are declared before they happen, so the flag is a fact published in advance), but the minute
panel's `known` does not yet carry it; see the README.

## When each input is known
Y and R: after yesterday's close. gamma: before the open. o[f]: at the first trade (about 09:30), usable from the next
minute. Each touch: at the end of its minute, one minute before the order. Each break: one minute before the sale.

## Coin-flip twin
Custom: the same rule at a level nobody watches. Each twin draws a sign s (plus or minus, each with probability one
half) and a fraction u uniformly from 0.2 to 0.8, once for the whole panel. On every day it applies the identical rule
(open above the stripe, first touch, break exit, the same hold, the same stand-aside days) to the level Y' = Y + s x u
x R instead of Y. So twin levels sit between a fifth and four fifths of yesterday's range above or below yesterday's
low, away from yesterday's low and high. 500 twins.

What it randomises: only which level is touched. It keeps the event (a fall from above to a level), the exit rule, the
hold and the costs. It asks whether yesterday's low is special. Twins above the low are touched more often and twins
below it less often; the report shows the twins' trade counts beside the rule's. The report should also show the
`day_shuffle` twin (one more call to the twin test, not a trial).

## Baseline parameters and why
- Yesterday's low: the most common support level on intraday charts; a level with at least one earlier bounce.
- The stripe as one typical one-minute move: Chung and Bellotti's definition of a level's width, measured from the
  market's own recent minutes rather than set by the lab.
- Open above the stripe: only then is the level below the price, which is what "support" means.
- Exit at a minute close below the stripe: a "cross" in Chung and Bellotti's terms, and where Osler's stop orders sit.
- 60 minutes: the bounce edge in minute data fades over hours (Chung and Bellotti); one hour keeps the trade inside
  the window where the statistic is strongest. The neighbour holds 30 minutes.
- Entries up to minute 329 (15:00), so every trade gets its full hour (359 for the 30-minute neighbour).
- 20 sessions for the stripe: about one month, as in the lab's other drafts.
- Neighbours: 30 minutes; and QQQ, a second fund that day traders chart the same way.

## Expected trades and costs
About 0.3 to 0.4 trades a day (SPY opens above yesterday's low and later trades down to it on perhaps a third to
two-fifths of days; my estimate, not counted): about 450 to 600 trades in 2016 to 2021, above the 300 required. A signal
count (prices up to each signal only) must be made before registration. Cost at about 1 to 1.3 bp a round trip
(measured; minutes 0 to 14 cost more): about 0.8% to 1.3% of capital a year.

Is the published gross edge larger? There is no published return at all. The feasibility bar is about 3 to 4 bp a trade.

## Why it may fail
- Notes' verdict: prior-day, prior-week and prior-month levels have no return test anywhere ("no evidence found");
  bounces at self-made levels are ALIVE as a statistic, with no tradability evidence; the depth finding is about where
  liquidity sits, not about returns.
- The bounce statistic decays toward a coin flip within about 300 to 900 minutes in Chung and Bellotti's data, and
  yesterday's low can be older than that by the time it is touched.
- Buying at support is buying where sell stops sit just below (Osler 2003). Breaks fill at the next minute's first
  price; a fast break can gap through the stripe, so a break loses more than the stripe's width.
- Touches cluster on down days, when selling may continue.
- The only intraday SPY test of support-and-resistance rules (Marshall, Cahan and Cahan: 5-minute bars, 2002 to 2003)
  found nothing after data-snooping corrections, before costs.
- The graveyard. "Buy SPY after it fell" has failed repeatedly here: H008, H017, H019 and H020 were REJECTED on daily
  bars (H018 on sectors), and league 1 has L04, L07 and L12 on intraday falls. This draft is not one of them with a
  filter: it buys at a named price level, not after a fall of a given size, and its twin holds the fall-size story
  fixed. But it lives in the same family.
- Crowding: "buy at yesterday's low" is basic day-trading lore.

## t hurdle
3.0. No published effect; a new test.

## Tombstone
Kill rules from the bootstrap (halve size beyond the 95th percentile drawdown, suspend beyond the 99th). Review after any
trade losing more than 1%. Retire if, over 60 live trades, the share of trades that end at a break is more than twice
the backtest share.

## Sources note
Kavajecz-Odders-White, Osler (2000, 2003), Garzarelli et al., Chung-Bellotti and Marshall et al. are in
`research/papers/2026-11-29-support-resistance-and-round-numbers.md` (topics 1, 3, 4 and 5). Kavajecz is also in
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2e). `post_publication_from` is the first date after
Chung and Bellotti's 2018 data, the newest sample behind the mechanism.
