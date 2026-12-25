# Build lessons: tick these on every build

Started 2026-12-16 as item 5 of loop v2 (`research/drafts/loop-v2/PLAN.md`, on the owner's yes in `APPROVED.md` there).

**What the list is for.** The lab builds features in a separate git worktree. It writes tests blind from a spec, gets an
independent review, then merges into the live folder. Each item below came from a real finding: a past build review, a
fix-lane entry in the improvement bank, or a commit.

**How it is used.**
- Every build spec or `BUILD-CONTRACT.md` points to this file.
- The builder ticks the list before asking for review, and the reviewer ticks it again against the diff.
- When a review finds a new kind of mistake, add an item with its source. Never delete an item: like
  `research/memory/lessons.yaml`, the list is append only.

**How to read the citations.**
- Paths are relative to the lab's root.
- "Review" names a file in `research/audits/`.
- "B0xx" is an entry in `research/bank/bank.yaml` with `lane: fix`.

## 1. Tests that pin operator switches, real config or the real environment

1. [ ] Never let a test read an operator switch from the real config file; each test sets the switch itself.
   - From: commit ca029fd (D09 paper mirror switch: `cfg()` and `real_cfg()` read `config/stockbot.yaml`; turning it on would have failed 72 tests and errored 88); commit faef669 and PROJECT_STATUS.md line ~671 (the stack bot's shipped-config test pinned `enabled: false` and was rewritten on switch-on; it now checks the seal, card sha256, start, capital and control seed only).
   - Check: `grep` the new tests for reads of `config/*.yaml`; each one must either set the switch in a temporary copy or check only well-formedness (off with no words, or on with the owner's words).
2. [ ] Flip every operator switch in the build copy, both ways, and run the whole suite before the merge.
   - From: commit ca029fd ("Found by flipping the switch in the build copy only, before touching the live folder"); PROJECT_STATUS.md line ~671 (277 bot and tick tests passed with the switch on).
   - Check: the merge note records the suite result with the switch on and with it off.
3. [ ] Never run a counted run or an official noise test from a worktree; refuse a ledger that did not exist before the run.
   - From: `research/audits/stock-gates-review.md` S3 (a worktree `ROOT` made a fresh empty `var/lab.db`, so G9 saw 5 trials instead of the lab's count); fixed in commit 202aa0b (`stock_runner.check_ledger`).
   - Check: a test starts the runner on a path with no ledger and expects a refusal that creates nothing.

## 2. Ledger rows and official files, in the right order

4. [ ] Write the ledger verdict row first, then the official file the counted run waits for.
   - From: `h044-build-review.md` SHOULD FIX 1 (`noise_test_h044.json` was written before the `NOISE-H044` row; a locked ledger or full disk left a file that said ok with no row); resolved in commit dee399c.
   - Check: a test makes `record_verdict` raise and asserts the guard refuses; a second test pins the order (row, then file).
5. [ ] Commit a money-path change and the booking that uses it in one transaction.
   - From: `stackbot-review.md` SHOULD-FIX 3 (restatement committed, run dies before the booking, restatement lost; book ended $12.32 above the engine path); `options-bot-review.md` NOTE 10 (kill rule F's suspension written after CHECK's commit; fixed in 7909204).
   - Check: kill the run between the two writes in a test and assert the book still equals the compounded accepted path.
6. [ ] Make each bookkeeping phase wait for the previous session's same phase, and do older bookkeeping before today's decision.
   - From: B006 and B014 (stock bot CLOSE_BOOK did not wait for the previous one; older bookkeeping pushed a decision past 15:50); `options-bot-review.md` NOTE 11 (CHECK did not wait for the previous CHECK, cycles could overlap).
   - Check: a test where the previous session's phase fails then succeeds a day later; no cycle or gain is lost or double counted.
7. [ ] Never let a smoke run, a small `--n` or a dry run write an official file, a saved rule set or a ledger row.
   - From: `stock-gates-review.md` N3 (`noise-test --stocks --n 2` wrote the official report and a PASS/FAIL verdict row); fixed in commit 202aa0b (non-approved sizes write under a "not the calibration" name and never to the ledger); B015 (a manual `run-phase` dry run wrote into the live cache).
   - Check: run the command at tiny size on made-up data and list the files and rows it touched.
## 3. Guards that a refactor or another command could bypass

8. [ ] Put a guard in the code path every caller uses, and make it check every prerequisite, not one file.
    - From: `h042-build-review.md` SHOULD FIX 2 (`qlab research run --all` would have spent H042's one run before the v2 noise tests passed; fixed as `runner.check_v2_in_force`); `h044-build-review.md` NOTE on `check_h044_noise` reading the file alone; `h043-build-review.md` NOTE 5 (`refresh_derived` and `promote` let a `stocks_ls` card through).
    - Check: a test calls every entry point (`run --all`, the runner, promote, refresh) on a card whose prerequisite is missing and expects a refusal before anything is recorded.
9. [ ] Enforce a forbidden interval inside the run itself, and check it before any step that can raise.
    - From: `stackbot-review.md` SHOULD-FIX 1 (only the launcher looked at `may_start`; a failing look started a real run at 15:47, and a hand-typed `tick` did the same); B015 (manual `run-phase` had no window check).
    - Check: start the run function directly at 15:47 on a fake clock and expect no work and no refresh.
10. [ ] Make every wait path and first-run path carry a cutoff.
    - From: `stackbot-review.md` SHOULD-FIX 5 (the first run waited with no cutoff and could decide after 16:55); B014 (older bookkeeping pushed the decision past 15:50 or 15:58).
    - Check: a test that makes the input arrive after the cutoff and expects an ERROR with no decision.

## 4. Clocks, timezones, sessions and early closes

11. [ ] Read the clock again right before every irreversible action, and take it from the bot's injected clock, never the wall clock.
    - From: B007 (time read once per run, decision after 15:58); `d09-paper/MUTANTS.md` entries 1, 2, 5 (`>` vs `>=` at 15:49:30.000, one read for a sequence of requests, `pd.Timestamp.now()`); commit a1e6d51 (F5, time read again before each POST).
    - Check: a test that advances the fake clock between requests and asserts no request follows the cutoff; grep the diff for `now()`.
12. [ ] Test early-close days, the year boundary and long sleeps by name.
    - From: B036 (no 2027 file until the 2027-01-04 REFRESH, so decisions of 12-24 to 01-04 could not build); `d09-paper/MUTANTS.md` entry 4 (an early close must send nothing: 2026-11-27); `stackbot-review.md` section 4 (13:17 run on an early close, 12-24, 12-31, 01-04); B024 (run age counted hours the Mac slept); B013 (catch-up reached back five sessions only).
    - Check: the test list names each of these dates, and the sleep case uses a fake monotonic clock.
## 5. Data revisions, missing data and look-ahead

13. [ ] Treat a missing or not-yet-published value as unknown, never as 0 or NULL, and look again later.
    - From: `options-bot-review.md` SHOULD-FIX 1 (a read that "succeeded" with 0.0 for a dividend was cached for good); B035 (a missing close stored a NULL entry price that broke the next OPEN_BOOK); B003, B004, B005 (halt-day placeholders and feed stops read as real data).
    - Check: a test where the source answers empty on day T and fully on T+1; the value ends right and one alert says it came late.
14. [ ] Verify a vendor field's date meaning with a fake answer on the other date.
    - From: `options-bot-review.md` SHOULD-FIX 1 and NOTE 12 (Alpaca's `start` and `end` most likely run on `process_date`, so the ex-date window returned nothing; the stock bot's `declared_actions` assumes the same, left as a follow-up).
    - Check: a test whose fake answer is filtered on the payable date; the owner of `qlab/stockbot/feed.py:250-286` is told while that follow-up is open.
15. [ ] Make look-ahead and corruption tests run on the real class with corruptions that stay valid in form.
    - From: `h043-build-review.md` BLOCKER 1 (G0's blank and thin corruptions set `split` to NaN; `LSData.validate()` refused it; no test ran the real class, only a stub); fixed in commit 5eb4f69.
    - Check: one test runs `look_ahead` and `run_prelock` end to end with the real class on made-up data and expects G0 to pass for an honest stack and fail for a sleeve that reads the next session.
16. [ ] Keep post-cutoff data out of pre-lockbox runs, including cost and spread tables and volatility windows.
    - From: `stock-gates-review.md` S1 (20 key-years charged spreads measured 2022 to 2026 in a 2017-2021 run); B008 (twin volatility measured on the scored slice alone).
    - Check: a test asserts the cost loader returns nothing dated after the fence, and that a twin's matching window reads data before the slice.
17. [ ] Refuse a panel whose inputs disagree in scale, and add a corrections table for events the vendor misses.
    - From: B001 (fund bars raw while daily prices were split-adjusted: one family of rules looked better than it was); B002 (missed splits and spin-offs as fake -70% to +115% moves); `h042-build-review.md` NOTE 1 (XA09's scale check was a function nothing called).
    - Check: grep that each data check is called from the build or run path, and a test feeds a scale mismatch and expects a refusal.

## 6. Flaky, slow and stale tests

18. [ ] Never assert equality on a field that holds wall-clock time.
    - From: `h044-build-review.md` SHOULD FIX 4 (a row's `seconds` made the resume test fail 3 of 6 runs alone); resolved in dee399c.
    - Check: run the new test file 6 times in a row; compare rows without timing fields.
19. [ ] Put a review's failing demonstration in as an `xfail(strict=True)` test, and remove the mark in the same commit as the fix.
    - From: `h042-build-review.md` Resolution, `h043-build-review.md` BLOCKER 1 ("after the fix both xfail tests report XPASS, which fails the suite"), `h044-build-review.md` "Tests added"; commit 7d02c9e (`tests/test_bank.py` allows an open fix whose regression test is xfail strict); bank entries B033 to B035.
    - Check: `grep -rn xfail tests/` for the branch; each strict mark must match an open finding.

## 7. Messages and documents that say the wrong thing

20. [ ] Give each failure its own accurate message and show it where the operator looks.
    - From: `stackbot-review.md` SHOULD-FIX 2 and 4 (an unreadable config showed as "not in place" while the tick log filled at about 0.67 MB a day; `status --line` crashed on an unrelated import and could end the evening review); B018 ("Missed" when only data differed, "No run happened" after a raise, a burst of about ten messages); B033 (the weekly summary counted only baseline fill checks).
    - Check: one test per failure cause asserts the exact line and exit code 0; a test that breaks an unrelated import still prints an ERROR line.
21. [ ] Name the thing correctly: the fund bots are not the stock bot, and every message says SHADOW, PAPER or UNPROVEN when it is.
    - From: B034 (the evening note said "no stock bot had a position" while D09 held 17 to 19 stocks); commit 58046bb (every options-bot message says PAPER in its own text); `stackbot-review.md` verdict (the line carries "SHADOW, UNPROVEN").
    - Check: grep the message templates for the bot and stage words; read one rendered message for each bot.
22. [ ] Update the operator's page and the prompts in the same change as the behaviour.
    - From: `options-bot-review.md` SHOULD-FIX 2 (`docs/OPTIONS-BOT.md` still described the old decision moment; someone could "fix" the code to match); `stackbot-review.md` SHOULD-FIX 4 (the evening skill's fourth edit was optional and the review could stop before its note); `stock-gates-review.md` N6 (no RESEARCH_LOG or status entry with the code).
    - Check: grep the docs for each renamed phrase and constant; confirm the log and status entries are in the merge.

## 8. The spec, the card and the code disagreeing

23. [ ] Make the code's gate bar, the card's stated bar and the noise test's bar the same number, or write the difference into an amendment before the run.
    - From: `h044-build-review.md` SHOULD FIX 2 (card says about 0.72 a year; the counted run's G9 reads about 0.82 to 1.00); Amendment 2 in commit dee399c.
    - Check: compute the bar both ways on made-up data and compare with the card's text.
24. [ ] Settle any reading the card leaves open in writing before the counted run, and keep the card's opening note in step with its status.
    - From: `h043-build-review.md` SHOULD FIX 1 (neighbour 1 falling back to equal shares in six mid-window months; settled in Amendment 2, commit 5eb4f69); `stock-gates-review.md` S4 (H037's note still said AWAITING_DATA; the card hash is frozen after the run).
    - Check: each "reading" in the build notes has a dated line in the card or approved file.
25. [ ] Make chance twins and stacks keep the card's holding pattern and remove only the information; calibrate on the same kind of rule as the card.
    - From: `h042-build-review.md` SHOULD FIX 1 (chance stacks about 10 points less invested, 54% more turnover; fixed in 2f3c886); `stock-gates-review.md` S2 (G3 passed 9% to 11% against 5% nominal for an event-timed rule).
    - Check: a test compares exposure and turnover of the chance stacks with the card stack's.

## 9. Added from loop v2 (2026-12-16)

26. [ ] Have an independent agent recount any count you publish, from the raw source, before showing it.
    - From: `research/drafts/loop-v2/FAILURES.md` ("This memo was checked"). The recount matched all 67 groups, and
      also found that the memo and its script treated held-back looks differently.
    - Check: the write-up names the recount and its result.
27. [ ] A checkpoint, monitor or critic may ask the owner. It never changes a label or a stage, and never reopens a
    rejected card, by itself.
    - From: the limits check of `research/drafts/loop-v2/PLAN.md` item 4. Its first draft let a checkpoint relabel a bot;
      the stack bot runs the REJECTED H043. Compare `research/bank/D09-forward-test.md`: "UNPROVEN until the owner
      decides otherwise".
    - Check: a test reaches a checkpoint and asserts that the label, the stage and the ledger status are unchanged.

## 10. Added from the full review (2026-12-24)

28. [ ] Compare a download with what is already stored before it replaces it, and write every file whole or not at all.
    - From: `research/bank/bank.yaml` B040 (on 2026-12-23 a file without the row of 12-22 replaced a good one), B042 and
      B043 (a file without its record; raw closes over adjusted ones; an empty answer over a history).
    - Check: a test stores a good file, offers a worse one (a lost day, an empty answer, another scale, a write that
      dies half way) and reads the good one back.
29. [ ] Check the whole stretch of data a rule reads, not only its last row.
    - From: B040 (the fund tick looked at the last row only); `research/bank/2026-12-24-sweep.md` (the stack bot still
      looks at the decision day only).
    - Check: a test takes out one earlier day and expects a refusal that names it.
30. [ ] Do not count a message as said until it was delivered.
    - From: B041 (the warning of 2026-12-17 never arrived, and the lab believed it had).
    - Check: a test cuts the connection and the message still arrives on a later run.

## Not on the list yet (real, left out to keep it short)

- The list is a selection: each cited entry is real, but not every instance is listed.
- Dropped for the cap: the D09 network and `.env` fences (`d09-paper/MUTANTS.md` entries 7-10); atomic writes (B011) and a vendor-lag margin (options NOTE 2, B010); both are real and can be added.
