---
id: S10
title: On Treasury note and bond auction days, own the matching Treasury fund from just after the 13:00 result to the close
family: liquidity_provision
status: AWAITING_DATA
novelty: transplant
engine: intraday
strategy: auction_day_bond
params:
  auctions: 5y,7y,10y,20y,30y
  entry_minute: 211
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2026-11-01'
neighbors:
- label: enter at 12:30, before the result (holds the result)
  params:
    entry_minute: 180
- label: 7-year and 10-year auctions only (IEF), the auctions Robeco measured
  params:
    auctions: 7y,10y
sources:
- Fleming, Liu & Nguyen (2026), NY Fed Staff Report 1188, rev. Oct 2026 (abstract)
- Robeco (Houweling, Penninga, Martinetti), "Quant chart - US Treasuries up for auction", 27 Mar 2025, PRACTITIONER (full page)
- Lou, Yan & Zhang (2013), RFS 26(8) (abstract; numbers from excerpts)
- Somogyi, Wallen & Xu (Dec 2025), working paper (excerpt, UNVERIFIED)
- Vortex Capital Group (Jul 2026), PRACTITIONER (via the 2026-11-28 half-hour note)
---

## Status: AWAITING_DATA, and what is missing
A dated calendar of Treasury coupon auctions: the date, the security (2-, 3-, 5-, 7-, 10-, 20- or 30-year), whether it
is a new issue or a reopening, the bid deadline, and the time results were released. It is free from TreasuryDirect's
auction query, but it is a download the lab has not made (scheduled-flows note, section 7). Nothing in the minute
bars says which days are auction days. Until the calendar exists, no rule can be run. This draft does not count
toward the slate's 8 to 14.

## Mechanism
- **Who trades predictably:** primary dealers, who must bid in every auction and make room for the new supply on
  their balance sheets. Yields rise in the hours before an auction and reverse afterwards; the pressure is stronger
  when dealers' risk-bearing constraints are tighter and weaker when investor demand is strong, and net order flow is
  the main channel (Fleming, Liu and Nguyen 2026, 33 years of intraday data). Ten-year note futures fall about 6 bp
  ahead of 10-year auctions relative to a normal day and recover in the following hours (Robeco, 1983 to 2024,
  PRACTITIONER).
- **Who is on the other side:** end investors who arrive slowly and buy after the auction (Lou, Yan and Zhang:
  dealers' limited risk capacity and investors' slow capital).
- **Why it would persist:** issuance is scheduled and growing, and dealer balance sheets are limited. The NY Fed finds
  the pressure "has not increased in recent years" because non-dealers absorb more supply; it has not gone away.
- **Long-only:** the fund is bought after the result, when the pre-auction concession is largest, and held through
  the recovery.

## Prediction
On a coupon-auction day, the matching Treasury fund held from the minute after the result to the close earns more, net
of costs, than the same fund held over the same minutes on non-auction days of the same year.

## Rules (as they would run once the calendar exists)
Terms from `research/CONVENTIONS-INTRADAY.md` version 1.3. Minutes m = 0 (09:30) to 389.

- Matching fund: 7-, 10-, 20- and 30-year auctions use the fund whose index range contains the maturity: IEF (7 to 10
  years) for 7- and 10-year notes, TLT (20 years and over) for 20- and 30-year bonds. Five-year notes are mapped to IEF,
  the nearest fund, because dealers hedge auctions across neighbouring maturities; 2- and 3-year notes are left out
  (SHY's moves are too small next to its cost to clear the feasibility bar). The fund-to-maturity mapping uses the funds'
  stated index ranges, not checked (scheduled-flows note, section 1).
- Entry: on an auction day, weight 1 in the matching fund from minute `entry_minute` (211, the bar starting 13:01, one
  minute after the 13:00 bid deadline) to the close; bought at the first price of that minute, sold at the last
  regular trade. If the calendar shows results released later than 13:00, the entry moves to the minute after them.
- Two auctions on one day for different funds: half of capital in each. Two for the same fund: one position.
- Early-close days: no trade.
- Dividends: none earned or lost; the rule is flat every night.

## Coin-flip twin
Custom: same minutes, ordinary days. For each strategy trade, a twin holds the same fund over the same minutes on a
full-length session of the same year drawn without replacement from days that are neither auction days nor scheduled
FOMC, CPI or payrolls days. 500 twins.

## Expected trades and costs
From the usual auction pattern (monthly 5-, 7- and 10-year notes and 30-year bonds; monthly 20-year bonds from mid-2020;
the author's recollection, to be replaced by the download): about 48 to 60 trades a year, about 300 to 330 in 2016 to
2021, just at the 300 the intraday history rule asks. Without the 5-year auctions it would be about 230 and fall short.
Cost: IEF and TLT are priced about $100 and over, so about 2 to 3 bp a round trip (estimate; their spreads are in the
measured table) and roughly 1.0% to 1.8% of capital a year.

## Why it may fail
- Notes' verdicts: the intraday auction-day pressure is ALIVE (NY Fed, rev. Oct 2026; Robeco to 2024); the multi-day
  auction cycle is WEAKENED (Somogyi, Wallen and Xu: no average change across US auction windows in 2010 to 2025,
  excerpt).
- The documented move is in cash notes and futures, not in the ETFs, which may lag or lead them.
- The 6 bp figure is relative to a normal day and comes from marketing material for a product that uses it.
- The result at 13:00 is news; the recovery may be over within minutes of it.
- The only equity-side study of auction days (Vortex) is a practitioner scan of 234 tests.

## t hurdle
3.0. A transplant from cash and futures to ETFs, long-only.

## Tombstone
Retire if Treasury moves auction bid deadlines away from 13:00 or stops publishing a fixed auction schedule; kill rules
from the bootstrap.

## Sources note
All sources are in `research/papers/2026-11-29-scheduled-flows.md` (topic A) and
`research/papers/2026-11-28-half-hour-horizons-and-conditions.md` (topic 1a, Vortex). `post_publication_from` is the
month after the NY Fed paper's October 2026 revision, the first date certainly after its sample.
