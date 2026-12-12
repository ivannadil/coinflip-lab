---
id: H042
title: 'Stack 1: a fixed equal-risk stack of the eleven ALIVE and WEAKENED cross-asset fund signals whose data the lab holds'
family: forecast_combination
status: CARD
novelty: intersection
engine: daily
strategy: cross_asset_stack
params:
  weighting: equal_risk
  rebalance: sleeve_timing
  band: 0.0025
  added_funds: [USO, DBA, UUP, FXY, TIP, BWX]
  added_fund_cost_bps: 10.0
  sleeves:
  - {id: XA01, label: 'slow time-series momentum', rule: ts_momentum, funds: [SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD, HYG, GLD], with_added_funds: true, months: 12, vol: 0.11}
  - {id: XA02, label: 'fast time-series momentum', rule: ts_momentum, funds: [SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD, HYG, GLD], with_added_funds: true, months: 1, vol: 0.11}
  - {id: XA03, label: 'cross-asset relative momentum, 12-1', rule: xs_momentum, funds: [SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD], with_added_funds: true, months: 12, skip_months: 1, hold: third, vol: 0.11}
  - {id: XA05, label: 'country momentum', rule: xs_momentum, funds: [SPY, EFA, EEM], with_added_funds: false, months: 12, skip_months: 1, hold: third, vol: 0.18}
  - {id: XA08, label: 'five-year reversal', rule: long_reversal, funds: [SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD], with_added_funds: true, from_months: 66, to_months: 54, hold: third, vol: 0.11}
  - {id: XA09, label: 'equity yield', rule: dividend_yield, funds: [SPY, EFA, EEM], with_added_funds: false, months: 12, hold: 1, vol: 0.18}
  - {id: XA11, label: 'curve-slope timing', rule: slope_timing, fund: IEF, spread: T10Y3M, threshold: 0.0, lag_sessions: 1, vol: 0.065}
  - {id: XA14, label: 'same-calendar-month seasonality', rule: same_month_seasonality, funds: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY], with_added_funds: false, years: 20, min_years: 5, hold: 3, vol: 0.18}
  - {id: XA15, label: 'November to April', rule: halloween, funds: [SPY, EFA, EEM], first_month: 11, last_month: 4, vol: 0.18}
  - {id: XA20, label: 'FOMC cycle, even weeks', rule: fomc_cycle, fund: SPY, weeks: [0, 2, 4, 6], vol: 0.15}
  - {id: XA23, label: 'relative T-bill rate', rule: bill_rate_timing, fund: SPY, months: 12, vol: 0.15}
  extra_sleeves: []
'null': shift
t_hurdle: 3.0
gates: v2
benchmarks:
- SPY
- IEF
post_publication_from: '2017-01-01'
neighbors:
- label: 'equal capital instead of equal risk (each sleeve 1/11)'
  params:
    weighting: equal_capital
- label: 'adding the CONTESTED catalog signals whose data is held (XA04, XA06, XA07, XA13, XA16, XA21, XA22, XA24, XA25)'
  params:
    extra_sleeves:
    - {id: XA04, label: 'sector momentum, 6 months', rule: xs_momentum, funds: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY], with_added_funds: false, months: 6, skip_months: 0, hold: 3, vol: 0.18}
    - {id: XA06, label: 'Treasury-curve momentum, risk-neutral', rule: curve_momentum_tilt, funds: [SHY, IEF, TLT], months: 12, sessions: 252, vol: 0.065}
    - {id: XA07, label: 'bond trend as an equity filter', rule: bond_trend_filter, fund: SPY, bond: IEF, months: 12, vol: 0.15}
    - {id: XA13, label: 'low beta, sector version', rule: low_beta, funds: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY], market: SPY, sessions: 252, hold: 3, vol: 0.15}
    - {id: XA16, label: 'volatility-managed exposure', rule: vol_managed, funds: [SPY, QQQ, IWM, EFA, EEM, HYG, LQD], vol: 0.15}
    - {id: XA21, label: 'pre-holiday sessions', rule: pre_holiday, funds: [SPY, QQQ, IWM, DIA], vol: 0.15}
    - {id: XA22, label: 'VIX level', rule: vix_timing, fund: SPY, sessions: 252, vol: 0.15}
    - {id: XA24, label: 'one-month sector momentum', rule: xs_momentum, funds: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY], with_added_funds: false, months: 1, skip_months: 0, hold: 3, vol: 0.18}
    - {id: XA25, label: 'LQD last month as an SPY timer', rule: lead_timing, fund: SPY, signal: LQD, vol: 0.15}
- label: 'monthly rebalancing only (each sleeve takes its state for the first session of the month)'
  params:
    rebalance: monthly
- label: 'without the six added ETFs (sleeves restricted to the 21 held funds)'
  params:
    added_funds: []
sources:
- research/drafts/stack-1/PLAN.md (the owner's words; section 4's inclusion rule, applied exactly; the design outline)
- research/drafts/stack-1/APPROVED.md and DATA.md (rules v2 and the six ETFs approved 2026-12-12; their first dates; FRED unreachable, so XA10 is out)
- research/drafts/stack-1/RULES-V2.md (the gates this card declares)
- research/papers/2026-12-12-stack-catalog-cross-asset-fund-signals.md (XA01 to XA25, definitions and verdicts; GMOM and the live long-short funds; the added ETFs' spreads and correlations; the volatility figures of R6)
- research/papers/2026-12-11-signal-stacking-and-realistic-sharpe.md (the fundamental law; overlap arithmetic for long/flat rules)
- research/papers/2026-12-04-options-selling-premium.md (the S&P 500's 15.3% volatility, mid-1986 to 2015, as H041)
- research/hypotheses H041 (equal-risk shares from declared volatilities), H023 (the FOMC-cycle rule as coded), H039 (the T10Y3M reading), H022 (strict monthly timing)
- research/CONVENTIONS.md (segments, cash, costs, trades, the first session)
- data/reference/fomc_dates.csv (rows with scheduled == 1)
memory_checked: [H041, H039, H022, H038, H026, H036, H009, H023, H005, H006, H027, H024, H035, H016, H003, H004, H007, H011, H030]
registered: '2026-12-12'
---

## Why this card exists

On 2026-12-12 the owner made stacking the lab's main direction. After the stacking video: "this might seem more
promising than what we already did ... if needed, we can even scrap those ideas to pursue this one ... I give you full
permission to scrap what we have already if this is more promising and be brutally honest." On signals: "find out
what indicators are slightly correlated ... like 20 or so a week, like even more." On bots: "I don't want really
there to be like so many bots that like it gets confusing." (`research/drafts/stack-1/PLAN.md`, section 1.)

The plan's answer (sections 2 and 4): many signals, yes; picked by the lab's own backtests, no. Every signal enters
one stack by a rule written before any result, the stack is judged once against its coin-flip twins, and the end
state is one stack bot. This card is Stack 1, the fund stack, with PLAN section 4's inclusion rule applied exactly:

- **In:** every ALIVE or WEAKENED signal of the cross-asset catalog whose data the lab holds today: XA01, XA02, XA03,
  XA05, XA08, XA09, XA11, XA14, XA15, XA20, XA23. XA09 counts as held: it needs only the dividends and raw closes
  stored in the lab's daily files.
- **Out, XA19** (month-end 60/40 flow, ALIVE): it is H004's rule, and H004's lockbox has been opened.
- **Out, XA10** (Treasury curve carry, ALIVE): its FRED yields (DGS1 to DGS30) are not held. fred.stlouisfed.org
  failed every request on 2026-12-12 and nothing was taken from another source (`APPROVED.md`, `DATA.md`). The rule
  counts the data held when the card is written. XA10 can enter only a new card with a new id.
- **Out of the baseline:** XA17 (DEAD) and the eleven CONTESTED signals. Nine of the CONTESTED ones are neighbour 2.

The same morning the owner said yes to rules v2 and to the download of USO, DBA, UUP, FXY, TIP and BWX
(`APPROVED.md`). So this card declares `gates: v2`, and its universe is the 21 held funds plus those six.

(This is not the "H042" named in H039's card text. That was the three-card stack, registered as H041.)

## Originality and the graveyard

- **Novelty: intersection.** Eleven published signals in one fixed combination. Each sleeve is also a transplant: a
  long-only, unlevered ETF version of evidence mostly built long-short on futures and indexes. The test measures what
  is left after decay: 2017-2021 lies after every sleeve's own sample, and the lockbox lies after every source's
  publication.
- **Registry** (`STRATEGY_REGISTRY.md`, 236 trials). No row stacks many cross-asset signals. H041 stacked three of the
  lab's own cards and was rejected (failed G3, G8). Six sleeves have relatives that were rejected as single rules:
  - XA01 and XA02: H022 (H038 related).
  - XA03: the sector relatives H026, H036, H009.
  - XA11: H039 is this rule.
  - XA20: H023 (even weeks), with H005, H006, H027 and H024 around FOMC days.
  - XA23: the T-bill member of H035.

  XA15 is H016, never run (INSUFFICIENT_DATA). XA18 and XA19 are H007's and H004's rules, both promoted after their
  lockbox looks. Neither is in this stack.
- **What has changed since those verdicts.**
  - The relatives enter by the fixed inclusion rule, not by their results (PLAN: "The lab's own earlier verdicts play
    no part").
  - Under v2, a stack whose parts and weights are fixed by a written rule before any of their results is judged as
    one card (RULES-V2, item 7).
  - The six added funds give the trend, momentum and reversal sleeves commodity, currency, inflation-linked and
    foreign-bond breadth that no earlier card had.
  - Keeping rejected relatives in can only work against the stack.
- **Memory.**
  - Read for this card: `STRATEGY_REGISTRY.md` (the ids under `memory_checked`).
  - `research/bank/bank.yaml`: every entry concerns the stock bot D09, its changes R001 to R004, E001 or the options
    bot. None touches funds.
  - `research/bank/spent-data.yaml`: stock universes only. No fund window is registered as spent.
  - Not opened, on the lead's instruction: `research/memory/` and `research/reports/`. No lesson shaped any part of
    this card.

## What the evidence says to expect (written before any result)

From the catalog (`research/papers/2026-12-12-stack-catalog-cross-asset-fund-signals.md`) and PLAN, section 2:

- **The closest live version made a Sharpe ratio of about 0.47 net and did not beat its peers.** GMOM holds
  momentum and trend picks from 50+ ETFs, long-only, since November 2014. It made 7.7% a year net over the ten years
  to 31 October 2026, against 7.9% for its category, with a standard deviation of 11.0%.
- **The live long-short versions made 0.54 net** (AQR Style Premia, 2013-2026) **and 0.31 net** (AQR Managed Futures,
  2010-2026). The SG Trend Index made 0.36 since 2000. The large published composite Sharpe ratios (about 1.2 to 1.7)
  are long-short, levered, futures-based and gross.
- **Long-only keeps part of the premium.**
  - In stocks, the long side carries about half of momentum profits and 60% of value profits (Israel-Moskowitz).
  - Unscaled long-only trend is close to buy-and-hold (Kim-Tse-Wald).
  - No one has tested a long-only carry leg.
- **Decay.**
  - About -26% out of sample and -58% after publication across 97 predictors (McLean-Pontiff).
  - About -30% for the style premia (Ilmanen et al.).
  - Value and reversal at the index level declined most (Zaremba et al.).
  - Of the eleven sleeves, one is ALIVE (XA15, on out-of-sample evidence to 2017) and ten are WEAKENED.
- **Breadth is thin.** The 21 funds behave like about four clusters. The six added funds bring the commodities and
  currencies that supply most of the breadth in the futures literature. The catalog's arithmetic uses hypothetical
  inputs: 25 streams of Sharpe 0.3 combine to 0.81 at an average correlation of 0.1, to 0.62 at 0.2, and to 0.42 at
  0.5. This stack has eleven streams, several of them on the same funds.
- **So it should mostly buy diversification.** Diversification gives a smooth curve and a high t on the return over
  cash. It gives no edge over twins that hold the same mix at other times: H041 had a t of 4.35 and twins p 0.71
  (RULES-V2). PLAN expects H041's result as the likeliest outcome, and puts the chance that Stack 1 beats its twins
  at about one in five.

## Mechanism

Each sleeve is paid by a different counterparty. Each payment alone is small and unreliable.

- **Trend and momentum (XA01, XA02, XA03, XA05).** Investors under-react to slow news, and hedgers pay to lay off
  risk, so markets that have risen tend to keep rising for a while (Moskowitz-Ooi-Pedersen; Asness-Moskowitz-
  Pedersen).
  - On the other side: hedgers, and investors who rebalance against moves or hold fixed allocations.
  - Why it persists: hedging demand is structural, and momentum crashes in panic rebounds, which makes it costly to
    hold.
- **Value and income (XA08, XA09).** Prices over-shoot over years, and cheap markets carry more risk. So markets that
  fell most over five years, and equity markets paying more income, tend to earn more (Asness-Moskowitz-Pedersen;
  Koijen-Moskowitz-Pedersen-Vrugt).
  - On the other side: investors who sell losers and pay up for comfort.
  - Why it persists: value can lose for years (AQR's multi-style fund lost about 37% in 2018-20).
- **Carry (XA11).** Holders of duration earn a term premium while the curve slopes up. On the other side: investors
  who want short-dated safety (money funds, banks' liquidity books).
- **Calendars (XA14, XA15, XA20).** Risk premia recur on fixed calendars:
  - seasonal risk aversion (Andrade-Chhaochharia-Fuerst);
  - same-month recurrence (Keloharju-Linnainmaa-Nyberg);
  - Fed communication in the even weeks of the FOMC cycle (Cieslak-Morse-Vissing-Jorgensen).

  On the other side: holders who trade on schedules for reasons other than return.
- **Funding (XA23).** A short rate above its recent level tightens financing and raises discount rates (Campbell
  1987). On the other side: investors who react late to monetary conditions.
- **Why a stack.** If each sleeve has a small true edge, a fixed mix of weakly correlated sleeves pools those edges.
  The information ratio grows with the square root of the number of independent bets (the fundamental law, in the
  stacking note).
  - No single sleeve is good enough for a one-strategy investor to hold through its bad decade.
  - A patient holder of many sleeves collects what each impatient counterparty gives up.
  - That is the niche, and why it can last: the stack is paid for risk and patience, not for a secret.
- **The limit.** Pooling multiplies an edge but cannot create one. If the sleeves' edges are zero, the stack is a
  diversified portfolio with no timing value, and its twins will show it.

## Prediction

Judged once, as one card, under gates v2 (`research/drafts/stack-1/RULES-V2.md`):
- **G3 decides.** The stack's daily excess return after costs must beat its 2,000 time-shifted twins with p of 0.05
  or less.
- **G2 (v2):** its mean daily excess return after costs is positive. The t-statistic against cash is reported against
  a hurdle of 3.0 (a new combination). It is not a gate.
- **The kept gates:**
  - G0: no look-ahead.
  - G1: at least 60 trades and 10 years.
  - G4: positive with every cost doubled.
  - G5: positive in development (to 2015-12-31) and in validation (2016-2021), at least 55% of years up, and no year
    above 40% of the profit.
  - G6: positive from 2017-01-01.
  - G7: all four neighbours positive, with their median at least half the baseline.
  - G9: the deflated Sharpe ratio.
  - G10: the batch's false-discovery check.

  G8 (alpha against SPY and IEF) is reported only.
- **What falsifies it:** twins p above 0.05, or any kept gate failing. A good Sharpe ratio is not the prediction,
  because diversification alone gives that.

## Rules

Everything below is fixed by this card. `research/CONVENTIONS.md` applies wherever the card is silent: segments,
cash, costs, trades and the first session.

### R1. Data and notation

- **Files.**
  - Funds: `data/cache/daily/<SYMBOL>.csv.gz`, with columns `close` (split-adjusted, not dividend-adjusted),
    `adj_close` (adjusted for both), `dividend` (cash per share on the ex-date; empty or 0 on other days) and `split`.
  - `T10Y3M.csv.gz`: FRED's 10-year minus 3-month spread, column `close`. Data only, never held.
  - `_IRX.csv.gz`: ^IRX, the 13-week T-bill yield in percent.
  - FOMC dates: `data/reference/fomc_dates.csv`, rows with `scheduled == 1` only.
- **Sessions.** Sessions follow the NYSE calendar (`exchange_calendars`, XNYS). The session before t is t-1.
  - **ME(m)** is the last session of calendar month m.
  - ME(m-k) is the month-end k months earlier.
  - ME(k, y) is the last session of calendar month k of year y.
- **Prices.**
  - P_i(d) = `adj_close` of fund i at session d. Fund i *has a close* at d when P_i(d) is a finite positive number.
  - R_i(a, b) = P_i(b) / P_i(a) - 1.
  - The daily return is r_i(t) = P_i(t) / P_i(t-1) - 1.
- **Cash.**
  - rf(t) = ^IRX close at t / 100, forward-filled over sessions and floored at zero.
  - RF(a, b) = product over sessions t with a < t <= b of (1 + rf(t-1) x c(t) / 360), minus 1. Here c(t) is the
    number of calendar days from t-1 to t. This is exactly the cash the engine credits.
  - The excess return is XR_i(a, b) = R_i(a, b) - RF(a, b).

### R2. Universe, trading start, history and the scored window

- **Universe:** the 21 held funds (SPY, QQQ, IWM, DIA, TLT, IEF, SHY, GLD, HYG, LQD, EFA, EEM, XLB, XLE, XLF, XLI,
  XLK, XLP, XLU, XLV, XLY), plus USO, DBA, UUP, FXY, TIP and BWX. The baseline's sleeves hold 25 of these 27 funds.
  SHY and DIA are held only in neighbour 2 (XA06, XA21).
- **The six added funds** (`added_funds`) join the asset-class set of XA01, XA02, XA03 and XA08
  (`with_added_funds: true`).
  - That set is **A+** = SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD, USO, DBA, UUP, FXY, TIP, BWX (14 funds).
  - XA01 and XA02 add QQQ and IWM, for 16 funds.
- **Trading:** the stack can hold funds only from **P0**, the first session on which every fund it can hold has a
  close. That is BWX's first session, 2007-10-11.
- **History (signals).** Every signal reads each fund's and each series' stored data from that file's first row,
  including sessions before P0 (Choices, item 1). A fund joins a sleeve's choice set at the first decision at which
  its own lookback is filled (R4).
- **Live.**
  - A monthly sleeve is live from its first month-end decision on or after P0 at which its rule gives a target. That
    means at least one fund in its choice set. The ranking sleeves (XA03, XA05, XA08, XA09, XA14) need two. For XA11
    and XA23, it means a defined input.
  - The calendar sleeves, XA15 and XA20, are live from P0.
- **Date rule for the scored window.**
  - D* = the latest first live decision among the nine monthly sleeves.
  - The window runs from S*, the session after D*, to 2021-12-31 (pre-lockbox). Nothing is held before S*.
  - From the stored first dates, every monthly sleeve is live at the first month-end after P0. So **D* = 2007-10-31
    and S* = 2007-11-01**, about 14.2 years. These dates are a check for the tester, not a parameter.
- **First session.** On S*, the first-session rule of CONVENTIONS applies. There is no night return. Every position
  in force is bought at the opening auction of S* and pays its entry cost there.
- **Neighbours** are scored on the same window, S* to 2021-12-31.

Expected choice sets. These are checks derived from the first dates in `data/cache/manifest.json`, not parameters:

| Sleeve | Choice set at D* (2007-10-31) | Funds that join later (first decision that includes them) |
|---|---|---|
| XA01 | 11: SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD, GLD, USO, TIP | DBA 2008-01-31, FXY 2008-02-29, UUP 2008-03-31, HYG 2008-04-30, BWX 2008-10-31 |
| XA02 | 15: all but BWX | BWX 2007-11-30 |
| XA03 | 9: SPY, EFA, EEM, IEF, TLT, LQD, GLD, USO, TIP (holds 3) | DBA 2008-01-31, FXY 2008-02-29, UUP 2008-03-31, HYG 2008-04-30, BWX 2008-10-31 |
| XA05, XA09 | SPY, EFA, EEM | none |
| XA08 | 2: SPY, EFA (holds 1) | IEF, TLT, LQD 2008-01-31; EEM 2008-10-31; TIP 2009-06-30; GLD 2010-05-28; USO 2011-10-31; DBA 2012-07-31; FXY 2012-08-31; UUP 2012-09-28; HYG 2012-10-31; BWX 2013-04-30 |
| XA14 | the nine sector funds (8 past Novembers at D*) | none |

### R3. Timing

- **Monthly sleeves** (XA01, XA02, XA03, XA05, XA08, XA09, XA11, XA14, XA23).
  - Each decision is made after the close of month-end ME(m), from closes and series values up to and including that
    close. XA11 reads its series one session earlier (R5).
  - Each holding uses the lab's strict timing, as in H022 and H039: from the opening auction of the first session of
    month m+1 to the opening auction of the first session of month m+2. In segments: day[first session of m+1]
    through night[first session of m+2].
- **Calendar sleeves** (XA15, XA20). They read no price, and their calendar is known in advance. So a held session s
  carries the sleeve's weight in night[s] and day[s]. A run is bought in the closing auction of the session before
  its first held session and sold in the closing auction of its last held session, as in H023.
- A sleeve's weights are fractions of its share. Whatever its rule leaves unallocated is in T-bills, and so is its
  whole share before it is live.

### R4. Choice sets and ties

- A fund is in a sleeve's choice set at decision ME(m) only if it has a close at ME(m) and at every session the
  sleeve's rule names for that decision (its lookback, R5).
- Funds outside the choice set get weight 0 and do not count in N, the size of the choice set.
- **Third:** k = ceil(N / 3) funds.
- **Ties:** scores that are equal as stored floating-point numbers are ordered by ticker, alphabetically, with the
  earlier ticker first. This order settles every "highest" and every "lowest".

### R5. The eleven sleeves

**XA01, slow time-series momentum** (`ts_momentum`, 12 months).
- Funds: A+ plus QQQ and IWM (16).
- Lookback: closes at ME(m-12) and ME(m).
- Signal: x_i = XR_i(ME(m-12), ME(m)).
- Weight 1/N in each fund with x_i > 0 (strictly). Every other fund's 1/N is in T-bills.

**XA02, fast time-series momentum** (`ts_momentum`, 1 month). As XA01, with closes at ME(m-1) and ME(m), and
x_i = XR_i(ME(m-1), ME(m)).

**XA03, cross-asset relative momentum, 12-1** (`xs_momentum`, 12 months, skip 1, hold a third).
- Funds: A+ (14).
- Lookback: closes at ME(m-12), ME(m-1) and ME(m).
- Score: score_i = R_i(ME(m-12), ME(m-1)).
- Weight 1/k in each of the k = ceil(N / 3) highest scores. The sleeve is fully invested whenever it is live.

**XA05, country momentum** (`xs_momentum`, 12 months, skip 1, hold a third). Funds: SPY, EFA, EEM. With N = 3,
k = 1, so the sleeve puts 100% in the fund with the highest R_c(ME(m-12), ME(m-1)).

**XA08, five-year reversal** (`long_reversal`, 66 to 54 months, hold a third).
- Funds: A+ (14).
- Lookback: closes at ME(m-66) and ME(m).
- M_i = the simple mean of P_i over every session d with ME(m-66) <= d <= ME(m-54) at which fund i has a close. Both
  ends are included.
- Signal: v_i = ln(M_i / P_i(ME(m))).
- Weight 1/k in each of the k = ceil(N / 3) highest v. These are the funds furthest below their price of 4.5 to 5.5
  years earlier.

**XA09, equity yield** (`dividend_yield`, 12 months, hold 1).
- Funds: SPY, EFA, EEM.
- Lookback: the fund's first stored session is on or before ME(m-12), and it has a close at ME(m).
- Yield: y_c = D_c / C_c.
  - D_c is the sum of `dividend` over the sessions d with ME(m-12) < d <= ME(m). If there are none, D_c = 0.
  - C_c is `close` at ME(m): the raw close, not dividend-adjusted.
- The sleeve puts 100% in the fund with the highest y.
- Scale check. Both columns come from Yahoo on the same split-adjusted scale. The build checks this once, at every
  split in the `split` column of the three funds before 2022. A trailing yield that jumps by about the split ratio
  across a split means the scales differ. If the check fails, the build stops and reports a data fix. No rule
  changes.

**XA11, curve-slope timing** (`slope_timing`, IEF, T10Y3M, threshold 0, lag of 1 session).
- At ME(m), the rule reads T10Y3M at the session before ME(m), forward-filled from its last published value. FRED
  publishes a day's value after that day; this is H039's reading.
- If the reading is strictly above 0, the sleeve puts 100% in IEF for month m+1.
- Otherwise, or with no value, the sleeve is in T-bills.

**XA14, same-calendar-month seasonality** (`same_month_seasonality`, 20 years, at least 5, hold 3).
- Funds: the nine sector funds.
- The decision at ME(m) is for month m+1, which is calendar month k of year Y.
- For fund i and each year y from Y-20 to Y-1: r_i(k, y) = P_i(ME(k, y)) / P_i(the month-end before ME(k, y)) - 1,
  wherever both closes exist.
- score_i = the mean of the available r_i(k, y). A fund needs at least 5 of them to be in the choice set.
- The sleeve puts 1/3 in each of the three highest scores.

**XA15, November to April** (`halloween`).
- The sleeve holds SPY, EFA and EEM, 1/3 each, on every session from the first session of November to the last
  session of April. That is, it owns them from the close of the last session of October to the close of the last
  session of April.
- It is in T-bills from the close of the last session of April to the close of the last session of October.

**XA20, FOMC cycle, even weeks** (`fomc_cycle`, SPY, weeks 0, 2, 4, 6). This is H023's rule exactly.
- Announcement sessions: the `scheduled == 1` rows of `fomc_dates.csv`.
- Counts run on the whole XNYS calendar:
  - k(s) = the number of sessions from the latest announcement session at or before s to s. It is 0 on an
    announcement session.
  - j(s) = the number of sessions from s to the next announcement session after s. It is 1 on the session before
    one.
- Session s is held if j(s) = 1, or if k(s) is in {0 to 3, 9 to 13, 19 to 23, 29 to 33}.
- A held session puts 100% of the sleeve in SPY. Every other session is in T-bills.

**XA23, relative T-bill rate** (`bill_rate_timing`, SPY, 12 months). At ME(m), the sleeve puts 100% in SPY for month
m+1 if rf(ME(m)) is strictly below the mean of rf at ME(m-1) to ME(m-12). Otherwise it is in T-bills.

### R6. Equal-risk shares (fixed now)

share_s = (1 / vol_s) / (sum over sleeves of 1 / vol).

The volatilities are declared from what each sleeve holds when invested. This follows H041's precedent: they are not
scaled down for time in T-bills, and they are never measured on any sleeve's results.

| Sleeve | Holds when invested | Declared volatility | Source | Share |
|---|---|---|---|---|
| XA01 | an equal-weight mix of up to 16 asset-class funds | 11% | GMOM's 11.0% standard deviation (catalog, fact 3: a live long-only ETF portfolio picked by momentum and trend across asset classes; PRACTITIONER) | 10.4% |
| XA02 | the same | 11% | the same | 10.4% |
| XA03 | an equal-weight third of 14 asset-class funds | 11% | Faber's top 3 of 5 asset classes, volatility 11% (catalog, XA03; PRACTITIONER) | 10.4% |
| XA08 | an equal-weight third of 14 asset-class funds | 11% | as XA03: the same kind of portfolio | 10.4% |
| XA05 | one of SPY, EFA, EEM | 18% | T0, by analogy: SPY is about 15% (H041) and EFA and EEM are more volatile, so this uses the catalog's figure for narrow equity portfolios (XA14's row) | 6.4% |
| XA09 | one of SPY, EFA, EEM | 18% | as XA05 | 6.4% |
| XA14 | three of the nine sector funds | 18% | Faber's top 3 of 10 sectors, 18.38% (1928-2009), and FV's five sector ETFs, 17.6% (catalog, XA04; PRACTITIONER) | 6.4% |
| XA15 | SPY, EFA, EEM in thirds | 18% | as XA05 | 6.4% |
| XA11 | IEF | 6.5% | H041: 7-10 year Treasuries about 6.5% (T0) | 17.6% |
| XA20 | SPY | 15% | H041: the S&P 500's 15.3%, mid-1986 to 2015 (Bondarenko 2016 via CXO; T1) | 7.6% |
| XA23 | SPY | 15% | as XA20 | 7.6% |
| | | | | **100.0%** |

The exact shares are 10.413% (volatility 11%), 6.363% (18%), 17.622% (6.5%) and 7.636% (15%). The column rounds them
to one decimal; the engine uses the exact values.

### R7. Netting, the no-trade band and the cap

- **Target.** For each fund f and each segment g (night[t] or day[t]) of the window:
  T_f(g) = sum over sleeves of share_s x w_s,f(g). Each sleeve is long-only and at most fully invested, and the shares
  sum to 1, so the targets sum to at most 1.
- **Held weight.** Work through the segments in time order. Held weights are zero before day[S*].
  1. **Band.** If |T_f(g) - H_f(g-)| >= 0.0025 (0.25% of capital), then H_f(g) = T_f(g). Otherwise
     H_f(g) = H_f(g-). Here g- is the segment before g.
  2. **Cap.** If, after step 1, the held weights sum to more than 1, set H_f(g) = T_f(g) for every fund with
     H_f(g) > T_f(g). After this, every H_f(g) <= T_f(g), so the held weights sum to at most 1.
  3. The rest, 1 - (sum of H_f(g)), is in T-bills.
- **A skipped change is carried** as the old held weight. Nothing is queued or remembered. At every later segment
  the held weight is compared with the target in force then, so small changes that add up to the band are traded in
  full when they reach it.
- **Why 0.25%.**
  - The smallest whole decision any sleeve makes in one fund is one XA01 or XA02 slot: 10.4% x 1/16 = 0.65% of
    capital.
  - A band below that never blocks a sleeve's own decision by itself. It removes only bookkeeping changes: 1/N
    shifting by about 0.04% when a fund joins XA01 or XA02, and the remainders of netting.
  - The band is the same in every neighbour. In neighbour 2 the smallest slot is 5.9% x 1/16 = 0.37%, still above
    it.
- **Example** (mechanics only, not a claim about any real date). A fund is held at 0.694% of capital, by XA01 alone,
  with N = 15. A sixteenth fund joins XA01, so the first fund's target falls to 0.651%. The change (0.043%) is under
  the band, so the fund stays at 0.694%. Later XA01 drops the fund and its target is 0. The change (0.694%) is over
  the band, so the fund is sold to 0.

### R8. Costs

- **The 21 held funds:** the lab's convention, 1.5 basis points of traded value per side (0.5 spread + 1.0 slippage),
  charged on each change in held weight at the segment where it starts (CONVENTIONS).
- **USO, DBA, UUP, FXY, TIP, BWX:** 10 basis points per side (`added_fund_cost_bps`).
  - The catalog's spread notes give today's 30-day median quoted spreads as 0.05% for BWX and 0.01% for TIP.
  - The catalog found no spread for USO, DBA, UUP or FXY, and no historical spread series from 2007 onward for any of
    the six.
  - These funds began trading in 2006-2007, inside the window, when they were small and new.
  - 10 bp per side is half of an 18 bp full quoted spread plus the lab's 1 bp of slippage. That is more than three
    times BWX's spread today, and about seven times the cost charged for the 21 funds.
- The first position pays an entry cost. A position still open on 2021-12-31 pays no exit cost (CONVENTIONS).
- **G4** doubles every cost: 3 bp per side for the 21 funds and 20 bp for the six.

### R9. How it runs

- Everything is computed on one data panel. It starts at the earliest stored row of every series the stack reads, as
  `build_panel` makes it before `panel_for` cuts it, and it carries T10Y3M as a data-only column (as in H039).
- The signals read only this panel, never the cache a second time. That way G0's scramble test scrambles exactly the
  history the signals use.
- The held weights of R7 are run through the engine on S* to 2021-12-31, at R8's costs. They are zero before S*.
  Twins, gates, slices and neighbours are all computed on that window.
- No smoke run, and no data run of any kind, has been made for this card.

## When each input is known

- Month-end adjusted and raw closes, dividends with ex-dates up to ME(m), and ^IRX are known at the close of ME(m).
  Orders go to the next opening auction (strict timing).
- T10Y3M: FRED publishes a day's value after that day, so XA11 reads the value of the session before ME(m).
- The FOMC calendar is published about a year ahead (`fomc_dates.README.md`; the 2027 dates were in the file on
  2026-11-21). XA20 reads no price.
- XA15's months are fixed. The shares, band and costs are fixed by this card.

## Baseline parameters and why

- **The eleven sleeves:** PLAN section 4's inclusion rule, applied exactly. Nothing is chosen.
- **Each sleeve's lookback, funds and holding rule:** the long-only definition in the catalog's YAML, which follows
  its sources:

  | Sleeve | Parameter | Source |
  |---|---|---|
  | XA01, XA02 | 12-month and 1-month trend | Moskowitz-Ooi-Pedersen; Hurst-Ooi-Pedersen |
  | XA03, XA05 | 12-1 month relative momentum | Asness-Moskowitz-Pedersen; Faber |
  | XA08 | 4.5 to 5.5 year reversal | Asness-Moskowitz-Pedersen |
  | XA09 | 12-month trailing yield | the trailing D/P ranking in Koijen-Moskowitz-Pedersen-Vrugt |
  | XA11 | sign of the 10-year minus 3-month spread | KMPV's time-series carry |
  | XA14 | up to 20 years of the same calendar month | Keloharju-Linnainmaa-Nyberg |
  | XA15 | November to April | Andrade-Chhaochharia-Fuerst |
  | XA20 | weeks 0, 2, 4, 6 | Cieslak-Morse-Vissing-Jorgensen |
  | XA23 | 12-month mean of the bill rate | Campbell, via Goyal-Welch-Zafirov |

  Where a definition left a gap, see "Choices made in writing this card" below.
- **Shares:** equal risk at declared volatilities (R6), H041's method. Equal capital is neighbour 1.
- **Band:** 0.25%, below the smallest whole sleeve decision (R7).
- **Costs:** R8.
- **Window:** from the first month-end at which every sleeve is live, after the trading start that BWX allows, to the
  last pre-lockbox day.
- **post_publication_from 2017-01-01:** the first day after the latest own-sample end among the sleeves' sources. In
  the catalog's "own sample" column, Hurst-Ooi-Pedersen runs to 2016 (XA01, XA02) and Cieslak et al. covers 1994-2016
  (XA20). Every other sleeve's own sample ends earlier. G6 reads 2017-2021.

## Coin-flip twin

The generic one, as in H041. The twin takes the stack's whole held-weight pattern across all its funds, after
netting and the band, and shifts it in time as one block by a random number of sessions. The runner makes 2,000 such
twins over the scored window.

A twin keeps the mix, the exposure, the turnover and the costs; only the timing moves. So G3 asks whether the stack
holds the right funds at the right times, not whether a diversified mix pays. Diversification alone cannot pass it.

## Neighbours (four, declared now)

All four are scored on the baseline's window, and each changes one thing:
1. **Equal capital instead of equal risk:** each sleeve gets 1/11 (9.1%).
2. **Adding the CONTESTED signals whose data is held:** XA04, XA06, XA07, XA13, XA16, XA21, XA22, XA24 and XA25.
   - That makes nine more sleeves, twenty in all, with shares by R6: about 5.9% at 11%, 3.6% at 18%, 10.0% at 6.5%
     and 4.3% at 15%.
   - Left out: XA12 (FRED's BAA10Y is not held); XA18 (it is H007's rule, and H007's lockbox has been opened, so the
     inclusion rule's exclusion applies); and XA17 (DEAD).
   - Their rules are listed below.
3. **Monthly rebalancing only:** held weights change only at the opening auction of the first session of each month.
   - For month m+1, every sleeve contributes the weight its own rule gives on day[first session of m+1], held from
     that segment through night[first session of m+2].
   - This changes nothing for the monthly sleeves.
   - XA20 holds SPY for the whole month if the month's first session is in an even week.
   - XA15 holds from the first open of November to the first open of May.
   - The band applies at these rebalances only.
4. **Without the six added ETFs:** `added_funds` is empty. XA01 and XA02 use SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD,
   HYG and GLD (10 funds), and XA03 and XA08 use the eight funds of A. Shares are unchanged.

Neighbour 2's sleeves. R1 to R4 apply, and each is monthly unless stated otherwise:

- **XA04, sector momentum, 6 months** (`xs_momentum`, months 6, skip 0, hold 3). The nine sector funds, with score
  R_i(ME(m-6), ME(m)). The sleeve puts 1/3 in each of the three highest. Volatility 18%, as XA14.
- **XA06, Treasury-curve momentum, risk-neutral** (`curve_momentum_tilt`). SHY, IEF and TLT. All three need 253
  closes up to ME(m) and a close at ME(m-12); otherwise the sleeve is in T-bills.
  - sigma_j = the sample standard deviation (n-1) of the 252 daily returns ending at ME(m), x sqrt(252).
  - z_j = XR_j(ME(m-12), ME(m)) / sigma_j.
  - Start at 1/3 each, then move 1/6 from the fund with the lowest z to the fund with the highest (R4's order for
    ties).
  - Let S be the sample covariance (n-1) of the same returns x 252, b the equal weights and t the tilted ones. Then
    scale = min(1, sqrt(b'Sb) / sqrt(t'St)).
  - Weights are scale x t, and the rest is in T-bills.
  - Volatility 6.5%: H041's Treasury figure, for the sleeve's middle fund, IEF (T0).
- **XA07, bond trend as an equity filter** (`bond_trend_filter`). 100% SPY for month m+1 if both
  XR_SPY(ME(m-12), ME(m)) > 0 and XR_IEF(ME(m-12), ME(m)) > 0. Otherwise T-bills. Volatility 15%.
- **XA13, low beta, sector version** (`low_beta`). The nine sector funds, with
  beta_i = cov(r_i, r_SPY) / var(r_SPY) over the 252 daily returns ending at ME(m), both with n-1.
  - The sleeve puts 1/3 in each of the three lowest betas. Ties follow R4's order, with the earlier ticker counting
    as lower.
  - Volatility 15% (T0: a low-beta sector basket, taken as no more volatile than SPY).
- **XA16, volatility-managed exposure** (`vol_managed`). SPY, QQQ, IWM, EFA, EEM, HYG and LQD, with one 1/7 slot
  each.
  - RV_i(m) = (252 / n) x the sum of r_i(t)^2 over the n sessions of month m.
  - c_i(m) = the median of RV_i over every complete month of the fund's history, up to and including m.
  - Slot weight = min(1, c_i(m) / RV_i(m)), or 1 if RV_i(m) = 0. The rest of the slot is in T-bills.
  - A fund without a close at ME(m-1) and at every session of month m holds T-bills in its slot.
  - Volatility 15% (T0).
- **XA21, pre-holiday sessions** (`pre_holiday`, calendar). SPY, QQQ, IWM and DIA, 1/4 each, on the last session
  before each NYSE holiday.
  - It holds that session's night and day segments: bought at the close two sessions before the holiday, sold at
    the close of the session before it.
  - A holiday is a weekday that is not an XNYS session. The exceptions are 2012-10-29 and 2012-10-30, the Hurricane
    Sandy closures, which were announced after the rule would have had to buy.
  - Volatility 15%.
- **XA22, VIX level** (`vix_timing`). VIX `close`, forward-filled over sessions. 100% SPY for month m+1 if VIX at
  ME(m) is strictly above the median of VIX at the 252 sessions before ME(m). Otherwise T-bills. Volatility 15%.
- **XA24, one-month sector momentum** (`xs_momentum`, months 1, skip 0, hold 3). Score R_i(ME(m-1), ME(m)); the
  sleeve holds the three highest. Volatility 18%.
- **XA25, LQD's last month** (`lead_timing`). 100% SPY for month m+1 if R_LQD(ME(m-1), ME(m)) > 0. Otherwise T-bills.
  Volatility 15%.

## Expected activity (from the rules; no data looked at)

These are rough figures, from the author's reading of the rules:
- **Trading sessions:** about 12 month starts, about 50 to 60 XA20 switches (H023 counted 26 to 32 held runs a year),
  and XA15's two switches. That is roughly 60 to 75 sessions a year with a trade.
- **Turnover:**
  - XA20 alone moves 7.6% of capital about 50 to 60 times a year, about 4 to 5 times capital.
  - The monthly sleeves add perhaps 2 to 4 times capital.
  - In all, roughly 6 to 9 times capital a year, counting both directions.
  - That costs about 0.1% to 0.15% a year at 1.5 bp, plus a few hundredths of a percent for the six funds' 10 bp.
- **Trades** (runs of non-zero weight in a fund, as CONVENTIONS defines them):
  - SPY, EFA, EEM and IEF are held by several sleeves and seldom reach zero.
  - The sector funds enter and leave often. Only XA14 holds them, and its top three changes most months because the
    calendar month changes.
  - So do the asset-class funds held only by XA01, XA02, XA03 and XA08.
  - Roughly 50 to 100 trades a year, so G1's 60 trades come in the first year or two. Its 10 years come from the
    window's 14.2.
- **Exposure:** roughly 70% to 85% invested on average, with the rest in T-bills.

## Costs, capacity, data

- **Costs:** R8.
- **Capacity:** not binding at the lab's paper scale. The six added funds are the thinnest, and each holds at most a
  few percent of the stack.
- **Data held on 2026-12-12:** the 27 funds' daily files (the six funds' checksums are in `DATA.md`), `T10Y3M`,
  `^IRX`, `VIX` (neighbour 2) and `fomc_dates.csv`.
- **Data not held:** FRED's DGS1 to DGS30 (XA10) and BAA10Y (XA12).

## Why it may fail

- **It is mostly diversification**, and its twins share that (H041: t 4.35, twins p 0.71). The closest live product,
  GMOM, did not beat its category.
- **Decay and the missing short leg.**
  - Ten of the eleven sleeves are WEAKENED.
  - The published premia are mostly long-short, levered and gross; long-only keeps part of them at best.
  - Country-ETF momentum turned negative after 2008/09 in the one ETF test found (Du 2024).
  - Value and reversal at the index level declined most (Zaremba et al.).
- **Few independent bets.**
  - XA01, XA02 and XA03 are trend and momentum on overlapping funds.
  - XA05, XA09 and XA15 choose among three equity funds; SPY's correlation is 0.87 with EFA and 0.76 with EEM.
  - XA20 and XA23 both time SPY.
  - BWX moves largely with the dollar (-0.86 with UUP), so it adds little next to UUP.
- **Known relatives.** Six sleeves are relatives of single rules the lab rejected (listed above), and 2007-2021 is the
  data those cards were judged on. Nothing here was set from their results, but this window is not fresh for them.
  The lockbox look and the forward test are the real checks.
- **The kept gates can still fail it.**
  - G9 (the deflated Sharpe ratio) counts the trials in its family, and a Sharpe near GMOM's 0.47 may not clear it.
  - G5 limits any one year to 40% of the profit, and the window opens with 2008.
  - G7 needs all four neighbours positive.
- **Fund mechanics.**
  - Commodity-futures funds pay roll costs, and currency funds pay the rate differential. Both are in their prices;
    the catalog did not research them.
  - USO had five daily moves above 15% in March and April 2020, and a 1-for-8 split (`DATA.md`).
  - The six funds' early spreads are an assumption (R8).
- **XA09 depends on Yahoo's dividend records** being complete and on the same scale as the closes (R5's check).

## Tombstone

- **Judged once, as one card, under v2.**
  - H041's tombstone ("a stack can only be promoted if every component it holds has passed on its own") is dropped
    for a stack whose parts and weights were fixed by a written rule before any result (RULES-V2, item 7).
  - The counted run waits until the fresh noise tests (funds, stocks and stacks) each pass at most 5% of no-edge
    strategies. If any test does not, the card waits for the owner. It is not judged under the old rules instead.
- **If it fails any gate:** it is REJECTED and written up, and Stack 1 stops. No second public-signal fund stack is
  built to find one that passes (PLAN, step 6). No sleeve, share, band or cost is changed after a result. A changed
  rule is a new card with a new id and its own counted trial.
- **If it passes, these steps follow in order:**
  1. An independent audit of the run.
  2. One lockbox look (2022-01-01 onward), only on the owner's yes.
  3. The red-team memo.
  4. Only then shadow, followed by paper on the owner's word.

  It would be the lab's one stack bot (PLAN, section 6).
- **In shadow:** the kill rules from the bootstrap apply. It is reviewed if it trails its coin-flip twins for twelve
  months running.

## Choices made in writing this card

Where the catalog or the brief left something open, this card takes the simplest reading that matches the cited
paper. No choice was made by looking at data or results.

1. **Signals read each fund's history from its own first stored session, before the trading start if need be.**
   - The stack trades and is scored only from BWX's first session (2007-10-11), as the brief says.
   - The catalog's notation reads each fund's own history: "A fund enters a ranking only once it has the history the
     signal needs." For XA08 it says "GLD from about 2010, HYG from about 2012 on this definition", and those dates
     come from those funds' own first sessions.
   - This is also the only reading under which "a fund joins a sleeve's choice set only once its own lookback is
     filled" differs from fund to fund.
   - Read the other way, with lookbacks filled after 2007-10-11, XA08's 66 months would first be filled at
     2013-04-30. The scored window would be 2013-05-01 to 2021-12-31, about 8.7 years, and G1 (at least 10 years,
     kept by v2) would fail by construction.
   - This is arithmetic on the stored first dates, not a result. H041 filled its warm-ups inside its window; its
     longest was 10 months.
2. **All six added funds extend the asset-class set of XA01, XA02, XA03 and XA08.**
   - The catalog says the extra ETFs add "more breadth for XA01-XA05, XA08, XA13". XA03's instruments read "plus any
     added commodity or currency funds".
   - TIP and BWX are included too: they are the catalog's "one or two funds per asset class" for two new classes
     (inflation-linked and foreign government bonds), and the owner approved the download to widen the stack.
   - XA05 and XA09 stay on SPY, EFA and EEM, because none of the six is a country equity fund.
   - XA15 uses SPY, EFA and EEM; the definition's optional QQQ, IWM and DIA are left out.
   - XA14 uses the nine sector funds, the set its definition names first.
3. **Excess returns use the lab's cash accrual** (actual/360 on the previous session's ^IRX, floored at zero), not
   the catalog's 1/252 approximation. So "excess" means the same in the signals as in the engine.
4. **N counts only the funds in the choice set.** A fund without its lookback is neither held nor reserved a 1/N
   slot.
5. **A third is ceil(N / 3)**, the catalog's words for XA03. It applies to XA03, XA05 and XA08. For the nine sector
   funds, "the top 3" is the same thing.
6. **Ties are broken by ticker, alphabetically.** Exact ties of real-valued scores should not occur; a fixed order
   makes the rule deterministic.
7. **A ranking sleeve needs at least two funds** to be live, because with one fund there is no choice. This does not
   move D*: every ranking sleeve has two or more funds at 2007-10-31.
8. **XA08 averages adjusted closes over the whole stretch from ME(m-66) to ME(m-54), both ends included**, as written
   ("over sessions from ME(m-66) to ME(m-54)"). It uses adjusted closes because P is the adjusted close throughout
   the catalog.
9. **XA09** takes ex-dates in (ME(m-12), ME(m)]. The fund must have existed for the whole 12 months. The `close`
   column serves as the raw close, as the brief says. R5's scale check applies.
10. **XA11 reads T10Y3M one session before the month-end.** This is H039's reading of FRED's publication lag, for the
    same rule. The catalog says "at ME(m)", but in live trading that value is not yet published at the next open.
11. **XA14** uses years Y-20 to Y-1 (the last 20 complete instances of the month) and month-end-to-month-end returns
    on adjusted closes. It needs at least 5 years and holds the three highest.
12. **XA15** holds equal thirds, owned close to close as the catalog's definition says. That needs no price, because
    the dates are fixed (H023's convention for calendar positions).
13. **XA20 is H023's coded rule**: counts in sessions, scheduled rows only, the whole calendar. The catalog asks for
    the day count "to be checked against Cieslak et al." H023 took its session count from a digest (UNVERIFIED in the
    paper). This card keeps H023's count rather than invent a third one.
14. **XA23 uses the lab's rate series** (rf, floored and forward-filled), as H035's T-bill member did. It uses
    **strictly below** the mean, the catalog's word; H035 used "at or below". An equal value means T-bills.
15. **Monthly sleeves trade at the next opening auction**, the lab's strict timing (H022, H039). The catalog's
    default, the next session's close, yields to its own "unless the lab's conventions say otherwise".
16. **The declared volatilities are those of the holding when invested**, not reduced for time in T-bills. H041
    declared SPY's 15% for a rule that is out of the market part of the time.
    - The 11% and 18% figures come from published portfolio figures in the catalog.
    - The 18% for the SPY, EFA and EEM sleeves is the author's figure, by analogy (T0), because the lab's notes give no
      volatility for EFA or EEM.
17. **The band is 0.25% of capital per fund, symmetric, with R7's cap.** It is derived from the stack's smallest whole
    decision (0.65%), not from data. The cap trades the skipped reductions only when the band alone would take the
    book above 100%.
18. **The six added funds cost 10 bp per side** (R8).
19. **The benchmarks are SPY and IEF only.** The runner takes benchmarks as cached symbols (`runner.benchmark_excess`),
    and an equal-weight hold of the universe is not one. Under v2, G8 is reported only.
20. **post_publication_from is 2017-01-01** (see "Baseline parameters and why"). For a stack of eleven sources it is
    the latest own-sample end, so G6 reads only years after every sleeve's own sample.
21. **Every neighbour is scored on the baseline's window**, so G7 compares like with like. Without the six funds
    (neighbour 4), trading could start at HYG's first session (2007-04-11). It does not.
22. **Neighbour 2's readings.**
    - XA13 is the sector version. It is the one the definition gives first, and it matches Asness-Frazzini-Pedersen's
      industry BAB; the cross-asset version turns into a bond holding.
    - XA21 holds the four US equity funds its instruments name, in equal parts, and leaves out the Sandy closures.
    - XA16 gives each fund an equal slot and takes the expanding median through month m, which is known at ME(m).
    - XA06 and XA13 use sample (n-1) statistics.
    - XA22's "previous 252 sessions" leave out ME(m).
23. **Neighbour 3's "month-end state"** is the state a sleeve's rule gives for the first session of the next month.
    So XA15 still owns November to April.
