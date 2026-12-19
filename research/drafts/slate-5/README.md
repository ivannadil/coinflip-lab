# Slate 5: the weekly sprint of 2026-12-19 (PAPER research)

Two draft cards, written only for the power check (`qlab power`). Both were refused: the lab's data could not judge
them even if their published edges were real. They are ideas, not trials: nothing went to the ledger, and they are
entries 1 and 2 of `research/memory/not-judgeable.yaml`.

| Draft | Idea | Family | Edge given | p_all | Why refused |
|---|---|---|---|---|---|
| H045-treasury-middle-maturity.md | Hold the middle of SHY/IEF/TLT by six-month return, re-ranked each June and December | trend_following | 0.94% a year (Malhotra et al. 2026, walk-forward 2012-2025) | 0.06 | p_all below 0.50; G1 fails (16 trades in 19 years) |
| H046-fomc-bad-news-drift.md | Own SPY 20 sessions after an FOMC day on which SPY fell | post_announcement_drift | 2.5% a year (Ma and Zhang 2023, abstract; the whole figure taken as timing edge, the most generous reading) | 0.21 | p_all below 0.50 |

**The ids H045 and H046 here are draft labels only.** No card with these ids was committed or registered; the next
real card may take H045. The classes are in `qlab/strategies/slate5.py` (tests `tests/test_slate5_drafts.py`).
Sources: `research/papers/2026-12-19-post-publication-sizes-for-fund-candidates.md`.
