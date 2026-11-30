# League 4, round 2: clean-room audit of D09 (2026-11-29; repeated under conventions 1.5 and 1.6)

Paper trading only. The rule: D09 (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`), which is
D05's rule with a ten-session hold and two picks a session. Scored sessions: 2020-01-02 to 2021-12-31 (505), with
history from 2016-01-04, starting flat. The audit was first run under conventions 1.4, then repeated under 1.5 and
under 1.6 at the coordinator's request. The earlier parts are kept below as written.

## Under conventions 1.6 (current)

### Verdict

**Reproduced exactly a third time. No mismatch, and no lab bug in this computation.** Under 1.6 every compared field
matches the re-run (`round2.json`, run 2026-11-30T06:33:55Z, code fb80719) to floating-point precision: at most
9.1e-15 on the summary fields, and at most 4.6e-11 on a daily value (the CSV's ten digits). The three 1.6 changes,
built from the page alone, move the same 36 scored days by the same amounts as the lab's engine (to 6.9e-12).
`qlab/` was never opened.

The judgement is unchanged:
- **D09 still misses its own prediction:** t is 1.22, against its hurdle of 3.0.
- **It is mostly market exposure:** alpha against SPY is +2.85% a year, with t 0.19 and a beta of 1.29 (my
  recomputation equals the lab's).
- **What the report concludes:** `round2.md` still marks it "passes" (twin p 0.034). The field-wide SPA p is 0.072,
  and no champion is named.

### What was done for 1.6

- **Read:** the "Changes from version 1.5 to 1.6" list at the end of `research/CONVENTIONS-STOCKS.md` (and the corrected
  1.5 item 3). I built the three changes from that page only; `qlab/` is still unopened.
- **Saved first:** my 1.6 numbers were saved at 2026-11-29 22:22:39 PST, sha256
  `339cbf667d15452e9debd9ee3a7d57a8f2af5b2c600ee13a72f3b375c76e6b13`. At that time the 1.6 re-run's `round2.json` and
  `round2_daily.csv` did not exist yet; `round2_runs/` held only the spread snapshot.
- **The engine change is neutral:** the updated code, run under 1.4 and under 1.5, gives exactly the saved earlier
  numbers and daily series (`recheck_earlier_versions_with_updated_code`).
- **The JSON keeps all three:**
  - `under_1.6`;
  - `under_1.5` (verbatim, plus when it was saved);
  - `under_1.4` (verbatim);
  - `changes_1.5_to_1.6` and `changes_1.4_to_1.5`.

### Comparison with the 1.6 re-run `research/reports/league-4/round2.json` (row D09) and `round2_daily.csv`

| Field | Clean room (1.6) | Lab (1.6) | Difference | Tolerance | Within | Under 1.5 | Under 1.4 |
|---|---|---|---|---|---|---|---|
| mean_excess_annual | 0.338882644941784 | 0.338882644941781 | 2.7e-15 | 10% rel. or 0.10 pt | yes | 0.340824471 | 0.340650175 |
| gross_mean_excess_annual | 0.354652597775052 | 0.354652597775050 | 1.6e-15 | 10% rel. or 0.10 pt | yes | 0.356522098 | 0.356342399 |
| cost_annual | 0.015779172939850 | 0.015779172939850 | 0 | 10% rel. or 0.10 pt | yes | 0.015707092 | 0.015701665 |
| trades | 953 | 953 | 0 | 2% | yes | 951 | 951 |
| t_hac (5 lags) | 1.217304188810750 | 1.217304188810741 | 9.1e-15 | 0.15 | yes | 1.226377088 | 1.225021069 |
| sharpe | 0.857216241664980 | 0.857216241664974 | 6.6e-15 | (reported) | - | 0.861801290 | 0.861227372 |
| vol_annual | 0.395329239543535 | 0.395329239543535 | 5.6e-17 | | - | 0.395479184 | 0.395540349 |
| exposure | 0.985148514851485 | 0.985148514851485 | 0 | | - | the same | the same |
| mean at double cost | 0.323112692108514 | 0.323112692108510 | 4e-15 | | - | 0.325126845 | 0.324957951 |
| by year (compounded) | 2020 +38.639%, 2021 +21.619% | the same | 0 | | - | +38.639%, +22.079% | +38.561%, +22.098% |
| max drawdown | 44.8966% | 44.8966% | 0 | | - | 44.8966% | 44.927% |
| SPY beta, alpha a year, alpha t (mine recomputed) | 1.2906, +2.85%, 0.191 | 1.2906, +2.85%, 0.191 | 0 | | - | 1.2909, +3.04%, 0.204 | 1.2906, +3.03%, 0.203 |
| history runs dropped at the start | 20 | 20 | 0 | | - | 20 | 20 |

**Daily series** (505 sessions, the same dates):
- correlation 1.000000000000000;
- largest absolute differences: 4.6e-11 (2020-03-12 and 2020-03-24);
- no day differs by more than 1e-9.

**One reading the comparison settles:** on 2021-10-25 the eight carried positions earn 0 minus a night of cash
interest. If the lab had booked their excess as 0 instead, that day would differ by 1.7e-6. It does not.

**The lab's own 1.5-to-1.6 change** (its `round2-withdrawn-1.5/round2_daily.csv` against the new one) falls on the same
36 days as mine, with the same values to 6.9e-12.

**After-comparison diagnostics under 1.6:**
- Reading the brief literally (all nine funds 2-for-1): 23.26% a year, t 0.84, 917 trades.
- XLB's 2020-03-16 open replaced by its first trade: 34.41% a year, t 1.23.

### What 1.6 changes for D09 (my run)

**Change 1: an outage day counts as no daily bar.**
- **The test:** the bars stop early (as in 1.5), and the daily volume is below 40% of its median over the 20 sessions
  before (zero-volume rows not counted).
- **What it finds up to 2021:** 169 key-days.
  - **2021-10-25:** 168 key-days. 119 are in the universe: 118 whose bars end in the morning, and AXP, which has no
    bars at all that day. 49 are outside it.
  - **2018-03-26:** K_20251210, outside the universe (ratio 0.059).
- **The volume ratios:** 0.03 to 0.35 among the 119 universe keys.
- **Not outages:** VRTX on 2019-10-21 (ratio 1.20) and RCL on 2020-03-13 (2.96). Only their bars are cleared, as
  in 1.5.

**What that does to D09:**
- **2021-10-25 itself:**
  - **The held outage keys:** eight of them (ALB, BA, CCL, HPQ, LUV, OXY, RCL, T) are carried that day with return 0.
  - **Their move:** from the 10-22 close to the 10-26 open, counted in the 10-26 night. By hand: ALB +3.43%,
    OXY +4.60%, RCL +1.94%, CCL -0.54%, and so on.
  - **No forced sale:** none of the eight was due to be sold on 10-25. The picks that day (AMZN, MAR) are the same as
    under 1.5.
- **2021-10-26 to 10-29:**
  - **Why the universe shrinks:** the 119 outage keys lack the 10-25 open-to-close that the five-session formation
    needs. Under 1.5 the formation used the outage bar's open-to-close, whose close the page calls "likely a morning
    price".
  - **The result:** only 81 keys are eligible on each of those four days, and the picks change on all four.
  - **For example:** ALB can no longer be renewed on 10-26, so it is sold.
- **From there the book differs:**
  - 23 decisions differ, from 2021-10-26 to 2021-12-13.
  - 36 scored days change.
  - Renewals go from 51 to 49, and trades from 951 to 953.
  - For the outage keys, the November and December 2021 betas lose two sessions (10-25 and 10-26): 118 of 120 remain.
- **Net effect:**
  - Mean: -0.194 points a year (34.082% to 33.888%).
  - t: 1.226 to 1.217.
  - Cost a year: 1.571% to 1.578%.

**Changes 2 and 3:**
- **Change 2 (the fill on a day with a daily bar but no traded bar is the official open):** this is what my code
  already did (reading choice 3 under 1.5).
- **Change 3 (a purchase at the close of a key's last real session is no trade):**
  - **What I built:** if a purchase falls at a close that is followed by five sessions without a daily bar, it is not
    made, and that run is void.
  - **For D09:** it never applies. No scored purchase falls at a last real session, and no holding meets five
    sessions without a bar.

### Hand checks under 1.6 (raw files, separate path)

- **Unchanged:** the first three trades and the first two held days (BIIB, CMI, HUM).
- **2021-10-25, by hand from the raw daily files** (volume over the median of the 20 sessions before, all 20 real):
  - AXP 0.106 (no bars at all), NCLH 0.034 (one bar, at 09:30);
  - the held keys: ALB 0.094, BA 0.090, CCL 0.049, HPQ 0.083, LUV 0.043, OXY 0.046, RCL 0.052 and T 0.087, each with
    a single bar, at 09:30;
  - the largest ratio among the 119 universe outage keys is 0.346.
- **The eight held outage keys' 10-26 nights,** computed by hand as the raw 10-26 open over the raw 10-22 close, equal
  the engine's to 1e-10. None has a dividend or split on 10-26.
- **The eight picks of 10-26 to 10-29** (ENPH and VIAC; FISV and FTNT; MTCH and WBA; SBUX and ALGN): their ed values,
  recomputed by hand from the raw files, equal the pipeline's to 1e-15.

### Reading choices added for 1.6

1. **Where the outage test applies.** "Bars stop early" covers key-days in years with a bar file for that key,
   including a key-day with no traded bar at all (AXP on 2021-10-25). That matches the coordinator's count of 119.
   Also counting key-years without a bar file would add 1,013 out-of-universe key-days. For D09 that changes nothing:
   the daily series and the decisions are identical.
2. **The median** is over the 20 sessions before d, using the key's real daily bars among them (zero-volume rows not
   counted). "Below 40%" is strict, and there is no test without any earlier real bar.
3. **Outage rows are dropped before the corporate actions are derived,** as the zero-volume rows are in 1.5.
4. **"Last real session"** is a session with a daily bar followed by five sessions without one (section 4's
   stopping rule). A renewal there is not a purchase.

### Mismatches and their causes (1.6)

None. No field is outside its tolerance, and no daily value differs by more than the CSV's rounding.

### Things the lead should know (1.6)

1. **1.6 is the first change that moves D09 by more than rounding,** and all of it comes from one day.
   - **The size:** -0.19 points a year (34.08% to 33.89%), with 953 trades and t 1.22.
   - **The cause:** the 2021-10-25 outage. It takes 119 of the 200 keys out of the five-session formation for five
     sessions (10-25 to 10-29), so on four extra days the picks come from 81 keys. The book then differs until
     mid-December.
   - **The status:** this follows from D05's eligibility rule (every input finite, nothing filled in) once the day has
     no daily bar. It is not a bug, and it is far inside the tolerances.
   - **What 1.5 did instead:** it let those keys back in on 10-26 with an open-to-close for 10-25 whose close the page
     itself calls "likely a morning price". So 1.6 is the cleaner of the two.
2. **The 1.4 and 1.5 points below still stand,** with the numbers moving by less than 0.2 points:
   - the t hurdle, and alpha against SPY;
   - the brief's fund-split claim;
   - XLB's opening print on 2020-03-16;
   - the bar compounding;
   - costs at four times the card's estimate;
   - the coarse sector map.
3. **1.5's corrected item 3 now reads right for D09:** under 1.5, D09 rose by 0.02 points. Under 1.6 it falls by 0.19,
   so both directions occur.

### Files (current)

- `research/audits/league4_D09_round2_cleanroom.py`: the build. With no flag it runs 1.6 and re-checks 1.4 and 1.5.
  - `--compare` compares the 1.6 block with the current `round2.json`.
  - `--compare-1.5` compares the 1.5 block with `round2-withdrawn-1.5/`.
  - `--compare-1.4` compares the 1.4 block with `round2-withdrawn/`.
- `research/audits/league4_D09_round2_cleanroom.json`: `under_1.6`, `under_1.5`, `under_1.4`, the re-checks and the
  version-to-version changes.
- `research/audits/league4_D09_round2_cleanroom.md`: this note.

## Under conventions 1.5 (kept as written)

### Verdict

**Reproduced exactly again. No mismatch, and no lab bug in this computation.** Under 1.5 every compared field
matches the re-run (`round2.json`, run 2026-11-30T05:56:51Z, code f701432) to floating-point precision: at most
8.7e-15 on the summary fields, and at most 4.6e-11 on a daily value (the CSV's ten digits). The two 1.5 rules, built
from the page alone, change exactly the same 12 scored days in the same way as the lab's engine. `qlab/` was never
opened.

The judgement is unchanged:
- **D09 still misses its own prediction:** t is 1.23, against its hurdle of 3.0.
- **It is mostly market exposure:** alpha against SPY is +3.0% a year, with t 0.20 and a beta of 1.29 (my
  recomputation equals the lab's).
- **What the report concludes:** `round2.md` still marks it "passes" (twin p 0.032). The field-wide SPA p is 0.073,
  and no champion is named.

### What was done for 1.5

- **Read:** the "Changes from version 1.4 to 1.5" list at the end of `research/CONVENTIONS-STOCKS.md`. The text of
  sections 1 to 6 is unchanged. I built the two new rules from that page only; `qlab/` is still unopened.
- **Saved first:** my 1.5 numbers were saved at 2026-11-29 21:48:30 PST, sha256
  `133189d4475f04b513ac2a5f8662ff951ab22ecde92075b656ab76446cbbaaf9`. At that time the re-run's `round2.json` and
  `round2_daily.csv` did not exist yet; the folder held only `round2-withdrawn/` and `round2_runs/`.
- **The engine change is neutral:** the updated code, run under 1.4, gives exactly the saved 1.4 numbers and daily
  series (`recheck_1.4_with_updated_code` in the JSON).
- **The JSON keeps both:** `under_1.5`, `under_1.4` (the first file's content, verbatim) and `changes_1.4_to_1.5`.

### Comparison with the re-run `research/reports/league-4/round2.json` (row D09) and `round2_daily.csv`

| Field | Clean room (1.5) | Lab (1.5) | Difference | Tolerance | Within | Under 1.4 (both) |
|---|---|---|---|---|---|---|
| mean_excess_annual | 0.340824471496344 | 0.340824471496342 | 2.4e-15 | 10% rel. or 0.10 pt | yes | 0.340650174968 |
| gross_mean_excess_annual | 0.356522097906719 | 0.356522097906720 | -1.1e-16 | 10% rel. or 0.10 pt | yes | 0.356342399163 |
| cost_annual | 0.015707091957672 | 0.015707091957672 | 0 | 10% rel. or 0.10 pt | yes | 0.015701665225 |
| trades | 951 | 951 | 0 | 2% | yes | 951 |
| t_hac (5 lags) | 1.226377088126193 | 1.226377088126184 | 8.7e-15 | 0.15 | yes | 1.225021069372 |
| sharpe | 0.861801290361864 | 0.861801290361858 | 6.0e-15 | (reported) | - | 0.861227371618 |
| vol_annual | 0.395479184480259 | 0.395479184480259 | 0 | | - | 0.395540348803 |
| exposure | 0.985148514851485 | 0.985148514851485 | 0 | | - | the same |
| mean at double cost | 0.325126845085968 | 0.325126845085964 | 4e-15 | | - | 0.324957950773 |
| by year (compounded) | 2020 +38.639%, 2021 +22.079% | the same | 0 | | - | +38.561%, +22.098% |
| max drawdown | 44.8966% | 44.8966% | 0 | | - | 44.927% |
| SPY beta, alpha a year, alpha t (mine recomputed) | 1.2909, +3.04%, 0.204 | 1.2909, +3.04%, 0.204 | 0 | | - | 1.2906, +3.03%, 0.203 |
| history runs dropped at the start | 20 | 20 | 0 | | - | 20 |

**Daily series** (505 sessions, the same dates):
- correlation 1.000000000000000;
- largest absolute differences: 4.6e-11 (2020-03-12), 4.6e-11 (2020-03-24), 2.6e-11 (2020-03-09), 1.4e-11
  (2020-03-16) and 1.2e-11 (2020-03-18);
- no day differs by more than 1e-9.

**The lab's own 1.4-to-1.5 change** (its withdrawn `round2_daily.csv` against the new one) falls on the same 12 days
as mine (2020-03-13, and 2021-10-26 to 2021-11-09), with the same values to 8.4e-12.

**After-comparison diagnostics under 1.5:**
- Reading the brief literally (all nine funds 2-for-1): 21.62% a year, t 0.78, 912 trades.
- XLB's 2020-03-16 open replaced by its first trade: 34.60% a year, t 1.24.

### What 1.5 changes for D09 (my run)

**Change 2: a zero-volume daily bar counts as no daily bar.**
- **How many:** 1,099 key-days among the 370 keys up to 2021: DD_20170831 438, DOW 396, CHK_20180318 156,
  LB_20210802 106, and one each for BIIB, DXCM and SNDK_20160511. Only BIIB on 2020-11-06 is in the universe.
- **DOW, in the history:**
  - **Under 1.4:** DOW's placeholder rows before it listed (2017-09-01 to 2019-04-01, open = close = 66.65) filled
    its first sector and beta windows. It got XLE for June 2019 (correlation 0.20, beta 0.29), from mostly zero
    returns and a fake -17% night on 2019-04-02.
  - **Under 1.5:** it has no sector until August 2019.
  - **The effect:** 10 decisions differ between 2019-06-19 and 2019-09-20. The chain ends there, and the book on
    2020-01-02 is the same (the same 20 history runs are dropped).
- **BIIB on 2020-11-06** (halted for the FDA panel; the raw row has open = close = 328.90, v = 0, n = 0):
  - **Under 1.5:** BIIB is ineligible from 11-06 to 11-12, because its five-session formation needs 11-06.
  - **Under 1.4:** it was eligible from 11-09 but ranked near the bottom.
  - **Either way:** it was not held and not picked.

**Change 1: bars that stop early make the whole day missing.**
- **How many:** 170 key-days lose their bars. In the universe they are VRTX on 2019-10-21, RCL on 2020-03-13 and 118
  keys on 2021-10-25. AXP had no bars at all that day, so 119 universe keys have no 15:30 price, as the coordinator
  said.
- **2021-10-25:**
  - **Eligible keys:** 81, against 199 under 1.4.
  - **Under 1.4:** the lowest ed was NCLH's -6.77%, computed from its only bar that day (09:30), a stale morning
    price.
  - **Under 1.5:** the picks are AMZN (-5.40%) and MAR (-5.12%). The five lower keys (PYPL, PENN, EXPE, BKNG, AAL)
    are held with later exits.
  - **The effect:** MAR is held instead of NCLH from 2021-10-26 to 2021-11-08, which sums to -2.6 bp over 11 days.
- **RCL on 2020-03-13** (held; no bar after 14:45): every fill falls back to the official open (37.01), and the move to
  the close (28.94) lands in the last bar. The total for the day is the same, but the compounded day gains +6.1 bp
  through the bar compounding.
- **Net effect:**
  - Mean: +0.0174 points a year (34.0650% to 34.0824%).
  - t: 1.2250 to 1.2264.
  - Trades: unchanged at 951.
  - Daily values that differ: 12 scored days (2020-03-13, and 2021-10-26 to 2021-11-09).

### Hand checks under 1.5 (raw files, separate path)

- **The first three trades and the first two held days are unchanged** (BIIB, CMI and HUM, the same numbers as under
  1.4).
- **2021-10-25:**
  - **NCLH:** one raw bar (09:30). **AMZN:** 26 bars, through 15:45.
  - **The eight lowest eligible ed values, recomputed by hand** (sector, beta and formation from the raw files),
    equal the pipeline's to 1e-15:
    - held: PYPL -15.35%, PENN -9.25%, EXPE -7.12%, BKNG -6.48% and AAL -6.20%;
    - not held: AMZN -5.40%, MAR -5.12% and VIAC -3.77%.
  - **So** the picks are AMZN and MAR.
- **RCL on 2020-03-13:** 22 raw bars, the last at 14:45. All 13 fills are 37.01.

### Reading choices added for 1.5

1. **Zero-volume rows are removed before corporate actions are derived,** so an event inside a gap would be found at
   the next real session. No universe key has one.
2. **"No traded bar at or after bar n_bars - 2"** means bars 11 and 12 (5 and 6 on early closes), that is, no
   15-minute bar from 15:00 (from 12:00). A key-day with no traded bar at all is already all-missing.
3. **A held key on a blanked day** has no trade in any bar, so its fills fall back to the official open, and the
   official close ends the day. Its total for the day is unchanged; only the bar compounding moves.
4. **Funds:** the rule is written for keys. The funds' minute bars are complete on all four affected dates
   (2018-03-26, 2019-10-21, 2020-03-13 and 2021-10-25), so the question does not arise.
5. **Engine:** on a day without a daily bar a held weight is carried (return 0, and no cash interest on that money), and
   an exit due that day waits for the next open. This never happens for D09 (no held key meets a day without a bar).

### Mismatches and their causes (1.5)

None. No field is outside its tolerance, and no daily value differs by more than the CSV's rounding.

### Things the lead should know (1.5)

1. **The change list says the two fixes "can only make results worse or leave them unchanged". In the lab's own
   re-run all four rules got better.**
   - **The numbers** (after costs, `round2.md`, 1.4 to 1.5):
     - D06: +21.15% to +21.31%.
     - D07: +22.63% to +22.78%.
     - D08: +25.42% to +25.69%.
     - D09: +34.07% to +34.08%.
   - **D09's mechanism** (traced day by day):
     - Swapping NCLH for MAR costs -2.6 bp in total.
     - RCL's day gains +6.1 bp, because its whole move now sits in one bar, and 13 constant-weight bar segments are
       compounded (the artifact in item 3 under 1.4).
   - **Why the sentence is false in general:** taking away a candidate changes the pick, which can go either way.
     Moving a held key's prices between bars changes the compounded day.
   - **The fix:** the sentence should be corrected before the final is opened, so that nobody reads a 1.5 gain as
     impossible.
   - **I have not audited** D06 to D08's changes.
2. **The 1.4 points below still stand.** Each number moves by less than 0.02 points:
   - the brief's fund-split claim (the literal reading gives 21.62% a year under 1.5);
   - XLB's opening print on 2020-03-16;
   - the bar-compounding effect;
   - costs at four times the card's estimate;
   - the t hurdle, and alpha against SPY;
   - the coarse sector map.

### Files (as of 1.5)

- `research/audits/league4_D09_round2_cleanroom.py`: the build. With no flag it runs 1.5 (and re-checks 1.4).
  `--compare` compares the 1.5 block with the current `round2.json`; `--compare-1.4` compares the 1.4 block with
  `round2-withdrawn/`.
- `research/audits/league4_D09_round2_cleanroom.json`: `under_1.5` (saved before the re-run existed), `under_1.4` (the
  first audit's file, verbatim), `recheck_1.4_with_updated_code` and `changes_1.4_to_1.5`.
- `research/audits/league4_D09_round2_cleanroom.md`: this note.

## Under conventions 1.4 (the first audit, kept as written)

The note below is unchanged from the first audit. Its comparison was against the `round2.json` and `round2_daily.csv`
of run 2026-11-30T04:43Z (code 4b89d11), which have since been moved to `round2-withdrawn/`.

Paper trading only. The rule: D09 (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`), which is
D05's rule with a ten-session hold and two picks a session. Scored sessions: 2020-01-02 to 2021-12-31 (505), with
history from 2016-01-04, starting flat.

### Verdict

**Reproduced exactly. No mismatch, and no lab bug in this computation.** Every compared field matches to
floating-point precision: at most 1.1e-14 on the summary fields, and at most 4.6e-11 on a daily value, which is the
rounding of the lab's 10-digit CSV. Every tolerance is met with room to spare. With nothing to explain, I did not
open `qlab/` at any point.

The replication does not make the rule good. D09 misses the prediction its own card wrote (t ≥ 3.0; measured
t = 1.23), and most of its +34% a year is market exposure (see "Things the lead should know", item 5).

### How it was done (clean room)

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

### Comparison with `research/reports/league-4/round2.json` (row D09)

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

### The first three trades, by hand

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

### Interpretation choices (each one a reading of the written rules)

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

### Mismatches and their causes

None. No field is outside its tolerance, and no daily value differs by more than the CSV's rounding.

### Things the lead should know (not replication mismatches)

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

### Files

- `research/audits/league4_D09_round2_cleanroom.py`: the clean-room build (`--compare` runs the comparison and the
  two diagnostics afterwards).
- `research/audits/league4_D09_round2_cleanroom.json`: my numbers as saved before the comparison. It holds the
  baseline, the sensitivities, the first ten trades, the hand checks and the daily net, gross and cost series.
- `research/audits/league4_D09_round2_cleanroom.md`: this note.
