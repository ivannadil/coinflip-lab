# D09 at the year end: its decision panel and 2027

Written 2026-12-12 (Pacific) on branch `d09-year-end`, cut from main 72c2472 and rebased onto 953c224 (a card
change only; the tests were run again after it). **Paper only.** Nothing here ran
against the live folder: every run used a copy of the research caches (an APFS clone, so no link to the live files)
and a fresh folder for the bot's ledger, cache and paper book. No key was read and no network was used.

## The question

A spec writer, reading the code only, suspected that D09 (the lab's UNPROVEN stock bot) cannot build its decision
panel on the last sessions of 2026. A decision panel runs five sessions past the decision day
(`FUTURE_SESSIONS = 5` in `qlab/stockbot/bot.py`). The panel builder (`build_stock_panel` in
`qlab/stocks/panel.py`) raises `MissingStockData` when a file it needs is not stored. From the decision of
2026-12-24 on, the five sessions ahead reach into 2027, where nothing is stored yet.

## The answer, by test: yes, it fails (before this fix)

Two tests, both on main's code as it is (72c2472).

1. **The panel alone.** D09's decision panel, built the way DECIDE builds it (`build_stock_panel` with the bot's
   `LiveSource` and an empty bot cache, history from 2016): 2026-12-23 builds (its five sessions ahead end on
   12-31); 2026-12-24 and 2027-01-04 raise `MissingStockData: the one-minute bars of fund SPY for 2027 is not
   stored`.
2. **The whole bot, day by day** (`repro_year_end.py` in this folder). D09's own live code ran at a tick schedule from
   2026-12-14 to 2027-01-07 in stage paper (seeded from 12-14, as promoted), with the real `config/stockbot.yaml`, the
   Alpaca paper mirror on but recording only, and Alpaca's answers made up after 2026-11-27 (random walks from each
   stock's last real close; not market evidence). Before 12-14 the bot's cache was filled by REFRESH for 11-30 to
   12-11, as the live bot has it.

What D09 did, session by session (main's code):

| Sessions | What happened |
|---|---|
| 2026-12-14 to 12-23 (8) | normal: 2 buys a day, paper orders, parity matched, clean |
| 2026-12-24, 12-28, 12-29, 12-30, 12-31, 2027-01-04 (6) | DECIDE failed closed: "today's panel could not be built (MissingStockData: the one-minute bars of fund SPY for 2027 is not stored ...)" |
| 2027-01-04, also | CLOSE_BOOK raised `MissingStockData` at 16:21 and 16:41 New York (one ERROR alert, an incident `error:CLOSE_BOOK`); it went through at 16:51, after the day's REFRESH stored the funds' 2027 bars |
| 2027-01-05 on | normal again |

On each of the six failed days:

- **No trades at all.** Every holding is carried, so neither new picks nor sales happen. The fail-closed path
  that runs when the panel cannot be built carries everything; it never gets as far as the rule's exits. Positions
  bought on 12-14 to 12-17 came due on 12-29 to 01-04 and were held one to four sessions longer than the rule's ten.
- **One WARNING alert a day** in Discord: "Stock bot [PAPER]: no new entries on <day>".
- **The session is not clean** (rule E). The run ended with 11 clean sessions of 17, 3 in a row.
- **The paper stage holds.** No paper orders and no mirror orders. The nightly parity check matched every night (the
  paper and shadow books carry the same holdings), so there is no automatic return to shadow. The self-check says
  "no decision was made live ... so there is nothing to compare".
- On 2027-01-05 the first working decision sold 10 stocks: the 2 due that day, and the 8 that had come due on the
  failed days. Those 8 were sold with the reason "today's data shows the rule left it at an earlier close (the live
  data then differed); sold now", which is misleading: the data did not differ, the decisions failed. That wording
  comes from `_missed_since`, which counts only SKIPPED decisions, not ones that failed closed. It is a separate,
  small message fix and is not part of this branch.

So the spec writer was right about the six sessions, and there is one more effect they did not name: the close of
2027-01-04.

## Why

The panel builder reads bars year by year. For every year on the panel it asks for each of the 21 funds' bars of that
year, and a fund with no file for that year stops the build (`lack(...)` in `build_stock_panel`). The research caches
end on 2026-11-27. The bot's own cache (`var/stockbot/cache`) gets a session's fund bars only at that session's
REFRESH, after its close. So no fund has a 2027 file until the REFRESH of 2027-01-04, the year's first session.

- The decisions of 2026-12-24, 12-28, 12-29, 12-30 and 12-31 build panels whose five sessions ahead end on
  2027-01-04 to 2027-01-08. Those sessions' bars are cleared by the decision's own mask (`mask_for_decision`) anyway,
  but the builder still asks for the year's files first.
- The decision of 2027-01-04 is on 2027's first session. The bot reads today's bars to 15:30 for the nine sector
  funds only (as on every day), so the other twelve funds have nothing for 2027.
- CLOSE_BOOK of 2027-01-04 builds a ten-session close panel (2026-12-17 to 2027-01-04) before REFRESH has stored the
  day's fund bars, so it hits the same wall.

The stock keys never hit it: their years are capped at the research caches' last year (`stocks.minute_plan`).

## The fix (`qlab/stockbot/feed.py`)

`_year_not_stored_yet`, called once in `LiveSource.year_bars`: a year after the research caches' last one in which no
fund's bars are stored yet holds every fund with no bars, exactly as a fund file without rows on those days would.
That is what every day already looks like before its own REFRESH. Any other year is returned untouched, and so is a
year with at least one fund stored (a fund missing there is really missing, and the panel still refuses it).

Nothing about the rule changes: D09's code, params, config, fingerprint and state are untouched. The fix only makes
the bot build the panel its spec describes ("built as it stands at 15:47", with five sessions ahead).

## With the fix: the six days decide normally

The same whole-bot run on this branch: all 17 sessions from 2026-12-14 to 2027-01-07 are clean. D09 makes its 2 picks
on each of the six days, its positions leave when their ten sessions are up ("its holding period ended"), the paper
orders are recorded and parity matches every night, CLOSE_BOOK of 2027-01-04 goes through at its first try, and
there is no incident. The stage stays paper.

## Byte-identical on every other day

- **Why it must be.** Every panel the bot builds asks for every file (`allow_missing` is never used in `qlab/`). The
  new helper changes a year only when no fund has a file for it, and the old code raised `MissingStockData` on
  exactly such a year. So any panel the old code could build, the new code builds unchanged.
- **Day by day.** In the two whole-bot runs, 2026-12-14 to 12-23 (8 sessions, before the panels reach 2027) are
  byte-identical: D09's decisions, both books' targets and marks (the rule's and its coin-flip control's), the
  session records and the paper orders. From 12-24 on the runs part, as they should: main fails closed there.
- **The panels themselves.** On a copy of the fixed run's stored data, the decision panels of 2026-12-21,
  2027-01-05 and 2027-01-06 were rebuilt as the nightly exact self-check builds them, once with main's code and once
  with this branch: every array of each panel hashes the same, and so does D09's book for the night (20 names
  each). Those books are also the ones the bot recorded at DECIDE in the run. 2027-01-05 and 01-06 are ordinary 2027
  days (the funds' 2027 files exist by then), so the helper leaves them alone.
- **D09's own tests.** See below.

## Tests

- **New: `tests/test_d09_year_end.py`** (10 tests, about a minute). Four need no data: a year with no fund stored
  lists all 21 funds with no bars; the year's first decision keeps today's sector bars on top; a year with any fund
  stored is left as it is (a missing fund there is still refused); years up to the research caches' end are never
  touched. Six use the research caches (skipped where they are not stored): without the fix the decision of 12-24
  raises `MissingStockData`; the decisions of 12-24 and 12-31 build, with nothing after the decision day; the
  decision and the close panel of 2027-01-04 build; and on 12-23 the helper returns every year untouched. On main's
  code 9 of the 10 fail, the three panel tests with the very `MissingStockData`.
- **D09's existing tests, on this branch**: `test_stockbot.py` (the 105-session replay against the research engine,
  the live path, the self-check), the paper stage's build and blind spec tests (`test_d09_paper_*.py`, the long
  paper-equals-shadow replay included), `test_promoted_frozen.py` and the bank's tests: 422 passed, 3 skipped (the
  paper build's acceptance checks, which run only before that build's merge), 2 xfailed (B035's open regression
  tests, as on main).
- **Bank**: entry B036 (fix lane) in `research/bank/bank.yaml`; `qlab bank check` passes.
- **Not run**: the whole suite. Run it after rebasing onto main, before the merge.

The two whole-bot runs' records are in `runs/` (`main-72c2472.json`, `branch-d09-year-end.json`; made-up market
data, so their returns mean nothing): `python research/drafts/d09-year-end/compare_runs.py runs/main-72c2472.json
runs/branch-d09-year-end.json` prints both day by day and the comparison.

How to run the whole-bot reproduction again (about an hour each, about 1 GB of memory): from a worktree whose
`data/cache` is a copy, `PYTHONPATH=$PWD python research/drafts/d09-year-end/repro_year_end.py --root <empty folder>
--out <file>.json`, then `python research/drafts/d09-year-end/compare_runs.py <main>.json <branch>.json`.

## To merge (the owner's yes first)

Nothing is merged or pushed. The merge needs the owner's yes, and it must land before the decision of 2026-12-24.
That day is an early close: its decision is at 12:47 New York, which is 09:47 Pacific.

1. Pick a quiet time: not 12:20 to 14:00 Pacific on a trading day, and on 2026-12-24 not 09:20 to 11:00 Pacific.
   An evening or the weekend of 12-19 and 12-20 is simplest.
2. Check that no bot run is going: `pgrep -f "qlab.cli (tick|stockbot)"` must print nothing.
3. In `/Users/ishanv/coinflip-lab`: `git merge --ff-only d09-year-end`. If main has moved past 953c224 (Stack 2's
   commits), the fast-forward is refused: first rebase the branch onto main in its worktree
   (`git -C /Users/ishanv/coinflip-lab-d09ye rebase main`), run `tests/test_d09_year_end.py` and the D09 tests
   again, then merge. If main has gained a bank entry B036 meanwhile, renumber this one first.
4. Afterwards: the next tick exits 0, and `qlab stockbot status` still says D09's rules are unchanged (fingerprint
   60019a4486f13fcd).

If the merge comes too late for some of these days, those decisions fail closed as described above, and the first
decision after the merge decides normally. A 2027 year file the old code wrote into the bot's cache does no harm:
the funds are added when it is read, not when it is written.

The worktree `/Users/ishanv/coinflip-lab-d09ye` holds a copy-on-write clone of the research caches in `data/cache`
(not a link). Delete that folder before `git worktree remove`; deleting a clone frees almost nothing and touches
nothing in the live folder.
