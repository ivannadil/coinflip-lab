# Loop v2: audit, failure memo and plan (2026-12-16)

PAPER research only. Read-only work: no strategy was run, no trial was added, and nothing live was touched.

## The owner's request (2026-12-16, pasted into the parent session; quoted exactly)

> Coin-Flip Lab (~/coinflip-lab), paper only. Read CLAUDE.md, PROJECT_STATUS.md, RESEARCH_LOG.md,
> research/memory/lessons.yaml and research/bank/ first.
>
> Goal: tighten the research LOOP for iteration (inspired by Ray Fu's loop-bot guide, which the lab already follows
> since 11-30) without loosening any gate. I want each week's loop to learn from the last, not just test new ideas.
>
> Do, in order:
> 1. Audit the current loop honestly: list each stage (ideas -> card -> build -> blind tests -> review -> noise test ->
> counted run -> live shadow -> critic -> bank) and say for each what it learned from the previous 50+ trials and where
> it fails to feed back. Use the ledger (var/lab.db), not memory.
> 2. Write a "what the failures teach" memo: group every rejected card by WHY it failed (power/too little data, costs,
> no edge vs twins, G9 trial count), with counts. Recommend where the next effort has the best honest odds.
> 3. Propose (do not build yet) concrete loop upgrades, e.g.: a pre-card power check that refuses ideas the data cannot
> judge; automatic weekly reading of the live bots (D09, options, stack) against their controls with stopping rules
> fixed in advance; a cap on ideas per family so G9 stays reachable.
> 4. Show me the plan in plain words with costs and time, then wait for my yes before any build.
>
> Hard limits: no gate changes, no rescuing rejected ideas, no tuning on live results, no downloads/purchases/keys/
> pushes/lockbox without asking me, don't touch running bots, launchd or scheduled tasks. Nothing that needs me before
> my 61A final Friday 12/18.

## Files

| File | What it holds |
|---|---|
| `AUDIT.md` | Step 1: each stage, what it learned, where it fails to feed back |
| `FAILURES.md` | Step 2: all 67 failed cards grouped by why, with counts, and where the best honest odds are |
| `PLAN.md` | Step 3: five upgrades, with costs and time. **Waiting for the owner's yes; nothing is built** |
| `failures.csv` | One row per failed card, with the numbers behind its group |
| `classify_failures.py` | The grouping: a fixed order of questions, read from a backup copy of the ledger |
| `g9_bars.py`, `g9_bars.out.txt` | G9's bar for a new card in each family today, with the lab's own `stats.dsr` |

## How the ledger was read

`var/lab.db` was copied with SQLite's backup API, from a read-only connection, at 10:15 Pacific on 2026-12-16. Every
query ran on that copy. The live file was last written on 2026-12-13 at 10:02 and was never opened for writing.

To redo the numbers on a fresh copy:

    .venv/bin/python -c "import sqlite3; s=sqlite3.connect('file:var/lab.db?mode=ro', uri=True); d=sqlite3.connect('/tmp/lab-copy.db'); s.backup(d)"
    .venv/bin/python research/drafts/loop-v2/classify_failures.py /tmp/lab-copy.db
    .venv/bin/python research/drafts/loop-v2/g9_bars.py /tmp/lab-copy.db

`classify_failures.py` also writes `/tmp/failures.json` beside the copy.
