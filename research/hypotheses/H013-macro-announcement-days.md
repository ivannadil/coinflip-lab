---
id: H013
title: Own SPY into CPI and payrolls releases
family: event_risk_premium
status: CARD
novelty: replication
strategy: macro_event_day
params:
  symbol: SPY
  reports: CPI,EMPSIT
  segment: both
'null': shift
t_hurdle: 3.0
registered: '2026-11-21'
made_runnable: '2026-11-28'
neighbors:
- label: CPI days only
  params:
    reports: CPI
- label: payrolls days only
  params:
    reports: EMPSIT
- label: night only (close to open)
  params:
    segment: night
- label: day only (open to close)
  params:
    segment: day
post_publication_from: '2010-01-01'
sources:
- Savor & Wilson (2013), JFQA 48(2)
- Ai, Bansal & Guo (2023), NBER w31923
---

## Mechanism
Savor and Wilson: investors are paid for holding stocks on days when scheduled macro news resolves
uncertainty. Someone who does not want that risk sells or stays out before the number; whoever holds through
it earns a premium. Ai, Bansal and Guo report the premium grew in 2020 to 2023. (Both as recorded in
`research/papers/2026-11-21-calendar-overnight-and-flow-effects.md`, entry 5; original sample 1958 to 2009.)

## Prediction
When a session is a scheduled CPI or Employment Situation release day, SPY earns more from the previous close
to that day's close than it does over an ordinary session, enough to leave a positive excess return after
costs on about 24 trades a year.

## Rules
Release days are the rows of `data/reference/macro_release_dates.csv` with report `CPI` or `EMPSIT` whose
`scheduled` value is not 0. Rows with `scheduled` 0 (13 delayed or moved releases) are left out because their
dates were not on the calendar in advance. Rows with an empty `scheduled` value (1994 to 1996 and five later
rows) are kept.

For every release day t: buy SPY in the closing auction of session t-1 and sell it in the closing auction of
session t. The returns earned are night[t] (close of t-1 to open of t) and day[t] (open of t to close of t).
Every other segment is cash. If two release days are consecutive sessions the position is kept, with no sale
and re-purchase in between. The order for t-1's close depends only on the calendar, never on that day's
prices, so the rule is strict (no near-close assumption).

Both releases come out at 08:30 New York time, before the open, so the first reaction to the number is in the
night segment.

Position size: 100% of the bot's capital in SPY on the held segments. Expected trades: about 24 a year (662
usable release days from February 1994 to December 2021; none fall on the same day). The calendar starts in
February 1994, so 1993 has no trades.

## Coin-flip twin
The same trades shifted in time: twins hold SPY for the same number of one-session trades, on other dates.
This asks whether release days pay more than ordinary days in the same fund.

## Neighbours (declared before any run)
CPI days only; payrolls days only; the night segment only; the day segment only. They say whether one report
or one half of the day carries the result.

## Why it may fail
- The published premium is an average over more kinds of announcement and ends in 2009. The lab's own test
  of FOMC days (H005) passed to 2021 and then failed its one lockbox look; the high-VIX version (H006) was
  rejected.
- About 24 trades a year at roughly ten basis points each is small next to the daily noise of SPY, so the
  test has little power. Round-trip cost is 3 basis points.
- The surge Ai, Bansal and Guo report (2022 to 2023) is inside the lockbox, so the pre-lockbox test cannot
  see it.
- A premium for holding through news is partly plain market exposure; gate G8 checks that.

## Tombstone
Retire if the BLS changes the release time or stops publishing on a fixed schedule; or on the kill rules from
the bootstrap.

## History of this card
Registered 2026-11-21 with status AWAITING_DATA, because no point-in-time release calendar existed. The
calendar was built on 2026-11-21 and extended on 2026-11-27 (`data/reference/macro_release_dates.README.md`).
Made runnable on 2026-11-28, before any run: no backtest of this rule exists in the ledger. The hurdle stays at
the registered 3.0, although a replication would normally face 2.0: a bar is never lowered after related
results (H005, H006) have been seen.
