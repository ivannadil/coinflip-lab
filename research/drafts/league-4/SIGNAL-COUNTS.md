# League 4: signal-only counts for the 19 runs (round 1, no returns)

Counted 2026-11-29 by the engine's builder, before any league-4 run on returns. Paper trading only. **These are counts
of weights, nothing else:** no return, profit, cost, twin or engine result of any kind was computed or looked at.

- **Panel:** `build_stock_panel("2016-04-01", "2019-12-31", bar_minutes=30, history_from="2016-01-04")`: 1,006
  sessions (945 in round 1, from 2016-04-01), 324 keys, every input file present, corrections table version
  `4ac55b3bc3ea`.
- **Rules:** `qlab/stocks/rules.py`, each run built with `make(strategy, params)` from the drafts' headers (the
  baseline and each neighbour; `RECONCILIATION.md` gives the reading choices). Every run's weights passed the engine's
  section-3 checks (shapes, sums of at most 1, entries only inside the universe).
- **Definitions:**
  - an **entry** is a trade: a run of consecutive segments (nights and bars) with weight in one key, counted by the
    calendar year of the session in which it is bought;
  - **positions** are the keys held over the night after each close, averaged over round 1's sessions;
  - **share held** is the share of round 1's sessions with any weight in their night or their bars;
  - **holding** is the mean number of nights a trade is held (a close-to-close trade of five sessions holds five);
  - **entries at** says where trades are bought: in the closing auction, the opening auction, or a later bar.
  - These are the rules' own weights, before the engine's handling of halts and stocks that stop trading.

| Run | What changes | 2016 (Apr-Dec) | 2017 | 2018 | 2019 | Round 1 | Draft's estimate for round 1 | First trade (draft) | Keys | Positions | Share held | Holding (sessions) | Entries at |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D01 | baseline: residual reversal | 97 | 114 | 164 | 148 | **523** | 3,300-3,700 | 2016-05-02 (May 2016) | 105 | 19.5 | 98% | **35.3** | close |
| D01.n1 | raw five-session return | 631 | 913 | 914 | 921 | 3,379 | (as D01) | 2016-05-02 | 293 | 19.5 | 98% | 5.5 | close |
| D01.n2 | hold ten, two picks | 81 | 87 | 124 | 112 | **404** | about half of D01's | 2016-05-02 | 100 | 19.5 | 98% | **45.5** | close |
| D01.n3 | stress only (VIX) | 83 | 96 | 237 | 179 | 595 | none given | 2016-06-13 | 90 | 8.1 | 54% | 12.9 | close |
| D01.n4 | rising sectors only | 260 | 239 | 271 | 289 | 1,059 | none given | 2016-05-02 | 124 | 19.5 | 98% | 17.4 | close |
| D02 | baseline: RSI(2) pullback | 125 | 642 | 484 | 483 | 1,734 | 1,600-2,900 | 2016-10-18 (mid-Oct 2016) | 275 | 7.2 | 79% | 3.9 | close |
| D02.n1 | no trend filter | 175 | 879 | 718 | 718 | 2,490 | more than D02 | 2016-10-18 | 290 | 10.7 | 84% | 4.1 | close |
| D02.n2 | trades at the opens | 119 | 625 | 496 | 481 | 1,721 | (as D02) | 2016-10-19 | 274 | 7.3 | 81% | 4.0 | open |
| D02.n3 | IBS below 0.25 | 105 | 449 | 363 | 385 | 1,302 | about 63% of D02's | 2016-10-18 | 269 | 5.5 | 75% | 4.0 | close |
| D03 | baseline: dividend run-up | 447 | 596 | 604 | 587 | 2,234 | 1,700-2,100 | 2016-04-05 (Apr 2016) | 242 | 9.5 | 99% | 4.0 | close |
| D03.n1 | hold through the ex-date | 427 | 565 | 569 | 563 | 2,124 | (as D03) | 2016-04-05 | 243 | 11.2 | 100% | 5.0 | close |
| D03.n2 | higher-yield half | 224 | 290 | 305 | 302 | 1,121 | about half of D03's | 2016-04-06 | 149 | 4.7 | 97% | 4.0 | close |
| D04 | baseline: night winners, 21 nights | 3,820 | 5,020 | 5,020 | 5,020 | 18,880 | about 18,500 | 2016-04-01 (Apr 2016) | 275 | 20.0 | 100% | 1.0 | close |
| D04.n1 | 252-night window | 240 | 5,020 | 5,020 | 5,020 | 15,300 | (from Jan 2017) | 2016-12-14 (Jan 2017) | 134 | 16.2 | 81% | 1.0 | close |
| D04.n2 | 5-night window | 3,820 | 5,020 | 5,020 | 5,020 | 18,880 | (as D04) | 2016-04-01 | 308 | 20.0 | 100% | 1.0 | close |
| D05 | baseline: trading-hours residual | 103 | 87 | 153 | 138 | **481** | 3,300-3,700 | 2016-05-02 (May 2016) | 102 | 19.5 | 98% | **38.3** | close |
| D05.n1 | raw trading-hours return | 615 | 903 | 930 | 937 | 3,385 | (as D05) | 2016-05-02 | 300 | 19.5 | 98% | 5.4 | close |
| D05.n2 | today's session only | 68 | 86 | 126 | 93 | 373 | (as D05) | 2016-05-02 | 100 | 19.5 | 98% | 49.4 | close |
| D05.n3 | hold ten, two picks | 85 | 81 | 114 | 95 | **375** | about half of D05's | 2016-05-02 | 101 | 19.5 | 98% | **49.0** | close |

## What the counts say

**Most runs trade about as their drafts expected.**
- D02 and its neighbours start on 18 October 2016, as estimated.
- D03 makes about 600 entries a full year, a little above its 450 to 550, with the higher-yield half close to half.
- D04 makes exactly 20 picks a night, about 5,020 a full year, as estimated.
- The raw neighbours of D01 and D05 fall inside the 3,300 to 3,700 the drafts give.

**Counts that differ from the drafts' estimates by more than half:**
- **The residual versions of D01 and D05 trade six to seven times less than estimated:** 523 and 481 entries in
  round 1, not 3,300 to 3,700. The same holds for their neighbours with two picks a session (404 and 375, against
  about half of 3,300 to 3,700), and for D05's one-session neighbour (373).
- The reason is renewals. Of D01's 3,696 daily picks in round 1, 3,173 (86%) were keys already held and due to be
  sold that day, so they were renewed instead of replaced; D05: 3,215 of 3,696 (87%). An average holding lasts 35 to
  49 sessions instead of 5 or 10. The most-held keys are high-beta stocks (FCX, NVDA, MU, AMAT, AMD and oil producers), each held through 540
  to 840 of round 1's 945 sessions.
- This is a property of the rules as written, not of the code. The slow copy of each draft, written from its text
  with plain loops, gives the same weights on the first 333 sessions of the real panel. A likely mechanism: the beta
  is fixed for each month, so in a sector that trends during the month the residual R - beta x R_f carries the trend
  times the beta's error, and the same stocks stay at the bottom.
- The raw neighbours, with no beta, rotate as expected: 3,379 and 3,385 entries, five-and-a-half-session holdings.

**Smaller differences, within half of the estimate:**
- D01's stress neighbour holds positions on only 54% of sessions, about 8 positions on average.
- D04's one-year neighbour starts on 14 December 2016, not in January 2017, because its definition needs 240 of its
  252 nights and the panel's nights begin on 4 January 2016 (`RECONCILIATION.md`, D04 item 1).
- D03 holds positions on 99% of sessions, with about 9.5 positions on average (about 47% of the book), matching its
  estimated exposure of 40% to 50%.

These counts settle the drafts' "signal-only count before registration". They say nothing about whether any rule
makes money.
