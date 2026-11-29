---
id: H026
title: Own the three sector funds closest to their 52-week highs, each month's pick held for six months
family: trend_following
status: CARD
novelty: transplant
engine: daily
strategy: sector_52_week_high
params:
  sectors:
  - XLB
  - XLE
  - XLF
  - XLI
  - XLK
  - XLP
  - XLU
  - XLV
  - XLY
  top: 3
  lookback: 252
  hold_months: 6
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2010-01-01'
benchmarks:
- SPY
neighbors:
- label: top 2
  params:
    top: 2
- label: each month's pick held three months
  params:
    hold_months: 3
sources:
- Hong, Jordan & Liu (2015), Pacific-Basin Finance Journal 32 (abstract; CXO summary of the 2011 version)
- George & Hwang (2004), JF 59(5) (no record page opened; details from search excerpts, UNVERIFIED)
- Chen & Zimmermann (2022), Critical Finance Review 11(2) (snippet)
- Li & Yu (2012), JFE 104(2) (abstract; market level)
- Goyal, Welch & Zafirov (2024), RFS 37(11) (table on the author's page; market level, evidence against)
- Du (2008), Quarterly Review of Economics and Finance 48(1) (search results only, UNVERIFIED)
- Goyal, Jegadeesh & Subrahmanyam (2025), Review of Finance 29(1)
drafted_as: S05
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S05-sector-52-week-high.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The owner asked for support and resistance. The 52-week high is the one resistance level with a peer-reviewed
literature: investors use it as a reference point, and good news that pushes a price near it is absorbed slowly.
At the level of the whole market that predictor failed its re-test (Goyal, Welch and Zafirov), so this draft uses
the version that has not been re-tested and fits the lab's funds: industries near their 52-week highs, here the
nine sector funds.

## Originality
Transplant. Hong, Jordan and Liu (2015) find that buying the industries nearest their 52-week highs and selling
those furthest away earned 0.60% a month gross, 1963 to 2009, with about two-thirds of it from the long side (CXO
summary). The notes found no test on sector ETFs, and none after 2009. This draft moves the long side to the nine
Select Sector SPDR funds, at the lab's costs.

## Mechanism
- **The anchor:** nearness to the 52-week high is the price divided by its highest price of the past year. Near the
  high, investors treat it as a ceiling: they are slow to bid the price through it on good news, so the price
  underreacts, and the rest of the news comes into the price over the following months (George and Hwang's
  reading; Li and Yu's mechanism at market level). That is the resistance story in its academic form.
- **Industry news:** Hong, Jordan and Liu find the effect comes mainly from underreaction to industry news, more for
  good news, and that sophisticated institutions trade with it.
- **Who is on the other side:** investors who anchor on the 52-week high: those who sell into it (taking profits at
  the "resistance") or decline to buy near it, and so leave part of the good news unpriced.
- **Why it would persist:** the 52-week high is printed on every quote screen, and anchoring on a salient number is
  a stable habit, not a calculation.

## Prediction
Holding the three sector funds nearest their 52-week highs, with each month's pick kept for six months, earns more
after costs than holding three randomly chosen sector funds the same way, and earns a regression alpha against
holding SPY.

## Rules
Parameters of `sector_52_week_high`:
- `sectors`: the nine funds above.
- `top`: how many funds each month's pick holds (3).
- `lookback`: the 52-week window in sessions, the current session included (252).
- `hold_months`: how long each month's pick is held (6).

Prices for the signal. The daily file's `close` and `high`, which are split-adjusted but not dividend-adjusted: the
prices a chart shows, so the anchor is the number investors see. In the daily panel the raw close is `raw_c`; the
raw high is `h` x `raw_c` / `c` on the same session (the stored high divided by that session's adjustment factor,
`research/CONVENTIONS.md`).

Signal, at the close of the last session t of each month M. For each fund i: nearness N_i = raw close_i[t] / the
largest raw high_i over the 252 sessions t-251 to t. N_i is defined only if all 252 highs and the close exist.

Pick. The `top` funds with the largest N_i. Ties are broken by the order of the `sectors` list. If any fund's N_i is
undefined, there is no pick that month (after the warm-up this cannot happen: all nine funds start on 1998-12-22).

Holding. The pick made at the close of month M is a cohort, held from the opening auction of the first session of
month M+1 to the opening auction of the first session of month M+1+`hold_months`. Returns earned by a cohort:
day[first session of M+1], then every night and day segment up to and including night[first session of month
M+1+`hold_months`].

Weights. Each live cohort carries 1 / `hold_months` of capital, split equally among its `top` funds, so at baseline
each fund in a cohort has weight 1/18. A fund's weight on a segment is the number of live cohorts containing it
times 1/18 (at most 6/18, one third of capital). Weights change only at the opening auction of the first session of a
month, when one cohort ends and a new one starts; resizing pays the normal 1.5 bp a side on the change in weight.
While fewer than six cohorts exist (the first six months), the missing cohorts are cash.

Strict: decided after the month-end close, from that close and earlier highs, and traded at the next opening
auction, as in H022.

Start and end. The test starts on 1998-12-22, the first date all nine funds have data (SPY, the benchmark, has
longer history). The first pick is at the first month-end with 252 sessions of history for all nine, about
December 1999; full investment follows six months later. Before that the unformed cohorts are cash. Positions open
on 2021-12-31 pay no exit cost.

Dividends. The signal ignores dividends on purpose: an ex-dividend drop lowers the raw close, as it does on a chart.
Returns are earned on total-return prices. Every holding crosses its funds' quarterly ex-dividend dates, and each
dividend is credited in its ex-date's night segment (`research/CONVENTIONS.md`). Nothing special is done.

Missing values. A fund with a missing close or high in its window has no N_i that month (see Pick). Validated data
should not have such gaps; the backtester logs any it meets.

## When each input is known
The month-end close and the past year's highs: after the close of the month's last session. The order goes to the
next opening auction. Ex-dividend adjustment factors are known from each ex-date onward and are used only to recover
the raw high of the same session.

## Baseline parameters and why
- Nearness = close / 52-week high of daily highs, measured at month-end: Hong et al.'s construction (monthly closes,
  rolling 52-week intraday highs), with daily highs standing in for intraday highs.
- Top 3 of 9: Hong et al. buy 6 of 20 industries (30%); 30% of nine is 2.7, rounded to 3.
- Six months, overlapping monthly cohorts: Hong et al. hold six months, as George and Hwang do.
- Raw prices for the signal: the anchor is the price investors see. The stock-level papers' price series were not
  read on this point (UNVERIFIED).
- The nine original sector funds: the only ones with history from 1998.
- Neighbours: top 2, the nearest smaller pick; and three-month holding, half the horizon.

## Coin-flip twin
Custom: random picks, same schedule. Each twin replaces every month's pick with `top` funds drawn uniformly at random
without replacement from the nine, and keeps everything else: the cohorts, the six-month holding, the weights and
the rebalancing dates. 500 twins. What it randomises: which sectors are picked. It asks whether the funds nearest
their 52-week highs beat random sector funds held the same way. Gate G8 (alpha against SPY) covers market exposure.
The runner also reports the generic shift twins.

## Neighbours (declared before any run)
- Top 2.
- Each month's pick held three months.

## Expected trades, costs and feasibility
Not counted. A fund leaves the sleeve only when no live cohort holds it, so holdings are long; perhaps 5 to 15 entries
a year across the nine funds (my estimate). The count of trades inside the pre-lockbox test must be made before
registration (gate G1 needs 60). Cost: each month at most two cohorts' worth of weight changes (one sixth of capital
out, one sixth in), so at most one third of capital traded a month, at most 0.5 bp a month, at most about 6 bp a year
(my arithmetic).

Feasibility. Hong et al.'s long side earned roughly 0.4% a month over the market (two-thirds of 0.60% long-short,
gross, 20 industries, 1963 to 2009; my arithmetic from the CXO summary). Cost is not the issue; selection power with
nine funds is.

A check that uses no returns, for the report: the share of monthly picks that equal the top three funds by 252-session
total return (the ranking of the rejected H009). If that share is high, this draft is mostly H009's ranking held
longer.

## Why it may fail
- Notes' verdicts: at stock level WEAKENED (the original long-short t-statistic is 2.00, and small changes move it to
  the 1.96 cut-off, per a Chen and Zimmermann snippet); at industry and index level CONTESTED (one gross long-short
  paper ending in 2009, conflicting international evidence); at market level DEAD (Goyal, Welch and Zafirov: t-statistics
  0.40 and -0.32, negative out-of-sample R-squared).
- Du (2008, unverified) finds 52-week-high profits in 18 international indexes reverse in the long run.
- Nine funds is a tiny cross-section next to 20 industries; the twin test has little power.
- The funds changed: real estate (2016) and communication services (2018) were split out of XLF, XLK and XLY, and the
  capping rules changed in 2024. XLK and XLY are not the same baskets across the test.
- January: Hong et al. report January at -0.94% for industries.
- Raw prices push high-dividend sectors (utilities, staples, energy) a little further from their raw highs after
  every ex-date. That is how the anchor looks on a chart, but it tilts the picks away from them.
- The graveyard. H009 (the three sector funds with the best 252-day return, held from D-10 to D-5 before month-end)
  was REJECTED on G2, G5, G7, G8 and G9, and H022 (slow trend on five funds) on G3, G8 and G9. Nearness to a 52-week
  high is correlated with past-year return by construction. This draft is not H009 with a filter: its signal is the
  anchor, not the return, which George and Hwang report predicts better than past returns; and it holds for six
  months, not six sessions. The pick-overlap number above tells how different it is in practice.
- A long-only sector sleeve is mostly market exposure. G8 asks for alpha against SPY.
- Crowding: sector-rotation and "new highs" screens are common.

## t hurdle
3.0. A transplant from industry portfolios to sector funds, long-only.

## Tombstone
Kill rules from the bootstrap. Retire if the Select Sector index methodology or the fund lineup is reorganised again
in a way that moves a large share of one fund's holdings.

## Sources note
Every source is in `research/papers/2026-11-29-52-week-and-all-time-high-anchors.md` (topics 1 and 2), read as
abstracts, one author-page table (Goyal-Welch-Zafirov) and one secondary summary (CXO on Hong et al.). George and
Hwang's details are from search excerpts only. `post_publication_from` is the first date after Hong et al.'s 1963 to
2009 sample.
