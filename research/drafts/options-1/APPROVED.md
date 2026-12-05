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

## 3. The historical download (Phase 2b): not asked yet

Recorded here when asked, with the source, the measured size and his exact answer.
