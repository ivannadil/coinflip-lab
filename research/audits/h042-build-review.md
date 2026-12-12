# H042 (Stack 1): independent build review before the one counted run

**PAPER research only.** Reviewed: branch `h042-review` at 1e8487a (worktree `/Users/ishanv/coinflip-lab-review`), that
is the build 592c38a and the blind tests 5cc442c and 1e8487a, against 54dd110 (main plus gates v2). Read against the
card `research/hypotheses/H042-stack-of-cross-asset-fund-signals.md` (R1 to R9, the four neighbours, the "Choices"),
`research/CONVENTIONS.md` and `research/drafts/stack-1/RULES-V2.md`. Written 2026-12-12 (Saturday, about 13:00
Pacific) by an independent reviewer session. No build code was changed. No `.env` was read and nothing used the
network.

**What was run**
- `tests/test_h042_spec.py` and `tests/test_stack1_build.py`: 155 passed (66 blind, 89 build), about 50 s.
- `tests/test_h042_review.py` (this review): 2 pass, 3 xfail (strict). Each xfail was also run with `--runxfail` to
  confirm it fails on the assertion it names, not on an error.
- The test files that touch what the build changed (runner, engine, panel, leak test, memory, gates v2, promotion
  fingerprints, slates 2 to 4, stats, calendar), with the H042 files: 28 files, 1,090 passed, 3 xfailed (this
  review's), none failed. The whole suite was started and stopped at 8% after 11 minutes: it shared the laptop with
  another full run and would have taken hours.
- On real data, availability and positions only, through 2021-12-31: P0, first live decisions, D*, S*, R2's choice
  sets and join dates (baseline and four neighbours); missing and extra rows of the 27 funds, T10Y3M, ^IRX and VIX;
  splits (continuity flags only); dividend records; XA09's scale check (`close`, `dividend`, `split` only); T10Y3M
  against its FRED source file; the FOMC file against the calendar; held-weight exposure, turnover and sleeve on-rates
  of the card stack and of three chance stacks (SHOULD FIX 1). These scratch scripts are not committed.
- Not run: no engine run of any kind on real prices, so no return, cost, Sharpe, twin, gate or scramble test of H042,
  of a sleeve, a neighbour or a chance stack. No `qlab research run`, no `qlab noise-test`, nothing written to
  `research/ledger*`, `research/reports/` or `var/` (the tests write only in pytest's temporary folder).
- Lockbox data: no value dated 2022 or later was used. Two exceptions, disclosed: while listing the stored files'
  columns at the start, the last two rows (2026-12-10 and 2026-12-11) of T10Y3M, ^IRX, VIX, SPY, BWX and USO were
  printed; and T10Y3M's whole file was scanned for exact zeros and empty cells (none). Nothing was computed from either.

## Verdict

**No blocker in what the counted run computes.** Rules R1 to R9, the four neighbours and neighbour 2's nine sleeves match
the card line by line. R2's dates and choice-set table come out exactly on the stored data. No look-ahead was found.
The runner scores the window the card names, the twins shift only the held window, the costs are R8's, and every v1
card's path is unchanged.

**Two things should be settled first, because they decide whether the run may happen at all:**
1. The stack noise test's chance stacks are about 10 points less invested and trade about 54% more than the card
   stack. That leans the calibration toward passing (SHOULD FIX 1).
2. Nothing in code holds H042's run until the v2 noise tests pass. `qlab research run --all`, typed for any other
   card, would spend it today (SHOULD FIX 2).

## BLOCKER

None.

## SHOULD FIX

### 1. The chance stacks do not keep the card stack's holding pattern, so the stack noise test leans toward passing

- **Where.**
  - `qlab/strategies/stack1.py:743-754` (`chance_stack`) and `:874-884`: one fresh draw per decision.
  - `:446`: XA01 and XA02 get a coin flip per fund per decision (`draw[i] < 0.5`).
  - `:491` and `:498`: XA11 and XA23 get a coin flip per decision.
  - `:452`, `:457`, `:467` and `:476`: XA03, XA05, XA08, XA09 and XA14 get new random scores at every decision.
  - `qlab/research/stack_noise.py:1-14` calls these stacks "built exactly as Stack 1".
- **The rule it misses.** RULES-V2 item 9: "no-edge stacks built exactly as a real stack would be, with no picking".
  The card's Tombstone makes the counted run wait for this test. This review's brief asks that the chance stacks keep
  the holding pattern and remove only the information.
- **What is kept.** Shares, funds, choice sets, decision dates, holding sizes (1/N, 1/k, 1/3, 100%), band, cap, costs,
  S* and the window. Checked here, and the builder's own test checks them too. The chance stacks read no price at all:
  on any world with the same rows (first dates and gaps) their positions are identical.
- **What is not kept:** how much each sleeve is invested and how long it keeps a choice. Real data, positions only, S*
  to 2021-12-31:

  | | Card stack | `chance_stack(1)`, `(2)`, `(3)` |
  |---|---|---|
  | Mean held weight over all segments (exposure) | 0.806 | 0.699, 0.712, 0.701 |
  | Turnover, times capital a year (both directions) | 6.57 | 10.09, 10.19, 9.98 |
  | XA11: months in IEF / months it changes | 95% / 4% | 51-53% / 46-50% |
  | XA23: months in SPY / months it changes | 57% / 14% | 48-55% / 47-50% |
  | XA01: share of its slots held / months it changes | 63% / 83% | 48-50% / 100% |
  | XA05: months it changes | 17% | 60-67% |
  | XA08: months it changes | 21% | 98% |
  | XA09: months it changes | 2% | 60-65% |

- **Why it leans toward passing.**
  - G2 (mean after costs above 0), G4 (the same at double cost) and G5 (both periods above 0, at least 55% of years
    up, no year over 40% of the profit) judge the level of the mean.
  - A stack that holds IEF half as often as the card stack, and trades half as much again, earns less than a no-edge
    stack with the card's own exposure and turnover would, whenever those funds beat cash after costs over the window.
  - So the chance stacks fail G2, G4 and G5 more often than the stacks they stand for, and the measured false-pass
    rate comes out too low.
  - G3 compares a stack with shifted copies of itself, so exposure cancels there, and a circular shift is as valid for
    a persistent pattern as for a memoryless one. G3 alone is built to pass about 5% of no-edge stacks (it passed 4.0%
    of no-edge stock rules and 1.5% of fund rules, RULES-V2). The noise test's rate is roughly G3's rate times the
    share of stacks that also pass G1, G2, G4 and G5, against a limit of 5%. So a bias in that share moves the result
    where the decision is made. Its size is unknown without a run.
  - A smaller effect the other way: a calendar sleeve shifted by close to 252 sessions (about a year) lands almost on
    its own pattern. For XA15 that keeps some of its timing in a few percent of the stacks.
- **Failing scenario (test).** `tests/test_h042_review.py::test_chance_stacks_keep_the_card_stacks_exposure_and_turnover`
  (xfail strict). On a made-up world where every card signal is persistent, the card stack is 0.93 invested and trades
  4.6 times capital a year. The noise test's first four chance stacks average 0.70 and about 10 times.
- **Ways to fix (the lead's choice).**
  - (a) Shift each monthly sleeve's own decision sequence in time by an independent random number of months, as the
    calendar sleeves are shifted now. Exposure, run lengths, holding sizes and turnover stay the card stack's; only
    the timing goes. Shifts under about two years keep part of a slow signal, so draw them away from zero. The cost:
    a shifted month can hold a fund outside that month's choice set (every fund trades from P0, so it can be held).
  - (b) Draw each timer and each ranking change from a two-state chain matched to the card sleeve's own on-rate and
    change rate. This keeps the choice sets, and the exposure and turnover only on average.

  Either way the generator reads only the card stack's positions, never its returns.

### 2. Nothing holds a gates-v2 card's counted run until the v2 noise tests pass

- **Where.**
  - `qlab/research/runner.py:239-260`: `run_prelock` takes the card's gate set (`:249`), judges by v2 and records a
    counted trial. Nothing checks the noise tests.
  - `qlab/cli.py:65`: `qlab research run --all` runs every card whose status is CARD. H042 is one.
- **The card's line it breaks.** Tombstone: "The counted run waits until the fresh noise tests (funds, stocks and
  stacks) each pass at most 5% of no-edge strategies. If any test does not, the card waits for the owner." `CLAUDE.md`
  says the same ("v2 is in force only after the v2 noise tests pass").
- **Failing scenario.** In a sandbox (made-up prices, an empty ledger, no noise-test result anywhere), `run_prelock` on a
  toy card with `gates: v2` records a baseline trial and a REJECTED verdict under v2. In the lab, `qlab research run
  --all` would spend H042's one run today. Test: `test_a_gates_v2_card_is_refused_until_the_v2_noise_tests_pass`
  (xfail strict).
- **Fix.** In `run_prelock`, refuse a v2 card before anything is recorded unless all three v2 noise tests have passed.
  - The stack test writes a ledger row (`NOISE-STACKS-V2`), and so does the stock test (`NOISE-STOCKS-V2`).
  - The fund test writes only `research/reports/noise_test_v2.json` (`runner.noise_test`: "nothing goes to the
    ledger"). The guard needs that file or a new row.

## NOTE

1. **XA09's scale check is a function that nothing calls.**
   - Where: `qlab/strategies/stack1.py:909-948`. Only `tests/test_stack1_build.py:1060` calls it.
   - Card, R5 XA09: "The build checks this once, at every split in the `split` column of the three funds before 2022 ...
     If the check fails, the build stops and reports a data fix."
   - Run here on today's files (`close`, `dividend`, `split` through 2021-12-31): **ok**. Three splits:

     | Split | Ratio | Yield jump on the day | Jump a year on | Limit (abs. log) |
     |---|---|---|---|---|
     | EFA 2005-06-09 | 3 | 0.996 | 1.169 | 0.549 |
     | EEM 2005-06-09 | 3 | 0.995 | 0.987 | 0.549 |
     | EEM 2008-07-24 | 3 | 1.038 | 0.625 (abs. log 0.47, the closest) | 0.549 |

     SPY has no split.
   - Record this output with the run, or call the check from `run_prelock` for a card with an XA09 sleeve, so that a
     data refresh before the run cannot slip past it.
2. **H042's lockbox first session is measured differently from a v1 card's.**
   - Where: `qlab/research/runner.py:375-386`, through `scored_panel`'s `score_from` (`:93-115`).
   - H042's lockbox runs the engine on a panel that starts on 2022-01-03. The engine has no earlier close there. So
     night[2022-01-03] carries no return and no cash, and the whole book (about 0.8 of capital) pays an entry cost at
     day[2022-01-03].
   - A v1 card's lockbox is a slice of one continuous run: it counts night[2022-01-03] and pays only the change in
     weight.
   - The held weights themselves are right: they continue the band's path from S*.
   - Also, `evidence.full_history` (`:386`) covers only 2022 on for H042, despite its name.
   - The card says only "One lockbox look (2022-01-01 onward)"; CONVENTIONS' "first session of a test" could be read
     either way. The effect is one night and an entry cost of a basis point or two. Decide which applies and write it
     down before the look.
3. **G0 cannot see a one-session slip in XA11.**
   - Where: `qlab/backtest/leak.py:33-37`, `qlab/strategies/stack1.py:321-323` and `:494`.
   - The scramble multiplies by U(0.5, 1.5), which keeps the spread's sign. The blank empties a value, and
     `_Data.series` fills it from the session before.
   - So an XA11 that read ME(m) instead of the session before would pass G0, unless the sign changed at that very
     session. The same holds for H039.
   - The build reads `spread[b - lag_sessions]`, which is right, and the blind test
     `test_R5_XA11_reads_the_session_before_the_month_end_forward_filled` pins it. Keep that test: G0 alone would not.
4. **A panel without `dividend` reads as "no dividends", silently.**
   - Where: `qlab/strategies/stack1.py:273-275` (and the module docstring, `:12`).
   - Every XA09 yield is then 0, so R4's tie rule puts XA09 in EEM every month, with no error. The constitution's rule
     6 asks to fail closed.
   - The counted path always carries the field (`build_panel`, `scored_panel`, `HistoryView.joined`,
     `leak._scramble`), so the run is not affected. A panel built elsewhere would be (`promote._fingerprint_panel`, a
     future live panel).
   - A missing `raw_c` does fail closed: XA09 is never live and `_first_live` raises.
   - Test: `test_xa09_fails_closed_on_a_panel_without_dividends` (xfail strict).
5. **Before shadow, not before the run: three paths do not fit this class yet.**
   - `qlab/research/monitor.py:79` uses `panel_for`, which cuts the panel at BWX's first session. The class then starts
     on 2013-05-01 instead of 2007-11-01 (checked on made-up data). This is the reading Choice 1 rejects.
   - `qlab/research/promote.py:33-55` fingerprints on three made-up years with no `dividend`. The class raises there
     ("sleeve XA08 never gives a target"), so `behaviour_sha` cannot seal it.
   - `qlab/data/store.py:19-25` and `:57`: `qlab data refresh` downloads the 21 funds and ^IRX, not the six added funds
     or T10Y3M.
6. **The new panel field changes the leak test's random draws for every card.**
   - Where: `qlab/backtest/leak.py:39-50`.
   - `_scramble` draws one multiplier per value, field by field, then for the aux series. The `dividend` field adds
     draws, so every later draw (the aux series, the strict pass, the next date) differs from before, for every card.
   - A strategy without look-ahead passes either way, and no past verdict is recomputed. A rerun of an old card's G0
     is just not draw-for-draw identical to its first.
7. **The pre-lockbox report shows one cost.**
   - Where: `qlab/research/runner.py:311`: `costs_bps_per_side` is the first symbol's cost, SPY's 1.5 bp.
   - A reader of H042's report will not see that six funds paid 10 bp a side. The engine charges them correctly; only
     the label is short. The stock runner reports the average cost per unit traded instead (`stock_runner.py:439`).

## Checked and holds

### The rules, line by line

| Card | Code (`qlab/strategies/stack1.py` unless named) | Finding |
|---|---|---|
| R1 prices, "has a close", R, XR | `_Data` 255-328 | P is `c` (adjusted close); a close is finite and positive; R and XR as written |
| R1 cash | `_Data` 279-285, 310-312 | RF over (a, b] with rf(t-1) and calendar days / 360, from the panel's RF (^IRX / 100, filled forward, floored at 0): exactly the engine's accrual (`engine.segment_returns`) |
| R2 P0 | `_p0` 825-830 | first session where every holdable fund has a close; T10Y3M is read, not held, so it is not counted |
| R2 live, D*, S* | `_plan` 353-430, `_first_live` 832-843, `_s_star` 845-848 | ranking sleeves need 2 funds; XA11 and XA23 a defined input (and their fund's close at ME(m), R4); calendar sleeves live from P0; D* is the latest monthly first-live; S* the next session |
| R2 history | `runner.scored_panel` 93-115 | the panel starts at the first stored row: 1990-01-02, the calendar's first session, where T10Y3M, ^IRX and VIX start |
| R3 strict timing | `_sleeve_arrays` 885-890 | day[t] carries the latest decision at or before t-1, night[t] the one at or before t-2: day[FS(m+1)] to night[FS(m+2)] |
| R3 calendar sleeves | 862-872 | night and day of every held session; nothing before P0 |
| R4 choice sets, N, thirds, ties | `_plan`, `_pick` 332-350 | N counts eligible funds only; k = ceil(N/3); equal scores ordered by ticker, earlier first, in both directions (XA13: earlier counts as lower) |
| XA01, XA02 | `_decide` 441-449 | 1/N in each fund with XR strictly above 0 |
| XA03, XA05 (and n2's XA04, XA24) | 450-453 | R(ME(m-months), ME(m-skip)): 12 and 1 (XA03, XA05), 6 and 0 (XA04), 1 and 0 (XA24); closes needed at every named month-end and ME(m) |
| XA08 | 454-464 | mean of the closes that exist over [ME(m-66), ME(m-54)], both ends; v = ln(M / P(ME(m))); highest k |
| XA09 | 465-473, plan 369-377 | dividends with ex-dates in (ME(m-12), ME(m)] over the raw close at ME(m); first stored session on or before ME(m-12) |
| XA11 | 489-495, plan 384-389 | T10Y3M of the session before ME(m), filled forward; strictly above 0 |
| XA14 | 474-488, plan 378-383 | years Y-20 to Y-1, month-end to month-end, at least 5, three highest at 1/3 each |
| XA15 | `_calendar_full` 602-605 | November to April, both night and day, SPY, EFA, EEM in thirds |
| XA20 | 606-607 | `slate2.FomcCycle._held_full`, H023's code: j = 1 or k in 0-3, 9-13, 19-23, 29-33, whole calendar, scheduled rows |
| XA23 | 496-504, plan 390-395 | rf(ME(m)) strictly below the mean of the 12 previous month-ends, in exact arithmetic |
| R6 shares | 710-715 | 10.413%, 6.363%, 17.622%, 7.636%; neighbour 1: 1/11; neighbour 2's twenty: 5.9%, 3.6%, 10.0%, 4.3% |
| R7 band, carry, cap | `hold_weights` 618-646 | band against the held weight, at least 0.25% (less 1e-12 of float allowance) trades in full; carried weights are never queued; cap resets every fund above target only when the book passes 1 |
| R8 costs | `qlab/backtest/engine.py` 26, 44-52 | 1.5 bp per side, 10 bp for the six, both doubled by `scaled(2)` |
| R9 one panel | the class reads only `panel` (plus the calendar and `fomc_dates.csv`, which R1 names) | yes |
| Neighbour 2's nine | `_decide` 505-553, `_vol_managed_tables` 557-577, `_pre_holiday_full` 581-592 | as the card writes them (XA06's tilt and scale, XA07, XA13, XA16's slots and expanding median, XA21 with Sandy left out, XA22's 252 sessions before ME(m), XA25's raw return) |
| Neighbour 3 | `_monthly_sample` 649-661, `hold_weights(rebalance_days=...)` | each sleeve's day weight on the month's first session, held to night[FS(m+2)]; band and cap only at those opens |
| Neighbour 4 | `added_funds: []`, `runner.neighbour_panel` 118-126 | 10 and 8 funds, shares unchanged, held and scored from the baseline's S* |

The cases the blind tests' notes left open are settled by the build in a way that never binds on the stored data:
a ranking sleeve that falls to one fund goes to T-bills, and a sector sleeve with fewer than three funds holds 1/3 each
of those it has (no fund ever leaves a choice set after joining, and XA14 has all nine from D*); there is no gap inside
any lookback; ^IRX gaps are filled at `build_panel`, as in the engine. The two build readings that 1e8487a moved the
blind tests to (the timers need their fund's close at ME(m); a change within 1e-12 of the band trades) follow R4's text
and float tolerance and cannot matter on these data.

### Look-ahead

- Every monthly rule reads closes, dividends, ^IRX and VIX at ME(m) or earlier. XA11 reads the session before ME(m).
- Only forward fills, never backward. The panel's RF is filled forward at build time.
- Month-ends come from the calendar's full months (`cal.month_positions`), not from the data, so a missing or
  scrambled row cannot move one.
- XA08's mean, XA16's median and the 252-session windows of XA06, XA13 and XA22 end at ME(m) or earlier.
- P0, the first live decisions and S* depend on data availability up to D* only.
- XA15 uses fixed months.
- XA20 reads `data/reference/fomc_dates.csv`, scheduled rows only: 271 rows, 1994-02-04 to 2027-11-17, all on
  sessions, 8 a year in 2006-2021 except 7 in 2020.
  - The March 2020 meeting (scheduled for the 17th and 18th, replaced on Sunday the 15th) has no row.
  - The held sessions to 13 March are the same with or without it (k counts from 29 January either way).
  - Every order it would change was sent after the change was public. No look-ahead.

### The runner path

- **Twins.** `stats.shift_twins` takes the window's W, X and cost. The whole held pattern (all funds, after netting,
  band and cap) is rolled by whole sessions, and the costs are unchanged. W starts at S*, so nothing from the history
  enters it.
- **G0.** `leak.check(view, window)` scrambles and blanks only the window; the history is joined back unchanged. A
  peeking history strategy still fails (the builder's test).
- **Neighbours.** `neighbour_panel` scores each one on the baseline's window and holds it from the baseline's S*.
  - On the stored data, neighbours 1, 2 and 3 reach S* 2007-11-01 on their own.
  - Neighbour 4's own S* would be 2007-05-01 (P0 2007-04-11, HYG). It is held and scored from 2007-11-01.
- **Lockbox.** Scored from 2022-01-03, with the history joined and the held weights continuing from S* (NOTE 2).
- **Other paths.** `refresh_derived` and `memory.daily_returns` go through `scored_panel`, like the counted run.
- **First session.** night[S*] is zero in the held weights, and the engine gives it no return and no cash (no earlier
  close in the window). The whole book is bought at day[S*] and pays its entry cost there.

### Costs

- `CostModel()` charges 1.5 bp per side on every symbol except USO, DBA, UUP, FXY, TIP and BWX, which pay 10 bp.
  `scaled(2)` doubles both, to 3 and 20 bp.
- T10Y3M's column always has weight 0. Its engine "returns" are finite: no exact zero is stored, so 0 times them is 0.
- `benchmark_excess` passes an explicit empty table, so the benchmarks stay free.
- No other card's front matter, no bot in `config/bots.yaml` and no stock universe names one of the six. The stock
  bots use `StockCostModel`. The tick's `CostModel(half, slip)` gets the same table. So no past number and no live bot
  changes. Guarded by `test_no_other_card_or_listed_bot_trades_the_six_added_funds`.

### v1 cards and the new `dividend` field

- **The v1 path.**
  - `scored_panel` returns `panel_for`'s panel for any strategy without `reads_history`.
  - `neighbour_panel` acts only for a `HistoryView`.
  - `run_lockbox`, `refresh_derived` and `memory.daily_returns` call `scored_panel`. For a v1 card that is
    `panel_for`, exactly as before.
- **The field.** `Panel.fields` is iterated by `copy`, `truncate`, `window`, `extend`, `leak._scramble` and
  `HistoryView.joined`. Each treats `dividend` like any other field, and `stack1` is its only reader. NOTE 6 covers the
  leak test's draws.

### Real data (availability and positions only, through 2021-12-31)

- **First dates (manifest).** USO 2006-04-10, DBA 2007-01-05, UUP 2007-03-01, FXY 2007-02-13, TIP 2003-12-05,
  BWX 2007-10-11.
- **R2.** P0 2007-10-11. Every monthly sleeve is first live on 2007-10-31, so D* is 2007-10-31 and S* 2007-11-01.
- **Choice sets at D*.** Exactly R2's table: XA01 11 funds, XA02 15, XA03 9, XA05 and XA09 3, XA08 2, XA14 9. Every
  join date in the table's right-hand column matches. No fund leaves a choice set after joining.
- **Rows.**
  - Each of the 27 funds, and T10Y3M, has a row on every XNYS session from its first row to 2021-12-31, and none on a
    non-session. So holidays and closures in the calendar agree with the data, and the daily rules never see an
    early-close time.
  - ^IRX lacks 5 sessions since 2005 (2005-10-10, 2005-11-11, 2006-10-09, 2010-10-11, 2016-11-11), none of them a
    month-end; they are filled forward. It closed below zero on 7 sessions (2020-03-19 to 03-27), floored at 0.
  - VIX lacks 4 sessions before 2000 and has a row on a closed day (2004-06-11), which is dropped.
- **T10Y3M.**
  - The stored value equals the last FRED value dated on or before each session, on all 8,064 sessions of 1990-2021.
  - No exact zero: 18 rows are stored as -0.000001, which gives the same decision at threshold 0.
  - One month-end has a FRED value dated between its reading session and ME(m): 2012-10-31 (FRED 2012-10-29, NYSE
    closed for Sandy). XA11 reads 2012-10-26, the session before ME(m) on the XNYS calendar, as the card says.
- **Splits before 2022.** QQQ 2000-03-20 (2:1), IWM 2005-06-09 (2:1), EFA 2005-06-09 (3:1), EEM 2005-06-09 and
  2008-07-24 (3:1), XLF 2016-09-19 (1.231, the XLRE spin-off), BWX 2016-09-29 (2:1), USO 2020-04-29 (1:8). `close`,
  `adj_close`, `open` and the adjusted night are continuous across each: no move near the ratio.
- **Dividends.**
  - No empty cell, and none on a non-session.
  - SPY pays 4 a year (5 in 2004: the November special).
  - EFA and EEM pay once a year to 2007 and twice from 2008, with small year-end supplements (EEM 2009, 2010, 2012,
    2021; EFA 2021).
  - XA09's trailing windows hold 4 ex-dates for SPY at every decision, and 1 to 3 for EFA and EEM (1 only up to
    2008-05, when they paid once a year).
- **XA09's scale check.** Ok (NOTE 1).

### Tests

- 155 passed: 66 blind, 89 build.
- 5 review tests: 2 pass, 3 xfail strict.
- Related files (`test_pipeline`, `test_engine_truth`, `test_evidence`, `test_gates_v2`, `test_memory`,
  `test_monitor_dates`, `test_promoted_frozen`, `test_slate2/3/4_*`, `test_stats`, `test_calendar`,
  `test_execution`, `test_review_fixes`, `test_batch2_pins`, `test_strategies_2026_11_28`, `test_trend_basket`,
  `test_mean_reversion_cards`, `test_h037_earnings`, `test_vix_quality`, `test_risk`, `test_forward_report`), run
  together with the three H042 files: 28 files, 1,090 passed, 3 xfailed (this review's), none failed, 4.5 minutes.

## Could not check

- **The noise test's real false-pass rate**, with or without SHOULD FIX 1. Running it writes `research/reports` and the
  ledger, which is outside this brief.
- **G0 on real data.** It is a gate.
- **Anything from 2022 on** (the lockbox), beyond the two exceptions disclosed under "What was run".
- **Data vintages.** The lab holds one download of FRED and Yahoo (2026-12-11 and 12). A trader in 2007-2021 saw the
  values of the day. FRED's T10Y3M is rarely revised, and Yahoo restates split-adjusted closes and dividends only in
  scale, but this was not checked.
- **The calendar itself.** Whether `exchange_calendars`' XNYS is right beyond its agreement with every stored row.
- **The whole test suite.** It was stopped at 8% (see "What was run").

## Resolution (the lead, 2026-12-12, before the stack noise test and the counted run)

Fixed in 2f3c886 on this branch. The review's own strict-xfail tests now pass, with their marks removed.
- **SHOULD FIX 1: option (a).** `stack1.shift_decisions`. Each monthly sleeve of a chance stack holds the card's own
  decisions at the month-ends from P0 on, rolled in time by k month-ends. k is drawn once per sleeve from
  `default_rng([seed, position]).integers(24, n - 24 + 1)`, where n is 171 on the stored data. The calendar sleeves keep
  their 1 to 252 session shift: the review found it a smaller effect, in the direction of more false passes.
  `_decide` no longer takes chance draws. The generator reads the card's positions only, never a return.
  - Tests: `test_chance_stacks_keep_the_card_stacks_exposure_and_turnover` (the review's) now passes. Two new build
    tests pin the exact roll and the bounds of k.
  - Disclosure: before this review, one 2-stack timing trial ran on the old generator in a scratch copy, outside the
    ledger and the lab's reports (`noise-test --stacks --n 2`, 1.5 s). Stack 0 passed all five gates (twins p 0.028);
    stack 1 did not (p 0.723). It was only a timing check and is not the calibration. The change makes the test harder
    to pass, not easier.
- **SHOULD FIX 2.** `runner.check_v2_in_force()`. Both runners call it for a `gates: v2` card before anything is
  recorded. It refuses unless the three official v2 noise reports (`noise_test_v2`, `noise_test_stocks_v2`,
  `noise_test_stacks_v2` in research/reports) exist and say ok. Tests: the review's fund-runner test, plus a
  stock-runner test and a test of the check itself in `tests/test_gates_v2.py`.
- **NOTE 1.** XA09's scale check was run once, as the card asks, on the stored files at 2026-12-12 ~14:05 Pacific
  (data fingerprint 8e1dda4fb79a). Result: **ok**, the same three splits and figures as above. It is recorded in
  `research/drafts/stack-1/PRE-RUN.md`.
- **NOTE 2.** The lockbox is now one continuous run from S*, sliced at the lockbox, as for every v1 card. The first
  lockbox night counts, only the change in weight pays, and `full_history` covers S* on.
- **NOTE 4.** XA09 fails closed (ValueError) on a panel with no `dividend` field.
- **NOTE 3, NOTE 6, NOTE 7.** No change. G0's blind spot is covered by the blind test. The leak test's draws differ
  draw for draw, and no verdict changes. The report's single cost figure is SPY's; the write-up states the six funds'
  10 bp.
- **NOTE 5** (monitor, promotion fingerprint, `data refresh` for the six funds and T10Y3M) waits for a pass: it is
  needed before shadow, not before the run.
