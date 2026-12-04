# The stock gates: the interface (the lab's reading of option A)

Paper trading only. Written 2026-12-04, before any code. The owner's decision and the proposal text are in
`APPROVED.md`; this page turns them into names, inputs and outputs so that one person can build the code and another
can write its tests without reading each other's work. Where this page and `APPROVED.md` disagree, `APPROVED.md` wins
and the disagreement is a bug in this page.

## 1. `qlab/research/gates.py`: additions only

The existing fund functions (`pre_lockbox`, `verdict_pre_lockbox`, `lockbox`, `_g`, `_num`) and every existing
constant keep their text exactly. `git diff` of the file shows added lines only.

### Constants

    STOCK_LAST_PRE_LOCKBOX = "2021-12-31"   # the last NYSE session before LOCKBOX_START (2022-01-01)
    STOCK_SPLITS = {2016: ("2018-12-31", "2019-01-01"),   # year of the first scoreable session ->
                    2017: ("2019-12-31", "2020-01-01")}   # (end of the first half, start of the second half)
    REPLICATION_BAND = (201, 400)

### `stock_halves(first_scoreable) -> ((h1_from, h1_to), (h2_from, h2_to))`

`first_scoreable` is a date (`str` "YYYY-MM-DD", `datetime.date` or `pandas.Timestamp`). The year of that date picks
the split:
- 2016: `((first_scoreable, "2018-12-31"), ("2019-01-01", "2021-12-31"))`
- 2017: `((first_scoreable, "2019-12-31"), ("2020-01-01", "2021-12-31"))`
- any other year: `ValueError` (not covered by the owner's ruling).
All four values are returned as "YYYY-MM-DD" strings.

### `pre_lockbox_stocks(ev, t_hurdle) -> list[dict]`

Returns ten gate dicts in this order: G0, G1, G2, G3, G4, G5, G6, G7, G8, G9. Each dict has exactly the keys of
`_g`: `gate`, `name`, `passed` (True, False or None), `value` (text), `need` (text), `note` (text).

The stock evidence `ev`:

| Key | Contents |
|---|---|
| `ev["first_scoreable"]` | "YYYY-MM-DD": the rule's first scoreable session (the card's `scored_pre_lockbox[0]`) |
| `ev["metrics"]` | the scored stretch's summary from `qlab.stocks.metrics.summarize`, plus `sr_daily`; the gates read `trades`, `first`, `last`, `years`, `mean_excess_annual`, `t_hac`, `share_positive_years`, `top_year_share_of_pnl` |
| `ev["leak"]` | `{"ok": bool, "dates_tested": int, "failures": [str, ...]}` (more keys allowed) |
| `ev["twins"]` | `{"p_value": float, "kind": str, ...}` |
| `ev["cost_stress"]` | `{"mean_excess_annual": float}` at double costs |
| `ev["slices"]["first_half"]`, `["second_half"]` | each `{"from", "to"` (the nominal dates from `stock_halves`)`, "first", "last"` (the first and last session inside)`, "mean_excess_annual", ...}` |
| `ev["slices"]["post_publication"]` | a slice dict with `mean_excess_annual`, `years`, `t_hac`, or `None` |
| `ev["neighbours"]` | list of `{"label": str, "mean_excess_annual": float, ...}` |
| `ev["alpha"]` | `{"alpha_annual": float, "alpha_t": float, "betas": [float], "benchmarks": ["SPY"]}` |
| `ev["dsr"]` | `{"family": float, "n_family": int, "lab": float, "n_lab": int}` |

**G1 (stocks), "Enough history (stocks)".** Passes when all three hold:
- `metrics["trades"] >= MIN_TRADES` (60);
- `metrics["first"] == ev["first_scoreable"]` (the stretch starts at the first scoreable session);
- `metrics["last"] == STOCK_LAST_PRE_LOCKBOX` (it runs to the last session before the lockbox).
There is no years condition. A missing key fails the gate (it never raises).

**G5 (stocks), "Stable through time (stocks)".** Passes when all of these hold:
- `(first_half["from"], first_half["to"]), (second_half["from"], second_half["to"]) == stock_halves(ev["first_scoreable"])`
  (the halves are the fixed ones; if `stock_halves` raises, G5 fails);
- `first_half["mean_excess_annual"] > 0` and `second_half["mean_excess_annual"] > 0` (a half without that key fails);
- `metrics["share_positive_years"] >= MIN_POSITIVE_YEARS` (0.55; None or NaN fails);
- `metrics["top_year_share_of_pnl"]` is a finite number `<= MAX_TOP_YEAR_SHARE` (0.40; None or NaN fails).

**G0, G2, G3, G4, G6, G7, G8, G9** are the fund gates, unchanged. For the same inputs each of these dicts is equal
(`==`) to the one `pre_lockbox` returns for a fund-shaped `ev` holding the same `leak`, `metrics`, `twins`,
`cost_stress`, `slices["post_publication"]`, `neighbours`, `alpha` and `dsr`. (Building a fund-shaped copy and
calling `pre_lockbox` on it, then swapping in the stock G1 and G5, is one way to guarantee this.)

The verdict is the existing `verdict_pre_lockbox(gates)`, unchanged: nothing failed gives
PASSED_GATES_PENDING_FDR, G1 alone gives INSUFFICIENT_DATA, anything else REJECTED. G10 is the existing batch check
(`runner.run_fdr`), unchanged.

### `replication_stocks(ev) -> list[dict]` and `verdict_replication(gates) -> str`

For the one look on ranks 201 to 400 after a stock card's lockbox. Three gate dicts, in order:
- **R1 "Makes money after costs on ranks 201-400"**: `ev["metrics"]["mean_excess_annual"] > 0`.
- **R2 "Beats its coin-flip twins on ranks 201-400"**: `ev["twins"]["p_value"] <= TWIN_P` (0.05); None or NaN fails.
- **R3 "The rule unchanged since its lockbox look"**: `ev["card_sha"] == ev["lockbox_card_sha"]` (both non-empty).
`verdict_replication` gives "PASSED_REPLICATION" when all three pass, else "FAILED_REPLICATION". Nothing runs this
look yet; it waits for the owner's yes to a lockbox look.

## 2. `qlab/research/cards.py`

`NULL_KINDS` gains `"stock_swap"`. Nothing else changes.

## 3. `qlab/research/promote.py`: the replication rule

In `promote()`, before anything else is checked or written, a card whose `engine` is `"stocks"` is refused with
`PipelineError` unless the ledger's status for it is `PASSED_REPLICATION` and `ledger.latest_verdict(con, hyp_id,
"replication")` exists with verdict `PASSED_REPLICATION`. The message says that a stock card is never promoted on the
top 200 alone. Even then it is refused for now with a message that a stock card has no promotion path yet (the stock
bot's config changes only on the owner's yes). Fund cards behave exactly as before.

## 4. The counted runner for stock cards

`qlab research run H0xx` keeps working for fund cards exactly as before. For a card whose `engine` is `"stocks"`,
`runner.run_prelock` hands over to `qlab.research.stock_runner.run_prelock(hyp_id, rerun=False, n_twins=500)`.
`runner.run_lockbox` and `runner.refresh_derived` refuse a stock card with `PipelineError` (no stock lockbox path
exists yet). A fund card whose twin field is `stock_swap` is refused.

The stock runner refuses, with `PipelineError`, unless:
- the card's status is CARD, the card is committed, `engine: stocks`, `null: stock_swap`, `universe: top200`,
  `replication_universe: ranks201-400`, `benchmarks` is `[SPY]`, and `scored_pre_lockbox` is
  `[first_scoreable, "2021-12-31"]` with `first_scoreable` an exchange session whose year `stock_halves` accepts;
- the research code is committed (`cards.code_sha()` has no `-dirty`), and no tracked file in the repository has an
  uncommitted change (`git status --porcelain --untracked-files=no` is empty);
- the corporate-action corrections, the top-200 table, the measured spreads and the SEC files are committed;
- the hypothesis has no baseline yet, unless `rerun` is set (a rerun is counted as a trial, as for funds).

What it does, in order:
1. Builds one stock panel from history 2016-01-04 to `STOCK_LAST_PRE_LOCKBOX`, never later; attaches the SEC filing
   flags (`qlab.stocks.news.attach`).
2. Makes the rule from the card's `strategy` and `params` (H037's class is `qlab.stocks.earnings_rules.
   PredictedEarningsWindow`; league 4's registry is not changed).
3. Runs the baseline with `league4.run_scored` scored from `first_scoreable`: measured costs (conventions 1.4), the
   double-cost run, 500 stock-swap twins matched on volatility measured with history (conventions 1.7), seed 3, and
   the look-ahead test. Records the trial in the ledger (kind `baseline`, or `rerun`) as soon as the numbers exist,
   before any gate is computed.
4. Runs each declared neighbour on the same panel and stretch, metrics only (as the fund runner does), and records
   each as a trial (kind `neighbour`, the card's label).
5. Builds `ev` as in section 1: the halves from `gates.stock_halves(first_scoreable)`; the post-publication slice as
   the fund runner does (from the card's `post_publication_from`, if it is at least a year before 2021-12-31); alpha
   and beta against SPY from the stock metrics; the deflated Sharpe with the family's and the lab's trial counts read
   after this run's trials are recorded; and, as the fund runner, the bootstrap ranges, the one-year drawdown ranges
   and the probabilistic Sharpe.
6. `gates.pre_lockbox_stocks`, then `gates.verdict_pre_lockbox`; records the verdict (stage `pre_lockbox`) and the
   status.
7. Writes `research/reports/<id>/prelock.json` with the same top-level keys as a fund report (so `runner.run_fdr`
   works on it unchanged), `prelock.md` in plain words, and the daily results as `prelock_daily.csv`.

## 5. The stock noise test

`qlab noise-test --stocks [--n 200] [--twins 100]`. Plain `qlab noise-test` is unchanged.

**The no-edge rule** `qlab.stocks.noise_rules.RandomStockWindows` (a `StockStrategy`, never in a registry a card or a
bot can name). Parameters: `seed`, `windows_per_year`, `hold_max`, `places`, `bar_minutes` (30). The windows are
placed uniformly over the sessions: for the session at position d of the panel, a generator made from `(seed, d)`
alone (`numpy.random.default_rng([seed, d])`) draws how many windows start that session (Poisson with mean
`windows_per_year / 252`) and, for each, a holding length uniform in 1 to `hold_max` sessions and a number u uniform
in [0, 1). So the windows depend on nothing but the seed and the session's position. At the close of a window's start
session d the rule buys the key at position floor(u x n) among the n keys that are in the universe that day, have
traded by 15:30 and are not held, ordered by key name (windows starting the same session are filled one after
another); it sells at the close of d plus the holding length. Each holding is 1 / `places` of capital; when all places
are taken the window is skipped. It reads no price, return or volume beyond "traded by 15:30" and the universe; it
passes the look-ahead test, and its weights do not change when every return in the panel is changed while the
universe and the trading flags stay the same.

**The 200 rules.** Drawn with `numpy.random.default_rng(0)`, fixed before the run: `windows_per_year` a whole number
uniform in 60 to 600, `hold_max` uniform in 1 to 20, `places` uniform among 10, 20 and 40, `seed` uniform below 10^9.
Rule i is scored from 2016-04-01 when i is even and from 2017-01-03 when i is odd.

**Each rule**: one shared panel (history 2016-01-04 to 2021-12-31, top 200, 30-minute bars); `league4.run_scored`
with measured costs, the double-cost run, 100 stock-swap twins matched on volatility with history (seed i), no
look-ahead test. Its `ev` goes through `gates.pre_lockbox_stocks` with `t_hurdle = T_REPLICATION` (2.0), and the
gates that need no card are read: G1, G2, G3, G4, G5, G8. A rule "passes" when all six pass.

**Result**: the share of the 200 that pass, the pass rate of each gate, the limit 0.05 and ok. Written to
`research/reports/noise_test_stocks.json` and `.md` with each rule's row. Each finished rule is saved as it ends, so a
run stopped by a reboot continues where it stopped. The run refuses uncommitted research code and records the code
commit. The result is recorded in the ledger as one verdict row (`hyp_id` "NOISE-STOCKS", stage `noise_test`,
verdict PASS or FAIL, the summary as its gates), never as trials.

## 6. H037's card

After the code above is committed and tested, in its own commit and before any run: `null: stock_swap` (was `custom`,
see its "Coin-flip twin" section), `status: CARD` (was AWAITING_DATA), and the "Blocked on" note replaced by one line
saying the owner ruled option A on 2026-12-04 (`research/drafts/stock-gates/APPROVED.md`). Nothing else on the card
changes.
