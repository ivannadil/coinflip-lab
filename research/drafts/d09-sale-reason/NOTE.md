# D09: the reason a sale gives after a decision that failed closed (bank B037)

Written 2026-12-12 (Pacific) on branch `d09-sale-reason`, cut from main b87f5c7. **Paper only.** Nothing ran against
the live folder: the tests use made-up ledgers in temporary folders, and the whole-bot runs used copies of the research
caches (APFS clones, not links), fresh bot folders, no keys and no network. No `tick` or bot command touched the live
side, and the live `var/` was never opened.

## What was wrong

When DECIDE cannot build its panel (Alpaca failing after its retries, a data outage, a file that is not stored), the
bot carries every book (`StockBot._carry`): no buys, no sales, one WARNING, and the session is not clean. The positions
that came due that day are sold at the next decision that works. They were sold with the reason

> today's data shows the rule left it at an earlier close (the live data then differed); sold now

Nothing had differed. The earlier decision decided nothing. The cause is `StockBot._missed_since`: it counts only
SKIPPED decisions, and a decision that failed closed is recorded DONE (its detail holds `fail_closed` and no rule's
results). In B036's whole-bot run on main 72c2472 (`../d09-year-end/runs/main-72c2472.json`), 8 of the 10 sales on
2027-01-05 said this, after six decisions that failed closed.

Since B036 the year end no longer fails, so this can only follow some other decision that fails closed. It changes no
trade. It misleads whoever reads the decision's Discord message and, in stage paper, the paper orders' reason.

## What the spec says (read before any change)

- `docs/STOCK-BOT.md` section 7: each DECIDE message gives the buys and sells "with each key's ticker, the reason in a
  few words".
- Section 8 item 7 holds the bot to the fixes of 2026-11-30, B012 to B020. Among them is B018. Its complaint was
  "'Missed' appeared when only the data differed", and its change was "Say what happened in each case".
- The spec names three different events, which the reason must tell apart:
  - a **missed** decision: one skipped after 15:58, holdings carried (section 2);
  - a decision that **failed closed**: no new entries (section 4; rule E in section 6a lists "a skipped or fail-closed
    decision" as two things). `research/drafts/d09-paper/SPEC.md` 3.3 and 4.7 name the case "failed closed with no
    trades ... holdings are carried";
  - **data that differed**: the bars revised after 15:47, which CHECK's stored-data replay finds (section 6a).
- `SPEC.md` 4.3: a paper order's `reason` is "the decision's reason text".

So the spec covers this case: a sale's reason must say what happened, and here it did not. The fix makes the code do
that. The spec itself is unchanged, and so are the docs. Neither gives the reason texts word for word (B018's texts
are not in them either), so the new words follow B018's missed text.

## The fix (`qlab/stockbot/bot.py`, 14 lines)

- A new `StockBot._failed_closed_since(entry, T)`: True when a decision after the entry session and before T failed
  closed before any rule ran. That is a DONE record with `fail_closed` set and no rule's results in it, the same test
  the nightly self-check uses to say "no decision was made live" (`_compare_with_replay`).
- In `decide`, a sale whose exit came due at an earlier close now says:
  - "due out at an earlier decision that was missed; sold at this one" when a decision since its entry was skipped
    (B018, unchanged and still checked first);
  - else **"due out at an earlier decision that failed closed; sold at this one"** when one failed closed;
  - else the data-differed text, as before.
- A decision that failed closed on its data checks (a missing bar or fund) still built its panel and ran the rule, so
  its exits were sold that day. It does not count, and the tests check that.

Like `_missed_since`, the check looks at any decision between the entry and today, not at the exact close where the
rule left the stock. When a skipped decision and a failed one both fall in that span, the sale says missed, as before.

## Does any comparison read the reason? No

- **Paper-vs-shadow parity** (CHECK in paper, SPEC 4.7 P1 to P9; `qlab.stockbot.paper.parity`): it compares order
  existence and state, fill side, weight, price, value and cost, the holdings and the marks. It never compares
  `reason`. A reason appears only inside the text of a difference for an EXPIRED or REJECTED order, and by then that
  order's reason has been replaced by the state's own reason.
- **Replay equivalence** (`docs/STOCK-BOT.md` 8.1, `tests/test_stockbot.py`): holdings against the research engine's
  weights.
- **CHECK's self-check** (`_differences`): the rule's weights for the night and its picks.
- **`replay --compare`**: it compares whole decision rows, the reason included, but between two sandboxes run by the
  same code, so both sides carry the same reason. With `--ledger`, the replay is compared with the live decision
  through `_decision`, which reads only each rule's book and entries.
- **The mirror** plans from the paper orders' side, size and symbol. The `why` in its rows is its own (SPEC Appendix
  B).

So all four comparisons stay honest with the new text. A live decision made before the fix and a replay made after it
would differ only in the decision rows' reason column, and only `replay --compare` without `--ledger` reads that
column, always on two runs of the same code.

## Proof

**The regression test, `tests/test_d09_sale_reason.py`** (3 tests):

- **The scenario test**, in shadow and in stage paper. A copy of the ten-session test ledger (2026-11-05 to 11-18)
  runs two days:
  - on 2026-11-19 the decision fails closed with no panel (Alpaca answers HTTP 500 after its retries), with every
    book carried, one warning and the session not clean;
  - on 11-20 the decision works and sells CIEN and MCHP, which were due on the 19th, with the new reason. The
    decision's Discord message carries it, and in paper so do the paper orders, with parity matched.
  - The same two days then run with the new check switched off (the code before B037). The two ledgers and paper
    books are compared table by table. Only those two reasons differ, and the message lines that print them.
- **The record test**, on hand-written DECIDE records: a decision that failed closed on its data checks (its rule ran)
  does not count; one whose panel could not be built does; a skipped one is the missed one.
- On main's code all 3 fail: the two scenario tests at the reason (CIEN and MCHP said "the live data then
  differed"), the record test because the check does not exist. With the fix all 3 pass.

**D09's test files** (the 13 named in the task plus the new one), on this branch: **425 passed, 3 skipped, 4 xfailed,
0 failed** in 41 minutes. On main b87f5c7 the 13 gave 422 passed, 3 skipped, 4 xfailed (B036's merge record): the 3
new tests are the difference. The skips are the paper build's pre-merge acceptance checks; the xfails are the open B033, B034 and B035
(twice). `qlab bank check` passes (48 entries), and D09's behaviour fingerprint computes to 60019a4486f13fcd, as in
`config/stockbot.yaml`.

**The whole bot, replayed** (`repro_failed_closed.py` around B036's harness: stage paper seeded from 2026-12-14, the
real config, the mirror recording only, made-up sessions after 2026-11-27 whose returns mean nothing). Both runs went
from 2026-12-14 to 2027-01-07 with B036 switched off, so the decisions of 2026-12-24, 12-28, 12-29, 12-30, 12-31 and
2027-01-04 failed closed again. Run A used main b87f5c7, from a detached worktree; run B used this branch. Each took
about 42 minutes. They ran beside the test files, and free space never fell under 15.7 GiB.

- `compare_reasons.py runs/main-b87f5c7-without-b036.json.gz runs/branch-d09-sale-reason-without-b036.json.gz`
  (output in `runs/compare_reasons.txt`):
  - 16 of 17 sessions are byte-identical.
  - On 2027-01-05 only the reason of 8 sales changed (AXP, GLW, GOOG, KMB, MAR, MO, PLTR, SLB), from "today's data
    shows the rule left it at an earlier close (the live data then differed); sold now" to "due out at an earlier
    decision that failed closed; sold at this one".
  - Set the reason aside, and both whole ledgers and paper books are byte-identical:
    - in state.db, 220 decisions, 384 targets, 72 fills, 34 marks, 17 session records, 85 phase records and 7
      alerts;
    - in paper.db, 36 paper orders, 36 fills, 251 events, 862 parity rows and 36 mirror rows.
- The decision message of 2027-01-05 is the same in both runs, line for line, except those eight reason lines: 2 buys
  (CMI, VLO), 10 sells, holding 8, and the same mirror lines.
- Against B036's recorded run on main 72c2472 (`../d09-year-end/compare_runs.py`), run A is byte-identical on all 17
  sessions: the harness is deterministic, and main with B036 switched off is the old code. Run B differs only in
  2027-01-05's decisions, which are those 8 reasons.
- To run them again (about 45 minutes each, about 1 GB of memory), work from a worktree whose `data/cache` is a copy,
  once on main and once on this branch:
  `PYTHONPATH=$PWD .venv/bin/python research/drafts/d09-sale-reason/repro_failed_closed.py --without-b036 --root
  <empty folder> --out <file>.json`. Then compare them with
  `python research/drafts/d09-sale-reason/compare_reasons.py <main>.json <branch>.json`.

Not run: the whole suite. One unrelated thing turned up while picking extra files: run in one process with
`tests/test_optionsbot_runner.py` before it, `tests/test_r001_news.py::test_the_runner_records_the_look_first_and_once_and_finishes_an_interrupted_run`
fails. Something the earlier file sets is left pointing into its own temporary folder. It fails the same way on
pristine main and passes alone, so it predates this change. It is a follow-up, not part of this fix.

The lab's memory: `research/memory/lessons.yaml` (14 lessons) has none about the bot's messages. `qlab memory
search` reads the live research ledger (`var/lab.db`), which this work did not open.

## To merge (the owner's yes first)

Nothing is merged or pushed.

1. Ask the lab's lead session first: a new commit on main restarts its noise tests.
2. Pick a quiet time: not 12:20 to 14:00 Pacific on a trading day, and nothing that needs the owner on Monday 12-14
   between 12:40 and 13:55 Pacific.
3. Check that no bot run is going: `pgrep -f "qlab.cli (tick|stockbot)"` must print nothing.
4. In `/Users/ishanv/coinflip-lab`, run `git merge --ff-only d09-sale-reason`.
   - If main has moved, rebase the branch in its worktree first and rerun `tests/test_d09_sale_reason.py`.
   - If main has gained a B037 meanwhile, renumber this entry.
5. Afterwards the next tick exits 0, and `qlab stockbot status` still says D09's rules are unchanged (fingerprint
   60019a4486f13fcd).

The branch's worktree is `/Users/ishanv/coinflip-lab-d09reason`. Its `data/cache` is a copy-on-write clone of the
research caches, not a link: delete that folder before `git worktree remove`.
