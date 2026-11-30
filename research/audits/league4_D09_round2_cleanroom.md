# League 4, round 2: clean-room audit of D09 (2026-11-29)

Paper trading only. The rule: D09 (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`), which is
D05's rule with a ten-session hold and two picks a session. Scored sessions: 2020-01-02 to 2021-12-31 (505), with
history from 2016-01-04, starting flat.

## Verdict

**Reproduced exactly. No mismatch, and no lab bug in this computation.** Every compared field matches to
floating-point precision: at most 1.1e-14 on the summary fields, and at most 4.6e-11 on a daily value, which is the
rounding of the lab's 10-digit CSV. Every tolerance is met with room to spare. With nothing to explain, I did not
open `qlab/` at any point.

The replication does not make the rule good. D09 misses the prediction its own card wrote (t ≥ 3.0; measured
t = 1.23), and most of its +34% a year is market exposure (see "Things the lead should know", item 5).

## How it was done (clean room)

- **Read for the implementation:**
  - the D09 and D05 cards;
  - `RECONCILIATION.md`. I printed the whole file in one pass, so I saw all of it. I used only items G1 to G6 and
    the D01/D05 items 1 to 3, 5 and 8;
  - `research/CONVENTIONS-STOCKS.md` 1.4, sections 1 to 6;
  - `research/CONVENTIONS.md`, for the T-bill, annualising and the Newey-West statistic;
  - `research/CONVENTIONS-INTRADAY.md` section 2, for the fund `night` that stocks section 2 points to;
  - the files in `data/` and `research/audits/league4-inputs/`.
- **Not opened:** `qlab/` (never); `ENGINE-NOTES.md` and `APPROVED.md` (never); `research/reports/` (only after my
  numbers were saved).
- **When the numbers were saved:** 2026-11-29 21:03 PST, in `league4_D09_round2_cleanroom.json`, sha256
  `501156401864030b35bde7d22bff2c7922461b6b82c3ad25cc162c62ed08ddc2`. That file has not been rewritten since. The
  comparison below was made afterwards with `--compare`, which only reads.
- **Code:** plain pandas and numpy; `qlab` is not imported.
- **Lockbox:** every series is cut at 2021-12-31 straight after loading, including the `components.csv` rows, the
  top-200 table and the spread table. Key-name suffixes with later dates (for example `FB_20220608`) are used only as
  names.
- **Reproducible:** a rebuild from the raw files with an empty cache gives an identical baseline, daily series,
  sensitivities and hand checks.

## Comparison with `research/reports/league-4/round2.json` (row D09)

| Field | Clean room | Lab | Difference | Tolerance | Within |
|---|---|---|---|---|---|
| mean_excess_annual | 0.340650174968241 | 0.340650174968238 | 2.9e-15 | 10% rel. or 0.10 pt | yes |
| gross_mean_excess_annual | 0.356342399163446 | 0.356342399163446 | 5.0e-16 | 10% rel. or 0.10 pt | yes |
| cost_annual | 0.015701665224998 | 0.015701665224998 | 0 | 10% rel. or 0.10 pt | yes |
| trades | 951 | 951 | 0 | 2% | yes |
| t_hac (5 lags) | 1.225021069371594 | 1.225021069371583 | 1.1e-14 | 0.15 | yes |
| sharpe | 0.861227371618019 | 0.861227371618012 | 7.3e-15 | (reported) | - |
| vol_annual | 0.395540348802719 | 0.395540348802719 | 0 | | - |
| exposure | 0.985148514851485 | 0.985148514851485 | 0 | | - |
| mean at double cost | 0.324957950773033 | 0.324957950773029 | 4e-15 | | - |
| by year (compounded) | 2020 +38.561%, 2021 +22.098% | the same | 0 | | - |
| max drawdown | 44.927% | 44.927% | 0 | | - |
| SPY beta, alpha a year, alpha t (my recomputation) | 1.2906, +3.03%, 0.203 | 1.2906, +3.03%, 0.203 | 0 | | - |
| history runs dropped at the start | 20 | 20 (`dropped_at_start`) | 0 | | - |

Other numbers:
- Sessions: 505.
- Sessions with a position: 99.8% (all but 2020-01-02).
- Renewals: 51.

**Daily series** (column D09 of `round2_daily.csv`, 505 sessions, the same dates):
- correlation 1.000000000000000;
- largest absolute differences: 4.6e-11 (2020-03-12), 4.6e-11 (2020-03-24), 2.6e-11 (2020-03-09), 1.4e-11
  (2020-03-16) and 1.2e-11 (2020-03-18);
- mean difference -4e-13.

These are the CSV's ten significant digits on the days with the largest returns.

## The first three trades, by hand

A separate code path recomputed these trades and the first two held days directly from the raw CSVs, without the
panel arrays. It agrees with the pipeline to the last printed digit. The ranking shown is the five lowest ed values
among that session's eligible keys (200 on both days).

| | BIIB, bought 2020-01-02 | CMI, bought 2020-01-03 | HUM, bought 2020-01-03 |
|---|---|---|---|
| Sector fund for January 2020 (correlation; runner-up) | XLI 0.317 (XLV 0.300) | XLI 0.782 (XLF 0.761) | XLV 0.477 (XLI 0.335) |
| Beta (120 sessions, 2019-07-12 to 2019-12-31) | 0.9222 | 1.2672 | 0.9886 |
| Stock: four sessions open to close, then today's open to 15:30 | 12-26 to 12-31, then 299.06 to 293.24: Rd -4.627% | 12-27 to 01-02, then 177.18 to 176.16: Rd -2.585% | 12-27 to 01-02, then 366.80 to 364.57: Rd -2.869% |
| Fund, same span (raw open, last trade by 15:30) | XLI 82.05 to 82.515: Rd_f -0.215% | XLI 82.06 to 82.73: Rd_f +1.191% | XLV 100.95 to 101.37: Rd_f +0.007% |
| ed = Rd - beta x Rd_f | -4.4284% (lowest of 200) | -4.0941% (2nd lowest; BIIB is 1st but held) | -2.8754% (4th; BIIB and VLO are held) |
| Bought, sold (closing auction) | 294.24, sold 2020-01-16 at 286.14 | 176.81, sold 2020-01-17 at 173.80 | 364.86, sold 2020-01-17 at 366.55 |
| Total return; cost each side; net | -2.7529%; 4.04 bp; -2.8337% | -1.7024%; 5.07 bp; -1.8037% | +0.4632%; 5.99 bp; +0.3434% |

- **The other pick on 2020-01-02** was AZO, at the second-lowest ed. It was held from 2019-12-17 with its exit that
  day, so it was renewed. It is one of the 20 history runs left out of the scored book.
- **2020-01-03, by hand:** BIIB only. Night: 0.05 x (night - 4.15e-5 cash) = -5.917e-4. Cost of BIIB's purchase:
  2.02e-5. The 13 bars: +1.47e-5. Net: -5.97275e-4. The pipeline and the lab both give -0.0005972754989.
- **2020-01-06, by hand:** BIIB, CMI and HUM. Net -6.2206e-5. The pipeline gives the same.

## Interpretation choices (each one a reading of the written rules)

1. **Fund prices on one scale.**
   - **The two sources:** Yahoo's open and close are split-adjusted to today; the minute bars are raw.
   - **How the scale was found:** from the 2017-2021 data, not from the brief. The raw first minute divided by
     Yahoo's open is 2.000 for XLB, XLE, XLK, XLU and XLY, and 1.000 for XLF, XLI, XLP and XLV. XLF is also 1.231
     before 2016-09-19, Yahoo's split for the XLRE distribution.
   - **The formula:** x_f = P_f / (O_f x scale) - 1. The ratios C_f/O_f and the fund night use Yahoo's prices
     alone, so they need no scale.
   - **The brief is wrong here:** it says "these funds split 2-for-1". That holds for only five of the nine (see the
     list below).
2. **The fund's open** is the official open from the daily file, not the first minute's trade. Variant using the first
   minute's trade: 32.36% a year, t 1.16, 951 trades, daily correlation 0.9994.
3. **P(d,k)** is the last 15-minute close in bars that end at or before 15:30 (12:30 on early closes). This is the
   same as the 30-minute bar-11 (bar-5) definition. **P_f** is the last one-minute close from 09:30 to 15:29 (to
   12:29).
4. **The fund night** is O / (previous C - dividend) - 1 on Yahoo's scale (intraday conventions 1.4). It is used only
   for the betas and the sector map.
5. **Corporate actions** follow section 1a as written.
   - **Splits:** snapped to p/q (p and q up to 50) only within max(0.1%, rounding noise).
   - **Rounding unit:** 0.005 at or above $1 and 0.00005 below, as seen in the files.
   - **Spin-off test:** one-sided, above 0.5%.
   - **Corrections** (section 1b) then replace the split and spin values.
   - **Events found:** 38 splits, 3 spin-offs and 6,205 dividends. I checked every split and spin-off by hand and
     none is spurious; the dividends were not checked one by one. Every held
     night beyond ±15% in 2020-2021 is a real event (March 2020, 2020-11-09, ALXN's takeover, OXY's ex-dividend
     crash). The five split or spin nights held (AAPL, PFE, MRK, NVDA, MCHP) are handled.
6. **Universe and spells.**
   - **Spells** come from `components.csv`, cut at 2021-12-31. A key `T_YYYYMMDD` is the spell whose first change
     date without T is YYYYMMDD + 1 day; all 58 such keys matched.
   - **Keys without a suffix, or with a suffix after 2021,** are the spell still running at the last row of 2021.
   - **U** = in the month's list AND inside the spell.
   - **The keys in `gaps.json`** are never listed in their gap months.
7. **Sector map and beta.**
   - **Window:** the 120 sessions before the month's first session, using the sessions where both total returns
     exist, with at least 80 of them.
   - **Sector:** the highest correlation, with ties going to the order XLB to XLY.
   - **Beta:** the OLS slope, with an intercept, on that fund over the same sessions.
   - **Effect:** April 2016 has no sectors (60 sessions), so the first picks are on 2016-05-02.
8. **The scored book starts flat.**
   - **The state:** the rule runs from 2016-05-02, so its holdings, exit sessions and the keys it blocks come from
     the history.
   - **What is dropped:** the scored weights leave out every run bought before 2020-01-02 that was still held, until
     it ends, renewals included. That is 20 runs, for example AZO's.
   - **Variant:** a fresh book at 2020-01-02 that ignores the history: 33.79% a year, 956 runs, t 1.21.
9. **Returns** follow sections 4 and 6.
   - **The night of d:** it holds N[d-1] and earns night minus rf[d-1] x calendar days / 360. The ^IRX close is
     forward-filled, divided by 100 and floored at 0. The cost of the trades at the close of d-1 is taken off here.
   - **The session:** 13 (or 7) thirty-minute bars at constant weights. The fills are the official open, then the
     first trade of each later bar (with the fallbacks of section 2), then the official close.
   - **The day's return:** the product of the segments.
   - **Variant:** holding the book through the whole session (night x day): 33.20% a year, t 1.19.
10. **Costs.**
    - **Rate per side:** max(0.15 bp, `rest`) + 0.35 bp, with `rest` from the key's year, or the nearest sampled year
      (the earlier one on a tie), in the round-2 spread file.
    - **Without an entry:** half a cent over that day's open, which applies to 20 trades.
    - **Same table as the lab:** the lab's `round2_runs/half_spread_bps_stocks.snapshot.json` is byte-identical to
      my input file (sha256 `4030f924…`).
    - **The 2016-2021 cut:** MCO, STX and TER (4 trades) have samples only after 2021, so they pay the half-cent rule.
      This is the lockbox-safe reading, and the lab used it too.
11. **Trades** are runs of non-zero weight with at least one scored segment: 951. AMD and AMZN were bought at the
    2021-12-31 close (953 runs in all). They have no scored segment, and their cost would fall in 2022's first night,
    so neither run counts or charges them.
12. **Statistics:**
    - Newey-West with floor(4 x (505/100)^(2/9)) = 5 lags and Bartlett weights.
    - Sharpe uses the n-1 standard deviation (with n instead: 0.8621).
    - Means are multiplied by 252.

## Mismatches and their causes

None. No field is outside its tolerance, and no daily value differs by more than the CSV's rounding.

## Things the lead should know (not replication mismatches)

1. **The brief's split claim is wrong for four of the nine funds.**
   - **What the data say:** in 2016-2021, XLF, XLI, XLP and XLV are already on the raw scale (ratio 1.000), and only
     XLB, XLE, XLK, XLU and XLY show a later 2-for-1.
   - **What the literal reading would give:** doubling all nine funds gives 22.15% a year, t 0.80, 912 trades and a
     daily correlation of 0.94. That fails every tolerance.
   - **The lab's engine handles this correctly:** the exact match shows it.
   - **Only a mistaken reading shows a gain:** using Yahoo's scale with no conversion at all gives 280 trades and
     40.4% a year.
2. **A doubtful XLB opening print on 2020-03-16** (the circuit-breaker morning).
   - **The print:** Yahoo's open is 18.845 (37.69 raw), which equals the first minute's low. The first trade was
     40.21, 6.3% higher.
   - **What it feeds:** the fund formation of XLB-sector stocks from 2020-03-16 to 03-20. That day's x_f is +11.5%
     instead of +4.5%, and its a_f is +9.8% instead of +2.9%.
   - **Effect of swapping this one value:** 34.58% a year, t 1.24, 951 trades.
   - **Not decisive.** It is a question about the data, and both runs share the data.
   - **Smaller gaps of the same kind:** XLV 2016-11-09 (4.2%) and XLF 2020-03-09 (1.2%).
3. **Compounding the bars adds about 0.87 points a year.**
   - **The comparison:** 34.07% against 33.20% for a book held through the session.
   - **The cause:** 13 constant-weight bar segments, priced at first trades, are compounded one after another.
   - **The status:** this is what sections 4 and 6 say, and it applies to the twins as well. But it makes the
     absolute level slightly higher than a book that holds its shares would earn.
4. **Costs are four times the card's estimate:** 1.57% a year against "about 0.4%".
   - **Why:** the names it picks cost a mean 3.34 bp a side (AZO 10 to 11 bp, DXCM about 10 bp), not the 0.85 bp of
     a $100 stock.
   - **No verdict depends on it:** 35.63% before costs, 32.50% at double cost.
5. **D09 does not meet its own prediction.**
   - **The prediction:** the card asks for a positive net mean with t ≥ 3.0 (`t_hurdle: 3.0`) and a twin p ≤ 0.05.
   - **What it shows:**
     - t is 1.23.
     - Alpha against SPY is +3.0% a year, with t 0.20 and a beta of 1.29.
     - SPY's excess return in 2020-2021 was +24.1% a year, so beta x SPY alone accounts for about +31% of the +34%.
   - **What the report does:**
     - `round2.md` marks D09 "passes" and lists it under `held_up`, on positive returns after costs and at double
       cost, a twin p of 0.032 and an ok look-ahead.
     - The field-wide SPA p is 0.075.
   - **For the lead to settle:** whether the card's t hurdle applies in round 2 or only in the held-back final.
6. **The sector map is coarse.** In January 2020 BIIB maps to XLI by 0.317 against XLV's 0.300. The card already
   lists this risk under "why it may fail".

## Files

- `research/audits/league4_D09_round2_cleanroom.py`: the clean-room build (`--compare` runs the comparison and the
  two diagnostics afterwards).
- `research/audits/league4_D09_round2_cleanroom.json`: my numbers as saved before the comparison. It holds the
  baseline, the sensitivities, the first ten trades, the hand checks and the daily net, gross and cost series.
- `research/audits/league4_D09_round2_cleanroom.md`: this note.
