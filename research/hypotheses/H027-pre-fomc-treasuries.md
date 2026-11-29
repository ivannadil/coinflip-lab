---
id: H027
title: Own long Treasuries (TLT) in the session before a scheduled FOMC announcement, out at that session's close
family: event_risk_premium
status: CARD
novelty: decay
engine: daily
strategy: pre_fomc_bond
params:
  symbol: TLT
  exit: close
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2026-01-01'
neighbors:
- label: hold through the night and sell in the opening auction of the announcement session (still hours before the afternoon statement)
  params:
    exit: open
- label: IEF
  params:
    symbol: IEF
sources:
- Pan & Peng (Dec 2025 and June 2026 drafts), SAIF working paper (search and slide excerpts only, UNVERIFIED)
- Lucca & Moench (2015), JF 70(1) (NY Fed abstract; evidence against)
- Indriawan, Jiao & Tse (2021), JBF 123 (abstract; evidence against)
- Lucca & Moench (2018), Liberty Street Economics (full post)
- Kurov, Wolfe & Gilbert (2021), FRL 40
- Hu, Pan, Wang & Zhu (2022), JFE 145(3)
drafted_as: S06
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S06-pre-fomc-treasuries.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The brief welcomes an FOMC version of the owner's "buy the rumor, sell the news" where the notes support it. In
stocks the pre-FOMC drift is WEAKENED: gone after 2015 in one study, confined to press-conference meetings up to
mid-2018 in another. The newest paper in the notes says the drift moved into long Treasuries. This draft is the
owner's rule in that market: long TLT in the session before the announcement, out before the news.

FOMC statements come in the afternoon, during the session (14:00 in recent years, market convention per the notes).
So unlike CPI and payrolls, a daily rule can also hold the night before and sell in the opening auction of the
announcement session, still before the statement. That is the owner's "day of" for FOMC, and it is the first
neighbour.

## Originality
What remains of a published effect after decay. The pre-FOMC drift (Lucca and Moench 2015) faded in stocks; this
draft looks for it where Pan and Peng say it now lives. Their sample runs from June 1989 to December 2025, which
covers the lab's whole history. So this is a replication of an unpublished claim, not an out-of-sample test, until
data after 2025 arrive.

## Mechanism
- **What Pan and Peng report** (excerpts and slides): long Treasuries earn positive, significant returns on FOMC[-1],
  the trading day before the announcement. On that day the 10-year yield moves -0.79 bp, the 2-year -0.24 bp, and
  fed funds futures +0.33 bp (insignificant). The drift runs through the term premium; unemployment uncertainty
  drives it; VIX does not predict it; the Treasury drift comes before the equity drift and predicts it.
- **Who is on the other side:** holders of duration who do not want to carry the term-premium risk that the meeting
  resolves, such as funds that cut duration or hedge rate risk before the decision. They pay whoever holds it. This
  is the same risk-bearing story as the pre-announcement premium in stocks (Hu et al.: the premium accrues before
  the news).
- **Why it would persist:** eight scheduled meetings a year, each resolving rate uncertainty at a known time, and
  duration limits that are mechanical.
- **"Sell the news":** the position is closed before the statement.

## Prediction
TLT held over the session before each scheduled FOMC announcement, from the close two sessions before to the close
of the session before, earns more, after costs and in excess of the T-bill rate, than TLT held over ordinary sessions
of the same year with the same month-end status.

## Rules
Parameters of `pre_fomc_bond`:
- `symbol`: the fund (TLT).
- `exit`: `close` (sell in the closing auction of the session before the announcement) or `open` (sell in the
  opening auction of the announcement session).

Announcement sessions A: the rows of `data/reference/fomc_dates.csv` with `scheduled` 1, as in S02 and H005.

Position, exit `close` (baseline): the weight of night[A-1] and of day[A-1] is 1. The fund is bought in the closing
auction of A-2 and sold in the closing auction of A-1. Every other segment is cash.

Position, exit `open` (neighbour): also night[A] = 1. The fund is sold in the opening auction of A, hours before the
afternoon statement.

Scheduled meetings are at least about five weeks apart, so trades never touch. Calendar only: strict.

Start and end. TLT and IEF start on 2002-07-30; the first trade is before the announcement of 2002-08-13. No trade is
open at the end of 2021 (the last 2021 announcement is on 12-15).

Dividends. TLT and IEF pay every month. If a held night (night[A-1], or night[A] for the neighbour) is an ex-dividend
night, the dividend is earned through total-return prices (`research/CONVENTIONS.md`), exactly as for any other
holding. Nothing special is done.

Position size: 100% of capital in the fund on the held segments; cash otherwise.

## When each input is known
The FOMC calendar, about a year ahead (`data/reference/fomc_dates.README.md`). No price is read.

## Baseline parameters and why
- The session before the announcement, close to close: Pan and Peng's FOMC[-1] is a daily-yield day.
- Exit at the close of A-1: the owner's "day before". The neighbour adds the last night before the statement, the
  owner's "day of", which for FOMC is still before the news.
- TLT: the long end, where a term-premium drift should be largest. IEF, the neighbour, is the 7-to-10-year fund,
  closest to the 10-year yield the paper reports.

## Coin-flip twin
Custom, stratified by month-end. For each strategy trade (session A-1 in calendar year y), a twin holds the same
segments on a session s drawn uniformly without replacement from year y's ordinary sessions with the same month-end
status:
- if A-1 is one of the last three sessions of its month (the sessions H007 holds), s is drawn from the last three
  sessions of the months of year y;
- otherwise s is drawn from the other sessions of year y.

Ordinary means: not an FOMC announcement session, not the session before one, and not a scheduled CPI or Employment
Situation release session. For the `open` neighbour the twin holds night[s], day[s] and night[s+1], and s+1 must also
be ordinary. 500 twins.

It asks whether the session before the FOMC beats ordinary sessions in the same fund and year, without crediting it
for the month-end effect H007 trades. FOMC meetings often end in a month's last week, so A-1 is often a month-end
session. The runner also reports the generic shift twins.

## Neighbours (declared before any run)
- Exit at the opening auction of the announcement session.
- IEF.

## Expected trades, costs and feasibility
155 trades: the scheduled announcements from 2002-08-13 to 2021-12-15 (a calendar count; 2020 had seven), 8 a year.
Cost: 3 bp a round trip, 24 bp of capital a year.

Feasibility and power, my arithmetic with assumptions: a -0.79 bp move in long yields, with TLT's duration of about 17
years (the author's figure, not in the notes), is about +13 bp a trade, above the 9 bp bar. With an assumed TLT daily
standard deviation of about 0.9%, the expected t-statistic over 155 trades is about 1.8, against a hurdle of 3.0. The
test can pass only if the effect is well above the reported 10-year move.

Capacity: TLT's auctions are deep next to a small account.

## Why it may fail
- Notes' verdict: Treasury pre-FOMC drift CONTESTED. One unpublished paper says yes. Lucca and Moench (no pre-FOMC
  effect in Treasuries or money-market futures) and Indriawan et al. (no pre-FOMC drift in post-crisis bond futures)
  say no.
- Read only through excerpts and slides: the PDFs did not decode, and every number is UNVERIFIED.
- No out-of-sample period before data after 2025: gate G6 can be judged only on the part of the lockbox after
  2025-12-31.
- Low power, as above.
- Overlap with H007 (TLT in the last three sessions of the month, in shadow, on watch): when an announcement falls in
  the last two sessions of a month, A-1 lies inside H007's window. The twin is stratified for this, and the report
  should give the share of trades inside H007's windows (no returns needed). H004's bond leg (IEF) is also a
  month-end holding.
- The equity version's history here: H005 (FOMC day) failed its lockbox, and H006 was REJECTED. The decay seen in
  stocks may repeat in bonds now that the pattern is written up.
- 2022, TLT's worst year, is in the lockbox.
- Crowding: FOMC days are the most watched dates in the bond market.

## t hurdle
3.0. An unpublished, unverified claim that conflicts with two peer-reviewed papers.

## Tombstone
Kill rules from the bootstrap. Retire if FOMC statements move to before the open (the `open` neighbour would then
hold the news), or if meetings stop following a published schedule.

## Sources note
Pan-Peng, Lucca-Moench (2015 and 2018), Indriawan et al., Kurov-Wolfe-Gilbert and Hu et al. are in
`research/papers/2026-11-29-macro-release-drift.md` (A1, A2, D1, D2, E3, E4) and
`research/papers/2026-11-21-calendar-overnight-and-flow-effects.md` (entry 4). `post_publication_from` is the first date
after Pan and Peng's June 1989 to December 2025 sample.
