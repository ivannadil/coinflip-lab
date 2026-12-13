# Stack 3: the owner's words (2026-12-13, Sunday morning, pasted into the parent session)

Quoted exactly, in the order given. Everything in Stack 3 rests on these lines.

> Coin-Flip Lab (~/coinflip-lab), paper research only. Read CLAUDE.md, PROJECT_STATUS.md and the H041, H042 and H043
> reports and lessons first. I want Stack 3 tested TODAY (Sunday 12-13), start to finish. I'm giving the go-ahead for
> the steps below without waiting for me.

> Goal: the highest HONEST chance of passing the lab's gates. That means choosing well before the test, never tuning
> after it.

> Step 1, choose (no returns computed on lab data yet):
> - List 5-8 candidate effects. Score each on:
>   (a) the strength of evidence AFTER publication and out of sample (replication studies, e.g. Hou-Xue-Zhang,
>   McLean-Pontiff, Jensen-Kelly-Pedersen);
>   (b) the expected edge after realistic costs for the universe;
>   (c) whether the lab ALREADY has the data point-in-time with no survivorship bias (no downloads, purchases or
>   sign-ups today);
>   (d) the statistical power: the longest test window the data allows, and the edge needed for twins p <= 0.05 and
>   G2 > 0 over it.
> - Pick the ONE effect (or at most 2-3 closely related ones) with the best combined score. Prefer slow rebalancing
>   (monthly or quarterly), the least-watched universe the data honestly covers, and long-only unless the cost math
>   clearly favours long-short.
> - Write the scoring table and the reason for the pick into the card's notes.

> Step 2, card: commit it BEFORE any returns are computed, with exact rules, coin-flip twins, declared neighbours,
> costs, gates v2, the full test window and a Tombstone (if it fails, Stack 3 stops). Data checks look at coverage and
> timing only.

> Step 3: build in a separate worktree with blind tests and an independent review, then the noise test, then the ONE
> counted run (a 12-19 sprint card slot), counted in the trial ledger with all earlier trials.

> Step 4: tell me in plain words what it holds, the result, and why it passed or failed.

> Hard limits:
> - Don't touch the running bots, launchd or scheduled tasks. Fast-forward merge into main only with no tick running
>   and only before midnight tonight; otherwise leave it on its branch. Never Monday 12:20-14:00 Pacific or near the
>   stack bot's merge after 14:30.
> - Keep at least 2 GB disk free; stop and report under 1 GB; clean up after.
> - Ask me before anything needing a key, any download or purchase, pushing, or the lockbox.
> - If the best candidate needs data we don't have, stop after step 1 and tell me what it needs rather than testing a
>   weaker one.

## What these words allow, and what they do not

- **Allowed without asking:** choosing the effect, writing and committing the card, building in a worktree, blind
  tests, an independent review, the noise test for this card, the one counted run, the write-up, and a fast-forward
  merge into the live folder before midnight 12-13 with no tick running.
- **Not allowed without asking:** any download, purchase, sign-up or key; a push; the lockbox look; any change to a
  running bot, launchd job or scheduled task.
- **The card slot:** H044 takes one of the six card slots of the sprint of 12-19. With H043's slot (his yes of
  12-12), that sprint may start at most four new cards.
- **Stack 3 stops if H044 fails** (its Tombstone). No second Stack 3 card is written to find one that passes.

## Later answers

- **"Yes, push"** (2026-12-13, about 10:14 Pacific, in the parent session). It answered the question "Push the 36 lab
  commits to GitHub?", asked after H044's write-up. It covers main from b803e40 to b28f799 and this note. It is a
  fast-forward with no other branch: the stack bot's branch `stack-2-bot-int` is not on main and is not pushed.
