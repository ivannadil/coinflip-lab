# H004's forward test

Written on 2026-12-16, copied mechanically from D09's plan (`research/bank/D09-forward-test.md`), as loop v2 asks
(`research/drafts/loop-v2/PLAN.md`, item 4). No live result was used, although H004 and H007 had about 17 live
sessions then: every number here comes from H004's backtest, its research reports or its written rules. The bot,
`h004_month_end_rebalancing_flow_v1`, stays in shadow, as it is, until the owner decides otherwise. A checkpoint only
asks the owner to decide; it never changes a label, a stage or the bot by itself. Paper research only. Any change to
this plan needs the owner's yes and a dated note below. Lines of D09's plan that do not apply to H004 are dropped, each
with a note saying why.

## What the bot measures live

| How often | What | Where |
|---|---|---|
| Every session | The decision, logged in shadow with no order; after the close, the same decision recomputed on the final data (the parity check) | the fund tick; the daily report |
| Every evening | Its result since promotion against the range its own history gives for a stretch that long, and against 1,000 time-shifted twins (its own positions slid in time, scored on the same sessions) | `qlab monitor`, in the daily report |
| Every evening | Its fall from the peak since promotion against its written kill rule: halve at 10.2%, suspend at 13.0% (`config/bots.yaml`, from its backtest's bootstrapped one-year drawdowns) | `qlab monitor`; in paper, the tick |
| Every evening | Its single coin-flip control, `h004_month_end_rebalancing_flow_v1_coin` | `qlab monitor`, in the daily report |
| Every week | All of these together | `qlab critic` |

Dropped from D09's table, because the fund bots have no such rule: rule E's replay from stored inputs (the parity check
above is the fund side's own check), rules A and B's 10- and 60-session losses, rule C's windows against the control,
rule D against 1.27 x SPY, and rule F's quoted spreads. D09's Friday test against 500 coin-flip twins (random stocks of
the same volatility) has no equivalent for a fund bot; the monitor's time-shifted twins take its place.

## When the live record is judged

The evening numbers are for watching, not for verdicts. The record is judged only at fixed checkpoints: every 252
sessions from the first live session (2026-11-23, the first session after the fund monitor's start date of
2026-11-22), so the first is around 2027-11-23. That gives at most ten checkpoints over ten years.

Looking ten times gives luck ten chances. To keep the chance of a false "proven" at 5% overall, each checkpoint needs
the twins p-value at or below 0.005.

Dropped: D09's paragraph on how soon its edge could meet that bar. It rests on a red-team calculation for D09
(`research/bank/README.md`) that has not been done for H004. H004's backtest twins also chose the side by coin flip,
while its live twins are shifted in time, so D09's arithmetic does not carry over.

## What would change the label

The bot stays in shadow, and its messages say `[shadow]`, until the owner decides otherwise. The owner is asked to
decide when one of these happens:

- **Supported.** Dropped: D09's "Supported" needs E001, a fresh-stocks test. The fund bots have no equivalent of it.
- **Proven.** A checkpoint finds the live twins p-value at or below 0.005: at most 0.5% of the fund monitor's
  time-shifted twins did as well as the live record, so it beats at least 99.5% of them.
- **Retire.** Any one of these:
  - a kill rule suspends the bot and the owner does not restart it (its written drawdown levels, 10.2% and 13.0%; in
    shadow `qlab monitor` flags them, in paper the tick acts on them);
  - two checkpoints in a row find the live record below the median of its twins (it beats fewer than half of the
    monitor's time-shifted twins).

  Dropped from D09's list: a retire condition of rule F (the fund bots have no rule F) and E001's verdict (no
  fresh-stocks test).

## What would not change anything

- A day, a week or a month of results, in either direction.
- The single coin-flip control being ahead or behind. One control is noisy. (Dropped: D09's figure, that its rule
  trailed a single twin in about 35% of 60-session windows, was measured on D09's backtest; no one has measured it for
  H004.)
- A good or bad market. H004's beta is about 0.14 (its backtest through its lockbox look,
  `research/memory/regimes/H004.json`), so the market's moves explain little of its result.

## Changes to this plan

None yet.
