# Clean-room audit: league 4, D06 (night winners over 252 nights), round 2

Paper trading only. Written 2026-11-29 by the independent auditor. It was done three times that evening, each time
after the lab re-ran round 2:
- under conventions 1.4, at about 21:07;
- under 1.5, at about 22:01;
- under 1.6, at about 22:40.

Each version's results are kept below.

**Scope.** D06's daily net excess returns on league 4's round 2. The scored sessions are 2020-01-02 to 2021-12-31,
with history from 2016-01-04, starting flat.

**Sources used for the rebuild.**
- `research/drafts/league-4/D06-night-winners-one-year.md`, and D04's draft for the rules D06 inherits.
- `RECONCILIATION.md`, for D04 items 1 to 4 and D06 item 1 only.
- `research/CONVENTIONS-STOCKS.md` sections 1 to 6, plus its change lists from 1.4 to 1.5 and from 1.5 to 1.6. The
  body of sections 1 to 6 is unchanged since 1.4.
- `research/CONVENTIONS.md`, for the T-bill and Newey-West rules.
- The raw files in `data/` and `research/audits/league4-inputs/`.

**How it was done.**
- Plain pandas and numpy; `qlab` is never imported. Every table is cut at 2021-12-31 straight after it is read.
- The 1.5 and 1.6 rules were written from the page alone; I opened nothing under `qlab/` for them. During the 1.4
  audit, after those numbers were saved, I had read parts of `qlab/research/league4.py` (the runner's start-flat and
  pass/fail code). That file does not contain the panel or engine logic that 1.5 and 1.6 change.

**Files.**
- `league4_D06_round2_cleanroom.py`: runs under 1.6 by default.
  - `--conventions 1.5` and `--conventions 1.4` reproduce the earlier audits' main numbers bit for bit.
  - `--outage-strict` and `--outage-median-rows` are the 1.6 alternative readings.
  - `--twins 200` runs the extra twin check.
- `league4_D06_round2_cleanroom.json`: the 1.6 results at the top level, the earlier audits under `under_1_5` and
  `under_1_4`.
- This note.

## Under conventions 1.6 (the second re-run of round 2)

**Saved before the comparison.**
- **Primary numbers,** 2026-11-29 22:26:14 PST: JSON sha256
  `1c9d6bf5a3546d28ffe37b516d8b2a48e071ed10ffd156d89328627135778bd3`, script sha256
  `47b08f608cc88bfad0e29074792bea567848b8ce0d8c062e5a65a3fbc37ddc07`.
- **One more alternative reading,** added at 22:28:33 PST, still before the lab's files existed: the outage gap
  counted as one night in the signal. JSON `b0373d6b3f63783291ca2c2d7c925190e8d3bf985b83a943d3d5ab03a558615c`,
  script `f13bc3311c816d77faae1e310d0c3b4bafad5a209a86a0edc33a87c1f9d0a9c4`. The primary numbers did not change.
- **The lab's files:** `round2.json`, `round2_daily.csv` and `round2.md` were written at 22:33.

### Verdict

**Reproduced exactly.** Every number in the lab's D06 row equals mine to floating-point rounding. The daily series
agrees to 2.2e-16 on all 505 sessions. There is no mismatch to explain.

On every point where the new outage rule could be read two ways, my primary reading turned out to be the lab's. The
points are listed under the reading choices below.

### Comparison table

The lab's numbers are from `research/reports/league-4/round2.json`, `rows.D06` (run 2026-11-30 06:33 UTC, code
fb80719, data fingerprint 82919bef75bc).

| Field | Clean room | Lab | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions (first, last) | 505 (2020-01-02, 2021-12-31) | 505 | 0 | | same |
| Trades | 10,079 | 10,079 | 0 | 2% | PASS |
| Mean net excess a year | 21.636535% | 21.636535% | 1.2e-15 | 10% rel. or 0.10 pt | PASS |
| Mean gross excess a year | 37.147488% | 37.147488% | 6.7e-16 | same | PASS |
| Cost a year | 15.501200% | 15.501200% | 0 (bit-identical) | | PASS |
| Newey-West t (5 lags) | 1.236440 | 1.236440 | 7.3e-15 | 0.15 | PASS |
| Sharpe ratio | 0.813512 | 0.813512 | 4.3e-15 | | same |
| Volatility a year | 26.596454% | 26.596454% | 5.6e-17 | | same |
| Mean net at double cost | 6.130439% | 6.130439% | 8.3e-16 | | same |
| Exposure (mean weight over segments) | 0.0727864 | 0.0727864 | 0 (bit-identical) | | same |

**Secondary fields.**
- **Equal to rounding:**
  - win rate 0.534676; average win 1.35084%; average loss -1.36556%; expectancy per trade 8.6833 bp;
  - top-5 share 0.732075; max drawdown 28.1044%; 109 distinct keys;
  - average segments held 1.016668 and nights held 1.001191 (the 12 carried trades each span 15 segments and two
    nights);
  - `by_year` 22.917% and 16.888%.
- **Beta and alpha against SPY:** beta 0.67096 against 0.67095; alpha 5.503% against 5.500% a year; alpha t 0.4685
  against 0.4683 (Yahoo SPY, as before).
- **Twins:**
  - The lab's 500: p = 0.002, mean 12.64%, 95th percentile 17.25%.
  - Mine, 200 twins: p = 0.005 (the rule beat all), mean 12.79%, 95th percentile 17.38%, best 20.29%.

**Daily series.**
- **Against `round2_runs/D06.json` (full precision):** correlation 0.9999999999999998. The largest differences are
  2.2e-16 (2021-02-25, 2021-10-26, 2020-04-22, 2021-06-16, 2021-06-10).
- **Against `round2_daily.csv`:** at most 4.98e-12 (2020-03-04), which is the CSV's 10-digit rounding.

### What 1.6 changed for D06

The mean rose from 21.311% to 21.637% a year (+0.325 pt); t went from 1.220 to 1.236. Fourteen days moved.

**The carry: +0.477 pt.** This is item 1.
- On 2021-10-25, 156 of the panel's keys (119 in the universe) have an outage.
- 12 of the 20 picks bought at the 2021-10-22 close are among them: BA, CCL, COP, DVN, F, FCX, GE, GNRC, NCLH, NUE,
  OXY, SPG.
- They cannot be sold at the 2021-10-25 open. They are carried and sold at the 2021-10-26 open, earning the move from
  the 2021-10-22 close: from -1.17% (F) to +7.25% (NUE), mean +2.09%.
- The two days: 2021-10-25 loses 27.9 bp and 2021-10-26 gains 123.4 bp.

**The signal: -0.151 pt.**
- Those keys' nights of 2021-10-25 and 2021-10-26 leave their 252-night means.
- That swaps one pick on each of 12 days in November and December 2021. Examples: TSLA for DE on 2021-11-29; DVN for
  CCL, TSLA or TMO from 2021-12-23 to 2021-12-29.

**The other two items.**
- LB 2021-08-02 is no trade (item 3), as the lab's 1.5 run already booked it.
- Item 2, the fill inside a session with no trade, cannot touch D06, which trades only at the open and the close.

### Interpretation choices new in 1.6 (each turned out to be the lab's)

1. **Which key-days are tested.** The outage test applies only where the key has a 15-minute file for that year:
   "its bars stop early" needs bars.
   - The strict alternative counts a year with no file as "bars stop early". It adds 112 outage key-days in
     2019-2021, all ordinary thin sessions: 2019-12-24 (29 keys), Black Friday, 2019-12-26, 2020-12-24.
   - Those fall in years when the keys were outside the universe. The mean under the strict reading would be
     21.327%.
2. **The median.** It is taken over the key's volumes in the 20 panel sessions before the day, with zero-volume rows
   not counted. Using the previous 20 rows gives the same result.
3. **Nights next to an outage.** Outage rows are dropped before corporate actions are derived, and the two nights
   next to an outage are missing in the signal. Counting the gap as one night instead gives 21.882%.
4. **The T-bill on a carried weight.** It is paid on every night of the gap, as cash would earn it. The two other
   bookings differ by 2.5e-6 on one day.
5. **The ex-date flag** on a day without a daily bar stays 0. With a NaN flag, the 12 outage keys and LB would not be
   eligible on 2021-10-22 and 2021-08-02, giving 21.155%.
6. **A purchase at the close of a key's last real session** is no trade (item 3).

### Findings under 1.6 (none changes a number)

1. **The outage rule holds positions through a session that really traded.**
   - The market was open on 2021-10-25; only Alpaca's data broke.
   - That day's official opens look sound. In the 1.4 audit the daily open equalled the first 15-minute bar's open,
     with a median gap of 0 bp.
   - Yet the rule treats the day like a halt. The 12 positions therefore earn the whole move from the 2021-10-22
     close to the 2021-10-26 open, instead of being sold at the 2021-10-25 open.
   - For D06 this one event adds +0.48 pt a year, and the sign is luck.
   - Selling at the 2021-10-25 open, as 1.5 did, is closer to what a trader could have done. Which to use is the
     lab's call.
2. **On the night into 2021-10-26 the book holds 160% of capital.**
   - The 12 carried positions (12/20) sit on top of a full new book (20/20). The lab's exposure field, bit-identical
     to mine, counts the same.
   - The draft says "never more than 1 in total". Section 3 caps the rule's own weights at 1, but section 4's carry
     adds to them, and neither page says what a rule may buy while capital is stuck in an unsold position.
   - This is an ambiguity in the written rules. The rule and its twins are treated alike, so the twin test is not
     tilted. The money test is: the extra 60% earned +2.09% that night, about +1.25% of capital.
3. **Still standing from the earlier audits:**
   - "passes" is judged on mean > 0, while the draft's own Prediction asks for t ≥ 2.0. The net t is now 1.24; the
     gross t is 2.12.
   - `by_year` is a compounded return and is not labelled as one (2021: 16.89% compounded).
   - `dropped_at_start` still reads 20.
4. **Checked and fine:**
   - The 1.6 spread snapshot (22:14) is byte-identical to my input.
   - The page now records the corrected 1.5 item 3, and the RCL (2020-03-13) and VRTX (2019-10-21) cases.
   - VRTX had normal volume that day, so it is not an outage, and 2019 holds no D06 decision.

**Not checked:** the look-ahead test, the lab's own twin draws, the field-wide SPA and Reality Check.

## Under conventions 1.5 (the first re-run of round 2; the lab files it compares against are now in
`research/reports/league-4/round2-withdrawn-1.5/`)

**Saved before the comparison.** 2026-11-29 21:46:35 PST:
- JSON sha256 `9e8917e374b478c26a0ad86a21bf10b82aa7669c6f7b3361dabbc0fe5fec9e93`;
- script sha256 `bd3c2582116a76671dc98a6bbd49afafe3c83db6a10db029215b5d26f9ceb45a`.

The lab wrote the new `round2.json`, `round2_daily.csv` and `round2.md` at 21:56. After the hash, the script changed
only in the extra twin function, which now books a twin's night the way section 4 books the rule's. The current
script reproduces every saved 1.5 number exactly.

### Verdict

**Reproduced within every tolerance.** One trade and one daily value differ, and the cause is an ambiguity in the
written rules.
- **The difference:** 2021-08-03, by 1.67e-5 (0.17 bp), from one trade in LB_20210802. The other 504 days agree to
  2.2e-16.
- **The trade:** LB_20210802 is bought at the close of 2021-08-02, its last real bar. Under rule 2 it never has a
  daily bar again; only zero-volume placeholders follow.
- **What the rules say:** section 4's stopped-trading rule ends the holding "on its last day with a bar: at that
  day's close price", which here is the purchase close itself. The page does not say whether that purchase is
  charged and counted.
- **The two readings:** I charged the closing-auction purchase (3.34 bp on 1/20 of capital) and counted the trade.
  The lab treats it as no trade.
- **Under the lab's reading,** which is one of my alternatives saved before the comparison, every daily value and
  every summary field matches to floating-point rounding.

### Comparison table

The lab's numbers are from `research/reports/league-4/round2.json`, `rows.D06` (run 2026-11-30 05:56 UTC, code
f701432, data fingerprint 82919bef75bc).

| Field | Mine (primary) | Lab | Difference | Tolerance | Result | Mine under the lab's reading |
|---|---|---|---|---|---|---|
| Sessions (first, last) | 505 (2020-01-02, 2021-12-31) | 505 | 0 | | same | 505 |
| Trades | 10,080 | 10,079 | 1 (0.01%) | 2% | PASS | 10,079 |
| Mean net excess a year | 21.31025% | 21.31109% | 0.0008 pt | 10% rel. or 0.10 pt | PASS | 21.31109% (diff 1.5e-15) |
| Mean gross excess a year | 36.81409% | 36.81409% | 8.9e-16 | same | PASS | equal |
| Cost a year | 15.49436% | 15.49352% | 0.0008 pt | | PASS | equal (bit-identical) |
| Newey-West t (5 lags) | 1.219765 | 1.219814 | 0.00005 | 0.15 | PASS | equal (diff 9e-15) |
| Sharpe ratio | 0.802126 | 0.802157 | 0.00003 | | same | equal |
| Volatility a year | 26.56721% | 26.56722% | 1e-7 | | same | equal |
| Mean net at double cost | 5.81128% | 5.81294% | 0.0017 pt | | same | equal |
| Share of sessions with a position | 504/505 | (exposure 0.0715983) | | | same | exposure equal |

**Secondary fields** (mine under the lab's reading):
- **Equal to rounding:**
  - win rate 0.534478; average win 1.34858%; average loss -1.36459%; expectancy per trade 8.5538 bp;
  - top-5 share 0.744227; max drawdown 28.1044%; 109 distinct keys; exposure 0.0715983;
  - `by_year` 22.917% and 16.147%.
- **Beta and alpha against SPY:** beta 0.67119 against 0.67118; alpha 5.172% against 5.169%; alpha t 0.4416 against
  0.4414. The small gap is again SPY's price source.
- **Twins:**
  - The lab's 500: p = 0.002 (the rule beat all), mean 12.25%, 95th percentile 16.79%.
  - Mine, 200 twins (seed 11, from section 9 only): p = 0.005 (beat all), mean 12.49%, 95th percentile 17.80%, best
    20.68%.

**Daily series.**
- **Against `round2_runs/D06.json` (full precision):**
  - One day differs: 2021-08-03, by 1.67e-5. Correlation 0.999999999.
  - Under the lab's reading: correlation 1.0, and the largest difference is 2.2e-16 (2021-02-25, 2021-06-09,
    2020-09-09, 2020-09-16, 2021-10-19).
- **Against `round2_daily.csv` (10 significant digits):** the same single day. Otherwise at most 5.0e-12, which is
  the CSV's rounding.

### What 1.5 changed for D06

The mean rose from 21.147% to 21.311% a year (+0.164 pt, lab's figures); t went from 1.211 to 1.220. Only two days
move.

**2021-10-26: +0.597% becomes +0.922% (+32.5 bp).** This is rule 1.
- On 2021-10-25, 119 universe keys lose their bars: 118 have only a 09:30 bar and AXP has none. That leaves 81
  eligible.
- 12 of the 20 picks drop out: BA, CCL, COP, DVN, F, FCX, GE, GNRC, NCLH, NUE, OXY, SPG. Their signals were 24 to
  36 bp, and their nights averaged +58 bp.
- 12 lower-ranked keys come in: A, ALGN, AMD, BKNG, ISRG, KLAC, MCHP, MU, NVDA, PYPL, QCOM, XLNX_20220214. Their
  signals were 18 to 22 bp, and their nights averaged +115 bp (NVDA +3.55%).

**2021-08-03: +0.33 bp under the lab's reading (+0.17 bp under mine).** This is rule 2.
- Under 1.4, LB_20210802's position was "sold" at a zero-volume placeholder, 79.92, which is its own 08-02 close.
- Under 1.5 the holding stops trading. The lab books no trade.

**Changed signals, no changed picks.** BIIB's nights of 2020-11-06 and 2020-11-09 drop out of its signal, and so do
DOW's 62 placeholder nights in the 2019 window. Neither stock reaches the top 20; BIIB's best rank afterwards is
31st. The first three trades (the hand check) are unchanged.

### Interpretation choices new in 1.5 (fixed before the comparison)

1. **Rule 1 test.** A key-day passes if it has a traded 15-minute bar that starts at or after 15:00 (12:00 on an
   early close) and before the session's end. That covers 30-minute bars n_bars-2 and n_bars-1.
   - Alpaca's files hold 3,584 bars after 13:00 on the 2020-2021 early-close days. They lie outside the 7-bar
     session and are ignored.
   - The test applies only to key-days with a daily bar, counted after rule 2.
2. **Rule 2.** Zero-volume rows are dropped when the file is read, before the corporate actions are derived.
3. **Nights next to a zero-volume gap** are NaN, by section 2's formula. Counting the gap as one night instead
   changes no pick.
4. **A stopped holding** pays its purchase and no sale, and is cash from the purchase close (no T-bill deduction).
   This is the one choice that differs from the lab.
5. **The ex-date flag** on a day without a daily bar stays 0 (section 2: "1, 0, 0 on days without an event"). Under
   1.5 this matters for one pick: with a NaN flag, LB_20210802 is not eligible on 2021-08-02.

**Alternative readings under 1.5, saved before the comparison** (mean net a year, t, trades):
- stopped holding booked as no trade: 21.311%, 1.2198, 10,079. **This is the lab's.**
- stopped holding booked as a round trip: 21.309%, 1.2197, 10,080;
- ex-date flag NaN on days without a bar: 21.288%, 1.2184;
- rule 1 off (rule 2 only): 21.148%, 1.2109;
- zero-volume gap counted as one night in the signal: unchanged;
- as under 1.4:
  - the v1.2 open charge: 7.61%, 0.43;
  - no ex-date skip: 21.12%, 1.20;
  - a position carried in from 2019-12-31: 21.64%, 1.24;
  - close side only: 29.06%, 1.66;
  - no T-bill subtraction: 21.50%, 1.23.

### Cause of the one difference

**This is an ambiguity in the written rules,** not a lab bug and not a coding error of mine. Section 4's
stopped-trading rule and its 1.2 notes (E3 to E5) do not say what happens to a purchase made at the close of a key's
last day with a bar.
- **The lab's reading:** the holding ends at the price it was bought at, so there is no trade and no cost.
- **My reading:** the closing-auction order was filled, since LB traded normally that day. Its cost is real and the
  trade counts.
- **Neither books the night's real return.** At the 2021-08-03 open, L Brands spun off Victoria's Secret and became
  Bath & Body Works. The lab's data have no price for that holding.
- **Size:** one trade at 1/20 of capital, 0.17 bp on one day, 0.0008 points a year.

### Findings under 1.5

1. **Item 3 of the 1.4-to-1.5 change list is wrong.** It says both rules "can only make results worse or leave them
   unchanged".
   - In the lab's own re-run every rule's after-cost mean rose:
     - D06: 21.15% to 21.31%;
     - D07: 22.63% to 22.78%;
     - D08: 25.42% to 25.69%;
     - D09: 34.07% to 34.08%.
   - For D06 the mechanism is clear. Rule 1 removes eligible keys, so in a top-20 ranking the next keys move up, and
     on 2021-10-25 the replacements had the better night.
   - A fix that changes eligibility can move a ranking rule's result either way. The sentence should be corrected;
     no number depends on it.
2. **LB_20210802 was bought on the eve of a missed corporate action.**
   - The draft skips any night that has "a dividend, split or spin-off at the next open". The 2021-08-03 spin-off and
     rename appear in no data, so the skip could not fire. LB was bought under 1.4 and under 1.5.
   - Skipping it would give 21.288%, via my NaN-flag reading, which buys the 21st key instead.
   - Section 1b's list of checked spin-offs does not name Victoria's Secret. The corrections table, or the spell
     logic, should mark it.
3. **RCL on 2020-03-13 is caught by rule 1 but missing from the page's list.**
   - Its 15-minute bars stop at 14:45 ET, yet it traded to the close: the last bar closed at 32.33 and the official
     close was 28.94.
   - The page lists 2021-10-25 (119 keys), 2022-01-26, 2022-03-08 and "one key-day in 2016-2019". For 2020-2021 I
     find 119 on 2021-10-25, which agrees, plus RCL on 2020-03-13.
   - No effect on D06 (RCL's signal was -14 bp). D07 and D09 read the 15:30 price, so they should be checked.
4. **Still standing from the 1.4 audit:**
   - "passes" is judged on mean > 0, while the draft's own Prediction asks for t ≥ 2.0. The net t is now 1.22; the
     gross t is 2.11.
   - `by_year` is a compounded return and is not labelled as one: 2021 shows 16.15% compounded against a 16.23% mean,
     and 2020 shows 22.92% against 26.37%.
   - `dropped_at_start` still reads 20.
5. **Checked and fine:** the re-run's spread snapshot (21:36) is byte-identical to my input.

**Not checked:** the look-ahead test, the lab's own twin draws, the field-wide SPA and Reality Check.

## Under conventions 1.4 (the first audit, kept as written at about 21:07)

The lab files this section compares against are now in `research/reports/league-4/round2-withdrawn/`.

**Saved before that comparison.** 2026-11-29 20:56 PST, before `research/reports/` was opened:
- JSON sha256 `fcf998a0ae8b24a1f119c4c4010c105d838164ffad4623bea47e2fdb9b2057a3`, since moved under `under_1_4`;
- script sha256 `eeb5ec4f73fa122c7225a36e3ec52ac1dcbb7daf90e16ade3ae55a82bfb32bc0`.

### Verdict

**Reproduced exactly.** Every number in the lab's D06 row equals mine to floating-point rounding (relative
differences of about 1e-14). The daily series agrees to 2.2e-16 on every session. There is no mismatch to explain.

There are three side findings below; none of them changes a number:
- the "passes" verdict depends on a reading of the written rules;
- two report fields are labelled in a way that misleads;
- the cache has data defects that D06 does not touch but other rules might.

### Comparison table

The lab's numbers are from `research/reports/league-4/round2.json`, `rows.D06`.

| Field | Clean room | Lab | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions (first, last) | 505 (2020-01-02, 2021-12-31) | 505 (2020-01-02, 2021-12-31) | 0 | | same |
| Trades | 10,080 | 10,080 | 0 | 2% | PASS |
| Mean net excess a year | 21.147137% | 21.147137% | 1.5e-15 | 10% rel. or 0.10 pt | PASS |
| Mean gross excess a year | 36.644907% | 36.644907% | 8.3e-16 | same | PASS |
| Cost a year | 15.488372% | 15.488372% | 0 (bit-identical) | | PASS |
| Volatility a year | 26.563071% | 26.563071% | 5.6e-17 | | same |
| Sharpe ratio | 0.796110 | 0.796110 | 5.4e-15 | | same |
| Newey-West t (5 lags) | 1.210837 | 1.210837 | 8.9e-15 | 0.15 | PASS |
| Mean net at double cost | 5.654214% | 5.654214% | 6.7e-16 | | same |
| Share of sessions with a position | 504/505 = 99.80% | (exposure 0.0716054) | exposure equal | | same |
| Max drawdown | 28.104399% | 28.104399% | 2.2e-16 | | same |

Secondary fields:
- **Equal to rounding:**
  - win rate 0.534425; average win 1.34737%; average loss -1.36432%; expectancy per trade 8.4877 bp;
  - 106 distinct keys; top-5 share of the net result 0.750141;
  - `by_year` 22.917% and 15.768% (but see finding 3).
- **Beta and alpha against SPY:** beta 0.67119 against 0.67118; alpha 5.008% against 5.005% a year; alpha t 0.4278
  against 0.4276. I used Yahoo's SPY daily file; the small gap fits a different SPY price source. Reported only, not
  deciding.

**Daily series.**
- **Against `round2_runs/D06.json` (full precision):** 505 sessions, correlation 0.9999999999999998. The largest
  absolute difference is 2.2e-16 (2021-02-25, 2021-06-09, 2020-09-09, 2020-09-16, 2021-10-19). 378 of 505 days are
  bit-identical; the rest differ by one rounding step from summation order.
- **Against `round2_daily.csv` (column D06, 10 significant digits):** correlation 1.0. The largest differences are
  4.98e-12 (2020-03-04), 4.91e-12 (2020-11-24), 4.91e-12 (2020-08-11), 4.89e-12 (2021-12-20) and 4.84e-12
  (2020-06-05). That is the CSV's rounding.

### The first three trades by hand

The check reads raw CSV lines with `csv` and `gzip` only; it does not use the panel arrays.
- **Trades:** the three top-ranked picks at the close of 2020-01-02, each sold at the open of 2020-01-03.
- **Signal window:** the 252 nights from 2019-01-03 to 2020-01-02, all finite for these three keys.
- **T-bill:** 1.495% on 2020-01-02, so the night's accrual is 0.01495 × 1/360 = 0.415 bp.
- **Cost per side:** max(0.15, `rest` 2020) + 0.35 bp.

| Pick (rank) | S (bp) | Dividends in window | C 2020-01-02 | O 2020-01-03 | Night | Half-spread `rest` 2020 | Cost a side | Net excess of the trade | Share of the day |
|---|---|---|---|---|---|---|---|---|---|
| AMD (1) | 31.475 | none | 49.10 | 48.03 | -2.17923% | 0.8874 | 1.2374 bp | -2.20813% | -11.04 bp |
| TGT (2) | 24.623 | 0.644, 0.6413, 0.6596, 0.6612 | 126.07 | 124.66 | -1.11843% | 1.7581 | 2.1081 bp | -1.16474% | -5.82 bp |
| LRCX (3) | 18.014 | 1.1014, 1.1087, 1.1435, 1.1511 | 297.89 | 292.05 | -1.96046% | 4.4710 | 4.8210 bp | -2.06103% | -10.31 bp |

- **Agreement with the panel:** each value equals the panel's to about 1e-15 (signal, night return, cost per side).
- **Ex-date test:** no split, dividend or spin-off on 2020-01-03 for any of the three. The split and dividend factor
  ratios are 1 to within 1e-5.
- **Dividends:** they come from the multiplicative adjustment, as section 1a says. TGT's paid amounts were 0.64 and
  0.66; the small excess is the known Alpaca effect.
- **Rank cutoff:** 20th was CMCSA at 13.380 bp; 21st was EA_20260804 at 13.352 bp.
- **The whole day 2020-01-03:** net -1.47486%, gross -1.41428%, cost 6.10 bp. The lab's value is -0.01474856508.

### Interpretation choices (each fixed before the lab's numbers were read)

1. **Universe.**
   - U = 1 when the key is in the top-200 list for d's month and its spell covers d.
   - A key `TICKER_YYYYMMDD` ends on YYYYMMDD (its last member day), which is the next change row's date minus one
     calendar day. I checked this for all 10 ended spells in the scored lists. Its start is the first row of that run.
   - The components table is cut at 2021-12-31. A spell still running then, or one whose name ends after 2021, is
     open-ended. All 284 keys of the 2020-2021 lists resolve; no ticker appears under two keys.
   - The gaps in `gaps.json` all fall outside 2020-2021.
2. **Corporate actions** follow section 1a on consecutive rows of the key's own daily file.
   - A split ratio is snapped to p/q (p, q ≤ 50) only within max(0.1%, half-cent rounding noise).
   - The spin-off test x uses the observed ratios.
   - The corrections table overrides `split` and `spin_value` only, never the dividend.
   - Alpaca books three spin-offs as split factors: DD on 2019-04-02, FTV on 2020-10-09 and VFC on 2019-05-23. They
     are kept as derived. A split of C/(C-SV) gives the same night return as a spin-off value SV, and both set the
     ex-date flag.
3. **Night return.** night[d] = O[d] / ((C[d-1] - D[d] - SV[d]) / s[d]) - 1, where d-1 is the previous panel session.
   It is NaN when either price is missing. The first panel session has no night.
4. **Signal.** S is the mean of the finite nights among the 252 panel sessions ending on d, defined when at least 240
   are finite (ceil(0.95 × 252) with a floating-point guard). It does not depend on U.
5. **P(d,k) finite** means some 15-minute bar with a trade (finite close, volume above 0) starts in [09:30, 15:30).
   On the three early-close sessions in 2020-2021 the window is [09:30, 12:30), i.e. bars 0 to L(d).
6. **Ex-date flag.** known["exdate"][d+1] = 0 exactly is required. On a day with no daily bar I set the flag to 0.
   The alternative, NaN, changes no pick.
7. **Picks.** The 20 eligible keys with the highest S, ties by key name. There is no pick on 2021-12-31, the panel's
   last session.
8. **Returns.** Day d = (1 + Σ_k (1/20)(night[d,k] - rf_night[d]) - buy cost) × (1 - sale cost) - 1.
   - The buy cost is charged at the close of d-1, in the night segment; the sale cost at the open of d, in bar 0.
   - 2020-01-02 is 0, because nothing is carried in.
   - No pick ever lacked a daily bar on its buy or sale day, so the halt rules were never needed.
9. **Costs.**
   - Each side costs max(0.15, `rest` half-spread) + 0.35 bp, at the close and at the open alike (v1.4).
   - The spread year is the transaction day's year: nearest sampled year, earlier on a tie. The source is
     `league4-inputs/half_spread_bps_stocks_round2.json`, which is byte-identical to the lab's round-2 snapshot.
   - A key with no entry pays half a cent over the day's official open (174 of 10,080 buy sides).
   - "Cost a year" is the mean of the summed side costs × 252. Gross minus net, which includes the compounding cross
     term, gives 15.4978%.
10. **T-bill.** `_IRX` close, forward-filled onto sessions, divided by 100 and floored at 0. A night accrues rf[d-1]
    × calendar days / 360.
11. **Statistics.**
    - Annual mean = daily mean × 252.
    - Volatility and Sharpe use the sample standard deviation (ddof 1). With ddof 0, Sharpe is 0.7969.
    - Newey-West t uses Bartlett weights and floor(4 (505/100)^(2/9)) = 5 lags.
    - Trades = picks, because each night is its own trade.

**Alternative readings, computed before the comparison** (mean net a year, t):
- the v1.2 open charge (09:31 quoted `open` spread): 7.45%, 0.42;
- no ex-date skip: 20.95%, 1.20;
- a position carried in from the 2019-12-31 close: 21.47%, 1.23, 10,100 trades;
- close side only: 28.90%, 1.65;
- no T-bill subtraction: 21.34%, 1.22;
- P not required: unchanged.

The baseline reading is the one that matched.

### Findings (none changes D06's round-2 numbers)

1. **"Passes" depends on which written rule governs. This is an ambiguity in the written rules, not a code bug, but
   it decides the verdict.**
   - D06's Prediction says: "net of costs, the rule's mean daily excess return is positive with t ≥ 2.0". The card
     sets `t_hurdle: 2.0`.
   - The net t is 1.21. The gross t is 2.10.
   - The lab marks D06 held up because `failed_conditions` in `qlab/research/league4.py` tests "made money after
     costs" as `mean_excess_annual > 0`. It applies no t-hurdle, and in round 2 it skips the double-cost test.
   - That follows `APPROVED.md`'s round-2 conditions and D06's own Tombstone list, neither of which names a t.
   - Under the Prediction's wording, D06 did not hold up. The final's written conditions have no t either. The lead
     should say which reading governs before the final is opened.
2. **`dropped_at_start: 20` and RECONCILIATION's "D06 carries none" mean different things.**
   - `start_flat` counts the keys held on the night of 2019-12-31, even when no scored slot changes.
   - D06's 20 are sold at the 2020-01-02 open, which the scored slice never charges or credits.
   - The field overstates what was removed. There is no effect on any number.
3. **`by_year` is a compounded calendar-year return, while "After costs" is the arithmetic mean × 252.**
   - 2020: compounded 22.92%, mean 26.37%. 2021: compounded 15.77%, mean 15.90%.
   - The round2.md table "Baselines after costs, by year" does not say so. A reader would take 2020 as below the
     two-year 21.15% when its mean was above it. This is a labelling problem.
4. **Data defects in the shared cache.** Both implementations read them the same way. I checked each one: none
   changes a D06 pick or return.
   - **2021-10-25 is a truncated feed.**
     - 118 of the 200 universe keys have a single 09:30 15-minute bar; AXP has none; 81 are complete.
     - The daily bars carry 3 to about 280 trades (AXP: o = h = l = c = 182.31, 34 trades). The daily opens and
       closes still look sound: the spread of night and open-to-close returns across keys is normal, and TSLA shows
       its real +4.49% gap.
     - For D06 only AXP's eligibility that day changes, and its S of 16.3 bp is below the 23.9 bp cutoff.
     - **Lead for the D07 and D09 audits:** on this day the "15:30 price" of those 118 keys is really their
       09:30-09:45 price.
   - **Zero-volume placeholder bars are taken as real sessions.**
     - BIIB on 2020-11-06 (a halt): o = c = 328.90, the prior close.
     - DOW: 396 bars at 66.65 from 2017-09-01 to 2019-04-01, then a false -17.3% first night.
     - LB_20210802 after its spell.
     - Because a daily bar exists, section 4's halt rule does not fire. A holding could be "sold" at the halted
       price, dodging BIIB's -29.8% gap into 2020-11-09.
     - For D06, BIIB was not near the picks then, and DOW never makes the top 20 with or without the placeholders.
     - Suggested before the final: treat v = 0, n = 0 bars as no daily bar.
5. **Checked and fine.**
   - The live spread table was rewritten at 20:38, during the round. The runner costs every run from the 20:27
     snapshot, and my input equals it byte for byte.
   - `action_corrections.csv` and `CONVENTIONS-STOCKS.md` were modified at 20:45, after the run (20:43). D06's round
     2 reproduces exactly on the current files. The run's `data_fingerprint` may no longer match them; I did not
     recompute it, because that would mean hashing post-2021 rows.
6. **Extra twin check (not deciding; written from section 9 only).**
   - Setup: 200 volatility-matched stock-swap twins, seed 11.
   - Result: twin mean 12.44%, 95th percentile 17.42%, best 21.13%, against the rule's 21.15%. The rule beat all
     200, so p = 0.005.
   - The lab's 500 twins: p = 0.002, mean 12.22%, 95th percentile 16.85%.
   - These are consistent: p ≤ 0.05 is robust, but "beat every twin" is close (the best of my 200 came within 0.02
     points).
   - 65% of the picks are in the most volatile quintile and 23% in the next.

**Not checked:** the look-ahead test, the lab's own twin draws, the field-wide SPA and Reality Check.

**Lockbox note.** No post-2021 price, return or spread was printed or used, and the script cuts every table at
2021-12-31. While exploring, before truncating, I displayed some post-2021 metadata:
- three post-2021 rows of `action_corrections.csv` (the spin-off values for BDX 2022-04-01, and DD and DD_20170831
  2025-11-03);
- the last month labels of `top200.csv`;
- the last row date of `components.csv`;
- `gaps.json`'s PSKY entry.
