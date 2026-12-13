# H043 (Stack 2) blind tests: notes for the review

PAPER research. `tests/test_h043_spec.py` (125 tests) and `tests/_h043_spec_support.py` were written from the card
(`research/hypotheses/H043-long-short-stock-stack.md`, committed at 23ce770), the build contract
(`research/drafts/stack-2/BUILD-CONTRACT.md`, 72c2472), `research/CONVENTIONS-STOCKS.md`, `research/CONVENTIONS.md`
and the lab's code on main. The builders' branches (`stack-2-s2a`, `stack-2-s2b`) and worktrees were not read. No real
price, no network, no `.env`.

## How the tests were checked before the build existed

- **The oracle.** The support module writes the card's rules R1 to R9, the twin section and the four neighbours as plain
  slow code (`Oracle`). Every world is made up: random markets (84 stocks, the funds, ^IRX; dividends, splits, a
  spin-off, Rule 201 lows and opens, halts, one stock that stops and one that fails, lists that drift, sectors with
  gaps) and hand-designed worlds for single rules.
- **Float noise.** Where a world lands within float noise of a boundary, the oracle raises `Ambiguous` and the world is
  changed, never the expected answer. Boundaries: a near tie at a leg's edge, a change within 1e-10 of the band, a gross
  within 1e-12 of 1 where the cap would act, -10% for Rule 201, half for a failure, 1.25 for N2.
- **A throwaway build.** The oracle was copied into a scratch copy of the lab outside the repository (never committed),
  with its float-noise refusals turned off. It was wrapped in the contract's five modules: `LSData`, `LSStockStack` and
  `Decision`, `run_ls` and `LSCosts`, `spells` and `twin_decisions`, and `ls_runner.run_prelock` with its guard. All
  125 tests pass against it, in about 45 seconds.
- **Planted misreadings.** 102 misreadings were planted in that copy, one at a time, and every one made at least
  one test fail. That includes four that look ahead, and G0 catches all four. The appendix lists each one with the
  number of tests that failed on it.
  - The first pass missed three. Two were planting slips: "no bar before the cap" added a step without removing the
    later one, and a failure taken for a stop was relabelled where the engine never read the label. The third,
    a dropped spell that still draws, was a real gap. numpy keeps half of a 64-bit word for small draws, so one stray
    draw shows only two draws later, and the fallback world had a single draw after the drop.
  - The step-order test and the fallback world were then rebuilt, the two slips planted again, and all three are
    caught.
  - SP19's excess-return check, the half cent over the open (the cost world's close now differs from its open) and
    G0's choice of points were added during the last pass. These can only add failures.
- **On this branch** (no build), every test fails on an import error (`ModuleNotFoundError` or `ImportError` for
  `qlab.strategies.stack2`, `qlab.stocks.ls_data` or `qlab.research.ls_runner`), and nothing else.

## Ten rules a build is most likely to get wrong, and the tests that catch them

Each item names the rule, the misreadings planted for it, and the tests that failed on them.

1. **Timing (R3, R2).** A decision made after the close of ME(m) or WE(w) trades at the next opening auction. It is
   held from day[trade] through night[next trade]; night[trade] still carries the old weight. N2's week is Monday to
   Sunday, so holiday weeks move WE(w) and NX(w). The N2 decision of 2017-01-27 is in force at S* and is bought there.
   - Planted: trading at the close; trading a day late; N2's week-end one session early.
   - Caught by: `test_R3_a_position_is_held_from_day_of_its_trade_through_night_of_the_next_trade`,
     `test_R3_monthly_sleeves_decide_at_each_month_end_and_trade_at_the_next_open`,
     `test_R3_N2_decides_at_each_week_end_and_holds_to_the_next_weeks_first_open` (Presidents' Day, Good Friday,
     Memorial Day, July 4), `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, and every held-weight
     comparison.
   - Nothing may read past the decision's close. Four look-ahead misreadings were planted (the window one session
     late; SP19, SP27 and N2 each reading the next session); all four fail
     `test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights`.

2. **D\*, S\* and liveness (R2, R1).**
   - D\* is the LATEST first live decision.
   - A monthly sleeve is live only with a choice set of at least 50.
   - The beta's window (first bar on or before d-252) puts D\* at 2017-01-31.
   - Nothing is held over night[S\*].
   - Planted: the earliest first live decision; live from any choice set.
   - Caught by: `test_R2_D_star_is_2017_01_31_and_S_star_2017_02_01_on_a_world_from_2016_01_04`,
     `test_R2_S_star_waits_for_the_last_sleeve_to_go_live` (N3's lists from 2016-12),
     `test_R1_R2_the_beta_needs_the_first_bar_252_sessions_before_the_decision`,
     `test_R2_a_sleeve_is_live_only_with_a_choice_set_of_50`.

3. **The band, the cap and the order of the steps (R7).**
   - The band compares the new target with the HELD weight. A change of exactly the band trades.
   - The cap sets EVERY key held above its target to its target. It does not scale the book.
   - "No daily bar" is the last step, after the cap. So only a key without a bar can lift the book over 1.
   - Planted: comparing with the last target; `>` for `>=`; a band of 0.0001; no cap; a cap that scales; "no bar"
     before the cap (two variants); "no bar" ignored.
   - Caught by: `test_R7_the_band_compares_the_target_with_the_held_weight_at_0_0002`,
     `test_R7_a_change_exactly_at_the_band_trades_and_one_just_under_it_holds`,
     `test_R7_the_cap_resets_every_key_held_above_its_target_when_the_book_is_over_one`,
     `test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one`.

4. **Rule 201 (R7 step 3, R8.5).**
   - (A) reads the low of t-1 against the close before it, on t-1's share basis (dividend, split). Across a gap it reads
     the last close before t-1, and it cannot trigger without a bar on t-1.
   - (B) reads the night return into t, bridged across a gap.
   - Only a new or larger short is blocked: a long may be sold, a short covered.
   - The blocked short is placed at the first open without a restriction.
   - Planted: Rule 201 ignored; (A) on the raw close; (A) needing a bar on t-2; (B) ignored.
   - Caught by: `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction`
     and the random-world held weights.

5. **The beta (R5, R1).**
   - The OLS slope of EXCESS returns, with an intercept, shrunk to 0.6 x slope + 0.4, floored at 0.1, with no cap.
   - The window rule: first bar on or before d-252, and 168 of 252 pairs.
   - A beta for every key with the data, in the universe or not.
   - Planted: no shrink; no floor; a cap; raw returns; no intercept; 167 of 252; first bar on or before d-251.
   - Caught by: `test_R5_beta_is_0_6_ols_plus_0_4_floored_at_0_1_with_no_cap_on_excess_returns_with_an_intercept`,
     `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252`,
     `test_R5_betas_at_every_decision_match_the_card`, and the sizing test below.

6. **One order per sleeve, ties by key, and SP06's two stages (R4, R6).**
   - The long leg is the first ceil(N/5) of one order. The short leg is the LAST ceil(N/5) of the same order, so a tie
     at the short end goes to the LATER keys. Keys sort by name, not by their place in the arrays.
   - SP06 sorts on PRET first, then takes the lowest ID, sign(PRET) included. On equal ID the earlier key counts as
     lower.
   - Planted: ties by array position; the short leg as its own ascending order; floor(N/5); SP06 without sign(PRET),
     with ID ties by PRET, in one stage, or with a window off by one; terciles' first stage uncapped.
   - Caught by: `test_R4_ties_are_broken_by_key_one_order_long_first_short_last_SP19`,
     `test_R6_SP06_sorts_on_past_return_first_then_takes_the_lowest_ID_with_ties_to_the_earlier_key`,
     `test_R6_N3_rank_201_for_a_key_new_to_the_list_and_ties_by_key`,
     `test_R6_SE05_predicted_dividend_against_the_trailing_year_on_todays_share_basis` (zero-score keys at the short
     end), `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, and (terciles)
     `test_neighbours_2_3_4_decisions_and_held_weights_match_the_card`.

7. **The constructed and new sleeves (R6).**
   - SE05: lags 2, 5, 8 and 11 from m; the LATEST predicted amount; amounts divided by later splits; the raw close;
     non-payers stay in at 0.
   - N2: calendar weeks; the 26-week base is a mean over SESSIONS; pressured at 1.25; a and b with a + b <= p; ties by
     ticker; no sign condition; a sector is needed.
   - N3: rank 201 for a key new to the list; m-2 against m+1.
   - SP27: volumes on d's share basis; 4 of 5 formation bars.
   - SP11: the sector of the decision session; total returns. SP19: total returns, not excess.
   - Planted, among others: SE05 with the earliest amount, no split basis, or lags from m; N2 at 1.5, without
     a + b <= p, with a sign condition, ties reversed, without the sector filter, or with a mean of weekly means; N3
     with 200, without new keys, from m-3, or against m; SP27 raw volumes or 5 of 5; SP11 last month's sector or
     price returns; SP12 last month's residuals; SP19 over two months or on excess returns.
   - Caught by: the seven designed sleeve tests (`test_R6_*`) and
     `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`.

8. **The costs (R8).**
   - Trading costs max(0.15 bp, the key's `rest` half-spread for the year, or the nearest year with the earlier one on
     a tie) + 0.35 bp a side, on |H - H-| at the open.
   - A key with no `rest` value pays half a cent over the open.
   - The borrow fee (0.01) and the bill charge (rf(t-1)) are charged on the shorts in night segments, at calendar
     days / 360. G4 doubles trading and borrow, never the bill.
   - Shorts pay dividends through the total-return night. A day is (1 + night)(1 + day) - 1. S\* pays its entry.
   - Planted: the later year on a tie; no floor; the `open` half-spread; /365; per session; rf(t); no bill charge;
     G4 doubling the bill; nights without dividends; an additive day; no entry cost.
   - Caught by: the five `test_R8_*` hand tests,
     `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day` and
     `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`.

9. **Stopped trading and gaps (R9, R1).**
   - Stopped trading applies to longs and shorts alike. The holding ends at the close of the last day with a bar.
   - A failure (under half the close 20 sessions earlier) is worth zero: a long loses its weight, a short gains it.
   - From the ending the key's weight is zero in every sleeve until EACH sleeve's next decision.
   - The move across a gap, with the corporate actions in it, counts in the first night after it.
   - Trades (for G1) are runs of one sign: a switch from long to short starts a new trade.
   - Planted: no stops; a failure ending at its close; a failure never booked; zero until the last sleeve's next
     decision; three sessions for a stop; the gap's move lost; the gap bridged without its dividend; a sign switch
     that continues a trade.
   - Caught by: `test_R9_stopped_trading_ends_longs_and_shorts_at_the_close_a_failure_at_zero`,
     `test_R7_R9_a_key_without_a_bar_is_not_traded_and_its_gap_counts_in_the_first_night_after`,
     `test_R9_a_switch_from_long_to_short_ends_a_trade_and_a_resize_does_not`,
     `test_R9_trades_are_runs_of_one_sign_on_the_classs_held_weights`, and the random-world engine comparisons.

10. **The twin.**
    - The draw order: start decision, then R6's sleeve order, long before short, the real key by NAME.
    - One `rng.integers(len(eligible))` over the eligible keys sorted by name.
    - A key is eligible if it is in the choice set at every decision of the spell and the twin's same sleeve does not
      hold it from i0-1 to i0+L (spells never merge).
    - The fallback to i0's choice set still never merges.
    - A dropped spell draws nothing and is counted.
    - Seeds: [43, 0, j] for twins, [43, 1, c] for chance stacks, [43, 2, c, j] for their twins.
    - Planted: sleeve before time; short before long; keys by position (real or eligible); merging; no fallback; a
      fallback that merges; eligibility at the start only; another draw; a drop that draws; drops not counted.
    - Caught by: `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly`,
      `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none`,
      `test_twin_keys_are_eligible_over_the_whole_spell_and_spells_never_merge`,
      `test_twin_on_a_random_world_draws_and_held_weights_match_the_card`,
      `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`.

## Where the card (or the contract) was ambiguous, and how the tests read it

1. **SP06's Los on a tie.** "Win is the q keys with the highest PRET; Los is the q keys with the lowest. Ties go by
   key." Win is the first q of the one order. For Los it reads two ways: the last q of that order (the later key on a
   tie), or the earlier key preferred. Not pinned. The oracle refuses a world with an exact PRET tie at Los's edge.
   (Equal IDs are pinned: "the earlier key counts as lower".)

2. **N2 and the minimum of 50.** R4 puts a sleeve with N < 50 in T-bills. R2 says N2 is live when its inputs are
   defined, and N2 has its own rule of 10 a side.
   - Read: N2 is not put in cash for N < 50, and it is live once its fund inputs exist and its choice set is not empty.
   - No world here has N2's choice set under 50 where either reading would change an answer. In
     `test_R2_a_sleeve_is_live_only_with_a_choice_set_of_50`, D\* is the same under both.

3. **"A twin key without a beta at a later decision of its spell uses its latest earlier beta."** "Latest earlier"
   can mean the spell's latest earlier decision, any earlier decision session (the contract's `held_weights` says "each
   key's latest beta at or before the decision"), or any earlier session.
   - The test makes the key's beta constant through time, so all three agree.

4. **A beta for a key outside the universe.** R5 and R1's window rule never read U.
   - Read and pinned: `betas(data)` gives such a key its beta
     (`test_R5_a_beta_is_a_property_of_the_data_not_of_the_universe`).
   - It matters only to a twin key held after its choice set changes.

5. **The fallback and "never merge".** "If no key is eligible, the requirement falls back to the choice set at i0 only."
   - Read: only the choice-set requirement falls back. Keys held by the twin's same sleeve from i0-1 to i0+L stay
     excluded (Choice 29: "Twin spells never merge").
   - Pinned in `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none`.

6. **A dropped spell and the generator.** Read: a dropped spell draws nothing (there is nothing to draw from, and
   `rng.integers(0)` raises). Pinned. Note: `integers(1)` does not advance numpy's generator, so a build that skips
   size-one draws is not caught, and need not be.

7. **The cost of a stopped holding's sale.** R8.1 charges changes "at an opening auction". CONVENTIONS-STOCKS 4 (E3)
   sells a stopped holding at its last close, at that close's rate.
   - Not pinned: the tests allow up to |H| x the key's rate on the ending day and the day after.

8. **Where a failure's loss is booked.** Read with E3: in the day segment of the last day with a bar (it "ends at that
   close"). Pinned: a build that books it in the next night fails `test_R9_*`.

9. **What "a held key" means for stopped trading.**
   - Read: the stack's netted held weight is not zero at the close. A key held long by one sleeve and short by another
     in equal size is not held, and its sleeves keep their weights.
   - No world puts a stopped key in that position.

10. **Neighbour 1.** Four points are open:
    - (a) a session's paper return: the night's excess plus the day's, or the two compounded;
    - (b) "sessions on which the sleeve held positions": any segment held, or both;
    - (c) whether a sleeve's paper positions before S\* count (N2 is live from 2017-01-06);
    - (d) when N2's share changes in a week that straddles a month's first session.
    - Read: (a) added, (b) any segment, (c) from the sleeve's first live decision, (d) from the month's first session,
      for every sleeve.
    - The test makes all four moot: flat nights and no cash return; every sleeve starts on 2017-05-01 (a Monday and a
      month's first session); shares are read only on sessions where the readings agree; a 3% tolerance.
    - The random-world test checks only that shares stay 1/9 through May 2017, which holds under every reading.

11. **Neighbour 4's window.** "Neighbours are scored on the same window." A class built with six sleeves could find
    its own D\* among the six.
    - The tests pass the baseline's S\* as `start`. Neighbour 4's own `score_start` is not tested.

12. **The L/S noise report without an `official` field.** The contract says the report always has it, true only at
    n = 200. `runner.check_v2_in_force` accepts a missing field for its own three reports. Not tested either way.

13. **Gaps in the contract, found by adapters** (`tests/_h043_spec_support.py`). Each adapter fails with a message
    listing what it found.
    - LSCosts' constructor (a field whose name holds "spread" or "table", else positional). The table is given in the
      file's layout, readable both as `pre_lockbox_spreads`' whole answer and as its `keys`.
    - LSResult's attribute names (for example `daily_excess`, `trading_cost`, `borrow_fee`, `bill_charge`, `trades`).
    - Spell's fields.
    - Whether `run_ls`'s `end` is included: the tests pass one session past the last day they read.
    - Whether `start` and `end` are indices or dates: indices first, then dates.
    - Where the count of dropped spells lives: a second return value, or an attribute on the answer.

14. **Which decisions `decisions()` returns.** The tests compare only decisions held in the window (until > S\*).
    `spells()` takes no S\*, so the tests hand the twin functions window decisions only. A build whose `decisions()`
    also returns earlier decisions must drop them before the twin (the spells "cover every decision whose position is
    held in the window").

15. **The cut spread table.** R8 cuts the table to 2021 "as the stock runner cuts it", and R8.9 has the lockbox look
    read the full table "by the same rule".
    - Read: LSCosts charges the table it is given, and the cut is the runner's. The cut is not tested here.

16. **G0 and stopped trading.** The contract's G0 says held weights up to the point must be unchanged. But stopped
    trading looks five sessions ahead.
    - The G0 test compares held weights only for keys with a bar on each of the six sessions up to the point.
    - Decisions and betas are compared for every key.

17. **Rule 201 at exactly -10%.** In floating point 90/100 - 1 is not -0.10, so the boundary cannot be pinned. Worlds
    stay 1.5% from it.

## Assumptions about the build's structure

These can fail a correct build for a reason that is not a rule. Read the failure message first.

- **The runner's guard tests.** Research folders and the ledger are moved to a temporary folder, and the card's
  commit and the stock runner's repository and data checks (`cards.is_committed`, `cards.code_sha`,
  `stock_runner.git_status_tracked`, `stock_runner.check_data_committed`, and `ls_runner`'s own functions of those
  names, if any) answer yes.
  - Every way past the guard raises a marker: `build_ls_data`, the ledger's record functions,
    `build_stock_panel` and `store.load`.
  - A refusal must name `noise_test_ls_stacks_v2`, or come from `check_v2_in_force` ("gates v2 is not in force
    yet").
  - A runner that checks the repository with its own git call before the guard needs a committed tree.
  - The L/S report's path must be read from `config.RESEARCH` when the run starts, not fixed at import.
- **The dispatch test** replaces `ls_runner.run_prelock`, so `runner.run_prelock` must look it up when it runs.
- **Hand-made decisions.** Many tests hand `held_weights` and the twin functions their own `Decision` lists: every
  sleeve's decisions, each with a full choice set, and cash decisions with empty legs. A build must take any decisions
  given (the contract: "Passing other decisions (a twin's) recomputes everything from those keys").
- **Parameters.** Tests build the class with the card's params, a neighbour's, or either with `band` changed
  (0, or an exact float). The class must honour `band` from its params.

## What the tests do not check

- **The runner past its guard:** the counted run, its report, the ledger rows (the baseline and four neighbours),
  G0 through the runner, the twins' p, the slices and the deflated Sharpe. Also the cut spread table, the seeds the
  runner itself uses, and each sleeve's stand-alone result.
- **The L/S noise test** (`ls_noise`, `qlab noise-test --ls-stacks`): its resume and its report.
- **`build_ls_data` on real data**, including B001's volume-scale check.
- **The speed targets** of the contract.
- **The count of keys whose netted position grows after they leave the universe** (the build reports it).
- **Two first-bar rules that never bind:** SE05's (on or before FS(m-11)) and SP27's (on or before d-249). The beta's
  window (on or before d-252) is always stricter.
- **The exposure and turnover series.** Their names are not in the contract.
- **SP12's scale.** The window's residual sd (n-1) and sqrt(n_M) scale every key alike when the windows are full, so
  a slip there shows only through keys with gaps.
- **N1's cash, and SP12 and N1 in general.** They are checked only through the random worlds' comparisons; there is
  no designed test. Taking N1's fund returns without cash, and SP12's residuals from the wrong month, were caught that
  way.

## Running

    .venv/bin/python -m pytest -p no:cacheprovider tests/test_h043_spec.py

Nothing is written outside pytest's temporary folders. The real class's speed is unknown. Each random world builds
the class once per setting and reads each output once. The heaviest test runs `twin_decisions` 200 times on a world of
84 keys.

## Appendix: every planted misreading

Each misreading was planted alone in the throwaway build and the whole file run.

- "Tests failed" counts the failing test cases in that run; each parametrized case counts once.
- The last column names up to two of the failing test functions.
- A fail-fast pass with the final file confirmed that every one fails at least one test.

| Misreading | What it changes | Tests failed | Among them |
|---|---|---|---|
| `beta_no_shrink` | R5: the OLS slope without 0.6 x + 0.4 | 27 | `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252`, `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star` and 12 more |
| `beta_no_floor` | R5: no floor at 0.1 | 1 | `test_R5_beta_is_0_6_ols_plus_0_4_floored_at_0_1_with_no_cap_on_excess_returns_with_an_intercept` |
| `beta_capped` | R5: an upper limit (1.5) the card does not have | 24 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 9 more |
| `beta_raw_returns` | R5: raw returns instead of excess returns | 26 | `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252`, `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star` and 11 more |
| `beta_no_intercept` | R5: OLS through the origin | 25 | `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252`, `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star` and 10 more |
| `window_first_bar_d251` | R1 (i): first bar on or before d-251 | 1 | `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252` |
| `window_min_167` | R1 (ii): 167 of 252 | 1 | `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252` |
| `d_star_earliest` | R2: D* the earliest first live decision | 12 | `test_R1_R2_the_beta_needs_the_first_bar_252_sessions_before_the_decision`, `test_R2_D_star_is_2017_01_31_and_S_star_2017_02_01_on_a_world_from_2016_01_04` and 8 more |
| `live_without_50` | R2: live from any choice set | 1 | `test_R2_a_sleeve_is_live_only_with_a_choice_set_of_50` |
| `trade_at_the_close` | R3: the new weight already held over the night before the trade's open | 22 | `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night`, `test_R3_a_position_is_held_from_day_of_its_trade_through_night_of_the_next_trade` and 7 more |
| `monthly_trade_a_day_late` | R3: monthly trades at the second session of the month | 32 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `week_ends_thursday` | R1/R3: N2's week-end taken as the session before the week's last | 19 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 8 more |
| `min_choice_40` | R4: a minimum of 40 instead of 50 | 2 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` |
| `legs_floor` | R4: floor(N/5) a side | 31 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 8 more |
| `ties_by_index` | R4: ties by the key's position in the data, not its name | 21 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 8 more |
| `short_leg_own_order` | R4: the short leg as the lowest scores with ties to the earlier key | 15 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 6 more |
| `universe_on_decision_day` | R4: U read on the decision session instead of the trade session | 30 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 5 more |
| `sp06_no_sign` | SP06: ID without sign(PRET) | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp06_id_ties_by_pret` | SP06: equal IDs ordered by PRET, not key | 16 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp06_one_stage` | SP06: long the top fifth by PRET (no second sort) | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp06_window_shift` | SP06: formation d-252 .. d-22 | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp11_sector_of_last_month` | SP11: the sector read at ME(m-1) | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp11_price_return` | SP11: price return instead of total return | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp12_last_months_residuals` | SP12: residuals of month m-1 | 16 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 5 more |
| `sp19_two_months` | SP19: two months of returns | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp27_no_split_basis` | SP27: raw share volumes | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `sp27_five_of_five` | SP27: all five formation bars | 9 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 4 more |
| `se05_earliest_predicted` | SE05: D_pred from the earliest predicted ex-date | 1 | `test_R6_SE05_predicted_dividend_against_the_trailing_year_on_todays_share_basis` |
| `se05_no_split_basis` | SE05: amounts not put on today's share basis | 1 | `test_R6_SE05_predicted_dividend_against_the_trailing_year_on_todays_share_basis` |
| `se05_lags_from_m` | SE05: lags 3, 6, 9, 12 counted from m | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `n1_score_with_spy` | N1: SPY kept in the score | 14 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 5 more |
| `n1_no_cash` | N1: fund returns not over cash | 11 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 3 more |
| `n2_threshold_1_5` | N2: pressured at 1.5 | 13 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 4 more |
| `n2_no_a_plus_b` | N2: legs may share sectors (no a + b <= p) | 14 | `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night`, `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card` and 5 more |
| `n2_sign_condition` | N2: long sectors must have fallen against SPY | 7 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 4 more |
| `n2_ties_reversed` | N2: ties by ticker, later first | 1 | `test_R6_N2_pressured_sectors_the_a_b_rule_cash_weeks_ties_by_ticker_and_no_sign_condition` |
| `n2_no_sector_filter` | N2: keys without a sector in the choice set | 12 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 3 more |
| `n3_rank_200` | N3: a new key counts as 200 | 7 | `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card`, `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month` and 3 more |
| `n3_drop_new_keys` | N3: keys not on m-2's list left out | 15 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `n3_three_months` | N3: rank(m-3) | 16 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_S_star_waits_for_the_last_sleeve_to_go_live` and 7 more |
| `n3_this_month_m` | N3: 'this month' read as m | 15 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `dollar_neutral_always` | R5: dollar-neutral legs in the baseline | 21 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 7 more |
| `grosses_swapped` | R5: g_L = beta_L / (beta_L + beta_S) | 22 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 8 more |
| `no_latest_beta` | R5/twin: a key without a beta at the decision sized with 1.0 | 1 | `test_twin_a_key_without_a_beta_at_a_later_decision_uses_its_latest_earlier_beta` |
| `band_against_last_target` | R7: the band compares the new target with the last target | 23 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction` and 8 more |
| `band_strict` | R7: |T - H| > band | 1 | `test_R7_a_change_exactly_at_the_band_trades_and_one_just_under_it_holds` |
| `band_half` | R7: a band of 0.0001 | 21 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 8 more |
| `no_cap` | R7: no cap | 2 | `test_R7_the_cap_resets_every_key_held_above_its_target_when_the_book_is_over_one`, `test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one` |
| `cap_scales_down` | R7: the cap scales the book down | 2 | `test_R7_the_cap_resets_every_key_held_above_its_target_when_the_book_is_over_one`, `test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one` |
| `no_rule_201` | R7/R8: Rule 201 ignored | 19 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction` and 4 more |
| `rule_201_A_no_basis` | R8.5 (A): the low against the raw close before it | 1 | `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction` |
| `rule_201_A_no_gap` | R8.5 (A): needs a bar on t-2 | 1 | `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction` |
| `rule_201_B_ignored` | R8.5 (B) ignored | 15 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction` and 4 more |
| `halt_before_cap` | R7: 'no daily bar' before the cap, and the cap may sell a key without a bar | 1 | `test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one` |
| `halt_ignored` | R7: a key without a bar traded anyway | 22 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R9_a_key_without_a_bar_is_not_traded_and_its_gap_counts_in_the_first_night_after` and 7 more |
| `shares_one_eighth` | R7: shares 1/(n-1) | 37 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 18 more |
| `six_sleeves_at_one_ninth` | neighbour 4: the six at 1/9 | 2 | `test_neighbours_2_3_4_decisions_and_held_weights_match_the_card` |
| `cost_nearest_later` | R8.1: nearest year, the later on a tie | 5 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day` and 1 more |
| `cost_no_floor` | R8.1: no 0.15 bp floor | 5 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day` and 1 more |
| `cost_open_table` | R8.1: the open half-spread where there is one | 6 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_buys_sells_short_sales_and_covers_pay_the_same_rate_on_the_change_and_the_entry_at_the_start` and 2 more |
| `cost_halfcent_close` | R8.1: half a cent over the close | 6 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day` and 2 more |
| `borrow_365` | R8.2: calendar days / 365 | 5 | `test_R8_a_short_pays_the_dividend_through_total_returns`, `test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate` and 2 more |
| `borrow_per_session` | R8.2: 1/252 a session | 5 | `test_R8_a_short_pays_the_dividend_through_total_returns`, `test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate` and 2 more |
| `bill_same_day_rate` | R8.3: the bill charge at rf(t) | 3 | `test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate`, `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day` |
| `no_bill_charge` | R8.3: short proceeds earn T-bills | 6 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate` and 2 more |
| `g4_doubles_bill` | R8.7: G4 doubles the bill charge too | 3 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate` |
| `night_price_return` | R8.4: the night without dividends (a short gains the ex-date drop) | 20 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 7 more |
| `day_additive` | R8: a day's result as night + day | 5 | `test_R7_R9_a_key_without_a_bar_is_not_traded_and_its_gap_counts_in_the_first_night_after`, `test_R8_a_day_is_its_night_and_its_day_compounded` and 2 more |
| `no_entry_cost` | R8.8: no entry cost at the start | 6 | `test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry`, `test_R8_buys_sells_short_sales_and_covers_pay_the_same_rate_on_the_change_and_the_entry_at_the_start` and 2 more |
| `gap_not_bridged` | R1/R9: the move across a gap lost | 17 | `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star`, `test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night` and 6 more |
| `gap_without_actions` | R1/R9: the gap bridged without the corporate actions in it | 3 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R9_a_key_without_a_bar_is_not_traded_and_its_gap_counts_in_the_first_night_after` and 1 more |
| `no_stops` | R9: stopped trading ignored | 19 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R9_held_weights_match_the_card_on_every_segment` and 4 more |
| `failure_as_stop` | R9: a failure ends at its close (the engine books no loss) | 3 | `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day`, `test_R9_stopped_trading_ends_longs_and_shorts_at_the_close_a_failure_at_zero` |
| `failure_not_booked` | R9: a failure's loss never booked | 3 | `test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day`, `test_R9_stopped_trading_ends_longs_and_shorts_at_the_close_a_failure_at_zero` |
| `zero_until_latest_sleeve` | R9: zero in every sleeve until the LAST sleeve's next decision | 1 | `test_R9_stopped_trading_ends_longs_and_shorts_at_the_close_a_failure_at_zero` |
| `stop_after_three` | R9: three sessions without a bar stop a stock | 18 | `test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month`, `test_R7_R9_held_weights_match_the_card_on_every_segment` and 3 more |
| `trades_ignore_sign` | R9: a switch of sign continues the trade | 3 | `test_R9_a_switch_from_long_to_short_ends_a_trade_and_a_resize_does_not`, `test_R9_trades_are_runs_of_one_sign_on_the_classs_held_weights` |
| `twin_sleeve_before_time` | twin: spells ordered by sleeve before start decision | 13 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 1 more |
| `twin_short_first` | twin: short spells drawn before long | 19 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 2 more |
| `twin_real_key_by_index` | twin: real keys ordered by position, not name | 13 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 1 more |
| `twin_eligible_by_index` | twin: eligible keys sorted by position | 19 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 2 more |
| `twin_merging` | twin: only the spell's own decisions checked (spells may merge) | 20 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 3 more |
| `twin_no_fallback` | twin: no fallback, the spell dropped | 12 | `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly`, `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none` |
| `twin_fallback_merges` | twin: the fallback ignores the twin's other spells | 11 | `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly`, `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none` |
| `twin_start_only` | twin: eligibility from the choice set at the start only | 14 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 2 more |
| `twin_other_draw` | twin: a draw other than rng.integers(len(eligible)) | 19 | `test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds`, `test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly` and 2 more |
| `twin_drop_draws` | twin: a dropped spell still uses a draw | 6 | `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none` |
| `twin_drop_uncounted` | twin: dropped spells not counted | 6 | `test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none` |
| `terciles_q_uncapped` | neighbour 2: SP06's first stage 2 x ceil(N/3) (Win and Los overlap) | 2 | `test_neighbours_2_3_4_decisions_and_held_weights_match_the_card` |
| `equal_risk_all_sessions` | neighbour 1: volatility over every session, cash included | 3 | `test_neighbour_1_shares_are_proportional_to_one_over_each_sleeves_volatility_when_invested`, `test_neighbour_1_shares_stay_one_ninth_until_every_sleeve_has_63_held_sessions` |
| `equal_risk_proportional` | neighbour 1: shares proportional to sigma | 1 | `test_neighbour_1_shares_are_proportional_to_one_over_each_sleeves_volatility_when_invested` |
| `equal_risk_variance` | neighbour 1: shares by 1 / variance | 1 | `test_neighbour_1_shares_are_proportional_to_one_over_each_sleeves_volatility_when_invested` |
| `guard_without_ls_report` | runner: the L/S noise report not checked | 5 | `test_runner_refuses_unless_the_ls_noise_report_exists_is_official_and_says_ok` |
| `guard_without_v2` | runner: check_v2_in_force not called | 1 | `test_runner_refuses_until_gates_v2_is_in_force_even_with_the_ls_report_ok` |
| `guard_after_data` | runner: the guard checked after the data are built | 5 | `test_runner_refuses_unless_the_ls_noise_report_exists_is_official_and_says_ok` |
| `n2_mean_of_weekly_means` | N2: the 26-week base as a mean of weekly means | 1 | `test_R6_N2_pressured_sectors_the_a_b_rule_cash_weeks_ties_by_ticker_and_no_sign_condition` |
| `sp19_excess_returns` | SP19: volatility of excess returns | 1 | `test_R6_SP19_reads_total_returns_not_excess_returns` |
| `halt_before_cap_spared` | R7: 'no daily bar' before the cap; the cap spares keys without a bar | 1 | `test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one` |
| `lookahead_window` | look-ahead: the 252-session window ends one session after d | 33 | `test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights`, `test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252` and 11 more |
| `lookahead_sp19` | look-ahead: SP19 adds the next session's return | 20 | `test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights`, `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star` and 7 more |
| `lookahead_n2_volume` | look-ahead: N2's week adds the next session's volume | 8 | `test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights`, `test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card` and 5 more |
| `lookahead_sp27` | look-ahead: SP27's formation runs d-3 .. d+1 | 20 | `test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights`, `test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star` and 7 more |

## Readings decided by the lead at integration (2026-12-12, before any data run)

Against the combined build, the blind tests failed in two places. Both are readings the card leaves open, and the
tests now follow the build. No rule changed.
1. **A leg emptied by dropped twin spells.**
   - The build makes that twin decision T-bills, with both legs empty.
     - R3: a sleeve with no legs holds T-bills.
     - R5 cannot size a one-legged sleeve beta-neutral.
   - The oracle had kept the other leg; it now follows the build.
   - The fallback key keeps its spell. On the real data, with choice sets of about 197, a drop is not expected.
2. **The sale of a stopped holding.**
   - It pays its cost where the new weight (zero) starts: night[L+1], the lab's cost convention (CONVENTIONS,
     Costs).
   - The per-key check of the day after the ending allowed 1e-4 of |h|. It now allows 3e-4, which covers the
     roughly 1.25 bp of that sale and nothing else.
