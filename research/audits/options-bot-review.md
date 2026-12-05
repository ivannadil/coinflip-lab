# Options bot: independent review before the shadow start of Monday 2026-12-07

**PAPER only, SHADOW stage.** Reviewed: branch `options-bot` at 63e06b6 (worktree `/Users/ishanv/coinflip-lab-options`),
against `CLAUDE.md`, `research/drafts/options-1/APPROVED.md`, cards O01 and O02 (with the clarification of 2026-12-05),
`SPEC.md`, `docs/OPTIONS-BOT.md`, the `OPERATIONS.md` section, and the stock bot it copies (`docs/STOCK-BOT.md`,
`qlab/stockbot/`). Written 2026-12-05 (Saturday, early morning Pacific) by an independent reviewer session. No code was
changed, nothing was run against Alpaca, and no key or `.env` was read. One public Alpaca page was read: the
corporate-actions API reference (for SHOULD-FIX 1).

**What was run**
- `tests/test_optionsbot_*.py`: 656 passed (48 s).
- The fence, tick and stock-bot tests on the branch (`test_minute_data`, `test_tick`, `test_stockbot`,
  `test_stock_runner`, `test_r001_news`, `test_quotes`, `test_promoted_frozen`): 207 passed. The fence change and the
  tick hook break nothing that was there.
- Scratch experiments, not committed, all offline:
  - the behaviour fingerprints recomputed: both match the config, 0.3 s per card;
  - the fund tick's read-only look (`runner.pending`): 7 to 12 ms with a ledger, 0.2 s of imports;
  - phase times, sale sessions and expiry choices on 2026-12-07, 12-11, 12-18, 12-24 (12:45-12:55), 12-31 and
    2027-03-15 (after the clock change): all as the cards say;
  - a two-week run (2026-12-07 to 12-18) on a fake market answering in Alpaca's real shapes (nanosecond `Z` stamps,
    sub-penny free-feed bids like the $4.059 of `FIRST-READ.md`, whole-number sizes): every phase DONE, every session
    clean, no alert, O01's first cycle 12-11 to 12-18, nine O02 cycles.

## Verdict

**No blockers.** Nothing found can send an order, reach a trading host, follow a redirect or leak a key. The hook
cannot stop or slow the fund bots' tick or the stock bot. No decision can read a quote stamped more than 5 seconds after
its moment, or a bar ending after close - 30 min. One money problem must be fixed before SPY's first ex-dividend date
in the bot's life, Friday 2026-12-18 (SHOULD-FIX 1). The planned fast-forward merge will be refused as things stand
(NOTE 1).

## BLOCKER

None.

## SHOULD-FIX

### 1. SPY's dividends will most likely never be credited. Fix before the CLOSE_BOOK of 2026-12-18 (13:20 Pacific)

- **Where.** `qlab/optionsbot/feed.py:172-181` (`spy_dividend`). The answer is kept for good by
  `qlab/optionsbot/bot.py:818` (`_price("dividend:<day>")`). The test `tests/test_optionsbot_runner.py:320-324` pins
  the assumption.
- **What is wrong.** The bot asks `/v1/corporate-actions?symbols=SPY&types=cash_dividend&start=T&end=T` and keeps the
  items whose `ex_date` is T. Alpaca's reference (docs.alpaca.markets/reference/corporateactions-1, read 2026-12-05)
  describes `start` and `end` only as the inclusive ends of "the interval", adding "The corporate actions are sorted by
  their `process_date`". Its cash-dividend example has `ex_date` 2023-05-04 and `process_date` 2023-05-19, the same as
  its `payable_date`. So the interval most likely runs on the process date, which is the payable date for a cash
  dividend.
  - SPY pays about six weeks after its ex-date. A one-day window on the ex-date then returns nothing. The read
    "succeeds" with 0.0, the zero is cached, and the fallback to `data/cache/daily/SPY.csv.gz` never runs, because it
    runs only on a `FeedError`.
  - Not verified by a call (outside this review's brief). No `process_date` appears anywhere in the repo, so the lab has
    no record of checking it.
  - `research/papers/2026-11-28-universe-and-costs-for-many-stocks.md` also quotes Alpaca's warning that corporate
    actions "may not be available immediately after they are announced". A zero read too early would be kept the same
    way.
- **Failing scenario.** Friday 2026-12-18 is SPY's ex-date. Its last two dividends were $1.993 (2025-12-19) and $1.889
  (2026-09-18) (T5, `data/cache/daily/SPY.csv.gz`).
  - `O01.control` holds about 49 shares overnight from 12-17 to 12-18, so it should get about $95. It gets $0, and so
    do `O02.control` and every neighbour's control.
  - O01's first cycle (12-11 to 12-18) then shows its lead about 0.095 percentage points too high. That is nearly three
    times the card's whole expected premium beyond beta for one weekly cycle (about $35 on $100,000, card O01, "Expected
    trades", T0).
  - The same happens every quarter. Each control holds about $36,000 of SPY at a 1.04% yield, so about 0.38% a year
    goes the option books' way (T0). The forward test is looking for about 1.75% a year (PUT's 2.4% at 0.728 of the
    size, card O01). The error feeds kill rule C and every checkpoint, in the direction that flatters the bot.
  - A put assigned over an ex-date would also miss its dividend. That is rare, and the error runs the other way.
- **Fix.**
  - (a) Ask with a window that reaches the payable date (for example `start=T`, `end=T+92 days`, following
    `next_page_token`) and keep `ex_date == T`.
  - (b) Never let a zero be final on its own. Once the nightly refresh has put T into `data/cache/daily/SPY.csv.gz`,
    compare that file's `dividend` for T with what was credited. On a difference, book a dated correction event for
    every book and control that held shares at the end of the previous session, and send one alert.
  - (c) Add a test with a fake answer whose `process_date` is the payable date.
  - The stock bot makes the same assumption (NOTE 12).

### 2. The operator's page still describes the old decision moment

- **Where.** `docs/OPTIONS-BOT.md:60`, `:74` and `:122`.
- **What is wrong.**
  - Line 60 says the decision moment is "when the chain request is sent". The cards' clarification of 2026-12-05
    replaced that wording.
  - Lines 74 and 122 say a quote "stamped after the decision moment" is unusable, leaving out the 5-second allowance.
  - The code follows the clarification (`bot.py:578-581`, `engine.py:37` and `engine.py:211`), and so does SPEC.md
    section 3.
- **Failing scenario.** On Monday someone compares the first decision's stored quote stamps with this page. They find
  quotes stamped up to 5 s after the stored moment and conclude that the look-ahead rule was broken, or "fix" the code
  to match the page.
- **Fix.** In all three places, say that the moment is when the decision's reads have all returned, and that a quote
  stamped up to 5 seconds after it is usable (the clarification of 2026-12-05).

## NOTE

### Before Monday (process)

1. **The fast-forward merge will be refused.** `main` has fb40f0d (`research/drafts/options-1/FIRST-READ.md`), which
   `options-bot` does not, so `git merge --ff-only options-bot` fails. Rebase `options-bot` on `main` (a new file only,
   so no conflict is expected), run the options tests again, then merge at a safe hour as `APPROVED.md` says. If the
   start slips past 12-07, set `first_session` first (the docs say so).

### Monday and robustness

2. **The SPY bars are read once, with no retry.** `bot.py:539-546`.
   - A single HTTP error that `_get` does not retry (any 4xx) leaves no reference price. Every book then fails closed,
     and DECIDE is booked DONE with up to 10 minutes of its window left. On a Friday that costs O01 a whole week.
   - The one transient case is the free plan's 15-minute rule. At 15:45:00, `end=15:29:59` is only 15 min 01 s old.
     Today's margin is the fund tick's own run time plus the new process's start-up (about 2 s or more), so it is
     probably fine. The stock bot keeps a 2-minute margin for the same bars (it decides at 15:47).
   - Suggest: three tries a few seconds apart, as for the chain. Or, while still inside the window, let a bars failure
     end the phase as RETRY so the next run tries again.
3. **Quote age.** The card allows quotes up to 20 minutes old. If Alpaca's free quotes turn out to be more than 20
   minutes late, every book fails closed every day. That is safe, and only a new card can change it. Monday's stored
   stamps will settle it; `FIRST-READ.md` could not.
4. **The previous-close gate and the quiet window together.** Sales wait for the previous close to be booked
   (`bot.py:624-628`), and no bookkeeping starts from 15:20 to 15:58. Suppose the Mac wakes in that span after sleeping
   since before the previous day's 16:20. Then no book can sell that day. This is by design and documented; the cost is
   worth knowing, since the laptop sleeps when its lid is closed.

### Fidelity to the cards

5. **A suspended book whose buy-back fails.** Its control keeps tracking the open put's delta (`bot.py:779-798`).
   Card O01 ("Suspension", repeated in SPEC 11a) says "the control holds no shares". The code's behaviour matches the
   exposure actually held. Either change the code or record the choice in `docs/OPTIONS-BOT.md` section 12.
6. **The weekly summary has no SPY line.** Card O01's forward-test table asks for "the book, its control, SPY, the four
   neighbours and their controls, costs, clean sessions". See `messages.py:140-174` and `bot.py:1327-1351`. Add SPY's
   change since the start.
7. **"The calendar and the chain disagree" is checked one way only.** The code catches a chosen expiry that is not a
   session (`engine.py:471-472`). A chain that lacks the expected date (O02: the next session; O01: next Friday) quietly
   uses another listed date. Rule 5's word "listed" allows that, so this is a remark, not a defect.
8. **Kill rule F covers only the forward test's retire conditions.** The tombstone conditions are not detected, apart
   from adjusted SPY roots. That is a judgment call for the owner; say so in the docs.
9. **After a corporate-action adjustment.** The open put's old `SPY` symbol may no longer be listed. Its buy-back would
   then fail every day ("no quote"), and it would be expired or assigned against its unadjusted strike. The "adjusted"
   alert (sent every session while adjusted roots are listed) covers this, and the owner decides.

### Bookkeeping edge cases (low probability)

10. **Kill rule F's suspension is written after CHECK's commit.** The commit is at `bot.py:1263-1294`; the suspension
    at `bot.py:1311-1317`. A stop in between (the 25-minute alarm or a crash) leaves a "retire" checkpoint recorded with
    no suspension, and nothing derives it again, because checkpoints fire once. Write the flag in the same transaction,
    or have `_decision_state` derive the suspension from the `checkpoints` table.
11. **CHECK does not wait for the previous session's CHECK** (`bot.py:1247`), and the checkpoint gate looks only at the
    previous session (`bot.py:629-630`). If one CHECK keeps raising for more than a day and then succeeds, its boundary
    lands inside a cycle already closed past it, and the two cycles overlap. That double counts in rule C and in the
    t-statistic. Suggest that the CHECK of T waits for the CHECK of the session before it.
12. **Out of this review's scope.** `qlab/stockbot/feed.py:250-286` (`declared_actions`) assumes the same ex-date
    window as SHOULD-FIX 1 for `known["exdate"]`. Whoever owns the stock bot should check it.
13. **The cards are still drafts.** They sit in `research/drafts/options-1/` with status DRAFT, so `qlab research
    status` and `STRATEGY_REGISTRY.md` will not show O01 and O02 although they run in shadow. This is a bookkeeping gap
    for the lead, not a code issue.

## Checked and found right

- **The fence** (`qlab/data/minute.py:58-76`, `:136-151`).
  - Only three options paths are admitted on `data.alpaca.markets`. Every listed symbol must be an OCC symbol.
  - Trading paths, other hosts, `..` and extra path segments are all refused.
  - `allow_redirects=False`, and any 3xx is an error.
  - Keys are checked to be paper keys and are never placed in a message.
  - The options bot's only network calls go through `_get`; there is no other network code in `qlab/optionsbot/`.
  - The stock paths are unchanged.
- **The fund tick.** `_options_bot` runs after `_stock_bot` and is wrapped. It is skipped in sandboxes and alerts at
  most once a day. Its look is read-only and takes milliseconds. The run is its own process with its own lock. A stuck
  run is killed only if `ps` shows `qlab.cli optionsbot tick`. Disk writes are confined to `var/optionsbot/`, plus
  `var/logs/optionsbot.log` and the shared notifications log.
- **Look-ahead.**
  - Bars ending after close - 30 min are dropped by the provider and by `reference_price`, and checked again nightly.
  - A quote stamped more than 5 s after the moment is unusable, and that moment is taken after every read.
  - The early-exercise note no longer reads late quotes.
  - The scramble tests are real: a planted leak is caught.
- **Money.**
  - Sales fill at the bid and buy-backs at the ask.
  - Fees are summed per type, per book, per day and rounded up. The cards' examples come out at $0.11 for 2026 and
    $0.12 for 2027. The SEC fee is on the sale value; the TAF applies from 2027-01-01.
  - Interest is cash x the previous session's rate x calendar days / 360, from the second session.
  - Marks are the mid, stamped from 15:50 to 16:20, otherwise carried and flagged.
  - Assignment happens when the official close is at or below the strike - $0.01, with no fee. The shares are sold at
    the next official open less 1.5 bp.
  - Contracts are whole numbers, the size is taken from cash after the close-out, and no sale is made while a put
    cannot be closed out or shares are still held.
  - The controls are set to `exp(-qT) N(-d1) x 100 x n` at the bar holding the quote's time, at $0.005 a share.
  - Cycles and leads use fills only.
  - The kill-rule numbers equal the cards'. Each level is said once when it starts; suspension, `resume` and rule A's
    restarted peak all work.
- **Monday.**
  - `first_session` is 2026-12-07. The window is 15:45-15:55 EST from the exchange calendar, and 12:45-12:55 on
    2026-12-24.
  - O02 sells Monday for Tuesday's expiry; O01 waits for Friday 12-11; O01.n3's first sale is 12-18.
  - An empty chain fails closed. A chain over one page is followed (707 contracts fit in one page on 12-04).
  - A missed DECIDE is skipped, never made late, and the deadline is re-checked after the reads and before booking.

## Resolution (added by the lead, 2026-12-05)

- SHOULD-FIX 1 (dividends): fixed in 7909204. The lab's daily SPY file is the record; a session it does not yet cover
  stays unknown and is looked at again by each later bookkeeping phase, then booked as of its ex-date with one alert;
  Alpaca's corporate actions are only a first guess (ex-date to 92 days on, ex-date match), with one alert if they
  disagree. An ex-date's dividend counts in that day's cycle boundary; CHECK waits for its own session's dividend and
  for the previous CHECK.
- SHOULD-FIX 2 (the operator page): fixed in 9f1d932.
- Notes: three tries for SPY's bars, a suspended book's control holds no shares, SPY's line in the weekly summary, and
  rule F's suspension written in CHECK's own transaction: all in 7909204. NOTE 1 (the fast-forward): the branch is
  rebased onto main before the merge.
- Also: the options ledger is an optional ledger of the nightly backup (5e05f27); the launchd job is unchanged.
- Left as stated: quotes more than 20 minutes late would make every book skip every day (the cards' rule); Monday's
  stored quote stamps will show the feed's delay. The stock bot's own corporate-actions read (qlab/stockbot/feed.py)
  makes the same date-filter assumption; D09 does not read ex-date flags, so its decisions are not affected; it is
  listed as a follow-up for the lab, not changed here.
