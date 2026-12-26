# Slate 6: the weekly sprint of 2026-12-26 (PAPER research)

Two draft cards, written only for the power check (`qlab power`). Both were refused: the lab's data could not judge
them even if generous versions of their published edges were real. They are ideas, not trials: nothing went to the
ledger, and they are entries 4 and 5 of `research/memory/not-judgeable.yaml`.

| Draft | Idea | Family | Edge given | p_all | Why refused |
|---|---|---|---|---|---|
| H045-all-month-rebalancing-threshold.md | Hold IEF when a simulated 60/40 fund has drifted into stocks, SPY when it has drifted into bonds, any day of the month | rebalancing_flows | 5% a year (half of the paper's long-short 10.2%: in sample, before costs, both of its signals; a ceiling) | 0.04 | G3 30%, G9 4%: the family's bar is high |
| H046-last-week-reversal.md | Own SPY for the month after a falling last week of the month | month_payment_cycle | 3% a year (Graziani 2024, in sample, before costs) | 0.21 | G3 30%, G9 32% |

**The ids H045 and H046 here are draft labels only**, as in slate 5. No card with these ids was committed as a card or
registered; the next real card may take H045. The classes are in `qlab/strategies/slate6.py` (tests
`tests/test_slate6_drafts.py`). Source: `research/papers/2026-12-26-followed-families-new-evidence.md`.

A caution on reading the figures: the power check is known to plant less edge over the twins than it says, for a rule
that is often in the market (`research/bank/2026-12-24-sweep.md`). Both rules here are. For H045 it does not matter:
G9 alone stops it. H046 was not measured with that corrected.
