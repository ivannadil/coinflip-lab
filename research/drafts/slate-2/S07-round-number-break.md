---
id: S07
title: Own SPY for an hour after it crosses up through a multiple of $5
family: intraday_momentum
status: DRAFT
novelty: transplant
engine: intraday
strategy: round_number_break
params:
  symbol: SPY
  grid: 5.0
  hold_minutes: 60
  last_entry_minute: 329
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2000-05-01'
neighbors:
- label: multiples of $10 only
  params:
    grid: 10.0
- label: hold 120 minutes (entries up to 14:00)
  params:
    hold_minutes: 120
    last_entry_minute: 269
sources:
- Osler (2003), JF 58(5) (abstract)
- Osler (2005), JIMF 24(2) (NY Fed Staff Report 150 abstract)
- Bhattacharya, Holden & Jacobsen (2012), Management Science 58(2) (abstract)
- Donaldson & Kim (1993), JFQA 28(3) (abstract)
- Cyree, Domian, Louton & Yobaccio (1999), Review of Financial Economics 8(1) (snippet, UNVERIFIED)
- Kavajecz & Odders-White (2004), RFS 17(4) (abstract)
- Webb & Mitchell (2001), J. Futures Markets 21(5) (abstract; partly evidence against)
- Marshall, Cahan & Cahan (2008), JEF 15(2) (CXO summary; evidence against)
- CXO Advisory (2009), PRACTITIONER (evidence against)
- Rif & Utz (2021), QREF 81 (abstract; evidence against)
---

## Why this draft exists
The owner asked for support and resistance. Round numbers are the levels at which the notes find that orders really
cluster. One bank's order book shows two kinds of order there: take-profit orders sit at the round number, a reason
for price to stall; stop-loss orders sit just beyond it, a reason for price to speed up once it breaks through. The
stop-loss effect was the stronger and longer of the two (Osler 2005). This draft tests the break on the side a
long-only account can hold: SPY rising through a round number.

## Originality
Transplant. The order-clustering evidence comes from one bank's currency orders (1999 to 2000) and from US stock
trades in cents; the return evidence for barriers comes from the DJIA in the 1990s. The notes found no peer-reviewed
test on US index levels or index ETFs after 2010. This draft moves the stop-cascade claim to SPY's own price on minute
bars, and judges it against the same rule at levels that are not round.

## Mechanism
- **Where orders sit.** In US stocks, traders who cross the spread buy too much one cent below round numbers and sell
  too much one cent above them, most at whole dollars, then half dollars (Bhattacharya, Holden and Jacobsen, more
  than 100 million trades). Support and resistance levels coincide with peaks in resting limit-order depth (Kavajecz
  and Odders-White). In currency order books, take-profit orders cluster at round numbers and stop-loss orders just
  beyond them, buy stops just above and sell stops just below (Osler 2003).
- **What happens at a break.** Buy stops resting just above a round number, from short sellers' stop-losses and from
  breakout entries, turn into market orders when the price trades through, and push it further. Osler (2005):
  trends are unusually fast when prices reach levels where stop-loss orders cluster, significant over hours but not
  over days. Donaldson and Kim: once a DJIA multiple of 100 is broken, the index moves further than otherwise expected.
  Cyree et al. (snippet): mean returns higher after upward crossings in 5 of 8 indices.
- **Who is on the other side:** the liquidity providers who sell to the triggered stops and are run over by the
  cascade, and the stop orders themselves, placed at prices anyone can predict.
- **Why it would persist:** people put orders at round numbers because they round. Webb and Mitchell find that price
  clustering comes from a preference for certain numbers and a tendency to round: a habit, not a calculation.
- **SPY's own round numbers.** SPY trades near one-tenth of the S&P 500, but the ratio drifts with dividends and fees,
  so a round SPY price is not a round index level (support-resistance note, point 8). Orders placed in SPY reference
  SPY's own price, which is what the minute bars hold. Index levels are not in the lab's data.

## Prediction
When SPY's last traded price crosses up through a multiple of $5 during the session, SPY held for the next 60 minutes
earns more, net of costs, than the same rule earns on a $5 grid placed away from every round number.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`, version 1.3). Minutes m = 0 (the bar starting 09:30) to 389 (the bar
starting 15:59). P[m] is SPY's last traded price at the end of minute m (`px`), in today's raw prices. The holding
during minute m may use bars of minutes 0 to m-1 only, and is traded at the first price of minute m.

Levels. G = k x `grid` dollars for whole numbers k: with grid $5.00, ... 395, 400, 405 .... Only today's prices are
compared with the levels; nothing from earlier days is used.

Cross-up. A level G is crossed up at the end of minute m-1 if P[m-2] < G < P[m-1]: the earlier price strictly below
the level and the later one strictly above it (a print exactly at the level is not a break; the stop orders sit just
beyond it). Both prices must exist, which means at least one trade today before minute m-2 ends. If one minute jumps
through more than one level, each is crossed, but only one trade can result.

Entry. At minute m, for 2 <= m <= `last_entry_minute` (329, the bar starting 15:00): if flat, and a level G was
crossed up at the end of minute m-1, and no earlier trade today was opened by G, the weight is 1 in minutes m to
m + `hold_minutes` - 1 (60). SPY is bought at the first price of minute m and sold at the first price of minute
m + `hold_minutes`, which is at most minute 389, inside the session.

While holding, further crosses change nothing: no added size, no extension, and they do not count as having opened a
trade. After an exit, a later cross-up of a level that has not yet opened a trade today can open a new trade. Each
level opens at most one trade a day.

No stop and no target: a fixed hold. The claim is about the next hour, and a stop would add a setting of the lab's own.

Early-close days: no trade (as for every league draft).

Missing minutes: `px` carries the last traded price across minutes without a trade, and crosses are judged on those
carried prices. A position follows its fixed exit whatever the bars show.

Dividends and splits. No special handling. The levels are in today's raw price, which is what orders in SPY reference,
and the rule never holds overnight, so it never earns or loses a dividend (minute bars are raw;
`CONVENTIONS-INTRADAY.md` sections 1 and 4). If SPY ever splits, the grid would mean something else (see Tombstone).

Position size: 100% of the bot's capital in SPY while held; cash otherwise.

Last usable minute of each input: m-1.

## When each input is known
P[m-2] and P[m-1]: at the end of minute m-1, one minute before the order. The grid is fixed in advance. No earlier
day is used.

## Coin-flip twin
Custom: the same rule on a grid that is not round. Each twin draws one offset c, in whole cents, uniformly from the
offsets between 51 and 449 cents whose distance to the nearest multiple of 50 cents is at least 10 cents (248 possible
offsets). It then runs the identical rule, for the whole panel, on the levels G + c/100. So twin levels sit at least
51 cents from every multiple of $5 and at least 10 cents from every whole or half dollar. For the $10 neighbour, the
offsets run from 51 to 949 cents under the same distance condition. 500 twins.

What it randomises: only how round the levels are. It keeps the event (price rising through a level), the spacing of
the levels, the one-hour hold, the times of day and the costs. It asks whether round levels are special. The twins'
trade counts are reported beside the rule's. The report should also show the `day_shuffle` twin (one more call to the
twin test, not a trial).

## Baseline parameters and why
- Multiples of $5: the most round levels that SPY crosses often enough to test. Roundness ranks whole dollars above
  half dollars (Bhattacharya et al.) and, in currencies, 00 above 50 (Osler, snippet). SPY traded between about $180
  and $475 in 2016 to 2021, so whole dollars were only 0.2% to 0.6% apart and crossed many times a day; multiples of
  $5 were 1% to 3% apart (my arithmetic). Multiples of $10, the neighbour, are rarer and more watched.
- Strictly above the level: the stops sit just beyond the number (Osler 2003).
- 60 minutes: Osler (2005) finds the stop-loss effect significant over hours, not days. One hour is the shortest
  "hours" horizon. The neighbour holds two.
- Entries up to minute 329, so every trade gets its full hour inside the session (269 for the two-hour neighbour).
- SPY: the cheapest fund to trade.

## Expected trades and costs
About 0.3 to 0.5 trades a day: in 2016 to 2021 a $5 level lies inside SPY's daily range on roughly a third to most
days, depending on the price level (my estimate, not counted). That is about 450 to 750 trades in 2016 to 2021, above
the 300 required. The $10 neighbour has about half as many. A signal count (prices up to each signal only) must be
made before registration. Cost at about 1 to 1.3 bp a round trip (measured; minutes 0 to 14 cost more): about 0.8% to
1.6% of capital a year.

Is the published gross edge larger? No size exists for ETFs. The feasibility bar is three round trips, about 3 to 4 bp
a trade. SPY's typical one-hour move is tens of basis points, so a small continuation would clear it; none is
documented.

## Why it may fail
- Notes' verdicts: clustering of orders at round numbers ALIVE, as a fact about where orders sit; take-profit reversal
  and stop-loss acceleration CONTESTED for US ETFs; round-number barriers in index levels CONTESTED, with nothing
  after 2010.
- Osler's order data are one bank, eight months, three currency pairs.
- Webb and Mitchell, the source of the rounding-habit argument above, also find no support for the idea that numbers
  themselves create barriers.
- The barrier papers have method problems (a Benford's-law critique and an autocorrelation critique, both snippets),
  and a practitioner count found S&P 500 closes clustered neither below nor above multiples of 100.
- The only intraday SPY test in the notes (Marshall, Cahan and Cahan: 5-minute bars, 2002 to 2003, 7,846 rules
  including support-resistance and channel-breakout families) found nothing after data-snooping corrections, before
  costs.
- Speed. In Nasdaq-100 stocks about a third of an extreme one-minute drop reverses within the next minute (Rif and
  Utz). A cascade may be over before minute m begins, leaving only the give-back.
- Futures traders watch round S&P 500 levels, which are not SPY's round numbers; their stops sit elsewhere.
- Plain intraday momentum in SPY is DEAD after costs in the notes. The twin separates the level from momentum, but if
  neither exists the rule just pays costs.
- The registry: no rejected card is close. L02, L05 and L08 (league 1) are other momentum entries in SPY or QQQ; their
  daily results are correlated with this one's on the same days.
- Crowding: "round numbers act as magnets" is common trading lore.

## t hurdle
3.0. No published effect on US ETFs; a new test.

## Tombstone
Kill rules from the bootstrap (halve size beyond the 95th percentile drawdown, suspend beyond the 99th). Retire if SPY
splits, because its round numbers would change. Review if the live trade rate over 60 sessions is below half or above
double the backtest rate.

## Sources note
Osler (2003, 2005), Bhattacharya et al., Donaldson-Kim, Cyree et al., Kavajecz-Odders-White, Webb-Mitchell, Marshall
et al. and the CXO count are in `research/papers/2026-11-29-support-resistance-and-round-numbers.md` (topics 1, 2 and
4). Rif and Utz is in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (topic 3). All were read as
abstracts or summaries. `post_publication_from` is the first month after Osler's order data end (April 2000); the
whole minute history lies after it.
