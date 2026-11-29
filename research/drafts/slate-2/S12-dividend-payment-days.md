---
id: S12
title: Own SPY on the days when the most S&P 500 dividends are paid out
family: month_payment_cycle
status: AWAITING_DATA
novelty: replication
engine: daily
strategy: dividend_payment_pressure
params:
  symbol: SPY
  quantile: 0.8
  window: 252
  hold_sessions: 1
'null': custom
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2021-01-01'
neighbors:
- label: top tenth of payment days only
  params:
    quantile: 0.9
- label: hold the payment session and the next one (two sessions)
  params:
    hold_sessions: 2
sources:
- Hartzmark & Solomon (2025), "Market-Wide Predictable Price Pressure", AER 115(9) (EconPapers abstract; Chicago Booth Review summary of the 2021 draft)
- Hartzmark & Solomon (2013), JFE 109(3) (abstract; CXO summary)
- Choi, Lou, Hong & Mukherjee, ASSA 2022 working paper (excerpts, UNVERIFIED)
---

## Status: AWAITING_DATA, and what is missing
Dividend payment dates and amounts for every S&P 500 member, with point-in-time membership and market values: CRSP
(paid) or constituent dividend histories with payment dates (a download). The lab's daily files carry only each fund's
own ex-date dividend. Without the members' payment calendar the signal cannot be computed. This draft does not count
toward the slate's 8 to 14.

## Why it is here
The notes call it "the one published, index-level, calendar-predictable flow effect found in this pass that applies
directly to SPY" (scheduled-flows note, F3). It is a scheduled flow with a named buyer, which is the kind of edge the
owner's brief asks for.

## Mechanism
- **Who trades predictably:** investors who receive cash dividends and reinvest them on the payment day: dividend
  reinvestment plans, index funds putting distributions back to work, and individuals. Payment dates are announced
  weeks ahead, and the reinvestment does not depend on price.
- **What is documented:** dividend payments predict higher value-weighted market returns; top-quintile payment days
  earn about four times the bottom quintile; the effect holds internationally and is stronger when reinvestment is
  high and market liquidity is low; the implied price multiplier is about 1.9 (AER 2025 abstract). Booth's summary of
  the 2021 draft (1926 to 2020, plus 58 markets): about 8 bp on high-dividend days and over 17 bp a day in the
  highest-dividend weeks, against about 4 bp on a typical day.
- **Who is on the other side:** whoever sells to the reinvestors on those days and is paid by a temporarily higher
  price.
- **Why it would persist:** dividends keep being paid on announced dates, and reinvestment is automatic for much of
  the money.

## Prediction
SPY held on sessions in the top fifth of aggregate dividend payments earns more, after costs, than SPY held on
sessions at the same position in other months of the same year.

## Rules (as they would run once the data exist)
- PAY[t]: the total dollar dividends paid on session t by S&P 500 members (point-in-time membership), divided by the
  index's total market value at the close of t-1. Payment dates and amounts are declared in advance, so PAY[t] is
  known before session t.
- Signal for session t: PAY[t] is at or above the `quantile` (0.8) of PAY over the previous `window` (252) sessions.
- Position: if the signal is on for t, weight 1 on night[s] and day[s] for s = t to t + `hold_sessions` - 1: bought in
  the closing auction of t-1, sold in the closing auction of t + `hold_sessions` - 1. Holdings that join form one trade.
- Strict: the signal uses only declared payment dates and the previous close's market values.
- Dividends: SPY's own ex-dates are handled through total-return prices (`research/CONVENTIONS.md`); they are not the
  signal.
- Position size: 100% of capital while held.

## Coin-flip twin
Custom: for each held session, a twin holds a session of the same year with the same position in its month (the same
session number counted from the month's start), drawn without replacement from sessions whose signal is off. 500
twins. Many large firms pay near the start or the middle of a month, and H003 (the turn of the month) was REJECTED
here. Matching each twin session's position in the month means the strategy gets no credit for a turn-of-the-month or
mid-month pattern; only the size of the day's payments differs between the rule and its twins.

## Expected trades and costs
About 50 on-sessions a year by construction (a fifth of sessions), fewer trades where they join. Cost: perhaps 1% to
1.5% of capital a year at 3 bp a round trip (my estimate).

## Why it may fail
- Published in 2025 with data to 2020, and untested since (notes' verdict: ALIVE).
- Payment days cluster at month starts and mid-month, so the rule may only re-find the turn-of-month and mid-month
  patterns: H003 was REJECTED, and the notes rate mid-month flows CONTESTED (Choi et al., excerpts).
- The reported gaps are a few basis points a day, close to the 3 bp round trip, so the lab's feasibility bar (three
  round trips a trade) may not be met.

## t hurdle
2.0. A replication of a peer-reviewed effect (AER 2025), on years after its sample, if the data are bought or built.

## Tombstone
Kill rules from the bootstrap. Retire if dividend reinvestment practice changes broadly, for example if index funds
move away from same-day reinvestment.

## Sources note
Hartzmark and Solomon (2013, 2025) and Choi et al. are in `research/papers/2026-11-29-scheduled-flows.md` (topics E1,
F1 and F3). `post_publication_from` is the first date after the 1926 to 2020 sample.
