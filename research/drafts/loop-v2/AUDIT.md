# The research loop, stage by stage (audit of 2026-12-16)

PAPER research only. Written by the parent session on the owner's request of 2026-12-16 (`README.md` here quotes it).
Read-only. No strategy was run, no trial was added, no gate, card, bot, launchd job or scheduled task was touched.

**Sources.** The ledger: a backup copy of `var/lab.db` made at 10:15 Pacific on 2026-12-16 with SQLite's backup API (the
file was last written 2026-12-13 10:02). The code and prompts as of main `3a4e9f3`. Numbers on failures come from
`FAILURES.md` and `failures.csv` beside this file.

**The record.** 75 ideas in the ledger, 251 counted trials (every run except the lockbox looks), 8 lockbox looks.
- 67 failed (64 REJECTED, 3 FAILED_FINAL).
- 2 passed everything and run in shadow: H004 and H007.
- O01 and O02 are judged only going forward, and O03 is a card. H014 and H015 wait for data; H016 had too little.
- D09 (failed its final) and the stack bot (H043, rejected) run as UNPROVEN shadows by the owner's choice.

Each stage below says what it does, what it has learned from that record, and where the record does not reach it.

## 1. Ideas (sprint steps 4 and 5; the literature scout)

**What it has learned**
- The scout reads the graveyard (`STRATEGY_REGISTRY.md`) first. A mechanism rejected here is named at the top of its notes.
- After the intraday leagues of 11-29, no intraday card was written again. 15 of the 18 intraday rules had no edge even
  before costs.
- The 12-11 sprint declined two rescues: stand-alone trend (H022's family) and anything at month-end (H004 or H007
  again). It wrote no sixth card. The 12-05 stock batch wrote no card at all, partly because the data held too few bets.
- Power is reasoned about in prose. The 12-11 literature note says that on the lab's samples "statistical power is the
  binding limit".

**Where the record does not reach it**
- The graveyard gives gate codes ("failed G2, G3, G8, G9"), not reasons in words. 28 of the 67 failures made money and
  were no better than their twins. The scout cannot see that pattern in the codes.
- It never sees how high a family's G9 bar now is. Two examples:
  - liquidity_provision holds 20 cards and 67 trials. A new card there would need an annual Sharpe of about 2.2, even
    on 29 years of data.
  - event_risk_premium holds 8 cards and 32 trials.
- The cap is six cards a week, kept by hand in the research log, not by code. There is no cap per family.
- Ideas are ranked by mechanism, data and difference from the registry. Nothing asks whether the data can judge them.

## 2. Card (the mechanism analyst)

**What it has learned**
- Every card since H037 lists the memory ids it checked (H044 lists 18). A lesson shapes a design, never a parameter.
- At most four neighbours, a known coin-flip twin and a valid gate set are checked by code (`qlab/research/cards.py`).
- H040's lesson (count a regime rule's runs before carding it, since G1 needs 60) is applied in prose.

**Where the record does not reach it**
- **There is no power section.** Only one card ever had a numeric power check, H044, because the owner's request for
  Stack 3 asked for one (`research/drafts/stack-3/power/`, the card's scoring table).
  - At the published size it gave G3 and G9 together about an 8% chance, and about 3% weighted over the effect's
    likely size. That was the best of the eight candidates scored; the others were under 1%.
  - The card itself said "the most likely result is REJECTED, failing G9 and perhaps G3". It was run because the owner
    had asked for that day's best candidate to be tested, and it failed G3 and G9, as predicted.
  - So the check works as a forecast. It is just not a standard step, and nothing acts on a low number.
- **`family` is free text.** `cards.py` checks that the field exists, not that it names one of the lab's families.
  - G9 decides on the family's trial count, so a new label would start that count at zero.
  - Nothing suggests this has been used, but nothing stops it.
- `memory_checked` is required by the agent's instructions (`.claude/agents/mechanism-analyst.md`), not by code.
- **Lessons from fund results are not tracked as spent data.**
  - A fund card shaped by a lesson is judged on the same 1993 to 2021 years that the lesson came from.
  - The bank's README says such data is "spent", but `research/bank/spent-data.yaml` lists stock data only.

## 3. Build

**What it has learned.** Every strategy class gets a leak test. Every run goes through the runner, which refuses an
uncommitted card, code file or data file. Promoted rules are frozen by fingerprint.

**Where the record does not reach it.** What one build learns does not reach the next.
- A test in D09's paper stage pinned the operator's on/off switch and had to be rewritten (`ca029fd`).
- The stack bot's shipped-config test made the same mistake and was rewritten on 12-14 (`faef669`).
- No shared checklist exists.

## 4. Blind tests

**What it has learned.** Tests written from the spec alone catch build errors well:
- the stock gates: 55 of 55 planted faults;
- the options bot: 110 of 112;
- slate 4: 93 cases, which found two disagreements before the run.

**Where the record does not reach it.** As with the build, each blind tester starts from the spec, and known failure
patterns are not handed on.

## 5. Independent review

**What it has learned.** Every build is reviewed before its counted run, and its findings are fixed. H044's review found
four items to fix, one of them that the run's G9 was stricter than the card said.

**Where the record does not reach it.** Findings stay in each review file. Nothing collects them, so the next
`BUILD-CONTRACT.md` cannot list them.

## 6. Noise test

**What it has learned.** The gates rarely pass a rule with no edge. All of these are under the 5% limit:
- 1 in 200 (0.5%) for funds and again for stocks;
- 1.5%, 3.0% and 1.0% for the three gates-v2 tests;
- the long-short stacks and H044 had noise tests of their own.

**Where the record does not reach it.**
- It measures only false passes, never false failures.
- Nothing measures how often a real edge of the published size would pass on the lab's data, except H044's one-off.
- So a failed card cannot tell us whether the idea is wrong or the data is too short.

## 7. Counted run

**What it has learned.** Every run is counted (251 so far). The reruns of H039 and H041 after a data fix are counted
too. G9's bar rises with the count automatically. Each lockbox has been opened once (8 looks).

**Where the record does not reach it.**
- The verdict is a list of gate codes.
- Only 8 of the 67 failed cards have a written lesson: D06, D08, D09, H040, H041, H042, H043 and H044.
- No group ("costs", "twins", "power") is recorded. Counting failures by reason means redoing `FAILURES.md` by hand.

## 8. Live shadow

**What it has learned.** Every bot has stop rules written in advance, which the bot reads itself every day:

| Bot | Stop rules written in advance |
|---|---|
| D09 | A to F |
| Options bot | A, C, K, X, E and F |
| Fund bots | halve at a 10.2% or 7.0% drawdown; suspend at 13.0% or 9.9% |
| Stack bot | kill levels from its pre-lockbox drawdown |

- D09 and the options bot also have evidence checkpoints, written before any live result.
  - D09 is read every 252 sessions.
  - Its plan asks the owner to decide on "proven" only at twins p 0.005 or less. The label stays UNPROVEN "until the
    owner decides otherwise".
- Live results never tune a rule (constitution 5).

**Where the record does not reach it.**
- H004, H007 and the stack bot have no evidence checkpoints. Nothing says in advance when their live record would count
  as support, or as a reason to retire.
- The stack bot's kill levels only warn.

## 9. Weekly critic (`qlab critic`)

**What it has learned.** Each Saturday it checks H004, H007, their controls and D09 against the range their backtests
give and against their controls. It writes each flag into the memory.

**Where the record does not reach it.**
- **It does not read the options bot or the stack bot.** Both arrived after the critic was built (12-05 and 12-14). The
  sprint reads the options bot in prose instead.
- **Its lessons record the alarm, not the answer.**
  - H004 was flagged on 12-04 and again on 12-11, with the same sentence: "suspect a bug or luck".
  - The sprints checked and found the SPY rally of 11-20 to 11-30.
  - That answer is only in the research log.

## 10. Improvement bank

**What it has learned.**
- Fix lane: 34 fixes, each with a test that failed before it. 3 are open.
- Rule lane: R001 was tested once on fresh stocks and rejected. R002 to R004 wait. A rule may have at most five changes,
  and each change must beat p 0.05 divided by the count.
- Watch lane: 5 entries waiting for 60 sessions.

**Where the record does not reach it.** Every rule, watch and evidence entry is about D09. The bank has nothing for H004,
H007, the options bot or the stack bot. `spent-data.yaml` covers stock data only.

## Across the loop

A sprint reads the last month of the research log, the registry and the lessons. No single page says "here is what last
week taught" in a form the next sprint must act on. That is the gap the owner named: the loop tests new ideas each week,
but what it learns comes back mostly as prose. `PLAN.md` proposes how to close it without loosening anything.
