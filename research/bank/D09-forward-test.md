# D09's forward test

Pre-registered on 2026-11-30, during the bot's first live session and before its first close was booked. Nothing here
was chosen from a live result. Paper research only. Any change to this plan needs the owner's yes and a dated note
below.

## What the bot measures live

| How often | What | Where |
|---|---|---|
| Every evening | The decision against a replay on the stored data (stop rule E) | `CHECK`; incidents for the bank |
| Every close | The fall from the peak, the 10- and 60-session losses (rules A and B); the rule against its coin-flip control over 60, 126 and 252 sessions (rule C) | `CLOSE_BOOK` |
| Every evening, from 252 sessions | The rule against 1.27 x SPY over 252 sessions (rule D) | `CHECK` |
| Every trade, judged over 100 | The quoted half-spread at 15:30 against the cost model's (rule F) | `CHECK` |
| Every Friday | The whole live record against 500 coin-flip twins: same trades, same days and sizes, random stocks of the same volatility | `CHECK`; the week's Discord summary |

## When the live record is judged

The Friday numbers are for watching, not for verdicts. The record is judged only at fixed checkpoints: every 252
sessions from the first live session (2026-11-30), so the first is around 2027-12-01. That gives at most ten
checkpoints over ten years.

Looking ten times gives luck ten chances. To keep the chance of a false "proven" at 5% overall, each checkpoint needs
the twins p-value at or below 0.005.

At the edge D09 showed in the final (about 4.8 points a year over its twins), that bar is unlikely to be met within
five years. That is the arithmetic of a small edge, not a flaw in the plan.

## What would change the label

The bot's messages say UNPROVEN until the owner decides otherwise. The owner is asked to decide when one of these
happens:

- **Supported.** The fresh-stocks test E001 passes (one look, ranks 201 to 400, the league's conditions), and the next
  checkpoint finds the live record at or above the median of its twins. Both would come from data D09 has never seen.
- **Proven.** A checkpoint finds the live twins p-value at or below 0.005.
- **Retire.** Any one of these:
  - a stop rule suspends the bot and the owner does not restart it;
  - a retire condition of rule F is met;
  - E001 finds D09 no better than its twins on fresh stocks (p above 0.5);
  - two checkpoints in a row find the live record below the median of its twins.

## What would not change anything

- A day, a week or a month of results, in either direction.
- The single coin-flip control being ahead or behind. One control is noisy: even in years when the rule beat its twins
  on average, it trailed a single twin in about 35% of 60-session windows.
- A good or bad market. D09's beta is about 1.3, so it will move with the market by design.

## Changes to this plan

None yet.
