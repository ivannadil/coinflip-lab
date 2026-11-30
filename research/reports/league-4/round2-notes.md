# League 4, round 2 (2020-2021): notes beyond the table (2026-11-29, about 22:00 Pacific)

Paper trading only. Round 2 scored the four second tries on 2020-01-02 to 2021-12-31 with history from 2016-01-04,
starting flat, under conventions 1.4 (the open charged like the close).

| Rule | After costs | Twin p (matched) | Net t (own hurdle) | Beta to SPY | Alpha a year (t) | Worst fall | Top-5 keys' share of P&L | Verdict |
|---|---|---|---|---|---|---|---|---|
| D06 overnight winners over a year | +21.6% | 0.002 | 1.24 (2.0) | 0.67 | +5.5% (0.47) | 28% | 73% | held up |
| D08 predicted dividend run-up | +25.7% | 0.024 | 1.69 (2.0) | 0.78 | +7.0% (1.08) | 32% | 24% | held up |
| D09 trading-hours losers, ten sessions | +33.9% | 0.034 | 1.22 (3.0) | 1.29 | +2.8% (0.19) | 45% | 29% | held up |
| D07 standardized sector losers | +24.2% | 0.126 | 1.01 (2.0) | 1.19 | -4.5% (-0.42) | 44% | 27% | failed (twins) |

- **No champion:** the field-wide luck test over the four did not pass (SPA p 0.072 under 1.6; 0.073 under 1.5; 0.075 under 1.4).
- **Audits:** independent clean-room rebuilds of D06, D08 and D09 (`research/audits/league4_D0{6,8,9}_round2_cleanroom.md`)
  match the engine to floating-point precision, including the daily series.
- **What the audits raised:** (1) each draft's own t-hurdle, which the league's conditions did not test; the owner chose
  to require it in the final; (2) Alpaca data defects (bars stopping early on three days; zero-volume placeholder bars
  on halt days), fixed in conventions 1.5 before the final; (3) three doubtful dividends in Alpaca's data (LMT
  2021-03-09, DVN 2020-08-13, STX 2021-05-11; without them D08 is +25.2%, unchanged verdict).
- **Read honestly:** most of each rule's profit over cash in 2020-21 is market exposure (beta 0.7 to 1.3; alphas with t
  of 1 or less). The evidence of choice is the matched-twin test alone. D06's profit is concentrated in five stocks.
- A numpy overflow warning printed during D08's turn in every round-2 run comes from the look-ahead test's corrupted
  copies of the data; the rule's weights and the engine on the real panel raise none (checked 2026-11-29).
