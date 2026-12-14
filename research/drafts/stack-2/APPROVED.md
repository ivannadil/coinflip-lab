# Stack 2 (long-short stocks): the owner's words (2026-12-12)

Pasted into the parent session's chat at about 14:00 Pacific, after Stack 1 (H042) was rejected and pushed. Quoted
exactly:

> Go long-short. I approve long-short in paper research (PROJECT_STATUS Needs you 00g). Plan Stack 2 as a long-short
> stack: long the top picks, short the bottom picks, so the test measures whether the signals know anything rather
> than just being invested.
>
> Rules:
> - Same process as Stack 1: write the card first with its inclusion rule fixed before any results, then blind tests,
>   an independent review, a stack noise test if the generator changes, and ONE counted run under gates v2.
> - Use only data we already have. Ask me before any download.
> - Include genuinely new ideas of your own, not only published signals, but fix all of them on the card before
>   running anything.
> - If it fails, write it up and stop. No tweaking until something passes.
> - Paper only. Don't touch D09, the options bot, the fund bots or any schedule. No push without my yes.
> - Before building, tell me in plain words what the stack will hold, how shorting is costed (borrow fees, short-sale
>   rules), and when you expect a result.
>
> My math final is Monday night and D09 starts paper Monday at 12:47, so nothing that needs me between 12:40 and 1:55
> pm Monday.

## What this covers
- Needs you 00g: short positions are allowed in backtests and paper research only, with borrowing costs written
  first (the card's cost section). Never in a real account.
- Stack 2 as one card under gates v2, by the process above.

## The weekly cap (answered)
- This week already had six new cards: H038, H039, H040, H041, O03 and H042. Stack 2 would be the seventh.
- Asked in the next-step box (about 14:10 Pacific): "Let Stack 2 use one of next week's six card slots now?"
- His answer: **"Yes, start now"**.
- So H043 takes one of next week's six. The sprint of 2026-12-19 may start at most five new cards.

## The shadow bot (his second message, about 14:15 Pacific, quoted exactly where it sets a rule)

> I want a concrete result from this session: a stack bot that actually runs, plus an honest test of it.
>
> 2. BUILD IT AS A REAL SHADOW BOT, WHATEVER THE TEST SAYS
> - Like D09: it runs every trading day near the close, decides its positions and tracks a pretend $10,000 book
>   against a coin-flip control book.
> - One plain daily line in the existing evening Discord message, not a new message stream: what it holds, today's
>   change, and running total vs control.
> - If the counted run passes: follow the normal path (audit, then ask me before the lockbox look).
> - If it fails: still run it in shadow, clearly labelled UNPROVEN, so we collect real forward results. Never change
>   its rules because of live results.
> - Merge it only when no bot tick is running, never between 12:20 and 14:00 Pacific on trading days.
>
> 3. KEEP THINGS SIMPLE
> - This replaces nothing yet. D09, the options bot and the fund bots run unchanged.
> - Paper only, no real money, no new scheduled jobs without asking me, no push without my yes.
>
> 4. AT THE END, GIVE ME
> - A short plain summary: what the stack holds, the counted test result, whether the bot is running, and where to
>   see it each day.
> - What it would take for it to earn paper-trading status, like D09.

What this covers, as read by the lead:
- A shadow bot running the card's frozen rules, whatever the counted run says. It is labelled UNPROVEN unless the
  card passes. It runs inside the existing tick as its own process, like the stock and options bots, so there is no
  new scheduled job.
- One sentence a day added to the existing evening review's note. That is a change to the existing evening task's
  prompt, which he asked for.
- Not covered:
  - any new daily download (asked separately);
  - any change to D09, the options bot, the fund bots or their schedules;
  - a push;
  - any promotion.

## The SEC signals (answered, about 14:20 Pacific)
- Asked in the next-step box: "Drop the two SEC-based signals so the bot needs no new daily download?"
- His answer: **"Yes, drop them"**.
- So the inclusion rule gains a live-data criterion before any result. Every input a signal reads must be kept
  current by feeds the running bots already use, with no new daily download.
- SE04 (late against predicted earnings date) and SE12 (8-K filing intensity) are out. No new download is needed.

## The push of 2026-12-14 (answered, about 15:57 Pacific)
- After the stack bot was merged and switched on, asked in the next-step box: "Push the 14 lab commits to GitHub?"
- His answer: **"Yes, push"**.
- It covers main only, as a fast-forward from 84e7dd9: the 4ae900f status fix, the stack bot's 11 commits (rebased
  onto 4ae900f), the switch-on (faef669), the write-up (d0c51f6) and this note. The bot's other branches stay local.
- Checked before the push: a clean tree; GitHub's main still 84e7dd9; all commits by the usual author; no AI credit;
  no keys, webhooks, tokens or emails in the added lines; nothing under var/, data/cache or .env.
