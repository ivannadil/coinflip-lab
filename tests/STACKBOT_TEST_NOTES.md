# The stack bot's blind tests: notes

`tests/test_stackbot_spec.py` (with `tests/_stackbot_spec_support.py`) tests the stack bot, card H043's shadow bot,
from `research/drafts/stack-2/BOT-SPEC.md` (aba09bc), `BOT-SPEC-DECISIONS.md` (616dfd9, which wins over the spec) and
the card (which wins over both), plus the research code the bot calls at 616dfd9. The builder's branch was never read.

- **103 tests** in the blind phase, 104 since the reconciliation (one test of the build's fund reading added). On a
  branch without `qlab/stackbot` every one of the 103 failed with an ImportError naming the missing module (the
  module-scoped base run raises it at setup) and with nothing else.
- **Made-up data only.** Worlds of 60 to 160 stocks on the real XNYS calendar from 2025 to 2027, so every booked
  session is after 2026-11-27. No network (a tripwire also covers `qlab.data.minute._get`), no `.env` (reads of the
  real one fail the test), no live folder (every bot runs in a throwaway `QLAB_HOME`).
- **Run time** on this Mac against the throwaway reference: about 5 minutes. The base run (a first run on 2026-12-15
  and one run per session to 2027-05-28) takes about a minute and is shared by most tests; scenarios restart from
  copies of its folder.
- **The oracle is the research code**, as the spec says the book is "the backtest's arithmetic applied forward"
  (`LSStockStack.all_decisions`, `held_weights` and `targets`, `ls_engine.run_ls` and its A3 components). The control
  is checked against a reference draw written from 9.3 and the lead's decision 3. The equity follows 10.2, and the
  line 13.1.

## Reconciliation with the build (2026-12-12, branch `stack-2-bot-int`)

The tests now run against the build (`qlab/stackbot/` of e9f47d2, the config re-sealed in b5b2f88, the evening step
of cb59954). Only the three test files changed; no rule check was loosened. Where the build and the spec's text
differed on a rule, the test was left failing and the difference listed for the lead; the lead's rulings of
2026-12-12 are recorded with each below. The assertions that were in dispute sit at the end of their tests, so
every other check in them runs first.

**Result** after the rulings (`pytest tests/test_stackbot_spec.py tests/test_stackbot_build.py
tests/test_stackbot_parity.py`, 16 minutes): 206 tests, 203 pass, 3 fail, no errors. This file: 104 tests, 102
pass; the 2 that fail are `test_D9_...` and `test_early_close_and_holiday_runs`, kept as they are for the build's fix
(ruling 2). The builder's files: 102 tests, 101 pass; the one that fails is item 4 below. `test_K1_...` passes since
the lead applied EVENING-STEP.md (cb59954). Before the rulings (ae6cd8e): 201 pass, 5 fail (`test_D2_...` and
`test_H4_...` too).

### Adapter changes (the interfaces the spec left open, now the build's)

| What | The blind guess | Now |
|---|---|---|
| The status `messages.line(status, now)` reads | `StackBot(..., readonly=True).status()` | `qlab.stackbot.bot.status(now=..., root=..., cfg=...)`, a module function that reads the ledger read-only (`Sim.status`, `bot_status`); `status_of` removed |
| The lab's stored files on the synthetic path (ambiguity 11) | written in the home and read by the bot | the build's `SyntheticProvider` reads no stored file (only `AlpacaProvider` does, on the live path). The harness still writes them, and now hands the provider one world (`served_world`): the feed's stocks, USO and UUP, and the 13 stored-file funds from the files' world, a missing row as no value and a scaled price scaled. In the scenario tests the routing of decision 2 is then the harness's, so a new test checks it where the build does it: `test_the_bots_fund_frames_read_the_stored_files_but_USO_and_UUP_from_its_own_alpaca_files` (`data.signal_fund_frames` on made-up stored files and made-up `var/stackbot/funds` files, `write_alpaca_fund_files`); the build's all-stored mode (`stored_only=True`) fails its three USO and UUP checks |
| The vendor check's two sides | the stored files and the bot's own Alpaca fund files | `SyntheticProvider(frames=(alpaca, yahoo))`, built from the feed (USO, UUP) and the files' world, cut at the run's session (`vendor_frames`) |
| ^IRX's retrieval time | the manifest's `retrieved_at` | also `SyntheticProvider(irx_retrieved=...)`, when a test sets one (`provider_hooks`) |
| `book.dollars(...)` | not called | called with the build's arguments (`call_dollars`), in `test_F10` |
| Appendix B's `{book}` for the stack book | "stack" | "stack" or the build's "card's" (`STACK_BOOK_WORDS`), in `test_G1_an_unexplained_restatement...` |
| How a `StackBot` runs at a time | `run_due`, else `run`, `tick`, `run_once` | unchanged: it finds the build's `run(now)` |
| The costs of `test_R5`'s positions-only bot | none given | `made_up_costs(w)`. The build loads its costs on the position path too (`_paths` calls `costs()`, so `book.lab_costs()` reads the measured table), and `qlab.data.stocks.SPREAD_SUMMARY` is fixed when the module is first imported: run alone, this file first imports it inside `test_A9`'s throwaway home, and R5 then failed with FileNotFoundError (with the builder's files collected first it read the repo's real table and passed). Its rule checks are unchanged: `run_ls` and `dollars` still raise if called |

### Item 2: the start refusal is the spec's rule

Section 4: "With `positions_only=True` ... the config's start check is then skipped" (so without it the check
applies); section 5: "`start` must be 2026-11-30 or later (rule R5), or the config is refused"; F10: "A config with
`start: 2026-11-27` is refused." The build's `StackBot` raises `StackConfigError` for a start before 2026-11-30
unless `positions_only`. So `test_F10` no longer expects a bot to run from 2026-11-20. It now checks that
`NO_BOOK_ON_OR_BEFORE` is 2026-11-27; that `book.dollars` raises `NoLookError` for 2026-11-27, 2026-11-20 and
2021-06-30 and not for 2026-11-30; that a config forced to start on 2026-11-20 is refused (no decision, booking, fill
or holding recorded); and that a world started on the earliest allowed day, 2026-11-30, makes its first run that
evening (the decisions of 2026-11-30 and of the week-end 2026-11-27 in force) and books 2026-12-01 and 2026-12-02
only.

### Rule disagreements, and the lead's rulings of 2026-12-12

**1. What the queue holds, and so the first-run line's HOLDS** (`test_D2_...`, `test_H4_...`).
- The spec: 6.3 step 7, "Record the targets in force at t+1 against `H(t)` for both books"; 10.3, "The queue at t.
  For each book, the target in force at t+1 against `H(t)`. The target comes from `LSStockStack.targets` if it
  exists (A4)"; D2, "the queue covers the targets at t+1"; 13.1, "at the open of <d+1> it buys <HOLDS of the
  queue>, its control <HOLDS of the control's queue>".
- The tests' reading (ambiguity 1): the queue lists every key whose target at t+1 is not zero, netting residuals
  below the band included, and the first-run line counts them. In the base world: "it buys 77 long / 72 short
  (gross 45%), its control 85 long / 64 short (gross 39%)".
- The build's reading (BOT-BUILD-NOTES reading 9, and the builder's
  `test_d10_the_queue_lists_only_changes_of_at_least_the_band`): only changes with |target - H(t)| at least the band
  are queued. Its line: "it buys 69 long / 62 short (gross 45%), its control 67 long / 49 short (gross 39%)".
- Measured on the base world: the build's queue is exactly the targets with |T| at least 0.0002; the keys it leaves
  out (18 in the card's book, 33 in the control) all have |T| under the band (largest 0.000191); every target it
  records equals `LSStockStack.targets`. What the first open actually buys (the engine's held weights at
  2026-12-16) is 69 long / 62 short in the card's book and 67 long / 49 short in the control: the band keeps the
  residuals out. So the build's line says what the open buys; the spec's words say "the targets in force".
- **Ruled: the build's reading stands.** The queue holds the changes at or above the band, and the line counts
  what the next open actually buys (69/62, control 67/49): the line is true to what happens, and keys under the
  band are never traded. The tests follow it:
  - `Oracle.first_run_line` reads HOLDS with `queue_holds_banded`; the targets reading (`queue_holds`) is gone.
  - `test_D2` requires the queue at 2026-12-15 to be exactly the targets with |T| at least the band (each target
    equal to `LSStockStack.targets`, held zero), and that the world has residuals under the band that are left out.
  - `test_H4` also checks that this HOLDS is what each book holds at the close of 2026-12-16.
  - The rebalance clause follows the same queue: the oracle's `rebalances` no longer calls a decision day whose only
    differences are residuals under the band ambiguous; such a day has an empty queue and no clause. `test_H5` now
    checks all 113 booked lines of the base run (before, it skipped the seven N2 week-ends of that kind) and
    requires at least one such day among them.

**2. A repeated run of a session already done changes the ledger** (`test_D9_...`,
`test_early_close_and_holiday_runs`).
- The spec: 6.3, "Every step is idempotent: a step already done is skipped"; D9, "The same run twice gives the same
  `Ledger.dump()`"; 6.6, "A run that ends with incomplete inputs or an error records the cause on t's session row.
  `pending` then starts another run at each tick for the first five attempts on that session"; 6.4, "Holidays and
  weekends have no session and no run".
- The tests' reading (ambiguities 25 and 26): `attempts` counts the runs that end with the session incomplete (6.6's
  retry budget), so the same run again changes no table but `runs`; so does a run started at noon on Christmas Day
  when 2026-12-24 is done.
- The build's reading: every run of t adds one to `sessions.attempts` (and sets `last_attempt`) and writes t's data
  report again (`data_days.detail` holds the run's time). The build's own `Ledger.dump()` keeps both columns; the
  builder's `test_d9_the_same_run_gives_the_same_ledger_and_a_second_run_changes_nothing_booked` drops `attempts`
  and `last_attempt` from the sessions rows before comparing a second run.
- Measured: the same run twice changes only `sessions.attempts` of 2026-12-21 (1 to 2); the Christmas-noon run
  changes `sessions.attempts` of 2026-12-24 and its `data_days.detail` (its "at"). No decision, book, check or line
  changes. Through the tick nothing runs on Christmas anyway (`pending` finds nothing due).
- **Ruled: the tests' reading stands.** "A step already done is skipped" and "the same run twice gives the same
  `Ledger.dump()`": the build will be fixed, on another branch, so that a run for a session that is already
  complete is a true no-op (`attempts` unchanged, the data report untouched). `test_D9_...` and
  `test_early_close_and_holiday_runs` are kept exactly as they are, and fail until that fix lands.

### Item 4: the builder's failing test

`test_h11_h12_status_writes_nothing_makes_no_request_and_has_every_prefix` fails on its second half, not on the seal.
Its assertion is `"rules unchanged since sealed (fingerprint " in text and "kill levels: not set (no counted run
yet)" in text`; pytest prints the whole expression, which starts with the seal. The status it reads says
`rules unchanged since sealed (fingerprint 8b8a12fbec213b0b)` (that half passes, and
`test_the_shipped_config_is_switched_off_and_sealed_to_this_code_and_card` passes: card sha256 1024699a... and the
fingerprint agree with the code). The other half fails because the status now says `kill levels: drawdown 0.3% (95%
level 4.4%, 99% level 5.5%; from prelock.json)`: main's `research/reports/H043/prelock.json` (8198599) is on this
branch, with `evidence.drawdown_1y` p95 0.0442 and p99 0.0547, and the test's bot reads the repo's own research
folder. BOT-BUILD-NOTES ("The label and the kill levels") expected exactly this once that file is on the branch. It
fails the same way run alone, so it is not an effect of the other files.

## Where the tests guess, and where to adjust at integration

The spec fixes module and class names (section 4), table names (section 12), the line's text (13.1, Appendix B) and
the command names (16). It leaves several interfaces open. Every guess sits in `tests/_stackbot_spec_support.py`, and
each one fails with a message starting `[adapter]`, so a mismatch shows as an adapter fix, not a rule failure. The
table is the blind phase's; what changed at the reconciliation is in "Adapter changes" above.

| What is open | How the tests read it |
|---|---|
| How a `StackBot` is told to run at a given time | `bot.run_due(now)` (as D09 and the options bot), else `run`, `tick`, `run_once` |
| What `messages.line(status, now)` is given | blind: `StackBot(cfg, root, provider, readonly=True).status()`; now the build's `qlab.stackbot.bot.status(now=..., root=..., cfg=...)`. The three cases with no bot (config not in place, no ledger, ledger unreadable) go through `qlab stackbot status --line` |
| The ledger's column names (section 12 describes them in words) | tolerant lookup by likely spellings (`night_weight`/`night`, `e_open`/`equity_open`, ...); books `stack` and `control`; sides `long` and `short` |
| `dollars(...)`, `fills(...)`, `draw(...)`, `Spell` | not called: the worked example is checked through the booked `marks`, `fills` and `positions`. Since the reconciliation `test_F10` calls `dollars` with the build's arguments (`call_dollars`) |
| `window(data, end, n=...)` against its calls `window(as_of(...), INPUT_SESSIONS)` | the adapter reads the signature |
| `decide_at`'s answer | a dict by sleeve or a sequence of Decisions, indices into the window |
| `SyntheticProvider(full, fail=...)` | `fail` is never used: failures are made in the world (the feed) or in the lab's stored files. Since the reconciliation the provider is given `frames` and `irx_retrieved`, and the 13 stored-file funds are served from the files' world |
| The fingerprint for a test config | `qlab.stackbot.fingerprint.behaviour_sha(params)` (named in 8.5), cached for the session |
| `runner.run`'s keywords | `run(root=..., hook=..., hard_budget=...)`, as the options bot's |
| The lock file and `last_start.json` | written by the bot's own `bot_lock` and `launch`; only `runner.holder(root)["started"]` is read back |

## The ten likeliest misreadings, and the tests that catch them

1. **All 15 signal funds from Alpaca**, the spec's design before the lead's decision 2 (SPY, IEF, HYG, GLD and the
   nine sector funds come from the stored files; only USO and UUP from the feed).
   Caught by `test_the_funds_come_from_the_stored_files_but_USO_and_UUP_from_the_feed` (three variants) and
   `test_C2_a_signal_fund_without_todays_bar...`; since the reconciliation, in the build's own fund reading, by
   `test_the_bots_fund_frames_read_the_stored_files_but_USO_and_UUP_from_its_own_alpaca_files`.
2. **A missing fund input waits until the morning deadline** (spec 7.6, C4) instead of the lead's cutoff before
   17:00 New York, or a decision made late once the fund arrives.
   Caught by `test_C2_...after_the_cutoff_and_never_late`, `test_C4_month_end_sector_files...` and the funds test
   (runs at 17:05 and 18:00).
3. **The control drawn as G3's twin**: eligibility over the whole spell, or ignoring what the control's sleeve held
   at its previous decision; spells redrawn at each decision; the twins' seed `[43, 0]`; long and short drawn in the
   wrong order.
   Caught by `test_E1_...reference_draw...`, `test_E1_the_generator_state...`, `test_E2_...`, `test_E3_...` and
   `test_E4_a_spell_with_no_eligible_key_is_dropped_for_its_life`.
4. **The cash arithmetic of 10.2**: interest credited on the first trade session, short proceeds earning T-bills,
   idle cash earning nothing, the trading cost or fill values taken on the previous close's equity.
   Caught by `test_F1_F2_H10_the_worked_example_of_10_7...` (every figure to $0.000001), `test_F2_...`,
   `test_F_the_equity_chain...`, `test_F3_...` and `test_F8_...`.
5. **The research run's costs**: the half-spread table cut to 2021 (`LSCosts.pre_lockbox`, what the stock runner
   uses) or costs doubled (G4).
   Caught by `test_F11_the_default_costs_read_the_full_measured_table...` and `test_F11_trading_costs...`.
6. **A missed decision made late, or replaced by cash**, instead of SKIPPED with its sleeve carrying (decision 6).
   Caught by `test_D4_...skipped_and_its_sleeve_carries`, `test_D5_...` and `test_C2_...` (held weights and the
   equity follow the carried decision).
7. **The line's numbers**: a value that rounds to zero printed `-0.00%`, the wrong decimals, gross counted on one
   side, HOLDS of the first queue, `rebalances` on a month-end whose decision was not made.
   Caught by `test_H5_...` (every booked session of the base run), `test_F1_F2_H10_...`, `test_H4_...`,
   `test_C4_...` and `test_D7_...`.
8. **Fills on the decision evening**: booking t+1's open in the run of t, or at the close instead of the official
   open.
   Caught by `test_F_fills_are_at_the_next_open_and_recorded_by_the_next_evening` and `test_F1_F2_H10_...`.
9. **The tick hook built like the other two**: alerting Discord on failure, running before the options bot, or
   taking `(now, notifier)`.
   Caught by `test_A1_...`, `test_A2_...` and `test_A3_...`.
10. **Kill levels as MASTER-PROMPT's ladder** (a suspension, or no more decisions after a level) instead of flags
    for a review.
    Caught by `test_G2_kill_levels_flag_a_review_and_never_stop_the_bot` (both level sources).

Close behind:
- the blank next session given t's universe instead of t+1's (`test_C5_...`, at a month boundary);
- a late catch-up booking still counted clean (`test_G1_a_session_booked_after_the_next_open...`);
- an unexplained restatement still counted clean (`test_G1_an_unexplained_restatement...`);
- a stop not restated, or restated with the wrong cause (`test_F6_...`, three variants);
- the notice from twelve losing months, or after 11 month-ends (`test_G3_H9_...`).

## Every ambiguity found, and how the tests read it

**The line and the status (13)**
1. *HOLDS of the queue* (first-run line). The queue is "the target in force at t+1 against H(t)". With contract
   addition A4 (`LSStockStack.targets`, which exists) the target is T, so HOLDS counts T's non-zero weights,
   including netting residuals below the band. Every world tried had 13 to 23 such residuals, so the other reading
   (only what the band lets the open buy) gives different counts. The blind `test_H4` pinned the targets reading;
   the build took the other one, and the lead ruled for it (disagreement 1 above): HOLDS is now what the open buys,
   the targets at or above the band.
2. *"rebalances at the open of <d+1>"*. A decision day whose queue has a change of at least the band rebalances
   under every reading. The spec's 2026-12-31 example (a month-end without a decision) shows that residuals below
   the band do not count. The blind `test_H5` skipped decision days whose only differences are such residuals.
   Since the ruling on disagreement 1 (the queue holds the changes at or above the band) such a day has no clause,
   and `test_H5` checks every booked line; C4 and D7 assert the clause's absence where no decision was made.
3. *ERROR on a decision day still waiting* for an input. The 13.1 example shows `ERROR: no decision (...)` with the
   waiting reason; `test_C2` and `test_C4` assert it.
4. *MISSED and FAILED texts*: `{d}` can be read as the deadline's date (2026-12-21) or the session's (2026-12-18).
   Both are accepted.
5. *A catch-up booked after the next open* has no Appendix B text. The tests require only that the reason names the
   session's date ("every reason text names its session's date or deadline").
6. *Several warnings*: when p99 is reached, whether the p95 text is shown too, and the order of a kill level and the
   notice when both apply. Past p99 the 99% text must appear; past p95 only, exactly the 95% text; with the notice,
   either order.
7. *"Not booked yet (due ...)"* is read as no lock, no attempt recorded for the session and no start after its run
   time, within 5 minutes of the run time. A run that died is read from `last_start.json` without a later finish,
   more than `DIED_AFTER` before `now`; the tests simulate the wall clock (`time.time` and `pd.Timestamp.now`).

**Decisions and data**
8. *The fund cutoff* (decision 2: "choose it in the spec, before 17:00 New York") is not chosen anywhere. The tests
   assume only that it falls after 16:21 and at or before 17:00: a fund missing at 16:18 waits (ERROR on the line),
   and still missing at 17:05 means FAILED, never decided later.
9. *C4 says FAILED "at the deadline"*; decision 2 sets the cutoff for a missing fund input. Decision 2 wins.
10. *A stored-file fund* (not USO or UUP) without the day's row on a day that is not a month-end has no fitting
    Appendix B text ("Alpaca had no daily bar" would be wrong for a Yahoo file). Its text is not asserted. On a
    month-end the sector files give `NO_DECISION_SECTORS`, whose text is the spec's example.
11. *Whether a synthetic run reads the lab's stored files* (^IRX and its manifest, the 13 funds, the sector files).
    Read as yes: they are the lab's files, not the provider's. The harness writes them in the home before each run,
    ending at the run's session, with ^IRX "retrieved" 10 minutes after that close (as the fund tick leaves them).
    Rows after the session would make the blank next session's fund values finite. The build reads them only on the
    live path; the harness now also hands them to its `SyntheticProvider` (adapter changes above).
12. *(g) "t+1's month list exists with 200 keys"* against the spec's own 120-key fixture. Read as "the list exists";
    the made-up lists have 150 stocks.
13. *C1's "150 wanted keys"* against the 120-key fixture. The worlds have 160 stocks with 150 on each list, and the
    tested days have no held stock off the list, so the wanted set is the list: 3 of 150 (exactly 2%) is booked,
    4 of 150 is not.
14. *The blank next session's corporate actions*: the spec says split 1 and dividend 0; the research
    `blank_session_after` leaves them NaN. Not asserted.
15. *B001's share-basis check on week-ends (7.5 j)*: the made-up sector funds have no split, so it is not exercised.
16. *The vendor check after decision 2* compares USO and UUP only, "on the days they overlap" (all days or the last
    252: either passes). C8's "flags one day off by 1%" conflicts with "ok when at least 99% of days are within":
    one bad day among about 300 is still ok. The test uses 3% of days off by 1% (differs, a worst day named, an
    incident, the clean count unaffected).
17. *The first run's inputs*: whether the two first-run decisions store npz files. `test_D8` counts decision days
    after the first run, and requires the kept files to be the last 20 of whatever rows exist.

**Books, restatements, checks**
18. *The card sha in the config*: the spec says the card at 23ce770, but the card was amended (Amendment 1) since. The
    tests seal the current file's sha256, which is what `problems()` must compare with.
19. *A restatement in a catch-up run*: the adjustment is read as applying to E_prev of the first session the run
    books. The first differing session for a failure is L and for a plain stop L+1; neither is asserted.
20. *The kill measure's running peak*: with or without the starting 1.0 (the bootstrap's starts at the first
    return). Only sessions after the book first rose above 1.0 are asserted, where both agree.
21. *The spec's example levels* (p95 0.05, p99 0.08) are never reached by a made-up beta-neutral book in a few
    weeks. The tests use 0.4% and 0.6%, and for the CSV source the levels that `bootstrap_max_drawdown` computes
    from a made-up `prelock_daily.csv`.
22. *Levels from the CSV* when `prelock.json` exists without `evidence.drawdown_1y`. Read as "that is absent" meaning
    the field; the meta must hold the sha256 of one of the two files.
23. *The control's decision when drops empty a leg*: its cash flag (`ls_twins` sets cash; the spec copies the real
    one). Not asserted; its held weights are zero either way.
24. *An `events` row's weight* (H- or H): tested on a stock not traded that day, where they are equal.
25. *`attempts`*: counted for runs that end with the session incomplete, so that a repeated complete run changes
    nothing (D9). I5 needs five failing attempts. The build counts every run: disagreement 2 above, where the lead
    ruled for this reading.
26. *D9, "the same run twice gives the same Ledger.dump()"*: read as idempotency (a repeated run changes no table
    but `runs`) and reproducibility (a second home ends with the same ledger). Compared without the `runs` table,
    the home's path, wall-clock stamps, process ids and the npz sha256s (a zip stores its members' times, so two
    saves of the same window differ by a few bytes). The build's rerun changes `attempts` (and, when run later, the
    data report's time): disagreement 2 above, where the lead ruled for this reading.
27. *The clean verdict of a decision day* needs `replay_stored`, made by the next run. While pending, the decision
    day's line shows no ERROR.
28. *A config forced to start before 2026-11-30*: `load` (or `problems`) refuses it, so a build may never try to
    book a session on or before 2026-11-27. The blind `test_F10` asserted only that no such session is ever booked.
    The build's `StackBot` refuses such a config itself (section 4's start check), so `test_F10` now checks the
    refusal, `dollars` raising `NoLookError`, and a world started on 2026-11-30 (item 2 above).
29. *A positions-only bot's start* on 2021 data: the config refuses it, so the test sets `start` on the config object
    itself; the spec says the start check is then skipped.
30. *Whether `run_due` itself refuses inside the forbidden interval* (the runner never starts one there). Only
    "nothing booked for 12-24 at 13:16" is asserted.
31. *`REASONS`' raw strings*: Appendix B's `{HH:MM}` is not a valid Python format field, so the raw strings are not
    asserted, only the rendered texts.
32. *A worked example inside the rules*: the stack's own `decisions()` needs every sleeve live (D*), so the five
    stocks of 10.7 sit in a 60-stock market and the patched `held_weights` and `targets` act only on that world (a
    marker key), leaving the fingerprint's data alone.

## Not covered, and why

- **The live provider** (Alpaca through the fence): C6 (`StackSource.year_bars`), C9 (FakeGet's paths and `end`),
  C10 (members' raw rows and the ranking) and the live half of the funds' sources. The spec names no constructor for
  the live provider and its data step needs research caches; a blind fixture for those would test my guesses more
  than the bot. The synthetic tests cover the sources' rules (decision 2) and the A6 scan covers the network path.
- **J** (real data, positions only), **L** (the whole suite and the bank check): the builder's.
- **The notice turning off** at a month-end at or above the control: the 13th month-end is 2027-12-31, beyond
  `qlab.cal`'s calendar today (it ends 360 days ahead).
- **I4's soft budget** (steps after 600 seconds wait for the next run): the `deadline`'s units are open.
- **`run --dry-run`, `seal`'s output, the backup rows (N10), `docs/STACK-BOT.md`**: outside behaviour the spec
  pins.

## Validation before the build

A throwaway reference of the spec (a scratch copy of the repo with `qlab/stackbot`, the tick hook, the CLI
registration and the prompt change; never committed) passes all 103 tests. Writing it found three reference bugs
the tests were right about: a rerun counted another attempt and another vendor check (D9), and a run stopped in the
middle of a decision day never drew the control on restart (E6).

Misreadings planted one at a time in a copy of the reference, each run against the tests meant to catch it. M16 (costs doubled)
first slipped through: the default-costs test checked only the rate, so it now also checks that the day's trading cost
is the sum of its fills' costs. Then every one was caught.

Caught 65 of 65.

| # | Misreading planted | Caught by |
|---|---|---|
| M01 | the run is due at the close plus 20 minutes, not 17 | `test_B1_B5_run_time_is_the_close_plus_17_minutes` |
| M02 | the forbidden interval starts 60 minutes before the open | `test_B2_may_start_is_none_outside_the_forbidden_interval` |
| M03 | a week ends on Friday (not the week's last session) | `test_B4_deciding_sleeves_follow_the_calendar_in_R6_order` |
| M04 | a month ends on its last calendar day | `test_D1_every_stored_decision_is_the_research_decision_at_its_session` |
| M05 | the decision deadline is the next open itself | `test_B3_the_decision_deadline_is_the_next_open_minus_100_minutes` |
| M06 | the latest due session needs the run time strictly passed | `test_B6_the_latest_due_session` |
| M07 | the blank next session takes t's universe, not t+1's | `test_C5_a_next_session_that_is_not_blank_stops_the_decision` |
| M08 | 2% of wanted stocks without a bar already stops the booking | `test_C1_F5_up_to_2_percent_of_wanted_stocks_without_a_bar_is_a_halt...` |
| M09 | the decision window is 200 sessions | `test_D1_decide_at_on_the_window_equals_the_decision_on_the_whole_hi...` |
| M10 | all 15 funds from the stored files (USO and UUP too) | `test_C2_a_signal_fund_without_todays_bar_fails_the_decision_after_t...` |
| M11 | all 15 funds from the feed (the spec before the lead's decision 2) | `test_the_funds_come_from_the_stored_files_but_USO_and_UUP_from_the_...` |
| M12 | a missing fund input waits until the morning deadline, not the cutoff | `test_C2_a_signal_fund_without_todays_bar_fails_the_decision_after_t...` |
| M13 | the ^IRX check is skipped | `test_C3_an_irx_file_not_refreshed_since_the_last_close_holds_the_bo...` |
| M14 | the ^IRX check reads the close of s, not s-1 | `test_C3_an_irx_file_not_refreshed_since_the_last_close_holds_the_bo...` |
| M15 | the default costs are the research run's table cut to 2021 | `test_F11_the_default_costs_read_the_full_measured_table_never_cut_a...` |
| M16 | the default costs are doubled (G4's scaled(2)) | `test_F11_the_default_costs_read_the_full_measured_table_never_cut_a...` |
| M17 | the first trade session earns a night's interest | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M18 | interest is paid on all cash, short proceeds included | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M19 | idle cash earns nothing over the night | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M20 | fills are valued on the previous close's equity | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M21 | fills are priced at the close, not the official open | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M22 | positions are valued on the open's equity | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M23 | a sign change is booked as a short or a buy, not a flip | `test_F_fills_are_at_the_next_open_and_recorded_by_the_next_evening` |
| M24 | a missed decision is made late by the next run | `test_D4_a_decision_no_run_reached_before_its_deadline_is_skipped_an...` |
| M25 | today is printed with one decimal | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M26 | a value that rounds to zero keeps its minus sign | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M27 | gross counts the long side only | `test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar` |
| M28 | a session stays 'not booked yet (due ...)' for ten minutes | `test_H6_H7_H8_a_session_not_booked_yet` |
| M29 | the stopped line never names the last booked session | `test_H1_a_config_not_in_place_or_switched_off_stops_the_bot_and_say...` |
| M30 | PASSED_GATES_PENDING_FDR is shown as passed | `test_G4_H2_the_label_comes_from_lab_db_read_only[PASSED_GATES_PENDI...` |
| M31 | status --line exits 1 when its line says ERROR | `test_H3_a_ledger_that_cannot_be_read_is_an_error_line_and_exit_0` |
| M32 | the tick hook alerts Discord when the stack bot fails, like the other hooks | `test_A2_an_exception_in_the_stack_bot_is_kept_in_out_only_and_chang...` |
| M33 | the stack hook runs before the options hook | `test_A1_the_tick_calls_the_stack_hook_once_right_after_the_options_...` |
| M34 | launch prepares its folder even when the config is absent | `test_A9_with_no_config_the_fund_tick_finds_the_stack_bot_off_and_cr...` |
| M35 | enabled: false does not stop the bot | `test_the_switch_and_the_stop_by_moving_the_config_aside` |
| M36 | the control's seed is the twins' [43, 0] | `test_E1_the_control_keys_equal_a_reference_draw_with_seed_43_3` |
| M37 | the control draws short spells before long ones | `test_E1_the_control_keys_equal_a_reference_draw_with_seed_43_3` |
| M38 | eligibility ignores what the control held at the previous decision | `test_E4_a_spell_with_no_eligible_key_is_dropped_for_its_life` |
| M39 | every real spell is drawn anew at each decision | `test_E1_the_control_keys_equal_a_reference_draw_with_seed_43_3` |
| M40 | eligible keys are taken in set order, not sorted by key | `test_E1_the_control_keys_equal_a_reference_draw_with_seed_43_3` |
| M41 | a kill level suspends the decisions | `test_G2_kill_levels_flag_a_review_and_never_stop_the_bot[prelock_json]` |
| M42 | the notice needs only 11 month-ends behind | `test_G3_H9_twelve_month_ends_behind_the_control_raise_the_notice_wi...` |
| M43 | a stop is not recognised as the cause of a restatement | `test_F6_a_stock_that_stops_trading_is_restated_on_its_fifth_session...` |
| M44 | a restatement's adjustment is recorded but not applied | `test_F6_a_stock_that_stops_trading_is_restated_on_its_fifth_session...` |
| M45 | a revision does not explain a restatement | `test_C7_a_revised_close_is_a_revision_that_keeps_the_session_clean_...` |
| M46 | a vendor difference makes the session not clean | `test_C8_the_vendor_check_compares_uso_and_uup_with_the_stored_files...` |
| M47 | the last 25 decision days' inputs are kept | `test_D8_inputs_are_stored_with_their_sha256_and_only_the_last_20_de...` |
| M48 | a session booked after the next open stays clean | `test_G1_a_session_booked_after_the_next_open_is_not_clean_and_the_l...` |
| M49 | an unexplained restatement keeps the session clean | `test_G1_an_unexplained_restatement_makes_the_session_not_clean` |
| M50 | a config problem does not stop the decision | `test_D7_a_config_problem_stops_decisions_but_not_the_books[card-no ...` |
| M51 | Rule 201's two tests are named the other way round | `test_F4_rule_201_blocks_new_shorts_until_the_first_open_without_a_r...` |
| M52 | a key without a bar is reported as band_or_cap | `test_C1_F5_up_to_2_percent_of_wanted_stocks_without_a_bar_is_a_halt...` |
| M53 | the first run records no queue | `test_D2_the_first_run_makes_the_decisions_in_force_buys_nothing_and...` |
| M54 | HOLDS of the first queue counts only what the band lets through | `test_H4_the_line_after_the_first_run_says_what_the_open_buys` |
| M55 | the first run's decisions in force are those before its own session | `test_D3_a_first_run_on_a_month_end_that_ends_a_week_makes_all_nine_...` |
| M56 | three quick retries, not five | `test_I5_retries_five_times_at_each_tick_then_every_20_minutes` |
| M57 | a stale lock is killed whatever ps says | `test_I2_a_lock_held_31_minutes_is_killed_only_if_ps_shows_a_stack_b...` |
| M58 | pending ignores the forbidden interval | `test_I6_pending_is_empty_inside_the_forbidden_interval` |
| M59 | the exact replay is always ok | `test_D6_a_stored_input_changed_before_its_replay_is_an_error_and_th...` |
| M60 | history_from is 252 sessions before the first decision | `test_D2_the_first_run_makes_the_decisions_in_force_buys_nothing_and...` |
| M61 | ex-dates of held keys are not recorded | `test_F7_a_split_and_a_dividend_on_one_ex_date_are_inside_a_shorts_n...` |
| M62 | a start before 2026-11-30 is accepted | `test_config_start_before_2026_11_30_is_refused` |
| M63 | the stack bot imports the Discord notifier | `test_A6_the_package_has_no_order_path_no_notifier_and_one_network_path` |
| M64 | the control book is booked on the real stack's decisions | `test_E7_both_books_hold_the_engines_weights_every_session` |
| M65 | the fund cutoff comes before the run (16:00), so a missing fund fails at once | `test_C2_a_signal_fund_without_todays_bar_fails_the_decision_after_t...` |
