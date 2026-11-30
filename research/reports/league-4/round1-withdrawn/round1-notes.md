# League 4, round 1: notes beyond the table (2026-11-29 evening)

Paper trading only. These are checks on round 1's own runs (same rules, same data, same code): they are not new
trials. The round's table is `round1.md`.

## What decided the round
- **No finalist.** Every baseline failed the coin-flip test: random stocks of the same volatility quintile, bought and
  sold at the same moments, did as well often enough (twin p 0.13 to 0.42). D04 also lost money after costs.
- **Profits came from riskiness, not choice.** The five baselines earned -19% to +18% a year over cash after costs,
  in a market that rose strongly from April 2016 to 2019. D01 and D05 held stocks with a beta of about 1.5 to SPY;
  their alpha against SPY was slightly negative (-2.1% and -3.4% a year, t -0.3 and -0.5).
- **The matched twin mattered.** Against twins drawn from any volatility, D01 would have passed (p 0.024) and D05 sat
  at p 0.050; against twins of the same volatility they are p 0.130 and 0.172. The match was added in conventions 1.1,
  before any rule existed, because the literature notes warned of exactly this.
- **The field-wide luck test passed narrowly** (SPA p 0.047; best Sharpe 1.07 against about 0.97 for the best of 19
  no-edge rules). That test compares each rule with cash, not with random stocks, and long-only stock rules beat cash
  in a rising market; it cannot name a champion without a finalist.

## The one real edge: overnight winners over a year (D04.n1, a neighbour)
- Choosing, each night, the 20 stocks with the highest average overnight return over the last 252 nights beat its
  matched twins with p 0.002 (no twin of 500 did as well). Before costs the result is the same: the rule +17.2% a
  year over cash, its twins +11.8%, p 0.002 (checked 2026-11-29 with the same 500 twins and costs set to zero). So
  the edge is in the choice of stocks, not in cost differences: about 5.5 points a year, roughly 2 basis points a
  night on the whole capital. It agrees with Lou, Polk and Skouras's persistence of overnight returns.
- **It lost money after costs**: -8.2% a year. Two auction trades a night cost 25.4% a year, about 10 basis points a
  night, most of it the opening-auction charge: conventions 1.0 charge an opening-auction order the quoted half-spread
  measured at 09:31 (median 7.4 bp in 2016-2019, against 1.4 bp later in the day). An auction order does not cross
  the spread, so this charge is conservative; it was fixed before any rule existed and is not changed here.
- D04's own baseline (a 21-night window) and the one-week neighbour did not beat their twins (p 0.42 and 0.064).

## Near misses (none can go through)
- D03.n2 (dividend run-up, higher-yield half): +4.4% a year, twin p 0.058, alpha +1.4% (t 0.89). A filter on D03, so
  it cannot return as a second try.
- D05.n1 (raw trading-hours losers): +15.7%, twin p 0.080. D01.n3 (stress condition): +9.6%, twin p 0.082.

## Data the round used
- Panel 2016-01-04 to 2019-12-31, 30-minute bars from Alpaca's 15-minute bars, 324 keys; corrections table
  `action_corrections.csv` (12 rows); spread snapshot `round1_runs/half_spread_bps_stocks.snapshot.json` (276 keys
  measured, 2016-2019).
