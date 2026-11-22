# H004, erratum 1 (2026-11-21): which sessions are held

The registered card is left unchanged so that its hash still matches the pre-lockbox run. This note records
an ambiguity in its wording, found by the independent audit before the lockbox was opened.

**The card says:** "In the last five sessions of a month, near the close: if the stock weight is above 60%,
own IEF until the next close."

**Two readings.**
1. Decide at each of the last five closes and hold to the next close. Positions then earn the returns of the
   last four sessions of the month and the first session of the next.
2. Hold over the last five sessions, deciding each at the close before it. The first decision is at the
   sixth-to-last close and the month-end close is never used.

**What was registered and tested is reading 2.** It is what the code did in the smoke run that preceded the
card (commit `afdd7a5`, `RebalanceFlow` in `qlab/strategies/incubator.py`), it is what the pre-lockbox run
used, and it is what the source paper describes: the signal at the previous close predicts returns on the
last five days of the month. The lockbox run uses the same code, unchanged.

**The other reading was also run, by the auditor,** and is counted as a trial for this family in the ledger:
mean 6.05% a year, Sharpe 0.73, t = 3.51, 309 trades (pre-lockbox, T2). It would also have passed G2.

**Effect of the ambiguity:** 0.46 percentage points a year and 0.32 in the t-statistic between readings.
No gate result changes under either reading.

Lesson for future cards: state the sessions whose returns are earned, not only when decisions are made.
