# Options batch 1: the owner's decisions

Paper trading only. Written Friday 2026-12-04 at about 21:10 Pacific by the session "options-bot", before any change
to the data fence and before any options data was opened.

## 1. The owner's request (Friday 2026-12-04, evening)

> the bot that runs daily, there should be a separate one that trades options based on the most likely to win
> strategy that we researched. if the research we did doesnt apply to options then we can redo. id rather do research
> tonight and tomorrow night and have an options bot ready for monday open, no need to rush or anything or have a time
> limit. i just want the best possible options bot, shuffle data, make sure not to backtest, all of the rules and stuff.

## 2. The data fence (Phase 2a): yes

The parent session asked him: "Let the lab read Alpaca's options market data (read-only, never trading)?" His answer,
relayed to this session by the parent session (the session that started this one), given on Friday 2026-12-04 at
20:31 Pacific:

> Yes, allow it

What the yes covers, and only this:
- opening the data fence (`qlab/data/minute.py`, `_PATH`) to Alpaca's options **market-data** endpoints on the data
  host (`data.alpaca.markets`), with every option symbol checked;
- the options bot's own daily reads through that fence.

What it does not cover:
- any trading endpoint (orders, positions, account, the trading host's contract list): they stay refused, and a test
  proves it;
- orders of any kind, to anyone;
- any way around the fence;
- a bulk historical download. That is Phase 2b: before any download, the source and the measured size go to him, and
  it waits for his own yes.

How it is done: in a separate worktree, with a test that the trading endpoints are still refused, merged only by
`git merge --ff-only` when `pgrep -f "qlab.cli (tick|stockbot)"` finds nothing, never between 12:20 and 14:00 Pacific
on a trading day and never after 05:30 Pacific on Monday 2026-12-07.

## 2a. Going ahead overnight (Friday 2026-12-04, about 22:15 Pacific)

The owner wrote in this session, going to sleep:

> going to sleep now, continue your work and accept everything, no rush take your time it wont go to sleep, dont stop
> till everythings done

How this session reads it, written down before acting on it:
- It covers finishing the task as the parent session set it: building and testing the bot in its worktree, the
  independent tests and review, a dry run on a copy, and the fast-forward merge into the live folder at a safe hour
  (no `qlab.cli tick` or `stockbot` process running; never 12:20 to 14:00 Pacific on a trading day; never after 05:30
  Pacific on Monday 2026-12-07), so that the existing tick starts the bot in shadow from Monday.
- It does not cover, and none of these will be done: a push to GitHub; any order of any kind; any trading endpoint;
  connecting his Alpaca paper account; any spending (such as the $99-a-month OPRA feed); any change to a scheduled
  job's definition.
- No bulk historical download is needed (section 3), so none is made.

## 3. The historical download (Phase 2b): not needed, not made

Not needed, so not asked, and nothing was downloaded. Alpaca keeps option bars and trades since February 2024 but no
historical quotes (`research/papers/2026-12-04-options-alpaca-market-data.md`), so a replay could only show trade-price
results: a backtest number, which the owner asked not to have, and no test of the bid/ask fill model. The bot's own
daily reads (a chain snapshot at the decision, marks after the close, trades for the fill check) are covered by
section 2.

## 4. The push (Saturday 2026-12-05, about 07:50 Pacific)

The owner's words in this session, after the overnight report said nothing was pushed: "push it".

What it covers: one push of local `main` to GitHub (`origin`, github.com/ivannadil/coinflip-lab), a fast-forward from
43cb6c2 (the last push, 12-03). That is the 47 commits of 12-04 and 12-05 (the backups, the stock gates and H037, the
second stock batch, the options bot), plus this record. No other branch, no force.

Checked before the push:
- no key or webhook in the added lines (two new test files hold made-up keys named FAKE_KEY);
- nothing under `var/`, `data/cache` or `.env`;
- no commit credits Claude;
- every commit has the same author as the earlier pushes;
- the repository has no push hooks and no GitHub workflows, so the push starts nothing.

It covers nothing else on section 2's list: no order, no trading endpoint, no paper account, no spending, no change to a
scheduled job.
