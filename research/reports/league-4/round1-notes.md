# League 4, round 1 (corrected): notes beyond the table (2026-11-29, about 21:00 Pacific)

Paper trading only. Round 1 was re-run in full on the fixed panel (`research/drafts/league-4/APPROVED.md`, the
panel-bug section; `ENGINE-NOTES.md` P15) with the same drafts, data, costs (round 1's quoted-open charge) and twin
seeds. The first run's files are in `round1-withdrawn/`. The twelve runs that never read fund bars came out identical
to the last digit; the seven that did changed. Re-running after a bug fix is not a new trial; the ledger's seven trials
carry the refreshed numbers and a note of what changed.

## What decided the round
- **No finalist.** Every baseline failed its matched coin-flip test (twin p): D05 0.072, D03 0.192, D02 0.226, D04
  0.421, D01 0.489. D04 also lost money after costs.
- **The field-wide luck test** (against cash) passed: SPA p 0.032, Reality Check p 0.024, best Sharpe 1.16 against
  about 0.97 for the best of 19 no-edge rules. It cannot name a champion without a finalist.
- **D01, residual reversal against the sector fund (total return):** nothing. Five runs, twin p 0.34 to 0.76, alpha
  against SPY slightly negative. Its first-run "renewals" were the bug.
- **D05, the same over trading hours only (the new idea):** the strongest family. Baseline +15.6% a year after costs,
  p 0.072; the ten-session neighbour +19.1% (17.9% at double cost), p 0.016 matched and 0.004 unmatched, alpha +4.2%
  (t 0.92). The one-session neighbour showed nothing (p 0.57).
- **D04.n1, overnight winners over a year:** unchanged, p 0.002 before and after costs, -8.2% a year after round 1's
  costs (+17.2% before costs against +11.8% for its twins).

## What follows (decided before any 2020-2021 result)
- Second tries in round 2: D06 (D04.n1's settings), D07 (D01 standardized; D01 is not a finalist, so it runs as
  committed), D08 (D03, predicted ex-dates), and D09 (D05.n3's settings, added after the re-run because the reason for
  giving D05 none was the bug). D02 has none.
- From round 2 on, orders at the open pay what the close pays (conventions 1.4, the owner's choice).
