# H022, erratum 1 (2026-11-29): the entry count, and which month-ends count

The registered card is left unchanged so that its hash still matches the pre-lockbox run. This note records
two loose statements on the card, found by the independent audit after the run
(`research/audits/H022-cleanroom.md`).

**1. "76 entries before the lockbox".** The count on the card (SPY 11, EFA 15, EEM 16, IEF 18, GLD 16) counts
switch-on signals. Two of them, EFA's and GLD's, come at the 2021-12-31 month-end and would be traded on the
first lockbox session. The pre-lockbox test has **74 trades**. That is still above gate G1's minimum of 60.

**2. "Until ten month-ends exist the slot is off."** Two readings:
- Ten month-ends of the test window, which starts on 2004-11-18 when all five funds have data. This is what
  the strategy class does, what the pre-lockbox run used, what the card's own counts assume, and what the
  audit reproduced: 74 trades, mean +5.24% a year, t = 2.81.
- Ten month-ends of each fund's own longer history, so the older funds can be held from the first session:
  75 trades, mean +5.62% a year, t = 2.97. Run by the auditor and counted as a trial for this family in the
  ledger.

**3. "The four-fund basket has exactly 60 entries".** For the same reason as point 1, the four-fund neighbour
has 58 trades inside the pre-lockbox test, not 60 (found by the code review of 2026-11-29). A neighbour is not
held to gate G1's minimum, so nothing changes; had the baseline used four funds it would have been two trades
short of that minimum.

**Effect:** none on any gate. H022 fails G3, G8 and G9 under either reading.

Lesson for future cards: give the count of trades inside the test window, and name the window a warm-up is
measured in.
