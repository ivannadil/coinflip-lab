# Loop v2: the build spec (2026-12-16)

PAPER research only. This spec turns `PLAN.md` into code. The owner's go-ahead is in `APPROVED.md`. Builders build from
this file. Blind testers write tests from this file alone. Reviewers check the build against this file.

## 0. Rules for everyone (they outrank anything below)

- **The constitution in `CLAUDE.md` binds you.** Paper only. Never read `.env`, print a key, push, or add a remote.
- **No gate changes.**
  - Do not edit `qlab/research/gates.py`.
  - Do not change any threshold, cost, slice date, noise test or lockbox rule.
  - Nothing in this build may make a card pass that would otherwise fail. It may only stop a run before it starts.
- **Never touch the live side.**
  - Do not edit `qlab/live/`, `qlab/execution/`, `qlab/portfolio/`, `qlab/notify/`, `qlab/reports/`, `qlab/stockbot/`,
    `qlab/optionsbot/`, `qlab/stackbot/`, `config/`, `ops/` or `.claude/`.
  - Never open a bot's ledger for writing and never take a bot's lock. Only use the read-only openers that exist:
    the options bot's `Ledger(path, readonly=True)`, the stack bot's `bot.status(...)` or its readonly `Ledger`, and the
    stock bot's `StockBot(..., readonly=True)`.
- **The research ledger is read-only here.**
  - `var/lab.db` is never opened for writing by anything in this build. Use `sqlite3.connect('file:...?mode=ro',
    uri=True)`, as `qlab/research/memory.py::_ro` does.
  - The one exception is not part of this build: `qlab research run` keeps writing the ledger as it always has. The
    refusal in part C happens before it opens the ledger for writing.
- **No real returns of a card's rule.** The power check (part B) must never compute a card's returns on real market data.
- **Work only in your own worktree and on your own files** (the "Owns" lists below). One writer per file.
- **Run Python as `/Users/ishanv/coinflip-lab/.venv/bin/python` from your worktree's root.** Check once that
  `python -c "import qlab; print(qlab.__file__)"` prints your worktree's path.
  - The live data cache is linked at `data/cache`. Treat it as read-only.
  - The ledger has a read-only copy (taken 2026-12-16) for smoke checks and fixtures:
    `/private/tmp/claude-501/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/scratchpad/verify/lab-copy.db`.
    Never use `/Users/ishanv/coinflip-lab/var/lab.db` itself.
- **Keep the machine usable.**
  - Run only your own tests while building. The full suite (about 4,500 tests, about 40 minutes) is run once, by the
    lead, at the end.
  - Keep at least 2 GB free on disk. Delete the `pytest-*` folders your own runs leave in the system temp folder
    before you finish.
- **Commit to your own branch with a message that says why.**
  - Author: `Ishan Vannadil <ishanvannadil2008@gmail.com>` (already configured).
  - Never mention Claude or AI in a commit message.
- **Plain words** in every message, report line and doc: short sentences, terms defined on first use, PAPER labels.
- **Before you finish, tick `research/memory/build-lessons.md`** (it is added before the build starts). Say which items
  applied and how you met them.

Shared constants live in `qlab/research/budget.py`. It is in the base commit, with its numbers already set. Import them;
never copy a number.

## Part A: the failure memory and the scorecard (builder A)

**Owns:**
- `qlab/research/failures.py` (new)
- the `memory` command in `qlab/research/memory.py` (new actions only)
- the `research status` block in `qlab/cli.py` (the registry writer only)
- `tests/test_failures_build.py`
- a test fixture extracted from the ledger copy, if you need one: `tests/fixtures/loop_v2_failed_cards.json`

### A1. `failures.classify(con) -> list[dict]`

**What it reads and returns.**
- Every hypothesis whose status is `REJECTED` or `FAILED_FINAL`, read from an open read-only connection to a research
  ledger.
- It returns one dict per card, in the order of the card's `created_at` and then its id.
- **The rules are exactly those of `research/drafts/loop-v2/classify_failures.py`.** That script is the reference.
  Port it; do not reinvent it.

**Fields of each dict.**
- `id`, `family`, `status`
- `where`: one of `"backtest"`, `"held-back years"`, `"fresh stocks"`
- `look`: the stage text, for example `"pre-lockbox gates"` or `"league round 1 (2016-19)"`
- `group`: one of `"no_edge"`, `"costs"`, `"twins"`, `"power"`, `"market"`, `"g9"`, `"other"`
- `group_words`: in plain words. Use exactly these strings:
  - `"no edge at all"`
  - `"costs ate a clear edge"`
  - `"no better than its coin-flip twins"`
  - `"too little data to tell"`
  - `"mostly market exposure"`
  - `"G9's trial count alone"`
  - `"other"`
- `net`, `gross`, `t_gross`, `net2x`, `t`, `hurdle`, `twin_p`, `twins_fail`, `alpha_t`, `dsr`, `n_fam`, `years`,
  `years_needed`, `near_miss`, `failed`

**Required result on the ledger copy of 2026-12-16.**
- Counts: no_edge 23, costs 6, twins 28, power 8, market 1, g9 1.
- Where: backtest 62, held-back years 4, fresh stocks 1.
- Each card's group must equal the `why (fixed order)` column of `research/drafts/loop-v2/failures.csv`. The labels map
  as follows: `no signal` is `no_edge`, and `G9` is `g9`.
- A test must prove this from a committed fixture. Extract the fixture from the ledger copy: the rows the function
  reads, for those 67 cards and nothing else.

**Edge cases.**
- A card whose numbers cannot be read gets `group: "other"` with a `note`. It must not crash.

### A2. G9's bar per family

**`failures.g9_bar(sessions: int, n_trials: int, family_sharpes: list[float]) -> float`**
- Returns the smallest annual Sharpe whose deflated Sharpe ratio reaches 0.95, for normal returns.
- Use the lab's own `qlab.backtest.stats.expected_max_sharpe`, with the variance equal to the larger of
  `1/(sessions-1)` and the sample variance of `family_sharpes`.
- The bar is `(emax + Phi^-1(0.95)/sqrt(sessions-1)) * sqrt(252)`.
- This is the same method as `research/drafts/loop-v2/g9_bars.py`.

**`failures.family_bars(con, windows=None) -> list[dict]`**
- One row per family that has trials, plus `"(a new family)"`.
- Each row holds the trials so far, the number of cards, and the bar for a new card (its own five trials added) on each
  window.
- The default windows are `{"stocks 5y": 1259, "funds 20y": 5040, "funds 29y": 7270}`.
- On the 2026-12-16 copy, liquidity_provision's bar on funds 29y is 2.24, and a new family's is 0.53, each within 0.01.

### A3. The commands

All of them are read-only, and each takes `--ledger PATH`, which defaults to `config.DB_PATH`.

**`qlab memory failures [--since YYYY-MM-DD] [--ledger PATH]`**
- First, the counts by group and by where, in plain words.
- Then one line per card: id, family, where, group words, and its key numbers.
- With `--since`, only cards whose last status change is on or after that date are listed. The counts stay all-time,
  and the output says so.

**`qlab memory families [--ledger PATH]`**
- The table from A2, plus each family's one-line definition from `research/memory/families.yaml` when that file
  exists. Part C writes that file; tolerate its absence.

**`qlab memory scorecard [--since YYYY-MM-DD] [--ledger PATH] [--write PATH]`**
- One page of Markdown, on standard output, or to PATH with `--write`.
- `--since` defaults to 7 days before today.
- **The sections, in this order. Each one says "none" when empty.**
  1. **"Since <date>"**: each card decided since then, with its id, group words, where, and the near miss if any.
  2. **"All weeks"**: counts by group and by where.
  3. **"G9's bar for a new card"**: the A2 table, for the funds 20y and stocks 5y windows only.
  4. **"Ideas the power check refused"**: the entries of `research/memory/not-judgeable.yaml` (part B's file) dated
     since `--since`, with the total. If the file is missing, say so.
  5. **"Live checkpoints"**: from `research/bank/checkpoints.yaml` (part D's file), each bot with its next checkpoint
     session and date, flagged when it is within the next 10 sessions. If the file is missing, say so.
  6. **"Critic flags without an answer"**: every lesson in `research/memory/lessons.yaml` whose text starts with
     `"Weekly critic:"`, where no later lesson for the same id has text starting with `"Answer:"`.
- It must run on a ledger with no failed cards, and with any of the three files missing.

### A4. The registry shows why

`qlab research status` adds a column, `Why (group)`. It shows the group words for each failed card, and is empty for the
others. The rest of the page stays exactly as it is now.
- Any test that pins the registry's text must be updated to the new column. Say which tests you changed and why.

## Part B: the power check (builder B)

**Owns:**
- `qlab/research/power.py` (new)
- `research/memory/not-judgeable.yaml` (new; its content is `refused: []`)
- `tests/test_power_build.py`

**The command.** `qlab power CARD [--edge PCT] [--sims N] [--seed S] [--ledger PATH] [--refuse]`
- `CARD` is a path to a card file, which may be a draft that is not committed yet.
- `qlab/cli.py` is not yours. The lead adds `"power"` to the module loop there. Your module exposes `register(sub)`, as
  `critic.py` does.

### B1. `power.check(card, edge_annual, sims=200, seed=0, ledger=None) -> dict`

**What it answers.** If the card's edge were real and of size `edge_annual`, how often would the card pass G2, G3 and
G9 on the lab's data?
- `edge_annual` is the extra return a year that the rule's timing earns over its coin-flip twins, after the lab's
  costs, as a fraction (0.02 means 2% a year).
- It is the card writer's honest conversion of the literature's figure. It is never a lab result.

**Scope: fund cards.** That means `engine` is not `stocks`, and the twin kind (`null`) is one of `shift`, `custom` or
`paired_night_day`.

**The method, on synthetic data only.**
1. **Window.** Build the card's panel exactly as the runner would: `runner.make_strategy`, `runner.scored_panel` with
   `config.VALIDATION_END`, and the card's benchmarks.
2. **Synthetic sessions.**
   - Each simulation makes a synthetic panel on the same sessions (dates) and symbols.
   - It resamples whole sessions, with both segments and every symbol together, from the window. It uses a stationary
     block bootstrap with a mean block of 10 sessions (`qlab.backtest.stats.stationary_bootstrap_indices`).
   - It rebuilds prices from the resampled returns, starting at the real first prices.
   - Inputs that are not prices of the traded symbols stay real: the calendar, VIX, rates and event dates.
   - This keeps volatility, fat tails and how the funds move together. It breaks any real link between dates and returns.
3. **Positions.** The card's own strategy computes its weights on the synthetic panel.
4. **The planted edge.**
   - Add the edge to the synthetic segment returns of exactly the segments the rule holds, in proportion to the absolute
     weight held.
   - Scale it so that the rule's expected extra P&L is `edge_annual` a year.
   - Do this after the positions are computed. The rule never sees the planted edge.
5. **Score.** Run the lab's own engine on the planted synthetic panel, with the card's positions and the lab's costs.
   Then compute, on these synthetic results only:
   - G2, under the card's own gate set: v1 needs a mean above 0 and `t_hac` at or above the card's `t_hurdle`; v2 needs
     only a mean above 0.
   - G3: twins p of 0.05 or less, with the card's own twin kind through `runner.twins`, using 400 twins for speed.
   - G9: `stats.dsr(x, n_family, family_sharpes)` of 0.95 or more.
     - `n_family` is the family's trials in the ledger (`ledger.count_trials`), plus 1, plus the card's number of
       neighbours.
     - `family_sharpes` is the family's recorded `sr_daily` values (`ledger.family_trials`).
     - The ledger is read-only. Use `--ledger` or `config.DB_PATH`.
   - G1's trade count and years, as the gate reads them.

**What it returns.**
- `p_g2`, `p_g3`, `p_g9`, and `p_all`, which is the share of simulations passing all three together.
- `g1_ok`, which uses the median trade count.
- `sims`, `seed`, `edge_annual`, `family`, `n_family`, `window` (the first and last session), `gates_version`.
- `method`: one plain sentence.
- `threshold`: `budget.POWER_MIN`.
- `verdict`: `"judgeable"` when `p_all >= budget.POWER_MIN` and `g1_ok`, otherwise `"not_judgeable"`.
- It must be deterministic for a given seed.

**Stock and long-short cards** (`engine: stocks`, or a stock twin kind) are not simulated. `check` gives an analytic G9
answer instead:
- It needs the published Sharpe ratio after costs, `sharpe_annual`.
- `p_g9 = Phi((sharpe_annual - bar) * sqrt(years))`, where `bar` is A2's method on the card's own window and family.
  Implement the bar inside `power.py`, or import it from `failures.py` if that file exists. Do not wait for part A.
- `p_g2` and `p_g3` are `None`, and `p_all = p_g9`. The method says plainly that G2 and G3 were not simulated.

**Refusals.** It raises `ValueError` with a plain message when the edge is missing, the card cannot be read, or the
engine is unknown.

### B2. The guard: never the card's real returns

Tests must prove that, during `check`, the engine never runs the card's positions on the real panel:
- Patch the engine entry point, or the panel-building functions, so that a backtest on a panel whose returns equal the
  real window's returns raises.
- Show that the planted P&L uses only synthetic returns.

`power.py` must not import the report or ledger writers.

### B3. Calibration: the check is checked

- **A closed-form case.** One synthetic asset with iid normal day and night returns; a fixed on/off pattern; a planted
  edge. The simulated `p_g2` must be within 0.10 of the normal-theory value Φ(mean·√years/σ − hurdle), at three edge
  sizes. Build this with the module's own simulation core, not a copy.
- **Zero edge.** On a real fund card (H044's card file is fine, as a read-only input), `p_all` must be at most 0.10.
- **A large edge.** The same card with a large edge (for example 30% a year) must give `p_all` of at least 0.90.
- **Speed.** Keep the tests under about 3 minutes in total. Use few simulations in tests (20 to 40), and say so.

### B4. The register of refused ideas

`qlab power CARD --refuse` appends an entry to `research/memory/not-judgeable.yaml` when the verdict is
`not_judgeable`:
- the fields are `date`, `card` (path), `title`, `family`, `edge_annual`, `p_all`, `p_g2`, `p_g3`, `p_g9`, `reason`
  and `code_sha`;
- it writes nothing when the card is judgeable, and says so;
- the register is append-only. An entry is an idea, not a trial, and nothing is written to the ledger.

## Part C: the family budget and the card checks (builder C)

**Owns:**
- `qlab/research/budget.py` (fill in the functions; keep its constants as they are)
- `research/memory/families.yaml` (new)
- `qlab/research/cards.py`
- the refusal hook in `qlab/research/runner.py` (`run_prelock` only, before anything is written)
- `tests/test_budget_build.py`

### C1. `research/memory/families.yaml`

```yaml
families:
  - id: liquidity_provision
    means: <one plain line>
  - ...
```

- List the lab's 18 families, which are every distinct `family` in the ledger copy's `hypotheses` table.
- Write each one-line meaning from the cards in `research/hypotheses/` and the drafts. Add no new family.

### C2. Card checks (`cards.parse`), for new cards only

- **Which cards are grandfathered.** Every card file in `research/hypotheses/` as of this spec: ids H001 to H044. Their
  ids are frozen in `budget.GRANDFATHERED_IDS`. They are judged exactly as before. Every other card must meet the rules
  below, and must still meet every rule that exists today.
- **`family` must be in `families.yaml`.** The only exception is a card with
  `new_family: {reason: <text>, checked_by: <who>}`. Both keys must be non-empty. The family is then accepted, and
  `cards.new_family(card)` returns the reason.
- **The card must have a `power:` block.**
  - It needs `checked_on` (a date), `sims` (int), `p_all` (number, 0 to 1), `verdict` (`judgeable` or
    `not_judgeable`) and `source` (the literature note).
  - It also needs either `edge_annual` (fund cards) or `sharpe_annual` (stock cards).
- **The error text** for a missing or invalid field names the field and points to `research/drafts/loop-v2/PLAN.md`.

### C3. The refusal before a run (`runner.run_prelock`)

This applies only to cards that are not grandfathered, and only on a first run. A rerun with `rerun=True` of a card
already in the ledger is never refused by this part.

A run is refused, with `PipelineError` and a plain reason, and **before anything is written to the ledger**, when:
1. the card's `power.verdict` is not `judgeable`, or its `p_all` is below `budget.POWER_MIN`;
2. its family already has `budget.FAMILY_CARDS_PER_MONTH` (2) or more other hypotheses whose ledger `created_at`
   falls in the same calendar month as now. Use the ledger's own timestamps, in UTC as stored.

Count with a read-only query on the ledger, before the runner's write connection opens. If the runner's structure
makes that impossible, refuse before the first `INSERT`, and say how.

Grandfathered cards and reruns go through exactly as today. A test must prove it with H044's card and a temporary
ledger.

### C4. `budget.py` functions

- `families(root=None) -> dict[str, str]`
- `check_family(meta) -> None`, which raises `ValueError`
- `check_power_block(meta) -> None`, which raises `ValueError`
- `cards_this_month(con, family, now=None, exclude=None) -> int`
- `refusal(card, con, now=None, rerun=False) -> str | None`, which returns the reason, or None to go on

## Part D: the critic reads every live bot; checkpoints in D09's form (builder D)

**Owns:**
- `qlab/research/critic.py`
- `research/bank/H004-forward-test.md`, `research/bank/H007-forward-test.md` and `research/bank/H043-forward-test.md`
  (all new)
- `research/bank/checkpoints.yaml` (new)
- `tests/test_critic_v2_build.py`

### D1. More rows in `critic.review`

**The options bot (O01 and O02 baselines).**
- Read with the options bot's own `Ledger(path, readonly=True)`, at its live path (see `qlab/optionsbot/`). Nothing is
  written.
- Each row: cycles closed, the sum of its cycle leads over its delta-matched control, and the card's noise per cycle if
  the bot's config states it.
- It also shows any kill rule (A, C, K, X, E, F) that is flagged, and the forward-test checkpoint state.
- Say "no cycles yet" when there are none.

**The stack bot.**
- Read with `qlab.stackbot.bot.status(full=True)` (read-only by its own docstring), or its readonly `Ledger`.
- The row: sessions booked, the result since the start against its control, any kill-level warning, and the
  twelve-month notice.
- Say "not started" when it has no booked session.

**For every bot.**
- If a bot's ledger is absent or cannot be read, the row says so, and the other rows still appear.
- `qlab critic` without `--write` prints the rows. Its current fund and D09 rows are unchanged.

### D2. Checkpoints (`research/bank/checkpoints.yaml`)

```yaml
# Fixed 2026-12-16 from each bot's backtest and its written plan only; no live result was used.
bots:
  - id: D09
    plan: research/bank/D09-forward-test.md
    first_live_session: '2026-11-30'
    look_every: 252
    proven_p: 0.005
  - id: h004_month_end_rebalancing_flow_v1
    plan: research/bank/H004-forward-test.md
    first_live_session: <the first session after promotion, from the fund monitor's own start date>
    look_every: 252
    proven_p: 0.005
  - id: h007_month_end_treasuries_tlt_v1
    ...
  - id: stackbot_H043
    plan: research/bank/H043-forward-test.md
    first_live_session: '2026-12-16'
    look_every: 252
    proven_p: null        # no live twins: it can never be put to the owner as "proven"
  - id: O01
    plan: docs/OPTIONS-BOT.md   # its rule F already holds its checkpoints
  - id: O02
    plan: docs/OPTIONS-BOT.md
```

- `critic.checkpoints(today=None) -> list[dict]` reads this file. For each bot it gives the sessions so far, the next
  checkpoint's session number, and the session-count date of that checkpoint, using the exchange calendar in
  `qlab/cal`.
- When a bot is at a checkpoint, the critic's line reads: "checkpoint N reached: the written plan asks the owner to
  decide; nothing changes by itself".

### D3. The three new plans

`research/bank/H004-forward-test.md`, `research/bank/H007-forward-test.md` and `research/bank/H043-forward-test.md`
are copied **mechanically** from `research/bank/D09-forward-test.md`:
- the same headings, and the same "What would change the label" and "What would not change anything" sections;
- the same p bar of 0.005, and looks every 252 sessions;
- D09's lines that do not apply are dropped, each with a note saying why. Examples: E001, a fresh-stocks test the fund
  bots have no equivalent of; rule F's spreads.

**For H004 and H007.**
- "Proven" means a checkpoint finds the live twins p-value (the fund monitor's time-shifted twins) at or below 0.005.
- "Retire" means either:
  - a kill rule suspends the bot and the owner does not restart it; or
  - two checkpoints in a row find the live record below the median of its twins.

**For the stack bot (H043, REJECTED).**
- There is no "Proven": it has no live twins, and its card stays rejected whatever its record shows.
- "Retire" uses only the rules its own docs already state: the kill levels, and the twelve-month notice.

**Every plan says, in its first paragraph:**
- it was written on 2026-12-16;
- it was copied from D09's plan;
- no live result was used, although H004 and H007 had about 17 live sessions then;
- the label stays as it is "until the owner decides otherwise";
- a checkpoint only asks the owner.

### D4. Lessons: no duplicates; answers count

- `critic.write` adds a lesson for a flagged bot only if the most recent `"Weekly critic:"` lesson for that id does not
  have the same text.
- An answer is a lesson for the same id whose text starts with `"Answer:"`. Anyone records one with
  `qlab memory lesson ID "Answer: ..." --source ...`, which already exists.
- Document both in the module docstring.

## Part E: the lead's own work (not a builder's)

- `qlab/cli.py`: add `"power"` to the module loop.
- `prompts/weekly-research.md`:
  - Step 1 reads `qlab memory scorecard`.
  - Step 3: the critic now covers every bot, and each flag gets an `Answer:` lesson.
  - Step 5 rules:
    - run `qlab power` on each draft card;
    - record refusals with `--refuse`;
    - put the `power:` block in the card;
    - use a family from the list, or a `new_family` reason the reviewer checks;
    - at most 2 cards per family a month;
    - each card names the failure group it is most at risk of.
  - Step 8 copies the scorecard into the week's write-up.
- `research/memory/build-lessons.md` and its pointer in `CLAUDE.md`.
- `docs/IMPROVEMENT-LOOP.md` and `research/memory/README.md`.
- Merging every part into `loop-v2` and running the whole suite once.
- The fast-forward into the live folder, with the bot locks held.

## Tests

- **Each builder** writes their own tests: one module each, named above.
- **The blind testers** write `tests/test_loopv2_blind_<part>.py` from this spec alone, and never read a builder's
  code.
- **When a blind test and the build disagree,** the lead decides whether the spec is ambiguous, the build is wrong, or
  the test is wrong, and writes the answer into this file under "Answers".

## Answers

Written by the lead during the build (2026-12-16, evening). Each one says what was open or wrong, who found it, and what
the build does now. None of them changes a gate.

1. **The power check's made-up prices replayed a price rule's real result** (B1 step 2; found by builder B).
   - Blocks of ten real sessions keep the order of moves inside each block, and with it the pattern a price rule trades.
   - On H017's window (a Bollinger band rule), draws with no planted edge beat the coin-flip twins in about 24 of 30,
     close to its counted run. Section 0 forbids that.
   - Now: for a rule whose positions depend on the prices, each segment's move also gets a random sign around its
     fund's mean, the same sign for every fund in the segment. Sizes, calm and wild stretches, fat tails and how the
     funds move together stay. The next move's direction no longer follows from the past.
2. **The made-up prices also kept the real night-versus-day premium** (found by the lead).
   - Resampling whole sessions keeps each segment's real mean. A night/day card (H001, H012), whose twins compare held
     nights with the days not held, then found the real overnight premium in every draw.
   - At zero planted edge, H001 passed its twins test in 35 of 40 draws, and H012 in 25 of 40.
   - Now: in every draw, each fund's nights and days get one shared mean in the gate's terms (after the T-bill interest
     the engine books on nights). The session's drift is kept.
   - After the fix, H001 at zero edge passed its twins test in 2 of 100 draws (22 of 400 over ten seeds), and H012
     in 1 of 40, as a coin flip should. H001 then needs about 10% a year to be judgeable (p_all 0.675 at 10%, 0.025
     at 5%): it trades every session, and the lab's costs take a large share of a small overnight edge.
3. **Stock cards could never be judged** (B1's verdict rule; found by builder B).
   - The verdict needs `g1_ok`, which a stock card's analytic answer cannot give, so the strict reading refused every
     stock card forever.
   - PLAN.md item 2, which the owner approved, gives stock cards "the G9 bar alone".
   - Now: a stock or long-short card is judgeable when `p_g9` is at least `POWER_MIN`. G1, G2 and G3 are not
     simulated for it, the method says so, and its counted run still applies every gate.
4. **`qlab research run` recorded a new card before the refusal** (C3; found by builder C).
   - `cli._register()` wrote a ledger row for every card file before any run. A refused card still got a row, and three
     new cards of one family registered together refused each other for the whole month.
   - Now (lead, `cli.py`): a new card that is not in the ledger is recorded only by its first run, after the budget
     check. The registry lists such cards under its table as waiting.
   - With no ledger at all, the command used to make an empty one before the check; a new card is now checked against
     the ledger as it stood before, so it is refused (build lesson 3).
   - Tests: three new cards of one family through the command line give two runs and one refusal, and the refused card
     has no row in any table (`tests/test_loopv2_lead.py`).
5. **Which rows count toward a family's month** (C3).
   - Every `hypotheses` row of the family whose `created_at` falls in the month: league (D), bank (R) and options (O)
     rows included, and grandfathered cards too.
   - On the ledger copy, December 2026 already holds 3 forecast_combination rows and 4 volatility_risk_premium rows, so
     neither family can take a new card before January.
6. **What counts as a rerun** (C3; builder C, read strictly). Only a card that already has a `baseline` or `rerun`
   trial in the ledger. The `--rerun` flag alone never skips the rules.
7. **How checkpoint sessions are counted** (A3, D2).
   - A bot's first live session is session 1, and today counts when it is a session, as the options bot's rule F counts.
     D09's first checkpoint is then 2027-11-30, one session before its plan's "around 2027-12-01".
   - The scorecard takes its checkpoints from the critic's schedule (`critic.checkpoints`), so the two never disagree,
     including dates more than a year ahead.
8. **The options bot's checkpoints** (D2). The spec gave O01 and O02 only a plan. `docs/OPTIONS-BOT.md` section 8
   states a forward test every 252 sessions, at most ten, so the file carries that schedule from their first session
   (2026-12-07), with `proven_p: null`: their proof is a t-statistic that rule F records.
9. **How the critic reads the stack bot** (D1). Through its read-only `Ledger`, not `bot.status()`, because `status()`
   briefly takes a shared lock on the bot's lock file.
10. **D09's dropped lines in the three new plans** (D3; found by a blind test). They are named in a note under the list
    of what makes the owner decide, never as bullets in it, so none reads as a rule that applies. The stack bot's plan
    has no "Proven".
11. **The units of the edge** (B1, C2).
    - `qlab power --edge` takes percent a year. A card's `power: edge_annual` is a fraction (0.02 is 2% a year).
    - Both are refused above 100% a year. A stock card's published Sharpe ratio has its own argument: `--sharpe`,
      `check(..., sharpe_annual=...)` or the card's `power: sharpe_annual`, never the edge's (a blind test passed
      it as the edge).
    - `--refuse` records only a full check of 200 simulations or more.
12. **Numbers that are not numbers** (A1). A NaN makes a card "other", with a note, like a value that cannot be read.
    None of the 67 cards has one.

13. **What the power check reads and runs** (B1; found by the blind tests).
    - It refuses a ledger that holds no trial at all, as it refuses one that is missing: a worktree's or a fresh
      copy's ledger would count none of the family's trials, and G9 would look easier than it is. Test ledgers carry a
      few trials, as the spec says.
    - Each simulation runs the lab's engine twice, both times on made-up prices: once on the plain made-up panel, to
      read the positions the edge is planted on, and once on the planted panel. A blind test assumed one run.

14. **The independent review** (2026-12-16, evening). It found no breach of section 0: no gate, no live file and no
    bot ledger was touched, and nothing can make a card pass. Its findings, and what the build does now:
    - A ledger that holds no earlier trial is refused for a new card, as `stock_runner.check_ledger` and the power
      check already refused one. It is a worktree's or a fresh copy's (`qlab research status` makes one there), and G9
      would count none of the family's trials. Test ledgers carry one earlier trial of a family no test uses.
    - A fund card's `power:` block must come from a full check (`sims` of at least 200) and give an edge above 0 and
      at most 100% a year. A trial run of a few simulations could otherwise let a lucky card spend a trial. A stock
      card's block may say `sims: 0`, since nothing is simulated for it.
    - A new card whose family or `power:` block is not in form yet (for example while its source line waits) no longer
      stops every other card from loading. It is left out of the cards that can run, named under the registry's table
      and by `qlab research run`, and refused there with nothing recorded.
    - The scorecard keeps showing a reached checkpoint until an `Answer:` lesson dated on or after it records the
      owner's decision. A checkpoint reached midweek no longer drops off before the Saturday sprint.
    - One odd record in the options bot's or the stack bot's ledger turns only that card's row into words.
    - `qlab power` refuses, in plain words, a card whose prices are not in the data cache. A stock card's printed
      answer and block say that nothing was simulated (`sims: 0`).
    - The power check takes G9's bar from `failures.g9_bar`, so there is one implementation. A blind test's date check
      is safe across midnight.
    - Left as they are (style): `critic.CHECKPOINTS` repeats the checkpoints file's path, and `budget.RULES_FROM` is a
      record that the code never reads, since the rules apply by card id.

**Known gaps, left as they are.**
- Calling `stock_runner.run_prelock` or `ls_runner.run_prelock` directly, or running a league, skips the budget. The
  sprint runs cards with `qlab research run`, which goes through `runner.run_prelock`.
- `gates.py` reads a twins p-value of exactly 0.0 as missing, so a night/day edge with a t above about 8.3 fails G3.
  This is older than this build. The power check mirrors it, and fixing it would be a gate change for the owner.
