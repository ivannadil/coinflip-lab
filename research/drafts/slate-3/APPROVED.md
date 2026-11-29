# Slate 3: the owner's instruction

Paper trading only. Written 2026-11-29, before any slate-3 rule was run on real prices.

## The owner's words

When approving slate 2 (2026-11-29, about 10:45 Pacific), the owner wrote:

> Be careful for bugs, if none of them still work, turn up the creativity a notch

None of slate 2's nine passed. Later the same day, while slate 3 was in research, he added:

> At the end if NOTHING still works then maybe we come up with certain rules that if any stocks go out of, we do
> certain stuff like buy or sell that gives us a profit, and during trading days we monitor ALL of the stocks ...

The second message assumes slate 3 is tested ("if NOTHING still works"). These two messages are the approval to
run slate 3 past the lab's six-a-week limit: 8 ideas, 21 runs, all on the daily engine.

## What it covers, and what not

- The eight drafts T01 to T08 are registered as H029 to H036 (only id and status change) and run through the
  daily pipeline in one call, so the batch false-discovery check covers them. Gates unchanged. A card that passes
  every pre-lockbox gate gets the clean-room audit and its one lockbox look; promotion needs its own yes.
- T09 waits for data. League 3 has no entrant.
- Not covered: the stock scanner of the second message (`docs/STOCK-SCANNER-PLAN.md`), which needs downloads and
  a decision on short selling; any push; any background job.

## Settled before the run

- As for slate 2: one agent builds, another writes tests from the drafts alone; a signal-only count (no returns)
  before the run; a clean-room recomputation of anything that passes or nearly passes.
- T08's fitted model: the builder adds a test in which the same model fitted on the whole sample (a planted leak)
  must fail the look-ahead test, as the README asks.
