# Clean-room audit: league 4, D08 (predicted dividend run-up), round 2

Written 2026-11-29 by the independent auditor. Paper trading only. Scored sessions 2020-01-02 to 2021-12-31 (505), every
session from 2016-01-04 used as history, starting flat. Files: `league4_D08_round2_cleanroom.py` (the rebuild; `--compare`
reads the lab's files), `league4_D08_round2_cleanroom.json` (my numbers, trade list and daily series, saved before any lab
output was opened: sha256 `e03716083ea595eaafd1c45c228e06a9cabaa6e5f0b046f6a34de84704636cef`, unchanged since).

## Verdict

**No mismatch.** All six requested numbers and the daily series reproduce the lab's D08 row to floating-point precision.
The rebuild used only the drafts, the conventions page and the raw files. I found no bug in the lab's D08 computation.

**One open issue is in the verdict, not the numbers (an ambiguity in the written rules).** D08's t is 1.67, below its
own hurdle of 2.0. The lab still labels D08 "passes" in round 2. See finding F1. Settling this is the lead's or the
owner's call, and it should be settled before the held-back final is opened for D08.

## Comparison with `research/reports/league-4/round2.json` (row D08) and `round2_daily.csv` (column D08)

| Quantity | Clean room | Lab | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions | 505 | 505 | 0 | | same |
| Trades | 903 | 903 | 0 | 2% | pass |
| Mean net excess a year | 25.419996% | 25.419996% | 7e-16 | 10% rel. or 0.10 pt | pass |
| Mean gross excess a year | 26.438591% | 26.438591% | -8e-15 | (same) | pass |
| Cost a year | 1.018173% | 1.018173% | 2e-18 | | same |
| Volatility a year | 21.938% | 21.938% | 3e-16 | | same |
| Sharpe | 1.158707 | 1.158707 | 2e-15 | | same |
| Newey-West t (5 lags) | 1.667685 | 1.667685 | 3e-15 | 0.15 | pass |
| Daily net series | 505 days | 505 days | correlation 1.0; largest gap 4.9e-12 (2020-05-14) | | same |

The largest daily differences (4.9e-12 at most) are the CSV's 10-significant-digit rounding.

Other reported fields also match: by-year compounded returns (+16.90% in 2020, +35.63% in 2021); max drawdown 31.89%;
exposure 77.43%; win rate 58.14%; average win +5.026% and average loss -4.294%; expectancy +1.1245% a trade; 8.660 nights
and 120.88 segments held; 193 distinct keys; top-5 share of P&L 0.23792 (additive segment P&L); mean at double cost
24.401%; 10 positions dropped at the start. Beta to SPY is 0.77881 against the lab's 0.77880, and alpha 6.693% a year
(t 1.035) against 6.690% (t 1.034). The small gap comes from my SPY source, Yahoo's daily file; the lab uses its fund
panel. The twin's p (0.036) was not rebuilt because it was not asked for.

## My rebuilt baseline (saved before the comparison)

- Sessions 505 (253 in 2020, 252 in 2021). Trades 903 entered at closes from 2020-01-02 to 2021-12-30:
  - 763 sold because the next session was flagged, 126 by the ten-session cap, 14 still open on 2021-12-31;
  - one of these, RTN_20200405, was ended by the stopped-trading rule.
- Mean net excess 25.420% a year; gross 26.439%; cost 1.018%; volatility 21.94%; Sharpe 1.159; Newey-West t 1.668
  (gross t 1.735).
- Sessions with a position: 504 of 505 (99.8%; only 2020-01-02 is flat). Average 15.5 positions; 77.4% of nights held.
- Sessions held per trade: 8 (374 trades), 9 (245), 10 (235), fewer than 8 (49). The most common case is an actual
  ex-date one session before the predicted one.
- 85.6% of the trades that closed were sold at the last close before an actual ex-dividend date (83.4% of 2020's
  entries, 87.8% of 2021's). That is above the tombstone's two-thirds.
- In round 2 the 20 places bound on 66 sessions; 170 of 1,073 candidates were left out by the yield ranking.
- Variants (reported, not deciding):
  - one day segment instead of 13 compounded 30-minute bars: 25.18%, t 1.646;
  - costs doubled: 24.40%, t 1.601;
  - rule restarted with 20 free places on 2020-01-02: identical, because no early-January session had more candidates
    than places.

## Hand check of the first three trades (from the raw files, by separate code)

| | EOG | PNC | GD |
|---|---|---|---|
| Four latest dividends at entry (section 1a amounts) | 2019-01-16 0.2206, 04-15 0.2177, 07-16 0.2959, 10-16 0.2851 | 01-16 0.9524, 04-15 0.9457, 07-18 1.1508, 10-16 1.1446 | 01-17 0.9328, 04-11 1.0218, 07-03 1.0143, 10-10 1.0280 |
| D4, then 242 sessions on = entry | 2019-01-16, entry 2020-01-02 | 2019-01-16, entry 2020-01-02 | 2019-01-17, entry 2020-01-03 |
| Predicted ex-date D4 + 252; p - D1 | 2020-01-16; 63 | 2020-01-16; 63 | 2020-01-17; 68 |
| In the month's top 200; flag on d+1 | yes; 0 | yes; 0 | yes; 0 |
| P at 15:30; Y = 4 x D1 / P | 83.96; 1.358% | 160.03; 2.861% | 179.83; 2.287% |
| Places on the entry day | 2 candidates, 11 free (10 carried, JPM sold that close) | same | 3 candidates, 10 free |
| Actual next event; exit | dividend 2020-01-16; sold at the 2020-01-15 close, 9 sessions | same | dividend 2020-01-16 (one session early); 2020-01-15, 8 sessions |
| Close in, close out, gross | 84.14, 86.74, +3.090% | 160.37, 154.08, -3.922% | 180.18, 181.61, +0.794% |
| Cost a side (max(0.15, rest) + 0.35 bp) | 6.4795 bp | 3.0323 bp | 2.5779 bp |

All three agree with the engine-style trade table in the JSON.

The first day with positions, 2020-01-03, worked by hand:
- Night segment 0.05 x (0.017233 - rf) + 0.05 x (-0.012222 - rf) = 0.00024642, where rf for the night is 4.15e-5.
- Less the entry costs charged on that night, 0.00004756.
- Times the product of the 13 thirty-minute bar segments, 0.99978539.
- Result: -1.5794682e-05, the lab's value to the digit. Adding each position's own close-to-close return instead would
  give -2.674e-05; the gap is the conventions' constant-weight compounding of segments.

The first round-2 session where places bound, 2020-01-27, was also checked by hand: 2 free places and 4 candidates.
XOM (yield 5.366%) and COF (1.556%) were bought; DHI (1.154%) and AAPL (1.000%) were left out. The yields recomputed from
the raw files agree.

## Interpretation choices (all made before any lab output was read)

1. **Universe.** A key is in the universe on d when it is in d's month list and its spell covers d.
   - A spell runs from its first change row up to the first row without the ticker. The last member day is that row's
     date minus one calendar day, and the key suffix names it.
   - `components.csv` was cut at 2021-12-31. A suffix after 2021-12-31 therefore means the spell still running at the
     cut.
   - All 370 keys ranked from 2016-04 to 2021-12 match exactly one spell, and every month row's first session lies
     inside its spell.
   - The panel holds those 370 keys.
2. **Corporate actions**, as section 1a with the 1.2 clarification:
   - a split ratio is snapped to the nearest p/q only within the rounding noise (0.01/c_split on both days) or 0.1%;
   - spin-offs are found from c_all;
   - the section 1b overrides were applied to 11 key-dates up to 2021. The EQT row's key is not in the panel.
   - Odd ratios that Alpaca books for spin-offs or mergers not in the corrections table (for example APD, CAG, DHR,
     FTV, HON, HPE, MET, VFC) stay splits. They raise the flag either way.
3. **`known["exdate"]`** is 1 on a derived event day, 0 on any other day with a daily bar, and NaN on a session without
   one. This only touches RTN after 2020-04-02, and reading it as 0 gives the same result.
4. **P(d,k)** is the last close of the 15-minute bars starting 09:30 to 15:15 (09:30 to 12:15 on the 12 early-close
   days). The 15-minute files carry after-hours bars on early-close days (KO on 2020-11-27 runs to 15:45). Those bars
   are outside the session and were excluded, both here and in the bar fills.
5. **The rule** follows the draft as written:
   - D1 to D4 come from the panel's own dividends from 2016-01-04, whatever U is;
   - entry when d - D4 = 242 with D1 to D4 taken as of d, and 50 <= p - D1 <= 75;
   - a candidate needs U = 1, a finite P, the flag on d+1 exactly 0, and not held or sold at this close;
   - exits come first: the flag on d+1 equal to 1, or the tenth session after purchase;
   - places = 20 less the keys still held; ties are ranked by Y, then key name;
   - Y uses the splits after D1;
   - nothing is bought or sold on 2021-12-31.
6. **Starting flat.** The rule runs on the whole panel. The 10 positions bought in the history and open on 2020-01-02
   are dropped from the scored weights but keep their places in the rule. The other reading, a rule restarted with free
   places, gives identical numbers.
7. **Costs.** Both trades happen in the closing auction. Each is charged on the next night's segment, as section 6 says.
   - The rate is the `rest` half-spread of the trade's year from `half_spread_bps_stocks_round2.json`. If that year is
     missing, the nearest sampled year is used (the earlier on a tie).
   - With no value at all, the half-spread is half a cent over that day's official open. This applies to FE, MXIM_20210829,
     FTV and IFF: 4 trades, 8 sides.
   - The rate is then max(0.15 bp, half-spread) + 0.35 bp. The round-2 table agrees with
     `data/reference/sp500/half_spread_bps_stocks.json` for every value up to 2021.
8. **Returns.**
   - Nights use section 2's total return and pay rf on held nights. rf is the IRX close / 100, forward-filled and floored
     at 0, accrued as rf of the previous session x calendar days / 360.
   - Days are 13 (or 7) thirty-minute bar segments with section 4's fills, compounded with the night (section 6).
   - Positions are 1/20 each.
9. **Stopped trading.** RTN_20200405 (bought 2020-03-25) has no bars after 2020-04-02, when it was merged into RTX.
   - Its last close, 116.96, is at least half the close 20 sessions earlier (184.52), so it is not a failure.
   - It ends at the 2020-04-02 close, pays its exit cost there, and is cash afterwards.
   - The rule keeps its place until the cap on 2020-04-08.
10. **Statistics.**
    - Mean x 252.
    - Sample standard deviation (n - 1) x sqrt(252).
    - Newey-West with floor(4 (505/100)^(2/9)) = 5 lags, Bartlett weights and autocovariances over n.
    - Trades counted are those entered in round 2.

## Findings

- **F1. The t hurdle: an ambiguity in the written rules, with a gap in the report.**
  - D08's own Prediction reads "In round 2 (2020-2021), net of costs, the rule's mean daily excess return is positive
    with t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05)". Its front matter has `t_hurdle: 2.0`, and the league
    README's table gives "t 2.0".
  - The measured t is 1.67, and 1.73 before costs, so costs are not the reason it falls short.
  - The lab's general gate G2 (`qlab/research/gates.py`) does test `t_hac >= t_hurdle`.
  - League 4 judges a round with `qlab/research/league4.py: failed_conditions()` instead, which checks only the
    look-ahead test, money after costs and twin p ≤ 0.05. This follows the owner-approved round-2 list in `APPROVED.md`
    (look-ahead, money after costs, twins p ≤ 0.05, at least 300 trades), which D08's own tombstone repeats.
  - `round2.md` prints no t column and labels D08 "passes".
  - So D08 holds up under the approved list but not under its own written prediction. The final's conditions in
    `APPROVED.md` leave t out as well.
  - Context only: D06 (t 1.21) and D09 (t 1.23) are in the same position.
- **F2. Context, not deciding: most of the return is market exposure.** Beta to SPY is 0.78 and the alpha is 6.7% a
  year with t 1.03. The twin p of 0.036 is the only evidence that the stocks chosen beat random ones.
- **F3. A data issue both builds share.** Three 2020-2021 dividends look like Alpaca artefacts: LMT 2021-03-09 at 5.0048,
  DVN 2020-08-13 at 0.2603, and STX 2021-05-11 at 1.3339.
  - Each is a clean, lasting step of 1.5% to 2.1% in c_div/c. Each sits between two regular quarterly dates (7, 20 and
    34 sessions from the nearest regular one), and none matches an ex-date I know of (my knowledge, UNVERIFIED against
    a dividend calendar).
  - Section 1b corrects splits and spin-offs only, never dividends, so both builds count them.
  - Removing all three gives 906 trades, a mean of 25.22% and t 1.653. The verdict does not change.
- **F4. A cosmetic labelling issue.** `round2.json`'s `avg_minutes_held` for D08 (120.88) is the segment count, put
  there for the shared markdown table (`league4.py`, `_row`). It is not minutes.
- **F5. The draft's estimate against the outcome (not a bug).** Costs came to 1.02% a year, not the draft's estimate of
  about 0.4%. The measured cost a side averages 2.28 bp (median 1.92 bp, the 0.35 bp included), against the draft's
  assumed 0.85 bp. Trades (903) fell inside the draft's estimate of 800 to 1,000.
- **F6. A documented convention.** Compounding constant weights over the night and 13 thirty-minute bars adds 0.24 points
  a year compared with a single day segment (25.42% against 25.18%; t 1.668 against 1.646). Section 4 declares the
  simplification ("the drift of a holding's true weight is ignored").

## Process record

- **Read before my numbers were saved:**
  - the D08 and D03 drafts;
  - `RECONCILIATION.md`. I read the whole file. Its D08 counts (903 trades bought in round 2, 10 carried, 14 open at
    the end) were seen before the build; my first run matched them, and nothing was tuned to them;
  - `CONVENTIONS-STOCKS.md` 1.4 and `CONVENTIONS.md`;
  - the input and data files.
- **Not opened before saving:** `qlab/`, `research/reports/`, `ENGINE-NOTES.md`, `SIGNAL-COUNTS.md`.
- **Opened after saving:** `qlab/stocks/metrics.py`, `StockResult` in `qlab/stocks/engine.py`,
  `start_flat` / `run_scored` / `failed_conditions` / `_row` in `qlab/research/league4.py`, a search for `t_hurdle` in
  `qlab/`, `round2.json`, `round2.md`, `round2_daily.csv`, `APPROVED.md` and the league README.
- **Lockbox.** Every loader cuts at 2021-12-31 right after reading. One slip happened: an early `cat` of
  `action_corrections.csv` printed its three post-2021 reference rows (BDX 2022, DD and DD_20170831 2025). These are
  corporate-action metadata, not prices or returns, and nothing after 2021 was computed.
- **Reproduce:**
  - `.venv/bin/python research/audits/league4_D08_round2_cleanroom.py` (about 25 s) rewrites the JSON; a fresh
    run reproduces the saved file byte for byte (same sha256);
  - `... --compare` prints the table above.
  - The `compare()` function was added to the .py after the save; the rebuild code is unchanged.
