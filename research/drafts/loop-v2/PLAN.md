# Plan: a loop that learns from last week (PROPOSED; nothing is built until the owner says yes)

PAPER research only. This plan follows `AUDIT.md` (what each stage learns and misses) and `FAILURES.md` (why 67 cards
failed). It was written on 2026-12-16.

**What the plan never does.**
- It changes no gate, threshold, cost, noise test or lockbox rule. `qlab/research/gates.py` is not touched.
- It rescues no rejected idea and tunes nothing on live results.
- It downloads nothing, buys nothing, uses no key, pushes nothing and opens no lockbox.
- It does not touch a running bot, its config, the tick, launchd or a scheduled task.
- **One thing to know:** items 1 to 4 change `prompts/weekly-research.md`. The Saturday sprint reads that file, so the
  sprint's behaviour changes, although the scheduled task itself does not.

**Nothing in this plan needs the owner before the 61A final on Friday 12-18.**

## The five upgrades, in the order to build them

### 1. A failure scorecard that each sprint must read (closes "the record comes back as prose")

- **A new command, `qlab memory failures`.** It rebuilds `FAILURES.md`'s table from the ledger every time it runs,
  using the same fixed order and tested code. No ledger or runner change is needed, because the group follows from the
  verdict rows.
- **The registry shows each failed card's group in words** beside its gate codes.
- **A one-page scorecard for sprint step 1.** It shows:
  - last week's cards and why each died;
  - the counts for all weeks;
  - each family's G9 bar;
  - the power checks refused (item 2);
  - the live checkpoints coming due (item 4).
- **In sprint step 5, each card states two things:** the group it is most at risk of joining, and what its power check
  says.
- **Cost and time.** $0, about 2 to 3 hours of build. It touches `qlab/research/memory.py`, the registry writer,
  `prompts/weekly-research.md` (steps 1, 5 and 8) and the tests.

### 2. A power check before any card (refuse what the data cannot judge)

- **What it estimates.** Before a card is committed, `qlab power` estimates the chance the card would pass three gates
  if its edge were the size the literature reports after publication:
  - G2 (its t hurdle);
  - G3 (its twins);
  - G9 (its family's bar today).
- **Its inputs.**
  - The effect size from the card's literature note, with its source. A lab result is never an input.
  - The length of the data.
  - The rule's own positions, on made-up prices or from the calendar alone.
  - The asset's long-run volatility.
- **It never computes the rule's returns on real data before the counted run.** A test proves this.
- **Where it starts.** It extends the method H044 used (`research/drafts/stack-3/power/`), which forecast H044's
  failure correctly.
  - Fund rules first.
  - Stock cards on the 2017 to 2021 window get the G9 bar alone (1.27 or more), which already settles most of them.
- **A card below the threshold is not run.**
  - It is written down as "not judgeable on our data", with its reason.
  - It is an idea, not a trial, so it does not raise G9's bar for later cards.
  - **Suggested threshold: 50%.** The number is yours to set, once, before its first use.
- **The check is itself checked.** On made-up data with planted edges of known size, its forecast must match the real
  gates' pass rate within 10 points. That is the mirror image of the noise test.
- **Not a gate change.** It can only stop a test, never pass one.
- **Cost and time.** $0, about 5 to 8 hours, with blind tests and an independent review as for any build. It touches a
  new `qlab/research/power.py`, a `power:` section in new cards (`cards.py` refuses a new card without one; old cards
  are left as they are) and sprint step 5.

### 3. A family budget, so that G9 stays reachable and honest

- **A closed list of the lab's 18 families,** each with a one-line definition (`research/memory/families.yaml`).
  - A new card must use one of them.
  - A new family needs a written reason, which the independent reviewer checks, and the weekly note names it. That
    way a relabel cannot quietly restart G9's count. A family that is really new still starts at zero, as it should.
    This rule only tightens.
- **At most two new cards per family per calendar month,** inside the existing six a week. `qlab research run` refuses a
  third one with its reason.
- **No card in a family whose G9 bar is above what the power check says the published effect can reach** (item 2).
- **Cost and time.** $0, about 2 hours. It touches `families.yaml`, `cards.py`, the runner's refusal, the tests and
  sprint step 5.

### 4. A weekly reading of every live bot against its control, with checkpoints fixed in advance

- **`qlab critic` adds the options bot (O01, O02) and the stack bot,** read-only from their own records, beside H004,
  H007 and D09.
- **New checkpoints for H004, H007 and the stack bot,** in the form of D09's plan (`research/bank/D09-forward-test.md`).
  - The record is read once every 252 sessions.
  - The bar for "proven" is p 0.005 or less against its coin-flip twins at a look, as for D09. Ten looks then keep a
    false "proven" near 5%.
  - **A checkpoint only asks you to decide, as D09's plan does.** Each bot's label stays as it is "until the owner
    decides otherwise". A checkpoint never changes a label, a stage or a bot by itself. Stopping stays with each
    bot's own rules and with you.
  - **The stack bot runs H043, which is REJECTED.** Its live record is forward evidence only. Even a record that met
    the "proven" bar could not reopen H043. It could only be put to you, and anything more would be a new card.
  - **The rules are copied mechanically from D09's,** so nothing is chosen after seeing the live record.
    - The spacing between looks, the p bar and the kinds of retire condition are D09's.
    - Any number in them comes from each bot's backtest by the same formula.
    - This matters because H004 and H007 already have about 17 live sessions. The checkpoints use none of them, and
      the file says so.
- **A flag's lesson records its answer, not only the alarm.** For example: H004 above its range, checked, the SPY rally
  of 11-20 to 11-30. A flag that repeats adds no duplicate lesson.
- **Cost and time.** $0, about 4 to 6 hours with tests. It touches `qlab/research/critic.py`, new checkpoint files under
  `research/bank/` and the docs. It does not touch the bots, their configs or the tick.

### 5. Build lessons carried forward

- **A new file, `research/memory/build-lessons.md`,** lists what earlier reviews found.
  - Example: a test that pins the operator's switch. D09 needed `ca029fd` for it, and the stack bot needed `faef669`
    for the same mistake.
- **Every `BUILD-CONTRACT.md` and every review ticks the list.**
- **Cost and time.** $0, about 1 hour.

## Totals

- **Money.** $0. No downloads, purchases or keys.
- **Build time.** About 14 to 20 hours of agent time over two or three sessions.
  - That includes blind tests and an independent review, as for every build here.
  - It is far smaller than the bot builds: the stack bot alone added about 15,800 lines.
- **Disk.** Under 50 MB.
- **Your time.** One yes now, and a short read of the result afterwards.

## When

- **After your yes**, at any time after Friday's final.
- **How it lands.**
  - The build happens in a separate worktree.
  - It is merged into the live folder with the bot locks held, never between 12:20 and 14:00 Pacific on a trading day.
  - Nothing is pushed without your yes.
- **When the sprint starts using it.** The first Saturday sprint after the merge.
- **This Saturday.** The sprint of 12-19 runs on today's loop and may start up to four new cards. That is fine to leave
  as it is.

## What the yes would cover

- Items 1 to 5, or the ones you pick.
- **By name: changing the Saturday sprint's checklist, `prompts/weekly-research.md`** (items 1 to 4).
  - OPERATIONS.md says that changing any scheduled job needs your explicit yes each time.
  - The scheduled task's own text stays as it is, but the sprint does what that file says.
- My suggested numbers: a 50% power threshold, and two cards per family per month.

**Checked before it reached you.** An independent agent recounted all 67 failures from the ledger copy without seeing
my numbers, and it checked this plan against your limits.
- Every group matched.
- It found one real problem: the first draft of item 4 let a checkpoint change a label by itself. That could have
  reopened the rejected H043 without you, and it is fixed above.
- It found three smaller points, all fixed: the yes must name the sprint checklist; a really new family does start G9
  at zero; and the memo's way of handling held-back looks.

A data purchase (longer stock history, or dividend payment dates) is a separate decision. This plan does not ask for one.
