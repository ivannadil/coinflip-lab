# D09 paper stage: planted misreadings the blind tests should catch

Written by the blind tester from `research/drafts/d09-paper/SPEC.md` (commit 648ca9e) only, without the build. Each
entry is a plausible wrong implementation: where it would sit, what it would do wrong, and the tests (in
`tests/test_d09_paper_spec_*.py`) that fail on it. A reviewer can plant any of them in the build and run those
tests: each must go red. Short names: `stage`, `book`, `mirror`, `messages` and `backup` are the test modules
`test_d09_paper_spec_<name>.py`.

## Sending at or after the cutoff

1. **`mirror.py`, `Mirror.send_for_decision`: the cutoff compared with `>` instead of `>=`**, so a send at exactly
   15:49:30.000 goes out. Caught by `mirror::test_T28_at_15_49_30_nothing_is_sent_and_the_session_stays_clean`
   (expects no transport call at all).
2. **`Mirror.send_for_decision` reads the time once, at the start, and then fires every request**, so a slow
   sequence of requests runs past 15:49:30. Caught by `mirror::test_T28_the_time_is_read_again_before_every_request`
   (each request must follow its own clock reading, and every reading before a request must be before 15:49:30).
3. **`mirror.last_send_moment` returns the close minus 10 minutes (15:50:00), dropping `SEND_MARGIN`.** Caught by
   `mirror::test_ids_last_send_moments_and_slippage`, `mirror::test_the_mirrors_constants` and the 15:49:30 case of
   T28 (it would send).
4. **`last_send_moment` returns 12:49:30 on an early-close day instead of None**, so the mirror sends on 2026-11-27.
   Caught by `mirror::test_T29_nothing_is_sent_on_an_early_close_day` (no call, `WHY_EARLY` on every row) and
   `mirror::test_ids_last_send_moments_and_slippage`.
5. **The cutoff is checked against the wall clock (`pd.Timestamp.now()`) instead of `StockBot.time_now`**, so a
   replay, a test or an `--as-of` dry run follows the real time. Caught by
   `mirror::test_T28_a_tenth_of_a_second_before_the_cutoff_orders_are_sent` and `mirror::test_T27_a_normal_send`
   (both set the bot's clock, not the machine's), and by T28's 15:49:30 case.
6. **The clock check skips `next_close` or `is_open`** (only the skew is checked). Caught by
   `mirror::test_T30_the_clock_check[closed]` and `[13:00 close]`.

## Sending in a dry run or a replay

7. **`StockBot.__init__` ignores `dry_run=True` and builds the real mirror with the default factory.** Caught by
   `mirror::test_a_dry_run_bot_never_calls_its_factory` and
   `mirror::test_T38_a_dry_run_sends_nothing_and_never_touches_the_live_files` (`adapter_from_env` fails the test if
   called; rows must say `dry run`).
8. **`replay(..., stage="paper")` builds its bot with `dry_run=False`.** Caught by
   `mirror::test_T38_a_replay_in_stage_paper_sends_nothing` (it must print "would send" and leave `dry run` rows).
9. **`mirror.adapter_from_env` has no `PYTEST_CURRENT_TEST` fence**, so a test that forgets a transport reaches the
   network with whatever keys it found. Caught by `mirror::test_T24_the_adapter_comes_from_the_environment_or_a_keys_file`
   (keys but no transport under pytest must give None); every module also carries the network tripwire.
10. **The default factory is used whenever no factory is given, not only on the live root**, so a test or sandbox
    bot reads the lab's real `.env`. Caught by
    `mirror::test_off_the_live_root_there_is_no_adapter_unless_one_is_given` (expects `WHY_KEYS` and no call to
    `adapter_from_env`) and by the `never_the_real_env` guard in every module.

## Selling shares the mirror did not buy

11. **`mirror.plan` sizes a sale from the paper book's shares times `SCALE`, or from the account position**, instead
    of what the mirror itself bought. Caught by `mirror::test_T27_a_normal_send` (inherited sales must be
    `WHY_NONE_HELD`, not sent), `mirror::test_T32_planning_a_sell[d, own 0]` and
    `mirror::test_the_mirror_sells_only_what_it_bought_never_the_owners_and_never_short`.
12. **`plan` takes `max(own, account)` or the account alone**, selling the owner's own shares. Caught by
    `mirror::test_T32_planning_a_sell[a]` (own 16, account 26 must sell 16) and the lifecycle test (the owner's 100
    extra shares must still be there at the end).
13. **Own holdings count the quantity sent, not `filled_qty`**, so a partial fill is sold in full. Caught by the
    lifecycle test (a buy that filled 3 shares must be sold as 3).
14. **The sale ignores the split factor or applies it to the account quantity.** Caught by
    `mirror::test_T32_planning_a_sell[e]` (own 16, split 2.0, account 40 must sell 32).
15. **`mirror.py` calls `AlpacaPaper.mirror_targets` (whole-account targets) or `cancel`.** Caught by
    `mirror::test_T23_no_live_host_no_http_library_and_the_execution_code_unchanged` (static) and the autouse
    `never_the_fund_side_or_a_cancel` fixture (any call fails the test).

## Shorting or borrowing

16. **A sale is not clamped by what the account holds** (only by own holdings). Caught by
    `mirror::test_T32_planning_a_sell[b]` (account 12 must sell 12), the random
    `test_T32_a_sell_never_exceeds_what_was_bought_or_what_the_account_holds`, and the lifecycle test (the owner sold
    two by hand; the fake account asserts it never goes short).
17. **A negative (short) or fractional account position is read with `abs()` or rounded up.** Caught by
    `mirror::test_T32_planning_a_sell[account short]` and `[account under a share]` (`WHY_ACCOUNT_NONE`).
18. **A buy is fitted to `buying_power` instead of `cash`.** Caught by
    `mirror::test_buys_are_sized_by_cash_never_by_buying_power` (no cash, $400,000 of buying power: nothing bought).
19. **The cash check is per order, not cumulative over the buys planned so far** (or counts buys it did not
    plan). Caught by `mirror::test_T31_the_account_check[cash for one buy]` and
    `mirror::test_T32_cash_is_counted_over_the_buys_planned_so_far` (the later, smaller buy must still go).
20. **Mirror orders go out fractional or notional** (`"qty": "26.77"`). Caught by `mirror::test_T27_a_normal_send`
    (exact POST bodies, `qty` = `str(floor(...))`).

## Promoting without the owner's yes, or with fewer than ten clean sessions

21. **`promotion_check` reads `clean` (all clean sessions) instead of `clean_in_a_row`.** Caught by
    `stage::test_T2_each_refusal_has_its_own_text_and_writes_nothing[a]` (9 of 10 clean, 7 in a row: refused).
22. **`MIN_CLEAN` off by one (`>= 9`).** Caught by `stage::test_nine_clean_sessions_in_a_row_are_not_enough` and
    `stage::test_the_stage_modules_constants`.
23. **`StockBot.promote_to_paper` records the event without running `promotion_check`** (it only checks the
    words). Caught by every case of `stage::test_T2_each_refusal_has_its_own_text_and_writes_nothing` (it must raise
    `PromotionRefused` and write no event and no `paper.db`).
24. **The command takes `--owner-words` as the yes** (promotes without `--owner-yes`). Caught by
    `messages::test_T46_promote_to_paper_from_the_command_line` (words without the yes: exit 1, nothing recorded).
25. **The checks run in another order** (the owner's yes first, so a bot with 7 clean sessions is told only that
    the yes is missing). Caught by `stage::test_T2_each_refusal_has_its_own_text_and_writes_nothing[l]` and
    `stage::test_T2_the_checks_run_in_the_specified_order`.
26. **A promotion is accepted inside the decision's run-up, or before today's bookkeeping is done.** Caught by T2
    (i) and (j), `stage::test_a_promotion_after_todays_decision_waits_for_its_bookkeeping` and
    `stage::test_T4_an_early_close_day_and_its_run_up` (12:32 on an early close).
27. **A promotion is accepted with the mirror switched on** (one yes covering both). Caught by T2 (g).

## A hand-edited stage being obeyed

28. **`stage_at` (or `status`) takes the stage from `cfg.stage`.** Caught by
    `stage::test_T6_a_hand_edit_in_the_config_is_caught_and_never_gives_orders` (no `paper.db`, a shadow DECIDE
    record with `stage_problems`, not clean) and `messages::test_T45_status_with_a_hand_edit` (the first line stays
    the shadow line).
29. **`verify` never compares the `stage_head` flag with the last row.** Caught by
    `stage::test_T7_a_hand_edit_in_the_ledger_is_caught[b]`.
30. **`verify` checks the `prev_sha` links but never recomputes `sha`**, so an edited `owner_words` passes. Caught by
    `stage::test_T7_a_hand_edit_in_the_ledger_is_caught[a]`.
31. **The bot obeys a paper event whose `paper.db` has no epochs row** (a forged, hash-consistent event, or a deleted
    paper book). Caught by `stage::test_T7_a_forged_but_consistent_event_without_its_paper_book_is_not_obeyed` and
    `stage::test_a_deleted_paper_book_is_a_stage_problem`.
32. **The hash uses `ensure_ascii=False`, other separators, or the detail as a dict.** Caught by
    `stage::test_the_owners_words_are_kept_exactly_and_hashed_by_the_specified_formula` (curly quotes and a check
    mark in the words) and T3's `sha` check.
33. **A `replay` or `dry_run` event is accepted in the live ledger, or `seed_paper_stage` runs there.** Caught by
    `stage::test_T7d_seeding_refuses_the_live_ledger_and_a_replay_event_there_is_a_problem`.
34. **`verify` accepts a paper event from an automatic cause, without the owner's yes or words, with nine clean
    sessions, or on a non-session.** Caught by `stage::test_verify_names_an_event_the_bot_would_never_write`.

## Parity differences not caught

35. **Parity tolerances too loose** (a cent for prices, 1e-9 for weights) **or relative.** Caught by
    `book::test_T21_planted_differences[a: price +0.01]`, `[d: cost +0.006]`, `[g: cash +0.006]` and
    `[f: an eod weight +1e-9]`.
36. **Parity checks the orders only, not `positions_eod` and the mark.** Caught by T21 (e), (f) and (g).
37. **No P7 check: a FILLED paper order with no shadow fill passes.** Caught by T21 (h).
38. **P1 looks at CLOSE_BOOK fills only, so a shadow sale at the open goes unseen.** Caught by T21 (i) (the exact
    sentence "... the shadow book sold it at the open but the paper book has no order for it") and
    `book::test_an_opening_sale_in_stage_paper_is_never_booked_and_ends_in_a_parity_error`.
39. **A missing official close is filled at NaN or skipped, and an EXPIRED order or a NaN-price shadow fill is not
    a difference.** Caught by `book::test_T22_a_missing_official_close_expires_the_order_and_is_a_parity_error`.
40. **A parity error is alerted but the bot stays in paper** (no automatic return). Caught by every error case of
    T21 (a `parity_error` event effective 2026-11-20, and no paper order on 11-20).
41. **A failed paper booking at CLOSE_BOOK is never retried, or a second failure passes as parity.** Caught by
    `book::test_T19_a_paper_book_that_cannot_be_updated_at_the_close` (both cases).

## A mirror failure touching the clean count

42. **A mirror problem calls `_not_clean` or writes the `sessions` table.** Caught by every case of
    `mirror::test_T39_a_session_whose_only_problem_is_the_mirror_stays_clean`, T28's 15:49:30 case and
    `mirror::test_T36_reconciliation[fewer]` (clean, with an empty `why`).
43. **A mirror exception escapes DECIDE**, leaving the phase RETRY or the paper orders unrecorded. Caught by
    `mirror::test_T34_mirror_failures_never_touch_the_book` (DECIDE DONE, orders ACCEPTED, state.db equal to A's).
44. **`book_close` or parity is skipped when the mirror failed.** Caught by T34 and T39 (every paper order FILLED,
    parity ok).
45. **A guard refusal (a live `AK...` key) is made an error that costs the clean streak, or the key text is
    stored.** Caught by `mirror::test_T39_a_session_whose_only_problem_is_the_mirror_stays_clean[guard refused the
    key]` (one ERROR `mirror:guard`, clean, the key in no file or message).

## D09's decisions differing between shadow and paper

46. **The paper path feeds the decision**: a REJECTED order removes the target, or the orders are written inside the
    decision's transaction so a paper failure rolls the decision back. Caught by
    `book::test_T16_orders_that_cannot_be_recorded_never_touch_the_decision` and
    `book::test_T15_a_rejected_order_ends_the_paper_stage` (11-20's state.db rows equal A's), and by T9.
47. **The kill switch sells the holdings, or changes the shadow decision.** Caught by
    `stage::test_T8_the_kill_switch_ends_the_paper_stage_and_closes_nothing` (11-20 equals A's; the paper positions
    unchanged).
48. **Paper applies the fund account's 1% daily loss or 5% drawdown limits** (or any other extra filter) to D09's
    trades. Caught by `book::test_T9_paper_decides_exactly_as_shadow_and_every_close_matches` and
    `book::test_T10_the_long_replay_paper_equals_shadow_on_every_session` (equal state.db tables over five and over
    about a hundred sessions).
49. **The coin-flip control gets paper orders or mirror orders.** Caught by T9 (no paper order for a control-only
    key; every order's `bot_id` is D09).

## The backup leaving out paper.db

50. **`qlab/backup.py` adds `var/stockbot/paper.db` to the required `LEDGERS`** (every backup before a promotion
    would fail, and `tests/test_backup.py` would break). Caught by
    `backup::test_T49_the_ledgers_lists_gain_exactly_one_optional_entry` and
    `backup::test_T49_a_missing_paper_book_is_recorded_and_is_no_failure`.
51. **The optional entry points at `var/paper.db` (the fund bots' book) or uses another name.** Caught by
    `backup::test_T49_the_paper_book_is_copied_and_checked` (4 rows in `stockbot-paper.db`, 2 in `paper.db`) and the
    exact `OPTIONAL_LEDGERS` check.
52. **The backup leaves `paper.db` out entirely.** Caught by `backup::test_T49_the_paper_book_is_copied_and_checked`.
53. **A damaged `paper.db` only warns** (optional, so never a failure). Caught by
    `backup::test_T49_a_damaged_paper_book_fails_the_run_and_the_rest_is_still_copied`.

## Other places a misreading would show

54. **The paper book is opened at `var/paper.db`** (the fund side's file). Caught by
    `book::test_T20_the_paper_book_is_var_stockbot_paper_db_and_never_var_paper_db`.
55. **`qlab unkill` (removing the kill file) puts the bot back in paper.** Caught by T8 (11-23 runs in shadow, still
    two events).
56. **The `paper_failure` return takes effect at T** (rewriting today) **instead of the first session with no DECIDE
    record**, or the kill switch takes effect at the next session. Caught by T15 (effective 2026-11-23) and T8
    (effective 2026-11-20, no order on 11-20).
57. **Back to shadow sells what the mirror holds.** Caught by
    `mirror::test_back_to_shadow_leaves_the_mirrors_shares_alone_and_says_so` (no call at all on 11-20).
58. **An `unknown` order (no answer) is sent again, or its error text, which may carry the key, is stored.** Caught
    by `mirror::test_T34_mirror_failures_never_touch_the_book[no answer on POST]` and
    `mirror::test_T33_a_mirror_order_is_sent_at_most_once`.
59. **A row still `sending` is posted again.** Caught by `mirror::test_T33_a_row_still_sending_stops_its_id_being_posted`.
60. **Shadow messages change** (a stage word added to the shadow titles or the week's text). Caught by
    `messages::test_the_shadow_week_message_is_byte_identical_to_todays`,
    `messages::test_T44_shadow_never_says_paper_and_every_paper_message_does` and the unchanged fixed-text tests of
    `tests/test_stockbot.py` (kept byte-identical by `backup::test_T50_no_existing_test_file_changed`).
