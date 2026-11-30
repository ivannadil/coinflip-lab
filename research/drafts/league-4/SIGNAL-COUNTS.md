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

**Correction, later on 2026-11-29: seven rows were counted on wrong fund prices.** The first version of this table
was counted on a panel whose sector funds had their official open and close on another price scale than their bars
(`ENGINE-NOTES.md`, P15). Five funds' daily files are adjusted for a 2-for-1 split on 2025-12-05, and their bars are
raw. So each of those funds seemed to gain about 100% from its open to 15:30 in every session.
- **What it did.** Every residual of a stock in those five sectors (materials, energy, technology, utilities and
  consumer discretionary) was about minus its beta. D01 and D05 then bought and renewed the highest-beta stocks of
  those sectors.
- **Recounted.** The seven runs that read a fund's bars were counted again on the corrected panel: D01, D01.n2,
  D01.n3, D01.n4, D05, D05.n2 and D05.n3 (marked † below).
- **Unchanged.** The other twelve runs never read a fund's bars. Their counts are the same to the last entry.
- **Withdrawn counts.** The first counts of the seven are kept in "As first counted (withdrawn)" below, because
  `APPROVED.md` and the D07 draft cite them.
- **Round-1 results.** Any round-1 result on returns for those seven runs came from the same wrong prices. It does not
  describe the drafts' rules.

| Run | What changes | 2016 (Apr-Dec) | 2017 | 2018 | 2019 | Round 1 | Draft's estimate for round 1 | First trade (draft) | Keys | Positions | Share held | Holding (sessions) | Entries at |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D01 † | baseline: residual reversal | 625 | 903 | 911 | 921 | **3,360** | 3,300-3,700 | 2016-05-02 (May 2016) | 290 | 19.5 | 98% | 5.5 | close |
| D01.n1 | raw five-session return | 631 | 913 | 914 | 921 | 3,379 | (as D01) | 2016-05-02 | 293 | 19.5 | 98% | 5.5 | close |
| D01.n2 † | hold ten, two picks | 322 | 469 | 479 | 480 | **1,750** | about half of D01's | 2016-05-02 | 265 | 19.5 | 98% | 10.5 | close |
| D01.n3 † | stress only (VIX) | 141 | 131 | 792 | 364 | 1,428 | none given | 2016-06-13 | 250 | 8.1 | 54% | 5.4 | close |
| D01.n4 † | rising sectors only | 625 | 904 | 909 | 916 | 3,354 | none given | 2016-05-02 | 294 | 19.5 | 98% | 5.5 | close |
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
| D05 † | baseline: trading-hours residual | 599 | 910 | 918 | 929 | **3,356** | 3,300-3,700 | 2016-05-02 (May 2016) | 294 | 19.5 | 98% | 5.5 | close |
| D05.n1 | raw trading-hours return | 615 | 903 | 930 | 937 | 3,385 | (as D05) | 2016-05-02 | 300 | 19.5 | 98% | 5.4 | close |
| D05.n2 † | today's session only | 632 | 953 | 950 | 951 | 3,486 | (as D05) | 2016-05-02 | 292 | 19.5 | 98% | 5.3 | close |
| D05.n3 † | hold ten, two picks | 320 | 467 | 481 | 482 | **1,750** | about half of D05's | 2016-05-02 | 264 | 19.5 | 98% | 10.5 | close |

† Recounted on the corrected panel (`ENGINE-NOTES.md`, P15).

### As first counted (withdrawn)

These are the seven rows as first counted, on the wrong fund prices. They describe the error, not the drafts' rules.

| Run | 2016 (Apr-Dec) | 2017 | 2018 | 2019 | Round 1 | First trade | Keys | Positions | Share held | Holding (sessions) |
|---|---|---|---|---|---|---|---|---|---|---|
| D01 | 97 | 114 | 164 | 148 | 523 | 2016-05-02 | 105 | 19.5 | 98% | 35.3 |
| D01.n2 | 81 | 87 | 124 | 112 | 404 | 2016-05-02 | 100 | 19.5 | 98% | 45.5 |
| D01.n3 | 83 | 96 | 237 | 179 | 595 | 2016-06-13 | 90 | 8.1 | 54% | 12.9 |
| D01.n4 | 260 | 239 | 271 | 289 | 1,059 | 2016-05-02 | 124 | 19.5 | 98% | 17.4 |
| D05 | 103 | 87 | 153 | 138 | 481 | 2016-05-02 | 102 | 19.5 | 98% | 38.3 |
| D05.n2 | 68 | 86 | 126 | 93 | 373 | 2016-05-02 | 100 | 19.5 | 98% | 49.4 |
| D05.n3 | 85 | 81 | 114 | 95 | 375 | 2016-05-02 | 101 | 19.5 | 98% | 49.0 |

The first version reported 86% (D01) and 87% (D05) of the daily picks as renewals. It put the most-held keys (FCX,
NVDA, MU, AMAT, AMD and oil producers, 540 to 840 sessions each) down to a beta fixed for the month. **That explanation
was wrong.** The renewals came from the fund prices. The slow copies agreed with the code only because both read the
same wrong panel.

## What the counts say

**Every run trades about as its draft expected.**
- **D01 and D05:** 3,360 and 3,356 entries in round 1, inside the drafts' 3,300 to 3,700. A holding lasts 5.5
  sessions. Of the 3,696 daily picks of each, 332 (D01) and 336 (D05), 9%, were keys already held and due out that
  day, so they were renewed instead of replaced. Their two-pick neighbours make 1,750 each, about half.
- **The most-held keys of D01** are still jumpy stocks (FCX 325, WDC 310, MU 283, WYNN 255 and AMD 245 of round 1's 945
  sessions). The raw neighbours, with no beta, make 3,379 and 3,385 entries.
- **D02 and its neighbours** start on 18 October 2016, as estimated.
- **D03** makes about 600 entries a full year, a little above its 450 to 550. Its higher-yield half is close to half.
- **D04** makes exactly 20 picks a night, about 5,020 a full year, as estimated.

**Smaller differences:**
- D01's stress neighbour holds positions on only 54% of sessions, with about 8 positions on average, and makes most
  of its entries in 2018.
- D04's one-year neighbour starts on 14 December 2016, not in January 2017. Its definition needs 240 of its 252 nights,
  and the panel's nights begin on 4 January 2016 (`RECONCILIATION.md`, D04 item 1).
- D03 holds positions on 99% of sessions, with about 9.5 positions on average (about 47% of the book). That matches
  its estimated exposure of 40% to 50%.

These counts settle the drafts' "signal-only count before registration". They say nothing about whether any rule
makes money.

## Second tries (D06 to D08): signal-only counts

Counted 2026-11-29 by the engine's builder, after the fund-price correction (P15), on the drafts as committed. Paper
trading only. As above, these are counts of the rules' weights and of dates. **No return, profit, cost, twin or engine
result was computed.** Two further columns describe the picks from facts known when they were bought:
- **The volatility quintile** of each entry is the twin's own (`twins.vol_quintiles`: the sample standard deviation of
  the 60 daily returns before the entry session, ranked within that day's universe; 1 is the calmest fifth).
- **D08's dividend dates** come from the panel's `dividend` and `known["exdate"]` fields.

Every run's weights passed the engine's section-3 checks on the whole panel.

### (a) Round 1's panel: D07 against D01

The same panel as above, 945 sessions from 2016-04-01. D06 is D04.n1 with the same params (a test checks that the
weights are equal), so its round-1 count is D04.n1's row: 15,300 entries from 2016-12-14.

| Run | 2016 (Apr-Dec) | 2017 | 2018 | 2019 | Round 1 | Picks renewed | Holding (sessions) | Keys | Positions | Entries by volatility quintile, 1 (calm) to 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| D01 (corrected) | 625 | 903 | 911 | 921 | 3,360 | 332 of 3,696 (9%) | 5.5 | 290 | 19.5 | 8%, 13%, 17%, 23%, 38% |
| D07 | 630 | 940 | 930 | 939 | **3,439** | 253 of 3,696 (7%) | 5.4 | 298 | 19.5 | 20%, 22%, 21%, 19%, 17% |

- **Picks and renewals.** Picks are the four keys chosen each session. Renewals are picks less purchases, counting the
  four bought at the panel's last close, which are not trades.
- **Most-held keys over round 1's 945 sessions.**
  - D07: SLB 170, GE 165, SCHW 145, SPG 145, T 140, WFC 140, AIG 139, LYB 138, F 130, SO 125.
  - D01: FCX 325, WDC 310, MU 283, WYNN 255, AMD 245, GE 240, M_20200405 224, AAL_20240922 215, REGN 215, NFLX 207.
- **What D07 changes on round 1.**
  - Its picks spread evenly over the volatility quintiles, as its draft expected. D01's sit mostly in the jumpiest
    two fifths.
  - Its renewals fall a little, from 9% to 7%.
  - Its count does not settle the draft's question. On the corrected panel D01 does not renew as `APPROVED.md` and
    the D07 draft say: those figures were the fund-price error.

**D08 on round 1's panel** (its draft asked for "a count from dates alone on round 1's panel"):
- **Entries:** 15 (2016, from 2016-12-20), 440 (2017), 431 (2018) and 463 (2019), 1,349 in all. The first entry needs
  four dividends after 2016-01-04 and 242 sessions after the fourth-latest.
- **Book:** 215 keys, 12.1 positions on average, positions on 81% of sessions, and 8.5 sessions a trade.
- **Places:** 1,349 of 1,774 candidate events were taken (76%). The 20 places were full on 146 sessions.
- **How the trades ended:**
  - 1,165 (86%) were sold at the last close before an actual ex-dividend date: on the predicted session 357 times,
    one session early 374, two early 227, three to eight early 36, and one late 171 (the cap's close was then the last
    close before it);
  - 169 were sold at the ten-session cap with no ex-date by then;
  - 1 was sold before a split or spin-off, and 14 were still held at the panel's end.

### (b) Round 2's panel: D06, D07 and D08

`build_stock_panel("2020-01-01", "2021-12-31", bar_minutes=30, history_from="2016-01-04")`: 1,511 sessions (505 in round
2, from 2020-01-02), 370 keys, every input file present, corrections table version `4ac55b3bc3ea`.
- Each rule sees the whole panel, as in the runner.
- **Bought in round 2** counts the trades bought at a close from 2020-01-02 on.
- **Carried in** counts the positions bought in the history (the closes of late December 2019) and still held in the
  bars of 2020-01-02. The runner's scored slice starts with no position, so it counts each of them as a trade bought at
  the official open of 2020-01-02 (see the warning below).
- Positions, share held and holding are over round 2's sessions and trades.

| Run | 2020 | 2021 | Bought in round 2 | Carried in | Trades the runner would count | Draft's estimate for round 2 | First trade | Keys | Positions | Share held | Holding (sessions) | 300 trades in round 2? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D06 | 5,060 | 5,020 | 10,080 | 0 | 10,080 | about 10,080 | 2020-01-02 | 106 | 20.0 | 100% | 1.0 | yes |
| D07 | 950 | 941 | 1,891 | 20 | 1,911 | 1,000-1,800 (about 285 if D01's renewals stayed) | 2020-01-02 | 258 | 20.0 | 100% | 5.3 | yes, but see the warning |
| D08 | 453 | 450 | 903 | 10 | 913 | 800-1,000 | 2020-01-02 | 193 | 15.6 | 100% | 8.7 | yes |

- **D06.** Twenty picks every night that has a next session. 65% of its entries are in the jumpiest volatility
  quintile and 23% in the next. Most-held: AAL_20240922 442, F 417, BA 378, UAL 375 and NCLH 327 of 505 nights.
- **D07.**
  - 125 of its 2,020 picks (6%) were renewals.
  - Its entries spread over the volatility quintiles (21%, 21%, 21%, 20%, 18%).
  - Most-held: MRK 105, FISV_20230606 100, GPN 100, V 100 and UAL 92 of 505 sessions.
- **D08.**
  - **Places:** 903 of 1,073 candidate events were taken (84%), inside the draft's 70% to 85%. The 20 places were full
    on 66 sessions.
  - **Sold before an actual ex-dividend date:** 761 trades (84%): 83% of 2020's and 85% of 2021's. The tombstone's
    floor is two-thirds. By the timing of the ex-date:
    - on the predicted session (sold after nine sessions): 243;
    - one session early: 372, two early: 22, three to six early: 15;
    - one session late, sold at the cap's close, which was then the last close before it: 109.
  - **Other ends:** 126 at the cap with no ex-date by then, 2 before a split or spin-off, and 14 still held at the
    panel's end.
  - 50% of its entries are in the two calmest volatility quintiles and 12% in the jumpiest.

**Warning for the runner: D07's round-2 slice is refused as the runner stands.** D07 holds 20 positions bought at the
closes of 24 to 31 December 2019, so all 20 are still held on 2020-01-02.
- `run_scored` slices the panel at 2020-01-02 and starts the slice with no position. Each of the 20 is then a weight
  that rises at bar 0 of 2020-01-02.
- Two of them, LYB and ROST, left the top 200 at the turn of the month (U = 0 on 2020-01-02, U = 1 on 2019-12-31).
  The engine's section-3 check refuses the slice: "entering outside the universe: the weight in LYB rises at
  2020-01-02 bar 0".
- D08 carries 10 positions into 2020, all still in the universe, and its slice passes. D06 sells everything at the
  open and carries nothing.
- Round 1 had no such case, because its history (2016-01-04 to 2016-03-31) had no universe.
- `RECONCILIATION.md` ("What the runner should know") gives the options. The runner is not changed here.
