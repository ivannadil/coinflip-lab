# The stack bot's build: notes for the lead (card H043, "Stack 2")

PAPER only, SHADOW only. Written 2026-12-12 with the build on branch `stack-2-botbuild` (from 616dfd9), from
`BOT-SPEC.md`, `BOT-SPEC-DECISIONS.md` (which wins over it) and the card (which wins over both). No order goes anywhere,
nothing is sent, no `.env` was read, no network was used, and no bot command was run against the live folder. On real
prices only positions, data checks and timing were computed: no return, cost, twin or gate of H043. The only books run
on dates after 2026-11-27 use made-up prices (the tests' data, and a fake market-data host in the timing test).

## What was built

| File | What |
|---|---|
| `qlab/stackbot/__init__.py` | the package's page |
| `qlab/stackbot/config.py` | `StackConfig`, `load`, `parse`, `problems`, `check_start` |
| `qlab/stackbot/clock.py` | run time 16:17, the forbidden interval, the decision deadline, the fund cutoff, decision days |
| `qlab/stackbot/ledger.py` | `var/stackbot/state.db` (section 12's tables, plus `path`, the accepted path of 10.6) |
| `qlab/stackbot/data.py` | `as_of`, `window`, stored inputs, `DataReport`, `StackSource`, `assemble`, the vendor and share-basis checks, day files, `SyntheticProvider`, `AlpacaProvider`, `StoredProvider` |
| `qlab/stackbot/decide.py` | `decide_at`, the legs' betas and R5 weights |
| `qlab/stackbot/control.py` | the live control draw (9.3), the generator's state |
| `qlab/stackbot/book.py` | `NoLookError`, `dollars` (10.2), `fills`, `recompute` (held_weights and run_ls) |
| `qlab/stackbot/checks.py` | reconciliation, the engine identity, kill levels, the notice, the label |
| `qlab/stackbot/messages.py` | `REASONS` (Appendix B and six additions), `line`, `status_text` |
| `qlab/stackbot/fingerprint.py` | `behaviour_sha`, `made_up_data` |
| `qlab/stackbot/bot.py` | `StackBot` (the run, the books, restatements, checks, verdicts, the plan), `tick_hook`, `status` |
| `qlab/stackbot/runner.py` | `launch`, `pending`, `run`, `holder`, `bot_lock` |
| `qlab/stackbot/cli.py` | `qlab stackbot status [--line] / tick / run --dry-run / seal` |
| `qlab/live/tick.py` | `STACK_BOT`, `_stack_bot` and one call after each `_options_bot` call (the only change) |
| `qlab/cli.py` | the guarded `stackbot` registration and `_stackbot_unavailable` |
| `config/stackbot.yaml` | `enabled: false`; the card's sha256 and the fingerprint filled in |
| `docs/STACK-BOT.md`, `OPERATIONS.md` | the operator's page; a section "The stack bot (shadow, card H043)" and the review's row |
| `research/drafts/stack-2/EVENING-STEP.md` | the exact text of the evening review's new step and of the task's SKILL.md edits |
| `tests/test_stackbot_build.py`, `tests/test_stackbot_parity.py` | the builder's tests; the stored-data (positions-only) tests |

Not touched: `qlab/stockbot/`, `qlab/optionsbot/`, `qlab/execution/`, `qlab/data/minute.py`, `ops/`, the other configs,
the research code of Stack 2, `prompts/evening-review.md`, `qlab/backup.py` and every existing test.

## Readings (where the spec or the decisions left room, or where they could not be followed to the letter)

1. **A1 is only partly there.** `build_ls_data` has `source` and `funds` but no `history_from` (and no `top`). So the
   bot assembles its LSData with the same steps (the B001 check on the fund frames, `build_stock_panel`, the fund series
   on the panel's sessions, `month_ranks_table`) with the panel starting at `history_from` (`data.assemble`). C11 holds
   on stored data: from 2016-01-04 every array equals `build_ls_data`'s; from a later `history_from`, every array
   equals on every session but the span's first, whose night needs the close before the span. A2 (a trailing blank
   session), A3 (`LSResult.components`) and A4 (`targets`) are there and used.
2. **The blank next session.** The panel is built to t+1 with a source cut at t (daily rows, actions, bars, fund files
   and ^IRX after t never read), so t+1 has the spec's blank market fields and the panel's own universe, ranks and
   sector of t+1's month. `blank_session_after` is used only when data end at t (the tests' `as_of`).
3. **The stored fund files are split-adjusted.** The panel puts them on the bars' raw scale with every later split
   (`_later_splits`). The source keeps the rows after t in the file with only their `split` (prices blanked), else a
   dry run on a past session refuses (FundScaleError at XLK's 2025-12-05 split).
4. **Funds (the lead's item 2).** Only USO and UUP come from Alpaca. The 13 others are the stored files; a missing row
   there reads "no decision (the stored file of SPY has no row for <d>)" (a new text: Appendix B's names Alpaca).
   The vendor check compares USO and UUP over every overlapping day at every run (their stored files are not
   refreshed, so the first run's comparison and later ones are the same days); one `vendor` check row a session.
5. **The fund cutoff** is the close plus 55 minutes: 16:55 on a full day, 13:55 on an early close (before 17:00 New
   York, as the lead asked). It leaves the fund tick's POST_CLOSE retries (16:10, then every tick for three tries,
   then every 30 minutes) about 45 minutes. A decision missing a fund input waits until then and is then FAILED with
   "no decision: its inputs were still incomplete at 16:55 New York on <d>". The evening review at 16:25 sees the
   waiting reason as an ERROR. Every other missing input waits until the decision deadline.
6. **The share-basis check (j)** now reads Yahoo's stored volume of the sector funds. On a week-end, for each split in
   their `split` column inside the 27 weeks N2 reads, the stored volume over Alpaca's raw regular-session count (the
   bot's own 15-minute fund bars after the research caches end, the research one-minute files before), the raw count
   put on the post-split basis, must keep its median ratio within 15% across the split (B001's form; 20 sessions a
   side, at least 5 after). No split, no check (the usual case: the last ones were 2025-12-05). It adds no download.
   A failure fails N2 only.
7. **The ledger is not in WAL mode.** A read-only open of a WAL database creates its `-wal` and `-shm` files, and
   `status` must leave every file as it was (H11). The ledger keeps SQLite's default journal, as D09's and the options
   bot's; a reader waits at most a few seconds while a run commits.
8. **Restatements are booked once.** The bot compares the recomputed path with an accepted path (table `path`): the
   booked fractions and weights, replaced by the recomputed ones over a restated span. Booked rows are never edited.
   The adjustment is the recomputed growth over the accepted growth on the restated span (the spec's restated over
   booked equity when no earlier restatement intervenes). The cause: "data revised" when the day files, ^IRX of s-1 or
   the stored betas behind a decision's sizing differ (exactly) from the data now; "stopped trading" when only stops
   found in this run explain it; else "unexplained". The bot restates nothing while the next session's book inputs
   are incomplete.
   - **For the lead (an estimate, not measured):** the stored Yahoo files keep 6 decimals and Yahoo restates adjusted
     closes after each dividend, so a beta computed after SPY's quarterly restatement can differ from the stored one
     in its last digits. Where that moves a held weight by more than the spec's 1e-12, the bot books a tiny "data
     revised" restatement (the line says "restated (see status)"), a few times a year at most. It keeps the session
     clean. The spec has no materiality floor; one could be added.
9. **The queue** holds the changes the next open would make if nothing blocks them (|target - H(t)| at least the band,
   from `targets`). Differences under the band are not changes, so they are never "blocked". It is recorded again when
   a decision lands in a later run of the same session.
10. **A stopped stock's ending** (R9) is a sale at its last close, charged at that close's rate, as the engine does:
    11.3's identity for E_open gets one more item, `stop_cost`. The close's positions, long and short values and cash
    use the weights held into the next night (equal to the day weights except at such an ending).
11. **The first run's session** is never booked. Its clean verdict needs its decisions in force made, their exact and
    stored replays passed, and a sound config.
12. **The line, where 13.1 has no case.** Before the first run is done but after it is due, the not-booked cases apply
    with "nothing booked yet" in place of "last booked ...". The first-run line is used only while the first run's
    session is the latest due one, and it takes the booked case's "ERROR: <reason>; " in front of "holds nothing yet"
    when the first run's session is not clean (a decision in force that did not replay, or problems(cfg)): 13.1's
    first-run case has no ERROR slot, and without one the evening review would not see a failed self-check that
    evening. On stored research data (positions only) the line shows no return figures: "<HOLDS>; positions only (no
    money path)".
13. **The line's ERROR**: for the session itself, a decision SKIPPED, FAILED or still waiting (its reason), a replay,
    reconciliation or engine check that differed, an unexplained restatement, or a config problem; for an earlier
    session booked by the same run, any reason it is not clean, a late booking included ("<d> was booked after the open
    of <n>"). The verdict keeps the most telling reason: config, decision, replays, books, restatement, lateness.
14. **New reason texts** (beyond Appendix B): `NO_DECISION_CAPITAL`, `NO_DECISION_STORED_FUND`,
    `NO_DECISION_SHARE_BASIS`, `LATE`, `RUN_ERROR`, `NOT_BOOKED_BUDGET`.
15. **decide_at** asks `strategy.decisions(w, start=0)`: the same Decision objects as `decisions(w)`, without needing
    every monthly sleeve to be live inside a 300-session window (S*).
16. **Kill levels**: past p99 only the 99% text is said.
17. **The card's sha256** sealed in the config is the card as it stands (Amendment 1, 953c224), not 23ce770's: the bot
    reads the card as it is.
18. **Wanted keys** for the 2% rule: the universe that session and the keys either book holds. For downloads: t's list,
    t+1's on a month-end, and every key held, queued or in a sleeve's latest decision in either book.
19. **Members' rows on a month-end** are stored as D09 stores them (raw closes in the adjusted columns). The ranking
    waits if the wanted keys' or the members' download failed (D09 ranks anyway), so a list is never made from partial
    data; the month-end decision then reads "no decision (the top-200 list of <m> could not be made: ...)".
20. **The dry run** copies the whole `var/stackbot` folder; for a positions-only past `--as-of` it moves the config's
    start to that session (otherwise nothing is due before 2026-12-15).
21. **Day files** hold every key in the universe that session or held by either book; funds are compared by their daily
    return (Yahoo restates adjusted closes), rf by the rate of s-1 (the one the night was booked with).
22. **history_from** is 320 sessions before the first run's earliest decision: 2025-08-21 for a first run on
    2026-12-15 (the month-end of 2026-11-30).
23. **The live spells and `ls_twins.spells`** (9.4). Builder B exposes `ls_twins.spells`, a function of a whole list of
    decisions (each spell with its length). `control.py` keeps its own split, made decision to made decision by key
    name, because a live draw only ever sees the previous and the current decision; a test
    (`test_e9_the_live_spells_are_builder_bs_spell_definition`) shows that every spell the bot recorded over a month
    of runs, with its start and its end, equals `ls_twins.spells` on the bot's own decisions.

## What the first live run downloads, and how long a run takes

Everything comes through D09's feed functions (`qlab.stockbot.feed`, read only) and so through the data fence
(`qlab.data.minute._get`, paths `/v2/stocks/bars` only), into `var/stackbot/`. No new source. The first run (after the
close of 2026-12-15) asks for, in about 26 requests:
- the month's members' raw daily rows from 2026-11-13 (D09's overlap start) and the ranking of 2026-12's top 200 with
  D09's ranking code, into `var/stackbot/top200_live.csv`;
- for every wanted stock (the lists of 2026-12 and the keys of the decisions in force): daily rows raw, split-,
  dividend- and all-adjusted from 2026-11-13 (from 2016-01-01 for a stock the research caches do not hold), and
  15-minute bars from 2026-11-30 (the research caches end 2026-11-27);
- the 21 funds' 15-minute bars from 2026-11-30;
- USO's and UUP's daily rows (raw, split- and all-adjusted) from 2016-01-04, into `var/stackbot/funds/`;
- the B032 backfill only if a stock lacks history (none in the simulation).

Measured on this Mac with the real research caches and a fake market-data host (local, so without network time; the
prices after 2026-11-27 are made up, so nothing here is a decision or a return of the card):

| Run | Compute (two measurements, on a machine shared with other test runs) | Requests |
|---|---|---|
| first run (2026-12-15) | 52.5 s; 29.4 s | 26 |
| an ordinary day (2026-12-16 to 12-30) | 20 to 32 s; 19 to 36 s | 14 |
| the month-end and week-end 2026-12-31 (all nine sleeves decide) | 35.6 s; 56.7 s | 23 |

Peak memory 0.6 to 0.7 GB for the bot alone (1.1 GB in a test process that also held the 2016-2021 data). With
Alpaca's latency (a request is usually under a second; the first run's daily rows page through a few thousand bars)
the first run should take 1 to 1.5 minutes and a daily run under a minute, well inside the 4-minute limit and the
10-minute soft budget. On made-up data of real size (344 sessions x 300 keys) a decision day with all nine sleeves
took 17.5 s.

## What the stored data showed (positions only; no return computed)

- On the stored 2021 data, every decision the bot made (first runs on 2021-03-16 and 2021-10-26, every session to
  2021-12-30) equals `LSStockStack`'s decision on the whole history, and every one of the 139 decisions of 2021
  (11 month-ends x 8 sleeves, 51 week-ends) made on its 300-session window equals the whole-history one. The bot's
  held weights equal `held_weights(full, None, start)` to 1e-12 on all 199 booked sessions, outside R9's stop windows
  (a stop is known only five sessions after the last bar): ALXN 2021-07-21..07-27, LB 2021-08-03..08-09, MXIM
  2021-08-26..09-01, VAR 2021-04-15..04-21 and KSU 2021-12-14..12-20. One run on a decision day (2021-06-30, eight
  sleeves) took 1.7 s; the slowest of the 202 runs 3.0 s. `book.dollars` and `run_ls` were patched to raise on
  everything but the made-up fingerprint data, and never ran.
- **The stored research data have a hole on 2021-10-25**: 119 of the 200 stocks of the universe have no bar that
  session (every other session of 2016-2021 has at most 0.5% missing). The research engine reads it as 119 days
  without a bar (R7 carries the weights and the trades wait a day). The bot refuses to book a session with more than
  2% missing, as the spec says, so a positions-only replay of the stored data stops there; the parity test starts a
  second first run after it. This is a fact about the research cache, not the bot; it may be worth a look by
  whoever owns the stored minute data.

## Acceptance steps run here (section 18)

- Step 2: the diff of `qlab/stockbot qlab/optionsbot qlab/execution qlab/data/minute.py config/stockbot.yaml
  config/optionsbot.yaml config/bots.yaml config/system.yaml ops` against 616dfd9 is empty; `qlab/live/tick.py` gains
  14.1's block and two call lines; `qlab/cli.py` the guarded registration. `prompts/evening-review.md` is unchanged
  (the lead applies EVENING-STEP.md).
- Step 3: `qlab stackbot seal` prints fingerprint 8b8a12fbec213b0b and card sha256 57c81ce7...430d, as recorded.
- Step 5: `qlab stackbot run --dry-run --as-of "2021-06-30 16:30" --no-download --positions-only` prints the
  decisions in force (N2's of 2021-06-25, cash; the eight monthly sleeves' of 2021-06-30, 40 long / 40 short each,
  choice sets of 200), the control's 640 spells, both exact replays ok and the first-run line, and no return (about
  21 s, 0.5 GB). The same run done in code gives 9 of 9 decisions equal to `LSStockStack`'s on
  `build_ls_data("2021-12-31")`.
- Step 6: see the timing above. `qlab bank check`: "the bank keeps its rules: 46 entries".

## Tests

The full suite on this branch (2026-12-12, 20:40 to 21:47 Pacific, `--junitxml`, with
`-o tmp_path_retention_policy=failed` to spare the disk): **4,054 collected, 4,046 passed, 4 skipped, 4 expected
failures (xfail), 0 failed, 0 errors** (3,974 s). New: 102 tests, all passing: `tests/test_stackbot_build.py` 94
(made-up data, network tripwire: section 17's A to K, the speed check, and the spell cross-check against
`ls_twins.spells`) and `tests/test_stackbot_parity.py` 8 (J1 to J5 with the hole of 2021-10-25, C11, the year
boundary, the timing on the real caches). No existing test changed. An earlier run of the suite died when the disk
filled up (other sessions' jobs); it was rerun from the start once space was freed. Planted bugs, one at a time, each caught by a failing test and then removed (the files were restored
byte for byte, checked by sha256): interest on short proceeds; borrow per session instead of calendar days; fill
shares from the wrong price; a night on the first trade; the forbidden interval's edges moved a minute; the deadline at
the open minus 90 minutes; the control redrawing a key held at the previous decision; shorts drawn before longs;
SKIPPED and FAILED swapped; the blank session keeping fund values; three months of lists in the window; every
restatement called "data revised"; a "-0.00%"; `launch` creating its folder while switched off; the tick hook letting
an exception through; exactly 2% missing refused; "gates passed, FDR pending" labelled PASSED; the first run taking its
own day as the week-end; the notice after 11 month-ends; 21 decision days kept; band-sized changes queued; a missing
fund waiting past the cutoff; the long side's T-bill charge dropped; a restatement booked again every run; the exact
replay not checking the control's generator state; a late booking counted clean; equal data with a changed decision
passing the stored replay. 27 of 27 caught.

## Open items for the lead

- **Re-seal at integration.** `config/stackbot.yaml` holds the sha256 of the card as it stands on this branch
  (616dfd9, Amendment 1): 57c81ce7...430d. Main's card (Amendment 2, and 8198599's record of the rejection) has sha256
  1024699afda4aac77764856cda5b0d03f164c17e7373fc2355d80ce6ce36ae22, with the same `params`, so with this branch's code
  the fingerprint stays 8b8a12fbec213b0b. After integrating, run `Q stackbot seal` and copy its card_sha256 (and its
  fingerprint, if main's research code changed it) into the config. Until then the bot would make no decision ("no
  decision: the card file differs from the sealed one"), and
  `tests/test_stackbot_build.py::test_the_shipped_config_is_switched_off_and_sealed_to_this_code_and_card` fails on
  purpose.
- **The label and the kill levels.** H043 is REJECTED (8198599), so the line's label is UNPROVEN (11.8). Main's
  `research/reports/H043/prelock.json` has `evidence.drawdown_1y` with p50, p95 and p99 (checked read-only, keys
  only), so once it is on the branch the bot runs from, the kill levels are set from it (11.6); on this branch the
  status says "kill levels: not set (no counted run yet)".

- **Backups** (decisions, item 6): `qlab/backup.py` is untouched. `docs/STACK-BOT.md` section 10 says how the books are
  rebuilt from the stored data if the ledger is lost.
- **SKILL.md**: `EVENING-STEP.md` part C adds an optional fourth edit, not in 15.2: the limit "unless the checklist says
  how to go on (it does for the options bot's status)" would otherwise stop the review on a failed `stackbot status
  --line`, although the new step 7 says how to go on.
- **A materiality floor** for restatements (reading 8), if the tiny Yahoo ones turn out noisy.
- The merge rule (decisions, item 7) and switching the config on are the lead's.
