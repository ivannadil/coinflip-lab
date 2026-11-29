---
id: T09
title: Own TLT over the largest mid-month Treasury coupon and principal payment days and the session after
family: bond_index_flows
status: AWAITING_DATA
novelty: transplant
engine: daily
strategy: coupon_reinvestment_days
params:
  symbol: TLT
  top_share: 0.2
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2021-01-01'
neighbors:
- label: IEF
  params:
    symbol: IEF
- label: the top third of payment days
  params:
    top_share: 0.333
sources:
- Hartzmark & Solomon (2025), AER 115(9) (abstract and Booth summary; the dividend analogue)
- TreasuryDirect "Table of Treasury Securities" (issue-date rules, opened) and ICE index methodologies (excerpts)
- Anbil, Anderson & Senyuz (Feb 2020), FEDS Notes (coupon settlement on 16 Sep 2019)
---

## Status: AWAITING_DATA, and what is missing
The dollar amount of coupon interest and principal paid on marketable Treasury notes and bonds on each business day,
1993 (or 2002, TLT's start) to 2021: for example the Daily Treasury Statement's interest and redemption lines
(fiscaldata.treasury.gov) or security-level terms from TreasuryDirect (issue and maturity dates, coupon rates, amounts
outstanding). The calendar of payment dates can be computed from issue-date rules, but which days are large cannot,
and the notes found no amounts. A download is the owner's decision. This draft does not count toward the slate.

## Mechanism
- **The analogue:** dividends paid on known dates are partly reinvested at once, and the buying raises market returns
  on high-payment days (Hartzmark and Solomon, peer-reviewed, 1926 to 2020).
- **The transplant:** holders of Treasury notes and bonds receive coupons and principal on fixed dates, the largest in
  mid-month on the 15th of February, May, August and November (the refunding cycle). Holders who keep the same
  duration reinvest in Treasuries. Index trackers do not: the ICE rules hold coupon cash until the month-end rebalance,
  a window the lab already trades (H007). So the test leaves month-end out and asks about direct holders.
- **Doubt:** the same mid-month dates settle new auctions, which absorb cash; the net flow can be a drain (16 September
  2019). No study of coupon-date price pressure was found (notes' verdict: CONTESTED, because untested).

## Rules (as they would run once the amounts exist)
- Payment day P: a business day with coupon plus principal paid of at least the 80th percentile (`top_share` 0.2) of
  such days in the previous five calendar years, among days that are not among the last three or the first session of
  their month.
- Position: weight 1 on night and day of P and of the next session: bought in the closing auction before P, sold in the
  closing auction of P+1. Calendar and published amounts only: strict (payment schedules are fixed at issue).
- Dividends: TLT pays monthly; total-return prices.

## Coin-flip twin
Custom: for each trade, the same two-session window starting on an ordinary mid-month session of the same year (not a
payment day of the top share, not within four sessions of a month's start or end, not an FOMC, CPI or payrolls
session). 500 twins.

## Expected trades and costs
Probably 8 to 15 windows a year (refunding-month 15ths plus large maturities), about 150 to 300 from 2002 to 2021; cost
3 bp a round trip, 0.25% to 0.45% a year (estimates; the amounts are not in hand).

## Why it may fail
Settlement of new supply on the same days; index trackers reinvest at month-end; TLT holds only 20-year-plus bonds, while
most mid-month principal is 3-year and 10-year notes (IEF is the neighbour).

## t hurdle
3.0. A transplant with no published test.

## Tombstone
Retire if Treasury changes its issue and payment calendar; kill rules from the bootstrap.

## Sources note
Hartzmark-Solomon is in `research/papers/2026-11-29-scheduled-flows.md` (F3); the issue-date rules, ICE rules and the
September 2019 note in `research/papers/2026-11-29-payment-and-tax-calendars.md` (timing table, D3, E1 to E3).
`post_publication_from` is the first date after Hartzmark and Solomon's sample (to 2020).
