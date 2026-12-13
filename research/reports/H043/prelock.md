# H043: Stack 2: a fixed long-short, beta-neutral stack of six published stock signals and three new ones on the monthly top 200

**Stage:** pre lockbox  |  **Verdict:** REJECTED (failed G2, G3, G4, G5, G6, G7, G9)
**Evidence tier:** T2/T3 backtest, pre-lockbox data only. PAPER research: a backtest on past prices, not paper or live trading results. Long and short positions exist only in this simulation.
**Data:** each month's 200 most traded S&P 500 stocks (370 stocks over the years), daily bars from 2016-01-04, fund series as signals only, scored from 2017-02-01 to 2021-12-31 (data 667abe41b64a). **Rules:** `ls_stock_stack` (card 1024699afda4, code 60f8763).
**Costs (R8):** each trade at the opening auction pays the stock's measured half-spread for its year (or the nearest year measured up to 2021) plus 0.35 bp a side (conventions 1.4), 2.37 bp a side on average here; shorts pay a borrow fee of 1% a year and earn no interest on their proceeds (both by calendar day, at night). **Twins:** 200 spell-preserving random-stock twins (seeds [43, 0] + [j]).
**Gates:** v2, approved by the owner on 2026-12-12 (research/drafts/stack-1/RULES-V2.md): G2 needs only a positive mean after costs, with no t-hurdle; G8 is reported, not a gate (n/a in the table); every other gate and every threshold is v1's.

## Gates

| Gate | Question | Result | Needed | Pass |
|---|---|---|---|---|
| G0 | No look-ahead (scramble test) | 302 | decisions unchanged when the future is scrambled or blanked | yes |
| G1 | Enough history (stocks) | 7111 trades, 2017-02-01 to 2021-12-31 | >= 60 trades from 2017-02-01 to 2021-12-31 | yes |
| G2 | Positive after costs | mean -0.49%/yr, t = -0.63 | mean > 0 (v2: no t-hurdle) | **NO** |
| G3 | Beats its coin-flip twins | p = 0.3632 (spell-preserving random stocks (card H043)) | p <= 0.05 | **NO** |
| G4 | Survives doubled costs | -0.91%/yr at 2x costs | > 0 | **NO** |
| G5 | Stable through time (stocks) | first half 0.34% (2017-02-01 to 2019-12-31), second half -1.69% (2020-01-01 to 2021-12-31), 60% of years up, top year n/a of profit | halves 2017-02-01 to 2019-12-31 and 2020-01-01 to 2021-12-31 (fixed by date), both > 0, >= 55% of years up, top year <= 40% | **NO** |
| G6 | Holds after the source paper's sample | -0.49%/yr over 4.92 years (t = -0.63) | > 0 | **NO** |
| G7 | Neighbouring settings agree | equal risk: each sleeve's share by the inverse of its trailing 12-month realized volatility, measured on its own past returns: 0.00%, terciles instead of quintiles: -0.44%, dollar-neutral legs (0.5 long and 0.5 short) instead of beta-neutral: -0.93%, the six published sleeves only (N1, N2 and N3 left out; 1/6 each): 0.32% | all > 0 and median >= 50% of baseline | **NO** |
| G8 | More than a stake in the market | alpha -0.69%/yr, t = -0.87, beta [0.011] | alpha t >= 2.0 | n/a |
| G9 | Deflated Sharpe Ratio | 0.007 with 19 trials in the family (0.000 against all 246 lab trials) | >= 0.95 | **NO** |
| G10 | Batch false-discovery control | q = 0.363 (Holm p = 0.363) across 1 hypotheses | q <= 0.1 | **NO** |

## Key numbers (after costs, in excess of the T-bill rate)

- Mean return -0.49% a year (before costs 0.15%; trading 0.22%, borrow fee 0.20%, no interest on short proceeds 0.22% a year), volatility 1.85%, Sharpe ratio -0.26, t-statistic -0.63, over 1239 sessions (2017-02-01 to 2021-12-31).
- On average 22% of capital long and 20% short; 7111 trades in 351 stocks; 52% winners. Worst drawdown 6.6%. At double trading costs and borrow fee the mean was -0.91% a year.
- Holdings ended because a stock stopped trading: 17 (0 failures). Positions raised by netting in a stock outside the universe: 4 (allowed, R7).
- Coin-flip twins (random stocks held in exactly the stack's pattern): the stack made -0.49% a year; the average twin made -0.62% and the best 5% made 0.06% or more. It beat 64.0% of 200 twins (p = 0.3632). Spells dropped for want of an eligible stock: 0 in all.
- Against SPY (reported only): beta 0.01, alpha -0.69% a year (t = -0.87).
- 95% range for the yearly mean from resampling: -2.06% to 1.13%; for the Sharpe ratio: -1.11 to 0.63.
- First half (fixed as 2017-02-01 to 2019-12-31), 2017-02-01 to 2019-12-31: mean 0.34% a year, Sharpe 0.25, t 0.42.
- Second half (fixed as 2020-01-01 to 2021-12-31), 2020-01-02 to 2021-12-31: mean -1.69% a year, Sharpe -0.71, t -1.12.
- After the source papers' samples, 2017-02-01 to 2021-12-31: mean -0.49% a year, Sharpe -0.26, t -0.63.
- Look-ahead test: passed at 302 decision points, three corruptions each.

## Neighbouring settings (declared on the card before the run; metrics only)

| Setting | Mean a year | Sharpe | t | Trades |
|---|---|---|---|---|
| equal risk: each sleeve's share by the inverse of its trailing 12-month realized volatility, measured on its own past returns | 0.00% | 0.00 | 0.00 | 6965 |
| terciles instead of quintiles | -0.44% | -0.30 | -0.70 | 7518 |
| dollar-neutral legs (0.5 long and 0.5 short) instead of beta-neutral | -0.93% | -0.47 | -1.12 | 6960 |
| the six published sleeves only (N1, N2 and N3 left out; 1/6 each) | 0.32% | 0.12 | 0.28 | 5549 |

## Each sleeve alone (reported only, never deciding)

| Sleeve | Mean a year | Before costs | Sharpe | t | Trades |
|---|---|---|---|---|---|
| SP06 | -2.09% | -0.82% | -0.23 | -0.55 | 1611 |
| SP11 | 0.56% | 2.08% | 0.09 | 0.19 | 3727 |
| SP12 | -0.14% | 1.38% | -0.02 | -0.06 | 3881 |
| SP19 | -0.78% | 0.39% | -0.08 | -0.20 | 2506 |
| SP27 | -0.97% | 0.46% | -0.16 | -0.42 | 3273 |
| SE05 | 1.74% | 3.14% | 0.48 | 1.16 | 3607 |
| N1 | -2.90% | -1.44% | -0.32 | -0.72 | 3502 |
| N2 | -5.51% | -4.65% | -0.74 | -1.72 | 2755 |
| N3 | -0.68% | 0.65% | -0.13 | -0.30 | 2118 |

## Year by year (net, excess)

2017: +1.4% | 2018: +0.5% | 2019: -0.9% | 2020: -3.7% | 2021: +0.3%

Batch check: p = 0.3632, Benjamini-Hochberg q = 0.363, Holm-adjusted p = 0.363 across 1 hypotheses.

The card is judged once. If it passes, an independent audit comes next, then the lockbox and the ranks 201-400 look, each only on the owner's yes (the card's Tombstone).
