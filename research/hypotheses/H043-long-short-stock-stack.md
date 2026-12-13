---
id: H043
title: 'Stack 2: a fixed long-short, beta-neutral stack of six published stock signals and three new ones on the monthly top 200'
family: forecast_combination
status: CARD
novelty: intersection
engine: stocks_ls
strategy: ls_stock_stack
universe: top200
params:
  universe: top200
  history_from: '2016-01-04'
  weighting: equal_capital
  shares: {SP06: '1/9', SP11: '1/9', SP12: '1/9', SP19: '1/9', SP27: '1/9', SE05: '1/9', N1: '1/9', N2: '1/9', N3: '1/9'}
  legs: {split: fifths, size: 'ceil(N/5) a side', min_choice_set: 50, ties: key, weights: equal_within_leg}
  sizing: beta_neutral
  beta: {sessions: 252, min_sessions: 168, market: SPY, regression: 'OLS of daily excess returns, with intercept', shrink: '0.6 x OLS + 0.4', floor: 0.1}
  band: 0.0002
  cap: 'if gross > 1 after the band, held = target for every key with |held| > |target|'
  costs:
    trade_per_side: 'max(0.15 bp, rest half-spread for the key''s year or the nearest sampled year, the earlier on a tie) + 0.35 bp (conventions 1.4)'
    spread_table: 'data/reference/sp500/half_spread_bps_stocks.json cut to years up to 2021 (half_spread_bps_stocks.to2021.json)'
    open_rule: rest_like_close
    no_measured_value: 'half a cent over the open price, as the half-spread'
    borrow_fee_annual: 0.01
    short_proceeds_interest: none
    accrual: 'calendar days / 360, in night segments'
    sec_rule_201: 0.10
    easy_to_borrow: all
    g4: {trading: 2.0, borrow_fee: 2.0, bill_charge: 1.0}
  sleeves:
  - {id: SP06, label: 'frog in the pan', rule: frog_in_the_pan, rebalance: monthly, past_return: 'sessions d-252 to d-21', min_formation_returns: 154, first_stage: 'min(2 x leg, floor(N/2)) by past return', legs: 'lowest information discreteness within each first stage'}
  - {id: SP11, label: 'industry-adjusted one-month reversal', rule: sector_adjusted_reversal, rebalance: monthly, window: calendar_month, sector: panel_sector_on_decision_session, long: 'lowest return against the sector fund'}
  - {id: SP12, label: 'residual reversal', rule: residual_reversal, rebalance: monthly, regression_sessions: 252, regressors: [SPY, sector_fund], residual_window: calendar_month, scale: 'window residual sd x sqrt(n)', long: 'lowest scaled residual'}
  - {id: SP19, label: 'low total volatility', rule: low_total_volatility, rebalance: monthly, window: calendar_month, long: 'lowest daily standard deviation'}
  - {id: SP27, label: 'high-volume return premium', rule: volume_shock, rebalance: monthly, formation_sessions: 5, reference_sessions: 245, volume: split_adjusted_shares, long: 'highest shock'}
  - {id: SE05, label: 'dividend month', rule: dividend_month_excess_yield, rebalance: monthly, lag_months: [3, 6, 9, 12], trailing_months: 12, long: 'highest (predicted dividend - trailing dividends / 12) / price'}
  - {id: N1, label: 'cross-asset catch-up', rule: cross_asset_catch_up, rebalance: monthly, regression_sessions: 252, regressors: [SPY, IEF, HYG, GLD, USO, UUP], scored_funds: [IEF, HYG, GLD, USO, UUP], long: 'highest predicted catch-up'}
  - {id: N2, label: 'sector-ETF flow reversal', rule: sector_flow_reversal, rebalance: weekly, funds: [XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY], volume_weeks: 26, pressure: 1.25, min_side: 10, hold_weeks: 1}
  - {id: N3, label: 'attention fade', rule: rank_climb_fade, rebalance: monthly, rank_change: 'rank(m-2), or 201 if not on that month''s list, minus rank(m+1)', long: 'biggest fall in rank', short: 'biggest climb in rank'}
  twins: {kind: spell_preserving_swap, n: 200, seed: [43, 0]}
  stack_noise_test: {chance_stacks: 200, twins_each: 200, seeds: {stacks: [43, 1], twins: [43, 2]}, max_pass_share: 0.05}
'null': custom
t_hurdle: 3.0
gates: v2
benchmarks:
- SPY
post_publication_from: '2017-02-01'
scored_pre_lockbox: ['2017-02-01', '2021-12-31']
scored_lockbox: ['2022-01-03', '2026-11-27']
replication_universe: ranks201-400
neighbors:
- label: 'equal risk: each sleeve''s share by the inverse of its trailing 12-month realized volatility, measured on its own past returns'
  params:
    weighting: equal_risk_trailing
- label: 'terciles instead of quintiles'
  params:
    legs: {split: thirds, size: 'ceil(N/3) a side', min_choice_set: 50, ties: key, weights: equal_within_leg}
- label: 'dollar-neutral legs (0.5 long and 0.5 short) instead of beta-neutral'
  params:
    sizing: dollar_neutral
- label: 'the six published sleeves only (N1, N2 and N3 left out; 1/6 each)'
  params:
    sleeves_used: [SP06, SP11, SP12, SP19, SP27, SE05]
sources:
- research/drafts/stack-2/APPROVED.md (the owner's words of 2026-12-12; the weekly cap)
- the lead's brief of 2026-12-12 (design decisions 1 to 11) and its change of the same day (criterion (f); SE04 and SE12 out; the shadow bot), relayed with the owner's answer "Yes, drop them"
- the lead's decisions of 2026-12-12 on the card writer's notes, before any data run (costs by conventions 1.4; criterion (g); N3's rank 201; (f) for USO and UUP; beta-neutral sizing confirmed)
- research/drafts/stack-1/PLAN.md and RULES-V2.md (the stacking programme; gates v2)
- research/papers/2026-12-12-stack-catalog-stock-price-signals.md (SP01 to SP35, verdicts, the Part 8 clusters)
- research/papers/2026-12-12-stack-catalog-stock-events-and-composites.md (SE01 to SE15, their families; Part B on composites)
- research/papers/2026-11-29-lead-lag-among-the-funds.md (N1's evidence and its re-tests)
- research/papers/2026-11-28-conditional-and-relative-value-reversal.md and 2026-12-11-strongest-untested-long-only-effects.md (N2's evidence; SP27's)
- research/papers/2026-11-28-who-profits-from-trading-often.md and 2026-11-29-what-lasts-in-single-stocks.md (N3's evidence; volume effects)
- research/papers/2026-11-29-stocks-against-their-peers.md (ETFs and hedging; diffusion in large stocks)
- research/papers/2026-11-29-dated-demand-in-single-stocks.md (SE05's predicted dividend months)
- research/audits/h042-build-review.md (SHOULD FIX 1 and its Resolution, which keep chance stacks in the real stack's holding pattern)
- research/drafts/stock-gates/APPROVED.md and qlab/research/gates.py (the stock G1 and G5; the halves for a 2017 start)
- research/CONVENTIONS-STOCKS.md (version 1.7) and research/CONVENTIONS.md (cash accrual)
- qlab/research/stock_runner.py (pre_lockbox_spreads and stock_costs, the conventions 1.4 charge on spreads cut to 2021)
- data/reference/sp500/half_spread_bps_stocks.json, half_spread_bps_ranks201-400.json (replication look only), top200.csv
- research/hypotheses H042 (template), H037 (the stock-card precedent; its count of earnings windows, positions only)
memory_checked: [H042, H041, H040, H037, H014, D01, D02, D03, D04, D05, D06, D07, D08, D09, R001, R002, R003, R004, E001, B001, B008, W003, W004, H004, H007, H009, H018, H020, H022, H026, H030, H035, H036, L06, L09, L10, L13, league-4]
drafted: '2026-12-12'
registered: '2026-12-12'
---

## Why this card exists

On 2026-12-12, after Stack 1 (H042) was rejected, the owner wrote (`research/drafts/stack-2/APPROVED.md`, quoted
exactly):

> Go long-short. I approve long-short in paper research (PROJECT_STATUS Needs you 00g). Plan Stack 2 as a long-short
> stack: long the top picks, short the bottom picks, so the test measures whether the signals know anything rather
> than just being invested.

His rules for it, from the same file:
- "Use only data we already have. Ask me before any download."
- "Include genuinely new ideas of your own, not only published signals, but fix all of them on the card before
  running anything."
- "If it fails, write it up and stop. No tweaking until something passes."
- "Paper only. Don't touch D09, the options bot, the fund bots or any schedule. No push without my yes."

Later the same day the lead asked him: "Drop the two SEC-based signals so the bot needs no new daily download?" His
answer: "Yes, drop them". He also wants the card's frozen rules to run live as a shadow bot whatever the counted run
says. Both were relayed by the lead. They are written in as criterion (f) of the inclusion rule and as the section
"The shadow bot".

The lead fixed the design before this card was drafted: the universe, the inclusion rule, the three new ideas, the
sizing, the stack, the timing, the costs, the gates, the twins, the neighbours and the tombstone.

**The lead's decisions on the card writer's notes** (`research/drafts/stack-2/CARD-NOTES.md`), the same day and before
any data run:
- Every trade is costed by conventions 1.4, the owner's standing choice of 2026-11-29. The brief had named the
  opening-auction table.
- A new inclusion criterion, (g) "tradeable at opening auctions", takes SP15 out. That leaves nine sleeves at 1/9
  each.
- N3 counts a stock that was not on the list three months earlier as rank 201.
- Criterion (f) passes USO and UUP for N1.
- The beta-neutral sizing is the lead's (Choice 35).

All are written in below.

**Weekly cap.** H043 takes one of next week's six card slots, on the owner's "Yes, start now" (APPROVED.md). The
sprint of 2026-12-19 may start at most five new cards.

**What is different from H041 and H042.** Both were long-only fund stacks. Their steadiness came from being
invested, and their twins (the same mix held at other times) matched them (H041 twins p 0.71; H042 twins p 0.42,
`research/memory/lessons.yaml`). Here every sleeve is long-short and beta-neutral, so being invested earns nothing
by construction. The twins hold random stocks in exactly the real pattern, so only the choice of stocks is tested.

## The inclusion rule, applied mechanically

The rule, written before any result. Decision 2 is the lead's; criterion (f) is the owner's change of the same day;
criterion (g) is the lead's, added the same day after the card writer's notes:
- **(a)** Every signal rated ALIVE whose data the lab holds is a candidate.
- **(b)** A WEAKENED signal is a candidate only if no member of its cluster qualifies under (a).
  - Price signals use the clusters of the price catalog's Part 8.
  - Event signals use the event catalog's own grouping, its `family` field.
- **(c)** CONTESTED and DEAD signals are out.
- **(d) Time.** A signal is out if its first full value needs more than about 13 months of the lab's data, that is,
  if it cannot give its first decision by the end of January 2017.
- **(e) Breadth.** A signal is out if, at most of its decisions, it cannot fill legs of at least 10 stocks a side.
- **(f) Live data.** A signal is in only if every input it reads is held for 2016-2021 AND is kept current by feeds
  the lab's running bots already use, with no new daily download. Those feeds are:
  - Alpaca daily stock and ETF bars, with corporate actions derived from adjusted closes;
  - the lab's stored ^IRX, VIX and fund files;
  - the monthly top-200 list.

  Signals that read SEC filings (`qlab/stocks/news.py`, `data/reference/sec/`) fail (f).
- **(g) Tradeable at opening auctions.** The stack trades only at opening auctions and holds round the clock. So a
  signal whose published edge is measured only within the trading day (open to close), or only overnight, is out.

**Reading.**
- (a) to (c) make a signal a candidate. "Qualifies under (a)" in (b) is read as written: ALIVE, with data held.
- (d) to (g) then apply to every candidate.
- Read the other way, with (b) applied after (d) to (g), one outcome changes: SP16 (note 5).

The table covers every ALIVE and WEAKENED signal of the two catalogs. The three new ideas are fixed by the lead's
brief; the last three rows check them against (d) to (g). The dates in column (d) are computed from the stored first
dates: stock prices from 2016-01-04, the first universe month 2016-04. They are checks for the tester, not
parameters. The beta that sizes every leg (R5) needs 252 sessions, so every monthly sleeve's first live decision is
2017-01-31. N2's is 2017-01-06.

| Id | Signal | Verdict | Cluster | (a) to (c) | (d) first full value | (e) 10 a side at most decisions | (f) live data | (g) tradeable at the open | Result |
|---|---|---|---|---|---|---|---|---|---|
| SP03 | Residual momentum | ALIVE | momentum | candidate (a) | about 2019 (36-month regressions): **fails** | - | passes | passes | **out (d)** |
| SP06 | Frog in the pan | ALIVE | momentum | candidate (a) | 2017-01-31 (12-1 window) | passes (monthly ranking of about 150-200) | passes | passes | **in** |
| SP11 | Industry-adjusted one-month reversal | ALIVE | short-term reversal | candidate (a) | about 2016-05 (first sector map) | passes | passes | passes | **in** |
| SP12 | Residual reversal | ALIVE | short-term reversal | candidate (a) | 2017-01-31 (252-session regression) | passes | passes | passes | **in** |
| SP15 | Intraday-return persistence | ALIVE | night and day | candidate (a) | 2016-03-31 | passes | passes | **fails**: edge measured open to close only (note 5) | **out (g)** |
| SP19 | Low total volatility | ALIVE | low-risk and lottery | candidate (a) | 2016-03-31 | passes | passes | passes | **in** |
| SP01 | Price momentum, 12-1 | WEAKENED | momentum | not (b): SP03 and SP06 qualify | - | - | passes | passes | **out (b)** |
| SP07 | Nearness to the 52-week high | WEAKENED | momentum | not (b) | - | - | passes | passes | **out (b)** |
| SP09 | One-week reversal | WEAKENED | short-term reversal | not (b): SP11 and SP12 qualify | - | - | passes | passes | **out (b)** |
| SP10 | One-month reversal | WEAKENED | short-term reversal | not (b) | - | - | passes | passes | **out (b)** |
| SP14 | Overnight-return persistence | WEAKENED | night and day | not (b): SP15 qualifies under (a) | - | - | passes | **fails**: edge measured overnight only | **out (b)** (and (g)) |
| SP16 | Tug-of-war intensity | WEAKENED | night and day | not (b): SP15 qualifies under (a) | - | - | passes | passes (next months' returns) | **out (b)** (note 5) |
| SP27 | High-volume return premium | WEAKENED | none of the seven (Part 8: it "sits between the volume and night clusters") | candidate (b): no cluster member qualifies | 2016-12-30 (5 + 245 sessions) | passes | passes | passes (Choice 14) | **in** |
| SE04 | Late against predicted earnings date | ALIVE | event_risk_premium | candidate (a) | about 2016-10 (8-K file from 2015-10-01) | **fails** (note 1) | **fails**: 8-K item 2.02 | passes | **out (e), (f)** |
| SE05 | Dividend month | ALIVE | dividend_demand | candidate (a) | 2016-12-30 (12 months of dividends) | passes (about a quarter of the top 200 is in a predicted dividend month) | passes: dividends from adjusted closes | passes | **in** |
| SE08 | Dividend omissions | ALIVE | payout_signal | candidate (a) | - | **fails**: rare in the top 200 (catalog) | passes | passes | **out (e)** |
| SE12 | 8-K filing intensity | ALIVE | filing_event | candidate (a) | about 2016-09 for a 12-month count | passes | **fails**: 8-K counts | passes | **out (f)** |
| SE13 | Late-filing notices | ALIVE | filing_event | candidate (a) | - | **fails**: 0-2 a year in the top 200 (catalog) | **fails**: SEC forms | passes | **out (e), (f)** |
| SE02 | Pre-announcement window | WEAKENED | event_risk_premium | not (b): SE04 qualifies under (a) | - | doubtful (note 2) | **fails**: predicted dates from 8-K item 2.02 | passes | **out (b), (f)** |
| SE06 | Ex-dividend day premium | WEAKENED | dividend_demand | not (b): SE05 qualifies | - | - | passes | passes | **out (b)** |
| SE07 | Dividend initiations | WEAKENED | payout_signal | not (b): SE08 qualifies under (a) | short lookback (dividends only from 2016) | **fails**: few initiations in the top 200 | passes | passes | **out (b)** (and (e)) |
| SE10 | S&P 500 additions and deletions | WEAKENED | rebalancing_flows (its only member) | candidate (b) | - | **fails** (note 3) | doubtful: the dated member list is not kept current (bank W003) | passes | **out (e)** |
| N1 | Cross-asset catch-up (new) | - | - | fixed by the lead | 2017-01-31 | passes | passes (note 4) | passes | **in** |
| N2 | Sector-ETF flow reversal (new) | - | - | fixed by the lead | 2017-01-06 (weekly) | by its own rule it is in cash unless it fills 10 a side | passes: the stored sector-fund files | passes | **in** |
| N3 | Attention fade (new) | - | - | fixed by the lead | 2016-06-30 | passes | passes: the top-200 list | passes | **in** |

Notes:
1. **SE04 fails (e) before (f).**
   - A firm is "late" only between a predicted date that passes and its report, which is a few sessions each time.
   - The top 200 make about 560 regular quarterly reports a year. H037's count of the same calendar, positions only,
     found 515 to 591 a year. They come in four seasons of about six weeks.
   - So on average only a few firms are late at once, and none are between seasons.
   - The early side (firms that report before their predicted date) is known only when the report arrives. The
     published effect sits in the days around that report.
   - So the sleeve cannot fill 10 stocks a side at most decisions. This corrects the lead's first reading, which
     counted SE04 in.
2. **SE02.** Its window holds stocks only in the run-up to earnings seasons. Read the other way round, (b) would
   make SE02 a candidate, because SE04 fails (e). It would then still fail (f).
3. **SE10.**
   - Few S&P 500 changes reach the top 200 within a month.
   - A deleted stock leaves the universe, so the long leg (deletions) could never enter.
   - The lab's member list has effective dates only.
4. **N1's live data.**
   - SPY, IEF, HYG and GLD are among the stored fund files.
   - The lead's decision: (f) passes USO and UUP. They are two more symbols on the Alpaca daily-bar feed the stock
     bot already uses, not a new source.
   - No running bot reads them today, and `qlab data refresh` does not refresh them. Their stored files (downloaded
     for H042) serve the run before the lockbox.
   - So the data change vendor between test and live: the run reads Yahoo's adjusted closes, and the shadow bot will
     read Alpaca's ETF bars. The bot's own spec adds a self-check that compares the two over the days they overlap.
5. **SP15 fails (g).**
   - Its published edge is in future open-to-close returns only (Lou, Polk and Skouras; the catalog's definition
     holds it open to close), and the night half tends to reverse it.
   - SP14, its overnight mirror, fails (g) too.
   - **The reading decides one outcome.** Read the other way, with (b) after (d) to (g), SP16 (tug-of-war intensity,
     WEAKENED) would become a candidate, because its cluster's only ALIVE member, SP15, fails (g).
     - SP16 would then pass (d), (e) and (f). It would pass (g) too, since the catalog reports its edge as monthly
       returns.
     - Under the reading the lead accepted (Choice 1), SP15 still qualifies under (a), so SP16 stays out by (b).

**Out by (c):**
- CONTESTED: SP02, SP04, SP05, SP08, SP13, SP17, SP18, SP20 to SP24, SP29 to SP35, SE01, SE11, SE14, SE15.
- DEAD: SP25, SP26, SP28, SE03, SE09.

**Result: nine sleeves.**
- Six published: SP06, SP11, SP12, SP19, SP27, SE05.
- Three new: N1, N2, N3.
- Equal capital, 1/9 each.

No sleeve is event-driven: SE04 and SE12, the event and filing sleeves, are out.

## Originality and the graveyard

- **Novelty: intersection.** Six published stock signals and three new ones go into one fixed long-short combination.
- **Each published sleeve is also a transplant.** It moves into a monthly, beta-neutral, long-short book on the
  lab's top 200. It is scored over 2017-2021, which lies after every source's sample. So it measures what remains of
  each published effect after decay.
- **The new ideas:**
  - **N1 (intersection and transplant).** The lead-lag literature's slow diffusion of news (industries leading the
    market, oil leading stocks, linked industries) moves to single stocks, through each stock's own exposure to five
    non-equity funds.
  - **N2 (conditional refinement and transplant).** Brown, Davies and Ringgenberg's ETF-flow reversal moves from the
    fund to the stocks inside it. The lab cannot see flows, so the sector fund's volume shock stands in for them, and
    the sleeve acts only in pressured weeks.
  - **N3 (transplant).** Attention-driven overshoot is measured by a three-month climb in the lab's own dollar-volume
    rank.
- **Registry** (`STRATEGY_REGISTRY.md`, 236 trials, plus H042 decided 2026-12-12). No row stacks stock signals or
  holds a short position. Rows with a relative here:
  - SP11 and SP12: D01, D05, D07, D09, R001 (weekly sector-relative reversal: long only, two to four stocks, held
    five to ten sessions). All REJECTED or FAILED_FINAL.
  - SE05: D03 and D08 (buying a dividend payer before its ex-date and selling before it). REJECTED and FAILED_FINAL.
  - SP27, and N2's use of volume: H020 and L06 (volume rules on SPY and the funds). REJECTED.
  - N2's sectors:
    - H009, H026, H036, H018, L09, L10 and L13 held sector funds. All REJECTED.
    - Its kin is H004, a flow that reverts. H004 is in SHADOW.
  - N1: H030 (lead-lag: EFA after a fall in SPY) and H035 (cross-asset votes for SPY). REJECTED.
  - The stack: H041 and H042, both REJECTED. N3 has no relative.
  - D04 and D06 (the night half, REJECTED and FAILED_FINAL) are relatives of SP14 and SP15, which are out.
- **What has changed since those verdicts.**
  - Every relative enters by the fixed rule, not by its result.
  - None of them is a rejected rule with a filter added. The horizon, the holdings, the size of each leg and the
    short legs all differ.
  - The owner approved long-short research (Needs you 00g).
  - Under v2, a stack whose parts are fixed in writing before any result is judged as one card (RULES-V2, item 7).
  - Keeping rejected relatives in can only work against the stack.
- **Memory.**
  - **Read for this card:**
    - `STRATEGY_REGISTRY.md`;
    - every entry of `research/memory/lessons.yaml`;
    - `research/bank/bank.yaml` and `research/bank/spent-data.yaml`.
  - **Not opened:** `research/memory/regimes/` and `research/reports/`. A text search for the cut spread table's
    name matched cost-label lines in three report files; nothing else in them was read.
  - **Lessons that shaped the design** (never a parameter): H041 (fix a stack's parts before any result; judge it
    against its twins on years it never saw) and H042 (a long-only fund stack looked steady only because it was
    invested).
    - Both came from fund data: coin flips on the 21 funds and the 27 funds' returns, 2007-2021. By the memory rule
      those data are spent for this card.
    - This card is judged on top-200 stock returns, which none of the lessons came from.
    - N1, N2, SP11 and SP12 read fund series only as signal inputs, never as the returns being judged.
  - **D09's lessons and bank entry R003.** D09's lessons say its beta was 1.32 and most of its return was market
    exposure; R003 proposes hedging that exposure. Both point the same way as this card's beta-neutral sizing, but
    neither set it. The lead confirmed this on 2026-12-12 (Choice 35), and the window stays.
  - **Spent data.**
    - `top200-2016-2019` and `top200-2020-2021` are spent only for D01 to D09.
    - Ranks 201 to 400 have been seen only by D09 and R001.
    - This card reads the top 200 from 2016 and scores 2017-02-01 to 2021-12-31. The lockbox and ranks 201 to 400
      stay closed.
  - **Bank entries:**
    - B001 (the sector funds' share scale): a data check in R1.
    - B008 (twins' volatility measured with history): this card's twin is not matched on volatility, on purpose.
    - R002 to R004: D09 only.
    - W003: the member list ends 2026-08-18, a limit on the shadow bot's universe.
    - E001: ranks 201 to 400, seen once for D09.

## What the evidence says to expect (written before any result)

Taken from the two stock catalogs and the notes named. Tiers as in those notes. The arithmetic at the end is mine
(ARITHMETIC, T0).

- **Composites of stock signals do little in large caps.**
  - A regularized 51-characteristic portfolio beat the value-weighted market net of costs in the four smaller size
    quintiles, 1988-2014, but not in the largest (DeMiguel et al. 2020).
  - A five-factor long-short in large caps had a gross Sharpe of 0.53, 1963-2018 (Blitz, Baltussen and van Vliet
    2020).
  - AQR's large-cap multi-style fund made 13.63% a year against 13.74% for the Russell 1000, 2013-2026, net.
  - Two characteristics stayed independently significant in non-microcaps after 2003 (Green, Hand and Zhang). This
    is contested.
- **Decay.**
  - Returns are 26% lower out of sample and 58% lower after publication, with larger falls in large, liquid stocks
    (McLean and Pontiff).
  - About half survives the original sample (Chen, Lopez-Lira and Zimmermann).
  - The average anomaly earns about 4 bp a month net after publication (Chen and Velikov).
- **The six published sleeves:**
  - The residual and industry-adjusted reversals are found net of costs in large caps to 2021 (Blitz et al. 2023).
    Against that, Do and Faff find them unprofitable after 2002 at institutional costs.
  - US momentum's Sharpe ratio was 0.85 before 2000 and 0.08 after, in one gross test (Ang 2022 via CXO, secondary).
    SP06 conditions momentum.
  - Low volatility held in large caps to 2008 (Baker, Bradley and Wurgler).
  - The volume-shock premium is weaker in large firms (17% a year value-weighted against 71% equal-weighted, in a
    later overnight form).
  - The dividend month has no US test after 2011.
- **The new ideas' nearest evidence is weak.**
  - Oil leading stocks fails the comprehensive re-test (in-sample t -1.47; out-of-sample R² -0.12%; Goyal, Welch
    and Zafirov).
  - Industries leading the market shrank to 1 to 7 of 48 industries in a re-test (Tse 2015).
  - The ETF-flow reversal was found across 2,196 ETFs using flows, not volume, and is untested on large funds (Brown,
    Davies and Ringgenberg).
  - Attention-driven buying by Robinhood users forecast -4.7% over 20 days (Barber, Huang, Odean and Schwarz 2022),
    but the volume-shock literature finds the opposite sign at one month (Gervais, Kaniel and Mingelgrin).
- **Costs (ARITHMETIC, T0, from the rules).**
  - Turnover is roughly 10 to 16 times capital a year. At conventions 1.4's charge, about 1 bp a side for these
    stocks (the catalogs' figure for the lab's costs), trading costs about 0.1% to 0.2% a year.
  - The borrow fee is about 0.3% to 0.5% a year, and the T-bill charge on shorts about the same (the 2017-2021 bill
    rate averaged about 1%).
  - In all, roughly 0.7% to 1.2% a year, most of it the cost of shorting. G4 doubles trading and the borrow fee:
    roughly 1.1% to 1.9%.
  - Gross of costs, the stack must beat these to pass G2 and G4.
- **Power (ARITHMETIC, T0).**
  - Suppose the stack's volatility is about 3% to 5% a year (nine weakly correlated beta-neutral sleeves at 1/9).
    Then the 95th percentile of its twins over 4.9 years lies about 2 to 4 points a year above their middle.
  - A true edge of 1 point a year over random stocks would pass G3 roughly one time in six. An edge of 2 points
    would pass about one time in three.
- **So:** the likeliest result is a fail. The author's guess, not a measurement: about one chance in ten that the
  stack passes every gate.

## Mechanism

Each sleeve is paid by a different counterparty. Each payment alone is small and unreliable. In a beta-neutral
long-short sleeve, the market's move cancels at formation, so the sleeve is paid only if its longs beat its shorts.

- **SP06, frog in the pan** (Da, Gurun and Warachka 2014).
  - Investors under-react to news that arrives in many small pieces, so a move made of many small steps keeps
    going.
  - On the other side: investors whose attention is drawn by large single moves and who miss gradual ones.
  - Why it persists: attention is limited, and momentum's crashes in panic rebounds make it costly to hold.
- **SP11 and SP12, industry-adjusted and residual reversal** (Da, Liu and Schaumburg; Hameed and Mian; Blitz, Huij,
  Lansdorp and Verbeek).
  - Trades that demand immediacy push a stock away from its industry and its factor exposures, and the push
    reverts.
  - The industry and factor part of a move continues and is removed; only the stock's own part reverses
    (Baldi-Lanfranchi, Collin-Dufresne and Daniel, in the catalog).
  - On the other side: sellers and buyers who pay to trade now.
  - Why it persists: liquidity providers must be paid, and their capital shrinks in stress.
- **SP19, low total volatility** (Ang, Hodrick, Xing and Zhang; Baker, Bradley and Wurgler).
  - Investors who cannot or will not use leverage, or who like lottery-like payoffs, overpay for jumpy stocks.
  - On the other side: benchmarked and leverage-constrained buyers of risk.
  - Why it persists: those constraints are structural.
- **SP27, high-volume return premium** (Gervais, Kaniel and Mingelgrin; Kaniel, Ozoguz and Starks).
  - A shock to trading volume makes a stock more visible, widens its investor base and lifts its price over the
    following month.
  - On the other side: sellers into the attention.
  - Why it persists: limited attention.
- **SE05, dividend month** (Hartzmark and Solomon 2013).
  - Investors who treat dividends as free income, and funds that buy before payouts to raise their reported yield,
    push prices up in the months a stock is predicted to pay.
  - On the other side: those who sell to them.
  - Why it persists: the "dividend disconnect" is behavioural, and dividend calendars are predictable.
- **N1, cross-asset catch-up (new).**
  - Investors specialise. News that moves bonds, credit, gold, oil or the dollar reaches the stocks exposed to it
    with a delay, because equity investors who do not watch those markets react late.
  - Evidence (the lab's lead-lag note, all abstracts):
    - Hong, Torous and Valkanov 2007: industries lead the market by up to two months, and the lead tracks how well
      an industry forecasts the economy.
    - Driesprong, Jacobsen and Maat 2008: oil changes predict stock returns, and the relation strengthens with lags
      of several trading days.
    - Menzly and Ozbas 2010: linked industries cross-predict, less so where informed investors are many.
    - Hou 2007: diffusion is slow within industries.
  - The rule scores each stock by its own estimated exposure times last month's move in the five non-equity funds,
    leaving SPY out.
  - On the other side: equity investors who ignore other markets.
  - Why it might persist: specialisation and limited attention. Against it: in large caps, ETF arbitrage and fast
    traders keep related prices in step (the stocks-against-their-peers note).
  - **Not a rescue.** H030 and H035 timed one index (EFA or SPY) with a cross-asset signal and were rejected. N1
    ranks stocks by their exposures, long and short. It is a new rule, not a changed one.
- **N2, sector-ETF flow reversal (new).**
  - Money moving into or out of a sector fund makes its authorised participants buy or sell every stock in it
    together. The part of that push that carries no news reverts.
  - Evidence: Brown, Davies and Ringgenberg 2021 (*Review of Finance*, abstract opened): ETF creations and
    redemptions signal non-fundamental demand, and "short high-flow ETFs and long low-flow ETFs earns 1.1-2.0% per
    month".
  - Ben-David, Franzoni and Moussawi 2018 is named in the lead's brief but has not been opened by the lab
    (UNVERIFIED).
  - The lab has no shares-outstanding data, so a week's volume shock in the fund is the proxy for flow. A sector is
    acted on only when its fund is "pressured" by a volume shock.
  - On the other side: tactical and hedging users of sector funds, and the authorised participants who pass their
    demand on to the stocks.
  - Why it might persist: sector funds are used to hedge and rotate (Huang, O'Hara and Zhong 2021, abstract).
  - Kin to H004, the lab's only lockbox pass, which is also a flow that reverts.
  - **Not a rescue.** H009, H026, H036, H018, L09, L10 and L13 held sector funds, long only, and were rejected. N2
    holds the stocks, long and short, and only in pressured weeks.
- **N3, attention fade (new).**
  - Buying driven by attention overshoots and fades.
  - Evidence:
    - Barber, Huang, Odean and Schwarz 2022 (*Journal of Finance*, abstract opened): intense buying by Robinhood
      users forecasts negative returns, -4.7% over 20 days for the top stocks bought.
    - Barber and Odean 2008 and Da, Engelberg and Gao 2011 are named in the lead's brief but have not been opened
      by the lab (UNVERIFIED).
  - A fast climb in the lab's dollar-volume rank over three months stands in for a rise in attention. A stock new to
    the top 200 counts as having climbed from rank 201.
  - On the other side: buyers drawn by the attention.
  - Why it might persist: limited attention, and short-sale costs slow the correction.
  - **Tension, kept as the lead wrote it.**
    - SP27 says a volume shock lifts returns over the next month (visibility). N3 says a three-month climb in
      trading fades. The horizons and measures differ.
    - Dollar volume rises with price, so a climber is partly a three-month winner. Intermediate-horizon returns tend
      to continue (the catalog's momentum cluster), which works against N3.
  - No registry relative. The catalog's SP28 is the level of dollar volume (DEAD), not its change.
- **Why a stack.** If each sleeve has a small true edge, a fixed mix of weakly correlated sleeves pools them.
  Information ratios grow with the square root of the number of independent bets (the fundamental law, in the
  stacking note). Pooling multiplies an edge; it cannot create one. If the edges are zero, the stack is a
  beta-neutral book that loses its costs, and its twins will show it.

## Prediction

Judged once, as one card, under gates v2 in their stock versions (`gates.pre_lockbox_stocks`, gates_version v2;
`research/drafts/stack-1/RULES-V2.md`):
- **G3 decides.**
  - The stack's mean daily net excess return, S* to 2021-12-31, must beat its 200 spell-preserving twins with p of
    0.05 or less.
  - p = (1 + the number of twins whose mean is at least the stack's) / 201.
- **G2 (v2):** the mean daily net excess return is positive. The t-statistic against cash is reported against a
  hurdle of 3.0 (new ideas, in a new combination). It is not a gate.
- **The kept gates:**
  - G0: no look-ahead, by a scramble test on the daily path.
  - G1 (stocks): at least 60 trades over S* to 2021-12-31.
  - G4: positive with trading costs and the borrow fee doubled. The T-bill charge on shorts is unchanged.
  - G5 (stocks):
    - positive in each half, 2017-02-01 to 2019-12-31 and 2020-01-01 to 2021-12-31;
    - at least 55% of the calendar years 2017 to 2021 up;
    - no year above 40% of the profit.
  - G6: positive from 2017-02-01 (post_publication_from; see "Baseline parameters and why").
  - G7: all four neighbours positive, with their median at least half the baseline.
  - G9: the deflated Sharpe ratio, family forecast_combination.
  - G10: the batch's false-discovery check.

  G8 (alpha against SPY) is reported only.
- **What falsifies it:** twins p above 0.05, or any kept gate failing.
  - In a beta-neutral long-short book the mean over cash is the spread itself, after costs.
  - Diversification alone cannot make it positive, unlike H041 and H042. So G2 and G4 are real hurdles here.

## Rules

Everything below is fixed by this card. `research/CONVENTIONS-STOCKS.md` (version 1.7) and `research/CONVENTIONS.md`
apply wherever the card is silent.

### R1. Data and notation

- **Stock panel.** The stock panel of CONVENTIONS-STOCKS, built by `build_stock_panel` from 2016-01-04 with keys from
  `qlab.data.stocks.spells()`. The rules read only its daily fields:
  - `O`, `H`, `L`, `C`, `V`: official open, high, low, official close, shares;
  - `night`, `day`;
  - `split`, `dividend`, `spin_value`: section 1a, with the corrections table of 1b;
  - `U`, `rank`, `sector`.

  The 15-minute bars enter only through the panel's own data rules (conventions 1.5 and 1.6: outage days and placeholder
  bars count as days without a daily bar).
- **Sessions.** The XNYS calendar.
  - ME(m) is the last session of calendar month m, and FS(m) the first.
  - A week is Monday to Sunday. WE(w) is the last session of week w. NX(w) is the first session after WE(w).
  - d-k is the session k sessions before d.
- **Stock returns.**
  - TR_k is key k's total-return index. On each session with a daily bar it moves by (1 + night) x (1 + day). Across a
    session without a bar it moves from the last close to the next open, as the engine counts the gap (conventions
    1.2, E1).
  - The daily return is r_k(s) = TR_k(s) / TR_k(s-1) - 1 when k has a bar on both s-1 and s, and is missing
    otherwise.
  - The return over a stretch is R_k(a, b) = TR_k(b) / TR_k(a) - 1. It needs a bar at both a and b.
- **Cash.**
  - rf(s) = ^IRX close / 100, forward-filled and floored at 0.
  - rfn(s) = rf(s-1) x c(s) / 360, where c(s) is the number of calendar days from s-1 to s. This is exactly the cash
    the engine credits.
  - The excess daily return is x_k(s) = r_k(s) - rfn(s).
- **Funds** (data only, never held).
  - The files are `data/cache/daily/<SYMBOL>.csv.gz`: `adj_close` (total return) and `volume`.
  - The funds read are SPY, IEF, HYG, GLD, USO, UUP and the nine sector funds XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV
    and XLY.
  - P_f(s) = `adj_close`; r_f(s) = P_f(s) / P_f(s-1) - 1; x_f(s) = r_f(s) - rfn(s); R_f(a, b) = P_f(b) / P_f(a) - 1.
  - XR_f(a, b) = R_f(a, b) - RF(a, b), where RF(a, b) is the compounded cash of H042's R1.
  - **Volume check (bank B001; amended 2026-12-12 before any result, see "Amendment 1").** For every split in the
    `split` column of a fund whose volume a rule reads (the nine sector SPDRs, read by N2), before 2022:
    - compare the stored daily volume with Alpaca's raw daily volume (the sum of the held one-minute bars) over the
      20 sessions before the event and the 20 sessions from it on;
    - the median stored/raw ratio before and after must agree within 15% (|ln(before / after)| <= ln 1.15);
    - if they do not, divide the stored volume before the event by the recorded ratio and check again;
    - if they still do not, the build stops and reports a data fix. No rule changes.
  - **Correction XLF 2016-09-19.** Yahoo booked the XLRE share distribution of that day as a 1.231 split and scaled
    XLF's earlier volumes by it (stored/raw 1.34 before, 1.05 after). XLF's stored volume on sessions before
    2016-09-19 is divided by 1.231. The stored file is not edited.
- **Sector.** The panel's `sector` (0 to 8 for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY; -1 for none) is read on
  the decision session. A key with sector -1 has no sector.
- **The 252-session window, W(d).**
  - The window is the 252 sessions d-251 to d.
  - A key qualifies at d only if (i) its first daily bar in the panel is on or before d-252, so that its whole
    window lies inside its stored history, and (ii) at least 168 of the 252 sessions give a finite value of every
    series the estimate reads.
  - 168 is two thirds, the lab's minimum for windows: the sector map uses 80 of 120 and the twins 40 of 60.
- **The one-month window, M(m).** The sessions s with ME(m-1) < s <= ME(m). A key qualifies if at least two thirds
  of them, rounded up, give a finite value.

### R2. Universe, history and the scored window

- **Universe:** the lab's monthly top 200. U[d, k] = 1 when key k is in the top 200 of d's month
  (`data/reference/sp500/top200.csv`) and its spell covers d.
  - Month m+1's list is fixed from the 60 sessions before FS(m+1). It is therefore known at the close of ME(m).
- **Entering.** A stock may enter a leg only on a trade session on which U = 1. It may be held after it leaves
  until its sleeve's next decision. That decision cannot pick it, because the choice set contains universe members
  only.
- **Closed:** ranks 201 to 400 (kept for the replication look) and 2022-01-03 onward (the lockbox).
- **History** is read from 2016-01-04, the first stored stock session.
- **D\*** is the latest first live decision among the sleeves, and **S\*** the session after it.
  - A sleeve is live from its first decision at which its rule can be evaluated on a choice set of at least 50
    stocks. For N2, live means its inputs are defined; in a given week it may still be in cash.
  - From the stored first dates: **D\* = 2017-01-31 and S\* = 2017-02-01.** These are checks for the tester, not
    parameters.
  - Every monthly sleeve is first live at 2017-01-31, because the beta (R5) needs a full 252-session window. N2 is
    first live at 2017-01-06.
- **Scored window:** S* to 2021-12-31, which is 1,239 sessions, about 4.9 years. Nothing is held before S*.
- **First session.** On S* there is no night return. Every position in force is bought at the opening auction of S*
  and pays its entry cost there. That includes N2's position decided on 2017-01-27.
- **Neighbours** are scored on the same window.

### R3. Timing

- **Monthly sleeves** (SP06, SP11, SP12, SP19, SP27, SE05, N1, N3).
  - Each decision is made after the close of ME(m), from data up to and including that close, plus month m+1's
    universe and ranks, which are known in advance.
  - The position is held from the opening auction of FS(m+1) to the opening auction of FS(m+2). In segments: day[FS(m+1)]
    through night[FS(m+2)].
  - It is held round the clock, nights included (criterion (g)).
- **The weekly sleeve** (N2).
  - It decides after the close of WE(w).
  - It holds from the opening auction of NX(w) to the opening auction of NX(w+1). In segments: day[NX(w)] through
    night[NX(w+1)].
- **Event sleeves.** They would decide after the close of the day their event is known (SEC filings from their
  acceptance time, as `qlab/stocks/news.py`) and trade at the next open. No baseline sleeve is event-driven, so this
  binds nothing.
- **When trades happen.** Every trade is in an opening auction. Held weights change only at day segments. A night
  carries the weight of the day before it.
- **Cash.** A sleeve is in T-bills before it is live, and in any week or month its rule gives no legs.

### R4. Choice sets, legs and ties

- **Choice set.** A sleeve's choice set at a decision is every key that meets all of these:
  - U = 1 on the decision's trade session;
  - every input the sleeve's rule reads is defined at the decision;
  - a beta (R5) is defined at the decision.

  N is its size.
- **Score and order.** Every sleeve has one score per key, with higher meaning more wanted long. The order is by
  score, descending; scores equal as stored floating-point numbers are ordered by key, alphabetically, earlier key
  first.
  - Sleeves that are long the lowest value of a signal use the signal's negative as their score: SP11, SP12, SP19
    and N3.
- **Legs.**
  - The long leg is the first ceil(N/5) keys in the order. The short leg is the last ceil(N/5).
  - SP06 and N2 build their legs by their own rules (R6).
  - Weights within each leg are equal.
- **Too few stocks.** If N < 50 (so a fifth would be under 10 stocks), the sleeve is in T-bills at that decision.
  This mirrors the breadth floor of criterion (e) and N2's 10 a side. It is expected never to bind on the stored
  data; that is a check.

### R5. Beta-neutral sizing

- **The beta.**
  - At decision session d, beta_OLS,k is the OLS slope of x_k(s) on x_SPY(s), with an intercept, over the sessions of
    W(d) on which both are finite. The window rule of R1 applies.
  - beta_k = max(0.1, 0.6 x beta_OLS,k + 0.4). It is shrunk toward one and floored at 0.1, with no upper limit.
- **The leg grosses.**
  - beta_L and beta_S are the simple means of beta over the long and short legs.
  - g_L = beta_S / (beta_L + beta_S) and g_S = 1 - g_L = beta_L / (beta_L + beta_S).
  - So g_L x beta_L = g_S x beta_S, and the sleeve's beta is zero at formation. Its gross is 1.
- **The weights.** Each long key gets +g_L / n_L and each short key -g_S / n_S, where n_L and n_S are the legs'
  sizes. They stay constant until the sleeve's next decision. The drift of true weights is ignored, as in every
  engine of the lab.

### R6. The nine sleeves

Unless stated otherwise, d = ME(m) and the position is for month m+1.

**SP06, frog in the pan** (momentum among stocks whose past year moved in many small steps).
- **Past return:** PRET_k = TR_k(d-21) / TR_k(d-252) - 1. It needs bars at both sessions.
- **Formation days:** the sessions d-251 to d-21 (231 sessions).
  - n+ and n- are the numbers of them with r_k > 0 and r_k < 0. n is the number with r_k finite, and must be at
    least 154 (two thirds, rounded up).
- **Information discreteness:** ID_k = sign(PRET_k) x (n- - n+) / n. A low ID means the move came in many small
  steps.
  - This is the catalog's form of the formula. It was not on any page the lab opened (UNVERIFIED).
- **Legs, by a sequential sort.**
  - Let q = min(2 x ceil(N/5), floor(N/2)).
  - Win is the q keys with the highest PRET; Los is the q keys with the lowest. Ties go by key.
  - The long leg is the ceil(N/5) members of Win with the lowest ID. The short leg is the ceil(N/5) members of Los
    with the lowest ID. On equal ID, the earlier key counts as lower.

**SP11, industry-adjusted one-month reversal.**
- j is the key's sector on d. Keys without a sector are out of the choice set.
- Score: -(R_k(ME(m-1), d) - R_j(ME(m-1), d)), where R_j is the sector fund's total return. The stock must have bars
  at ME(m-1) and d.
- Long the top fifth (the stocks that fell most against their sector); short the bottom fifth.

**SP12, residual reversal.**
- j is the key's sector on d. Keys without a sector are out.
- Regress x_k(s) on x_SPY(s) and x_j(s), by OLS with an intercept, over the sessions of W(d) on which all three are
  finite (the window rule of R1). The residuals are e_k(s).
- E_k is the sum of e_k(s) over the sessions of M(m) with e finite, at least two thirds of M(m), rounded up. n_M is
  the number of residuals summed.
- sigma_k is the sample standard deviation (n-1) of e_k over the window.
- z_k = E_k / (sigma_k x sqrt(n_M)). Score: -z_k.
- Long the top fifth (the most negative residual month); short the bottom fifth.

**SP19, low total volatility.**
- sd_k is the sample standard deviation (n-1) of r_k(s) over M(m), with at least two thirds, rounded up, finite.
  Score: -sd_k.
- Long the top fifth (the calmest); short the bottom fifth (the jumpiest).

**SP27, high-volume return premium.**
- **Volume on one share basis:** V°_k(s) = V[s, k] x the product of split[e, k] over the sessions e with s < e <= d.
  This puts each past session's shares on d's share basis.
- **Formation:** the 5 sessions d-4 to d. **Reference:** the 245 sessions d-249 to d-5, that is, 49 weeks.
- **What the key needs:**
  - its first daily bar on or before d-249;
  - a daily bar on at least 4 of the 5 formation sessions;
  - a daily bar on at least 164 of the 245 reference sessions.

  Days without a daily bar, including placeholder bars with no volume, are left out of the means.
- Score: shock_k = the mean of V° over the formation days / the mean of V° over the reference days.
- Long the top fifth (the largest shocks); short the bottom fifth.

**SE05, dividend month.**
- **Ex-dates.** These are the sessions e with dividend[e, k] > 0. Each amount is put on d's share basis:
  D°(e) = dividend[e, k] / the product of split[e', k] over e < e' <= d.
- **Predicted.** The key is predicted to pay in month m+1 if it had an ex-date in calendar month m-2, m-5, m-8 or
  m-11 (3, 6, 9 or 12 months before m+1).
  - D_pred is D° of the latest such ex-date.
- **Trailing dividends.** D12 is the sum of D° over the ex-dates in the 12 calendar months m-11 to m.
- **Score:** (1[predicted] x D_pred - D12 / 12) / C[d, k], where C is the raw official close at d.
  - A quarterly payer scores about +2/3 of its quarterly yield in its predicted month and about -1/3 of it in other
    months. A non-payer scores 0.
- **What the key needs:** its first daily bar on or before FS(m-11), and a bar at d.
- Long the top fifth (high-yield payers in a predicted month); short the bottom fifth (high-yield payers in other
  months).

**N1, cross-asset catch-up** (the lead's rule).
- Regress x_k(s) on x_f(s) for f in {SPY, IEF, HYG, GLD, USO, UUP} jointly, by OLS with an intercept, over the
  sessions of W(d) on which all seven series are finite (the window rule of R1). The slopes are b_k,f.
- Score: the sum over f in {IEF, HYG, GLD, USO, UUP} of b_k,f x XR_f(ME(m-1), d). SPY is left out of the score.
- Long the top fifth; short the bottom fifth.

**N2, sector-ETF flow reversal** (the lead's rule; weekly, d = WE(w), position for the week from NX(w)).
- **For each of the nine sector funds j:**
  - The volume shock VS_j is the mean daily `volume` over the sessions of week w, divided by the mean daily `volume`
    over the sessions of the 26 calendar weeks w-26 to w-1.
  - The relative return is RR_j = R_j(WE(w-1), d) - R_SPY(WE(w-1), d).
  - Sector j is **pressured** if VS_j >= 1.25. Its score is -RR_j.
- **Choice set:** the keys with U = 1 on NX(w), a sector on d, and a beta at d. Each key inherits its sector's
  score.
- **Legs.**
  - List the pressured sectors in order of score, descending. Ties go by fund ticker, earlier first. The list has
    length p.
  - a is the smallest number such that the first a sectors in the list hold at least 10 choice-set keys. b is the
    smallest number such that the last b sectors hold at least 10.
  - If both exist and a + b <= p, the long leg is every choice-set key of the first a sectors and the short leg every
    choice-set key of the last b sectors.
  - Otherwise, including when fewer than two sectors are pressured, the sleeve is in T-bills for the week.
  - No sign condition applies: the long sectors need not have fallen against SPY.
- Weights are equal within each leg, sized by R5. The position is held one week (R3).

**N3, attention fade** (the lead's rule).
- **Ranks.** rank_k(M) is the key's rank on month M's top-200 list (`top200.csv`; 1 = most traded).
  - A key that is not on month M's list counts as rank 201 for that month.
  - The rule reads only `top200.csv`. It never looks up ranks 201 to 400.
  - Month M must be a month with a list (from 2016-04).
- **The rank change** is Delta_k = rank_k(m-2) - rank_k(m+1). It is positive for a climb.
  - "This month" is the month the position is held, m+1. Its list is fixed from the 60 sessions before FS(m+1), so
    it is known at the close of ME(m).
  - Month m-2's list comes from the 60 sessions before FS(m-2), so the two windows do not overlap.
  - A key new to the top 200 since month m-2 has Delta_k = 201 - rank_k(m+1).
- Score: -Delta_k.
- Long the top fifth (the largest falls in rank); short the bottom fifth (the largest climbs).

### R7. The stack: shares, netting, the band, the cap and Rule 201

- **Shares:** equal capital, 1/9 per sleeve.
- **Target.** For each key k and each segment g of the window: T_k(g) = the sum over sleeves of (1/9) x w_s,k(g),
  signed, so that opposite positions in two sleeves cancel.
  - Each live sleeve has gross 1 or 0, so the sum of |T_k| is at most 1.
- **Held weights.** Work through the opening auctions in time order. Held weights are zero before day[S*]. At the
  opening auction of each session t, with H- the weight held over night[t]:
  1. **Band.** If |T_k - H-_k| >= 0.0002 (0.02% of capital), then H_k = T_k. Otherwise H_k = H-_k.
  2. **Cap.** If the sum of |H_k| exceeds 1, set H_k = T_k for every key with |H_k| > |T_k|.
  3. **Rule 201.** For a key restricted at t (R8), a new or larger short is not allowed. If H_k < min(H-_k, 0), then
     H_k = min(H-_k, 0).
  4. **No daily bar.** A key without a daily bar on t keeps H-_k. Nothing in it is traded that day (conventions 4
     and 1.2, E1 and E2).
- **A blocked or skipped change is not queued.** At the next open the held weight is compared with the target then
  in force. A short blocked by Rule 201 is placed at the first open without a restriction, if the target still asks
  for it.
- **The order of the steps.** The steps run in that order. Steps 3 and 4 can only move a weight toward zero or leave
  it unchanged. So the book's gross exceeds 1 only through keys without a daily bar.
- **Universe.** The universe rule is checked on each sleeve's legs (R2). Netting can raise the stack's net position
  in a key that has left the universe, when another sleeve's offsetting position ends. That is allowed, and the
  build reports how often it happens.
- **Cash.** The idle part of capital, 1 minus the sum of the positive H_k, is in T-bills. Proceeds of short sales
  earn nothing (R8).

### R8. Costs of trading and of shorting

Written plainly, as the owner asked.

1. **Trading** (conventions 1.4, the owner's standing choice of 2026-11-29). Every change in held weight at an opening
   auction pays, per side, on |H_k - H-_k|:

   max(0.15 bp, s_k,y) + 0.35 bp

   - s_k,y is key k's `rest` half-spread for year y. If the key has no value for y, the value of its nearest sampled
     year is used, the earlier on a tie.
   - The table is `data/reference/sp500/half_spread_bps_stocks.json`, cut to the years up to 2021 as the stock runner
     cuts it (`qlab/research/stock_runner.py`, `pre_lockbox_spreads`). The runner keeps the cut table beside the run
     as `half_spread_bps_stocks.to2021.json`, and the model is `StockCostModel.measured(...,
     open_rule="rest_like_close")`.
   - A key without a measured value up to 2021 is left out of the cut table. It uses half a cent over the open price
     as its half-spread: max(0.15 bp, 0.5 x 0.01 / O[t, k]) + 0.35 bp (CONVENTIONS-STOCKS 5).
   - The same charge applies to buys, sells, short sales and covers. The 0.35 bp is the lab's allowance for the SEC
     fee on sales and slippage.
   - For these stocks this comes to about 1 bp a side.
   - The opening-auction table (`open_auction_bps_stocks.json`) is not used. It is conventions 1.3's measure, which
     the owner replaced on 2026-11-29 by charging the open like the close (CONVENTIONS-STOCKS, "Changes from version
     1.3 to 1.4").
2. **Borrow fee.** 1.00% a year on the value sold short, accrued over calendar days. Each night segment night[t]
   charges 0.01 x c(t) / 360 x (the sum of |H_k| over short keys).
   - Large stocks usually cost less to borrow. The lab has no borrow data, so this is set high on purpose.
3. **No interest on short-sale cash**, as in a retail account. Each night segment also charges rf(t-1) x c(t) / 360
   x (the sum of |H_k| over short keys).
   - In the lab's excess-return accounting a short would otherwise earn the T-bill rate on its proceeds. Net, a
     short contributes H_k x night[t, k] in its night segment, with no cash credit, less the borrow fee.
   - Cash that the long side does not use earns T-bills.
4. **Dividends and spin-offs** are paid by shorts, through total-return prices. `night` includes them.
5. **SEC Rule 201.** A key is restricted at the opening auction of t if either:
   - (A) its low on t-1 was 10% or more below the close before it, put on t-1's share basis as the panel's `night`
     does: L[t-1] / ((C[t-2] - dividend[t-1] - spin_value[t-1]) / split[t-1]) - 1 <= -0.10. If t-1 or t-2 has no
     daily bar, (A) uses the last close before t-1; with no bar on t-1, (A) cannot trigger.
   - (B) its open on t is 10% or more below the previous close, that is, its night return into t is -10% or worse.
6. **Easy to borrow.** All 200 names are assumed borrowable at 1% on every day, with no recalls and no failed
   locates. This is a limitation, stated in "Why it may fail".
7. **G4** doubles the trading cost and the borrow fee. The T-bill charge is unchanged.
8. **First and last sessions.** The first positions pay an entry cost at S*. A position still open on 2021-12-31 pays
   no exit cost (CONVENTIONS).
9. **The later looks** (Choice 34).
   - The lockbox look charges by the same rule, reading the full table `half_spread_bps_stocks.json`, which also holds
     2022 to 2026.
   - The ranks 201 to 400 look reads `half_spread_bps_ranks201-400.json`, by the same rule.

### R9. Halts, stopped trading and trades

- **Halts.** A key without a daily bar on a session is not traded that day. Its held weight is carried, and the move
  across the gap counts in the first night after it (conventions 4; 1.2, E1 and E2).
- **Stopped trading.** This is conventions section 4, applied alike to longs and shorts.
  - If a held key has no daily bar on 5 sessions in a row, its holding ends at the close of its last day with a bar.
  - It ends at that close if the close was at least half the close 20 sessions earlier.
  - It ends at zero if the stock had fallen by more than half (a failure). A short in a failed stock is therefore
    covered at zero and gains its full value.
  - From the ending, the key's weight is zero in every sleeve until each sleeve's next decision. The freed share is
    in T-bills.
- **Trades** are counted for G1 and the trade table. A trade is a run of consecutive segments in which one key's held
  weight is non-zero with the same sign. A switch from long to short ends one trade and starts another.

### R10. How it runs

- One data panel from 2016-01-04 carries:
  - the stock fields of R1;
  - the fund series of R1, as data-only columns;
  - rf.

  The signals read only this panel, so G0's scramble reaches all they use.
- The held weights of R7 run through the long-short engine (`engine: stocks_ls`) from S* to 2021-12-31, at R8's
  costs. Twins, gates, slices and neighbours are computed on that window.
- The lockbox look, when the owner allows it, continues the same run from S* and is cut at 2022-01-03, as H042's
  build review resolved its NOTE 2. The first lockbox night counts, and only changes in weight pay.
- No smoke run, and no data run of any kind, has been made for this card.

## When each input is known

- **The daily bar of session d** (O, H, L, C, V, night, day) is known at its close. Every rule decides after that
  close and trades at the next opening auction.
- **Corporate actions** on d come from that day's adjusted closes. Dividends and splits are declared weeks ahead;
  the rules read only ex-dates up to d.
- **The universe and ranks of month m+1** are fixed from the 60 sessions before FS(m+1). They are known at the close
  of ME(m) (CONVENTIONS-STOCKS 1: "U is known in advance and may be used on any day"). N3 and every choice set use
  them. N3 reads only `top200.csv`.
- **The sector map** of a month is fixed from data before the month.
- **The funds' `adj_close` and `volume`, and ^IRX,** are known at the close of their session.
- **Execution constraints.** Rule 201's test (B), and whether a key has a bar, read the open of the trade session
  itself. They are execution constraints, not decision inputs, and lie outside G0 by design.
- **G0, the scramble test on the daily path.**
  - The points: the close of every decision session in the window (every month-end and every week-end, about 320),
    12 random sessions and the last session.
  - At each point, every value dated after it is corrupted, three ways as in CONVENTIONS-STOCKS section 3: random
    factors; blanking to missing with volumes set to 0; thinning half of the values.
  - This covers the stock fields, corporate actions, fund series and rf.
  - U, rank and sector are not corrupted, because they are known in advance.
  - Each sleeve's target weights in force from the next open, and their netted sum, must be unchanged.

## Check dates (for the tester, to be verified by code; nothing here was computed)

The dates below come from the stored first dates and the calendar. 2016 has 252 XNYS sessions, from 2016-01-04
(session 0) to 2016-12-30 (session 251). The first universe month is 2016-04.

| Sleeve | Signal's own first value (without the beta) | First live decision (with the 252-session beta) | Why |
|---|---|---|---|
| SP06 | 2017-01-31 | 2017-01-31 | needs the close 252 sessions earlier; at 2016-12-30 that would be before 2016-01-04 |
| SP11 | about 2016-05-31 (May's sector map; April 2016 has under 80 sessions of history) | 2017-01-31 | the beta |
| SP12 | 2017-01-31 | 2017-01-31 | its own 252-session regression |
| SP19 | 2016-03-31 (for April 2016, the first universe month) | 2017-01-31 | the beta |
| SP27 | 2016-12-30 (the first month-end at or after session 249, 2016-12-28) | 2017-01-31 | the beta |
| SE05 | 2016-12-30 (12 months of dividends, 2016-01 to 2016-12) | 2017-01-31 | the beta |
| N1 | 2017-01-31 (the funds start in 2002 to 2007: UUP 2007-03-01, HYG 2007-04-11, USO 2006-04-10) | 2017-01-31 | its own regression |
| N2 | about 2016-05 (the first sector map) | 2017-01-06 (the first week-end after session 252, 2017-01-03) | the beta |
| N3 | 2016-06-30 (the lists of 2016-04 and 2016-07) | 2017-01-31 | the beta |

- D* = 2017-01-31 and S* = 2017-02-01.
- The window has 59 monthly decisions (ME(2017-01) to ME(2021-11)) and about 258 weekly ones. The weekly decisions
  run from 2017-01-27, whose position is in force at S*, to 2021-12-23.
- G5's halves: 2017-02-01 to 2019-12-31 (734 sessions) and 2020-01-01 to 2021-12-31 (505 sessions); 1,239 in all.

**Rough choice-set sizes** (T0, not data; also checks):
- The monthly sleeves: about 150 to 200 keys, so legs of 30 to 40.
- N3 keeps every universe key with a beta: a key not listed three months earlier counts as rank 201.
- SP11, SP12 and N2 lose the keys without a sector.
- N2's legs hold whole sectors: 10 to 60 keys a side when it is active.

## Baseline parameters and why

- **The nine sleeves:** the inclusion rule, applied as written. Nothing was chosen.
- **Each sleeve's definition** comes from its catalog entry, which follows its sources:

  | Sleeve | Parameter | Source |
  |---|---|---|
  | SP06 | 12-1 window; information discreteness; sequential sort | Da, Gurun and Warachka 2014 (catalog) |
  | SP11 | last month's return against the sector fund | Da, Liu and Schaumburg; Hameed and Mian (catalog) |
  | SP12 | regression on SPY and the sector fund (the lead's 252 sessions); last month's residual over residual volatility | Blitz, Huij, Lansdorp and Verbeek 2013 (catalog) |
  | SP19 | one month of daily returns (the lead's choice; Ang et al.'s window) | Ang, Hodrick, Xing and Zhang 2006 (catalog) |
  | SP27 | a week's volume against its trailing average; one-month hold | Gervais, Kaniel and Mingelgrin 2001 (catalog) |
  | SE05 | predicted dividend months from ex-dates 3, 6, 9 or 12 months earlier | Hartzmark and Solomon 2013 (catalog; dated-demand note) |
  | N1, N2, N3 | every parameter | the lead's brief, from their mechanisms; N3's rank 201 is the lead's decision on the notes |

  Where a definition left a gap, see "Choices made in writing this card".
- **Fifths, beta-neutral legs and equal capital:** the lead's decisions 4 and 5, with the share 1/9 after criteria
  (f) and (g). Terciles, dollar-neutral legs and equal risk are neighbours.
- **Beta:** 252 sessions, shrunk as 0.6 x OLS + 0.4 and floored at 0.1 (the lead's rule).
  - The shrinkage toward one matches the betting-against-beta construction as it is commonly described. That
    paper's page was not opened by the lab for this detail (UNVERIFIED).
  - The 168-session minimum is the lab's two-thirds rule for windows.
- **Band, 0.02% of capital** (the lead's).
  - The smallest whole decision is one key in one leg: (1/9) x about 0.5 / 40, about 0.14% of capital.
  - The band removes only bookkeeping changes, such as the small resizing of kept keys when g_L and g_S move at a
    new decision. It never blocks a sleeve's own pick.
- **Costs:** R8, conventions 1.4 (the lead's decision on the notes).
- **Window:** from the first decision at which every sleeve is live to the last day before the lockbox.
- **post_publication_from: 2017-02-01**, which is S*.
  - G6 asks whether the result holds after the source papers' samples. Every published sleeve's defining source
    ended its sample before S*.
  - The latest sample end stated in the catalogs is 2011 (Hartzmark and Solomon, 1927-2011).
  - The other stated ends: Da, Liu and Schaumburg 2009; Baker, Bradley and Wurgler 2008; Hameed and Mian 2006; Ang et
    al. 2000.
  - Huij and Lansdorp's later comparison for SP12, from the same group, runs to 2015, still before S*.
  - The sources whose samples the catalogs do not state were all published by 2014: Da, Gurun and Warachka 2014;
    Blitz et al. 2013; Gervais et al. 2001; Kaniel et al. 2012. A 2014 paper cannot contain later data.
  - So the whole window is after every source's sample, and G6 reads the same stretch as G2. H037 set its date the
    same way, at the start of its window.
  - The new ideas have no source paper.

## Coin-flip twin (G3) and the stack noise test

**The twin: spell-preserving random stocks** (the lead's decision 9; `'null': custom` in the header).

1. **Spells.** For each sleeve and each side, a real spell is a maximal run of consecutive decisions during which a
   key is in that leg. Its start decision is i0 and its length L decisions.
   - A key that moves from the long leg to the short leg has two spells.
   - The spells cover every decision whose position is held in the window.
2. **Draws.** Twin j uses the generator `numpy.random.default_rng([43, 0, j])`, for j = 0 to 199.
   - The spells are drawn in this order: start decision; then the sleeve, in R6's order; then the side, long before
     short; then the real key, alphabetically.
   - For each spell, one key is drawn uniformly from the eligible keys, sorted by key: `rng.integers(len(eligible))`.
3. **Eligible keys.**
   - A key is eligible if it is in that sleeve's choice set at every decision of the spell. It must not already be
     held by the twin's same sleeve, on either side, at any decision from i0-1 to i0+L, so that twin spells never
     merge (as T1 in conventions 1.2).
   - If no key is eligible, the requirement falls back to the choice set at i0 only.
   - If still none, the spell is dropped from that twin and counted.
4. **Kept from the real stack:**
   - each spell's entry decision and length;
   - each leg's size at every decision, which is the number of active spells;
   - N2's cash weeks, and every sleeve's cash months.
5. **Recomputed for the twin:**
   - the beta-neutral grosses g_L and g_S, from the twin keys' betas by R5. A twin key without a beta at a later
     decision of its spell uses its latest earlier beta.
   - Equal weights within each leg.
6. **The same as the real stack:** shares, netting, band, cap, Rule 201, halts, stopped trading and costs (R7 to
   R9).
7. **The statistic.** G3 compares mean daily net excess returns, S* to 2021-12-31:
   p = (1 + the number of twins at or above the stack) / 201. The pass mark is 0.05 or less.

**Why this twin.**
- A twin keeps the timing, the holding lengths, the breadth, the sizing and the costs. It changes only which stocks
  are held, so it asks whether the signals choose better stocks than chance.
- The twin is not matched on volatility, unlike the lab's long-only stock twin (CONVENTIONS-STOCKS 9).
  - Beta-neutral sizing, recomputed for each twin, already removes the market channel that matching was for.
  - Matching on volatility would hand the twins SP19's own claim, that calm stocks beat jumpy ones.
- N2's twin holds random stocks from any sector in the real legs' pattern, so it tests the choice of sectors.

**The stack noise test** (required, because this generator is new; the H042 review's SHOULD FIX 1 and its
Resolution).
- 200 chance stacks. Chance stack c is the real stack's spell structure filled by the same generator with seed
  `[43, 1, c]`, for c = 0 to 199.
  - It keeps the real stack's holding pattern by construction: exposure, holding lengths, turnover pattern, beta-neutral
    sizing.
  - It reads the real stack's positions only, never a return.
- Each chance stack is judged with its own 200 twins (seeds `[43, 2, c, j]`), through the v2 stock gates that need
  no card: G1, G2 (positive), G3, G4 and G5. This is the set of RULES-V2, item 8.
- At most 5% may pass all five, that is, 10 of 200. Otherwise the card waits for the owner. It is not run under
  other rules instead.
- **What the test does and does not check.** It checks the generator and the gate code. It is not a strong
  calibration of G3.
  - A chance stack is exchangeable with its own twins, so G3 passes about 5% of chance stacks by construction (10 of
    201 at p <= 0.05).
  - Most chance stacks lose their costs, so they also fail G2, G4 and G5.
- **Scale.** The card keeps 200 chance stacks and 200 twins each. The build brief requires a stack run fast enough
  for them.
- Reported, never deciding: each sleeve's stand-alone net result in the counted run.

## Neighbours (four, declared now)

All four are scored on the baseline's window. Each changes one thing.

1. **Equal risk instead of equal capital.**
   - At each month-end decision, sleeve s's share for the next month is (1 / sigma_s) / (the sum over sleeves of
     1 / sigma). It applies to N2's weeks in that month as well.
   - sigma_s is the sample standard deviation of the sleeve's own daily paper return, annualised by sqrt(252). It is
     taken over the sessions, among the 252 ending at the decision, on which the sleeve held positions. At least 63
     such sessions are needed.
   - The paper return is the sum over keys of the sleeve's weight times the key's segment excess return, for both
     segments of the session, at gross 1. It is before costs, the borrow fee and the T-bill charge, and before
     netting.
   - Until every sleeve has an estimate, the shares are 1/9.
   - Read as a standing condition (Amendment 2): at any month-end at which some sleeve has no estimate (fewer than
     63 held sessions among the 252), every sleeve's share for the next month is 1/9.
2. **Terciles instead of quintiles.**
   - Legs are ceil(N/3) a side.
   - SP06's first stage is q = min(2 x ceil(N/3), floor(N/2)), which is floor(N/2).
   - N2 is unchanged: its legs are whole sectors.
   - The minimum choice set stays 50.
3. **Dollar-neutral instead of beta-neutral:** g_L = g_S = 0.5 in every sleeve. A beta is still required in each
   choice set, so the choice sets are the baseline's.
4. **The six published sleeves only:** SP06, SP11, SP12, SP19, SP27 and SE05 at 1/6 each. N1, N2 and N3 are left
   out.

## Expected activity (from the rules; no data looked at; rough, T0)

- **Trade sessions:** 59 month starts, plus the weeks in which N2 changes. The author's guess is that N2 is active in
  a quarter to a third of weeks, because two pressured sectors are needed.
- **Holdings after netting:** most of the top 200, long or short, in small weights.
  - Eight monthly sleeves fill about 580 leg slots in a choice set of about 180, so most keys are held by several
    sleeves, often on opposite sides.
  - The netted gross is likely well under 1, perhaps 0.5 to 0.8. Long and short values each come to about half of
    that.
- **Turnover:**
  - The one-month signals (SP11, SP12, SP27, N1) and SE05 replace most of their legs each month.
  - SP06, SP19 and N3 replace less.
  - Roughly 10 to 16 times capital a year in both directions, after netting.
- **Trades:** thousands a year, so G1's 60 come in the first month.

## Costs, capacity, data

- **Costs:** R8. Trading is about 1 bp a side for these stocks. Most of the cost is the shorting charges, as
  estimated in "What the evidence says to expect".
- **Capacity:** not binding at the lab's paper scale. The top 200 are the most traded US stocks.
- **Data held on 2026-12-12:**
  - the stock panel's inputs (Alpaca daily and 15-minute bars from 2016-01-04, the corrections table);
  - `top200.csv`;
  - the fund files (21 funds, plus USO and UUP from H042's download) and ^IRX;
  - `half_spread_bps_stocks.json`, and `half_spread_bps_ranks201-400.json` for the replication look only.
- **Not used:** the SEC 8-K file (criterion (f)), VIX, T10Y3M and ranks 201 to 400 (closed).

## Why it may fail

- **Large caps after publication.**
  - About half of a published return survives, and less in large, liquid stocks.
  - Composites showed no significant gain in the largest stocks.
  - Two characteristics were independent after 2003 (contested).
  - No opened test of any of the six on the US top 200 after 2016 was found (the price catalog's "Not found").
- **Shorting charges and costs may exceed the gross edge.**
  - G2 and G4 judge the level after costs.
  - Most of the cost is shorting: the borrow fee is about four times a typical large-cap rate, and short proceeds
    earn nothing.
- **Little power.**
  - 4.9 years against 200 twins can recognise an edge of about 2 to 4 points a year (ARITHMETIC above).
  - A real edge of 1 point would usually fail.
- **The sleeves offset one another.**
  - Momentum (SP06) leans against the reversals (SP11, SP12).
  - SP27 (volume lifts returns) leans against N3 (attention fades).
  - N3's climbers are partly three-month winners.
  - Netting cancels positions; offsetting edges do not add.
- **The new ideas' nearest evidence is weak or failed.**
  - Oil leading stocks failed its re-test, and industry lead-lag shrank in re-tests.
  - The ETF-flow reversal used flows, not volume, and was untested on large funds.
  - N3's proxy is coarse.
  - N2 may be idle in most weeks, and lumpy when active.
- **One year can dominate.**
  - 2020 (the crash and rebound) lies in G5's second half. Momentum crashes in panic rebounds, and reversal strategies
    lose on volatility jumps (catalog state variables).
  - G5 caps any year at 40% of the profit.
- **Known relatives.** Three sleeves (SP11, SP12 and SE05) have relatives that the lab rejected on this same universe
  and these years (D01, D03, D05, D07, D08, D09, R001). Nothing here was set from their results, but 2016-2021 is
  not fresh for those mechanisms. The lockbox and the ranks 201 to 400 look are the real checks.
- **Shorting simplifications.**
  - Every name is assumed easy to borrow at 1%, with no recalls and no failed locates.
  - Rule 201 is applied as a simple test at the open.
  - Short squeezes in borrow-scarce names are not modelled.
- **Data.**
  - Alpaca's adjusted closes miss some corporate actions. The corrections table fixes the large ones; small misses
    remain as false moves of a few percent.
  - The sector map is inferred from correlations.
  - Spreads are sampled on two sessions a year (CONVENTIONS-STOCKS 11).
  - SE05 cannot tell a special dividend from a regular one.

## The shadow bot

The owner wants the frozen rules of this card to run live as a shadow bot, whatever the counted run says (relayed by
the lead, 2026-12-12). The bot's own spec is a separate document. What this card fixes:
- **Books.** A pretend $10,000 book, and beside it a coin-flip control book: one spell-preserving twin, as G3's,
  drawn live from the same choice sets with the fixed seed `[43, 3]`. A control spell ends when the real spell ends.
- **Timing and costs.** Decisions after the close and fills at the next opening auction, exactly as R3. The same
  costs, borrow fee, T-bill charge and Rule 201 as R8.
- **Data:** only the feeds of criterion (f). No new daily download. USO and UUP come from Alpaca's daily ETF bars; the
  spec's self-check compares them with the stored files (note 4 under the inclusion table).
- **Label.** It is labelled UNPROVEN unless this card passes every gate. Even then, the lockbox, the replication look
  and the red team come first (Tombstone).
- **No changes from live results.** Its rules are never changed because of live results. A changed rule is a new
  card with a new id. Its live record never rescues or re-judges this card.
- **Paper only:** no order goes to any broker.

## Tombstone

- **Judged once, as one card, under v2.** The counted run waits for the stack noise test of this card's generator
  (at most 5%) and for the v2 noise tests (`runner.check_v2_in_force`). If a test does not pass, the card waits for
  the owner.
- **If it fails any gate:**
  - It is REJECTED and written up, and Stack 2 stops.
  - No second long-short stock stack is built to find one that passes.
  - Nothing is changed after a result: no sleeve, share, band, cost or parameter. A changed rule is a new card with
    a new id and its own counted trial.
  - The shadow bot keeps running, labelled UNPROVEN, as the owner asked.
- **If it passes, these steps follow in order:**
  1. An independent audit of the run.
  2. The lockbox look (2022-01-03 onward, gates L1 to L3), only on the owner's yes.
  3. The replication look on ranks 201 to 400, only on the owner's yes.
     - It runs from S* to 2026-11-27, with the same rules and twins, and costs as R8.
     - It must make money after costs and beat its twins with p of 0.05 or less.
  4. The red-team memo.

  A paper bot that places short orders would be its own later build. It is not this card.
- **In shadow:** the bootstrap's kill rules apply. The owner is told if the book trails its control book for twelve
  months running. That leads to a review, never to a change of rules.

## Choices made in writing this card

Where the brief, the catalogs or the conventions left something open, this card takes the simplest reading that fits
the cited source. No choice was made by looking at data or results. The lead accepted Choices 1 to 34 on 2026-12-12.
Choices 1, 14, 20, 23 and 34 were then updated for the lead's decisions, and 35 was added.

1. **The inclusion rule's order.**
   - "Qualifies under (a)" in (b) means ALIVE with data held. (d) to (g) apply to every candidate.
   - "At most decisions" in (e) means more than half of them.
   - Read the other way, one outcome changes since (g): SP16 would enter (note 5 under the table). This card keeps
     the accepted reading.
2. **SP27 belongs to no cluster.** Part 8 lists the members of all seven clusters and puts SP27 in none ("sits
   between"). So (b) admits it.
3. **Event signals are clustered by their catalog `family`.**
4. **SE04 fails (e)** as well as (f): note 1 under the table. This corrects the lead's first reading.
5. **Stock returns come from the panel's corrected total returns** (`night`, `day`, the corrections table) with the
   engine's gap rule. Alpaca's `c_all` is not used. So the signals and the engine see the same moves.
6. **Fund series come from the stored daily files** (`adj_close`, `volume`), as data only. The stock panel's `ref`
   is not used, because it lacks USO and UUP. Live, USO and UUP come from Alpaca's ETF bars (note 4).
7. **Window rules.**
   - W(d): two thirds of 252 present, and the first bar on or before d-252.
   - M(m): calendar months, with two thirds present.
   - The two-thirds rule is the lab's own minimum.
   - Calendar months match the catalogs' "last month".
8. **The sector is read on the decision session**, that is, month m's map.
9. **A choice set of at least 50 keys**, so that every leg has at least 10 (criterion (e); N2's minimum).
10. **One order per sleeve**: score descending, key ascending. Sleeves long the lowest signal use its negative.
11. **The beta** is the OLS slope on daily excess returns, with an intercept, shrunk and floored as the lead wrote,
    with no upper cap. A beta is part of every choice set, because sizing reads it.
12. **SP06.**
    - The ID formula is the catalog's (UNVERIFIED).
    - The sequential sort is the paper's order: past return first, then information discreteness.
    - The first stage is twice the leg size, capped at half of N, so each leg is the lead's fifth. Da, Gurun and
      Warachka's exact sort sizes were not on any opened page.
13. **SP12.**
    - The regression window includes the scored month, which is the simplest reading of "252-session regression".
    - The month's residuals are summed and scaled by the window's residual standard deviation times sqrt(n). The
      catalog says only "divided by residual volatility".
14. **Criterion (g) reads each signal's defining sources.**
    - SP15's and SP14's edges are measured only by day and only overnight; both fail.
    - SP27's defining sources (Gervais, Kaniel and Mingelgrin; Kaniel, Ozoguz and Starks) measure the following
      month's returns round the clock, so it passes. The overnight form of Cartea et al. is a later working paper,
      not its definition.
    - The catalog reports SP16's edge as monthly returns, so it would pass (g). It is out by (b) all the same.
15. **SP19:** one calendar month of daily total returns, sample standard deviation.
16. **SP27.**
    - The formation is the last 5 sessions of the month; the reference is the 49 weeks before (245 sessions).
    - Volumes are put on one share basis with the panel's split ratios.
    - The catalog says "a day's or week's volume ÷ its trailing average". The 49-week reference is how Gervais,
      Kaniel and Mingelgrin's weekly design is usually described; it was not on a page the lab opened (UNVERIFIED).
17. **SE05's score**, (predicted dividend - trailing dividends / 12) / price, is this card's construction.
    - With a yes-or-no score, the top and bottom fifths would be filled from ties ordered alphabetically. Both legs
      would then also differ in dividend yield.
    - This score ranks payers by yield in and out of their predicted month. Both legs are dividend payers, so the
      long-short isolates the timing.
    - Predicted months use lags of 3, 6, 9 and 12 months; amounts are on today's share basis.
18. **N1:** the lead's rule, with the window rule of R1 and fund excess returns from the stored files.
19. **N2.**
    - Calendar weeks, and the 26 calendar weeks before.
    - Share volume from the stored files, with the B001 scale check.
    - The rule for adding sectors (a + b <= p), and no sign condition, as the lead's text ("highest-scoring ... lowest")
      has none.
    - Legs are whole sectors. "Live" means its inputs are defined, even in a week of cash.
20. **N3** (the lead's decision on the notes).
    - "This month" is m+1, the holding month, whose list is known at ME(m). "Three months earlier" is m-2.
    - A key not on month m-2's list counts as rank 201. The counted run and the lockbox read only `top200.csv`.
    - In the ranks 201 to 400 look, where those ranks are the universe, the same idea extends one step. A key takes
      its rank from `top200.csv` (1 to 200), or else from `ranks201-400.csv` (201 to 400), or else counts as 401.
      This keeps a stock that fell out of the top 200 from looking like a climber.
21. **The universe rule is checked on each sleeve's legs**, not on the netted book (R7).
22. **The order of the held-weight steps:** band, cap, Rule 201, halt. Rule 201's comparison uses the panel's
    share basis. A blocked short is retried at the next open.
23. **Costs** (conventions 1.4, the lead's decision on the notes).
    - The per-side charge is max(0.15 bp, the key's `rest` half-spread) + 0.35 bp, with the conventions' floor kept.
    - The spread is for the key's year, or its nearest sampled year (the earlier on a tie), from the table cut to
      2021.
    - Without a measured value, the half-spread is half a cent over the open price.
    - The borrow fee and the T-bill charge accrue in night segments over calendar days / 360, the lab's cash basis.
24. **Stopped trading is applied alike to shorts.** A failure is covered at zero.
25. **Trades are runs of the same sign.**
26. **post_publication_from is S*** (see "Baseline parameters and why").
27. **Family: forecast_combination**, as the lab's other stacks (H035, H036, H041, H042). G9 counts the trials of
    that family.
28. **Benchmark: SPY only.** G8 is reported only.
29. **The twin's details.**
    - A twin key must be eligible over the whole spell, with a fallback to the start only.
    - Twin spells never merge.
    - The draw order and the seeds are fixed as written.
    - A twin key without a beta at a later decision uses its latest earlier beta.
30. **The noise test's gates** are the five that need no card (RULES-V2, item 8).
31. **Neighbour 1.**
    - Volatility is measured over the sessions on which the sleeve held positions. This is H042's principle that a
      sleeve's volatility is that of its holding when invested; it keeps a sleeve often in cash, such as N2, from an
      outsized share.
    - At least 63 such sessions are needed, and shares stay equal until every sleeve has an estimate.
    - Paper returns are before costs and before netting.
32. **Neighbour 2:** SP06's first stage is capped at half; N2 is unchanged; the minimum of 50 is kept.
33. **G0 checks the decisions:** the targets in force from the next open. The execution constraints at that open are
    outside it.
34. **The later looks' costs follow R8's rule.**
    - The cut to 2021 exists only so that no session before the lockbox is charged a later measurement
      (`pre_lockbox_spreads`).
    - So the lockbox look reads the full `half_spread_bps_stocks.json`, whose 2022-2026 samples were taken for league
      4's final.
    - The ranks 201 to 400 look reads `half_spread_bps_ranks201-400.json`.
35. **Beta-neutral sizing is the lead's,** confirmed on 2026-12-12.
    - It comes from the owner's words ("rather than just being invested") and from the published betting-against-beta
      construction (Frazzini and Pedersen 2014, catalog SP18: the factor levers the low-beta leg and shorts the
      high-beta leg).
    - D09's lessons and bank entry R003 did not set it, so none of their data is spent for this card, and the window
      stays.

## Amendment 1 (2026-12-12, before any data run of this card)

- **What changed:** R1's volume check (bank B001) and a correction to XLF's stored volume. Nothing else.
- **Why:**
  - The card as first committed (23ce770) compared 26-week volume averages across XLF's 2016-09-19 event. The
    builder found that the check fails, and that it would fail even on correct data, because XLF's real trading
    volume rose about 75% between those windows.
  - Comparing with Alpaca's raw one-minute volumes found the actual fault: stored/raw is 1.34 before the event and
    1.05 after. Yahoo had scaled earlier volumes by the 1.231 it booked for the XLRE distribution.
  - The check now compares the stored volume with that independent count, and the correction is written in R1.
- **What was seen first:** only data checks (volumes and their ratios), as R1 asks. No return, cost, twin or gate
  of this card, its sleeves or neighbours had been computed.

## Amendment 2 (2026-12-12, before any data run of this card)

- **What changed:** one sentence under neighbour 1. "Until every sleeve has an estimate, the shares are 1/9" is read
  as a standing condition: at any month-end at which some sleeve has no estimate, every share for the next month is
  1/9. Nothing else changed.
- **Why:** the build review found that the card was silent once the start had passed. N2, often in T-bills, can fall
  under 63 held sessions in a trailing year: on the stored positions, at six month-ends (2019-07, 2019-11 to
  2020-02, 2021-04). The build already read it this way. The lead confirmed the reading before any result.
- **What was seen first:** positions and held-session counts only. No return, volatility, share, cost, twin or gate
  of this card, its sleeves or neighbours had been computed.

