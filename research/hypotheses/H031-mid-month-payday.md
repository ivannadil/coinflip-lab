---
id: H031
title: Own SPY over the session after the mid-month payday (bought at the payday close, sold at the next close)
family: month_payment_cycle
status: CARD
novelty: decay_remainder
engine: daily
strategy: mid_month_payday
params:
  symbol: SPY
  hold_sessions: 1
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2019-01-01'
neighbors:
- label: hold two sessions after the payday
  params:
    hold_sessions: 2
sources:
- Ma & Pratt (2017/2018), "Payday Anomaly", SSRN 3257064, working paper (Quantpedia page; Alpha Architect excerpt)
- Choi, Hong, Lou & Mukherjee (2021 draft), ASSA 2022 working paper (excerpt)
- Carnes, Krupa & Green, J. Accounting, Auditing & Finance (USC summary)
- Etula, Rinne, Suominen & Vaittinen (2020), RFS 33(1) (abstract; mechanism)
drafted_as: T03
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T03-mid-month-payday.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief lists paydays and the 15th of the month. A working paper finds the 16th of the month to be one of the best
days of the month for the S&P 500, which it ties to semi-monthly pay on the 15th and retirement contributions
invested the next day, and reports the effect fading in the 2010s. This draft tests what is left, with the payday moved
to the business day employers actually pay.

## Originality
What remains of a published effect after decay. Ma and Pratt's own sample runs from the 1950s to the 2010s and they
report the 16th "less prominent in the 2010s", which they attribute to employers moving to biweekly pay. The lab's
1993 to 2021 test, and its 2019 to 2021 slice in particular, measures the remainder. It is not the turn of the month
(H003, REJECTED) or the D-10 to D-5 window (H009, REJECTED): the held session is in the middle of the month and the twin
excludes month-turn sessions.

## Mechanism
- **Who trades predictably:** employees paid on the 15th whose payroll deductions go to 401(k) and similar plans. The
  plan receives the money at the end of payday and invests it the next business day, mostly in index-tracking funds
  (Ma and Pratt's account). Target-date and S&P 500 index funds then buy the index.
- **Supporting evidence:** stocks heavily held by retirement funds earn more in the middle of the month (Choi et al.,
  excerpt). Months with extra paychecks bring higher retail fund inflows (Carnes et al., peer-reviewed, fund flows only).
- **Who is on the other side:** liquidity providers who sell to the scheduled, price-insensitive buying.
- **Why it would persist:** pay schedules are fixed by employers and contributions are automatic.
- **Why it may be gone:** biweekly pay spreads contributions across Fridays, and a flow on a known date invites
  front-running.

## Prediction
SPY's return over the session after the mid-month payday (night and day) exceeds its return on ordinary sessions of the
same weekday and year, enough for a positive excess return after costs on twelve trades a year.

## Rules
Calendar, for each month:
- P (payday) = the 15th if it is an NYSE session; otherwise the last NYSE session before the 15th (employers pay early
  when payday falls on a weekend or holiday; common practice, UNVERIFIED in the notes).
- I (investment session) = the first NYSE session after P.
- Examples: 15th on a Saturday: P = Friday the 14th, I = Monday the 17th. 15th on a Monday holiday: P = Friday the 12th,
  I = Tuesday the 16th.

Position: weight 1 on night[I] and day[I], and with `hold_sessions` 2 also on night and day of the session after I.
Bought in the closing auction of P, sold in the closing auction of the last held session. Calendar only: strict.

Start: SPY from 1993-01-29; first trade in February 1993. No trade is open at 2021-12-31.

Dividends: none of SPY's quarterly ex-dates falls on I except by coincidence (they are near the third Friday); total-return
prices handle any that does.

Position size: 100% on held segments.

## When each input is known
Only the calendar: P and I are fixed years ahead.

## Coin-flip twin
Custom: same weekday, same year, ordinary sessions. For each trade (calendar year y, I on weekday w), a twin holds the
same segments on a session drawn without replacement from year y's sessions that have weekday w and are not: among the
first three or last three sessions of their month, a scheduled FOMC, CPI or Employment Situation session (rows with
`scheduled` not 0), a monthly option-expiration session (`qlab.cal.opex_days`), or an I session of the rule. With
`hold_sessions` 2 the twin holds the drawn session and the one after it. 500 twins.

What it randomises: which session of that weekday is held. Month-turn sessions are excluded so that twins do not pick up
the turn-of-month pattern, and event sessions so that they do not pick up announcement premia.

## Baseline parameters and why
- The 15th as payday and the next session as the investment day: Ma and Pratt's mechanism (pay on the 15th,
  contributions invested on the 16th).
- Earlier session when the 15th is closed: payroll practice; it keeps one trade every month.
- One session: the paper's effect is on a single calendar day. The neighbour holds two, in case plan investing spreads.

## Expected trades, costs and feasibility
12 a year, about 347 from February 1993 to December 2021 (calendar count). Cost 3 bp a round trip, 0.36% a year.
Feasibility: Alpha Architect's excerpt gives +0.14% a day on the 16th in 1950 to 2018, against about 0.04% on a typical
day, so about 10 bp of excess a trade, just above the 9 bp bar. Power, my arithmetic with a 1.2% daily standard
deviation: at 10 bp the expected t-statistic over 347 trades is about 1.5, below the hurdle; the effect would have to be
about twice the published size to clear 3.0.

## Why it may fail
- Notes' verdict: CONTESTED. One unrefereed paper, read through secondary pages, which reports its own decay.
- Biweekly pay (the authors' own explanation of the decay).
- Mid-month sessions often carry CPI releases (about the 10th to 15th) and June, September and December FOMC meetings;
  the rule holds those sessions when they coincide, the twin does not.
- Low power (above).

## t hurdle
3.0, as slate 2 set for unrefereed sources read only through summaries (S01, S11). A peer-reviewed version would make it
a replication at 2.0.

## Tombstone
Kill rules from the bootstrap. Retire if a payroll survey shows semi-monthly pay below a tenth of US private payrolls.

## Sources note
Ma-Pratt and Choi et al. are in `research/papers/2026-11-29-payment-and-tax-calendars.md` (C1, C2) and
`research/papers/2026-11-29-scheduled-flows.md` (E1); Carnes et al. in the latter (E2); Etula et al. in the former (A1).
`post_publication_from` is the first year after the Alpha Architect sample (1950 to 2018).
