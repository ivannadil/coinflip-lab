# Stack 1 and rules v2: the owner's answers (2026-12-12)

Asked in the parent session's chat at about 09:55 Pacific, with three multiple-choice questions, after `PLAN.md` and
`RULES-V2.md` were committed (bfa108f). Quoted exactly, question and the option he chose.

1. "Should the lab switch to rules v2? In v2 the coin-flip twin test decides. The t≥3 test on return over cash and the
   alpha test become report-only. Fresh noise tests must show at most 5% of fake strategies pass (today it's 0.5%), and
   every old verdict stands." His answer: **"Yes, switch to v2 (Recommended)"**.
2. "To widen the fund stack, may I download about 4 MB of free public data? That's daily price history for 6 ETFs
   (USO, DBA, UUP, FXY, TIP, BWX) from Yahoo Finance, the lab's usual fund source, plus 7 Treasury yield series (DGS1
   to DGS30) from FRED." His answer: **"Yes, download them (Recommended)"**.
3. "When should the fund stack be built and tested? It runs in the background and touches no running bot. You'd only
   be asked again before its one lockbox look." His answer: **"This week (Recommended)"**.

At about 10:02 Pacific he typed: "work now and finish by monday.,.. so we are forgetting the stock bot and focusing
more on the options/fund stuff? how will the stack be used every day". So the build aims at Monday 2026-12-14.

## What the answers cover

- Rules v2 exactly as `RULES-V2.md` states it, in force for new cards only once fresh noise tests (funds, stocks,
  stacks) each show at most 5% of no-edge strategies passing. Every past verdict stands.
- The downloads named in question 2, each stored with its source, size and checksum (section below).
- Building and testing Stack 1 now: its card by `PLAN.md`'s inclusion rule, code, tests written blind, an independent
  review, a stack noise test, and one counted run.

## What they do not cover

- Stack 1's lockbox look: asked separately, after its counted run and audit.
- Promotion to shadow or paper, any change to a running bot, schedule, the data fence, a push to GitHub, or real
  money.
- D09, the options bot and the fund bots carry on unchanged.

## Downloads (filled in when done)

Done 2026-12-12 at about 10:02 Pacific (details and checks in `DATA.md` beside this file):
- **The six ETFs: downloaded**, about 560 KB stored in all, into the lab's cache through its own Yahoo source.
- **The seven FRED series: not downloaded.** fred.stlouisfed.org failed every request: the data endpoint returned no
  bytes for 60 and then 200 seconds, and the home page an HTTP/2 INTERNAL_ERROR at once, while federalreserve.gov
  answered normally. Nothing was taken from another source, because the yes named FRED. If FRED still fails when the
  card is written, XA10 is out by the inclusion rule: its data is not held.
