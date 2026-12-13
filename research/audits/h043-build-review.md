# H043 (Stack 2): independent build review before the one counted run

**PAPER research only.** Reviewed: branch `stack-2-review` at c75df13 (worktree `/Users/ishanv/coinflip-lab-s2rev`), that
is main 953c224 (the card with Amendment 1) plus builder A (f7b347f, 2c88aa5, 80415b1), builder B (845986e, 18265bb,
4685648), the blind tests (d8c92b1, c75df13) and the lead's integration (2ab310a, b389d9c). Read against the card
`research/hypotheses/H043-long-short-stock-stack.md` (R1 to R10, the twin and noise-test section, the four neighbours,
the Tombstone, the Choices and Amendment 1), `research/drafts/stack-2/BUILD-CONTRACT.md`, `research/CONVENTIONS-STOCKS.md`
(with its new H043 section), `research/CONVENTIONS.md` and `research/drafts/stack-1/RULES-V2.md`. Written 2026-12-12
(Saturday evening, Pacific) by an independent reviewer session. No build code was changed. No `.env` was read and
nothing used the network.

**What was run**
- The eight H043 test files (builders', blind and this review's): 280 passed, 4 xfailed (this review's), none failed,
  in 140 s.
- Sixteen test files that reach what the build touched (gates v2, the H042 files, pipeline, slate 4, Stack 1, stock
  runner and noise test, stock gates, promoted-bot fingerprints, options-bot runner, memory, note, tick): 773 passed,
  none failed, in 117 s. The full suite (about 3,750 tests) was not run.
- `tests/test_h043_review.py` (this review): 10 pass, 4 xfail (strict). Each xfail was also run with `--runxfail` to
  confirm it fails on the assertion it names, not on another error.
- Made-up data only (builder A's generator, `tests/test_stack2_build.make_data`, with the real `LSStockStack`): G0
  through the runner's own `look_ahead`; the counted runner end to end in a sandbox (temporary ledger and `research/`);
  the noise test end to end (two chance stacks, a trial setting); one noise-test chance stack timed on made-up data of
  real size (1,511 sessions x 400 keys).
- Real data, positions, choice sets, data checks and timing only, through 2021-12-31: listed with their results under
  "Real-data facts". The scratch scripts are not committed.
- Not run: no engine run of any kind on real prices, so no return, cost, Sharpe, t, twin p or gate of H043, a sleeve,
  a neighbour, a twin or a chance stack. No `qlab research run`, no `qlab noise-test`, nothing written to `var/` or
  `research/reports/` (the tests write only in pytest's temporary folders).

## Verdict

**One BLOCKER: G0 cannot pass on an honest stack.** The runner's own corruption sets `split` to NaN when it blanks or
thins the future, and the stack refuses any data with a non-finite split. Every blank and thin corruption therefore
"fails", G0 fails, and by the Tombstone the card would be REJECTED on a test artefact, spending its one run. The fix is
small. Fix it, then run the noise test, then the counted run.

**Everything else matches the card.** R1 to R10, the nine sleeves, R5, R7's four steps in order, R8's costs, R9, the
four neighbours, the twin generator (draw order, eligibility, fallback, drops, seeds) and the noise test match the card
line by line. No read past a decision's close was found. On real positions the card's check dates come out exactly
(D* 2017-01-31, S* 2017-02-01, 1,239 sessions, 59 monthly decisions, N2's weeks 2017-01-27 to 2021-12-23), XLF's
correction changes no decision, and the real held weights pass every timing check the engine makes. The noise test
judges G1 to G5 exactly as the counted run will, on the same window with the same 200 twins.

**One reading to settle in writing before the run** (SHOULD FIX 1): neighbour 1 falls back to equal shares in six
mid-window months, by a reading the card leaves open.

## BLOCKER

### 1. G0 fails on an honest stack: the corrupted `split` is NaN, and the stack refuses it

- **Where.**
  - `qlab/research/ls_runner.py:347-350`: in the "blank" mode `_spoil` sets every float field to NaN, `split`
    included. Only `V` and `volume` go to 0.
  - `qlab/research/ls_runner.py:356-357`: the "thin" mode does the same on the half of the later sessions it blanks.
  - `qlab/stocks/ls_data.py:132-136`: `LSData.validate()` raises `ValueError` when any split is not finite (only a
    trailing blank session is excused).
  - `qlab/strategies/stack2.py:157`: `_Derived` calls `validate()` before it derives anything, so `decisions()`,
    `betas()` and `targets()` all raise on such data.
  - `qlab/research/ls_runner.py:486-488`: `look_ahead` catches the error and records it as a failure. After 10
    failures (`:86`) it stops with `ok` false.
  - `qlab/research/gates.py:51`: G0 passes only when `ev["leak"]["ok"]` is true.
- **The card's lines.**
  - "When each input is known": at each point "every value dated after it is corrupted, three ways as in
    CONVENTIONS-STOCKS section 3: random factors; blanking to missing with volumes set to 0; thinning half of the
    values ... Each sleeve's target weights in force from the next open, and their netted sum, must be unchanged."
  - Prediction: G0 is one of the kept gates.
  - Tombstone: "If it fails any gate: It is REJECTED and written up, and Stack 2 stops."
- **The wrong output.**
  - In the counted run the first G0 point is N2's decision of 2017-01-27.
  - Blank: every split after that close becomes NaN. `stack.decisions(spoiled)` raises "LSData.split must be finite
    and positive", and `look_ahead` records "blank after the close of 2017-01-27: the stack failed with ValueError".
    Thin does the same. Scramble passes.
  - So each point adds two failures, and G0 stops after its fifth point with `ok` false. The verdict is REJECTED
    with G0 among the failed gates, whatever the stack earned.
  - Seen through `run_prelock` on made-up data with the real stack: G0 tested 5 points and failed.
- **Why no test caught it.**
  - Builder B's runner and G0 tests use a stub stack (`tests/_ls_support.py`), which never calls `validate()`.
  - Builder A's scramble test and the blind G0 test corrupt the data themselves and never set `split` to NaN.
  - The blind guard tests stop every path past the guard. So no test ran `ls_runner.look_ahead`, or `run_prelock`
    past its guard, with the real class before this review.
- **Nothing else is wrong with G0.**
  - With the corrupted split kept finite, G0 passes on the real class in all three modes at 9 points: seven
    week-ends, the month-end 2017-10-31 and the last session (and, in a scratch run, at 11 points that include
    other month-ends).
  - It still catches a sleeve made to read the session after its decision (SP19). So the fix can be narrow.
- **Tests.**
  - `test_g0_blank_and_thin_corruptions_run_on_the_real_stack` and
    `test_the_counted_runs_g0_passes_on_the_honest_real_stack` (both xfail strict).
  - Passing companions: `test_g0_scramble_alone_runs_on_the_real_stack`,
    `test_g0_on_the_real_stack_passes_once_the_corrupted_split_stays_finite`,
    `test_g0_on_the_real_stack_still_catches_a_sleeve_that_reads_the_next_session`.
- **Ways to fix (the lead's choice; not made here).**
  - (a) In `_spoil`, blank and thin `split` to 1.0, and `dividend` and `spin_value` to 0.0 ("no event"), instead of
    NaN. `validate()` then keeps guarding the real data.
  - (b) Or let `validate()` accept a non-finite split on a session without a daily bar. `_Derived` already reads a
    NaN split as 1.0 (`stack2.py:202`).
  - Either way every counted number other than G0 is unchanged. The noise test does not run G0, so its result does
    not depend on the fix. Fix first anyway: the noise test refuses saved stacks of another code commit.
  - After the fix both xfail tests report XPASS, which fails the suite. Remove their marks with the fix.

## SHOULD FIX

### 1. Neighbour 1 falls back to equal shares mid-window: settle the reading in writing before the run

- **Where.**
  - `qlab/strategies/stack2.py:1103-1118` (`_risk_shares`): at each month-end, shares exist only if every sleeve has
    at least 63 held sessions among the 252 ending there.
  - `:1129-1140` (`_equal_risk`): a decision whose month-end has no shares gives every sleeve 1/9.
- **The card's line.** Neighbour 1: "At least 63 such sessions are needed. ... Until every sleeve has an estimate, the
  shares are 1/9." The card does not say what happens when a sleeve that had an estimate later loses it.
- **What the data do (positions only).**
  - N2 holds stocks in 70 of its 257 weeks.
  - Counting its held sessions among the 252 before each month-end, it is under 63 at 17 of the window's 59
    month-ends.
  - Eleven are 2017-02 to 2017-12, where the card's own start-up rule gives 1/9.
  - The other six come later: 2019-07-31, 2019-11-29 to 2020-02-28 (four month-ends) and 2021-04-30. In those months
    neighbour 1 runs at equal capital for all nine sleeves, by the build's reading.
- **Why it matters.**
  - G7 needs all four neighbours positive, with their median at least half the baseline.
  - The reading is not in BUILD-A-NOTES (reading 14 lists four others). The blind tests make it moot on purpose
    (H043_TEST_NOTES, ambiguity 10). It is stated only in the class's docstrings.
  - The build's reading is reasonable and may be what the card means. Two others fit the text as well: each sleeve
    keeps its last estimate; or only the sleeve without an estimate takes 1/9 and the others share the rest by inverse
    volatility.
- **Fix.** The lead confirms one reading in writing before the counted run, as for the two readings decided at
  integration (the end of `tests/H043_TEST_NOTES.md`). No code change if the build's reading stands.
- **No test:** it is a reading, not a defect. The count above comes from real positions.

## NOTE

1. **The twins keep each sleeve's pattern, not the netted book's.**
   - The card's "Why this twin": "A twin keeps the timing, the holding lengths, the breadth, the sizing and the
     costs." After netting, exposure and turnover depend on which stocks the sleeves share, so a twin's book differs.
   - Real positions, S* to 2021-12-31, day segments: the stack holds 0.218 long and 0.202 short on average and trades
     9.2 times capital a year (one way). Twenty twins hold 0.200 long (0.197 to 0.205) and 0.201 short (0.197 to
     0.205), and trade 7.9 (7.79 to 7.95).
   - The short side, which pays the borrow fee and the bill charge, is the same. The stack trades about 17% more.
     So the lean, if any, is against the stack and small. At the card's own figure of about 1 bp a side, 1.3 more
     times capital traded a year is about 0.01% to 0.02% a year (ARITHMETIC, T0; no spread was read). The card's power
     arithmetic puts the twins' 95th percentile 2 to 4 points a year above their middle.
   - Nothing to change. Worth one line in the result's write-up.
2. **What G0 reaches, and what was read instead.**
   - Thin blanks half of the later sessions for every key and fund together (`ls_runner.py:368`), not half of the
     values. The other half is scrambled, so a peek at any later session is still caught. A fair reading.
   - G0 runs on the baseline only and compares decisions, betas and targets, never held weights (the lead's ruling,
     BUILD-B-NOTES 17). This design is sound: every series the signals read is corrupted, and U, rank, sector and
     `month_ranks` are known in advance by the card.
   - What G0 cannot see was read line by line, and nothing reads past a decision's close:
     - R7's steps (`stack2.py:1242-1252`) read only the trade session's own open and bar (Rule 201's test (B), "no
       daily bar") and the session before's low and the close before it (test (A)).
     - R9 (`:1218-1223`) reads up to five sessions ahead, by the conventions' design, as the long-only engine does.
     - Neighbour 1's shares (`:1077-1119`) read paper returns up to the month-end's close.
   - On real data G0 will test 302 points (906 corruptions). One recomputation of decisions, betas and targets takes
     about 0.6 s, so G0 takes about 10 minutes.
3. **The guard does not tie the noise report to the run, and the noise test's resume breaks on a data refresh.**
   - `ls_runner.py:171-185` accepts any `noise_test_ls_stacks_v2.json` that says official and ok. It does not compare
     the report's code commit or data fingerprint with the run's. `check_v2_in_force` is as loose for the other three
     reports, so this follows the lab's precedent.
   - The data fingerprint (`ls_runner.py:207-212`) hashes whole files. The live tick rewrites every cached fund file
     at PRE_OPEN and POST_CLOSE (`qlab/live/tick.py:197-198`, `:529`, `:755`). SPY, XLF and ^IRX were last written
     2026-12-11 at 14:26. So the fingerprint changes every trading day, though nothing before 2022 changes.
   - Two consequences:
     - (a) A noise run stopped and resumed across a refresh refuses its saved stacks and must start again
       (`ls_noise.py:226-230`). Run it in one sitting (about an hour), best on a weekend.
     - (b) A guard that compared fingerprints would always refuse. A tie, if wanted, must hash the data up to
       2021-12-31 (the LSData arrays), not the files.
4. **`workers` > 1 cannot start, and a chance stack is a little slower than the contract's figure.**
   - `ls_noise.build_context` (`:181-194`) derives the stack's cache on the data before the Context is sent to worker
     processes. The cache holds a weakref (`stack2.py:158`, `:324`), so pickling fails with "cannot pickle
     'weakref.ReferenceType' object" (`ls_noise.py:248`).
   - Builder B's two-process test used the stub. The CLI never passes `workers`, so `qlab noise-test --ls-stacks`
     runs in one process and is not affected.
   - Speed on made-up data of real size (1,511 x 400), at a load average of 4 to 7: one chance stack with its 200
     twins took 15.5 to 16.1 s, against the contract's "about 12 s". That is about 55 minutes for 200, inside the
     2-hour budget. A twin's `held_weights` took 0.020 s (contract 0.1 s), `run_ls` 0.007 s (contract 0.05 s).
   - Test: `test_the_noise_tests_context_pickles_for_worker_processes` (xfail strict).
5. **Two refusals check `engine: stocks` but not `stocks_ls`.**
   - `runner.py:446-454` (`refresh_derived`) goes on, for a long-short card, to build a fund strategy and panel.
     `LSStockStack.weights` then raises `NotImplementedError` before anything is written. Builder B's note asked for a
     refusal; the integration added one to `run_lockbox` only.
   - `promote.py:150` (`_refuse_stock_card`) lets a `stocks_ls` card through to `promote()`. That needs
     PASSED_LOCKBOX, which the lockbox refusal (`runner.py:389-391`) keeps out of reach.
   - Neither can change a result.
   - Test: `test_refresh_derived_refuses_a_long_short_card_before_it_builds_anything` (xfail strict).
6. **An integration edit to another builder's test.**
   - Commit 2ab310a changed `tests/test_h042_review.py:178-181`. Every stock-engine card (`stocks` and `stocks_ls`) is
     now exempt from H042's six-funds test, which is wider than H043.
   - Sound: a stock-engine card holds stock keys only and is charged by the stock cost model, so the fund engine's
     10 bp cannot reach it.
   - The contract says builders never edit another's test. This was the lead's edit, recorded here.

## Checked and found as the card says

**R1, data and notation**
- LSData takes the stock panel's daily fields from `build_stock_panel`, read-only (`ls_data.py:458-492`). `has_bar` is
  the panel's `has_daily()` (O > 0): no-volume and outage days have no bar (conventions 1.5 and 1.6).
- TR and r (`stack2.py:216-231`): a session with a bar moves by (1 + night)(1 + day). A gap is bridged from the last
  close, put on the new share basis (`_previous_base`, `:295-317`), as the engine does (`ls_engine.py:295-308`). r
  needs bars on s-1 and s.
- rf is the panel's ^IRX close / 100, forward-filled only and floored at 0 (`panel.py:1119-1124`). rfn(s) =
  rf(s-1) c(s) / 360 in both the stack and the engine (`stack2.py:192-195`, `ls_engine.py:264-269`).
- Funds: `adj_close` and `volume` reindexed to the stock sessions, never filled (`ls_data.py:465-468`). XR uses RF as
  H042's R1 defines it (`stack2.py:265-267`).
- B001 and Amendment 1 (`ls_data.py:307-397`): 20 sessions each side, medians of stored / raw, |ln| at most ln 1.15,
  the step-3 division, a stop on failure, all before the panel is built. XLF's dated correction (`:216-241`) divides
  its volume before 2016-09-19 by 1.231.
- Sector on d (`stack2.py:419`, `:445`, `:960`). W(d): first bar on or before d-252 and 168 of 252 (`:343`, `:390`).
  M(m): two thirds of the calendar month, rounded up (`:441`, `:472`).

**R2, universe and window.** U is read on the trade session (`stack2.py:945`). D* is the latest first live decision
and S* the next session (`:780-795`); live means a choice set of at least 50. Nothing is held before S*, and S* buys
every position in force, N2's of 2017-01-27 included (`:1196-1204`, `:1268-1269`). The engine refuses any weight over
night[S*] (`ls_engine.py:564-567`). Neighbours run on the baseline's window (`ls_runner.py:617-619`).

**R3, timing.** Decisions at month-ends and week-ends of the XNYS calendar; trade = decide + 1; until = the next trade
(`stack2.py:924-939`). Weeks run Monday to Sunday (`:276-280`). Held weights change only at opens, and a night carries
the day before, except R9's ending (`:1261-1267`; checked by the engine, `ls_engine.py:568-589`).

**R4, choice sets and legs.** The choice set is U on the trade session, the rule's inputs and a beta (`stack2.py:944-985`).
One order: score descending, then key name (`:609-613`). Long the first ceil(N/5), short the last ceil(N/5) (`:616-618`).
N under 50 means T-bills (`:951`, `:963`, `:987`). The negated sleeves: SP11 `:427`, SP12 `:465`, SP19 `:474`, N3
`:600`.

**R5, betas and sizing.** beta = max(0.1, 0.6 x OLS + 0.4) of excess returns on SPY's, with an intercept, over W(d)
(`stack2.py:329-361`). g_L = beta_S / (beta_L + beta_S) and g_S = beta_L / (beta_L + beta_S) (`:1043-1057`). A twin key
without a beta at a later decision uses its latest earlier one (`:907-916`).

**R6, the nine sleeves.**
- SP06 (`stack2.py:393-409`, `:621-631`, `:953-956`): PRET = TR(d-21) / TR(d-252) - 1; formation d-251 to d-21
  (231 sessions), n at least 154; ID = sign(PRET)(n- - n+)/n; q = min(2 ceil(N/5), floor(N/2)); Win the first q and
  Los the last q of one order; then the lowest ID in each, ties to the earlier key.
- SP11 (`:412-428`): the sector on d; total returns from ME(m-1) to d against the sector fund's.
- SP12 (`:431-466`): OLS on x_SPY and x_j over W(d); the residuals of M(m) summed (two thirds needed) and scaled by the
  window's residual sd (n-1) times sqrt(n_M).
- SP19 (`:469-474`): the sd (n-1) of total returns, not excess, over M(m).
- SP27 (`:477-498`): V° on d's share basis through later splits; formation d-4 to d, reference d-249 to d-5; first bar
  on or before d-249; bars on 4 of 5 and 164 of 245.
- SE05 (`:501-528`): ex-dates in m-2, m-5, m-8 or m-11; D_pred the latest; D12 over m-11 to m; amounts on d's share
  basis; the raw close; first bar on or before FS(m-11) and a bar at d; a non-payer scores 0.
- N1 (`:531-560`): a joint OLS on the six funds' excess returns over W(d), all seven series finite; the score over
  IEF, HYG, GLD, USO and UUP of b times XR(ME(m-1), d).
- N2 (`:563-586`, `:634-651`, `:957-968`): calendar weeks; VS = the session mean of week w over that of weeks w-26 to
  w-1 (XLF corrected); RR against SPY from WE(w-1); pressured at 1.25; sectors ordered by -RR, then ticker; a and b the
  fewest sectors holding 10 choice-set keys; a + b at most p, else T-bills; no sign condition; the choice set U on
  NX(w), a sector on d and a beta.
- N3 (`:589-601`): rank(m-2), or 201, minus rank(m+1), from `top200.csv` only. Its keys are the panel's spell keys.

**R7, the stack.** Shares 1/9 (`stack2.py:1069-1072`); the signed netted target (`:1241`); the band against the held
weight, at 0.0002 inclusive (`:1242`); the cap, H = T where |H| > |T| when the gross exceeds 1 (`:1243-1244`); Rule
201, H = min(H-, 0) when H is below it (`:1245-1249`); no bar keeps H- (`:1250-1252`). In that order. A blocked change
is retried at each open, never queued (`:1256-1260`).

**R8, costs.**
- Trading uses `StockCostModel`'s own formula with `rest_like_close`, on the table cut to 2021 by
  `stock_runner.pre_lockbox_spreads` and kept beside the report as `half_spread_bps_stocks.to2021.json`
  (`ls_engine.py:135-167`, `ls_runner.py:215-217`). The nearest year, the earlier on a tie; half a cent over the open
  without a value. It is charged on |H - H-| at each open (`ls_engine.py:584-612`). The entry at S* pays; no exit at
  the end.
- The borrow fee is 0.01 x c(t)/360 and the bill charge rf(t-1) x c(t)/360, each on the value sold short, at night
  only (`:594-602`). Net, a short earns H x night with no cash credit, and the longs' idle cash earns T-bills.
- Shorts pay dividends and spin-offs through the panel's total-return night (`:253-262`).
- G4: `scaled(2)` doubles trading (open and close rates) and the borrow fee, never the bill charge (`:122-126`,
  `:600`, `:609-611`).
- Rule 201's tests (A) and (B) are on the panel's share basis; (A) needs a bar on t-1 (`stack2.py:1143-1157`).
- A stopped holding's sale is charged at that close's rate in night[L+1] (the reading decided at integration). A
  failure's sale at zero is charged the same way, as in the long-only engine (`engine.py:400-407`).

**R9, stops and trades.** Stops come from `has_bar`: 5 sessions, inside the data, the same rule in the stack
(`stack2.py:1159-1173`) and the engine (`ls_engine.py:311-321`). A held key (netted weight not zero) ends at its last
close and stays at zero in every sleeve until each sleeve's next decision, decided at or after that close
(`stack2.py:1218-1238`). A failure (a close under half the close 20 sessions before, on the same basis) books -H on its
last day (`ls_engine.py:604-606`, `:324-339`), so a short gains its whole value. Trades are same-sign runs
(`:653-660`); `n_trades` equals the trade table's count (tested).

**R10.** One LSData carries the stock fields, the 15 fund series and rf, and G0 corrupts all of them.

**The four neighbours** (each changes one thing; all run from the baseline's S*).
- Equal risk (`stack2.py:1077-1140`): at each month-end, 1/sigma shares, sigma the sample sd (n-1) of the sleeve's own
  paper return times sqrt(252), over the sessions among the last 252 on which it held positions (63 needed). The paper
  return is at gross 1, before costs and netting. N2's weeks take the shares of the latest month-end at or before
  their decision. Equal shares until every sleeve has an estimate (and see SHOULD FIX 1).
- Terciles: legs ceil(N/3); SP06's first stage min(2 ceil(N/3), floor(N/2)), which is floor(N/2); N2 unchanged; the
  minimum of 50 kept (`stack2.py:953-954`, `:989`).
- Dollar-neutral: g_L = g_S = 0.5, with a beta still required in each choice set (`:944`, `:1054-1055`).
- The six published sleeves at 1/6 each (`sleeves_used`, `:683`, `:1070`).

**Look-ahead, swept by hand.**
- Forward fills: rf is forward-filled only. Betas are forward-filled over earlier decision sessions only
  (`stack2.py:907-916`). The cost model's price fill (`costs.py`, `ffill().bfill()`) is on the execution side, and its
  back-fill reaches only days before a key's first open, when nothing can trade.
- Windows: every window ends at the decision session d (W(d), M(m), SP06's d-252 to d-21, SP27's d-249 to d, N2's
  weeks up to WE(w)).
- Grouping by month or week: month and week boundaries and month lengths come from the XNYS calendar
  (`stack2.py:169-191`); a month's rows run only up to d (`:269-273`).
- The lists: `month_ranks` holds months up to the last session's, plus the next one only when the last session ends
  its month (`ls_data.py:168-175`, `:405-412`). N3 reads m-2 and m+1, which is known at the close of ME(m).
- The fund files are reindexed to the stock sessions without any fill (`ls_data.py:465-468`). XLF's correction is a
  constant from 2016-09-19; it changes no decision.

**The twins** (`qlab/stocks/ls_twins.py`).
- Spells are maximal runs per sleeve and side over the window decisions (`:142-219`).
- Draw order: the start decision (its `decide` session), R6's order, long before short, the real key by name (`:197`).
- Eligible over the whole spell and not held by the same sleeve from i0-1 to i0+L (`:347`). Spells are drawn by start,
  so "held from i0-1 on" is "an earlier draw ends at i0-1 or later".
- The fallback to i0's choice set keeps the no-merge rule (`:362-373`). A drop makes no draw (`:365`).
- Each draw is `rng.integers(len(eligible))`, read from numpy's own stream (`:234-322`). An independent loop written
  from the card's words gives the same keys and drops for four seeds of all three kinds (tested).
- Seeds [43, 0, j], [43, 1, c] and [43, 2, c, j] (`ls_runner.py:242`, `ls_noise.py:122`, `:128`). p = (1 + twins at or
  above) / (n + 1) (`ls_runner.py:252`). Leg sizes and cash weeks and months are kept (`ls_twins.py:410-438`).
- A chance stack's spells are the real stack's spells (no drop on the real data), and its twins draw from the same
  choice sets. Only the order of draws inside one start decision differs (by key name). So a chance stack and its
  twins are exchangeable to a close approximation, as the card says. Nothing found leans G3 toward passing; NOTE 1
  leans slightly the other way.

**The noise test** (`qlab/research/ls_noise.py`). 200 chance stacks, 200 twins each, G1 to G5 under v2 through
`pre_lockbox_stocks`; a chance stack passes when all five pass; ok at 10 of 200; `official` only at 200; it resumes;
one ledger verdict row, never trials. It reads G1 to G5 exactly as the counted run does: the same result gives the same
values and verdicts through both paths (tested). It uses the same window and the same 200 twins. With the real stack on
made-up data it runs end to end and writes nothing to the ledger at a trial setting (tested).

**The runner** (`qlab/research/ls_runner.py:548-667`).
- Card checks, v2 only, then the guard (`check_v2_in_force` and the long-short report), before anything is recorded.
- Committed code, files and the lab's own ledger. Data from 2016-01-04 to 2021-12-31. S* must equal the card's.
- The baseline (held weights, `run_ls`, G0, 200 twins, doubled costs) is recorded as a trial once those exist, and so
  is each neighbour.
- G5's halves for a 2017 start are 2017-02-01 to 2019-12-31 and 2020-01-01 to 2021-12-31 (`gates.STOCK_SPLITS`).
  G6 runs from 2017-02-01. G7 uses the four neighbours. G9 counts the family forecast_combination, this run's trials
  included. G8 is report-only under v2.
- One verdict row marked v2; the report, its page and the daily csv; each sleeve alone, reported only.
- Run end to end on made-up data with the real stack, it completes: 1 baseline and 4 neighbour trials, 1 verdict, all
  three files (tested).
- G10: `run_fdr` reads the report's twin p and re-renders the long-short page (the integration test). The lockbox:
  `run_lockbox` refuses `stocks_ls` before the ledger is opened.

**Every other path.**
- `git diff main...HEAD` touches nothing under `qlab/stockbot`, `qlab/optionsbot`, `qlab/live`, `qlab/execution` or
  `config`. It leaves `qlab/stocks/engine.py`, `panel.py`, `twins.py`, `costs.py`, `leak.py`, `rules.py`,
  `qlab/research/gates.py` and `stock_runner.py` alone, and the card unchanged.
- `CONVENTIONS-STOCKS.md`: 82 lines added, none removed.
- `runner.py`: three branches, each taken only for `engine: stocks_ls`. `cli.py`: a new flag; `cmd_noise` unchanged.
  `slate4.py`: one import; `stack2` imports only numpy, pandas, the calendar and `ls_data`, with no input or output at
  import.
- `qlab research run --all` cannot spend H043's run early: the guard refuses it until both noise conditions hold.

## Real-data facts (positions, choice sets, data checks and timing only)

| Check | Result |
|---|---|
| `build_ls_data("2021-12-31")` | 1,511 sessions x 370 keys, 15 funds, 7.9 s. B001 passes with the dated correction: XLF as stored 1.220 / 0.993 (\|ln\| 0.206), corrected 0.991 / 0.993 (0.002). USO 2020-04-29 listed as not read |
| Fund files, 2016-2021 | No missing `adj_close` or `volume` in any of the 15. The only sector-fund split before 2022 is XLF 2016-09-19 (1.231). USO's adjusted close is continuous across its 2020-04-29 reverse split |
| First live decisions | Every monthly sleeve 2017-01-31; N2 2017-01-06 |
| D*, S*, window | 2017-01-31, 2017-02-01, 1,239 sessions to 2021-12-31 |
| Decisions in the window | 59 per monthly sleeve, none in cash. N2: 257 weeks (2017-01-27 to 2021-12-23), 70 active, the first 2017-03-24; by year 10, 22, 6, 14, 18 |
| Choice sets and legs | Monthly 198 to 200, legs 40 a side. N2 197 to 200, legs 10 to 49 a side |
| XLF's correction undone | Every window decision of the nine sleeves identical |
| The held book (day segments) | Long 0.218, short 0.202, gross 0.420; traded 9.2 times capital a year, one way; `held_weights` 0.031 s |
| Twenty twins | Long 0.200, short 0.201, gross 0.401; traded 7.9 (7.79 to 7.95) |
| Twin draws | 26,980 spells; 200 twins drawn in 3.6 s; 0 dropped, 0 fallback, 0 cash from drops |
| `run_ls`'s timing checks | Pass on the held weights of the stack, its 4 neighbours, the 9 sleeves alone, 20 twins and chance stack 0. Largest day gross 0.56 (stack), 0.46 to 0.72 (neighbours), 1.00 (a sleeve alone) |
| Universe | 4 rises of a netted position outside the universe in 8,157 rises (DHI, EMR, GIS, STZ; 3 sessions), none a new position |
| Stops | 31 in the window; 17 held at their last close |
| Rule 201 | 1,452 restricted universe key-opens |
| N2's held sessions in the trailing 252 | Under 63 at 17 of 59 month-ends: 2017-02 to 2017-12, 2019-07, 2019-11 to 2020-02, 2021-04 |
| G0 | 302 points, 906 corruptions; one recomputation 0.6 s |

## Tests added (`tests/test_h043_review.py`, 14 cases: 10 pass, 4 xfail strict)

| Test | Finding | Status |
|---|---|---|
| `test_g0_blank_and_thin_corruptions_run_on_the_real_stack` | BLOCKER 1 | xfail strict |
| `test_the_counted_runs_g0_passes_on_the_honest_real_stack` | BLOCKER 1, through `run_prelock` | xfail strict |
| `test_g0_scramble_alone_runs_on_the_real_stack` | BLOCKER 1 (it is the NaN split) | pass |
| `test_g0_on_the_real_stack_passes_once_the_corrupted_split_stays_finite` | BLOCKER 1 (the only obstacle) | pass |
| `test_g0_on_the_real_stack_still_catches_a_sleeve_that_reads_the_next_session` | G0's power on the real class | pass |
| `test_the_counted_run_completes_end_to_end_with_the_real_stack` | the runner past its guard | pass |
| `test_the_noise_test_runs_end_to_end_with_the_real_stack` | the noise test, real class | pass |
| `test_the_noise_test_reads_g1_to_g5_exactly_as_the_counted_run` | noise test = counted run; G1 by sign | pass |
| `test_twin_draws_match_an_independent_reading_of_the_card` (4 seeds) | the twin generator | pass |
| `test_the_noise_tests_context_pickles_for_worker_processes` | NOTE 4 | xfail strict |
| `test_refresh_derived_refuses_a_long_short_card_before_it_builds_anything` | NOTE 5 | xfail strict |

The file takes about 30 s. It uses builder A's made-up generator and writes only to pytest's temporary folders.

## What could not be checked

- **G0 on real data.** Its pass or fail is a gate result, so it ran on made-up data only. The failure is structural (any
  data, any point), and with the split kept finite G0 passes on made-up data.
- **Anything priced on real data:** the costs on the real spread table, the twins' p, the gates, and the returns of a
  sleeve or neighbour.
- **The full suite** (about 3,750 tests), for time; 24 files ran (1,057 tests).
- **The shadow bot.** Its spec (`research/drafts/stack-2/BOT-SPEC.md`) was not read. The live additions A1 and A2 were
  read in the code (`build_ls_data(source=..., funds=...)`, `blank_session_after`) but not exercised.

## Disclosure of real-data reads

- `build_ls_data("2021-12-31")` was built three times: the panel caches, the stock files, the 15 fund files, ^IRX,
  `top200.csv`, and XLF's one-minute bars around 2016-09-19 (B001).
- The fund files' `split` columns and their 2016-2021 gaps were listed. The listing of splits since 2015 printed the
  five sector-fund 2-for-1 splits of 2025-12-05 (already in BUILD-A-NOTES); nothing was computed from them. USO's close,
  adjusted close, volume and split from 2020-04-22 to 2020-05-06 were printed with their day-to-day ratios (an input
  check).
- Positions only:
  - decisions, choice sets and legs;
  - held weights, with their exposure and turnover, for the stack and 20 twins;
  - the draws of 200 twins;
  - `run_ls`'s timing checks replicated on held weights;
  - N2's held-session counts.
- Neighbour 1's held weights depend on the sleeves' trailing volatilities, which the class computes inside from real
  prices. Only the timing checks' result and the largest gross were printed, never a share, a volatility or a return.
- No value dated 2022 or later was used in any computation. The loaders read whole files and cut them at 2021-12-31.
  LSData's `month_ranks` holds the 2022-01 list (known at the close of 2021-12-31); no decision in the window reads it.

## Resolution (the lead, 2026-12-12, before the stack noise test and the counted run)

- **BLOCKER 1: fixed.** `ls_runner._spoil` blanks each event field to its no-event value: split 1.0, dividend and
  spin-off 0.0. Prices and returns still blank to NaN, and volumes to 0.
  - The review's two strict xfails for it now pass, with their marks removed.
  - The G0 tests that catch a peeking sleeve still pass.
- **SHOULD FIX (neighbour 1): ruled.** The build's reading stands, written into the card as Amendment 2 before any
  result: at any month-end at which some sleeve has no estimate, every share is 1/9.
- **NOTE 5: fixed.** `runner.refresh_derived` refuses `engine: stocks_ls` too, before it builds anything; its xfail
  mark is removed. `promote._refuse_stock_card` now refuses `stocks_ls` like `stocks`: no promotion path exists for
  either.
- **NOTE 4 (workers > 1 cannot pickle): kept as a strict xfail.** The CLI runs one worker, so it is a limit of the
  tool, not of the result.
- **Other notes: no change.** The twins' turnover leans slightly against the stack. The guard does not bind a noise
  report to its code or data, so the noise test and the counted run are run in one sitting, on a weekend, with the
  same code and data.
