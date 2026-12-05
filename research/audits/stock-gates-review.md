# Independent review of the stock-gates branch

Paper research only. Written 2026-12-04 (evening, Pacific) by an independent reviewer, before the stock noise test
(the calibration) and before H037's pre-lockbox run. Nothing in this review was computed from real prices.

**What was reviewed.** `git diff 212f73b..01e96c7` on branch `stock-gates` (worktree `~/coinflip-lab-sg`): commits
4ee748b, 3283f5a, 41fbea3, a4fdbe9, a691349 and 01e96c7. While I worked the branch gained 7767beb (one test file,
`tests/test_stock_gates_mutation_gaps.py`, 38 lines, no code). I read it; it changes nothing below.

**How.** I read the approval, proposal, spec, CLAUDE.md, the stock conventions (sections 1 to 9 and the 1.7 change),
H037's card, every changed file and what it calls in `qlab/stocks/` and `qlab/backtest/stats.py`. I ran the four new
test files (380 pass) and `tests/test_promoted_frozen.py` (4 pass), and a few throwaway experiments on made-up markets
with temporary ledgers (scripts in `/private/tmp/claude-501/s/526504440620/scratchpad/review/`). I read two reference
tables (the measured spreads and the top-200 list) to check how costs are looked up. No card ran on real prices, no
noise test ran on real data, and nothing touched `~/coinflip-lab` or its ledger.

## The answer in short

**No blockers.** The gates, the ledger order, the data fence for prices, filings and twins, the calibration's no-edge
rule and the refusals all do what SPEC.md and APPROVED.md say, and fund cards are untouched.

**Four things should be settled before either run**, because neither run can be repeated without counting new
trials:
1. Costs in a pre-lockbox run read spreads measured on 2022 to 2026 quotes for 20 stock-years (S1).
2. The calibration cannot show that G3 is too lenient for a rule that holds stocks over their own earnings reports, such
   as H037. On made-up markets with zero-mean report jumps, H037's rule beat its twins at p <= 0.05 in 9.0% of markets,
   not 5% (4.5% in the same markets without the jumps) (S2).
3. Run from a worktree, either command quietly creates and uses a fresh, empty ledger (S3).
4. H037's card still says "Status AWAITING_DATA" in its opening note. After the run the card can no longer be edited
   (S4; text only).

## Blockers

None found.

## Should fix (before the calibration or H037 runs)

### S1. Pre-lockbox costs use spreads measured after 2021 for 20 stock-years

- **Where.** `qlab/research/stock_runner.py:162-165` (`stock_costs()` loads all of
  `data/reference/sp500/half_spread_bps_stocks.json`), used by H037's run (`stock_runner.py:277`) and by the noise test
  (`qlab/research/stock_noise.py:155`). The cost model charges "the key's year, or the nearest sampled year"
  (`qlab/stocks/costs.py`, `_nearest`, unchanged).
- **Scenario.** The table now holds the years 2016 to 2026; 2022 to 2026 were added in 0d52f1d for league 4's final.
  League 4's own pre-lockbox rounds were costed from snapshots that held 2016 to 2021 only
  (`research/reports/league-4/round2_runs/half_spread_bps_stocks.snapshot.json`: 319 keys, 2016-2021, and its values
  for those years equal today's table for all 319 keys). With today's table, 20 key-years of the 2016-2021 top 200 (38
  of 13,800 key-months; 13 keys: APA, CDNS, FANG, MCO, MRO_20241125, OKE, SNPS, STX, TER, WELL, WM, WMB, XEL), all
  inside H037's 2017-2021 stretch, are charged a half-spread measured in 2022 to 2026. Examples: WM 2018 to 2020
  and FANG 2018, 2019 and 2021 from the 2022 sample, STX 2017, 2018 and 2021 from 2026, APA 2021 at 1.58 bp from
  2022 instead of 6.48 bp from 2016. 17 of the 20 have no sample before 2022 at all; under the round-2 snapshot they
  would pay the half-cent fallback.
- **Effect.** Negligible on any gate: a few basis points a side on 0.3% of key-months, for the rule and its twins
  alike. But it is market data from after 2021 in a pre-lockbox run, and it is not how league 4 costed its pre-lockbox
  rounds.
- **Fix.** Decide before either run, and make both runs use the same choice (they share one function now):
  (a) in `stock_costs()` keep only the years up to 2021 (the round-2 snapshot's rule; the 17 unsampled key-years then
  pay half a cent, which is cheaper than their measured 2022+ spreads, so very slightly more lenient); or
  (b) keep the table and write the 20 key-years into the run report's costs line and the RESEARCH_LOG note as an
  accepted exception. I lean to (a), because it keeps the fence exact and matches league 4's round 2.

### S2. The calibration cannot see G3's leniency for event-timed rules such as H037

- **Where.** The design of the calibration (`qlab/stocks/noise_rules.py`, `qlab/research/stock_noise.py`) against
  H037's G3 (`league4.run_scored` then `qlab/stocks/twins.twin_test`: stock-swap twins in the same 60-session
  volatility fifth). No line is wrong; the gap is in what the calibration can measure.
- **Scenario.** A stock-swap twin keeps the rule's moments and swaps each stock for a random stock of the same recent
  volatility. RandomStockWindows picks stocks at random, so its holdings carry the same kind of risk as its twins' and
  its twin p is uniform. H037 holds each stock over its own report. Most twins hold an ordinary stock instead, without
  that report's overnight jump. So even with no premium, H037's average is more spread out than its twins' averages,
  and the twin p lands too often in both tails.
- **Evidence (made-up markets only; `event_null.py`).** 200 markets on the real 2016-2021 calendar, 80 stocks, a market
  factor plus noise. Each stock reports once a quarter at its own fixed offset (12 to 41 days after quarter end, so
  reports come in seasons as real ones do), moved by up to 4 days each quarter. The report night gets an extra jump
  with a standard deviation of 5% (the card's "about 4 to 5%") and **a mean of zero: no premium**.
  `PredictedEarningsWindow` with H037's parameters, scored from 2017-01-03, 100 twins, exactly as `run_scored` does it.
  - H037's rule: G3 passed (p <= 0.05) in **18 of 200 markets, 9.0%** (95% range 5.4% to 13.9%; binomial test against
    5%: p = 0.014). p >= 0.95 in 22 of 200 (11%). The unmatched twins: 8.0%.
  - Control, the same 200 markets and the same trades without the jump: 9 of 200 (4.5%), p >= 0.95 in 8 of 200 (4%),
    Kolmogorov-Smirnov against uniform p 0.42. So the excess comes from the report jumps alone.
  - Same markets with an 8% jump: 22 of 200 (11.0%; 95% range 7.0% to 16.2%; binomial p 0.0005), p >= 0.95 in 31
    of 200 (15.5%), Kolmogorov-Smirnov p 0.013. The larger the report jump, the further G3 drifts from 5%.
  - The noise test's own rule on made-up markets (`calib.py`, 300 rules on 3 markets): 16 of 300 at p <= 0.05
    (5.3%; binomial p 0.79; Kolmogorov-Smirnov against uniform p 0.19), 0 twin trades dropped. So the twin machinery
    is right for the rule it is calibrated on.
- **Why it is not a blocker.** G8 (alpha t >= 2 against SPY) uses the rule's own spread of returns and stayed
  at or below its nominal rate in the same 200 markets (passed in 1 of 200, and G3 and G8 together in 1 of 200).
  H037 must pass both, so a false pass of the whole pipeline stays rare. What is overstated is G3's own line:
  "beats its coin-flip twins, p <= 0.05" means less for H037 than for a random-pick rule, and the calibration's
  "5% or less" says nothing about it.
- **Fix (decide before H037 runs).** At least: add this made-up-market check of H037's own rule to the tests and
  record in RESEARCH_LOG.md, before the run, how big G3's false-pass rate is for H037 (about 9% at nominal 5% in this
  model) and how its p will be read. Better, but a gate change needing the owner's yes: for event-timed stock cards,
  judge G3 on a test that uses the rule's own spread, for example a Newey-West t-statistic of the rule's daily return
  minus the mean of its twins' daily returns on the same day, with the twin p kept as a reported number.

### S3. Run from a worktree, the runner and the noise test use a new, empty ledger

- **Where.** `qlab/config.py:11,17` (`ROOT` is the folder of the imported `qlab` package unless `QLAB_HOME` is set;
  `DB_PATH = ROOT/var/lab.db`), `qlab/research/stock_runner.py:270` and `qlab/research/stock_noise.py:192`
  (`ledger.connect()` creates the file if it is missing). The branch deliberately lets a worktree pass the repository
  checks (`stock_runner.py:126-145`: `--untracked-files=no`, so the `data/cache` symlink does not block).
- **Scenario.** `~/coinflip-lab/.venv/bin/python -m qlab.cli research run H037` with the working directory
  `~/coinflip-lab-sg` imports the worktree's `qlab` (checked: `qlab.__file__` is inside the worktree), so `ROOT` is the
  worktree. The worktree has no `var/`. Every check passes (card, code, tree and data are committed there), a fresh
  `~/coinflip-lab-sg/var/lab.db` is created, and H037's five trials, verdict and status go there, not into the lab's
  ledger. G9 then reads n_family = 5 and n_lab = 5 instead of the lab's counts (the family `event_risk_premium`
  already holds the trials of seven cards, H005 to H028, and the lab had 209 trials at the registry of 12-01), which
  makes G9 easier to pass. The lab's ledger never counts the trial, so a second run from `~/coinflip-lab` would look
  like the first. The noise test's verdict row would be lost the same way.
- **Fix.** Refuse a run whose ledger did not exist before it started (check `config.DB_PATH.exists()` before
  `ledger.connect()`) or holds no earlier trial (`ledger.count_trials(con) == 0`), or refuse unless `config.ROOT` is
  the lab's own folder. In any case, run both from `~/coinflip-lab` after the merge.

### S4. H037's card still says "Not run. Status AWAITING_DATA" (text only)

- **Where.** `research/hypotheses/H037-earnings-announcement-premium.md:54-55`.
- **Scenario.** 01e96c7 set `status: CARD`, `null: stock_swap` and the Blocked-on line, but the opening note still
  reads "**Not run.** Status AWAITING_DATA: see 'Blocked on'". The card's hash goes into every trial, and a changed card
  is refused at the lockbox (`qlab/research/runner.py:262`), so after the run this sentence stays wrong for good.
  (01e96c7 also rewrote the twin section's last sentence, which SPEC section 6 did not list. It changes no rule, and
  APPROVED reading 8 covers its intent.)
- **Fix.** If wanted, a one-line text edit in its own commit before the run (for example "Registered 2026-12-04 as
  AWAITING_DATA; unblocked the same day by option A, see 'Blocked on'"). Leaving it is also acceptable, but decide now.

## Notes

- **N1. What the calibration can show.** All six gates must pass. G3 passes about 5% of no-edge rules by
  construction, and G8 rarely passes for random long-only rules, so "at most 5% pass all six" is almost certain. It
  says little about G1 or G5. On made-up markets the 300 rules gave G1 100%, G2 9%, G3 5.3%, G4 88%, G5 12.7%, G8 0.3%,
  all six 0%. Read the per-gate rates in the report: G3 near 5% is the real check of the twins. A high G5 rate in
  2016-2021 is expected for long-only rules in a rising market.
- **N2. The noise test checks less than the card runner.** `stock_noise.py:129-132` refuses only uncommitted research
  code. It does not refuse uncommitted tracked or data files, as `stock_runner.check_repository()` and
  `check_data_committed()` do. Its data fingerprint (`stock_runner.py:178-187`, via `league4.data_fingerprint`) leaves
  out the fund daily files (SPY's returns, which feed G8), the T-bill and VIX files, `components.csv` and `gaps.json`.
  So a resumed run would not notice an uncommitted edit to the member list or gaps, or a changed SPY or T-bill daily
  file, between the stop and the restart. Low risk: those histories do not change in practice, and a committed change
  moves HEAD, which is refused. Fix: call both checks in `stock_noise.run`, skipping the SEC files, and add
  `store.dataset_fingerprint(["SPY", "VIX", "^IRX", ...])` and the two reference files to the stock fingerprint.
- **N3. A smoke run through the command line counts as the result.** `qlab noise-test --stocks --n 2` writes the
  official `research/reports/noise_test_stocks.json` and `.md`, saves rules 0 and 1, and records a NOISE-STOCKS verdict
  row (PASS or FAIL on 2 rules) (`stock_noise.py:186-203`). The full run then adds a second row. This is harmless,
  because the 2 saved rules are deterministic and are reused, but "one verdict row" holds only if nobody smoke-tests
  through the command line. Fix: record only when `n == N_RULES`, or smoke-test with
  `run(n=2, out_dir=<temporary folder>, record=False)`.
- **N4. A crash means `--rerun`, which counts again** (`stock_runner.py:273-276, 294`). I checked this on a made-up
  card (`crash_rerun.py`). After a crash in the second of three neighbours, the ledger holds the baseline and one
  neighbour, the status is unchanged and there is no verdict. A plain re-run is refused. `--rerun` adds a rerun and all
  three neighbours, so G9 counts 6 trials for 4 settings. This never under-counts and matches the fund runner. Know it
  before H037: run it with the Mac plugged in and awake. The look-ahead test alone checks up to 3,000 change points.
- **N5. Rules can see stock names with end dates after 2021.** The 2016-2021 panel holds names such as `FB_20220608`
  and `MRO_20241125`. Rules see them only through name order. RandomStockWindows's pick is uniform whatever the order
  (`noise_rules.py:96, 106-109`). H037 breaks rank ties by name (`earnings_rules.py:124`), and ranks never tie inside a
  month. Harmless now; a future rule must never parse a name.
- **N6. The written trail.** RESEARCH_LOG.md has no entry for the stock gates yet, though APPROVED.md ("What the yes
  covers", item 1) asks for one with the code. PROJECT_STATUS.md still lists H037 as AWAITING_DATA and the ruling as
  waiting. Add both with the merge, and the calibration result after it.
- **N7. When to run.** Neither command checks the market hours (CLAUDE.md: no pipeline runs while the market is open).
  The calibration runs for hours on a panel of 1 to 2 GB, on a 16 GB Mac that already swaps. Start it after the close,
  and keep both runs clear of the stock bot's DECIDE (12:47 Pacific) on a trading day.
- **N8. G10 adds nothing for a batch of one.** If H037 runs alone, `run_fdr(["H037"])` gives q = p, and G3 already
  needs p <= 0.05, so G10 cannot fail. This is the existing design, not this branch.
- **N9. Older issues, not from this branch.**
  - `runner.run_fdr` raises TypeError if a report's twin p was saved as null (`np.isfinite(None)`, `runner.py:221`).
    A stock report whose twins were "not applicable" would hit this.
  - `t_hurdle` is not checked to be 2.0 or 3.0.
  - Promote's new stock guard returns without a word when the card cannot be parsed (`promote.py:146-150`). Promote
    then refuses at the status check and at `cards.find`, so nothing gets through.

## Checked and found sound

- **Data fence.**
  - The panel is built from 2016-01-04 to 2021-12-31. Its keys are those in the top 200 on any of those sessions,
    the same for H037 (start 2017-01-03) and the noise test (start 2016-04-01).
  - Daily bars, corporate actions, sectors, `known` flags, T-bill and fund references are all cut to the panel's
    sessions, and the runner refuses a panel that runs past 2021-12-31.
  - SEC filings that count for a session after the panel's last cut fall outside it and are dropped
    (`news.py:81-89`).
  - The twins' volatility fifths come from the panel alone (60 sessions before each day), cut to the scored days
    (`league4.py:148-150`).
  - H037's predicted sessions beyond the panel give no entry (`earnings_rules.py:67-77`).
  - SPY's excess return for G8 includes dividends (the fund `night` from `exact_daily_returns`).
  - The look-ahead test corrupts the SEC flags of later days (read-ahead 0).
- **Ledger.**
  - The baseline is recorded right after `run_scored` returns, before the evidence or any gate
    (`stock_runner.py:288-298`).
  - Each neighbour is recorded before the next is computed (304-313).
  - G9's counts are read after all of this run's trials (322-325). The verdict and status come after the gates.
  - Kinds, labels, the smoke trials and `--rerun` are as in the fund runner.
  - The noise test records no trial, and one verdict row that is not repeated when a finished run is run again.
- **Gates.**
  - `gates.py` only gains lines (fund text, functions and constants as at 212f73b).
  - Stock G1 is: trades >= 60, `first` == the first scoreable session, `last` == 2021-12-31, no years condition.
  - Stock G5 is: halves equal to `stock_halves` (2016 start: to 2018-12-31 / from 2019-01-01; 2017 start: to
    2019-12-31 / from 2020-01-01), both halves' mean daily excess after costs > 0, share of years up >= 0.55, and a
    finite top-year share <= 0.40. The top-year share is NaN, so a fail, when the years sum to a loss.
  - The other eight gates are produced by the base `pre_lockbox`, one at a time, so they equal the fund gates for the
    same inputs.
  - The runner feeds them correctly. G7: neighbours on the same panel and stretch, with the same flat start. G8:
    `alpha_annual` and `alpha_t` from the stock metrics (Newey-West, same lag rule). G9: the scored stretch's daily
    returns with the family's daily Sharpes. G4: costs doubled. G3: 500 matched twins, seed 3, volatility with history.
- **Calibration.**
  - The calibration uses the same panel builder, cost function, `run_scored` settings and gate function as a card
    run. Its t hurdle of 2.0 equals H037's, and it covers both start years.
  - RandomStockWindows reads only the universe, the "traded by 15:30" flag, its seed and the session's position, and
    picks uniformly.
  - Its candidates differ from the twins' only in "traded by 15:30" against "has a daily bar", which is rare and, if
    anything, favours the twins.
  - On made-up markets its twin p is uniform (N1, S2).
- **Nothing else changes.**
  - The diff does not touch `qlab/live`, `qlab/stockbot`, `config/`, `qlab/strategies`, or the stock engine, rules,
    twins, panel or costs.
  - The fund path differs only by the stock dispatch and the refusal of a fund card with the stock_swap twin. Rendering
    switches only on `engine: stocks`. Promote's guard returns at once for fund cards.
  - The extra `result` key from `run_scored` is ignored by its other callers (league 4's rounds and final, E001,
    R001).
  - The live tick starts through `qlab/cli.py`, whose change is confined to the `noise-test` command (the stock
    branch imports its modules only when `--stocks` is given). From the changed modules the live side calls only
    `promote.frozen_report`, which is unchanged. `tests/test_promoted_frozen.py` passes. The stock bot's fingerprint
    code and D09's rule class are unchanged.
- **Refusals.**
  - Every card field and the committed card, code, tracked tree and data files are checked before anything is
    written to the ledger. An existing baseline is refused before any trial is recorded (after the hypothesis row is
    upserted, as in the fund runner).
  - The tree check ignores untracked files, so the `data/cache` symlink does not block. `code_sha` looks only at the
    research code paths. All the data files checked are tracked under `data/reference`, including
    `data/reference/sec/*`.
- **Resume.**
  - The noise test refuses saved rules of another HEAD, twin count, setting, start date or data fingerprint.
  - Saves are atomic. The first k settings of any n are the same, so a run with a larger n reuses earlier saves.
