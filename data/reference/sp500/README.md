# Dated S&P 500 membership (for league 4)

- `components.csv`: "S&P 500 Historical Components & Changes (Updated).csv" from https://github.com/fja05680/sp500,
  commit a2430f2af0c79ddf0748e91de11bdeb1616ab5a7 (2026-09-07), downloaded 2026-11-29 on the owner's yes
  (`research/drafts/league-4/APPROVED.md`). 5,530,907 bytes, sha256
  36326709d46d6cd25834de5df457b16f5f96fad3a06b9beac28f7b88aa0b0d54. One row per change date (1996-01-02 to
  2026-08-18), listing every member that day. MIT licence (`LICENSE`, copyright Farrell J. Aultman).
- The maintainer's own warnings: the base list came with Andreas Clenow's book *Trading Evolved*; later changes are
  taken from Wikipedia's incomplete "Selected Changes" and checked by hand; there may be missing symbols in the
  first five years (before 2001, outside the lab's span).
- `top200.csv` (made by `qlab stocks download`): for each month from 2016-04, the 200 members with the largest
  median dollar volume over the 60 sessions before the month's first session.
- `gaps.json`: members whose daily bars from Alpaca cover less than 90% of their membership sessions.
