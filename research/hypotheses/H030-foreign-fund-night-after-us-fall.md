---
id: H030
title: After a large fall in SPY's day session, own EFA from that close to the next open (Europe trades in between)
family: lead_lag
status: CARD
novelty: transplant
engine: daily
strategy: foreign_night_after_us_fall
params:
  foreign: EFA
  us: SPY
  z_entry: -1.0
  lookback: 60
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2013-01-01'
benchmarks:
- EFA
- SPY
neighbors:
- label: EEM instead of EFA
  params:
    foreign: EEM
- label: only falls of at least two standard deviations
  params:
    z_entry: -2.0
sources:
- Levy & Lieberman (2013), JBF 37(5) (abstract)
- Rapach, Strauss & Zhou (2013), JF 68(4) (CFA Institute digest)
- Jares & Lavin (2004), JFSR 25(1) (search summary, UNVERIFIED)
- Petajisto (2017), FAJ 73(1) (abstract; via the 2026-11-21 note)
- Gerig (2012), arXiv 1211.1919 (context)
drafted_as: T02
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T02-foreign-fund-night-after-us-fall.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief asks who moves first among the lab's funds and why. EFA holds European and Japanese stocks whose home
markets are closed for most of the US session. While they are closed, EFA's price can only follow US news. A
peer-reviewed study finds that country funds then move with the S&P 500 by more than their home markets later do:
an overreaction. If so, the overreaction should come back overnight, when the home markets trade.

## Originality
Transplant. Levy and Lieberman document the overreaction in country ETFs' intraday prices; their abstract does not say
whether it reverses or whether that is tradable. This draft tests the reversal on the lab's daily bars, long side only:
EFA bought at the close after a large US fall, sold at the next open. It is not H002 (SPY overnight after a down day,
REJECTED) moved to another fund: its claim is about a different fund mispriced by the time-zone gap, and its twin holds
SPY's own night on the same dates, so the generic "night after a down day" effect cancels out.

## Mechanism
- **Who moves first:** while Tokyo and the European markets are closed (all of the US session for Asia, after about
  11:30 New York for Europe), EFA's market makers price it from US index moves. In synchronised hours EFA follows its
  NAV; in non-synchronised hours the S&P 500 dominates, with an effect larger than the S&P 500's later effect on the
  foreign indexes (Levy and Lieberman).
- **Who is on the other side:** US investors who sell foreign funds with US stocks in a US sell-off, and liquidity
  providers who widen and lean on quotes when the basket cannot be arbitraged (Jares and Lavin: non-overlapping hours
  stop arbitrage; Petajisto: deviations are larger in international funds).
- **Why it would persist:** the time-zone gap is permanent; authorised participants cannot create or redeem against
  closed markets.
- **What should happen next:** Europe and Japan open during the US night and move by less than EFA did; EFA's opening
  price then reflects the home markets, so EFA's night return should beat SPY's on those nights.

## Prediction
On nights after a session in which SPY's open-to-close return was at least one standard deviation below zero, EFA's
total-return night (close to next open) beats SPY's on the same nights, and is positive after costs.

## Rules
Parameters of `foreign_night_after_us_fall`: `foreign` (EFA), `us` (SPY), `z_entry` (-1.0), `lookback` (60).

- d(t) = SPY's day segment on session t: adjusted close / adjusted open - 1 (`research/CONVENTIONS.md`).
- s(t) = the standard deviation (dividing by the number of values) of d over the 60 sessions t-60 to t-1. Needs all 60.
- z(t) = d(t) / s(t).
- If z(t) <= `z_entry`, weight 1 on the foreign fund's night[t+1]: bought in the closing auction of t, sold in the
  opening auction of t+1. Every other segment is 0. Signals on consecutive sessions give consecutive held nights
  separated by unheld days, so each is its own trade.
- **Near-close:** the signal uses SPY's close of t to decide an order in the closing auction of t. The class declares
  `near_close_proxy = True`: the price about ten minutes before the close stands in for the close, as for H004. The
  live check of that assumption applies.
- Symbols: the class lists EFA and SPY (SPY is read for the signal and held by the twin). The test starts on EFA's first
  date, 2001-08-27, plus 60 sessions.
- Dividends: EFA pays twice a year; an ex-dividend night is credited through total-return prices. Nothing special.
- Missing values: no signal if d(t) or any value in the window is missing.
- Position size: 100% on held nights.

## When each input is known
d(t): at the close of t (near-close stand-in). s(t): by the close of t-1. The order is a closing-auction order on t.

## Coin-flip twin
Custom: same nights, coin flip for the fund. For each strategy trade, a twin holds EFA's night with probability one half
and SPY's night otherwise, on exactly the same date. 500 twins. What it randomises: which fund is held after the US
fall. It asks whether the foreign fund, mispriced by the time-zone gap, beats the US fund on the same nights. Costs are
the same for both. The runner also reports the generic shift twins.

## Baseline parameters and why
- SPY's day segment as the US move: the daily bars cannot isolate the hours after the European close; the open-to-close
  move contains them and is the closest the daily engine can measure. Its synchronised first two hours dilute the
  signal (see Why it may fail).
- One standard deviation, 60 sessions: a large move relative to the last three months, frequent enough to trade about
  forty times a year. The two-standard-deviation neighbour keeps only big sell-offs.
- EFA as baseline: its holdings close after the US open (Europe) or before it (Japan). EEM, the neighbour, has Asian
  holdings closed for the whole US session but Latin American ones open, and costs more.
- The night only: the reversal should come while the home markets trade, before the next US open. Holding the next day
  would add synchronised hours in which EFA follows its NAV.

## Expected trades, costs and feasibility
About 15% of sessions have z <= -1 (my estimate for a roughly normal day return): about 38 trades a year, about 770 from
late 2001 to 2021. Cost 3 bp a round trip, about 1.1% of capital a year. The two-standard-deviation neighbour has
about 5 a year. Feasibility needs about 9 bp a trade; no source gives the size of the reversal.

## Why it may fail
- Notes' verdict: CONTESTED. One peer-reviewed abstract documents the overreaction; whether it reverses is not on the
  page, and the sample and funds are unknown.
- EFA's night also contains US futures trading and the next day's European news; a US sell-off that continues
  overnight (2008) drags both funds.
- High-frequency arbitrage between US futures and foreign futures may now remove the overreaction within the session
  (Gerig: HFT synchronises related prices).
- US leads foreign markets at a monthly horizon (Rapach, Strauss and Zhou), which points to continuation, not reversal,
  at longer horizons.
- The near-close stand-in: a sell-off in the last ten minutes can be missed or invented.
- Registry: H002 (REJECTED) held SPY's night after a down day. The twin is built so that SPY's night is the yardstick,
  so a pass here cannot come from H002's effect.

## t hurdle
3.0. A transplant with no published return test.

## Tombstone
Kill rules from the bootstrap. Retire if EFA's main markets come to trade during US hours (for example an extended
European session), or if the share of EFA's index in non-synchronised markets changes by more than half.

## Sources note
Levy-Lieberman, Rapach-Strauss-Zhou and Jares-Lavin are in `research/papers/2026-11-29-lead-lag-among-the-funds.md`
(topic 6); Gerig in `research/papers/2026-11-28-intraday-rules-that-trade-often.md` (topic 3); Petajisto in
`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 9). All read as abstracts or summaries.
`post_publication_from` is the publication year of Levy and Lieberman (their sample is not on the page).
