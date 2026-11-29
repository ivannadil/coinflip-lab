# H013, erratum 1 (2026-11-29): releases on days the market is closed

The registered card is left unchanged so that its hash still matches the pre-lockbox run. This note records
a wrong count on the card, found by the independent audit after the run (`research/audits/H013-cleanroom.md`).

**The card says:** "662 usable release days from February 1994 to December 2021; none fall on the same day."

**What is true.** 662 is the number of calendar rows. Ten releases in that span fell on Good Friday, when the
stock market is closed: eight Employment Situation reports and two CPI reports (2017-04-14 and 2020-04-10). A release on a closed day has no session, so the rule never
holds for it: the test has **652 trades**, not 662.

**Two readings of the rule for those ten releases.**
1. No session, no trade (what the strategy class does, what the pre-lockbox run used, and what the audit
   reproduced): 652 trades, mean +1.49% a year, t = 1.39.
2. Move each to the next session, when the market first trades on the number: 662 trades, mean +1.51% a year,
   t = 1.39. Run by the auditor and counted as a trial for this family in the ledger.

**Effect:** none on any gate. H013 is rejected under either reading.

Lesson for future cards: count sessions, not calendar rows, and say what happens when an event falls on a
closed day.
