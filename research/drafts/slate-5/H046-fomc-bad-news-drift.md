---
id: H046
title: Own SPY for 20 sessions after a scheduled FOMC decision day on which SPY fell
family: post_announcement_drift
status: CARD
novelty: replication
engine: daily
strategy: fomc_bad_news_drift
params:
  symbol: SPY
  hold: 20
'null': shift
t_hurdle: 2.0
benchmarks:
- SPY
post_publication_from: '2024-01-01'
neighbors:
- label: hold 10 sessions
  params:
    hold: 10
- label: hold 15 sessions
  params:
    hold: 15
- label: hold 30 sessions
  params:
    hold: 30
- label: QQQ instead of SPY
  params:
    symbol: QQQ
sources:
- Ma & Zhang (2023), stocks after "bad-news" FOMC days, 2.5% a year, Sharpe 0.43 (abstract only; research/papers/2026-12-19-post-publication-sizes-for-fund-candidates.md, section C)
memory_checked: [H005, H006, H023, H024, H027, H013]
registered: 'draft 2026-12-19 (not committed; power check only)'
---

## Mechanism (as the source claims it)
After an FOMC announcement read as bad news, investors adjust slowly and stocks drift back over about a month. A
fall on the decision day stands in for "bad news" (the lab holds no fed funds futures to measure the surprise).

## Failure group most at risk
"no better than its coin-flip twins": a rule in SPY about a third of the year earns the equity premium on those
days whatever its timing.
