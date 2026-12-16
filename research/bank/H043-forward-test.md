# H043's forward test (the stack bot, Stack 2)

Written on 2026-12-16, copied mechanically from D09's plan (`research/bank/D09-forward-test.md`), as loop v2 asks
(`research/drafts/loop-v2/PLAN.md`, item 4). No live result was used, although H004 and H007 had about 17 live
sessions then (the stack bot had one): every number here comes from H043's backtest, its research report or the bot's
written rules. The bot runs card H043, which is REJECTED: its live record is forward evidence only and can never
reopen the card. Its line says UNPROVEN, as it is, until the owner decides otherwise. A checkpoint only asks the owner
to decide; it never changes a label, a stage or the bot by itself. Paper research only. Any change to this plan needs
the owner's yes and a dated note below. Lines of D09's plan that do not apply to the stack bot are dropped, each with a
note saying why.

## What the bot measures live

| How often | What | Where |
|---|---|---|
| Every session's run, after the close | Each decision (month-ends, and week-ends for N2) replayed exactly from its stored inputs that evening and from the stored data at the next run; both books reconciled, checked against the engine and against their accepted paths | its run; the self-checks in `qlab stackbot status` |
| Every booked session | The card's book against its control, one coin-flip twin of the whole stack drawn live; its fall from the peak against the counted run's 95% and 99% one-year drawdown levels, 4.4% and 5.5% (the kill levels, from `research/reports/H043/prelock.json`) | its run; its line, `qlab stackbot status --line` |
| Every month-end | The card's book against its control: behind it at 12 month-ends running is the twelve-month notice | its run; its line |
| Every week | All of these together | `qlab critic` |

Dropped from D09's table, because the stack bot has no such rule: rules A to D (it has no stop rules; its kill levels
and its notice only raise a warning) and rule F's quoted spreads. D09's Friday test against 500 coin-flip twins has no
equivalent: the stack bot has no live twins, only its one control.

## When the live record is judged

The line's numbers are for watching, not for verdicts. The record is judged only at fixed checkpoints: every 252
sessions from the first live session (2026-12-16, its first booked session; its first run, after the close of
2026-12-15, booked nothing), so the first is around 2027-12-16. That gives at most ten checkpoints over ten years.

Dropped: D09's p bar of 0.005 and its paragraph on how soon an edge could meet it. The stack bot has no live twins, so
no checkpoint can find it "proven", and its card H043 stays REJECTED.

## What would change the label

The bot's line says UNPROVEN until the owner decides otherwise, and its card H043 stays REJECTED whatever its record
shows: a good record could only be put to the owner, and anything more would be a new card. The owner is asked to
decide when one of these happens:

- **Supported.** Dropped: D09's "Supported" needs E001, a fresh-stocks test. The stack bot has no equivalent, and its
  card is rejected.
- **Proven.** Dropped: there is no "Proven". The stack bot has no live twins, and its card stays rejected whatever its
  record shows.
- **Retire.** Either of the two warnings its own docs state (`docs/STACK-BOT.md`, section 5), after which the owner
  decides whether to stop it:
  - a kill level: its fall from the peak passes the counted run's 95% or 99% one-year drawdown level (4.4% and 5.5%);
  - the twelve-month notice: it is behind its control at 12 month-ends running.

  Neither stops the bot by itself. Dropped from D09's list: a stop rule's suspension and rule F (the stack bot has
  neither), E001's verdict (no fresh-stocks test), and two checkpoints below the median of its twins (it has no live
  twins).

## What would not change anything

- A day, a week or a month of results, in either direction.
- The single coin-flip control being ahead or behind. One control is noisy. (Dropped: D09's figure, that its rule
  trailed a single twin in about 35% of 60-session windows, was measured on D09's backtest; no one has measured it for
  the stack bot.)
- A good or bad market. The stack is beta-neutral by its rules, and its backtest's beta to SPY was about 0.01
  (`research/reports/H043/prelock.json`, 2017-02 to 2021-12), so the market's moves explain little of its result.

## Changes to this plan

None yet.
