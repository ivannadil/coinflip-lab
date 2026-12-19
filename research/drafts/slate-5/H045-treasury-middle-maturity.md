---
id: H045
title: Hold the middle-ranked of SHY, IEF and TLT by six-month return, re-ranked at the end of June and December
family: trend_following
status: CARD
novelty: replication
engine: daily
strategy: treasury_middle_maturity
params:
  funds: [SHY, IEF, TLT]
  lookback: 126
  months: [6, 12]
'null': shift
t_hurdle: 2.0
benchmarks:
- IEF
post_publication_from: '2026-01-01'
neighbors:
- label: three-month ranking
  params:
    lookback: 63
- label: twelve-month ranking
  params:
    lookback: 252
- label: re-ranked every quarter end
  params:
    months: [3, 6, 9, 12]
- label: re-ranked every month end
  params:
    months: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
sources:
- Malhotra, Puppala & Pinsky (2026), "Duration Rotation in U.S. Treasury Fixed-Income ETFs: Evidence for a 'Median' Strategy", FinTech 5(2):29 (research/papers/2026-12-19-post-publication-sizes-for-fund-candidates.md, A1)
memory_checked: [H022, H039, H007, H024, H027, H035]
registered: 'draft 2026-12-19 (not committed; power check only)'
---

## Mechanism (as the source claims it, and its weakness)
The paper finds the middle maturities of the Treasury curve beat both the recent winners and losers, walk-forward
+0.94% a year over a Treasury benchmark (2012-2025). It names no forced trader. With only three funds the middle one
is IEF most of the time, so the lab's version is close to holding IEF.

## Failure group most at risk
"no better than its coin-flip twins": a rule that mostly holds one fund is matched by twins holding the same fund.
