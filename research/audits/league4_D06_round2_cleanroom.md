# Clean-room audit: league 4, D06 (night winners over 252 nights), round 2

Paper trading only. Written 2026-11-29 by the independent auditor.

**Scope.** D06's daily net excess returns on league 4's round 2. The scored sessions are 2020-01-02 to 2021-12-31,
with history from 2016-01-04, starting flat.

**Sources used for the rebuild.** `research/drafts/league-4/D06-night-winners-one-year.md` and D04's draft, for the
rules D06 inherits. `RECONCILIATION.md`, for D04 items 1 to 4 and D06 item 1 only. `research/CONVENTIONS-STOCKS.md`
v1.4, sections 1 to 6. `research/CONVENTIONS.md`, for the T-bill and Newey-West rules. The raw files in `data/` and
`research/audits/league4-inputs/`.

**How it was done.** Plain pandas and numpy; `qlab` was not imported. Every table is cut at 2021-12-31 straight
after it is read. Nothing under `qlab/` or `research/reports/` was opened before my numbers were saved
(2026-11-29 20:56 PST):
- JSON sha256 `fcf998a0ae8b24a1f119c4c4010c105d838164ffad4623bea47e2fdb9b2057a3`;
- script sha256 `eeb5ec4f73fa122c7225a36e3ec52ac1dcbb7daf90e16ade3ae55a82bfb32bc0`.

The comparison and an extra twin check were appended to the JSON afterwards. They changed no saved number.

**Files.**
- `league4_D06_round2_cleanroom.py`: about 5 s to run; add `--twins 200` for the extra twin check.
- `league4_D06_round2_cleanroom.json`: summary, daily series, picks, diagnostics, alternative readings, comparison.
- This note.

## Verdict

**Reproduced exactly.** Every number in the lab's D06 row equals mine to floating-point rounding (relative
differences of about 1e-14). The daily series agrees to 2.2e-16 on every session. There is no mismatch to explain.

There are three side findings below; none of them changes a number:
- the "passes" verdict depends on a reading of the written rules;
- two report fields are labelled in a way that misleads;
- the cache has data defects that D06 does not touch but other rules might.

## Comparison table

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

## The first three trades by hand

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

## Interpretation choices (each fixed before the lab's numbers were read)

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

## Findings (none changes D06's round-2 numbers)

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
