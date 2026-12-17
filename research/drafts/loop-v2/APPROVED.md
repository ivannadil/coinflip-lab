# Loop v2: the owner's go-ahead (2026-12-16)

PAPER research only. This file quotes the owner's words exactly. Everything built for loop v2 rests on them.

## The question and the answer

At about 10:55 Pacific on 2026-12-16, after the plan was shown (`PLAN.md`), the parent session asked: "Build the five
loop upgrades after your 61A final?"

The same message had said what a yes would cover: "What a 'yes, all five' covers: changing the Saturday sprint's
checklist file, `prompts/weekly-research.md`, plus my suggested numbers (50% and 2 a month)."

The owner answered, at about 11:05 Pacific:

> No, do it tonight after it is done

## What these words allow

- **All five upgrades in `PLAN.md`, built tonight.**
  - "No" answers the timing ("after your 61A final"). "Do it" answers the build.
- **The change to the Saturday sprint's checklist, `prompts/weekly-research.md`.** The plan and the message both said a
  yes covers it. The scheduled task's own text is not changed.
- **The suggested numbers.**
  - A card is run only if the power check gives it at least a 50% chance of passing G2, G3 and G9 together at its
    published size.
  - At most two new cards per family per calendar month.
- **The start time.** "After it is done" is read as after today's market session and the bots' after-close steps,
  which finish by about 14:00 Pacific.
  - Before then: only light work, meaning reading code, writing the spec and recording this.
  - After then: building, tests and review.
- **Committing locally, and a fast-forward merge into the live folder.** The merge holds the bot locks, happens with no
  bot process running, and never falls between 12:20 and 14:00 Pacific on a trading day.

## What they do not allow

- A push. (He said yes to it later the same evening: see "The push" below.)
- Any change to a gate, a threshold, a cost, a slice date, a noise test or the lockbox rule.
- Rescuing a rejected card, or tuning anything on live results.
- Downloads, purchases, keys, or a lockbox look.
- Changes to a running bot, its config, the tick, launchd, or a scheduled task's own text.

## The push

At about 17:36 Pacific, after the build was merged, the parent session asked: "Push loop v2 to GitHub?"

The owner answered, at about 17:40 Pacific:

> Yes, push

It covers `main` as it stood after the merge, with this note, as a fast-forward from 3a4e9f3. The `loop-v2` branches
stay local.
