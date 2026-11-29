---
id: H032
title: Own SPY over the sessions between the last sale that settles before a quarterly tax date and the tax date's close
family: month_payment_cycle
status: CARD
novelty: intersection
engine: daily
strategy: tax_date_settlement_window
params:
  symbol: SPY
  dates: individual_and_corporate
  extra_sessions: 0
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '1995-01-01'
neighbors:
- label: hold one session more (through the close after the tax date)
  params:
    extra_sessions: 1
- label: corporate dates only (15 Apr, Jun, Sep, Dec)
  params:
    dates: corporate
sources:
- Etula, Rinne, Suominen & Vaittinen (2020), RFS 33(1) (abstract; slides excerpt)
- Anbil, Anderson & Senyuz (Feb 2020), FEDS Notes (full HTML)
- Huther, Pettit & Wilkinson (Dec 2019), FEDS Notes (full HTML)
- Cataldo (1996), Virginia Tech dissertation (abstract)
- Practitioner tax-day figures (Investing.com, Bankrate, Barclays via Yahoo; excerpts, UNVERIFIED; conflicting)
drafted_as: T04
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T04-tax-date-settlement-window.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief lists quarterly estimated-tax and April tax dates. On those dates firms and households move tens of billions of
dollars to the Treasury on one day (the Treasury's cash rose about $145bn in one day around 15 April 2026; reserves fell
about $120bn over two days around 16 September 2019). Cash needed on a fixed date must be raised by selling assets a
settlement cycle earlier. This draft holds SPY over the sessions after that last useful sale and up to the tax date.

## Originality
Intersection. The peer-reviewed "dash for cash" mechanism (Etula et al.: payment dates plus the settlement lag set the
selling day, and prices recover after it) applied to the tax calendar, where the Fed notes document the size of the cash
need but nobody has measured stock returns since a 1996 dissertation. Not H003 (turn of the month, REJECTED): the
windows sit in mid-month, and the twin excludes month-turn sessions.

## Mechanism
- **Who trades predictably:** taxpayers who must have cash on the due date. A sale on session S settles s sessions
  later, so the last sale that can fund a payment due on T is made s sessions before T. Selling for the payment ends
  with that session.
- **What follows:** with the forced selling over, the price pressure it caused reverses (Etula et al. find this pattern
  around month-end cash needs in stocks and bonds, and that institutions lose about $30bn a year by it).
- **Who is on the other side:** liquidity providers who bought from the sellers and are paid by the reversal.
- **Why it would persist:** tax dates and settlement cycles are fixed by law and regulation.
- **Doubt:** corporate taxes are paid mostly from cash and money-market holdings, which drains repo and fund markets
  (the Fed notes) without forcing stock sales; stock selling is most plausible in April, when households pay tax on
  capital gains.

## Prediction
SPY's return over the s sessions that end with a tax date's close exceeds its return over same-length windows at
ordinary positions of the same calendar month, enough for a positive excess return after costs on five trades a year.

## Rules
Tax dates T, computed by the lab:
- `individual_and_corporate`: the 15th of January, April, June, September and December (individual estimated tax:
  Jan, Apr, Jun, Sep; corporate estimated tax for calendar-year firms: Apr, Jun, Sep, Dec; the April individual filing
  deadline is the same day). `corporate`: April, June, September and December only.
- If the 15th is not an NYSE session, T = the next NYSE session (the statutory rule moves a due date to the next
  business day).
- Not modelled, stated as a choice so that no download is needed: the IRS business-day calendar differs from the NYSE's
  (federal holidays such as Columbus Day; Washington DC's Emancipation Day moved the April deadline to the 17th or 18th
  in 2007, 2011, 2016 and 2017, UNVERIFIED in the notes), and the pandemic postponements of 2020 and 2021 (UNVERIFIED in
  the notes). The report lists these years' trades separately (descriptive, not a trial).

Settlement cycle s, by the date of T: 3 sessions if T is before 2017-09-05; 2 from 2017-09-05 to 2024-05-27; 1 from
2024-05-28 (T+3, T+2, T+1; the T+2 start date is the author's, UNVERIFIED in the notes).

Window: S* = the session s sessions before T. Weight 1 on the night and day segments of every session after S* up to and
including T, plus `extra_sessions` more sessions after T: bought in the closing auction of S*, sold in the closing auction
of the last held session. Calendar only: strict.

Start: SPY from 1993-01-29; the first T is 1993-04-15. Dividends: SPY's ex-dates (around the third Friday) can fall in a
June, September or December window; total-return prices handle them.

Position size: 100% on held segments.

## When each input is known
Only the calendar and the settlement rule, both fixed in advance.

## Coin-flip twin
Custom: same month, ordinary position. For each trade (a window of L sessions in month M), a twin holds a window of L
consecutive sessions in month M whose first session is drawn uniformly from those that keep the whole window at least
four sessions from the start and the end of the month, outside the rule's window, and free of scheduled FOMC, CPI and
Employment Situation sessions and monthly option-expiration sessions. If no start qualifies, the event-session
condition is dropped for that trade, and the report counts how often. 500 twins.

What it randomises: where in the month the window sits. It keeps the month (so April and December seasonality is in both)
and the window's length and costs.

## Baseline parameters and why
- Dates: every quarterly due date the notes list. The corporate-only neighbour drops January, when only individuals pay.
- The window from the last useful sale to the due date: Etula et al.'s mechanism, set by the settlement cycle in force.
- No extra sessions: the reversal starts once the selling stops; the neighbour holds one more session in case the
  selling runs to the last day (some payments are made from earlier cash).

## Expected trades, costs and feasibility
5 windows a year, about 145 from 1993 to 2021 (calendar count; 116 for the corporate neighbour). Each window is 3 sessions
before September 2017 and 2 after. Cost 3 bp a round trip, 0.15% of capital a year. No source gives a size; the lab's
bar is 9 bp a trade.

## Why it may fail
- Notes' verdict: CONTESTED for stock returns (a 1996 dissertation and practitioner figures that disagree); ALIVE for
  money-market drains only.
- The windows often contain mid-month events: CPI releases, and June, September and December FOMC meetings; the rule
  holds them when they coincide, the twin avoids them.
- Two exact dates are approximations: the IRS business day, and the T+2 start.
- Five trades a year give little power.

## t hurdle
3.0. No published return test on this calendar.

## Tombstone
Kill rules from the bootstrap. Retire if estimated-tax due dates move or if settlement moves to same-day (T+0), which
removes the lag the window is built on.

## Sources note
Etula et al., both FEDS Notes, Cataldo and the practitioner figures are in
`research/papers/2026-11-29-payment-and-tax-calendars.md` (A1, D1 to D4, timing table). `post_publication_from` is the
first date after Cataldo's 1930 to 1994 sample.
