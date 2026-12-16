# How every bot keeps improving without being fitted to the past

Written on 2026-11-30, after the owner asked: "Do we have a plan to keep improving all of them over time and not
overfitting? How are we going to do that and make sure we actually do it?" Paper research only.

## The honest summary

- **The biggest lever is more unrelated edges, not a more polished single rule.** The three running ideas already
  move mostly independently: over 1,732 shared sessions (2020-01-02 to 2026-11-20, after costs, over cash) their daily
  results correlate at 0.23 (D09 and H004), 0.02 (D09 and H007) and 0.20 (H004 and H007).
- **Improving a rule is slow on purpose.** A change can only be tested on data that did not suggest it and that the
  rule was never judged on. After this week's batch on S&P 500 ranks 201 to 400, D09's only fresh data is each new
  trading day. Expect one or two honest changes per rule a year. Anything faster is fitting noise.
- **Nothing here depends on someone remembering.** The steps below run on a schedule, the rules are enforced by code
  that runs with every test, and every week ends with a Discord note that says what moved.

## What happens, and when

| When | What | Runs by |
|---|---|---|
| Every trading day | Each bot decides; the stock bot checks its own decision that evening; stop rules can suspend a bot | the tick (on since 2026-11-21) |
| Every Friday after the close | D09's week against 500 coin-flip twins | the stock bot (on since 2026-11-30) |
| Every Saturday | 0. `qlab memory scorecard`, read first: last week's failures and why each one failed, the counts for all weeks, each family's G9 bar, the ideas the power check refused, the checkpoints coming due, and the critic's flags with no answer. 1. `qlab critic --write`: every live bot (the fund bots, D09, the options bot and the stack bot) against the range its own backtest gives, its coin flip, its stop rules and its checkpoint plan. Anything outside its range becomes a lesson, and each flag gets an `Answer:` lesson. 2. The bank: incidents become fixes with tests; watch items that reached 60 sessions become one-change ideas. 3. Research: up to six new ideas, memory first and the power check first (`qlab power`, at least 50%), at most two per family a month, card first, every run counted. 4. A Discord note: what changed and what waits on the owner | the Saturday research sprint (scheduled since 2026-11-21; steps 1 and 2 added on the owner's yes, 2026-11-30; step 0 and the loop v2 rules on his yes, 2026-12-16) |
| First Saturday of each month | The portfolio: how the bots move together, kill rules applied, whether a new unrelated edge is ready for shadow, which data is still fresh for which rule; every third month the noise test that keeps the gates honest | `prompts/monthly-review.md`, folded into that Saturday's sprint on the owner's yes (2026-11-30), as a review: actions go to the owner |
| Fixed checkpoints | D09, H004, H007 and the stack bot every 252 sessions (`research/bank/*-forward-test.md`, listed in `research/bank/checkpoints.yaml`); the options bot every 252 sessions by its own rule F (`docs/OPTIONS-BOT.md` section 8). A checkpoint asks the owner to decide; it never changes a label, a stage or a bot by itself | the plans written before any live result (H004, H007 and the stack bot's on 2026-12-16, copied from D09's, using no live result) |

## How each kind of bot improves

- **D09 (stock bot).** One-change ideas wait in the bank: R001 (leave out stocks with an earnings or other material
  SEC filing in the formation week), R002 (size by volatility), R003 (hedge the market), R004 (only stocks up over the
  month). They are tested in batches, never one after another on the same data. This week's batch: E001 (D09
  unchanged) and R001, once each, on ranks 201 to 400. After that, only on live data.
- **H004 and H007 (fund bots).** Their whole history was used to judge them, lockbox included. A change can only be
  tested on future data, or carried to another market as a new card. So for them, improving mostly means monitoring
  and keeping or retiring by their written rules.
- **New edges.** The Saturday sprint looks first for mechanisms unlike the running ones (other assets, other times of
  day, other reasons someone is forced to trade), because an edge that moves with the others adds risk, not safety.

## What keeps it from fitting the past (all of it enforced)

| Rule | Enforced by |
|---|---|
| A card is committed before any run, with its prediction written down | the runner refuses an uncommitted card |
| Every run is counted, and the bar rises with the count | the ledger; gate G9 (deflated Sharpe); the bank's adoption bar |
| Held-back data is looked at once | the lockbox and the evidence looks are recorded before they are computed |
| A change is tested only on data that did not suggest it | `research/bank/spent-data.yaml` and `qlab bank check` (part of the test suite) |
| One change at a time, at most five per rule | the bank's guard |
| A change must clear a higher bar than the rule it changes | p at most 0.05 divided by the changes tested, t of at least 3, neighbours agreeing |
| An adopted change runs beside the old rule in shadow and starts from zero | the bank's rules; nothing is promoted without the owner's yes |
| Paper results stop bots; they never tune them | the constitution, rule 5 |
| Thresholds never loosen to let a near miss through | gates live in code; a change needs the owner's yes and a fresh noise test |
| A new card is run only if the data can judge it | `qlab power` and the runner's refusal: at least a 50% chance of passing G2, G3 and G9 at the published size (loop v2, 2026-12-16) |
| A family's trials are budgeted, so G9's bar stays reachable | `research/memory/families.yaml` and the runner's refusal: at most two new cards per family per month |
| What last week taught is read before choosing | `qlab memory scorecard`, step 0 of the Saturday sprint |
| What each build taught reaches the next build | `research/memory/build-lessons.md`, ticked by every build and every review |
