# Project status

Last updated: 2026-12-26, by the weekly research sprint (scheduled, unattended; write-up
`reports/weekly/2026-12-26.md`). **No card was run: the power check refused both ideas the reading produced**
(all-month rebalancing on a drift band, p_all 0.04; SPY after a falling last week of the month, p_all 0.21), so the
ledger is unchanged. Every live bot is inside its range. **D09's self-check alarm of 12-23 is answered:** a false alarm
from the price row lost that day (B040), no wrong trade. `qlab memory search` now treats hyphens and underscores as
spaces. Nothing live was changed, promoted or pushed. Tests: All 5,560 collected tests were run in parts on the final code: 5,552 pass, 7 skipped, 1 expected failure. See the sprint's entry of "2026-12-26" in
`RESEARCH_LOG.md`.

Before that: 2026-12-26, by the parent session. **The owner's "Yes to all five" (the review's list) is built and
merged, with the three parts that waited for a second yes ("Yes to all three", 2026-12-26). No rule, gate or threshold
changed.** See the entries of "2026-12-25" and "2026-12-26" in `RESEARCH_LOG.md`.
- **The stack bot is protected before its first full month-end.** It refuses to decide when an earlier price its rules
  read is missing, and names it (B049); a missing or vanished price is a WARNING on its line (B050); "restated" is
  said from one cent up (B051); the nightly backup copies its records and both bots' stored inputs, and can rebuild a
  day in a new folder with every file checked (B052). The sealed fingerprint is the same.
- **The daily message** (`qlab brief`) shows every bot in one table beside the market. The two weekday check-ins send it
  from 2026-12-28 on, after the owner's yes to the sample (B034).
- **A second price source:** after each backup the 21 funds' prices are compared with Alpaca's. It only raises a flag
  (`docs/BACKUPS.md`). Cboe's VIX file is no longer downloaded.
- **Missed edges** (`research/reports/planted_edge.md`, made-up prices): mixed. Of rules that really earn 5% a year,
  43.3% get through every gate before the lockbox; at 10% a year, 88.0%.
- **January's new stocks, on the owner's yes (B053):** the month's new stocks get the 15-minute bars of every session
  after the research files, as the approved spec says. Without them the half day of 12-24 would have had no price for
  six of January's seven, and every decision from 2026-12-31 on would have been refused (`docs/STACK-BOT.md`,
  section 3).
- **A newer S&P 500 list for new months, on the owner's yes (W003):** from January's list on, D09 and Stack 2 rank
  today's members: the research's list plus the 11 stocks that joined and the 11 that left by 2026-12-21
  (`docs/STOCK-BOT.md`, section 3). The research reads none of it. A practice run with the new stocks' real prices came
  first. Later changes: `OPERATIONS.md`.

Before that: 2026-12-24, about 23:30 Pacific, by the parent session. **The whole lab was reviewed on the owner's
request, and thirteen plain bugs were repaired and merged on his "fix only the bugs on the list that change no gate or
threshold, on a branch, with the full suite run, and merge".** The report, its ranked list of 21 fixes and the
register of 180 faults are in `~/Desktop/Claude/coinflip-lab/review/`. Repaired: B033, B035, B038 and B039, and B040
to B048 (price files compared before they are replaced; alerts that name the true cause and are sent again when they
fail; late dividends; days without a run; misleading words). H004 since promotion reads +1.02%, not +6.05%. **One
behaviour changed:** a month-end bot stands aside when one of the last 30 sessions is missing and that day's price
could change what it would hold. No gate, threshold, bot rule, config or scheduled task was changed; no card was run;
nothing was pushed. Full suite on the final code, in 102 parts: 5,092 passed, 4 skipped, 2 expected failures (both
open before this and still open), none failed. Waiting for the owner: his yes list in the report (section 3), first
the daily message (B034), a second price source and the stack bot's backup. Weak spots left open:
`research/bank/2026-12-24-sweep.md`. See "2026-12-24 (night)" in `RESEARCH_LOG.md`.

Before that: 2026-12-19, in the afternoon, by the parent session. **The overnight options research (branch
`vrp-research`) is merged into main, on the owner's "Yes, merge it"; it registered nothing and ran no trial.** It adds
three drafts in `research/drafts/vrp-2027-01/` (the record and the owner's list are in its `README.md`): J1, half-size
short VIX futures in contango (no data to check it; not recommended); J2, the modelled monthly SPY put only while VIX
is above its one-year median (refused by `qlab power`, p_all 0.11; `research/memory/not-judgeable.yaml` entry 3); J3,
a monthly TLT put against its delta control, forward like O01 (cannot be registered as written: `qlab power` has no
options path). Also the scout's note `research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md`
and J2's rule `qlab/strategies/vrp_drafts.py` (no bot uses it). Rebased onto the sprint's commit, then the full
suite: 5,027 passed, 4 skipped, 7 xfailed (63 min). Merged as a fast-forward with the bots' locks held;
nothing pushed. Still for the owner: J3's path, J1's data, registering anything in January, the Cboe licence question,
any push. See "2026-12-19 (afternoon)" in `RESEARCH_LOG.md`.

Before that: 2026-12-19, by the weekly research sprint (scheduled, unattended; write-up `reports/weekly/2026-12-19.md`).
**The first sprint under loop v2 ran no card: the power check refused both ideas the reading produced** (Treasury
middle-maturity rotation, p_all 0.06; SPY after FOMC days it fell, p_all 0.21), so the ledger is unchanged and both are
in `research/memory/not-judgeable.yaml`. **The critic's H004 flag is answered**: about 5 of its +6.1 points are a night
that began before its promotion, which the monitor counts (bank B038, open). **The options bot never booked SPY's
dividend of 12-18** (B039, open). Nothing live was changed, promoted or pushed. Tests: full suite on the final code 5027 passed, 4 skipped, 7 xfailed (1:05:36). See
"2026-12-19" in `RESEARCH_LOG.md`.

Before that: 2026-12-16, about 17:45 Pacific, by the parent session. **Loop v2 is built and merged, on the owner's
"No, do it tonight after it is done" (`research/drafts/loop-v2/APPROVED.md`). No gate changed, no card was run, no
rejected card was reopened, and no bot, config or scheduled task was changed.** The Saturday sprint of 12-19 meets it
through `prompts/weekly-research.md`:
- it reads `qlab memory scorecard` first;
- every new card needs `qlab power` (at least a 50% chance on made-up prices; a stock card is judged on G9 alone), a
  family from `research/memory/families.yaml`, and room in it (two new cards a family a calendar month).
  `qlab research run` refuses the rest, with nothing recorded;
- `qlab critic` reads every live bot, with yearly checkpoints (`research/bank/checkpoints.yaml`) that only ask the
  owner;
- every build ticks `research/memory/build-lessons.md`.

Checked: tests written blind from the spec, an independent review (no breach of the rules; its findings fixed), and
the whole test suite on the final code (5,020 passed, 4 skipped, 5 expected failures). Merged with the bots' locks
held. **Pushed to GitHub on his "Yes, push" (about 17:45 Pacific; `research/drafts/loop-v2/APPROVED.md`).** See
"2026-12-16 (evening)" in `RESEARCH_LOG.md`.

Before that: 2026-12-16, about 11:00 Pacific. **The research loop was audited on the owner's request. This was
read-only work: no run, no trial, and nothing live touched.** `research/drafts/loop-v2/` holds:
- the stage-by-stage audit (`AUDIT.md`);
- a memo grouping all 67 failed cards by why they failed (`FAILURES.md`): 28 no better than their twins, 23 with no
  edge even before costs, 8 with too little data, 6 lost to costs, and one each to market exposure and G9 alone.
  5 failed on data they had never seen. An independent recount from the ledger matched every group;
- a five-part plan (`PLAN.md`): a power check before any card, a family budget for G9, a weekly reading of every live
  bot with fixed checkpoints, a failure scorecard and build lessons.

**The plan waited for his yes. He gave it the same day, and it was built that evening (above).**

Before that: 2026-12-14, about 15:45 Pacific, by the parent session. **The stack bot (card H043, Stack 2's long-short
stock stack; SHADOW, UNPROVEN, paper only) is merged into this folder and switched on** (ef438dd merged at 15:19:57,
faef669 switched on at 15:34:49; 4,529 tests passed first; the ticks after both exited 0). Its first run is after the
close of Tuesday 12-15 (due 13:17 Pacific), and the evening review copies its one line into that evening's note. D09's
first paper day was clean (every phase, CHECK, the paper book equal to the shadow book); the Alpaca paper mirror's two
closing-auction buys expired unfilled at Alpaca, which the paper spec expects (A6). See "2026-12-14" below.

Before that: 2026-12-13, about 10:15 Pacific, by the parent session. **Stack 3 (H044, the Halloween effect on five
equity funds) was chosen by a written score, carded before any data run, built, tested blind, reviewed and run once:
REJECTED (G3, G9).** It made +7.20% a year over cash after costs (Sharpe 0.51), but beat only 92% of the same
six-month holdings shifted in time (twins p 0.077), and its deflated Sharpe ratio was 0.74 against 0.95. Stack 3 stops.
See "2026-12-13: Stack 3" below. Earlier that morning B037 (D09's honest sale reason) was merged on the owner's
"Yes, merge it" (f34a63c, 07:39:42). Before that: 2026-12-12, about 20:45 Pacific. **Stack 2 (H043, long-short stocks) was
built, tested blind, reviewed and run once: REJECTED.** It made -0.49% a year after costs, no better than random
stocks (twins p 0.363). Its shadow bot is being built, to start after the close of Tuesday 12-15, UNPROVEN. See
"2026-12-12 (evening)" below. Before that: **Gates v2 is in force: the owner's yes,
plus three noise tests at 1.5%, 3.0% and 1.0% against a 5% limit. Stack 1 (H042) was built, tested blind, reviewed
and run once: REJECTED.** It made +4.70% a year over cash, but no more than the same holdings shifted in time (twins
p 0.416), and it lagged a plain SPY and IEF mix (alpha -1.6% a year). Stack 1 stops; there is no stack bot. The
running bots are unchanged. Pushed to GitHub on his "Yes, push" (about 13:55 Pacific; `research/drafts/stack-1/APPROVED.md`). See "2026-12-12 (afternoon)" below.

Before that: 2026-12-11, about 23:55 Pacific, by the parent session, after the owner's "right now" (about 16:35) to
when D09's paper stage should be built. **D09's paper stage is built, tested blind, reviewed independently and merged
into this folder (fast-forward to a1e6d51 at 22:33:28, no run in progress). On the owner's two yeses (about 23:15): D09
is promoted to the paper stage from the decision of Monday 2026-12-14 (stage event 1), and its Alpaca paper mirror is
switched on (8fd343e, after `qlab stockbot mirror-check` passed).** Its picks do not change; it stays UNPROVEN. One
older flaw found on the way is in the bank as B035 (open). Nothing pushed. See "2026-12-11 (night): D09's paper stage"
below.

Before that: 2026-12-11, about 16:30 Pacific, by the weekly research sprint (run Friday after the close as the sprint
of Saturday 12-12; write-up `reports/weekly/2026-12-11.md`). **The live week was clean on all three sides; D09 reached
ten clean sessions; four new cards (H038 exits, H039 carry, H040 trend-guarded modelled put-writing, H041 the owner's
stack) were run in one batch and all were rejected; O03, a weekly put spread for the options bot, is registered
forward-only.** On the owner's words in the sprint's chat ("i want something that works", downloads "Yes, all of it",
"Keep 6"; `research/drafts/slate-4/APPROVED.md`). Nothing pushed, nothing promoted, no live code changed. See
"2026-12-11: weekly sprint" below.

Before that: 2026-12-05, about 09:40 Pacific, by the options-bot session. On the owner's request of 2026-12-04 and
his "continue your work and accept everything" (about 22:15): **the options bot is built, tested, reviewed and
merged into this folder (00:53:47, fast-forward, locks held); it runs in shadow, UNPROVEN, from Monday 2026-12-07,
first decision 15:45 New York (12:45 Pacific).** Two cards, O01 (the weekly at-the-money SPY put) and O02 (the
one-session put), each against a control holding SPY at the put's delta. Pushed to GitHub at about 07:50 Pacific
on his "push it" (later commits wait for his yes); no order is possible. On his "add the options bot to the
evening check-in" (that morning) the evening review reads it too: step 6 of `prompts/evening-review.md`. See
"2026-12-05 (overnight): the options bot" below and `reports/options/2026-12-06.md`.

Before that: 2026-12-04, about 19:15 Pacific, by the stock-batch-2 session, on the owner's "Yes, this weekend": **the
weekend's second stock batch wrote no card.** Three literature notes found no stock idea with published support after
its own sample and enough bets on the lab's data that is not a variant of a rejected one, so nothing was tested and the
ledger is unchanged (214 counted trials, 8 lockbox looks). Write-up `reports/weekly/2026-12-05-stock-batch.md`; see
"2026-12-04 (night)" below. Earlier that evening (about 18:15), the stock-gates session, on "Yes, option A": the stock
versions of gates G1 and G5 are built, reviewed and merged (feba986), the stock noise test passed (1 of 200 no-edge
rules, 0.5%), and **H037, the first stock card, was rejected before its lockbox** (its twins did as well: p 0.367). See
"2026-12-04 (evening)" below. Before that the same day: the weekly research sprint (run early, counted as the sprint of
Saturday 12-05) registered H037 and wrote the first monthly review (`reports/monthly/2026-12.md`) and the week's
write-up `reports/weekly/2026-12-04.md`. Everything is paper trading.

## Where things stand in one paragraph

The lab is built and tested. Eighteen hypotheses have been run through the pipeline in two batches: sixteen
are rejected, two (H004 month-end rebalancing flow, H007 month-end Treasuries) passed their gates, an
independent audit, their single lockbox look and a red-team review, and are listed in **shadow** with a
coin-flip control bot each. Neither is proven; the red team rated both "weakened" and H007 starts on watch.
**The second batch (2026-11-28)** was the owner's request: mean reversion (his Bollinger Band idea) and rules
that trade all month. Six ideas were tested and none passed (see "Research"). **The daily schedule is on
since the evening of 2026-11-21** (the owner's yes): the tick runs under launchd (every 2 minutes since
2026-11-23), and two short Claude check-ins run on weekdays. The first live session, Monday 2026-11-23, ran
three of its four phases; the closing window was missed and the cause fixed that evening (see "First live
day" below). On a second yes the same
evening the weekly research sprint was scheduled for Saturdays. Its first real run (2026-11-28) stopped early
because the Mac went to sleep; the batch was then run by hand the same evening. The monthly review is
not scheduled. **Discord is connected** (the owner stored the webhook himself on 2026-11-21). The broker
paper account is not connected; the built-in simulator is the book.

## Overnight 2026-11-29 in one paragraph

The owner stored Alpaca paper keys and asked for intraday bots that fight it out on past data. Built and
committed that night: one-minute bars for the 21 funds since 2016 (`qlab minute download|check|spreads`),
measured spreads, the intraday engine (`qlab/intraday/`, conventions 1.3, 209 tests of its own), contest
statistics and a runner (`qlab/research/contest.py`, `league.py`), and 16 draft rules coded and tested on
synthetic prices (`research/drafts/league-1/`, `qlab/intraday/rules_a.py`, `rules_b.py`). **No draft has been
run on real prices.** Batch 2's six results were all re-computed independently and match. The whole suite
passes. Nothing is pushed. Weekly usage after that night: about half of the Fable allowance.

## What exists and how it was checked

| Part | State | Checked by |
|---|---|---|
| Data layer (Yahoo daily bars for 21 ETFs, T-bill yield, Cboe VIX to 2026-12-23, no longer downloaded; cache with provenance; quality checks) | working | `qlab data refresh`: all series usable; raw closes agree with nasdaq.com within 0.1% on 99.96%+ of days (SPY, IEF, TLT, last ten years) |
| Second price source (since 2026-12-25): the 21 funds' stored prices beside Alpaca's every night after the backup; a flag only, no bot reads it | working | the bots' first 23 sessions: 966 opens and closes, the widest 0.05% apart, all 25 dividends the same; planted wrong prices are named (`tests/test_price_check.py`) |
| Exchange calendar helpers (holidays, early closes, month positions, option expiry) | working | tests |
| Backtest engine (night/day segments, auction fills, costs, cash accrual) | working | hand-computed portfolio to the cent; dividend and weekend-interest tests; independent clean-room replication of five strategies |
| Look-ahead scramble test | working | planted look-ahead is caught; all strategies pass |
| Statistics (Newey-West t, coin-flip twins, bootstrap, PSR and DSR, PBO, Holm and BH, alpha regression) | working | each against a known answer |
| Research pipeline (cards, ledger, gates, lockbox-once, reports, promotion) | working | integration test; 79 trials and 3 lockbox looks recorded |
| Gate calibration | passing | 1 of 200 no-edge strategies passed G1 to G5 and G8 (0.5%; limit 5%) |
| Stock gates (option A, 2026-12-04): a stock G1 and G5 (`gates.pre_lockbox_stocks`), every other gate as for funds; a stock card is never promoted without a passed ranks 201-400 replication look | working | 254 tests written from the spec alone (55 planted faults, all caught); a mutation pass on the code (72 faults, 69 caught, then tests for the other 3); an independent review (`research/audits/stock-gates-review.md`, no blockers) |
| The counted runner for stock cards (`qlab research run H0xx` hands a stock card to `qlab/research/stock_runner.py`) | working | first used on H037 (2026-12-04); refuses an uncommitted card, code, tracked file or data file, and a new or empty ledger |
| Stock gate calibration (`qlab noise-test --stocks`) | passing | 1 of 200 no-edge stock rules passed G1 to G5 and G8 (0.5%; limit 5%), 2026-12-04 (`research/reports/noise_test_stocks.md`) |
| Daily backups of the three ledgers (and the options bot's, the stock bot's paper book and, from 2026-12-25, Stack 2's records and both bots' stored inputs) at 21:30, 14 days kept, in ~/coinflip-lab-backups and the Desktop folder (docs/BACKUPS.md); added 2026-12-04 on the owner's yes | installed | one restore tried on 2026-12-25: the same totals |
| The options bot (`qlab/optionsbot/`, `config/optionsbot.yaml`, `docs/OPTIONS-BOT.md`): cards O01 and O02, two baselines, eight neighbours, a delta-matched control each; its own process started by the fund tick; shadow only, UNPROVEN; merged 2026-12-05 00:53 Pacific, first session 2026-12-07 | installed, not yet run on a session | 666 tests (521 written blind from the SPEC, 110 of 112 planted faults caught); an independent review (`research/audits/options-bot-review.md`, no blockers, its fixes made); a first live read of the chain (`research/drafts/options-1/FIRST-READ.md`); the first tick after the merge exited 0 and the bot's first run found nothing due |
| The data fence (`qlab/data/minute.py`) also admits Alpaca's options chain, option snapshots and option trades (market data only, OCC symbols checked), on the owner's yes of 2026-12-04 | working | a test proves every trading path and host still refused |
| Paper simulator, risk manager, tick, reports, dashboard, Discord sender | working | 100 tests; 10-session replay with the real bot list, 40 of 40 phases, all decisions matched on final data (re-run 2026-11-21 after the report change) |
| `Q status` as the check-ins' fact sheet (calendar, tick age, data freshness, alerts, each bot's ladder and last decisions, disk) | working | tests for holidays, the early close, stale data and alert roll-up |
| Daily report and digest say what each bot decided (shadow bots included) | working | test; seen on the replayed October month-end |
| Alpaca paper adapter | built, disabled | offline guard tests only (refuses non-paper URL and non-PK keys); never connected |
| Monitor (each bot since promotion against its history and its twins) | working | run on the post-cutoff slice |
| launchd tick job | **installed and loaded** (2026-11-21); **reinstalled 2026-11-23** at app priority (`ProcessType Interactive`, was `Background`), every 2 minutes (was 5) | first live day below; after the reinstall, three runs under the new job exited 0 with an empty error log |
| Live runs read the clock after start-up and before each decision; a run over 3 minutes warns | working (2026-11-23) | tests: a 13-minute start-up still runs the closing phase; a cutoff passing mid-phase refuses the order; one slow-run warning a day |
| Live price lookups (Yahoo through yfinance) | working on past data | official opens for 2026-11-20 match the cache; latest-price and VIX calls return and are rejected as stale on a weekend, as they should be. Never used inside a live window yet |
| Daily Claude check-ins | **two desktop scheduled tasks created** (2026-11-21): `coinflip-morning-check`, `coinflip-evening-review`; since 2026-12-26 both run one command, `Q brief --send`, which writes the daily message from the records of all six bots | `tests/test_brief.py`, `tests/test_checkin_prompts.py` |
| Weekly research sprint | **desktop scheduled task created** (2026-11-21): `coinflip-weekly-research`, Saturdays about 10:00 Pacific | first real run 2026-11-28: started 10:22 Pacific, committed three strategy classes (e0a6cb5), then lost its connection at 12:50 when the Mac slept on battery. No card, no run, no write-up. It has not yet completed a run |
| Promoted rules are frozen and checked | working | each bot entry carries a behaviour fingerprint; a test fails and `Q status` says CHANGED if strategy code a listed bot uses is edited (tested with a planted edit) |
| Monthly review prompt; headless wrapper | written, not scheduled | wrapper syntax check only. The terminal `claude` on this Mac is not signed in, so the headless route cannot run until the owner signs it in |

Tests: 3,126 collected, the whole suite passing (exit 0; 2026-12-11 about 15:58 Pacific, after slate 4: the builder's 40
tests, 93 cases written blind from the cards, and two strict-xfail regression tests for the open bank fixes B033 and B034).
Before that: 2,990 passed, 1 skipped (`.venv/bin/python -m pytest`, 2026-12-05 about 00:50 Pacific on branch options-bot
as merged: the options bot added 666 tests and 4 backup tests). Before that: 2,321 passed, 1 skipped (2026-12-04
evening on branch stock-batch-2, after a
one-line test fix: since H037's report was committed (50d2a75), `test_fund_reports_render_exactly_as_committed` read
the spread table the stock runner keeps beside a stock report as if it were a report, and failed; it now skips that
file by name).

**First live day (Monday 2026-11-23):**
- PRE_OPEN, POST_OPEN and POST_CLOSE ran. The two coin-flip controls bought IEF and TLT at the official open.
  All six Discord messages were delivered; both check-ins ran (05:46 and 13:26 Pacific). The decision check
  recomputed 6 decisions on final data: 0 differed. Paper equity $10,014.08 (+0.14%), from the controls only.
- PRE_CLOSE was SKIPPED: no run happened inside 15:20 to 15:45 New York. The Mac was awake (no sleep in
  `pmset -g log`). A run launched at 15:11:32 took 13 minutes; `tick()` read the clock before start-up, so it
  acted as if it were 15:11 and did nothing, and launchd started no other run until 15:50. The job had
  `ProcessType Background`, which lets macOS throttle it, and the Mac was swapping. Earlier that day runs were
  19 to 36 minutes apart three more times.
- Effects: no overnight decision logged for either shadow bot; the controls held IEF and TLT overnight because
  their exits at the close never went out (the next open puts them back on their rules).
- Fixed that evening, on the owner's yes: the clock is read after start-up and before each decision (and
  again for the order cutoff), a run over 3 minutes posts a "Slow tick" warning once a day, and the job was
  reinstalled at app priority every 2 minutes.
- SPY fell 3.6% on 11-20 and rose 4.7% on 11-23; a fresh Yahoo download matched the cache. The cached
  11-23 close (722.51, taken at 16:13) differs from Yahoo's later figure (722.29) by 3 bp.

**First live week (2026-11-23 to 11-27), and four fixes from its review:**
- 15 of 16 phases ran; since the tick fix the closing phase ran within two minutes of its window opening
  every day. The decision check recomputed 42 decisions on final data: 0 differed. Paper equity $10,021.09
  (+0.21%), all from the two controls. All 10 check-ins ran and all 19 Discord messages were delivered.
- Fixed on the owner's yes, 2026-11-27, none of them touching a trade:
  1. Notes: the evening note of 11-25 printed ",029.77" for "$10,029.77" because the text went in double
     quotes. `qlab note --text -` now reads standard input, and all four prompts pass the text through a
     quoted heredoc (`tests/test_note.py`).
  2. Monitor: the two controls had no `promoted` date, so `qlab monitor` always gave them 0 sessions. A
     control now takes the date of the bot it twins, and `promote` writes the date on new controls
     (`tests/test_monitor_dates.py`).
  3. VIX: Cboe's own file has 35 rows dated on closed days (Thanksgiving 2026-11-26 among them) and a few
     extreme intraday prints (2026-11-23 low 15.39). Research already used only the close, reindexed to
     sessions; `qlab data check` now reports both (`validate.check_index`, `tests/test_vix_quality.py`).
  4. Release calendar: `data/reference/macro_release_dates.csv` now carries the BLS-scheduled CPI and
     payrolls dates for December 2026 through December 2027, each read on two bls.gov pages (see its README).

**Switch-on checks (2026-11-21, a Saturday, so no live session was possible):**
- Discord: the owner's `Q notify-test` was delivered (HTTP 200), and so was an ops note sent from the bare
  environment the background job runs in. Nothing in Discord was created or changed by Claude.
- The tick ran three times under launchd (one forced, two on its own five-minute timer), exit code 0 each
  time, nothing in the error log. A tick takes about 0.3 seconds when nothing is due.
- A full data refresh in the bare environment launchd gives the job took 39 seconds: 23 series, all through
  2026-11-20 (the FRED cross-check series was skipped, as before).
- Monday's pre-open phase was rehearsed in a throwaway sandbox from Friday's bars, with the real bot list: it
  ran clean. H004 (shadow) asks for SPY on Monday; H007 (shadow) is flat until its window opens on 11-25;
  the two coin-flip controls queue simulated opening orders (IEF and TLT). The real book was not touched.
- The morning check-in was run once from the app's scheduler: it read its checklist, ran `Q status`, saw the
  market was closed, replied with one line, recorded no note, and finished in 14 seconds without asking for
  anything. That run used the model the app picked (`claude-opus-4-6`). The session-day branch of the
  checklist (reading the report, `Q monitor`, `Q note`) has not run in a scheduled session yet; the same
  commands work by hand.
- The research sprint was rehearsed from the app's scheduler with its dry-run flag set
  (`var/SPRINT_DRY_RUN`, removed afterwards): it read its checklist, ran the preflight, noticed uncommitted
  changes it had not made (mine, since committed), counted 126 tests, found it had web search, a page
  reader and general-purpose agents (it will run the lab's roles by handing each agent its role file), and
  stopped without writing anything.

## Research

See `STRATEGY_REGISTRY.md` (generated) and `RESEARCH_LOG.md`.

- Rejected before the lockbox, first batch: H001, H002, H003, H006, H008, H009, H010, H011, H012.
- Rejected before the lockbox, second batch (2026-11-28): H013, H017, H018, H019, H020, H022.
- Passed everything to 2021, then failed its lockbox look: H005 (FOMC day).
- In shadow: H004 (20% of virtual capital), H007 (10%), each with a coin-flip control bot.
- Parked: H014 and H015 (need minute bars), H016 (too few observations).
- Rejected before the lockbox, slate 4 (2026-12-11): H038 (the owner's exits on SPY), H039 (Treasury carry), H040
  (trend-guarded modelled put-writing), H041 (the owner's signal stack of the three). Registered forward-only: O03.
- Rejected before the lockbox, the first stock card (2026-12-04): H037, the earnings-announcement premium (twins p
  0.367, t 1.79, alpha t 0.59).
- The weekend's second stock batch (2026-12-04, night): no card. Three families were read and closed before a card
  for the lab's data: trading windows after earnings reports, month-end cash selling, and other dated SEC filings
  (`research/papers/2026-12-05-*`).

Lockbox figures (T4, 2022-01-03 to 2026-11-20, one look each): H004 +4.9% a year, Sharpe 0.75, t 1.9, beat
86% of twins. H007 +1.0% a year, Sharpe 0.19, t 0.4, beat 90% of twins. H005 -0.2% a year.

**Second batch (2026-11-28): mean reversion, a trend sleeve, report days.** Backtests to 2021, after costs,
in excess of T-bills. Details and the reading behind them are in `RESEARCH_LOG.md`.

| Id | Rule | Mean a year | Sharpe | Winners | Beat its twins? | More than holding the fund? | Failed |
|---|---|---|---|---|---|---|---|
| H017 | The owner's Bollinger Band rule on SPY | +4.58% | 0.37 | 76% | yes (p 0.003) | no (alpha t 0.17) | G2, G8, G9 |
| H018 | The same rule on nine sector funds | +5.82% | 0.37 | 72% | no (p 0.11) | no (0.37) | G2, G3, G8, G9, G10 |
| H019 | Own SPY after falling days | +7.74% | 0.53 | 70% | yes (p 0.002) | no (1.25) | G8, G9 |
| H020 | Own SPY after a high-volume fall | +0.26% | 0.04 | 54% | no | no | six gates |
| H022 | Slow trend on five funds | +5.24% | 0.60 | 42% | no (p 0.36) | no (1.44) | G3, G8, G9, G10 |
| H013 | Own SPY into CPI and payrolls days | +1.49% | 0.26 | 57% | no (p 0.10) | no (0.56) | seven gates |

Holding SPY throughout earned +9.58% a year at a Sharpe ratio of 0.51 over the same years. H019 is the near
miss (nine of eleven gates passed); it is rejected and is not to be rescued with a filter. The band rule's losses came
from the trades that took longest to "come back": all nine trades longer than 20 sessions lost, the worst
-22.0% (September to October 2008). Nothing was promoted.

**Watch items**
- H007 is below the 5th percentile of its own history over the 101 sessions since 2026-06-30 (-5.2%, four
  trades). It may not move from shadow to paper until a written review clears this.
- H004 and H007 share a leg: on H004's bond days their daily correlation is 0.92. Treat them as about
  one and a half bets, not two.
- Both survivors depend on a handful of sessions each month (H004: the fourth-to-last; H007: the last).

## League 1 (2026-11-29) in one paragraph

On the owner's "yes, run the rounds." (`research/drafts/league-1/APPROVED.md`) the 16 intraday drafts and their
31 neighbours ran on 2016-04 to 2019-12 (`qlab league 1`). Every run passed the look-ahead test. One baseline met
the four conditions: **L08**, buying SPY one minute after a large up opening (+3.27% a year after costs, twins p
0.030). The field-wide luck test failed (SPA p 0.414: the best Sharpe, 0.96, is below the 1.16 expected from the
best of 47 no-edge rules), so no champion could be named. In round 2 (2020 to 2021) L08 made +4.69% a year but
did not beat its twins (p 0.106) and has 234 trades against the 300 required. The 2022-onward years were not
opened. A clean-room recomputation of L08 matched (two cent-exact ties aside; conventions 1.4). Every run is a
trial in the ledger. The owner then asked for more ideas ("buy the rumor, sell the news" before CPI and payrolls,
support and resistance, anything creative): six literature notes are in `research/papers/2026-11-29-*`, and
slate 2 is being drafted from `research/drafts/slate-2/BRIEF.md`.

## Slate 2 (2026-11-29) in one paragraph

On "Yes, run all nine" the seven daily drafts ran as H021 and H023 to H028 and the two intraday drafts as league 2.
All nine were rejected. The owner's own idea in both forms: "out the day before" (H028) -0.15% a year, "out at the
open of the release day" (H025) +1.27% a year, t 1.02, no better than its twins. The near miss is H023, SPY in the
even weeks of the FOMC cycle: +8.96% a year, t 3.88, beat 99.8% of its twins, alpha t 2.12, rejected only by G9
(deflated Sharpe 0.945 against 0.95). It stays rejected. Both intraday rules lost before costs. Clean-room
recomputations match to four decimals. On the owner's "if none of them still work, turn up the creativity a
notch", slate 3 started from `research/drafts/slate-3/BRIEF.md`.

## Slate 3 (2026-11-29) in one paragraph

On the owner's "turn up the creativity a notch": eight daily rules from flows and calendars (risk-control
re-levering, the mid-month payday, tax-date settlement, VIX settlement Wednesdays, new moons) and from combinations
(an SPY/IEF vote, a walk-forward sector forecast), plus EFA the night after a US fall. Registered as H029 to H036;
all rejected. Best: H035, the SPY/IEF vote, +8.58% a year, t 3.31, but no better than its twins (p 0.094) and no
alpha. Clean-room checks of H030 and H035 match. Next, per the owner: the stock scanner (league 4), which needs his
yes on two downloads and on short selling.

## League 4, the stock scanner (2026-11-29 night): the final; no rule passed; D09 runs as an UNPROVEN shadow bot

On the owner's "top 200 only", "Stay buy-only", "Yes, both", "Same as the close", "Require it in the final" and the
fallback "still upload the closest possible bot" (all quoted in `research/drafts/league-4/APPROVED.md`): five drafts
(D01-D05) on 2016-19, second tries D06-D09 on 2020-21, and the held-back final on 2022-01-03 to 2026-11-27, opened once
per rule. Bugs found and fixed with re-runs: the fund-scale panel bug (P15), Alpaca outages and placeholder bars
(conventions 1.5, 1.6), missed corporate actions (`data/reference/sp500/action_corrections.csv`). Three independent
clean-room audits matched D06, D08 and D09 exactly. **The final: none passed** (`research/reports/league-4/final.md`):
D06 -0.4% a year after costs (twins p 0.002 for the third time; costs 18.9%), D08 +4.0% (p 0.391), D09 +16.0% (p 0.078,
t 1.44 against its 3.0). By the pre-registered fallback, **D09 runs as the daily shadow bot, labelled UNPROVEN**
(`docs/STOCK-BOT.md`, `config/stockbot.yaml`, `qlab/stockbot/`); the red-team memo (`D09-red-team.md`) rates it
weakened, close to broken as a profit claim (about 60-80% of its return is a 1.3 beta), and sets its stop rules.

## 2026-11-30: the stock bot's fixes and the improvement bank

On the owner's "Yes, fix them" (the remaining findings of the bot's independent review and the red team's stop rules),
built in a separate worktree while the bot's first live day ran on the old code, and merged after that day's REFRESH:
- **Its own process.** The fund tick only starts `qlab stockbot tick` and returns. That run has its own lock, a time
  budget, and no bookkeeping in the fund bots' order windows or the run-up to its decision.
- **Catch-up in full.** However long the Mac slept, holdings are carried, and one summary message goes out.
- **The nightly self-check (`CHECK`, 16:50 New York).** It rebuilds each decision from the stored data, tells a revision
  of the data from a bug, and records incidents.
- **Stop rules C, D and F**, and `resume` counting from the owner's restart.
- **The cash rate** in the pretend account.
- **Safe `run-phase` windows and dry runs.**
- **A Friday summary with a live test against 500 twins.**
- **Twins' volatility measured with history** (conventions 1.7; league 4 keeps 1.6).

The owner's own idea, **the improvement bank** (`research/bank/`, `qlab bank`):
- every change is one change in one of four lanes (fix, rule, watch, evidence), with a guard against overfitting;
- `spent-data.yaml` lists the data each rule was already judged on;
- 31 fixes are entered, each with its regression test: 20 from the first review and the red team, and 11 from a
  second independent review of the fixes, done before the merge.

D09's forward test is pre-registered (`research/bank/D09-forward-test.md`). The fastest honest route to more evidence
is E001: D09 unchanged on S&P 500 stocks ranked 201 to 400. That needs a download and the owner's yes.

## 2026-11-30 (midday): the research loop from the owner's guide

The owner sent Ray Fu's guide "How to Build a Self-Improving AI Trading Research Loop" and asked to build on it with
the research already done. Most of the guide was already the lab: separate research agents and a skeptic (the red
team), cards that write the prediction down before any run, a lockbox opened once, doubled costs (G4), stability
through time (G5), the deflated Sharpe ratio over every counted trial (G9), a kill switch in code, and every decision
logged. What was missing is now built (branch `research-loop`, `research/memory/README.md` maps each step):
- **Discord shows every fund bot's would-be result.** A shadow bot holds nothing in the paper book, so the daily
  report showed H004 and H007 at $0.00 whatever their rules did. It now shows each bot's result since promotion from
  `qlab monitor` (engine, net of costs, over cash), with its coin-flip control and the range its history gives.
- **The memory** (`qlab memory search|show|regimes|lesson`): one place to ask "have we tried this, what happened, in
  what kind of market, and what did we learn?" It reads the ledger, the cards, the league reports and the bank, and
  adds lessons (`research/memory/lessons.yaml`, append only) and results split by market regime (rising, falling,
  choppy, volatile, from SPY alone, fixed before any result was split). It never opens a lockbox.
- **The weekly critic** (`qlab critic`): each live bot against the range its own backtest gives for a stretch that
  long, its coin-flip control and its stop rules; it writes `research/reviews/review-<date>.md` and a lesson for
  anything outside its range. It never changes a bot.
- **At most five tested changes per rule** in the bank (the guide's cap of three to five rewrites).
- **The research agents check the memory first**, and name what they checked. A lesson may shape a design, never a
  parameter, and the data it came from is spent for the idea it inspires.

What the regime split showed: D09's big swings by regime were the market's moves times its beta of 1.30. After the
market's move its edge is small and spread across all four regimes, so a regime filter would not make it more
proven. H004 earns most of its edge in volatile markets (+23% a year after the market, t 2.5), which fits its
mechanism. H007's edge is steady outside volatile markets.

## 2026-11-30 (evening): live on the new code; E001 held for an SEC-filing filter

- **The switch-over.** The self-check's dry run on a copy of the live ledger first failed: XEL came back to the top
  200 for December after 2023 and nobody had downloaded its 2024 to 2026 bars, so the replay (and the next morning's
  decision) could not be built. Fixed (bank B032: the month-end REFRESH now backfills a returning stock's missing
  years), XEL's years fetched, the dry run passed, and the live folder was fast-forwarded to the tested branch at
  13:54 Pacific. The first live self-check ran at 13:55 in the bot's own process: the decision matched its replay,
  the session is clean (1 of the 10 in a row needed before paper), no incidents.
- **The bot's first day.** D09 bought SNDK at $89.83 at the close (its other pick was a renewal of a position its
  history already held, which a flat book never buys); the control bought MCHP. SNDK's measured half-spread at
  15:30 was 1.2 bps against the model's 5.3.
- **The monitor's label.** The evening check-in noticed H004's +5.93% labelled "inside its expected range" above a
  range topping at +1.56%: the monitor now flags results above the range too ("suspect a bug or luck"). It is SPY's
  rally (about +5.6% from 11-20 to 11-27) while H004's rule held SPY.
- **E001.** The look is held, on the owner's word, to test a news filter in the same batch. Alpaca's news feed starts
  on 2026-04-29, so it cannot mark 2016 to 2026; the owner chose SEC filings instead (8-K items: 2.02 earnings, 4.02
  restatements, 5.02 departures), fetched with a generic program name (the SEC accepted it without an email). The
  data fence now admits Alpaca's news (data only). E001's price download runs tonight.
- **E001's data, checked before the look (late evening).** The download ended at 17:37 with nothing missing. The
  conventions' corporate-action checks, run on the band before any result, found errors the top 200 never had and
  fixed them: the member list names KORS and CPRI (2016 to 2018) and CCE and CCEP (2016) twice, so each now counts
  once (the band is 552 stocks); Alpaca's ARNC file turns into the spun-off Arconic Corp. on 2020-04-01, so the
  band's ARNC ends the day before; and 13 corporate actions were corrected by the table's written methods (false
  nights up to -77% and +24%, from spin-offs such as Sandisk, Ralliant and Vylor, a merger's cash and Under Armour's
  share classes). Details and what was left as is: `research/bank/E001-plan.md`. The look still waits for R001.
- **The Saturday sprint** now runs the critic, works the improvement bank and, on the first Saturday of each month,
  the portfolio review (owner's yes; `docs/IMPROVEMENT-LOOP.md`). This Saturday, 2026-12-05, is the first of the month.

## 2026-12-01 (after midnight): R001 built; E001 and R001 looked at once each, and neither passed

On the owner's word before he went to sleep ("keep running and take your time, accept everything automatically using
your best judgement"), the session building R001 took the two steps that waited on his yes: the SEC download and the
batch look. Details in `RESEARCH_LOG.md`; the decisions are written down there and in `research/bank/E001-plan.md`.
- **SEC data** (`data/reference/sec/`): every ranked key's company (695 of 697; First Republic and Signature Bank
  reported to the FDIC) and 89,608 8-K filings with their acceptance times, from data.sec.gov with a generic program
  name (287 MB as served, 43 MB stored, in `data/cache/sec/`).
- **R001** (card `research/drafts/bank/R001-news-filter.md`, committed before any result after the literature scout):
  D09 without stocks that filed an 8-K with item 2.02, 4.02 or 5.02 in the formation week. Code, look-ahead tests
  and a clean-room check of the filter's inputs (600 of 600 answers agreed). Full suite: 1,903 passed, 1 skipped.
- **E001** (D09 unchanged on S&P 500 ranks 201 to 400, 2016-04 to 2026-11): **did not pass.** +10.15% a year after
  costs over cash, its twins +9.48%, twin p 0.339, t 1.27, beta 1.17. D09 stays UNPROVEN; the live test continues.
- **R001**: **rejected.** +12.23% a year, its twins +9.79%, twin p 0.092 (bar 0.05), t 1.55 (bar 3); the four
  neighbours agreed. Beside it: +2.08% a year over D09 on the same stocks, t 1.45, within luck.
- Ranks 201 to 400 are now spent for D09 and every change of it. R002 to R004 can be tested only on live data. The
  next change of D09 needs p at most 0.025 and t at least 3 (four changes left).

## 2026-12-04: weekly sprint (early); H037 waits on a gate ruling

- Four literature notes (`research/papers/2026-12-04-*`). The earnings-announcement premium is CONTESTED in large US
  stocks since 2010 (about 0 to 30 bp per report); the Treasury auction cycle, insider purchases and short-term
  momentum were dropped before a card because ten years could not prove them.
- **H037** (`research/hypotheses/H037-earnings-announcement-premium.md`, AWAITING_DATA): buy a top-200 stock five
  sessions before its report date predicted from last year's 8-K, sell after the report. About 570 trades a year.
  Code `qlab/stocks/earnings_rules.py`, 12 tests. Not run: G1 needs 10 years before 2022 and G5 a profit before 2016,
  and stock data starts in 2016. The proposal: `research/drafts/stock-gates/PROPOSAL.md`.
- Live week: H004's +6.10% is SPY's rally while its rule held SPY; H007 -0.07% (watch stays); D09 -1.03% against its
  control's -0.26% after 5 sessions (inside its range; live p 0.88). Monthly review: no kill rule near; no ledger
  backups exist; free disk 17 GB.

## 2026-12-04 (evening): the stock gates built; the stock calibration passed; H037 rejected

On the owner's "Yes, option A" (about 15:20 Pacific; `research/drafts/stock-gates/APPROVED.md`):
- **The stock gates.** A stock card now needs at least 60 trades over every session it can score before 2022 (instead
  of 10 years), and two date-fixed halves both above zero after costs, with at least 55% of years up and no year above
  40% of the profit (instead of a profit before 2016). Every other gate is the fund one. A stock card is never
  promoted on the top 200 alone: it needs a passed look at S&P 500 ranks 201 to 400 first.
- **How it was built.** The interface was written first (`SPEC.md`). One agent built the code, another wrote 254
  tests from the spec without seeing it, a mutation pass and an independent review followed (no blockers; two small
  fixes: pre-lockbox costs use spreads measured up to 2021 only, and runs refuse a new or empty ledger). Merged into
  this folder at 17:43 Pacific with the bots' locks held; the next tick ran clean and every bot's rules are unchanged.
- **The stock calibration passed:** 1 of 200 no-edge stock rules got through (0.5%; limit 5%).
- **H037 was rejected before its lockbox:** +6.28% a year after costs, but its twins (random stocks of the same
  jumpiness over the same days) made +5.98% (p 0.367); t 1.79 (needs 2); alpha t 0.59; 2020 was 52% of the profit.
  The premium in these stocks and years was about 2 bp per report: about zero. Its lockbox and its ranks 201 to 400
  look stay closed. Details in `RESEARCH_LOG.md`.
- **A caveat recorded before the run, for future stock cards:** for a rule that holds stocks over their own reports,
  the coin-flip-twin gate (G3) passes chance about twice as often as its 5% (9 to 11% on made-up markets), because the
  twins don't carry the report-night jumps. G2 and G8 keep their size. Fixing it would be a gate change (item 00a).

## 2026-12-05 (overnight): the options bot (shadow, UNPROVEN), live from Monday 2026-12-07

On the owner's request of 2026-12-04 evening and his "Yes, allow it" (20:31) to read Alpaca's options market data, by
the side session "options-bot". Write-up: `reports/options/2026-12-06.md`; details in `RESEARCH_LOG.md`.
- **The evidence** (three scouts, `research/papers/2026-12-04-options-*.md`): selling cash-secured S&P 500 puts is the
  best-supported option strategy and is WEAKENED (gross premium 1986-2015, near zero beyond market exposure for 15
  years, nothing published after costs); short-term option buying loses on average; early profit-taking and stops have
  no independent support; the premium accrues overnight. Alpaca keeps no historical option quotes and its free quotes
  are modified, so the record can only be built going forward ("make sure not to backtest").
- **The cards** (committed before any options data, 02eb45f; one clarification before any data, 6e2113a): O01 sells the
  weekly at-the-money SPY put at 15:45 New York on the week's last session and buys it back at 15:45 on its expiry day;
  O02 does the same with the put expiring at the next session, every session. $100,000 of pretend money each (one
  contract; a real one needs about $73,000), fills at the bid and ask plus Alpaca's fees, no early exits, a control
  holding SPY at the put's delta plus T-bills, four neighbours each tracked live (O01's include the owner's exits).
  Proven needs t 2.84 (O01) or 3.64 (O02) at a yearly checkpoint: at the published edge O01 needs about 21 years to a
  t of 2, so it stays UNPROVEN. Ledger: O01 and O02 FORWARD_TEST (registered as CARD at their commit); the week's cards are R001, H037, O01, O02 (four of six).
- **The build:** a SPEC first (3a4af57), a builder and a blind tester in separate worktrees, an independent review, the
  fixes, the whole suite, a first live read, and a fast-forward merge on 2026-12-05 at 00:53:47 Pacific with the fund
  tick's and the stock bot's locks held. The first tick after it (00:55:25) exited 0 with an empty error log; it
  started the options bot's first run, which created `var/optionsbot/state.db` and found nothing due (0.1 s).
- **Monday 2026-12-07 (Pacific):** 12:45 the first decision (O02 and its neighbours sell; O01 waits for Friday 12-11),
  13:20 the close message, 13:50 the self-check. Keep the Mac awake 12:40 to 13:55, as for the stock bot.
- **Stop it:** move `config/optionsbot.yaml` aside (OPERATIONS.md, "The options bot").

## 2026-12-04 (night): the weekend's second stock batch: three notes, no card

On the owner's "Yes, this weekend" (about 18:15 Pacific), a side session looked for up to four new stock ideas to run
through the stock gates. It wrote no card. Write-up: `reports/weekly/2026-12-05-stock-batch.md`.
- **What was read.** Three new literature notes (`research/papers/2026-12-05-*`):
  - **Trading windows after earnings reports: CONTESTED.** Buybacks restart after a report, but no test found higher
    returns in the open window. The one sign of employee selling afterwards is an unrepeated draft on all US stocks.
  - **Month-end cash selling: no usable long side.** Holding winners in the selling window is DEAD. Buying the losers
    after it is CONTESTED, with a t of about 0.35 to expect on the lab's 60 windows before 2022 even if it is real.
    Sorted on the window's own fall, it is short-term reversal timed to month-end, on data spent for D01 to D09.
  - **Other dated SEC filings:** nothing documented after the filing in large US stocks since 2010.
- **H037's ten-session neighbour** was weighed and not carded. On the same years it would score its t of 2.30 again,
  under the hurdle of 3 for an idea noticed in data.
- **Nothing tested**, so no trial, no look, no code. The week's card count stays at R001 and H037, two of six.
- **The bar in numbers**, from H037's report: about 10 bp per report over the twins for G3, and about 40 bp per report
  of alpha for G8, against published large-stock estimates of 8 to 15 bp. With five or six years of stock data before
  2022, the number of years is the binding limit (Needs you 00d).

## 2026-12-11: weekly sprint (the sprint of 12-12); four cards rejected; O03 registered

On the parent session's brief and the owner's words in the sprint's chat (APPROVED.md). Write-up
`reports/weekly/2026-12-11.md`; details in `RESEARCH_LOG.md`.
- **Live week, all three sides clean.** Fund bots flat (critic: H004 +6.10% above its range, the November rally;
  H007 -0.07% on watch). D09: 10 of 10 clean, -3.9% vs control -2.5%, live p 0.87, costs 0.88x model. Options bot: 5
  of 5 clean, O02 +0.23% over its control after 4 cycles (noise), O01's first sale 12-11; quotes 0.4-13 s old at
  decisions; 43 of 44 fill checks passed. Bank: B033 and B034 (open fixes, for a watched session; B034 is a prompts/
  change), W005, W006; W001-W004 at 10 sessions.
- **Read:** five notes (`research/papers/2026-12-11-*`): carry (long-only WEAKENED), trend after H022 (long-only DEAD
  for return), stacking and realistic Sharpe ratios (no record of a net 2+ for long-only unlevered ETF trading), option
  selling with the tail (Cboe's indexes paid and AI use barred; no download), strongest untested effects (best:
  dividend-payment days, needs data).
- **Downloaded:** FRED T10Y3M only (187 KB, `data/reference/fred/`, `research/drafts/slate-4/DATA.md`).
- **Tested (cards df503a2 before any run; code 7d02c9e; a blind tester's 93 cases found two disagreements, fixed
  before the run):** all REJECTED. H038 +7.39%, t 3.04, twins p 0.450, alpha t 1.35; H039 +3.11%, 7 trades, twins p
  0.743; H040 (model) +4.88%, t 3.31, 22 trades, twins p 0.287; H041 Sharpe 0.91, 95% of years up, twins p 0.714,
  alpha t 1.23 (diversification, not timing). A storage bug in T10Y3M (bond-holiday gaps) made the first run of H039
  and H041 NaN; data fixed, decisions identical, both rerun as counted trials. Ledger 236 counted trials, 8 looks.
- **No card:** forced flows (data or rescues), stand-alone trend (H022's family), a sixth idea (none strong enough).

## 2026-12-11 (night): D09's paper stage built; D09 promoted from 12-14; its Alpaca paper mirror on

On the owner's "right now" (about 16:35 Pacific), the answer to when D09's paper stage should be built.
- **How it was built.** The interface first: `research/drafts/d09-paper/SPEC.md` (648ca9e, before any code). A builder
  in its own worktree (483f94b code, 36f38fb docs, 7c43ee5). A blind tester who saw only the SPEC: 241 tests and 60
  planted wrong implementations in `research/drafts/d09-paper/MUTANTS.md` (a68a573, cherry-picked as e3e5a2a); 238 of
  241 passed on the build. The three: a missing `preconditions` health row (fixed), a test's guess at a dict's type
  (test fixed), and T22, which met an older flaw (below). Then an independent reviewer: the old and new code run side by
  side on copies of a ledger made by the old code, 2026-11-19 to 12-03 (11 sales, 12 buys, the 11-27 early close, the
  11-26 holiday, four fail-closed sessions, a KILL file): every table, all 28 messages and every phase result
  identical; 74 of 79 mutant variants killed. Its findings F3 (a failed look-up left no health record), F5 (the time
  read before a slow write, not right before the POST) and F6 (`status` could fail on a corrupt paper.db) were fixed,
  and the five surviving mutants got tests (a1e6d51, `tests/test_d09_paper_review.py`).
- **What it adds.** `qlab/stockbot/stage.py`: the stage lives in `var/stockbot/state.db` (table `stage_events`,
  append-only, hash-chained); `config/stockbot.yaml` keeps `stage: shadow` for good, and any other value or a broken
  chain makes the bot act in shadow with an ERROR. `qlab/stockbot/paper.py`: in stage paper D09's closing trades become
  orders in the lab's own book `var/stockbot/paper.db`, filled at the official close with the shadow arithmetic; the
  nightly CHECK proves the paper book equal to the shadow book to $0.005, and any difference ends the paper stage by
  itself (never the other way). `qlab/stockbot/mirror.py`: D09's own Alpaca paper mirror at 5 times the book in whole
  shares (`cls` orders, last send 15:49:30 New York; none on early-close days or catch-up runs; sells only what it
  bought in this paper stage; never shorts, never borrows, never cancels or closes anything; each order id sent at most
  once; a problem there is a WARNING and never the clean count). Commands `promote-to-paper`, `back-to-shadow`,
  `mirror-check`, and `--stage paper` for replays and dry runs. Docs: `docs/STOCK-BOT.md` section 10, `OPERATIONS.md`
  ("The stock bot's paper stage"), `docs/BACKUPS.md` (paper.db joins the nightly backup).
- **Checks before the merge.** Full suite at a1e6d51: 3,445 passed, 4 skipped, 4 xfailed (B033, B034, B035, T22 b).
  The three checks against main 9b93c30 (T50, R2/R3, the execution layer's bytes) pass and now run only with
  `QLAB_D09_PAPER_ACCEPTANCE=1`, because after the merge they would fail every later change to those files (14a10aa).
  `replay 2026-11-20 --compare` and a replay of 2026-12-11 from the 12-10 backup: decisions identical, paper equals
  shadow. Live `state.db` sha256 unchanged through every dry run (292c4898...).
- **Merged** fast-forward at 22:33:28 Pacific, no run in progress. The first tick after it created the empty
  `stage_events` table; every other table equals the 21:30 backup row for row. Both launchd jobs exit 0.
- **Promoted** at 23:17 Pacific on the owner's yes, quoted in the ledger: "Yes, promote it (Recommended)", his answer
  in the parent session's chat. Stage event 1, effective at the decision of 2026-12-14; the book carries over (19
  positions, $9,620.38). The Discord note was delivered.
- **The mirror** on his second yes ("Yes, check then turn on (Recommended)"): `mirror-check` at 23:19 Pacific passed
  (keys found, paper host only, clock 0.0 s off, account ACTIVE, equity and cash $100,000.00, fit OK, no positions).
  Before switching it on, flipping the switch in the build copy showed that the tests read the real file's switch (72
  failures, 88 errors); fixed in ca029fd so each test sets it. Then 8fd343e: `alpaca_paper_mirror: {enabled: true,
  owner_words: ...}`; merged fast-forward at about 23:43. It sends nothing before Monday's decision. Full suite on
  8fd343e (the live commit): 3,445 passed, 4 skipped, 4 xfailed, 0 failed; both launchd jobs exit 0 after it.
- **Found on the way: B035** (open, fix lane): a stock bought at the close with no official close is stored with a NULL
  entry price, and the next OPEN_BOOK fails on every run (`Ledger.set_positions`). It predates this build (reproduced
  on 648ca9e) and has never happened live; regression test `tests/test_bank_b035_missing_close.py` (xfail strict).
  For a session the owner watches.

## 2026-12-12 (morning): a stacking claim checked; the owner's question on exits answered

No card, no trial, no lockbox look; no live file, rule or schedule touched. Ledger unchanged (236 counted trials, 8
looks).
- **The stacking claim.** The owner sent a trader's short video: 23 signals, average correlation 0.13, stacked to a
  Sharpe of 2.77 with 50 of 59 months up, by "find signals that work a little, make sure they don't move together,
  stack them". He asked for it to be built on with the lab's findings. The recipe was run exactly as written on 2,000
  coin-flip on/off switches on the 21 funds (`research/drafts/stack-reel/`): a 23-stack Sharpe of 2.98 with 79% of
  months up on its pick years (2007-04 to 2014-06), 0.90 after (2014-07 to 2021-12), the same as 23 unpicked coin
  flips (0.87); it beat all its twins on the pick years and did no better than them after. Lesson recorded on H041.
- **No stack card**, because none could be fair here today: the untested fund signals with published support are
  three (seasonality, long-term reversal, volatility-managed exposure), H041's situation again; and on stocks SPY
  itself reaches a t of only 2.27 over the 5.75 pre-lockbox years. What would change that: Needs you 00g and 00d.
- **Exits (his question: do the bots need a model for when to close, since a fixed time "isn't good"?).** Answered no;
  nothing changes:
  - D09's ten sessions were a tested choice: its five-session parent D05 did not beat its twins (p 0.072); the
    ten-session variant did (p 0.016) and was then judged on 2020-2021, years it was not found in. A stock picked
    again at its exit close is already held ten more sessions (the "hold while the signal is on" exit).
  - Exits have not added edge in the lab's tests: H038's take-profit and stop on SPY were no better than stepping out
    at random (twins p 0.45); H017's "sell when it has recovered" won 76% of its trades but lost 22% on one and fell
    40%, and every trade held past 20 sessions lost. A fixed hold doubles as a time stop.
  - Options: O01's card (section 8) found early exits lowered returns in costed tests and stops dead as a source of
    return. His own exits (take profit at half the credit, stop at twice it) already run live as neighbour O01.n4, beside
    the baseline; read them at the card's checkpoints, never from a few weeks.
  - Changing D09's exit now would be a new rule: a new card, a band already spent (p at most 0.025), and a reset of the
    paper record that starts on 2026-12-14. D09's paper ledger will show how its gains arrive across the ten sessions;
    that is the evidence a later exit card would need, judged on years it was not found in.

## 2026-12-12 (afternoon): rules v2 in force; Stack 1 (H042) built, tested and rejected; Stack 1 stops

On the owner's three answers of about 09:55 Pacific ("Yes, switch to v2", "Yes, download them", "This week"; his words
in `research/drafts/stack-1/APPROVED.md`) and his "work now and finish by monday" (about 10:02).
- **Data.** Six ETFs were stored through the lab's Yahoo source: USO, DBA, UUP, FXY, TIP and BWX (`DATA.md`). FRED's
  Treasury yields were unreachable and nothing was taken elsewhere, so XA10 is out.
- **Gates v2 in the code** (e268fcb, 54dd110; merged 12:20:33): a card opts in with `gates: v2`.
  - G2 is "positive after costs" and G8 is reported, not counted. Every other gate is v1's, and old verdicts stand.
  - Noise tests: funds 3 of 200 (1.5%), stocks 6 of 200 (3.0%), stacks 2 of 200 (1.0%), all within 5%. So v2 is in
    force.
  - A v2 card is refused in code until all three have passed (`runner.check_v2_in_force`).
- **Stack 1, card H042** (b6671ce, committed before any data run): eleven ALIVE and WEAKENED cross-asset fund signals,
  27 funds, fixed equal-risk shares, a 0.25% band, 10 bp a side on the six new ETFs, scored 2007-11-01 to 2021-12-31.
  - Built (0663ec5) and tested blind from the card (66 tests).
  - Reviewed independently (`research/audits/h042-build-review.md`; no blocker; its two should-fixes and two notes
    fixed in 2f3c886).
  - Full suite 3,682 passed; merged 13:43:08.
- **The one counted run (13:45): REJECTED (G3, G9).**
  - +4.70% a year over cash after costs, Sharpe 0.51, t 2.15, 80% of years up, worst drawdown 26.4%.
  - The same holdings shifted in time made 4.53% on average: it beat 58.5% of its twins (p 0.416).
  - Against SPY and IEF it lagged: alpha -1.60% a year (t -1.98).
  - Neighbours: 4.49% to 5.99%.
  - Its return came from being invested, not from its signals' timing. This is H041's finding again, and the reel
    check's.
- **Stack 1 stops** (Tombstone; PLAN step 6). No second public-signal fund stack, no change to a sleeve or weight, no
  lockbox look, and no stack bot. Trials 240 to 244; the ledger now holds 241 counted trials and 8 looks.
- **Unchanged:**
  - D09 (paper from Monday 2026-12-14, mirror on);
  - the options bot (shadow);
  - the fund bots (shadow);
  - every schedule.
  The CostModel's default now charges 10 bp on the six new ETFs, which no bot or older card trades (a test guards
  this).
- **Left from the review for any later card on the new funds** (moot for H042):
  - `qlab data refresh` does not update the six ETFs or T10Y3M;
  - the monitor and the promotion fingerprint use `panel_for`, which a history-reading strategy cannot use.

## 2026-12-12 (evening): Stack 2 (H043, long-short stocks) rejected; its shadow bot is being built

On the owner's two pasted requests and his answers (`research/drafts/stack-2/APPROVED.md`).
- **Long-short paper research is approved (00g).** Shorts exist in backtests and paper books only.
- **H043.** Nine sleeves on the monthly top 200:
  - six published: SP06, SP11, SP12, SP19, SP27, SE05;
  - three new: N1 cross-asset catch-up, N2 sector-ETF flow reversal, N3 attention fade.
  - Each sleeve is long its top fifth and short its bottom fifth, beta-neutral.
  - Costs: conventions 1.4, plus a borrow fee of 1% a year and no interest on short proceeds.
  - It took one of next week's card slots on his yes, so the 12-19 sprint may start at most five cards.
- **Build and checks.**
  - A build contract, two builders, 125 blind tests and an independent review (`research/audits/h043-build-review.md`):
    one blocker found and fixed before any run.
  - Full suite 3,966 passed. Merged at 19:36:08.
  - Long-short noise test: 0 of 200 chance stacks passed.
- **The counted run: REJECTED (G2, G3, G4, G5, G6, G7, G9).**
  - -0.49% a year after costs (+0.15% before), Sharpe -0.26, beta 0.01.
  - Twins p 0.363: it beat 64% of random-stock twins.
  - The three new ideas were the weakest sleeves.
  - Stack 2 stops: no second long-short stock stack, no lockbox look.
- **The shadow bot (his request, whatever the test said).** It is being built (`research/drafts/stack-2/BOT-SPEC.md` and
  `BOT-SPEC-DECISIONS.md`), with blind tests written.
  - It merges only after D09's first paper CHECK on Monday 12-14 (after 14:30 Pacific), or on Tuesday 12-15 between
    06:45 and 12:00, with no tick running.
  - Its first run is after the close of Tuesday 12-15, labelled UNPROVEN.
  - One plain line will appear in the evening note.
- **D09's year-end fault**, found by the bot spec's reader and confirmed by a separate session: D09 could not decide on
  12-24 to 01-04. The fix is on branch `d09-year-end`, and the owner said yes to merging it. It was held until this
  run finished.
- **Disk.** The Mac's disk filled twice this evening, mostly with other sessions' scratch files. The owner freed about
  4 GB. The bots were unaffected.

## 2026-12-13: Stack 3 (H044, the Halloween effect) chosen, built, tested and rejected; Stack 3 stops

On the owner's pasted request (`research/drafts/stack-3/APPROVED.md`): Stack 3 tested the same day, "the highest
HONEST chance of passing the lab's gates", chosen before any return is computed.

- **The choice** (the card's notes; `research/drafts/stack-3/power/`).
  - G9 decides most of it. On the five years of stock data it needs a yearly Sharpe of 1.27 to 1.70, so every stock
    candidate scored under 1%.
  - Of what the lab can test, the Halloween effect scored highest. It has two peer-reviewed out-of-sample tests (37
    countries, and 1998-2017).
  - Its only rival needs pre-2016 stock prices the lab does not have (Needs you 00d), and it is not clearly better.
- **The card, H044** (b7f48dd, before any data run):
  - SPY, DIA, QQQ, IWM and EFA at 1/5 each from November to April, cash May to October;
  - scored 2001-08-27 to 2021-12-31;
  - gates v2, time-shift twins, four neighbours, its own noise test;
  - Tombstone: if it fails, Stack 3 stops.
  - Two amendments before the run: Amendment 1 holds the build's readings. Amendment 2 holds the review's findings and
    corrects G9's bar to about 0.82-1.00, and the honest chance from about 3% to about 1%.
- **Build and checks:**
  - 90 builder tests and 205 blind tests; 24 of 24 planted mistakes caught;
  - an independent review (`research/audits/h044-build-review.md`): no blocker, one real leak closed;
  - full suite 4,242 passed;
  - merged 10:00:04 Pacific, no tick running;
  - noise test passed: 0 of 200 chance rules.
- **The counted run: REJECTED (G3, G9).**
  - +7.20% a year over cash after costs, Sharpe 0.51, t 2.55, invested half the time.
  - Twins p 0.077: the average twin made 4.79%, and the top 5% made 7.44% or more.
  - Deflated Sharpe 0.744.
  - Both halves, the years since 2017 and all four neighbours were positive. Worst drawdown 37.6%.
  - Trials 250 to 254; the ledger holds 251 counted trials and 8 looks.
- **Unchanged:** D09, the options bot, the fund bots and every schedule. The stack bot still merges Monday after 14:30
  Pacific. Its branch must first be rebased onto today's main (B037 and Stack 3) and its tests rerun.
- **Card slots:** H043 and H044 each took a slot of the 12-19 sprint, so it may start at most four new cards.
- **Pushed to GitHub** on his "Yes, push" (about 10:14 Pacific). It covered the 36 commits from b803e40 to b28f799,
  plus this note, as a fast-forward of main only (`research/drafts/stack-3/APPROVED.md`). GitHub main = 84e7dd9.

## 2026-12-14: the stack bot merged and switched on; D09's first paper day

On the owner's request of 2026-12-12 ("BUILD IT AS A REAL SHADOW BOT, WHATEVER THE TEST SAYS";
`research/drafts/stack-2/APPROVED.md`) and the merge rule of `research/drafts/stack-2/BOT-SPEC-DECISIONS.md` item 7
(Monday after 14:30 Pacific, after D09's first paper CHECK, no bot lock held, no tick running).
- **D09's first paper day (read first, 14:36 Pacific).**
  - All five phases DONE; CHECK clean; "Paper book against the shadow book: matched on 1 of 1"; 11 clean sessions in
    a row.
  - Orders at the close, all filled in the lab's simulator: buy TTWO and URI, sell SNDK. Equity $9,494.22 (control
    $9,632.74).
  - The Alpaca paper mirror sent its two buys (11 TTWO, 2 URI). Both expired unfilled at Alpaca. Paper `cls` orders can
    do that (the paper spec's A6), so the mirror reports it without a warning. The lab's own paper book is the record.
- **Rebase.** `stack-2-bot-int` (11 commits) onto main 4ae900f, which holds B037 and Stack 3. Only `qlab/cli.py` is
  touched by both, in different places; no conflict. Head ef438dd; the bot's fingerprint is unchanged
  (8b8a12fbec213b0b), and so is the card's sha256 (1024699a...).
- **Tests on ef438dd** (in its worktree), all 89 test files in two runs: 4,529 tests, 0 failed, 0 errors, 9 skipped or
  expected failures. The bot, H044, tick and CLI files gave 1,280; the rest gave 3,249.
- **Merge.** Fast-forward 4ae900f..ef438dd at 15:19:57 Pacific. It held the tick's, the stock bot's and the options
  bot's locks for 0.09 s, with no bot process running. The next tick (15:20:26) exited 0 with an empty error log; the
  bot, still off, created nothing.
- **Switched on** (faef669, fast-forwarded at 15:34:49 the same way): `enabled: true` in `config/stackbot.yaml`.
  - `test_the_shipped_config_is_sealed_to_this_code_and_card` no longer pins the operator's switch. It still checks
    the seal, the card's sha256, the start, the capital and the control seed, and it reads a config moved aside to
    `stackbot.yaml.off` (D09's lesson of ca029fd: tests must not depend on the switch).
  - The stack bot and tick tests with the switch on: 277 passed, 0 failed.
  - `qlab stackbot status --line`: "Stack 2 [SHADOW, UNPROVEN]: not started; its first run is after the close of
    2026-12-15." The full status: config enabled, card sha ok, rules unchanged since sealed. The kill levels come from
    H043's counted run (one-year drawdown: 4.4% at the 95% level, 5.5% at the 99% level). They enter the bot's ledger
    at its first booked session; until then the status says "not set".
- **The evening review.** Step 7 of `prompts/evening-review.md` came with the merge. The task's `SKILL.md` got the four
  edits of `EVENING-STEP.md` part C with the app's tool at 15:35: five read-only commands, only `stackbot status
  --line` among the stack bot's commands, and a 290-word cap. It now equals `research/drafts/stack-2/EVENING-SKILL-NEW.md`.
- **What happens next.**
  - Tuesday 12-15: the first run, due 16:17 New York (13:17 Pacific), takes the decisions in force and queues both
    books. The evening review at about 13:25 Pacific copies its line.
  - Wednesday 12-16: the first fills, at the open.
  - Stop: `mv config/stackbot.yaml config/stackbot.yaml.off`. Its rules never change for live results.
- **Unchanged:** D09 (rule code unchanged, fingerprint 60019a4486f13fcd), the options bot, the fund bots and every
  schedule. Only the evening review's task text changed, as his request asked.
- **Pushed** on his "Yes, push" (about 15:57 Pacific; `research/drafts/stack-2/APPROVED.md`): main from 84e7dd9 as a
  fast-forward, with the 4ae900f status fix, the bot's 11 rebased commits, the switch-on, this write-up and the note of
  his yes. The bot's other branches stay local.

## Needs you

The same list, as steps, is in `~/Desktop/Claude/coinflip-lab/START-HERE.md`.

00k. **From the sprint of 2026-12-26** (details in `reports/weekly/2026-12-26.md`; nothing urgent):
    - Keep the Mac awake on Thursday 2026-12-31 until about 14:30 Pacific: both stock bots make January's list then.
    - Optional: the full text of Patro, Piccotti and Wu (2017) on closed-end fund discounts, through your library. Its
      long-only results after costs decide whether that data is worth asking about (00d).
    - The two questions kept for after 4 January (how much edge the power check plants, how G9 measures luck) now decide
      what can be tested at all: five ideas refused so far.
00j. **From the sprint of 2026-12-19** (details in `reports/weekly/2026-12-19.md`):
    - ~~**B038** and **B039**~~ Done 2026-12-24, on his "fix only the bugs on the list that change no gate or
      threshold": the monitor starts at the first moment a bot could hold anything (H004 reads +1.02%, not +6.10%), and
      SPY's dividend of 12-18 is booked late, on its own date, at the next close.
    - ~~A message line when your exit rule (O01.n4) buys its put back early~~ Done 2026-12-26 with the daily message
      (B034), on your yes.
    - Data remains the lever (00d): two more ideas were too small for the lab's data at their published sizes.
00i. ~~The loop plan (2026-12-16)~~ Done the same evening, on his "No, do it tonight after it is done": built,
    tested blind, reviewed, merged and pushed (on his "Yes, push"), with his numbers (50%, two cards a family a
    month). See the top. Still his:
    - **one older question the build turned up, not urgent**: `gates.py` reads a twins p-value of exactly 0.0 as
      missing, so a night/day edge with a t above about 8.3 fails G3. Fixing it is a gate change. Nothing waits on it.

00a. ~~The stock-gate ruling~~ Done: "Yes, option A" (2026-12-04); built, calibrated and used on H037 (rejected). One
    optional question it left, not urgent: for stock rules that hold stocks over their own earnings reports, should
    G3 use a twin test that accounts for the rule's own jumpiness (the review's S2)? It would be a gate change, so it
    needs your yes and a fresh noise test. Nothing waits on it today.
00b. ~~Ledger backups~~ Done on your yes (2026-12-04, fc2b27d): daily at 21:30, 14 days kept (`docs/BACKUPS.md`).
00f. **From the sprint of 2026-12-11** (details in `reports/weekly/2026-12-11.md`, Needs you):
    - ~~**D09 and the paper stage**~~ Done the same night (see "2026-12-11 (night)"): built, reviewed and merged;
      promoted on his yes from 2026-12-14; its Alpaca paper mirror on, on his second yes. **B035** (a missing official
      close froze the next morning; never seen live) is fixed since 2026-12-24. The original entry follows. **D09 and the paper stage:** it meets the ten-clean-sessions condition (every
      replay matched), but `qlab stockbot promote-to-paper` always refuses in this build ("this build has no order code at all, so there is nothing to
      promote to"; `promotion_check` in `qlab/stockbot/bot.py`). The paper stage first needs a build session the owner
      watches that adds the paper order path (and, if he wants, wires the Alpaca paper mirror,
      `qlab/execution/alpaca_paper.py`, with paper keys he stores himself), then his yes. It would stay UNPROVEN pretend
      money. The parent session is taking the decision up with him. (Corrected 2026-12-11 evening; the first version
      said the command needed only his word.)
    - ~~**B033** (options summary: the neighbours' fill checks)~~ Done 2026-12-24. ~~**B034** (the evening note leaves out
      the stock bot)~~ Done 2026-12-26: `qlab brief`.
    - **O03** (weekly put spread): a watched session to build a bought leg into the options bot, then your yes.
    - ~~**Cboe's data terms:** the lab reads Cboe's VIX file daily~~ Done 2026-12-25: the download is stopped, on your
      yes; no bot used it.
    - **Dividend payment dates** (for the best untested forced flow): a university database; you would check terms.
    - A cost rule for less-traded funds (country ETFs) before any country-fund card.
00c. **Disk.** 11 GB free on 2026-12-11 (15 GB on the evening of 12-04, 42 GB on 11-27); the minute-bar cache
    is 6.3 GB.
00g. **Long-short paper research (optional, not urgent; from 2026-12-12).** The lab is long-only everywhere
    (`research/CONVENTIONS-STOCKS.md`). A stack of weak stock signals needs both halves of each signal: long-only keeps
    about 0.3 of a signal's value against 0.7 to 0.8 for long-short (the stacking note). Allowing short positions in
    backtests and paper books, never in a real account, would be a convention change: your yes, with borrowing costs
    written first. Together with longer stock history (00d) it is what would give a stack card a fair test.
00e. **The options bot (new, 2026-12-05).** Shadow, UNPROVEN, first decision Monday 12-07 at 12:45 Pacific. Yours:
    - nothing to do for it to run; to stop it, move `config/optionsbot.yaml` aside;
    - optional: Alpaca's real option quotes ($99 a month plus an exchange agreement) instead of the free, altered ones;
      only worth it if the nightly fill check keeps failing;
    - real money is outside the project (about $73,000 of cash per contract);
    - ~~a push to GitHub of the last two days' commits~~ done on your "push it" (2026-12-05, about 07:50 Pacific).
00d. **Data for new stock ideas (optional; from the 12-05 stock batch; again the deciding lever after Stack 3,
    2026-12-13: on five years of stock data G9 needs a Sharpe of 1.3 to 1.7, so no stock card can be judged fairly).** No stock idea worth a card was found with the
    data the lab holds. What would open new ground, each download on your yes only:
    - **Longer stock history** (the biggest lever): a US history before 2016 that keeps companies that later failed or
      left the index. No free source is known; university databases have it under academic-use terms, which you would
      need to check first. Compared source by source on 2026-12-13 (nothing bought or downloaded):
      `~/Desktop/Claude/coinflip-lab/data-sources/pre-2016-stock-history.md`. The cheapest usable one is Sharadar's
      prices with full history ($299 a year, from 1997-12-31; its licence limits what Claude may see, so scripts would
      read the files). CRSP through Berkeley's WRDS is free but academic-only, and AI use needs written approval first.
      **Measured on 2026-12-25 with made-up prices** (`research/reports/planted_edge.md`): of stock rules that really
      earn 5% a year, 2% get through the gates on the five years the lab has, and 43% would on a file from 1998. At
      10% a year it is 7% and 74%. That helps a lot and is still not enough by the plan's lines. The lab would also
      need a rule for judging such data first: its stock G5 covers cards that start in 2016 or 2017.
00h. **The stack bot (new, 2026-12-14).** Shadow, UNPROVEN, paper only; first run after the close of Tuesday 12-15.
    - Nothing to do for it to run. To stop it, move `config/stackbot.yaml` aside (`docs/STACK-BOT.md` section 10).
    - ~~Optional: its ledger is not in the nightly backup yet~~ Done on your yes (2026-12-25), with one restore tried
      (`docs/BACKUPS.md`). The same day: it refuses to decide when a price its rules read on an earlier day is missing,
      warns when a price disappears, and says "restated" from one cent up.
    - Paper status, like D09 (`research/drafts/stack-2/BOT-SPEC.md` section 20): ten clean sessions in a row that
      include a month-end decision (about mid-January at the earliest), a paper-stage build with opening-auction and
      short orders, and your yes. An Alpaca mirror would need its own paper account of roughly $1M to $5M.
    - **Two small SEC data sets:** XBRL company figures (shares outstanding, stock pay, buybacks; about 100 to 150 MB
      for 2016-2026, an estimate) and the insider-transaction files (about 350 MB). They would allow two contested ideas;
      not recommended now.

0a. **One research-loop choice left:** whether any bot should send its orders to your Alpaca paper account instead of the built-in simulator (item 5; today the Alpaca keys are used for market data only). The weekly critic and the bank review are in the Saturday sprint since 2026-11-30, on your yes.
0. **The stock bot (shadow, UNPROVEN), live since Monday 2026-11-30.**
   - It decides at 15:47 New York (12:47 Pacific). It posts to Discord at about 12:47 and 13:20 Pacific, plus a
     summary every Friday at about 13:50.
   - Keep the Mac awake through 13:55 Pacific.
   - Moving it to paper needs ten clean sessions and your yes. Its stop rules can suspend it; `qlab stockbot resume
     --owner-yes` restarts it, on your word only.
   - Decisions that are yours:
     - ~~the S&P 500 member list ends 2026-08-18~~ done in December 2026: new months are ranked from the list plus its
       changes to 2026-12-21 (bank entry W003). Each newer copy of the source needs a new yes;
     - ~~E001, the test of D09 on stocks it has never seen~~ looked at on 2026-12-01: it did not pass (twin p 0.339);
     - whether to keep running an unproven rule at all (now failed twice on fresh evidence: the top 200's final, p
       0.078, and E001, p 0.339; its own plan keeps it running UNPROVEN unless p is above 0.5);
     - ~~whether to merge the branch `research-loop`~~ merged into this folder and pushed on 2026-12-01 (e0f1c80); the
       portfolio message followed (eec543d).
1. **Keep the Mac awake at the decision times.** Plugged in, lid open, Claude app running. The window that
   matters most is 12:20 to 12:45 Pacific on trading days (09:20 to 09:45 on an early-close day such as
   11-27); the pre-open window is 05:30 to 06:18. A missed window is logged and skipped. A bot needs at
   least ten shadow sessions with matching decisions before it can move to paper. (On 11-23 the window was
   missed with the Mac awake, because the job ran at background priority; fixed that evening.)
2. ~~Discord webhook~~ Done by the owner on 2026-11-21. To move the messages to another channel, make a
   webhook there and run `ops/set-secret.sh DISCORD_WEBHOOK_URL` again.
3. **The scheduled tasks' model, permission mode and folder.** All three were saved in Bypass permissions
   mode and run from `~/Desktop/Claude`; the morning check's test run used `claude-opus-4-6`. Each can be
   changed by editing the task in the Claude app (Scheduled, the task, the pencil).
4. **Promotions.** Nothing moves from shadow to paper, and no new idea enters the bot list, without the
   owner's yes. The weekly sprint lists what is ready here.
5. **Optional Alpaca paper account and keys** (`ops/set-secret.sh ALPACA_PAPER_KEY_ID`, then
   `ALPACA_PAPER_SECRET_KEY`), then `execution.alpaca_paper.enabled: true` in `config/system.yaml`.
6. **A decision on the proposed gate change** (validation mean at least 30% of development mean), described
   at the end of the 2026-11-21 research log entry.
7. **The monthly review** is not scheduled. Ask for it when wanted.
8. **The Saturday research sprint needs the Mac awake too** (about 10:00 to 12:30 Pacific: plugged in, lid
   open). On 2026-11-28 it slept on battery and the run died. Or ask for the sprint to be moved to a time the
   Mac is usually open (changing a scheduled job needs your yes).
9. **Minute data, and the intraday plan.** On 2026-11-28 the owner said his ideal is a bot that trades many
   times a day, and asked for bots that "fight it out". The reading and a plan are in
   `docs/INTRADAY-PLAN.md`. Everything in it starts with minute bars, which item 5 (a paper-only Alpaca
   account, opened and keyed by the owner) gives for free back to 2016. Until then H014, H015, VWAP and
   every other intraday idea stay parked. The plan also needs four decisions from the owner: an intraday
   version of gate G1 (ten years of history cannot be met from 2016), the arena as a new stage in the rules,
   the Mac awake through market hours, and (not needed) any spending.
10. **A decision on a gap in the look-ahead test.** For a near-close rule it does not scramble the decision
    day's high, low and volume, although only the closing price has a live stand-in. No card so far reads
    those fields near the close. Closing the gap changes gate G0, so it needs your yes and a fresh
    `qlab noise-test`.

## Next (for the next working session)

0d. **The stack bot's first runs (from Tuesday 2026-12-15).** After Tuesday's run (due 13:17 Pacific) read `qlab
    stackbot status`: each sleeve's decision, the queue for Wednesday's open, the data line (stocks with a bar, signal
    funds 15 of 15, ^IRX) and the self-checks. Wednesday's open brings the first fills, booked after that day's close.
    The first month-end decision is 12-31. A missed or failed run is a bug for a reviewed change; its rules never change
    because of its results.

0c. **D09's first paper week (from Monday 2026-12-14, its first selling day).** Monday 12-14 was clean (see
    "2026-12-14"). After the day's CHECK (about 13:50
    Pacific) read `qlab stockbot status`: `stage PAPER since 2026-12-14`, the line "Paper book against the shadow book:
    matched on N of N", the mirror's line, and the day's messages and alerts. A parity error is an ERROR, ends the paper
    stage by itself, and is a bug to fix in a reviewed change, never a reason to touch the rule. Mirror problems are
    WARNINGs ("Alpaca paper mirror: ... on DATE"); Monday it can only buy that day's new entries (it holds nothing yet,
    so it sells nothing). Never change anything because of a few days of paper results.

0a. ~~For the sprint of 2026-12-12: test take-profit and cut-loss exit rules on fund data~~ Done 2026-12-11 as H038:
    REJECTED (twins p 0.450, alpha t 1.35). Next sprint: the forward tests (O01, O02), B033/B034 if the owner says
    so, and a new forced-flow source if one turns up; nothing new to card from this week's reading.
    (The original entry follows.) **For the sprint of 2026-12-12 (owner's yes, 2026-12-04): test take-profit and
    cut-loss exit rules on fund data.**
    His words: sell "when theres a profit, or when the loss is only going to get worse".
    - Exits reshape outcomes but are no edge by themselves. Kaminski and Lo (2014) found stops help only when prices
      trend.
    - Write a card first, judged against its coin-flip twins on the long fund history under the gates as written.
    - It counts toward that week's six.
    - The options side of his request: done overnight 2026-12-04/05 (the options bot, O01 and O02, shadow from
      2026-12-07; `reports/options/2026-12-06.md`). His exits run live there beside O01 as a neighbour.

0b. **The options bot's first week.** After Monday 12-07's decision, read `qlab optionsbot status` and the stored
    inputs (`var/optionsbot/inputs/2026-12-07.json.gz`): how late Alpaca's free quotes are (if every book failed closed
    as "older than 20 minutes", say so; never change the rule quietly), the spreads at 15:45, the fill check. Follow-ups
    from its review: the stock bot's own corporate-actions read (`qlab/stockbot/feed.py`) may filter on the payment
    date (D09 does not read ex-date flags, so its decisions are unaffected). ~~The options bot's stored quotes are not
    in the nightly backup yet~~ Done on your yes (2026-12-25). ~~The check-ins do not read the options bot~~ Done:
    since 2026-12-26 both run `qlab brief`, which reads every bot.

00. ~~After the batch look (2026-12-01)~~ Done on 2026-12-01: `research-loop` was fast-forwarded into this folder and
    pushed (e0f1c80), and START-HERE and the report page show E001 and R001. Ranks 201 to 400 are spent for D09: its
    only fresh evidence now is its own live record.

0. **The stock bot's first week.**
   - Read `qlab stockbot status` each evening: the phases, the self-checks, the incidents. Also read
     `var/logs/stockbot.log`, where each run of its own process writes one line.
   - Triage new incidents into the bank (`qlab bank incidents`).
   - The first Friday summary, with the test against 500 twins, is due 2026-12-04 at about 16:50 New York.

1. ~~Read Monday 2026-11-30~~ Done: PRE_CLOSE ran with 1 order (H004's control selling its IEF), POST_CLOSE
   booked 1 fill, and the decision check found 0 differences (`var/logs/tick.log`). Every fund bot is flat
   until the close of 12-23 (H004's December window and H007's control) and of 12-28 (H007). (The scheduled research sprint may
   only diagnose live-side problems and list them here; fixing the live code is for a session the owner is
   watching.)
2. If the owner says go on `docs/INTRADAY-PLAN.md` and the Alpaca paper keys are stored: build the minute-data
   layer (step 1 of the plan), then the intraday engine (step 2). Read the plan and its three notes first.
   Do not register an intraday card before the data's real depth and quality are known.
3. Weekly research sprint (at most six new cards). The owner asked on 2026-11-28 for rules that trade all
   month, so rank those ahead of more month-end cards:
   - Read for mechanism families not yet tried that trade through the month (for example volatility-managed
     exposure, entry 7 of the 2026-11-21 note, and cross-asset signals). Check the registry first: six
     short-horizon reversal and timing rules on SPY are now rejected (H002, H008, H017, H019, H020, and H018
     on sectors), and none may come back with a filter.
   - Still open from the first batch: the fourth-to-last-session lead and the split of H004 into its stock
     and bond sides (the class `rebalance_flow_side` exists since e0a6cb5; no card is written). Each needs its
     own card and a t hurdle of 3, because they were noticed in data. Both are month-end ideas.
   - Done on 2026-11-28: H013 (rejected) and the trend reference sleeve (H022, rejected).
   - Stock cards can run since 2026-12-04 (option A): `qlab research run H0xx` on a card with `engine: stocks`. H037
     is rejected and is not to be rescued; its ten-session neighbour did best, which makes a card for it a new idea
     noticed in data (t hurdle 3). For an event-timed stock card, report G3's measured size beside it (RESEARCH_LOG
     2026-12-04) unless the owner rules on the question in Needs you 00a.
   - The weekend's second stock batch (12-05) closed three more stock families for the lab's data (trading windows
     after reports, month-end cash selling, other SEC filings) and did not card the ten-session neighbour (it would
     repeat its t of 2.30 on the same years, under 3). Next: one search for a free pre-2016 stock history that keeps
     failed and departed companies, and fund ideas that trade through the month (fund rules keep 20+ years).
4. Review H007's watch flag in writing after the November month-end.
5. (Covered by item 2: when Alpaca paper keys exist, connect minute data, measure how much history it really
   gives, and re-open H014 and H015.)

## Known limitations

- Yahoo data is unofficial. Its dividend adjustment has no second source. SPY's opening prices differ from
  nasdaq.com's on 0.6% of days (both survivors trade only at closes).
- Costs are a model (1.5 bps a side). No real fill has been observed yet.
- Near-close strategies (H004) decide on a price a few minutes before the close. On 2026-11-20 Yahoo's last
  one-minute price was 16 bps from the official close. The daily parity check records this gap.
- The simulator allows fractional shares; a real $10,000 account trading whole shares in the auctions could
  not match it exactly.
- No tick has run on a live trading day yet (first one: 2026-11-23). The near-close price lookup has never
  run inside a live window. One scheduled check-in has run, on a closed-market day.
- The tick's data refresh downloads the whole 21-fund universe and fails closed if any one download fails,
  even for a fund no listed bot uses. It retries on the next tick. A split into "needed" and "nice to have"
  would be less brittle; not changed the night before the first live session.
- The closing prices used to book the close are Yahoo's about ten minutes after the bell. If Yahoo corrects a
  close later, the book keeps the earlier figure.
- The three scheduled Claude tasks run from `~/Desktop/Claude` in Bypass permissions mode, so this project's
  guard hook, allow-list and agent files do not load for them; their limits are written in the task prompt
  and the checklist. The research sprint reads the web and can run commands with nobody watching: that is
  the largest exposure in the setup. It is fenced by its instructions, by the frozen-rules test, and by the
  fact that everything it can reach here is paper.
- The research sprint has never completed a run: its first real one (2026-11-28) died when the Mac slept.
- The first hypotheses were proposed by a model that has read about markets up to mid-2026. Only data after
  that, and the forward record, are fully clean.
- `claude --help` on this machine (2.1.287) does not list `--max-turns`; the wrapper relies on
  `--max-budget-usd` and a wall-clock limit instead.
