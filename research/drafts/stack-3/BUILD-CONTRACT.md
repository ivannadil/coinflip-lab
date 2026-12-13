# Stack 3 (card H044): build contract

The card `research/hypotheses/H044-halloween-five-equity-funds.md` (committed in b7f48dd) is the specification. This
file fixes only the names and interfaces, so a builder and a blind tester can work apart. Where this file and the
card differ, the card wins and the difference is reported.

## Rules for everyone working on Stack 3

- Paper research only. No download, key, network call, push, or change to `config/bots.yaml`, launchd, scheduled
  tasks, `prompts/`, the live bots (`qlab/live`, `qlab/stockbot`, `qlab/optionsbot`, `qlab/stackbot`) or the ledger
  `var/lab.db`.
- **No results.** Nothing may compute, print, store or summarise a return, mean, Sharpe ratio, t-statistic, p-value,
  drawdown or gate verdict of H044, its neighbours or its chance rules on real data. Real-data checks may read only
  dates, the presence of closes, weights and trade counts derived from weights. Made-up panels may be used freely.
- Do not run `qlab research run H044`, `qlab noise-test --h044` or any official noise test. The parent session runs
  them in the live folder after the review.
- Tests that need the lab's real data read `data/cache` through the worktree's symlink, read-only. Never commit
  `data/cache`, and remove the symlink before you finish.
- Run tests from the worktree's root with `~/coinflip-lab/.venv/bin/python -m pytest ...`, so the worktree's `qlab`
  is the one imported. The whole suite takes about 40 minutes. Run your own files, plus the files named below,
  before you finish.
- Commit as the repository's configured author. Never credit an AI in a commit. Write commit messages that say why.

## 1. The strategy: `qlab/strategies/stack3.py`

- `class HalloweenFunds(Strategy)`, with `name = "halloween_funds"`.
  - Parameters and defaults: `funds=("SPY", "DIA", "QQQ", "IWM", "EFA")`, `first_month=11`, `last_month=4`.
  - Unknown parameters are refused by the base class.
- **Validation** raises `ValueError` with a plain message for each of these:
  - `funds` empty, not a list or tuple of strings, or holding a duplicate;
  - a month that is not a whole number from 1 to 12 (bool is not a month).
- `symbols` gives the funds, in the given order.
- `weights(panel) -> (w_night, w_day)`:
  - two DataFrames indexed by `panel.sessions`, columns = the funds;
  - for each session whose New York calendar month is in the season, both frames hold 1/n in every fund, n = the
    number of funds;
  - every other session holds 0;
  - the season runs from `first_month` to `last_month` inclusive, wrapping over the year end when
    `first_month > last_month`. When `first_month == last_month` it is that one month.
- It reads no price, volume or other series; only `panel.sessions`.
- `describe()` and `params` work as on every strategy.
- **Registration.** It is registered in `qlab.strategies.incubator.REGISTRY`, the way stack1 and stack2 are, so that
  `incubator.make("halloween_funds", params)` builds it.
- No `reads_history` and no `null_weights`: the card uses the fund runner's standard path and the time-shift twins.

## 2. The card's noise test: `qlab/research/h044_noise.py`

**Constants.**
- `HYP_ID = "NOISE-H044"`; `STAGE = "noise_test"`; `NAME = "noise_test_h044"`; `CARD_ID = "H044"`.
- `N_RULES = 200`; `N_TWINS = 2000`; `LIMIT = 0.05`.

**`chance_weights(panel, funds, c)`** returns `(w_night, w_day)` as in section 1, for chance rule `c`.
- The years are cut into blocks of twelve calendar months running November to October. Block 0 starts with the first
  November that has a session in the panel.
- Offsets come from `rng = np.random.default_rng([44, c])`: one integer `o_b` per block, uniform on 0..6 inclusive
  (`rng.integers(0, 7)`), drawn in block order. The draw is made for every block that has any session in the panel,
  including a last block that is cut.
- In block b the rule holds the funds (1/n each, both segments) on every session whose month is block month `o_b` to
  `o_b + 5`. Block month 0 is November, 1 is December, ..., 6 is May, ..., 11 is October.
- It holds nothing on every other session, including any session before the first November.

**`run(n=N_RULES, n_twins=N_TWINS, record=True, out_dir=None)`** scores chance rules c = 0 .. n-1.
- **The setup is the card's own.**
  - Strategy and window: the card's baseline, built through `runner.make_strategy` and `runner.scored_panel` with
    the card's benchmarks and `config.VALIDATION_END`.
  - Costs: `CostModel()`.
  - Twins: `stats.shift_twins` with `n_twins`.
- **Each chance rule is judged by these gates.** Use the gate functions' own logic: `gates.py` and the runner's
  evaluation helpers, called as the fund runner calls them, with gates v2.
  - **G1:** at least 60 trades and 10 years.
  - **G2 (v2):** mean excess after costs above 0.
  - **G3:** shift-twin p at most 0.05.
  - **G4:** mean above 0 at doubled costs.
  - **G5:** the fund G5 (development to 2015-12-31 and validation from 2016-01-01 both positive, at least 55% of active
    years positive, no year above 40% of the profit).
  - **G9:** `stats.dsr(x, n_family, fam)` at least 0.95, with `fam` = the `sr_daily` of every non-lockbox trial in
    the card's family (calendar_behavioural) in the ledger, and `n_family` = their count plus 5. The 5 are the card's
    own trials at its counted run.
- A chance rule passes when all six pass. The test passes (`ok`) when the share that passes is at most `LIMIT`.
- **Output.**
  - A dict with `n`, `n_twins`, the pass share of each gate, `passed_all`, `share_all`, `limit`, `ok`, `official`,
    `run_at`, `code_sha`, `data_fingerprint`, `name`, and `rows` (one row per chance rule: its gate passes, never its
    numbers beyond what the gate rows hold).
  - It is written to `research/reports/<name>.json` and `.md`.
- **Official means `n == 200` and `n_twins == 2000`.** Then `name = NAME`, and one ledger verdict row is recorded
  (hyp_id `NOISE-H044`, stage `noise_test`, verdict `PASS` or `FAIL`, the summary as its gates). It is never a trial.
  Any other setting writes `noise_test_h044_n<n>_t<n_twins>` and nothing to the ledger.
- **Refusals,** each a `runner.PipelineError` raised before any work:
  - when it would record: an uncommitted card H044, uncommitted research code (the way `ls_noise` refuses), or a
    ledger that is new or holds no earlier trial (`stock_runner.check_ledger`);
  - always: H044 not in CARD status.
- **CLI.** `qlab noise-test --h044` (with `--n` allowed; `--stocks` and `--twins` refused, as `--ls-stacks` does). It
  prints the summary without `rows` and names the report, like `cmd_noise_ls_stacks`.

## 3. The counted run waits for the noise test

In `qlab/research/runner.py`, `run_prelock` must raise `PipelineError` before anything is recorded for a card whose
`strategy` is `halloween_funds`, unless `research/reports/noise_test_h044.json` exists with `ok` true and `official`
not false. This runs after `check_v2_in_force`, and the message names the report. Every other card is unchanged.

## 4. Expected facts on the real calendar (for tests; dates and counts only)

- Baseline window: 2001-08-27 to 2021-12-31, 5,120 sessions; 2,512 in season.
- First held session: 2001-11-01. Session 2001-10-31 is not held. 2012-10-31 is the last October session of 2012.
- Last full season: held through 2021-04-30; 2021-05-03 is not held. Held again from 2021-11-01 to 2021-12-31.
- Runs of held sessions per fund (trades): 21. For five funds, 105.
- Every fund in the baseline has a close on every session of the window (no zeroed weight).
- Neighbour windows by the runner's rule: EEM added from 2003-04-14; SPY only from 1993-01-29.
