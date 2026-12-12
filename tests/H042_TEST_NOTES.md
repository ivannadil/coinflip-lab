# H042 (Stack 1) blind tests: notes for the review

`tests/test_h042_spec.py` (66 tests) and `tests/_h042_spec_support.py` were written from the card
(`research/hypotheses/H042-stack-of-cross-asset-fund-signals.md` at b6671ce), `research/CONVENTIONS.md`, the interface
the lead gave for the build, and the lab's code on main. The class under test and its branch were not read.

How the tests were checked before the build existed: the support module's oracle (the card's rules as plain code) was
wrapped as a throwaway `cross_asset_stack` in a scratch folder (never committed). All 66 tests pass against it.
Then 46 deliberate misreadings were planted in that copy, one at a time. Every one made at least one test fail.
The test names below are the ones that failed. On main, with no class, all 66 tests are collected and fail with
"not registered" (the cost-model test fails on its 10 bp check instead).

## Ten rules a build is most likely to get wrong

1. **Strict timing of the monthly sleeves** (R3 l.284-286). The decision at ME(m) is held from day[FS(m+1)] through
   night[FS(m+2)]. night[FS(m+1)] still carries the old decision. Trading at the close shifts every holding by one
   segment.
   Caught by: `test_R3_monthly_holding_runs_from_day_of_the_first_session_to_the_next_first_night`, every test that
   uses `expect_holding` (28 tests failed), and `test_G0_*`.

2. **XA11 reads the session before ME(m), forward-filled** (R5 l.343-347, Choice 10). Reading ME(m) itself is
   look-ahead in live trading. Not filling a missing day turns the sleeve off.
   Caught by: `test_R5_XA11_reads_the_session_before_the_month_end_forward_filled` and
   `test_R2_XA11_is_live_only_with_a_defined_reading`.

3. **The band compares the target with the HELD weight; the cap resets every fund above target** (R7 l.406-414).
   Planted misreadings: comparing each target with the previous target (small changes never add up); `>` instead of
   `>=`; scaling the whole book down; no cap.
   Caught by: `test_R7_the_cards_worked_example` (the card's 0.694% / 0.651% example on the card-table world),
   `test_R7_band_at_exactly_the_band_trades_and_just_under_it_holds` (sets `band` to the exact float change), and
   `test_R7_carried_weights_stay_while_the_book_is_under_one_and_the_cap_resets_them_all`.

4. **S\*, P0 and liveness** (R2 l.249-263). The rules:
   - P0 comes from every fund the setting can hold, not from BWX by name.
   - Decisions start on or after P0, and a month-end that falls on P0 counts.
   - A ranking sleeve needs two eligible funds to be live. XA11 and XA23 need a defined input (a rate filled with
     zeros is not defined).
   - D\* is the LATEST first live decision of the nine monthly sleeves.
   - On S\* there is no night.

   Caught by: `test_R2_S_star_waits_for_the_last_monthly_sleeve_to_go_live`, `test_R2_P0_is_the_first_session_*`,
   `test_R2_a_month_end_on_P0_is_a_decision`, `test_R2_XA23_needs_thirteen_defined_month_end_rates`,
   `test_R2_ranking_sleeves_need_two_funds_*`, `test_R2_card_table_P0_D_star_and_S_star` (2007-10-31 / 2007-11-01).

5. **History before P0, and the scored window** (R2 l.251-253, R9). Signals read every series from its first stored
   row. The run is scored from S\*. Dividends must reach XA09 through the panel, because main's `build_panel` carries
   none.
   Caught by: `test_R2_card_table_*` (XA08's choice set at D\* needs 66 months from before P0),
   `test_R9_signals_read_only_the_panel_never_the_cache_again` (store, manifest and cache are closed once the panel
   exists), and `test_R9_the_runner_reads_history_from_the_first_stored_row_and_scores_from_S_star`.

6. **XA09** (R5 l.331-341, Choice 9). The rules:
   - Ex-dates fall in (ME(m-12), ME(m)].
   - The yield is over the RAW close, not the adjusted one.
   - Eligibility comes from the first stored session; a missing row at ME(m-12) does not matter.
   - Empty dividend cells count as 0.

   Caught by: `test_R5_XA09_dividends_in_the_half_open_year_over_the_raw_close`,
   `test_R5_XA09_history_starts_at_the_first_stored_session`, `test_R2_ranking_sleeves_need_two_funds_*`.

7. **Excess returns with the lab's cash, strictly positive** (R1 l.234-238, Choice 3). The cash is actual/360 on the
   PREVIOUS session's rate, compounded per session. XA01, XA02 and XA07 use excess returns; XA25 uses the raw return.
   Planted misreadings: raw returns, 1/252 cash, the same-day rate, `>= 0`.
   Caught by: `test_R5_XA01_twelve_month_excess_return_strictly_positive`,
   `test_R5_XA02_one_month_excess_return_uses_the_labs_cash_accrual`, `test_R4_N_counts_only_eligible_funds_*`,
   `test_neighbour2_XA07_*`, `test_neighbour2_XA25_*`.

8. **N, the third, and ties** (R4, Choices 4-6). The rules:
   - N counts only eligible funds; a fund without its lookback gets no reserved slot.
   - k = ceil(N/3). Rounding and floor were both planted.
   - Ties go to the earlier ticker. In XA13 the earlier ticker counts as LOWER.

   Caught by: `test_R4_N_counts_only_eligible_funds_and_R5_XA01_strictly_above_zero`,
   `test_R5_XA03_skips_the_last_month_and_holds_ceil_N_over_3`, `test_R4_ties_go_to_the_earlier_ticker_*`,
   `test_R2_card_table_choice_sets_*`, `test_neighbour2_XA13_*`.

9. **The edges of the long windows.** The rules:
   - XA08: the mean over [ME(m-66), ME(m-54)], both ends included.
   - XA03: skips the last month.
   - XA14: Y-20 to Y-1, at least 5 years, month-end to month-end returns.
   - XA23: the 12 previous month-ends, strictly below.
   - XA22: the 252 sessions BEFORE ME(m), strictly above, VIX forward-filled.
   - XA16: the median, and month m's own variance.

   Caught by: `test_R5_XA08_mean_includes_both_ends`, `test_R5_XA14_*` (3 tests), `test_R5_XA23_*`,
   `test_neighbour2_XA22_*`, `test_neighbour2_XA16_*`, `test_neighbour2_XA04_*`.

10. **Calendar sleeves** (R3 l.287-289). A held session carries both night and day. The rules:
    - XA20 counts on the whole calendar, from announcements before the panel too, and reads scheduled rows only.
    - XA15 starts at night[FS(Nov)].
    - The calendar sleeves are live from P0.
    - XA21 counts unscheduled closures (9/11, Reagan's funeral) but not Sandy.
    - Under neighbour 3 a calendar sleeve takes the state of the month's first session.

    Caught by: `test_R5_XA20_*` (2 tests), `test_R3_R5_XA15_holds_november_to_april_in_night_and_day`,
    `test_neighbour2_XA21_*`, `test_neighbour3_*` (2 tests).

The oracle comparisons on random worlds catch every misreading above as well: the baseline, all four neighbours
and all twenty sleeves are compared on every segment. That is
`test_R2_to_R7_every_output_matches_the_cards_rules_on_a_random_world`. XA06's missing scale was caught only there.

## Left open by the card (not pinned; worth a look in the review)

- **Neighbour 4's window.** The card says "Every neighbour is scored on the baseline's window", and for neighbour 4
  "trading could start at HYG's first session (2007-04-11). It does not." But the panel built from neighbour 4's own
  symbols has no BWX, so the class alone cannot find 2007-11-01. The n4 world here gives HYG and BWX the same start
  date. Whatever enforces the baseline window for neighbour 4 (runner or class) is untested.
- **Fewer than seven eligible sector funds.** For sector sleeves the card says "1/3 in each of the three highest" and
  "the top 3 is the same thing" as ceil(N/3). The two differ when fewer than seven sector funds are eligible. That
  never happens in the real window, and every world here avoids it.
- **A ranking sleeve left with one fund.** If a ranking sleeve drops to one eligible fund after going live, the
  card does not say whether it holds that fund or goes to T-bills.
- **night[P0].** It is open whether night[P0] is held when P0 is a held session of a calendar sleeve. Held weights
  are unaffected, because S\* > P0.
- **Gaps and part-months in neighbour 2.** XA06 and XA13 do not say what happens with a missing row inside the
  252-return window. XA16 does not say whether a fund's first part-month counts as "complete". The worlds avoid
  both.
- **^IRX missing inside an excess-return window.** The engine credits 0; the signals' handling is not tested.
- **XA09's split scale check.** Not tested: no splits in the worlds.
- **The R9 runner test depends on the runner's structure.** It runs `runner.panel_for` and then
  `runner.evaluate(full=False)`, the chain `run_prelock` uses. A build that reaches S\* another way fails this test
  for a structural reason, not a rule.

## Running

    .venv/bin/python -m pytest tests/test_h042_spec.py

No real data, no network, and no writes outside pytest's temporary folder. Against the throwaway reference the run
took about 35 seconds. The real class's speed is unknown: each world builds it once and reads each output once.
