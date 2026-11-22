# fomc_dates.csv

Retrieved 2026-11-21 from federalreserve.gov. Every row was parsed from a fetched page; nothing was filled from memory.

Pages used:
- https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (2021-2027; page says "Last Update: November 18, 2026")
- https://www.federalreserve.gov/monetarypolicy/fomchistorical1994.htm ... fomchistorical2020.htm (one page per year; 27 pages)

Method: scripted download (curl), HTML parsed with regex. Each panel heading ("March 22 Meeting - 1994") gives the meeting days.
- Scheduled meetings (scheduled=1, kind=meeting): `date` = last day of the heading. Headings that cross a month ("January 31-February 1", "Apr/May 30-1") were parsed to the later month.
- Unscheduled meetings, conference calls and notation votes (scheduled=0): included only if the section has a "Statement" link, i.e. a policy announcement. `date` = the date in that statement's URL / "Released" note, which can be the day after the call (see below).
- Checked: where a scheduled meeting has a statement link, its URL date equals the heading's last day (one exception, below).
- 2026-12-09 and all 2027 rows come from the calendar page; they are scheduled dates with no statement yet, and the page says each is tentative until confirmed at the preceding meeting.

Rows to be careful with:
- 2010-05-09 (conference call) and 2020-03-15 (unscheduled meeting) fall on a Sunday. The page's statement links carry those dates, so they are real; they are the only weekend dates.
- 2008-01-22, 2008-03-11, 2008-10-08, 2007-08-17, 2019-10-11, 2020-03-03: call/meeting was the day before (or, for 2019-10-04, a week before); date is the statement release date shown by the page.
- 2020-03-23: a notation vote with a Statement; kind=unscheduled.
- 2007-06-28: the page's Statement link for the June 27-28 meeting points at a 20070618 URL (looks like a page error). Date kept as the meeting's last day.
- 2020 has 7 scheduled rows, not 8: the March 17-18 meeting is listed as "(cancelled)" and was replaced by the unscheduled March 15 meeting (scheduled=0).
- 2003: the page lists a "September 15 Meeting" with no statement, then the Sept 16 meeting. Sept 15 is excluded; Sept 16 is the scheduled row. Not forced, but a judgement call.
- 2027: Oct 26-27 is followed on the page by the label "Monetary Policy Strategy Meeting"; kept as one scheduled meeting. 2027 has no December meeting.
- 1994-1999 scheduled meetings often have no statement link (statements were issued only for policy changes); the meeting dates come from the headings.

Excluded (listed on the pages, no policy statement in the section): conference calls 1994-02-28, 03-24, 07-20, 12-30; 1995-01-13, 03-10, 04-28; 1998-09-21; 2001-04-11, 09-13; 2003-03-25, 04-01, 04-08, 04-16; 2007-12-06; 2008-01-09, 07-24, 09-29; 2009-01-16, 02-07, 06-03; 2010-10-15; 2011-08-01, 11-28; unscheduled 2013-10-16, 2014-03-04; notation votes 2020-03-19 and 03-31 (press releases only), 2020-08-27 and 2025-08-22 (Longer-Run Goals statement, not a policy decision); cancelled meeting 2020-03-17/18.
The rule is page-based (a Statement link); add excluded calls back if your definition is broader.
