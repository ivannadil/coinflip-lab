# The stack bot (card H043, "Stack 2"): independent review before the merge

**PAPER only, SHADOW only.** Reviewed: branch `stack-2-bot-review` at cb59954 (main, the bot and the evening-review
step; worktree `/Users/ishanv/coinflip-lab-s2botrev`), the diff `git diff main...HEAD` (`qlab/stackbot/*`, the
`STACK_BOT` hook in `qlab/live/tick.py`, `qlab/cli.py`, `config/stackbot.yaml`, `prompts/evening-review.md`,
`docs/STACK-BOT.md`, `OPERATIONS.md`). Read against, in order of precedence: the card
`research/hypotheses/H043-long-short-stock-stack.md` ("The shadow bot", R3, R7 to R9), `BOT-SPEC-DECISIONS.md`,
`BOT-SPEC.md`; with `BOT-BUILD-NOTES.md`, `EVENING-STEP.md` and `APPROVED.md` (the owner's words). The tick, D09's
runner, feed, clock and universe, and the options bot's runner were read to compare patterns. Written 2026-12-12
(Saturday night, Pacific) by an independent reviewer session. No bot code was changed.

**Rules kept.** No network (every run had a socket and requests tripwire). No `.env` read. No bot command against the
live folder or its `var/`. The live research caches were read only, through the worktree's `data/cache` symlink; a
marker file shows nothing under the live `data/cache` changed during the review. No return of H043 on real prices: the
only books run after 2026-11-27 used made-up prices (a fake market-data host or made-up data).

**What was run**
- The builder's tests (`tests/test_stackbot_build.py`): 93 of 94 pass. The one failure is a stale test (NOTE 5).
- The blind tests (`tests/test_stackbot_spec.py`, read only, being reconciled elsewhere): 38 pass, 3 fail, 62 error at
  setup on adapter guesses (`[adapter] StackBot has no status()`). Not used as evidence either way.
- Not run: `tests/test_stackbot_parity.py`. Its `build_ls_data` goes through `panel.load_year_bars`, which rewrites
  `data/cache/stocks/bars30/<year>.npz` in place when that file is stale, and the worktree's `data/cache` is the live
  folder's. The review's own stored-data test uses the bot's source instead (never that writer; patched to raise).
- Scratch measurements, not committed: twelve sessions (2026-12-15 to 12-31) and two of January 2027, each as a fresh
  process (as `qlab stackbot tick` is), on the real research caches with the builder's fake Alpaca host (made-up prices
  after 2026-11-27) into a scratch folder; `launch` timed with a three-week ledger; the hook's log output for a bad
  config; the request count of one day's data step at five dates up to 2027-11 (NOTE 1).
- The review's tests, `tests/test_stackbot_review.py`: 11 passing tests for the isolation claims and 8 strict xfails,
  one or two per defect below (19 tests; the slowest, on the stored caches, takes about 90 s).

## Verdict

**No blocker.** The stack bot cannot change, delay or break the fund tick's phases, D09 or the options bot in normal
operation: its hook runs last in the tick and takes 2 to 8 ms once its modules are loaded; it runs in its own process,
lock and folder; it writes nothing any other bot reads; and its 14 to 26 Alpaca requests at 16:17 normally end before
D09's 16:20 phase and stay far under the key's 200 a minute. The cross-effects found are all failure-mode ones, and
they should be fixed before the lead switches it on: a config typo floods the fund tick's log while the line says "not
in place" (SHOULD-FIX 2), a look that fails can start a run inside market hours (SHOULD-FIX 1), and a failing status
line can end the evening review before its note, which also carries D09 and the fund bots (SHOULD-FIX 4). One
money-path defect loses a restatement for good when a run fails at the wrong moment (SHOULD-FIX 3).

## BLOCKER

None.

## SHOULD-FIX

### 1. The forbidden interval is enforced only by the launcher's look

- **Where.** `qlab/stackbot/runner.py:178-185`: when `pending()` raises, `launch()` starts a run "anyway". But
  `pending()` raises before it reaches its interval check: it imports the bot at line 126 and only checks `may_start` at
  line 133. The run itself never checks the interval: `runner.run`, `bot.tick_hook` and `StackBot.run`
  (`qlab/stackbot/bot.py:160-187`) go straight to work.
- **Spec.** BOT-SPEC 0.2: "No run starts from 100 minutes before an open to 17 minutes after the close, so the bot never
  works during market hours or next to any other bot's order window"; 6.2 ("`may_start(now)` is None, so a run may
  start, unless ...").
- **Failing scenario.**
  - Once it is switched on, a change on main breaks an import the bot needs (`qlab.strategies.stack2`,
    `qlab.stocks.ls_data` or `ls_engine`: research code under active work). Every tick, all day, starts a
    `qlab stackbot tick` process, including at 15:47 in D09's decision window. Each dies at import and appends a
    traceback to `var/logs/stackbot.log` (no rotation).
  - A transient failure of the look (the config file read while it is being saved) starts one real run at, say, 15:47.
    That run downloads (Alpaca, the key D09 uses for its decision at 15:47), builds the panel (about 0.6 GB) and books.
  - `qlab stackbot tick` typed by hand at noon (it is listed in `docs/STACK-BOT.md` section 9) does the same.
- **Tests.** `test_sf1_launch_starts_nothing_inside_the_forbidden_interval_when_its_look_fails` (it starts a run at
  15:47) and `test_sf1_a_stack_run_started_inside_the_forbidden_interval_does_no_work` (it refreshes its data at 15:47).
- **Fix, in words.** Check `clock.may_start` in `launch` before anything that can raise, and again at the top of the
  run; a run inside the interval records nothing and exits.

### 2. A config file in place but unreadable: the line says "not in place", and the fund tick's log is flooded

- **Where.** `qlab/stackbot/bot.py:1393-1395` turns a `StackConfigError` into the state `"absent"`, so
  `qlab/stackbot/messages.py:103-108` prints "stopped (config/stackbot.yaml is not in place)" with no ERROR, and the
  full status does not show `config_error` either. Meanwhile `launch` raises the same error at every tick, and the hook
  logs it with `rt.log.exception` (`qlab/live/tick.py:988`): a 17-line traceback of about 930 bytes, 720 times a day.
- **Spec.** BOT-SPEC-DECISIONS item 6: "No Discord alert from the hook on failure: failures show on the line and in
  `stackbot status`" (here the failure shows on neither). BOT-SPEC R2: "The tick hook's failure path logs one line to
  the tick's log". 13.1's stopped case is for a file that is not in place. (14.1's code block itself writes
  `rt.log.exception`, so the spec contradicts itself; the build follows the code block.)
- **Failing scenario.** The lead switches the bot on and types `enable: true`, `enabled: ture` or `enabled:true`. The bot
  never runs. The evening line says "stopped (config/stackbot.yaml is not in place)", a calm INFO in the note. The tick
  log (`RotatingFileHandler`, 4 files of 1 MB) gets about 0.67 MB a day, so the fund side's own lines, today 57 lines
  for three weeks, are rotated out in about six days. The fund bots themselves are unaffected (proven: their phases,
  the other hooks and the tick's result are unchanged, and nothing reaches Discord or the alerts).
- **Tests.** `test_sf2_a_config_in_place_that_cannot_be_read_is_an_error_on_the_line` and
  `test_sf2_a_failing_stack_hook_writes_one_line_to_the_tick_log` (17 lines, 928 bytes). The passing
  `test_iso_a_stack_config_that_cannot_be_read_never_breaks_the_fund_tick_or_sends_anything` shows the rest is safe.
- **Fix, in words.** A config in place that cannot be read is "ERROR: config/stackbot.yaml could not be read (...)" on
  the line and in `status`; the hook logs one line (at most once a day per error text).

### 3. A restatement is lost for good when the run fails between the restatement and the booking

- **Where.** `qlab/stackbot/bot.py:754-755`: `_restate` commits the restatement and the new accepted path (its own
  transaction, lines 993-1010), and `_record_stops` commits the stops, before `_book_session` writes the day file (line
  789) and books the session in a later transaction. If the run dies in between, the next run finds the accepted path
  equal to the recomputed one, finds no restatement, and books with the unadjusted `E_prev`. Nothing catches it: the
  reconciliation and engine checks use the same unadjusted `E_prev`, and the line of the day still says "restated".
- **Spec.** BOT-SPEC 10.6: "The adjustment applies to E_prev before t's night ... From then on the booked path equals
  the recomputed one" (lines 880-881); card R9 (a failure is valued at zero).
- **Failing scenario.** A held long fails (R9: no bar for five sessions after falling by more than half). The run of its
  fifth session restates the book, then the disk is full when it writes the day file (the disk was full twice today);
  the alarm or a kill at that moment does the same. Measured on made-up data: the book ends $12.32 (0.12%) above the
  engine's own path, for good.
- **Test.** `test_sf3_a_restatement_survives_a_run_that_fails_before_it_books` (booked $9,969.43, the engine's path
  $9,957.11).
- **Fix, in words.** Book the restatement and the first session after it in one transaction (or keep the pending
  adjustment until a booking uses it), and add the end-to-end check that each book's equity equals $10,000 times the
  compounded accepted path.

### 4. `stackbot status --line` can fail with a traceback, and the review may then stop before its note

- **Where.** `qlab/stackbot/cli.py:26` imports `qlab.stackbot.bot` outside the `try` of lines 27-39. That import pulls in
  D09's feed, the research panel, `qlab.stocks.ls_data` and `qlab.strategies.stack2`, none of which the line needs.
- **Spec.** BOT-SPEC 13.1: the command "exits 0 even when the line reports an ERROR ..., and 1 only when it cannot print
  a line at all". The prompt's step 7 handles a failed command ("Stack 2: the status command failed."), but the
  scheduled task's `SKILL.md` (outside the repo, read only here) still says "If a command fails ..., say so in your reply
  and stop, unless the checklist says how to go on (it does for the options bot's status)". EVENING-STEP part C's fourth
  edit, which names the stack bot there, is marked optional.
- **Failing scenario.** A research change on main breaks one of those imports. At 16:25 the review runs the command,
  gets a traceback and exit 1, and under its `SKILL.md` limit stops before recording anything: that evening's note on
  D09, the options bot and the fund bots is lost, not just the stack bot's sentence.
- **Test.** `test_sf4_the_line_says_error_and_exits_0_when_the_bots_code_cannot_be_imported`. The passing
  `test_iso_the_line_is_bounded_when_its_ledger_is_locked` shows the command cannot hang: with the ledger locked it waits
  SQLite's 5 seconds, prints one ERROR line and exits 0.
- **Fix, in words.** Catch the import in `cmd_status` (or build the line without the research stack), and make
  EVENING-STEP part C's fourth edit part of the merge.

### 5. The first run has no fund cutoff, so on a decision day it can decide after 16:55

- **Where.** `qlab/stackbot/bot.py:212-262` (`_first_run`): a missing fund input makes the first run wait, with no
  cutoff, until the decision deadline; once the input arrives, the first run decides the day. The cutoff exists only in
  `_maybe_decide` (line 450).
- **Spec.** BOT-SPEC-DECISIONS item 2: "Past the cutoff it is an ERROR with no decision that day". BOT-SPEC 6.5: "If that
  run cannot finish, the start moves to the next session."
- **Failing scenario.** The switch-on slips, and the first run falls on a Friday (N2 decides) or a month-end. SPY's
  stored row for the day arrives at 17:00; the 17:05 run makes N2's decision of that day after the cutoff.
- **Test.** `test_sf5_a_first_run_on_a_decision_day_never_makes_that_days_decision_after_the_fund_cutoff`.
- **Likelihood.** Low: the planned first run (Tuesday 2026-12-15) is not a decision day, and its decisions in force read
  rows stored long before.

## NOTE

1. **Resource use, measured** (a fresh process per run, the real research caches, the fake host, no network time):

   | Run | Time | Alpaca requests | Peak memory | Written to disk | `var/stackbot` |
   |---|---|---|---|---|---|
   | first run, 2026-12-15 | 62 s | 26 | 435 MB | 41.5 MB | 41.5 MB |
   | ordinary days, 12-16 to 12-30 (N2 on 12-18 and 12-24) | 34 to 43 s | 14 | 457 to 663 MB | 37 to 40 MB | 41.6 to 47.3 MB |
   | 12-31: month-end, week-end, all nine sleeves, year end | 54 s | 23 | 420 MB | 40.5 MB | 49.8 MB |
   | 2027-01-04 and 01-05 (the new year books) | 24 and 22 s | 19 | 493 and 574 MB | about 2 MB | 50.2 MB |

   - Most of the disk written is `cache/bars30/2026.npz` (36 MB), rewritten whole by every run, with a 36 MB scratch copy
     while it is written. The 2027 file starts small and grows through the year.
   - Requests grow with the bot's age, because each run downloads daily rows again from 2026-11-13 (D09 does the same).
     One day's data step for 200 keys: 14 (2026-12-16 and 2027-03-17), 22 (2027-06-16), 30 (2027-09-15 and 11-17).
   - The tick's look: 2 to 8 ms with a three-week ledger. The evening line: about 2 s in a fresh process.
2. **Sleep.** The soft budget (`time.monotonic`, which is `mach_absolute_time` here) and the stale-lock age (awake time)
   do not count sleep; whether the 25-minute alarm does was not checked. A run frozen by sleep resumes after the wake,
   possibly in market hours, with the `now` it started with. `booked_at` and `decided_at` are written as that start
   time (`bot.py:891`, 274, 481), so 11.5's "booked before the open of t+1" cannot see a run that resumed after the
   open. D09's runs share the sleep part. Rare; recorded so nobody relies on "a run never works in market hours" in
   wall-clock time.
3. **The fund cutoff and the retry backoff.** After five quick attempts (16:17 to 16:25) the next is 20 minutes after
   the fifth (16:45 to 16:47) and the one after that is past 16:55. So fund rows that arrive between about 16:47 and
   16:55 still fail the decision. The fund tick's own retries (three quick tries, then 30 minutes later, about 16:44)
   make the 16:45-16:47 attempt the one that matters. The 16:25 review records a decision still waiting as ERROR, even
   if it is made at 16:47.
4. **The kill-level measure leaves restated losses out.** `checks.drawdown` reads `daily_net` of the booked marks
   (`bot.py:1209`, 1666), which a restatement never edits; the accepted path (`path` table) has the restated fractions.
   In the failed-long scenario the measure stays 0.12% above the restated path. Flags only, never a rule.
   `test_note4_the_kill_level_measure_includes_a_restated_loss` (strict xfail).
5. **Stale builder test.** `test_h11_h12_status_writes_nothing_makes_no_request_and_has_every_prefix` expects "kill
   levels: not set (no counted run yet)". On this branch main's `research/reports/H043/prelock.json` exists, with
   `evidence.drawdown_1y` p95 and p99 as fractions between 0 and 1 (checked without printing them), so the bot rightly
   reads them. The test needs updating, not the bot.
6. **The evening-review wiring.** This branch already carries the prompt change (cb59954), but `OPERATIONS.md:140` still
   says "once the lead applies ... at the stack bot's merge". `SKILL.md` still allows "four read-only commands" and 230
   words: its three edits, and the fourth (SHOULD-FIX 4), belong in the same merge. Without the word cap raised, the
   stack line (up to about 60 words) squeezes the D09 and options sentences.
7. **The rebuild after a lost ledger** (`docs/STACK-BOT.md` section 10) is plausible from reading (same rules, seed and
   draw order; `StoredProvider(own_funds=True)` reads the copied cache and USO/UUP files) but no test exercises it. Its
   snippet uses a relative path (run it from the repo root); a FAILED decision comes back as SKIPPED; Yahoo's restated
   adjusted closes can make a few betas differ in the last digits. The ledger is not in the nightly backup (the owner's
   yes is pending), so this procedure is the only recovery.
8. **Manual commands.** `stackbot run --dry-run` copies the whole `var/stackbot` (about 50 MB now, and growing) into the
   system temp folder on the same small disk, and without `--no-download` asks Alpaca at any hour, market hours
   included. Worth a sentence in `docs/STACK-BOT.md`.
9. **Files that only grow:** `var/logs/stackbot.log` (no rotation), `days/` (never pruned), the ledger, and one
   `bars30/<year>.npz` per year. Small for now (about 50 MB after three weeks).
10. **The live span never rolls forward.** `history_from` is fixed at the first run, and every run rebuilds the panel
    and both books over the bot's whole life, so time and memory grow with its age. Far inside the 600-second soft
    budget today; worth a ceiling check in 2027.

## 1. Isolation: can a failure of the stack bot change, delay or break the fund tick, D09 or the options bot?

| Concern | What the code does | Evidence | Verdict |
|---|---|---|---|
| An exception | The hook catches `Exception` and keeps it in `out["stackbot"]`. It runs after `_tick_locked` and after the stock and options hooks. No `_alert`, no notifier | builder A1, A2, A3, A4, A9; `test_iso_a_stack_config_that_cannot_be_read_never_breaks_the_fund_tick_or_sends_anything` (real `launch`, a whole session of ticks) | safe; but see SHOULD-FIX 2 for the log |
| A hang or a slow look | `launch` reads files, one non-blocking `flock`, and a read-only ledger. Worst cases are bounded: `ps` 5 s (stale lock only), the read-only ledger 5 s a query, `_incident`'s write 30 s (killed or died paths only). Because the hook runs last, a slow hook can only delay the next tick's start (launchd runs the 2-minute job one at a time) | 2 to 8 ms measured; `test_iso_the_real_launch_in_the_fund_tick_is_quick_last_...` (under 1 s, last), `test_iso_launch_with_a_ledger_is_a_quick_read_only_look` | safe |
| A slow run, or one past its budget | Its own process (`start_new_session=True`), soft budget 600 s, alarm 1,500 s, a later tick kills it after 1,800 s of awake time only if `ps` shows `qlab.cli stackbot tick` | `test_iso_the_stack_run_is_spawned_as_its_own_session_with_its_own_log_and_no_inherited_lock`; `test_iso_no_stack_run_is_alive_in_an_order_window_or_d09s_decision_window_in_awake_time` (latest start 07:49:59, alarm by 08:15, kill by 08:22, all before the 08:30 window, for every session in the calendar); builder I1, I2, I4 | safe in awake time (NOTE 2 for sleep); SHOULD-FIX 1 for runs started another way |
| A lock held or stale | `var/stackbot/lock` only. The child gets no inherited descriptor (`close_fds=True`), so it never holds the tick's lock | `test_iso_the_stack_bots_lock_is_its_own` (the tick's, D09's and the options bot's locks are free while it holds its own, and the reverse) | safe |
| Memory | 0.42 to 0.66 GB per run, about a minute after 16:17; on a bad-data evening, again at each tick for five tries, then every 20 minutes until 07:49 | NOTE 1 | small; grows with age (NOTE 10) |
| Disk | 42 to 50 MB in three weeks; about 40 MB written per run (one npz rewritten whole); a full disk fails only its own run, but see SHOULD-FIX 3 | NOTE 1, NOTE 9 | small |
| Shared files | Writes only under `var/stackbot/` and `var/logs/stackbot.log`. Never `var/stockbot`, `var/optionsbot`, `data/cache`, `var/paper.db`; `var/lab.db` is read read-only. D09's code is imported, never edited (`git diff main...HEAD -- qlab/stockbot qlab/optionsbot qlab/execution qlab/data/minute.py config/stockbot.yaml config/optionsbot.yaml config/bots.yaml config/system.yaml ops` is empty) | builder A7, C10; `test_iso_live_runs_on_the_stored_caches_write_only_their_own_folder_and_ask_alpaca_for_a_few_bars` (every research-cache writer patched to raise, `bars30` bytes unchanged, only its own files); the live `data/cache` unchanged after all review runs | safe |
| Shared Alpaca use | The same key and fence (`minute._get`: 170 calls a minute a process, 429 retried five times with 5 to 25 s pauses, then the chunk is asked one ticker at a time). Its 14 to 26 requests go out in the first seconds of a run started at 16:17-16:19, so they normally end before D09's CLOSE_BOOK at 16:20 (REFRESH 16:40, CHECK 16:50). Even overlapping, the two together ask for well under 200 a minute. Only `/v2/stocks/bars`, never newer than now minus 16 minutes | builder C9, A6; the stored-cache test above; NOTE 1 | no collision expected |
| What happens to D09 on rate limits | Its requests wait and retry; a failed chunk falls back to single tickers; a phase that still fails records errors and its bookkeeping retries at later ticks; a decision fails closed. D09's decision (15:47) is inside the stack bot's forbidden interval, so no stack run can be alive then (in awake time) | `qlab/data/minute.py:154-185`, `qlab/stockbot/feed.py:131-138` | bookkeeping delay at worst |
| The tick's own timing | Called last; `_check_speed` measures the fund side before the hooks. 2 to 8 ms | above | no delay |
| The evening review if the line hangs | It cannot hang: no network, SQLite waits 5 s, then one ERROR line, exit 0 | `test_iso_the_line_is_bounded_when_its_ledger_is_locked` | safe; a failure is SHOULD-FIX 4 |

## 2. It cannot act before its time or outside its rules

- **Nothing runs while `enabled` is false.** `launch` returns `{"off": True}` and creates nothing; `tick_hook` returns
  the same; the shipped config is `enabled: false` and sealed to the card on main (sha256 1024699a..., fingerprint
  8b8a12fbec213b0b, recomputed in 1.0 s). Builder A9 and
  `test_iso_nothing_runs_before_the_session_of_2026_12_15_or_while_switched_off`.
- **The first run is not before the session of 2026-12-15.** `pending` is empty at every 10 minutes from 2026-12-13 to
  2026-12-15 16:16 and gives `("first run", "2026-12-15")` at 16:17; `start` before 2026-11-30 is refused; the money
  path raises `NoLookError` on or before 2026-11-27 (builder F10).
- **No orders anywhere; nothing to Discord.** No import of `qlab.execution`, `qlab.notify` or `requests`; no trading
  path in the text (builder A6); the hook has no notifier.
- **Decisions only on the card's decision days**, from the calendar (month's last session for the eight monthly sleeves,
  week's last session for N2), plus the first run's decisions in force. **Fills only at the next official open**: held
  weights change only at opens (the research `_hold`), and a fill's price is the daily bar's `o` of the trade session.
  **Never late**: a decision only by a run started before its deadline (SKIPPED or FAILED otherwise), a booking after
  the next open is not clean (builder D4, D5, G1). Gaps: SHOULD-FIX 1 (a run started outside the launcher), SHOULD-FIX 5
  (the first run's cutoff), NOTE 2 (sleep).

## 3. Correctness against the spec

Checked by reading and by the builder's tests (93 of 94 pass), with the review's measurements on the real caches:

- **Book accounting.** R8 costs come from `LSCosts.measured` on the full table, open rule "rest like close", floor
  0.15 bp plus 0.35 bp, never scaled or cut (R8.9 for live looks). Borrow 1% and the bill charge accrue in night
  segments over calendar days / 360; shorts pay dividends through total-return nights; splits are inside the night;
  stopped trading (R9) is the research engine's, restated at L+5. The worked example of 10.7 matches to the
  millionth of a dollar (builder F1). Defect: SHOULD-FIX 3.
- **The control.** One `default_rng([43, 3])` for life, state stored before and after each day; draws at each spell's
  start in the card's order; eligibility is the choice set at the start minus what the control's same sleeve holds at
  the previous made decision or at this one (the lead's item 3); a dropped spell stays dropped; a control spell ends
  when its real spell ends (builder E1 to E9).
- **The first run's positions in force.** The latest month-end's and week-end's decisions, each on its own window; for
  2026-12-15 that is 2026-11-30 and 2026-12-11 (measured); nothing booked; the first open buys them with entry costs
  and no night.
- **Restatements** are found, explained and recorded once; their atomicity is SHOULD-FIX 3, and the kill-level measure
  misses them (NOTE 4).
- **The replay self-check**: exact replay in the deciding run, stored replay at the next run; both use a new rule
  instance and the stored generator state (builder D6, E8).
- **The line**: one line, the 13.1 cases, UNPROVEN from `var/lab.db` (H043 is REJECTED there on main), kill levels from
  H043's `prelock.json` (now present). Defects: SHOULD-FIX 2 and 4.

## 4. Failure handling

- **Missing data.** More than 2% of wanted stocks without a bar, ^IRX not current, a failed request or a panel error:
  not booked, retried. A missing signal fund or sector file: the decision waits until the 16:55 cutoff (NOTE 3), then
  FAILED, and the sleeves carry.
- **Holidays, early closes, the year boundary.** Runs at 13:17 on an early close; 2026-12-24 decides N2; 2026-12-31
  decides all nine; 2027-01-04 and 01-05 book on the real caches (measured).
- **The ledger lost**: NOTE 7. **Shared-resource failures** (a full disk, a hung run, a dead run): its own run fails
  and is retried or reported; the money-path risk is SHOULD-FIX 3.

## 5. The evening-review step

Step 7 is inserted correctly and the numbering holds: steps 1 to 9; step 2 now does steps 6 and 7; step 6's "go to step
7" now leads to the stack bot, which is right (a stopped options bot should still reach the stack bot's line); step 8
records the note with the stack line word for word; step 9 replies
(`test_iso_the_evening_reviews_steps_run_1_to_9_and_each_reference_points_to_the_right_step`).
- **A normal day**: one line without ERROR or WARNING, so the level stays the other steps'.
- **An error day** (a FAILED decision): "ERROR: no decision: its inputs were still incomplete at 16:55 New York on ...",
  so the note is at least WARNING.
- **Before the first run**: "not started; its first run is after the close of 2026-12-15.", INFO. While switched off:
  "stopped (switched off in config/stackbot.yaml)."
- All four print exactly one line and exit 0
  (`test_iso_the_evening_line_is_one_line_with_exit_0_before_the_start_switched_off_and_on_an_error_day`). The failure
  case is SHOULD-FIX 4; the wiring outside the repo is NOTE 6.

## Tests (`tests/test_stackbot_review.py`)

19 tests: 11 pass (the stored-cache one skips where the research caches are absent) and 8 are strict xfails, each
failing today for the reason in its mark:
- SHOULD-FIX 1: `test_sf1_launch_starts_nothing_inside_the_forbidden_interval_when_its_look_fails`,
  `test_sf1_a_stack_run_started_inside_the_forbidden_interval_does_no_work`;
- SHOULD-FIX 2: `test_sf2_a_config_in_place_that_cannot_be_read_is_an_error_on_the_line`,
  `test_sf2_a_failing_stack_hook_writes_one_line_to_the_tick_log`;
- SHOULD-FIX 3: `test_sf3_a_restatement_survives_a_run_that_fails_before_it_books`;
- SHOULD-FIX 4: `test_sf4_the_line_says_error_and_exits_0_when_the_bots_code_cannot_be_imported`;
- SHOULD-FIX 5: `test_sf5_a_first_run_on_a_decision_day_never_makes_that_days_decision_after_the_fund_cutoff`;
- NOTE 4: `test_note4_the_kill_level_measure_includes_a_restated_loss`.

## What I could not check

- Real Alpaca behaviour: latency, the free feed's daily bar at 16:17, rate limits shared with D09's paper mirror (the
  trading host's limit may or may not be the same counter), revisions, and how often the stored replay will report
  "revised" on real data.
- Whether macOS's `ITIMER_REAL` alarm counts time asleep (NOTE 2).
- D09's own memory and timing on the same evening, so the combined peak at 16:17-16:20 is an estimate.
- The scheduled task's `SKILL.md` was read, not run; how the review behaves on a failed command depends on it.
- `tests/test_stackbot_parity.py` (not run, for the reason above) and the rebuild procedure on stored data.
- Any return of H043 on real prices (forbidden before 2026-11-28, and not needed here).
