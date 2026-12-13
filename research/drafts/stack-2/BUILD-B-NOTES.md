# Stack 2 (card H043): builder B's notes

PAPER research only. Written 2026-12-12 by builder B (branch `stack-2-s2b`, from 72c2472). The card
(`research/hypotheses/H043-long-short-stock-stack.md`) is the spec and the build contract (`BUILD-CONTRACT.md`) fixes
the shapes. This page lists what I built, every place where I had to read the card, and what the lead should know when
merging with builder A's branch.

Nothing was run on real prices. No return, cost, twin or gate of H043 exists. All tests use made-up data and a stub
stack (`tests/_ls_support.py`). No `.env` was read, no network was used, and builder A's branch was not read.

## What I built

| File | What it is |
|---|---|
| `qlab/stocks/ls_engine.py` | `run_ls(night_w, day_w, data, costs, start, end) -> LSResult`, `LSCosts`, `LSComponents`, `market()` |
| `qlab/stocks/ls_twins.py` | `spells`, `plan`, `twin_decisions`, `twin_decisions_many`, `Spell`, `TwinDecisions`, `TwinBatch` |
| `qlab/research/ls_runner.py` | `run_prelock(hyp_id, rerun=False)` for `engine: stocks_ls`; G0 (`look_ahead`), `twin_test`, the report |
| `qlab/research/ls_noise.py` | the long-short stack noise test; `run(n=200, out_dir=None, record=True, verbose=True, workers=1)` |
| `qlab/research/runner.py` | the allowed dispatch: `run_prelock` sends `engine: stocks_ls` to `ls_runner` (3 lines) |
| `qlab/cli.py` | the allowed command: `qlab noise-test --ls-stacks [--n 200]` |
| `tests/test_stack2_engine.py`, `test_stack2_twins.py`, `test_stack2_runner.py`, `test_stack2_noise.py`, `_ls_support.py` | my tests and their made-up data and stub |

## Readings of the card (each is in the code's docstrings too)

### The engine (R7 to R9)

1. **A stopped stock's ending is charged.** R8 charges "every change in held weight at an opening auction". The ending
   of R9 happens at a close, not an open. I charge it as a sale or cover at that close, at that close's rate (the same
   table), as the stock engine does (conventions 4 and 5). It is rare and tiny.
2. **A failure is booked in the last day segment.** On top of H x day[L], the day segment of L books -H x (1 + day[L]).
   So a long loses its whole value from the open of L, and a short gains it (conventions item E3).
3. **The engine finds stops itself** from `has_bar` (5 sessions without a bar, all inside the data) and refuses
   weights that do not end a holding carried into a stop (ValueError). A stop in the last 5 sessions of the data is not
   seen, as in the stock engine. The weights are builder A's job; the engine only checks the timing.
4. **What run_ls refuses** (ValueError): weights held over night[start]; a weight that changes over a night other than
   a stop's ending; a weight that changes at an open where the key has no daily bar; a stop not ended; wrong shapes;
   NaN.
5. **The first night of the window has no return** (CONVENTIONS, "The first session"); nothing may be held over it.
6. **Bridged nights** (a night after sessions without a bar) start from the official close `C` of the last day with a
   bar. The stock engine uses its close fill, which falls back to the last trade when `C` is missing; LSData has no
   intraday bars.
7. **Float dust.** A weight of magnitude 1e-12 or less counts as no position for the trade count and the trade table.
   The money arithmetic uses the weights exactly as given.
8. **The trade table** (statistics only; the gates read the daily series and the count). `gross` is per unit held, in
   excess of cash: a long compounds (1 + r - rf), a short (1 - r) with no cash credit, and a failed stock's last day is
   -100%. `ret` is gross minus one entry and one exit (charged even at the end of the window, as every trade table of
   the lab) and, for a short, the borrow fee over its nights.
9. **Exposures** are means over the session's two segments (night and day), as the other engines.
10. **Costs** call `StockCostModel`'s own formula (conventions 1.4, `rest_like_close`) on the cut table. `LSCosts`
    keeps the table, the borrow fee (0.01) and `bill_charge` (1.0: the share of the bill rate charged on the value sold
    short). `scaled(k)` multiplies trading and borrow by k and never the bill charge.

### The twins

11. **The window.** "The spells cover every decision whose position is held in the window" is read as: decisions with
    `trade <= end` and `until > start` (session indices; the runner passes S* and 2021-12-31). In a twin, every
    decision outside the window keeps its sessions and choice set, with empty legs and `cash = True`.
12. **"Start decision" in the draw order** is the `decide` session of the spell's first decision. Ties go by sleeve
    (R6's order), side (long first) and the real key's name, compared as Python strings.
13. **"Already held by the twin's same sleeve"** means by spells drawn earlier, the only ones that exist when a spell is
    drawn. Because spells are drawn by start, this is "a spell of the same sleeve with that key ends at i0-1 or later".
14. **The fallback keeps the no-merge rule.** Only the choice-set requirement falls back to the start decision.
15. **A leg emptied by drops.** If drops empty a whole leg at a decision whose real leg was not empty, the twin holds
    T-bills there (both legs empty, `cash = True`), because R5 cannot size a one-legged sleeve. Counted in
    `cash_from_drops`. It needs about 40 drops at one decision, so it should never happen on the real data.
16. **Exact draws.** For the PCG64 family the generator reads numpy's own 32-bit stream (as `rng.integers` does,
    Lemire's method included) and leaves each generator exactly where the card's literal loop would. A test checks the
    keys, the counts and the generator's state against that loop, written out from the card's words. Any other bit
    generator runs the literal loop.

### The runner

17. **G0 checks both the card's and the contract's versions.** The card checks each sleeve's target weights in force
    from the next open and their netted sum; the contract checks the held weights up to the point. At each point d I
    require, under all three corruptions:
    - every decision made at or before d (session, trade, until, choice set, legs, cash) and every beta at a decision
      session at or before d unchanged;
    - each sleeve's R5 targets in force at d+1, and their netted sum at equal shares, unchanged;
    - the held weights up to and including day[d] unchanged, **except** for a key without a bar on d: from the night
      after its last bar. That exception is the stopped-trading rule itself, which looks 5 sessions ahead by design.
      Blanking the future makes a halted stock look stopped, and its holding then ends at its last close. Without the
      exception an honest stack fails G0 (a test shows it).

    If the lead reads the card strictly, the third check can be dropped; the first two are exactly the card's.
    One coupling is not excepted: R7's cap (step 2) links keys when the book's gross exceeds 1, so a "stop" revealed by
    the corruption could in principle move another key's held weight through the cap. The card expects the netted gross
    well under 1, so the cap should not bind; a failure would name the key and the date.
18. **G0's points and corruptions.**
    - Points: every `decide` session whose position is held in the window, 12 random sessions of the window
      (`default_rng(5)`), and the last session.
    - Corruptions (CONVENTIONS-STOCKS 3, on daily fields):
      - scramble: prices and volumes times U(0.5, 1.5); returns times -U(0.5, 1.5); split 1 <-> 2; dividend and spin
        0 <-> 0.5; `has_bar` unchanged;
      - blank: NaN, volumes 0, `has_bar` false;
      - thin: a random half of the later sessions blanked for every key and fund together, the rest scrambled.
    - Every field is corrupted, any extra array field included, except `sessions`, `keys`, `U`, `rank`, `sector` and
      `month_ranks`. Integer arrays are left alone.
    - G0 stops after 10 failures.
    - **Limit:** a peek inside the held weights' execution (for example reading tomorrow's bar) shows only at a point
      that is a trade session. The card's points are decision closes; only the 12 random points can land on trade days.
      A test shows the check catches such a peek at a trade-session point.
19. **G0 creates about 990 new data objects.** `decisions()`, `betas()` and `held_weights()` must recompute for each.
    A cache keyed by `id(data)` without an identity check could return stale results after an id is reused.
20. **G3.** p = (1 + the twins whose mean daily net excess return is at or above the stack's) / (n + 1), with n and the
    seed read from the card's `params.twins` (200, [43, 0]; twin j draws with `default_rng([43, 0, j])`).
21. **Each sleeve alone** is the stack with `sleeves_used: [that sleeve]`: full capital, the baseline's own decisions
    for that sleeve, held from the baseline's S*. It is reported, never a trial, never deciding. A sleeve that cannot run
    alone is reported with its error.
22. **What the runner refuses before anything is recorded:**
    - a card that is not v2;
    - a card of another kind: engine, strategy, null, universe, replication universe, benchmarks, scored_pre_lockbox,
      t_hurdle or params.twins;
    - the guard: `runner.check_v2_in_force()`, and `noise_test_ls_stacks_v2.json` existing with official true and ok
      true;
    - uncommitted code, data files or card, and a ledger that is not the lab's.

    After the ledger is opened it also refuses, before any trial:
    - data that do not run from 2016-01-04 to 2021-12-31;
    - a stack whose S* is not the card's first scored session.
23. **Data files that must be committed:** the corrections, top200, components, gaps and spreads tables. No SEC file,
    by criterion (f).
24. **The fingerprint** is `league4.data_fingerprint` (stock files, top200, corrections, the cut spread snapshot)
    joined with `store.dataset_fingerprint` of the fifteen funds and ^IRX.
25. **Trials:**
    - the baseline is recorded once its G0, twins and double-cost numbers exist, as the stock runner does;
    - each neighbour is recorded once its numbers exist;
    - neighbours run from the baseline's S* on the same data.

### The noise test

26. **G8 is shown, never counted**, as in H042's stack noise test. The card names five gates; showing G8 changes
    nothing.
27. **Its parts.**
    - Chance stack c is `twin_decisions(real decisions, data, default_rng([43, 1, c]))` on the real stack's window.
    - Its twins are drawn from its own spells with `default_rng([43, 2, c, j])`.
    - `official` is true only for 200 chance stacks with 200 twins each, as `params.stack_noise_test` says (checked
      against the committed card).
28. **`workers`** (default 1) scores chance stacks in parallel processes. A test shows one or two processes give the
    same rows. It needs the stack object to pickle.

### A3 (the lead's addition, from the shadow bot's spec)

29. `LSResult.components` returns `LSComponents`: numpy arrays over the result's sessions.
    - `night_gross`, `day_gross` (each segment's portfolio return before costs, the night's in excess of cash);
    - `rf_night` (the cash rate credited over the night);
    - `trading_cost_night` (stopped stocks' endings at the close before), `trading_cost_day` (the opening auction),
      and `trading_cost`;
    - `borrow_fee`, `bill_charge`;
    - `long_exposure`, `short_exposure`, `gross_exposure`.

    They add up exactly:
    (1 + night_gross - trading_cost_night - borrow_fee - bill_charge) x (1 + day_gross - trading_cost_day) - 1 is the
    daily net excess return (a test checks it, slices included). The book's own night return, cash included, is the
    night's net plus `rf_night`. The daily net excess return is unchanged.

## For the lead when merging

- **Pre-existing failing test on the branch base (72c2472):**
  `tests/test_h042_review.py::test_no_other_card_or_listed_bot_trades_the_six_added_funds` fails because the committed
  H043 card names USO and UUP (N1's regressors, data only, never traded). It is not my test, so I did not touch it.
  The long-short engine never trades a fund, so the 10 bp fund cost does not apply. The test needs the lead's change,
  for example reading only traded symbols, or exempting H043.
- **Recommended one-line edits outside my allowance** (not made):
  1. `runner.run_lockbox` refuses `engine: "stocks"` only. On a `stocks_ls` card that has passed, it would record the
     lockbox access before computing and then fail in the fund path, burning the one look. Refuse `stocks_ls` there
     too, as for stock cards, until a long-short lockbox path exists. `refresh_derived` likewise.
  2. `runner.render_markdown` sends only `engine: "stocks"` reports to their own page. `runner.run_fdr` (G10) re-renders
     the H043 page with the fund page. It does not fail: the report carries every key the fund page reads. Send
     `stocks_ls` to `ls_runner.render_markdown` for the long-short page.
- **What I need from builder A's API**, beyond the contract's names:
  - `held_weights(data, decisions, start=S*)` must accept twin decisions in which a leg key has no beta at a later
    decision of its spell (the card's "latest earlier beta"), and cash decisions with empty legs;
  - it must accept a decisions dict holding one sleeve, for `LSStockStack(**params, sleeves_used=[s])`;
  - `betas(data)` returns betas keyed by `decide` session indices;
  - `params` and `name` attributes; the stack object should pickle (for `workers > 1`).
- **LSData fields the engine reads:** sessions, keys, O, C, night, day, split, dividend, spin_value, has_bar, U, rf,
  and `funds["SPY"]["adj_close"]` (G8). G0 corrupts every field but the known ones.
- **CONVENTIONS-STOCKS.md**, the allowed dated section stating R7 to R9: not written by me, so that only one builder
  writes it.

## Speed (made-up data of real size: 1,510 sessions x 400 keys, a 1,239-session window, 24,766 spells)

Measured on this Mac while the full test suite ran beside it:
- `run_ls`: about 8 to 10 ms a run. The market and cost rates are built once per data object (0.01 to 0.02 s here;
  more with many gaps).
- Twins: about 16 to 24 ms each, drawn 200 at a time (draws 2.4 to 3.8 s, decisions built about 0.9 s); one chance
  stack drawn alone about 0.6 s; the plan 0.03 to 0.06 s.
- Noise test, projected in one process: about 26 s a chance stack, 1.4 hours for 200, if builder A's `held_weights`
  takes 0.10 s; about 16 s and 0.9 hours at 0.05 s. `workers=4` would divide that by about four, memory permitting.
- G0 in the counted run: about 330 points x 3 corruptions, each a full `decisions` + `betas` + `held_weights` on the
  data. Its time is set by builder A's code.

## Planted bugs (each put in, the tests run, then removed)

27 bugs, one at a time; every one made a test fail. The file was restored after each, and the restore was checked.

| Bug | Caught by |
|---|---|
| shorts earn T-bill interest (no bill charge) | `test_a_short_earns_no_interest_and_pays_the_borrow_fee` |
| G4 doubles the bill charge too | `test_g4_doubles_trading_and_borrow_but_never_the_bill_charge` |
| a failed short loses instead of gaining | `test_a_shorted_stock_that_fails_is_covered_at_zero_and_gains_its_whole_value` |
| no bridged night after a halt | `test_a_halt_carries_the_weight_and_bridges_the_night_after_it` |
| borrow fee by session, not calendar day | `test_a_short_earns_no_interest_and_pays_the_borrow_fee` |
| no entry cost at the first open | `test_a_long_by_hand` |
| trades counted without their sign | `test_trades_are_runs_of_one_sign` |
| a trade without a daily bar is not refused | `test_a_halt_carries_the_weight_and_bridges_the_night_after_it` |
| the engine marks the caller's `has_bar` read-only (a real bug, found and fixed during the build) | `test_the_engine_never_changes_the_data` |
| A3: the night's trading cost left out of the parts | `test_the_per_session_components_add_up_to_the_daily_net_return` |
| price-only nights (dividends and splits ignored) | `test_a_dividend_is_paid_by_the_short_through_the_total_return_night` |
| twins: short drawn before long | `test_the_twins_are_the_cards_loop_exactly` |
| twins: spells may touch (no-merge only at i0) | `test_the_twins_are_the_cards_loop_exactly` |
| twins: the fallback drops the no-merge rule | `test_the_twins_are_the_cards_loop_exactly` |
| twins: eligible keys by index, not by name | `test_the_twins_are_the_cards_loop_exactly` |
| twins: the high half of each 64-bit output read first | `test_integers_is_read_as_numpy_reads_it` |
| runner: the guard forgets the long-short noise report | `test_the_guard_refuses_before_anything_is_recorded[ls missing]` |
| runner: a v1 card is accepted | `test_a_card_not_judged_by_gates_v2_or_of_another_kind_is_refused` |
| G0: rf never corrupted | `test_g0_catches_a_stack_that_reads_the_next_close_or_the_next_bill_rate[rf]` |
| G0: fund series never corrupted | `test_corrupt_spoils_every_later_value_but_the_known_ones` |
| G0: no stopped-trading exception | `test_g0_leaves_out_what_the_stopped_trading_rule_itself_reads_ahead` |
| G0: held weights not compared | `test_g0_catches_held_weights_that_read_the_next_days_bar` |
| runner: twins ignore the card's seed | `test_the_twins_use_the_cards_seeds` |
| the dispatch removed from `qlab research run` | `test_qlab_research_run_sends_only_long_short_cards_here` |
| noise test: every n written as the official result | `test_a_trial_setting_writes_elsewhere_and_never_to_the_ledger` |
| noise test: chance stacks drawn with the twins' seed | `test_the_cards_setting_in_miniature` |
| noise test: G2 judged with v1's t-hurdle | `test_the_cards_setting_in_miniature` |
