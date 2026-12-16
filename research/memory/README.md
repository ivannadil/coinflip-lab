# The lab's memory

One place to ask, before any new idea: have we tried this, what happened, in what kind of market, and what did we
learn? Added on 2026-11-30 after the owner sent Ray Fu's guide "How to Build a Self-Improving AI Trading Research
Loop" (raycfu.com). The guide's Step 7 is a "hypothesis ledger" that remembers every idea, including the failures,
so the research stops repeating itself. Most of it already existed here; this folder adds the missing pieces.

## What the memory reads (nothing is copied)

| Guide's column | Where the lab keeps it |
|---|---|
| idea, date tested, status | `var/lab.db` (hypotheses, status history), `STRATEGY_REGISTRY.md` |
| strategy file and version, the written prediction | the card (`research/hypotheses/`, `research/drafts/`), committed before its first run |
| number of variations tried | `var/lab.db` trials: every run counts, and the bar rises with the count (gate G9, the bank) |
| backtest result, sealed test result | `var/lab.db` verdicts (gates G0 to G9), the one lockbox look |
| paper trading result | `qlab monitor` (fund bots), the stock bot's ledger, the weekly critic's reviews (`research/reviews/`) |
| market regime during testing | `research/memory/regimes/<id>.json` (new) |
| lessons learned | `research/memory/lessons.yaml` (new) |

## Commands

    .venv/bin/python -m qlab.cli memory search overnight             # every idea whose record mentions the words
    .venv/bin/python -m qlab.cli memory search --status REJECTED --family liquidity
    .venv/bin/python -m qlab.cli memory show D09                     # everything known about one idea
    .venv/bin/python -m qlab.cli memory regimes D09 --save           # its result split by market regime
    .venv/bin/python -m qlab.cli memory lesson D09 "what we learned" --source "where it came from"
    .venv/bin/python -m qlab.cli memory failures                     # every failed card, grouped by why it failed
    .venv/bin/python -m qlab.cli memory families                     # each family's G9 bar for a new card
    .venv/bin/python -m qlab.cli memory scorecard                    # last week against all weeks: read it first
    .venv/bin/python -m qlab.cli power path/to/draft-card.md --edge 2   # can the lab's data judge it? (2% a year)
    .venv/bin/python -m qlab.cli power path/to/stock-card.md --sharpe 1.4   # a stock card: G9 alone

## Market regimes

Every session gets one label from SPY's own closes up to that session (`qlab/research/regime.py`, fixed on
2026-11-30 before any result was split by them): `high_vol` when SPY's 21-session volatility is above 25% a year;
otherwise `trending_up` when its 50-session average is above its 200-session
average and the close is above the 50; `trending_down` for the mirror image; `choppy` for everything else.

A regime split is a description, never a signal. "D09 loses in high-volatility markets" can go in the bank's watch
lane. A rule that skips those markets would be a new one-change entry, tested on data that did not suggest it.

## Rules

- Research agents read the memory before proposing anything, and name the ids they checked. A rejected idea is not
  proposed again unless something has clearly changed. A changed rule is a new card with a new id.
- A lesson can shape a mechanism or a design, never a parameter. Whatever data a lesson came from is spent for any
  idea it inspires (`research/bank/spent-data.yaml`).
- Card writers and literature scouts do not open the regime files. They hold results.
- Reading the memory never opens a lockbox. An H card whose lockbox was never used is recomputed only on data before
  2022. That recomputation of a baseline the ledger already counted is not a new trial.
- Lessons are appended, never edited. A later lesson can say an earlier one was wrong.
- A critic flag is answered with a lesson for the same id whose text starts with "Answer:". The scorecard lists every
  flag that has no answer yet. The critic does not repeat a flag whose text has not changed.

## Loop v2 (the owner's yes of 2026-12-16, `research/drafts/loop-v2/`)

| File | What it holds |
|---|---|
| `failures` (computed from the ledger) | Each failed card's group: no edge at all, costs, its twins, too little data, market exposure, or G9 alone. Also where it failed: the backtest, the held-back years, or fresh stocks |
| `families.yaml` | The lab's mechanism families, one line each. A new card uses one, or gives a `new_family` reason that the reviewer checks |
| `not-judgeable.yaml` | Ideas the power check refused. An idea, not a trial: it never reaches the ledger and does not raise G9's bar |
| `build-lessons.md` | What past builds got wrong, ticked by every build and every review |
