# Stack 1 (H042): checks before the one counted run

PAPER research. Written 2026-12-12, Saturday afternoon (Pacific), before `qlab research run H042`.

## Data
- The run's inputs (the 27 funds, T10Y3M, SPY, IEF, VIX and ^IRX) have data fingerprint **8e1dda4fb79a**, as
  `store.dataset_fingerprint` gives it on 2026-12-12.
- **XA09's scale check** (card R5, XA09: "The build checks this once, at every split in the `split` column of the
  three funds before 2022"). Run once on the stored files of SPY, EFA and EEM: **ok**.

  | Split | Ratio | Yield before | Jump on the day | Jump a year on | Limit (abs. log) |
  |---|---|---|---|---|---|
  | EFA 2005-06-09 | 3 | 1.53% | 0.996 | 1.169 | 0.549 |
  | EEM 2005-06-09 | 3 | 1.15% | 0.995 | 0.987 | 0.549 |
  | EEM 2008-07-24 | 3 | 2.66% | 1.038 | 0.625 (abs. log 0.47) | 0.549 |

  SPY has no split. Dividend records from 2006-11 to 2021-12: SPY 61, EFA 31, EEM 34.

## Build, tests and review
- Build: 592c38a, from the builder's 16f1c83. Blind tests: 32b11da, written from the card only. Fixes to the blind
  tests' own reading (the rules are unchanged): 2e3fa61. Independent review: 46ab19c
  (`research/audits/h042-build-review.md`), no blocker. Its findings were fixed in 2f3c886; the audit's "Resolution"
  section has the details.
- Gates v2: e268fcb and 54dd110, merged 12:20 Pacific. Noise tests on 54dd110: funds 3 of 200 (1.5%), stocks 6 of
  200 (3.0%), both within the 5% limit (f8f86fe). Stacks: run after this merge, on the merged code.
- The counted run waits on the code's lock (`runner.check_v2_in_force`) until the three v2 noise tests have passed.
  If the stack test passes more than 5%, gates v2 is not used for H042 and the card waits for the owner (RULES-V2
  item 9; the card's Tombstone).

## What no one has computed before the run
No return, cost, Sharpe, twin, scramble or gate result of H042, of any of its sleeves or of any neighbour, on real
prices. The reviewer and the lead computed positions, choice sets and data checks only, through 2021-12-31.
The exceptions, both disclosed in the audit:
- the stack noise test's chance stacks, which are its calibration;
- one 2-stack timing trial on the old generator.
