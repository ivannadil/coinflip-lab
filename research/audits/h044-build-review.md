# H044 (Stack 3): independent build review before the one counted run

**PAPER research only.** Reviewed: branch `stack-3-review` at 71eae92 (worktree `/Users/ishanv/coinflip-lab-s3rev`), that
is the merge base e21602c (the card b7f48dd and the build contract) plus the strategy (524e8af), the noise test
(9e26c5e), the guard (248adbf), the builder's tests (636de36), the blind tests (6ff0b29, 20fa9ba), their merge (1be8297)
and Amendment 1 with its code change (71eae92). Read against the card `research/hypotheses/H044-halloween-five-equity-funds.md`
(R1 to R6, "Coin-flip twin (G3) and this card's noise test", the neighbours, the Gates, the Tombstone, the Choices and
Amendment 1), `research/drafts/stack-3/BUILD-CONTRACT.md`, `CLAUDE.md`, `research/CONVENTIONS.md` and the fund pipeline
(`qlab/research/runner.py`, `gates.py`, `qlab/backtest/engine.py`, `stats.py`, `leak.py`, `metrics.py`,
`qlab/data/panel.py`). Written 2026-12-13 by an independent reviewer session. No build code was changed. No `.env` was
read, nothing used the network, and `var/lab.db` was never opened.

**What was run**
- The two H044 test files (295 tests): 294 passed and 1 failed, the builder's resume test. Run alone six times, that
  test failed three times: it is flaky (SHOULD FIX 4).
- `tests/test_h044_review.py` (this review, 19 tests): 16 pass, 3 xfail (strict). Each xfail was also run with
  `--runxfail` and fails on the assertion it names.
- The three files together (314 tests), twice: exit code 1, then 0. The only failure was the flaky test; otherwise
  311 passed and 3 xfailed.
- Thirteen files that reach what the build touched (pipeline, gates v2, promoted-bot fingerprints, slate 4, Stack 1,
  the Stack 2 runner and noise test, the H042 and H043 reviews, the stock noise test, review fixes, strategies): 395
  tests, 394 passed, 1 xfailed (the H043 review's own), exit code 0, in 111 s. The full suite (about 40 minutes) was not
  run.
- Made-up markets only (`tests/synth.random_panel`) for anything priced: `run_prelock` end to end on the real card;
  a chance rule scored as a card through `run_prelock` and through the noise test; the noise test end to end in
  miniature; one chance rule timed at real size.
- Real data: dates, the presence of opens, closes and the T-bill rate, weights, and trade counts from weights only
  (the table under "Real-data facts").
- Arithmetic on other cards' committed results: the `sr_daily` of H011 and H034 in `research/reports/*/prelock.json`,
  to size G9's bar.
- Not run: `qlab research run`, `qlab noise-test` of any kind, and nothing priced on real data for H044, its neighbours
  or its chance rules. The tests write only in pytest's temporary folders.

## Verdict

**No BLOCKER.** The strategy, the counted run's path, the windows, the first-session rule, segments, weights, costs,
the twins, G0 to G9 and the report do what the card and Amendment 1 say, on the baseline and on each neighbour. That
was checked on made-up markets through `run_prelock`, and on real dates, presence and weights. The noise test is the
card's: blocks, offsets, seeds, twins, the six gates through `gates.py`, G9's count, official or not, one verdict row,
refusals and resume. It judges G1 to G5 exactly as the counted run does (tested: identical verdicts and value text).

**Four SHOULD FIX.** Three are small code or test changes, and one is a decision to write down. All of them come before
the official noise run:
1. The official noise file is written before its ledger row. If the ledger write fails, the file stays and unlocks the
   counted run with no verdict behind it, which Amendment 1 item 5 forbids.
2. The counted run's G9 puts the card's own five Sharpe ratios into the spread of the family's trials. The card's
   stated bar (about 0.72 a year) and the noise test's G9 leave them out. With the family's recorded Sharpe ratios the
   counted run's bar is about 0.82 to 1.00 a year (ARITHMETIC). The owner should see this before the one run.
3. The official report's rows, and the saved rule files the lab commits, hold each chance rule's numbers beside its
   offsets. One block in seven of every chance rule is the card's own months, so a reader can recover H044's own
   pre-lockbox mean from them before its counted run. The card says the noise test never reports the rule's own result.
4. The builder's resume test compares a wall-clock field. The suite fails about half the time.

Order: fix 1, 3 and 4, settle 2 in writing, commit, then run the noise test in the live folder, then the counted run.

## SHOULD FIX

### 1. The official file is written before the ledger verdict row (Amendment 1, item 5)

- **Where.**
  - `qlab/research/h044_noise.py:396-397`: `noise_test_h044.json` and `.md` are written, with `official` true and `ok`.
  - `:398-410`: only then is the ledger opened and the `NOISE-H044` verdict row recorded.
  - `qlab/research/runner.py:255-271` (`check_h044_noise`): the guard reads the file alone.
- **The card's line.** Amendment 1, item 5: "`noise_test_h044.json`, the file the counted run waits for, comes only
  from an official run that also records its ledger verdict row."
- **The gap.** Suppose `ledger.connect()` or `record_verdict` raises after the file is written. Causes include a
  locked ledger (the tick writes to the same database), a full disk (H043's noise run hit one) or an interrupt. The
  official file then says ok and official, with no verdict row, and `qlab research run H044` goes ahead.
- **Evidence.**
  - `test_an_official_run_whose_ledger_row_fails_leaves_nothing_the_guard_accepts` (xfail strict). It runs an official
    run in miniature on a made-up market, with `record_verdict` raising "database is locked". No verdict row exists,
    yet `check_h044_noise` accepts the file.
  - `test_the_official_file_is_written_before_the_ledger_row` (pass) pins the order.
- **Fix (the lead's choice).**
  - (a) When recording, record the verdict row first and write `noise_test_h044.json` after it. Or write the file
    under a temporary name and rename it once the row is committed. Either way a failed write fails closed: the guard
    refuses, and a rerun resumes from the saved rules, writes the file and skips a duplicate row (`h044_noise.py:402-408`).
  - (b) Also, or instead, let `check_h044_noise` require the ledger's latest `NOISE-H044` / `noise_test` row to be PASS,
    with `n`, `n_twins`, `passed_all` and `code_sha` equal to the file's. It would open the ledger read-only, as
    `stock_runner.check_ledger` does. This also closes NOTE 1.

### 2. The counted run's G9 is stricter than the card states, and stricter than the noise test's G9

- **Where.**
  - `qlab/research/runner.py:325` and `:349`: `run_prelock` records the baseline and each neighbour, each with its
    `sr_daily`.
  - `:353-356`: only after that does it read the family, so `fam` holds the 6 earlier Sharpe ratios plus the card's 5.
  - `qlab/backtest/stats.py:94`: the spread `var(fam)` replaces chance's `1/(T-1)` when it is larger.
  - The noise test reads the earlier trials only (`h044_noise.py:190-210`, `:254`), as the build contract says
    (`BUILD-CONTRACT.md:76`).
  - The card's own bar was computed the same way, from the earlier family alone:
    `research/drafts/stack-3/power/g9_hurdle.py:30-35` and `h044_power.py:28`.
- **The card's lines.**
  - Gates: "G9: deflated Sharpe ratio at least 0.95 in calendar_behavioural: the 6 earlier trials plus this card's 5.
    That is a yearly Sharpe ratio of about 0.72" (`:315-316`; also `:183`).
  - The power figures (`:324`) and the honest chance of about 3% (`:333`) rest on that bar.
- **What the code does.** The count matches the card (6 + 5 = 11; Amendment 1 item 4). The spread does not. With the
  six recorded Sharpe ratios of the family (H011's and H034's trials, read from their committed reports), the spread
  alone is under chance's (8.2e-5 against 1.95e-4), so the bar is about 0.73 a year, the card's figure. Once five
  Sharpe ratios near the bar join them, the spread exceeds chance's and the bar rises:
  - about **1.00 a year** if the five are equal;
  - about **0.82** if the neighbours sit at 80% to 110% of the baseline.
  - (ARITHMETIC, normal returns, as `g9_hurdle.py`; fat tails raise it a little more.)
  - The rise is self-referential: the more the neighbours agree with the baseline, which G7 asks for, the higher the
    bar.
- **Evidence.**
  - `test_a_result_the_noise_tests_g9_would_pass_fails_the_counted_runs_g9` (pass). A made-up market has a planted
    November-to-April edge, and the baseline's Sharpe ratio is about 0.95 a year. Read as the noise test reads it, the
    DSR is 0.996 and G9 passes. Read as `run_prelock` reads it, the DSR is 0.926 and G9 fails.
  - `test_the_counted_runs_g9_reads_the_cards_own_five_sharpes` and `test_g9_bar_with_and_without_the_cards_own_sharpes`
    (both pass).
- **Why it matters.**
  - The counted run is computed as every fund card's G9 has been. H034's report says "6 trials in the family", its
    own three included. So the run is not wrong.
  - But the card chose H044 for "the highest honest chance", using a bar of 0.72. The real chance of passing G9, and so
    the card's 3%, is lower.
  - For the noise test, the gap only makes it conservative. Its G9 is easier than the counted run's, so it can fail
    from this, never pass from it.
- **Fix: a decision before the run, not a build change.**
  - (a) Keep the lab's G9 as it is, and write an amendment that states the real bar and a lower honest chance. Tell the
    owner before the run.
  - (b) Or, if the owner wants the card's bar, change how G9 reads the family for this card, leaving the card's own
    trials out of the spread. That is a gate change. It needs the owner's yes, a research-log note and fresh noise tests
    (CLAUDE.md). The noise test's G9 would then match exactly.

### 3. The official report lets a reader recover H044's own result before its counted run

- **Where.**
  - `qlab/research/h044_noise.py:269`: each row keeps `gate_values`. These are G2's mean to 0.01% a year and its t,
    G3's p, G4's mean at doubled costs, G5's development and validation means, and G9's DSR. They sit beside the rule's
    21 offsets (`:268`).
  - The rows go into `research/reports/noise_test_h044.json` (`:396`) and into every saved rule file,
    `noise_test_h044_runs/rule_###.json` (`:369`). The lab commits such folders: the `_runs` folders of the stock, stack and
    long-short stack v2 noise tests are tracked, with 200 to 201 files each.
- **The card's line.** Choices: "It is run after the build and reports only how many chance rules passed, never the
  rule's own result" (`:382`). The contract allows "what the gate rows hold" (`BUILD-CONTRACT.md:82-83`). The card is
  the higher authority, and its intent is what the rows defeat.
- **Why it leaks.**
  - A chance rule's mean is a sum over its blocks of the return of six months, so it is linear in each block and offset.
  - Offset 0 in every block is H044's own rule.
  - On the card's calendar, the 200 official rules' offsets span that rule. The rank is 123 of 142 columns, and the
    combination's weight is 1.16. So least squares over the rows gives H044's own mean to about 0.01% a year. G5's
    values give its development and validation means the same way.
- **Evidence.**
  - `test_the_noise_report_does_not_reveal_the_cards_own_mean` (xfail strict). On a made-up market of five seasons, 60
    rows give the card's own mean as -0.1448% a year against a true -0.1502%. Both the report and the saved rule files
    leak it.
  - `test_the_official_rules_span_the_cards_own_rule_on_the_real_calendar` (pass; calendar only) shows the same holds
    for the official 200 on the real window.
- **Fix.** Keep only the gate passes in each row and in each saved rule file (drop `gate_values`, or keep booleans
  only), before the official run writes them. The share by gate and `passed_all` are all the calibration needs. The
  `.md` page and the command's printout already hold passes only.

### 4. The builder's resume test is flaky

- **Where.** `tests/test_h044_build.py:642` asserts `second["rows"] == first["rows"]` after re-scoring rule 1. But a row
  carries its own wall-clock `seconds` (`qlab/research/h044_noise.py:271`), so a re-scored row differs whenever the
  timing rounds differently.
- **Evidence.**
  - The test failed 3 of 6 runs alone, and 1 of 2 runs of the three files together.
  - `test_a_re_scored_rules_row_equals_its_first_scoring` (xfail strict) reproduces it with a controlled clock.
  - `test_a_re_scored_rules_row_differs_only_in_seconds` (pass) shows that `seconds` is the only difference, so the
    resume logic itself is right.
- **Fix.** Compare the rows without `seconds` in the builder's test, or drop `seconds` from the rows (the summary keeps
  the totals). If the build drops it, the xfail here reports XPASS; remove its mark.

## NOTE

1. **The guard reads the file alone.**
   - `check_h044_noise` (`runner.py:255-271`) accepts any `noise_test_h044.json` that says `ok` true and does not say
     `official` false. A missing `official` key is accepted.
   - It does not read the ledger, and does not compare the file's card, code commit, data or G9 family with the run's.
     So a stale file from before a card amendment would still unlock the run. So would a PASS rerun on changed code
     after a FAIL, though the card says a failed noise test stops the counted run until the owner decides.
   - This is what the contract asks (`BUILD-CONTRACT.md:98`), and `check_v2_in_force` is as loose. Pinned by
     `test_the_guard_reads_the_file_alone`.
   - SHOULD FIX 1 (b) would close it.
2. **The chance rules lean toward February to July, and carry the card's own months.**
   - With offsets 0 to 6 (November to May), block month k is held in min(k + 1, 12 - k, 6) cases of 7. April and May
     are held 6/7 of the time, October and November 1/7, and one block in seven is exactly the card's months.
   - Pinned on the 200 official rules by `test_chance_rules_hold_april_and_may_most_and_october_and_november_least`.
   - With no seasonal effect, every chance rule has no edge, as it should.
   - With a real November-to-April effect, the expected tilt against the twins is zero: the weights minus 3.5 sum to
     zero over each half-year. But rules with many 0 or 1 offsets inherit part of the effect. So the noise test could
     fail because the effect is real, not because the gates are easy. That direction is conservative.
   - This is the card's design. Nothing to change.
3. **G3 on a chance rule lacks the card's "known strictness".**
   - For the card, a twin slid by about a year is nearly the same rule. For a chance rule it is a different rule,
     because each year's block keeps its own offset.
   - With no edge, both have the same false-pass rate. The calibration is, if anything, conservative.
4. **Neighbours' zeroed weights and trades are not in the counted run's report.**
   - The report keeps the baseline's count only (0). The neighbours' rows hold metrics only.
   - From presence and weights: EEM added zeroes 6 weights (its first night) and makes 120 trades. SPY only zeroes 1 and
     makes 30 trades: 1993's rest, 28 seasons and 2021's cut season, where the card's neighbour list says "28 seasons".
     October to April and November to March zero none and make 105 trades each.
   - This is Amendment 1, item 1. Worth a line in the result's write-up.
5. **For the parent session, running both.**
   - One chance rule with 2,000 twins took 0.16 to 0.17 s on made-up data of real size. The official run should take
     about a minute plus loading.
   - Run the noise test and then `qlab research run H044` on the same day, outside market hours, on the same commit,
     with no other calendar_behavioural run in between. Both read the family; the noise report records
     `g9_family.n_family` (expect 11) and a digest of the Sharpe ratios.
   - Run H044 alone, so that G10's batch is one, as the card says.
   - The data fingerprint comes from the store's manifest, so a data refresh between a stopped noise run and its resume
     makes the resume refuse the saved rules (by design).
6. **`qlab noise-test --h044 --gates v1` runs v2 without a word.** `--gates` is ignored, as with `--stacks` and
   `--ls-stacks`. Harmless.

## Checked and found as the card says

**R1, data.** The fund engine's night and day segments on total-return prices (`panel.py:73-106`, `engine.py:89-105`).
The T-bill rate comes from ^IRX, forward-filled and floored at 0. The cash accrual uses the previous session's rate
over the calendar nights. A session's month is its New York date's month (`stack3.py:78-84`; the lab's sessions are
tz-naive New York dates).

**R2, the window.**
- `runner.panel_for` (`runner.py:39-45`) starts at the latest first close among the funds, 2001-08-27 (EFA), and
  `config.VALIDATION_END` ends it at 2021-12-31: 5,120 sessions.
- Each neighbour is scored on its own window by `neighbour_panel` (`:118-125`):
  - EEM added from 2003-04-14 (4,714 sessions);
  - SPY only from 1993-01-29 (7,285);
  - October to April and November to March on the baseline's window.
- Nothing is held before 2001-11-01 in the baseline.

**R3, positions.**
- The season is first_month to last_month, wrapping over the year end, with one month when they are equal
  (`stack3.py:69-75`). In season the strategy holds 1/n in every fund in both segments; out of season it holds 0
  (`:87-97`, `:131-132`).
- It reads `panel.sessions` only. G0 (strict) passes through `run_prelock`. The weights are the same on a panel with
  no prices at all (both test files).
- Bought at the close of the last October session (2012-10-31 in 2012) and sold at the close of the last April session.
- Amendment 1:
  - a window that starts in season holds from its first session (SPY only from 1993-01-29, EEM added from 2003-04-14,
    each first night zeroed by the engine, CONVENTIONS' first-session rule);
  - October to April holds from 2001-10-01, bought at the close of 2001-09-28.
- Weights: 1/5 and 1/6 never sum above 1 (the engine checks it at 1 + 1e-9).

**R4, costs.**
- 1.5 bp a side for SPY, DIA, QQQ, IWM, EFA and EEM: none is in `ADDED_FUND_BPS`.
- Costs are charged only where a weight changes: the night of each season's first session and the night after its last.
  Nothing is charged inside a season, and nothing at the window's end.
- G4 doubles every cost (`CostModel.scaled(2)`).

**R5.** No zeroed weight in the baseline (presence); the neighbours' counts are as in NOTE 4.

**R6, the run.**
- Card and commit checks come first, then `check_v2_in_force`, then the guard, all before `ledger.connect()`
  (`runner.py:288-305`). Then the baseline is evaluated with G0, the 2,000 shift twins with seed 3, doubled costs,
  alpha against SPY and EFA, and the bootstraps.
- Slices: development 2001-08-27 to 2015-12-31; validation 2016-01-04 to 2021-12-31; after publication 2017-05-01 to
  2021-12-31 (G6).
- The four neighbours, metrics only, each recorded as a trial.
- G9 in calendar_behavioural with 11 trials. One v2 verdict row. The report and its page.
- Run end to end on a made-up market with the real card, it completes with exactly that
  (`test_the_counted_run_scores_the_cards_setup_on_a_made_up_market`).
- G1: 105 trades over 20.32 years.
- G5: every calendar year from 2001 to 2021 is active.
- G7: four neighbours, decided.
- G8: reported only (v2).
- G10: `run_fdr` on a batch of one gives q = p.

**The twins (G3) on this window.** `stats.shift_twins` slides the whole pattern circularly (`stats.py:158-191`). Every
night and day segment of all five funds has its prices over the window, except the window's first night, which no fund
has. That first night's excess return is exactly 0 (its return is zeroed and it accrues no cash), so a twin that lands
there earns nothing. No twin can hold a fund before its data begin (`test_no_time_shift_twin_can_hold_a_fund_without_data`,
`test_a_twin_slid_onto_the_first_night_earns_nothing_there`). All twins pay the real pattern's mean cost. The
near-one-year twins are the card's stated strictness.

**The noise test** (`qlab/research/h044_noise.py`).
- Constants and interfaces are the contract's.
- Blocks run November to October; block 0 starts at the first November with a session, and earlier sessions belong to
  no block (`:103-116`).
- One offset per block with a session, in block order, from `default_rng([44, c]).integers(0, 7)`, a cut last block
  included (`:125-131`). Block months o to o + 5 are held at 1/n, night and day; nothing is held before the first
  November (`:134-143`).
- The same window, funds, benchmarks and `CostModel()` as the card. Twins: `shift_twins(n_twins, seed=3)` for every
  rule (Amendment 1 item 3).
- The gates come from `gates.pre_lockbox_funds(ev, t_hurdle, gates_version="v2")`. G1 to G5 are identical to
  `run_prelock`'s for the same rule: same verdicts, same value text, with and without a planted edge
  (`test_the_noise_test_reads_g1_to_g5_exactly_as_the_counted_run`).
- G9 counts the family's non-lockbox trials plus 5 (Amendment 1 item 4); see SHOULD FIX 2 for its spread.
- A rule passes when all six pass, and the test is ok at 10 of 200.
- Official only at 200 rules and 2,000 twins with recording; the official setting without recording is named
  `noise_test_h044_unrecorded`.
- One `NOISE-H044` verdict row (PASS or FAIL, the summary as its gates), never a trial. A finished run is not recorded
  twice.
- Refusals come before any data is read: always for a card that is missing, not in CARD status or not halloween_funds;
  and, when recording, for uncommitted code, an uncommitted card, or a missing or empty ledger.
- Resume refuses saved rules of another commit, data, twin count, G9 family or seed. Uncommitted code saves nothing.
- On the real calendar, every chance rule makes 85 to 105 trades (`test_g1_cannot_fail_a_chance_rule_on_the_cards_calendar`),
  so G1 never lowers the pass share on its own. No rule holds a fund without its data.
- Nothing found lets the noise test pass for a wrong reason. G9's easier spread (SHOULD FIX 2), the gates it does not
  read (G0, G6, G7) and NOTES 2 and 3 all lean toward failing.

**The guard** (`runner.py:255-271`, called at `:304`). For a halloween_funds card it refuses a missing or unreadable
file, `ok` not the JSON true, or `official` false. It names the report, and it runs after `check_v2_in_force` and before
anything is recorded. Every other card passes untouched (both test files; NOTE 1 for its looseness). The only caller of
`run_prelock` is the command; no scheduled job runs `research run`.

**D, nothing outside Stack 3.** `git diff main...stack-3-review` (merge base e21602c) changes nine files. Nothing changed
under `qlab/live`, `qlab/stockbot`, `qlab/optionsbot`, `qlab/stackbot`, `qlab/execution`, `qlab/portfolio`, `config`,
`prompts` or `ops`.
- `slate4.py`: one import at its end. `stack3` imports numpy, pandas, the Panel class, the incubator and the base class,
  with no input or output at import. `halloween_funds` is a new registry name and overrides none.
- `runner.py`: one function, two constants and one call.
- `cli.py`: one handler and one flag; `cmd_noise` is unchanged.
- The card: Amendment 1 appended; nothing above it changed.
- `tests/test_promoted_frozen.py` passes: the promoted bots' behaviour fingerprints are unchanged.

**E, the tests.**
- Both files are strong where it matters:
  - the weights against independent oracles on many calendars;
  - the chance rules against a slow copy and against the blind oracle, on made-up and real calendars;
  - the noise test end to end on made-up markets, with worlds that pass, fail, sit at exactly 5% and fail G3 alone;
  - the gates recomputed independently, the refusals before any work, the guard and its order, and the command;
  - the card's real-calendar facts from weights and presence.
- Spot checks agreed with this review's own derivations: rule 0's offsets and its 19 runs, 2001-09-28, and the
  neighbours' zeroed counts.
- One test is wrong (SHOULD FIX 4).
- The gaps this file fills: G9 as the counted run reads it, the order of file and ledger row, what the rows reveal,
  the noise test against `run_prelock` on one rule, and the chance rules' trade counts on the real calendar.

## Real-data facts (dates, presence, weights and trades from weights only)

| Check | Result |
|---|---|
| Baseline window | 2001-08-27 to 2021-12-31, 5,120 sessions (20.32 years); 2,512 held; 21 runs a fund, 105 trades; first held 2001-11-01 |
| Opens and closes | All five funds on every session of the window; every segment priced except the window's first night |
| Zeroed weights (from presence) | Baseline 0; EEM added 6 (2003-04-14); SPY only 1 (1993-01-29); October to April 0; November to March 0 |
| Neighbours | EEM added 2003-04-14, 4,714 sessions, 120 trades; SPY only 1993-01-29, 7,285 sessions, 30 trades; the other two 105 trades each on the baseline's window |
| T-bill rate | Present on every session of all five windows |
| 200 chance rules (weights only) | None held before 2001-11-01; 85 to 105 trades each; no zeroed weight |
| The family (other cards' reports) | H011's 3 trials and H034's 3; their Sharpe spread is 8.2e-5 against chance's 1.95e-4 |

## Tests added (`tests/test_h044_review.py`, 19 tests: 16 pass, 3 xfail strict)

| Test | Finding | Status |
|---|---|---|
| `test_the_counted_run_scores_the_cards_setup_on_a_made_up_market` | R2 to R6, Amendment 1, the report | pass |
| `test_the_counted_runs_g9_reads_the_cards_own_five_sharpes` | SHOULD FIX 2 | pass |
| `test_a_result_the_noise_tests_g9_would_pass_fails_the_counted_runs_g9` | SHOULD FIX 2 | pass |
| `test_g9_bar_with_and_without_the_cards_own_sharpes` | SHOULD FIX 2 (arithmetic) | pass |
| `test_the_noise_test_reads_g1_to_g5_exactly_as_the_counted_run` (2 cases) | the noise test equals the counted run | pass |
| `test_an_official_run_whose_ledger_row_fails_leaves_nothing_the_guard_accepts` | SHOULD FIX 1 | xfail strict |
| `test_the_official_file_is_written_before_the_ledger_row` | SHOULD FIX 1 | pass |
| `test_the_guard_reads_the_file_alone` | NOTE 1 | pass |
| `test_the_noise_report_does_not_reveal_the_cards_own_mean` | SHOULD FIX 3 | xfail strict |
| `test_the_official_rules_span_the_cards_own_rule_on_the_real_calendar` | SHOULD FIX 3 (calendar only) | pass |
| `test_a_re_scored_rules_row_equals_its_first_scoring` | SHOULD FIX 4 | xfail strict |
| `test_a_re_scored_rules_row_differs_only_in_seconds` | SHOULD FIX 4 | pass |
| `test_a_twin_slid_onto_the_first_night_earns_nothing_there` | the twins | pass |
| `test_chance_rules_hold_april_and_may_most_and_october_and_november_least` | NOTE 2 | pass |
| `test_g1_cannot_fail_a_chance_rule_on_the_cards_calendar` | the noise test | pass |
| `test_no_time_shift_twin_can_hold_a_fund_without_data` | the twins (stored data) | pass |
| `test_the_neighbours_zeroed_weights_and_trades_are_amendment_1s` | NOTE 4 (stored data) | pass |
| `test_the_t_bill_rate_is_present_on_every_session_of_every_window` | R1 (stored data) | pass |

The file takes about 4 s. The three stored-data tests skip on a machine without `data/cache`.

## What could not be checked

- Anything priced on real data: H044's and its neighbours' returns, the twins' p, every gate, and the noise test's
  result. G9's bar with H044's own Sharpe ratios is given only as arithmetic on hypothetical values.
- How far fat tails raise G9's bar on the real series (the PSR's skew and kurtosis term). It is a small rise in the
  same direction.
- The official noise run's time on real data (estimated from made-up data of real size).
- The full suite; 16 files ran (709 tests).

## Disclosure of real-data reads

- `runner.scored_panel` and `runner.neighbour_panel` built the baseline's and the four neighbours' panels from
  `data/cache` (SPY, DIA, QQQ, IWM, EFA, EEM, ^IRX, VIX). Read from them: sessions, the presence of opens, closes and
  the T-bill rate, weights, and runs and zeroed counts from weights.
- The 200 chance rules' weights on the real window, for trade counts and presence only.
- `research/reports/H011/prelock.json` and `H034/prelock.json`: the `sr_daily` of the six calendar_behavioural trials and
  H034's G9 text. These are other cards' results, used for G9's bar. The scratch scripts are not committed.

## Resolution (2026-12-13, by the parent session, before the noise test and the counted run)

Each finding was settled on branch `stack-3-build`. The card's Amendment 2 records the settlement.

- **SHOULD FIX 1 (file before ledger row): fixed.** `h044_noise.run` records the ledger verdict row first and writes
  `noise_test_h044.json` and `.md` after it, so the file the counted run waits for never stands without its row.
  - The review's strict xfail `test_an_official_run_whose_ledger_row_fails_leaves_nothing_the_guard_accepts` is now a
    plain test, and it passes.
  - `test_the_official_file_is_written_before_the_ledger_row` pinned the old order. It is now
    `test_the_ledger_row_is_recorded_before_the_official_file`.
- **SHOULD FIX 2 (G9's spread): settled in writing; the rule is unchanged.**
  - G9 stays the runner's own, as on every card.
  - Amendment 2 item 1 corrects the card's stated bar, about 0.82 to 1.00 rather than 0.72, and its honest chance,
    about 1% rather than 3%.
  - The noise test keeps the earlier six trials' spread, which only makes chance rules pass more easily: the
    calibration leans conservative, as this review says.
- **SHOULD FIX 3 (rows reveal the card's mean): fixed.**
  - Rows and saved rule files hold each gate's pass or fail only.
  - `h044_noise.judge` returns the full gate rows, for tests only. The review's comparison with `run_prelock` now reads
    the values through it.
  - The review's strict xfail `test_the_noise_report_does_not_reveal_the_cards_own_mean` is now a plain test, and it
    passes.
- **SHOULD FIX 4 (wall-clock field): fixed.** The builder's resume test compares rows without `seconds`. The review's
  demonstration of the wrong assertion is retired. Its companion
  `test_a_re_scored_rules_row_differs_only_in_seconds` stays.
- **NOTES:**
  - The guard still reads the file alone. With item 1, the file comes only after its ledger row.
  - The neighbours' zeroed weights are recorded in Amendment 1 item 1.
  - The noise test and the counted run are run alone, back to back.
