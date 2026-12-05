# The stock-gates review's experiments (2026-12-04)

Made-up markets only: no real price, no ledger, no report path. They were run by the independent reviewer from the
worktree `~/coinflip-lab-sg` at commit 01e96c7 (hence the hard-coded paths), and are kept here as the evidence behind
`../stock-gates-review.md`. To run one again, change the two path lines at the top to the checkout in use.

- `calib.py`, `calib_60.txt`: the stock noise test's own no-edge rule, `RandomStockWindows`, on three made-up markets
  (300 rules, 100 twins each). The twin p-values were close to uniform: 5.3% at or below 0.05, Kolmogorov-Smirnov
  p 0.19, no twin trade dropped. So the stock-swap twins are fair for the rule the calibration uses.
- `event_null.py`, `event_null_j00.txt`, `event_null_j05.txt`, `event_null_j08.txt`: H037's own rule
  (`PredictedEarningsWindow`, the card's parameters) on 200 made-up markets where each stock reports once a quarter
  and the report night carries an extra jump with **mean zero** (no premium), at jump sizes 0, 5% and 8%. The share of
  markets where G3 passed (twin p at most 0.05): 4.5%, 9.0% and 11.0%. G8 (alpha t at least 2) passed in 1.0%, 0.5%
  and 0.5%; G2 in 5.5%, 6.5% and 5.0% (the made-up market drifts up). So for an event-timed rule, G3 alone passes
  about twice as often as its nominal 5% when there is no premium, because the twins do not carry the report-night
  jumps; G2 and G8, which use the rule's own spread of returns, keep their size.
