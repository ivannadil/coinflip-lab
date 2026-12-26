# Dated S&P 500 membership (for league 4)

- `components.csv`: "S&P 500 Historical Components & Changes (Updated).csv" from https://github.com/fja05680/sp500,
  commit a2430f2af0c79ddf0748e91de11bdeb1616ab5a7 (2026-09-07), downloaded 2026-11-29 on the owner's yes
  (`research/drafts/league-4/APPROVED.md`). 5,530,907 bytes, sha256
  36326709d46d6cd25834de5df457b16f5f96fad3a06b9beac28f7b88aa0b0d54. One row per change date (1996-01-02 to
  2026-08-18), listing every member that day. MIT licence (`LICENSE`, copyright Farrell J. Aultman).
- `live_changes.csv`: what changed in the index after `components.csv` ends: 11 stocks joined and 11 left, from
  2026-09-21 to 2026-12-21. Only the two stock bots read it, for the months they rank themselves
  (`qlab/stockbot/members.py`). Nothing in the research does, so `components.csv` and every result made from it stay as
  they are. It was made with `python -m qlab.stockbot.members` from a newer copy of the same source, "S&P 500 Historical
  Components.csv" at commit 6dbde3d1160add8a45ce407d226929854229f8c9 (2026-12-24), downloaded 2026-12-25. 1,552,402
  bytes, sha256 dad1297ea2e84debcc069486f97503399bd7f4c6a8c3eeb49374cbee840c6320, same licence. On 2026-08-18 it names
  the same 503 members as ours. It does not take the place of `components.csv`, because it also files the companies of
  the years before 2019 under other tickers. `used_from` is the month-end evening whose new list first uses the row. How
  to add later changes: `OPERATIONS.md`, "The stock bots' S&P 500 members".
- The maintainer's own warnings: the base list came with Andreas Clenow's book *Trading Evolved*; later changes are
  taken from Wikipedia's incomplete "Selected Changes" and checked by hand; there may be missing symbols in the
  first five years (before 2001, outside the lab's span).
- `top200.csv` (made by `qlab stocks download`): for each month from 2016-04, the 200 members with the largest
  median dollar volume over the 60 sessions before the month's first session.
- `gaps.json`: members whose daily bars from Alpaca cover less than 90% of their membership sessions.
