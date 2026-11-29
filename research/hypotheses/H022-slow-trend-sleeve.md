---
id: H022
title: Hold each of five asset-class funds only while it is above its ten-month average
family: trend_following
status: CARD
novelty: replication
strategy: monthly_trend_basket
params:
  symbols:
  - SPY
  - EFA
  - EEM
  - IEF
  - GLD
  months: 10
'null': shift
t_hurdle: 2.0
registered: '2026-11-28'
neighbors:
- label: 12-month average
  params:
    months: 12
- label: 8-month average
  params:
    months: 8
- label: four funds (without EEM)
  params:
    symbols:
    - SPY
    - EFA
    - IEF
    - GLD
post_publication_from: '2010-01-01'
sources:
- Moskowitz, Ooi & Pedersen (2012), JFE 104(2)
- Hurst, Ooi & Pedersen (2017), JPM
- Huang, Li, Wang & Zhou (2020), JFE 135(3)
- Faber (2007), Journal of Wealth Management (first page only, see Sources note)
---

## Mechanism
Slow trends: investors react to news gradually and hedgers pay others to take the other side, so an asset
that has been rising over many months tends to keep rising for a while (Moskowitz, Ooi and Pedersen; a
century of evidence in Hurst, Ooi and Pedersen). Huang, Li, Wang and Zhou dispute the evidence asset by
asset. The lab's literature note (`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md`,
entry 6) rates slow trend "alive but weakened".

This card is the lab's reference for a rule that is in the market all month. It is a replication, not an
original edge.

## Prediction
For five funds that stand for five asset classes (US stocks SPY, developed markets EFA, emerging markets EEM,
Treasuries IEF, gold GLD): owning each fund only in the months after it closed above its ten-month average
earns more, after costs, than owning it at other times with the same frequency, and more than its plain
exposure to the five funds explains.

## Rules
Each fund has its own slot of 20% of capital. The slots never lend to each other.

For each fund, at the close of the last session of every month: take the fund's adjusted close on that
session and the simple average of its last ten month-end adjusted closes, that month included. If the close is
above the average the slot is "on" for the coming month, otherwise "off". Until ten month-ends exist the slot
is off.

A slot that is on holds its fund from the opening auction of the first session of the coming month to the
opening auction of the first session of the month after. Stated as returns earned, for a month M whose
signal (from the last close of month M-1) is on: day[first session of M], then every night and day segment
up to and including night[first session of month M+1]. A slot that is off earns cash over the same stretch.
A slot that stays on from one month to the next does not trade.

Decided after a close and traded at the next open, so the rule is strict (no near-close assumption). The test
starts on the first date all five funds have data (2004-11-18); the first position is possible after ten
month-ends. Expected activity: three or four funds held most of the time; about five switches a year in
total (76 entries before the lockbox, counted without looking at any return).

## Coin-flip twin
The same on and off pattern shifted in time. This asks whether the months after a close above the average
pay more than other months in the same funds.

## Neighbours (declared before any run)
A 12-month average and an 8-month average (the rule should not depend on the exact length), and the basket
without EEM (the result should not depend on one extra fund).

## Why it may fail
- The rule is long most of the time, so most of its return is plain exposure to the five funds. Gate G8 asks
  for more than that, measured against holding each fund.
- Almost the whole test (2005 to 2021) lies after the samples of the source papers. Trend timing in stock
  funds was whipsawed repeatedly from 2010 to 2019.
- About 76 trades in 17 years is a small sample.
- Three of the five funds are stock funds, so the basket is less diversified than the futures portfolios in
  the papers.

## Tombstone
Kill rules from the bootstrap. Review if the sleeve is below its coin-flip twins for twelve months running.

## Sources note
The first three sources are recorded in the lab's literature note of 2026-11-21. For Faber (2007) only the
first page was readable on 2026-11-28 (title, author, journal, the 2009 and 2013 updates, and the abstract:
a simple quantitative method applied across asset classes). The ten-month length used here is the form
commonly attributed to that paper; the page stating the rule was not read, so treat that attribution as
UNVERIFIED. `post_publication_from` uses the end of the Moskowitz, Ooi and Pedersen sample (1985 to 2009).

## Feasibility counts (no returns were looked at)
With a ten-month average, entries before the lockbox: SPY 11, EFA 15, EEM 16, IEF 18, GLD 16. The four-fund
basket has exactly 60 entries, the minimum gate G1 accepts, which is why the baseline uses five funds.
