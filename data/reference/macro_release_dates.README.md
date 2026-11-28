# macro_release_dates.csv

US CPI and Employment Situation (nonfarm payrolls) release dates. Retrieved 2026-11-21; the scheduled dates for December 2026 through December 2027 were added on 2026-11-27. 812 rows: 406 CPI, 406 EMPSIT.
Columns: `date,report,time_et,scheduled,source_url,note`. Rows are sorted by date, then report; dates are unique within each report.

## Coverage
| Report | First row | Last row | Notes |
|---|---|---|---|
| CPI | 1994-02-17 (January 1994 data) | 2027-12-10 (November 2027 data) | released through 2026-11-10; scheduled from 2026-12-10 |
| EMPSIT | 1994-02-04 (January 1994 data) | 2027-12-03 (November 2027 data) | released through 2026-11-06; scheduled from 2026-12-04 |

The BLS archive starts with the January 1994 reference month. The releases dated January 1994 (December 1993 data) are not in the archive and are not in the file, so 1994 has 11 rows per report, not 12. The target of 1994 through 2026 was reached, except for those January 1994 releases. Rows dated after 2026-11-27 are planned dates, not releases that have happened: see "Scheduled rows" below.

## Scheduled rows (added 2026-11-27)
- 26 rows: CPI and EMPSIT for each reference month from November 2026 to November 2027, all 08:30 ET, `scheduled` 1, and the note "scheduled date from the bls.gov schedule read 2026-11-27; not yet released then".
- Read with the web-fetch tool from https://www.bls.gov/schedule/news_release/cpi.htm and `.../empsit.htm`, cross-checked against https://www.bls.gov/schedule/2026/12_sched_list.htm (December 2026) and https://www.bls.gov/schedule/2027/home.htm (2027). Every date appeared on two pages and they agreed. The yearly pages show "Last Modified Date: November 09, 2026" and say the calendar "is updated as needed". No page marked a date as tentative.
- Every weekday the pages printed matched the date. All 13 EMPSIT dates are Fridays.
- Why they are here: a strategy that trades on release days needs the coming dates, and a backtest never reads a date after the session it is simulating. If BLS moves one of these releases, change its date, set `scheduled` to 0 and say why in `note`.

## Method
1. BLS blocks scripts: `curl` with a browser user agent returned HTTP 403 for every bls.gov page tried (schedule and news-release archive). FRED/ALFRED release-date pages returned 404 or no date list (`fred.stlouisfed.org/release/dates?rid=10`, `alfred.stlouisfed.org/release/dates?rid=50`). FRED/ALFRED were therefore not used. No downloaded files were used in the build, so nothing was parsed from disk.
2. Every page was read with the web-fetch tool. That tool passes the page through a small summarising model, so each date was a model-read value, not a raw HTML parse. That is why the cross-checks below matter. The dates were then typed into a script (outside `coinflip-lab`) that built the CSV.
3. **Dates** come from the file-name codes of the archived-release links on `https://www.bls.gov/bls/news-release/cpi.htm` and `.../empsit.htm` (each archived release is named by its release date). Release dates are not printed on the index pages themselves.
4. **Cross-check A (1997-2026):** each date was compared with the BLS yearly schedule page `https://www.bls.gov/schedule/YYYY/home.htm`. The schedule pages exist from 1997 on (1994, 1996 return 404). For 1997-2026 all but four dates agreed, and the four were settled by opening the release page itself (see below).
5. **Cross-check B (1994-1996):** there are no schedule pages, so every one of the 1994-1996 releases (72 rows) was opened and its embargo line read. All 72 matched the index code. Two of them (EMPSIT 1995-02-03 and 1995-06-02) are scanned PDFs; I read the embargo date off the page image by eye.
6. **Index code errors found:** three index codes disagreed with the release page, and the page date was used (noted in the `note` column): EMPSIT code `070997` (page: 1997-07-03), EMPSIT code `01192000` (page: 2000-01-07), CPI code `022598` (page: 1998-02-24). So the file-name codes are not fully reliable. Rows from 1997 on that were not opened (about 700) are supported by two agreeing sources (index code and yearly schedule page), which makes an undetected error unlikely but not impossible, especially in 2025-2026 and 2013, where the yearly page was revised after the fact.

## `time_et`
"08:30" where the release page (opened rows, all of 1994-96) or the BLS schedule page (1997 on) says 8:30 a.m. ET. The one exception is EMPSIT 1998-11-05, whose release page says "For release: 1:30 P.M. (EST)", so "13:30". The index pages do not give a time. Times for unopened rows from 1997 on come from the schedule page (the planned time), not the release page.

## `scheduled`
Meaning: 1 = released on the regularly scheduled date, 0 = delayed or moved, empty = cannot tell from the pages read.
- **0 (13 rows)**, each backed by text on a fetched page:
  - 1996-01-19 EMPSIT, 1996-02-01 CPI, 1996-02-28 CPI: delayed or rescheduled by the Dec 1995 / Jan 1996 shutdown (release pages say so; CPI pages give the original Jan 12 and Feb 14).
  - 1998-11-05 EMPSIT: released 1:30 p.m. on Thursday; BLS 1998 schedule lists Fri Nov 6 8:30 am. Reason not stated.
  - 2013-10-22 EMPSIT, 2013-10-30 CPI, 2013-11-08 EMPSIT, 2013-11-20 CPI: partial federal shutdown (release pages say "delayed"/"rescheduled"; Nov 8 and Nov 20 are the Oct 2013 reports, their originals, Nov 1 and Nov 15, are as quoted from the Oct 22 and Oct 30 release pages).
  - 2025-10-24 CPI (scheduled Oct 15 per the Sep 11 release page), 2025-11-20 EMPSIT (scheduled Oct 3 per the Sep 5 release page), 2025-12-16 EMPSIT (release page: delayed more than a week): lapse in appropriations.
  - 2026-02-11 EMPSIT (Jan 9 release page said Feb 6) and 2026-02-13 CPI (Jan 13 release page said Feb 11): moved, but the pages I read do not give a reason.
- **1 (701 rows):** the date equals the date on the yearly BLS schedule page for that year, and no page I read says it was moved. Weakness: these schedule pages are updated during the year, so a page edited after a reschedule would show the new date as if it had always been the plan. The 1997 and 1998 pages say they are the original December 1996/1997 issuances; the 1999-2001 pages show a last-modified date of Oct 2001; later pages were last modified before or during their year; 2016 and 2017 pages show no date. For years with no reschedule evidence I treat a match as scheduled.
- **empty (72 rows):**
  - all of 1994-1996 except the three zeros above (33 CPI + 34 EMPSIT rows; no schedule pages exist and I did not check each release's "next release" line),
  - 2013-12-06 EMPSIT and 2013-12-17 CPI (2013 schedule page was last modified 2013-12-03, after the shutdown reshuffle),
  - 2025-12-18 CPI, 2026-01-09 EMPSIT, 2026-01-13 CPI (first releases after the lapse; original dates not on any fetched page).
- The 2018-19 shutdown: no 2018 or 2019 release date differs from the BLS yearly schedule page, and none of the pages I read mentions a delay, so those rows are 1. I did not research the shutdown itself.

## Known gaps and oddities
- October 2025 data: BLS did not publish an October 2025 Employment Situation report (the index and the 2025-11-20 page say so) and did not publish an October 2025 CPI (index page). There is therefore no row for them. 2025 has 11 rows per report because of the missing October reports; 2026 has 12, its December rows being scheduled dates. 2025-12-16 EMPSIT carried the October establishment data in the November release.
- Years not equal to 12 per report: 1994 (11, January release missing from the archive), 2025 (11, no October releases).
- No weekend dates. EMPSIT falls on a Friday in 391 of 406 rows (96.31%). The 15 other rows: 1997-07-03, 1998-07-02, 2003-07-03, 2008-07-03, 2009-07-02, 2014-07-03, 2015-07-02, 2020-07-02, 2025-07-03 and 2026-07-02 (all Thursdays before a Friday July 4 holiday, as the schedule pages list them); 1998-11-05 (Thu, 1:30 pm, see above); and the shutdown moves 2013-10-22 (Tue), 2025-11-20 (Thu), 2025-12-16 (Tue) and 2026-02-11 (Wed).
- A file `second_source_check.json` appeared in this folder while I was working. I did not create it and did not touch it.

## Rows or years I am unsure about
- All `scheduled` values in the list above marked empty.
- Years 1999-2001: yearly schedule pages carry a last-modified date of Oct 2001, so a match may reflect later edits.
- 2013 (Q4), 2025 (Oct-Dec) and 2026 (Jan-Feb): see `scheduled`.
- Rows from 1997 on that were not opened individually (about 700): dates rest on the index code plus the schedule page agreeing. Opened rows from 1997 on: EMPSIT 1997-07-03, 1998-11-05, 2000-01-07, 2013-10-22, 2019-07-05, 2020-07-02, 2025-09-05 (page for Sep 5 release), 2025-11-20, 2025-12-16, 2026-01-09, 2026-02-11; CPI 1998-02-24, 2007-10-17, 2013-10-30, 2019-05-10, 2025-09-11, 2025-10-24, 2025-12-18, 2026-01-13, 2026-02-13.
- Time of day for unopened rows from 1997 on comes from the schedule page.

## Spot checks (compared by hand with the page text)
1. CPI 1994-02-17: `cpi_021794.txt` "Thursday, February 17, 1994"
2. EMPSIT 1994-02-04: `empsit_020494.txt` "February 4, 1994"
3. EMPSIT 1995-02-03: scanned PDF `empsit_02031995.pdf`, "Friday, February 3, 1995"
4. EMPSIT 1995-06-02: scanned PDF `empsit_06021995.pdf`, "Friday, June 2, 1995"
5. CPI 1996-02-28: `cpi_022896.txt` "Wednesday, February 28, 1996", rescheduled from Feb 14
6. EMPSIT 1997-07-03: `empsit_070997.txt` "Thursday, July 3, 1997" (index code said 07/09)
7. CPI 1998-02-24: `cpi_022598.txt` "Tuesday, February 24, 1998" (index code said 02/25)
8. EMPSIT 2000-01-07: `empsit_01192000.txt` "Friday, January 7, 2000" (index code said 01/19)
9. CPI 2007-10-17: `cpi_10172007.txt` "Wednesday, October 17, 2007"
10. CPI 2019-05-10 and EMPSIT 2019-07-05, EMPSIT 2020-07-02: all three agree with their release pages
11. EMPSIT 2025-11-20 and 2025-12-16, CPI 2025-10-24 and 2025-12-18, EMPSIT 2026-01-09, CPI 2026-01-13, EMPSIT 2026-02-11, CPI 2026-02-13: all agree with their release pages
Result: every spot check matched the CSV date; three index codes had been wrong and were corrected before this check.

## Pages used
- Archive index: https://www.bls.gov/bls/news-release/cpi.htm and https://www.bls.gov/bls/news-release/empsit.htm (all years 1994-2026)
- Yearly schedule pages: https://www.bls.gov/schedule/YYYY/home.htm for 1997-2026 (2025 and 2026 read as published). Source per period: 1994-1996 archive index + release pages; 1997-2026 archive index + schedule page; selected rows also the release page. https://www.bls.gov/schedule/news_release/cpi.htm was read (it covers only Oct 2026 onward).
- Release pages: the `source_url` column lists the opened release page first when one was read.
