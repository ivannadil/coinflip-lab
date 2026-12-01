# R001 news filter: clean-room answers for the 120 audit pairs

Auditor, 2026-11-30. These are the filter's inputs only; no prices or returns were used. **Opened:** the card (Rules,
Neighbours, When each input is known, and the YAML params and neighbors), `data/reference/sec/` (README, `cik_map.csv`,
`unmapped.csv`, `filings_8k.csv.gz`), the pairs file, and the XNYS calendar (exchange_calendars 4.13.3). **Not opened:**
`qlab/`, `tests/`, `data/cache/`, any price file, `research/reports/`, `research/memory/`, and the other audit files.
Nothing was compared with lab output.

Files: `R001-filter-cleanroom.json` (the answers), `R001_filter_cleanroom.py` (the script: pandas, numpy and
exchange_calendars, no qlab) and `R001_filter_cleanroom_detail.json` (each pair's windows and the filings that block it,
every answer a sensitivity changes, and the filings around each registrant switch).

## Blocked pairs (of 120)

| Variant | Items | Sessions | Blocked |
|---|---|---|---|
| baseline | 2.02, 4.02, 5.02 | 5 (d-4..d) | **64** |
| n1 | 2.02 | 5 | **47** |
| n2 | any items | 5 | **76** |
| n3 | 2.02, 4.02, 5.02 | 3 (d-2..d) | **24** |
| n4 | 2.02, 4.02, 5.02 | 10 (d-9..d) | **98** |

The variants nest correctly on every pair: n1 and n3 never block when the baseline does not, and the baseline never
blocks when n2 or n4 does not.

## Method

1. **Sessions and cuts.** XNYS sessions. The cut is 15:30 New York time on a full session and 12:30 on a 13:00 early
   close. That equals the close minus 30 minutes on every session from 2015 to mid-2027. The calendar includes the
   2018-12-05 and 2025-01-09 closures and has no early close on 2026-07-02.
2. **A filing's session.** Convert `accepted_utc` to America/New_York; the filing counts for the first session whose
   cut is at or after that time.
3. **Listed.** `form == "8-K"`. Items are split on commas and matched as whole tokens.
4. **Key to company.** Use the `cik_map` row (valid_from..valid_to, both included) that covers the session the filing
   counts for.
5. **Blocked at d.** Some listed 8-K of the key counts for one of the N sessions ending at d, d included.

## Interpretation choices

1. **Forms.** Only `8-K` counts. `8-K/A` never counts, including for n2: "any 8-K" means any items, not any form.
   8-K12B and 8-K12G3 are not in the file, so they can never count.
2. **Items.** Whole-token match on EDGAR's list. The file has 27 distinct tokens, all in the form `d.dd`, with no
   blanks or spaces.
3. **Clock.** Acceptance time, never `filing_date`. The stamps are true UTC: in New York time they run from 06:00:11 to
   22:02:13 (EDGAR's window), none fall on a weekend, and Apple's 16:30 releases sit at 20:30Z in summer and 21:30Z in
   winter.
4. **Ties.** A filing accepted exactly at the cut would count for that session ("at or after"). No filing is at
   15:30:00, or at 12:30:00 on an early close, so this never comes up.
5. **The 15:30 to 15:45 gap.** A filing accepted after the cut but before the 15:45 decision counts for the next
   session, even though it is public at decision time. The card is explicit about this. 318 filings fall in that gap.
6. **Window.** Counted in XNYS sessions, so weekends and holidays take no slot. A filing accepted on a non-session day,
   such as Good Friday (135 filings), counts for the next session.
7. **Keys with two CIK rows.** Each session uses its own row, following the card's "by sessions". A filing is the key's
   only if its CIK is the key's CIK on the session the filing counts for.
8. **Sessions outside the map.** A session no row covers contributes nothing. A filing counted on a covered session
   still blocks later decisions whose window reaches it, even after the key's map ends (EA below). I did not apply
   U[d,k]; these answers are about the filter only.
9. **FRC and SBNY.** Never blocked. Neither is in the pairs.

## Where the card is ambiguous or the data look questionable

**A. Registrant switches drop the old registrant's merger-closing 8-K (choice 7).** At 11 of the 12 switch companies,
the old CIK files the completion 8-K, always with item 5.02. It lands on the switch day, or after the cut on the old
row's last day, so it counts for a session the map gives to the new CIK and never blocks.

- For FOX/FOXA, JCI and WRK, the new CIK files its own 5.02 8-K for the same session, so nothing changes.
- For APA, AVGO, BG, BLK, CI, DIS, XOM and XRX, the dropped filing is the switch's only listed 8-K.
- **Reading (i), the acceptance-date row:** keeps AVGO, CI and XRX, which were accepted after the cut on the old row's
  last day.
- **Reading (ii), all the key's CIKs:** keeps all of them, but would also count an old entity after it stopped being
  the company (for example 21st Century Fox's 8-Ks under Disney).
- The README dates switches by calendar day ("the day the new registrant's filings start"), while the filter attributes
  filings by session. **The card should say which reading it means.**

Pairs whose answer depends on the reading (order: baseline, n1, n2, n3, n4; T = blocked):

| Pair | Mine (by session) | (i) acceptance-date row | (ii) all the key's CIKs |
|---|---|---|---|
| CI\|2018-12-27 | F F T F F | **T** F T F **T** | **T** F T F **T** |
| DIS\|2019-03-21 | F F T F F | same as mine | **T** F T **T** **T** |
| XOM\|2026-07-02 | F F F F F | same as mine | **T** F **T** **T** **T** |
| XOM\|2026-07-08 | F F T F F | same as mine | **T** F T F **T** |
| ARNC_20200405\|2020-04-15 | F F F F F | F F F F **T** | **T T T T T** |
| EA_20260804\|2026-08-11 | T F T F T | same as mine (with the CIK at d for the whole window: F F F F F) | same as mine |

**B. Keys past the end of their map rows.** The card does not say what happens here.

- **EA_20260804:** the closing 8-K, accepted 2026-08-04 16:21:36 EDT, counts for 08-05. That is the row's last day and
  d-4 for 2026-08-11.
- **ARNC_20200405:** the separation 8-K (1.01, 2.01, 5.02 and others), accepted 2020-04-06 17:21:13 EDT, counts for
  04-07, one session after the row's end.
- Neither matters in a backtest once U = 0, but implementations will disagree on them.
- **From memory, not checkable here:** on 2020-04-01 CIK 4281 (Arconic Inc., renamed Howmet) moved to the ticker HWM,
  and ARNC passed to the spun-off Arconic Corp. If the lab's prices for ARNC_20200405 are fetched by ticker, its
  sessions from 2020-04-01 to 04-06 may belong to a different company than the map's CIK. Someone allowed to open
  prices should check this.

**C. Card wording.** The neighbour table's shares were "counted ... from the filing dates", but the rule uses acceptance
times and a 15:30 cut. On these pairs, switching to the filing-date clock changes 42 of 600 answers in 18 pairs. I
cannot check the shares without the band table, which is outside my inputs.

**D. Data notes (no effect on the rule).**

- 7 filings have an EDGAR `filing_date` 1 to 9 days before their acceptance (filing-date adjustments).
- 331 accessions appear under two CIKs (co-registrants, mostly at the switches, for example Baker Hughes).
- The README's "from 2015-10-01" is by filing date: the first acceptance is 2015-09-30 18:40 EDT.
- Every map CIK has filings, and every filing CIK is in the map.

## What the pairs test, and what they do not

These implementation errors would show up as changed answers (out of 600):

| Error | Answers changed |
|---|---|
| Fixed EST offset (no daylight saving) | 21, in 7 pairs; TEL\|2018-03-14 is the DST trap |
| UTC read as New York time | 25, in 8 pairs |
| Cut at 15:45 or at the close | 4 (TEL\|2018-03-14) |
| Counting 8-K/A | 1 (MYL_20201116\|2018-08-15, n2) |
| Filing date instead of acceptance time | 42, in 18 pairs |

Not tested:

- **The early-close cut.** Ignoring early closes changes no answer, although 36 filings fall between 12:30 and 15:30
  on early-close days (for example LUV's 5.02 at 13:00:57 on 2017-07-03).
- **Item 4.02.** No 4.02 filing falls in any pair's window.
- **A filing exactly at a cut.** None exist.

## Three pairs worked by hand

Raw rows were read with `gzip -dc | grep`, the UTC offsets were applied by hand, and the sessions were read from the
calendar.

**1. VICI|2024-02-29: blocked for baseline, n1, n2 and n4; not for n3.**

- The filing: `0001705696-24-000032`, 8-K, items 2.02, 7.01, 9.01, accepted `2024-02-22T21:18:28Z`.
- In New York time (EST, UTC-5) that is 16:18:28 on Thursday 2024-02-22. That is after the 15:30 cut, so it counts for
  Friday 2024-02-23.
- The baseline window is 02-23, 02-26, 02-27, 02-28 and 02-29 (02-19 was a holiday). 02-23 is d-4, so the pair is
  blocked.
- The n3 window (02-27 to 02-29) misses it. The n4 window (02-15 to 02-29) contains it. VICI filed no other 8-K in
  February 2024.
- With the filing-date clock it would count for 02-22 (d-5) and not block, so this pair tests the after-cut rule.

**2. TEL|2018-03-14: not blocked in any variant.**

- The filing: `0001104659-18-017464`, 8-K, items 5.02, 5.07, 9.01, accepted `2018-03-14T19:38:28Z`.
- Daylight saving began on 2018-03-11, so the offset is EDT (UTC-4) and the time is 15:38:28 on Wednesday 2018-03-14.
  That is 8 minutes after the cut, so it counts for Thursday 2018-03-15, which is d+1.
- The windows are 03-08 to 03-14 (5 sessions) and 03-01 to 03-14 (10). TEL filed no other 8-K between 2018-02-15 and
  03-14.
- Read with EST (14:38), or with the cut at 15:45 or 16:00, the filing would block.

**3. CI|2018-12-27: blocked only for n2.**

- The filing: old Cigna (CIK 701221), `0001140361-18-045478`, items 2.01, 2.03, 3.01, 3.03, 5.01, 5.02, 5.03, 8.01,
  9.01, accepted `2018-12-20T21:31:01Z`.
- In New York time (EST) that is 16:31:01 on Thursday 2018-12-20, after the cut, so it counts for Friday 2018-12-21.
- The map gives CI as CIK 701221 up to 2018-12-20 and CIK 1739940 from 2018-12-21. On 12-21 the filing is therefore not
  CI's.
- The window is 12-20, 12-21, 12-24 (an early close), 12-26 and 12-27 (12-25 was a holiday).
- New Cigna filed item 5.05 at 16:57:51 on 12-20, which counts for 12-21, and item 8.01 at 16:30:27 on 12-26, which
  counts for 12-27. Neither item is listed, so both count for n2 only.
- In the n4 window (12-13 to 12-27), old Cigna's other 8-Ks are item 7.01 only, and its 5.02 amendment (12-10) is an
  8-K/A.
- Result: baseline F, n1 F, n2 T, n3 F, n4 F. Under reading (i), the baseline and n4 become T.
