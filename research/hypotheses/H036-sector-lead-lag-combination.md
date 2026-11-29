---
id: H036
title: Each month, hold the three sector funds with the highest walk-forward combination forecast built from all nine sectors' last-month returns
family: forecast_combination
status: CARD
novelty: intersection
engine: daily
strategy: sector_combination_forecast
params:
  sectors: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY]
  top: 3
  training: expanding
  first_refit_year: 2003
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2015-01-01'
benchmarks:
- SPY
neighbors:
- label: top 2
  params:
    top: 2
- label: rolling 60-month training window
  params:
    training: rolling60
sources:
- Hong, Torous & Valkanov (2007), JFE 83(2) (working-paper abstract)
- Rapach, Strauss, Tu & Zhou (2019), Journal of Financial Data Science 1(3) (abstract; 1960-2014 sample from a search summary, UNVERIFIED)
- Ciner (2019), QREF 72 (abstract)
- Tse (2015), JEF 34 (abstract; evidence against)
- Rapach, Strauss & Zhou (2010), RFS 23(2) (abstract; the combination method)
- Menzly & Ozbas (2010), JF 65(4); Hou (2007), RFS 20(4) (abstracts; the diffusion mechanism)
drafted_as: T08
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T08-sector-lead-lag-combination.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief's second model entrant: a small model, fitted walk-forward on data strictly before each refit date, with its
features, procedure, settings and refit dates fixed here. It also answers the brief's second topic, who moves first
among the lab's funds: industries' past returns predict other industries' returns because news about one industry
reaches investors in the others slowly. The model is the simplest form the literature supports: an equal-weight average
of one-predictor regressions, which needs no tuning.

## Originality
Intersection of two published bodies of work, moved to the nine sector funds. Rapach, Strauss, Tu and Zhou find that
lagged industry returns predict other industries' returns after controls for multiple testing (LASSO, 30 industries);
Ciner finds out-of-sample power with a random forest; Hong, Torous and Valkanov's earlier linear result weakened in
Tse's re-test. The combination step is Rapach, Strauss and Zhou's (2010) equal-weight average of univariate forecasts.
Nothing here uses a rejected card's signal as an input: H009 ranked sectors by 252-session return and H026 by nearness to
the 52-week high; this model uses one-month returns of all nine sectors as predictors of each one.

## Mechanism
- **Who moves first:** industries whose news bears on others (financials, materials and energy have the widest reach in
  Rapach et al.). Investors who specialise in one industry respond to news from linked industries with a delay
  (Hong-Torous-Valkanov; Menzly-Ozbas: cross-predictability falls as the number of informed investors rises; Hou: slow
  diffusion within and across industries).
- **Who is on the other side:** the slower specialists who trade the lagging sector at stale prices.
- **Why it might persist:** attention is limited and specialisation is stable; the effect is weaker where coverage is
  high, which is the risk for sector funds of large companies.
- **Why combine, not fit one regression:** with 9 predictors and a few hundred monthly observations, a joint regression
  is noisy; the equal-weight average of univariate forecasts shrinks toward the historical mean without a tuning
  parameter (Rapach, Strauss and Zhou 2010).

## Prediction
The three sectors with the highest forecasts, held one month at a time, earn more after costs than three sectors chosen at
random on the same schedule, and a positive alpha against holding SPY.

## Rules
Data: R_i(m) = sector i's total return over calendar month m (adjusted close at m's last session / adjusted close at the
last session of m-1, minus 1). The first full month is January 1999 (all nine funds start 1998-12-22).

Training pairs: (x = R_j(m), y = R_i(m+1)) for each target sector i and each predictor sector j (81 combinations).

Refits, at fixed dates: at the close of the last session of each December Y, from Y = 2003 (`first_refit_year`). Each
refit fits, for every (i, j), an ordinary least-squares line y = a_ij + b_ij x on the pairs whose target month m+1 is
in the training window:
- `expanding`: every target month from February 1999 to December Y;
- `rolling60`: the 60 target months ending with December Y.
The first refit (end of 2003) uses 59 pairs per regression.

Forecasts: at the close of the last session of each month M from January of year Y+1 to December of year Y+1, using the
refit of December Y (data strictly before the decision; the December-Y forecast itself uses the refit of December Y-1):
f_i = (1/9) x sum over j of (a_ij + b_ij x R_j(M)).

Holding: the `top` (3) sectors with the largest f_i, ties broken by the order of `sectors`, each with weight 1/`top`, held
from the opening auction of the first session of M+1 to the opening auction of the first session of M+2 (as H022 and
S05). A sector that stays in the pick keeps its weight and does not trade. First holding: February 2004 (from the
forecast at the end of January 2004). Before that, cash.

Strict: every fit and forecast uses closes up to the decision's own month-end close; the order goes to the next opening
auction. The look-ahead test (G0) scrambles everything after a decision and should see no change, because no refit uses
data after its date. The fitting is part of the rule: each setting is one trial.

Missing values: a pair with a missing return is left out of its regression; a sector with no forecast cannot be picked.

## When each input is known
Monthly returns: at each month-end close. Coefficients: at each December close, from data up to that close.

## Coin-flip twin
Custom: random picks, same schedule. Each twin replaces every month's pick with `top` sectors drawn uniformly without
replacement from the nine, from February 2004, and keeps the weights and the holding dates. 500 twins. What it
randomises: which sectors are held. G8 (alpha against SPY) covers market exposure.

## Baseline parameters and why
- Last-month returns of all nine sectors: the predictors of Rapach et al. (lagged industry returns) at their monthly
  horizon. Nothing else is added: each extra input is another chance to overfit.
- Equal-weight combination of univariate OLS fits: Rapach, Strauss and Zhou's method; no penalty to choose.
- Expanding window refitted each December: the most data for each fit; the rolling 60-month neighbour lets old
  relations drop out (real estate and communication services left these funds in 2016 and 2018).
- Top 3 of 9: as S05 (Hong et al.'s 30% rounded); top 2 is the neighbour.

## Expected trades, costs and feasibility
Not counted. If about one of the three picks changes each month, about 12 entries a year, about 200 from 2004 to 2021.
Cost: one third of capital switched a month is about 1 bp a month, roughly 0.1% to 0.3% a year. Feasibility: Rapach et
al. report a long-short alpha above 8% a year for 30 industries; the long side of nine coarse funds should earn far less.

## Why it may fail
- Notes' verdicts: industries leading the market CONTESTED (Tse finds 1 to 7 of 48 industries significant); customer-
  supplier links WEAKENED after discovery; machine-learning timing CONTESTED; Gruener-Finke find lead-lag profits gone
  above 40 bp one-way costs (not binding here).
- Nine broad funds put most linked industries inside one fund, where the lead-lag cannot be seen.
- 59 to 250 monthly pairs per regression: small samples; coefficients will be noisy and may chase recent months.
- Own-lag terms make the model partly one-month industry momentum (documented as continuation across industries). The
  report gives the share of picks equal to the top three by last-month return (descriptive, no new trial).
- The funds changed composition in 2016, 2018 and 2024 (capping rule).

## t hurdle
3.0. A new combination on a new universe.

## Tombstone
Kill rules from the bootstrap. Retire if the Select Sector funds are reorganised again in a way that moves a large share of
one fund's holdings.

## Sources note
Hong-Torous-Valkanov, Tse, Ciner, Rapach et al. (2019), Menzly-Ozbas, Hou and Gruener-Finke are in
`research/papers/2026-11-29-lead-lag-among-the-funds.md` (topics 1 to 3); Rapach-Strauss-Zhou (2010) in
`research/papers/2026-11-29-combination-forecasts-and-votes.md` (entry 3); the walk-forward failure modes in
`research/papers/2026-11-29-small-frozen-models.md`. `post_publication_from` is the first date after Rapach et al.'s
reported sample (to 2014, UNVERIFIED).
