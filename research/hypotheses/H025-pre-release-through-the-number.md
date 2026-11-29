---
id: H025
title: Own SPY in the session before a CPI or payrolls release and through the night of the number, out at the next open (the owner's "day of")
family: event_risk_premium
status: CARD
novelty: transplant
engine: daily
strategy: pre_release_run_up
params:
  symbol: SPY
  reports: CPI,EMPSIT
  lead: 1
  exit: open
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2018-06-01'
neighbors:
- label: run-up of five sessions (one trading week)
  params:
    lead: 5
- label: payrolls only
  params:
    reports: EMPSIT
sources:
- Hu, Pan, Wang & Zhu (2022), JFE 145(3) (NBER abstract; numbers from search excerpts)
- Lucca & Moench (2015), JF 70(1) (NY Fed abstract)
- Savor & Wilson (2013), JFQA 48(2)
- Ai, Bansal & Guo (2023), NBER w31923
- Londono & Samadi (2025), FEDS Notes (full HTML)
- Cocoma (2026), JFQA 61(4) (abstract)
- Ederington & Lee (1996), JFQA 31(4) (excerpts)
- Kurov, Sancetta, Strasser & Wolfe (2019), JFQA 54(1) (abstract)
- Anonymous on the pages seen, "Is There a Macro-Announcement Premium?", Management Science (2025/26) (excerpt; evidence against)
drafted_as: S04
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S04-pre-release-through-the-number.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The owner's idea, in his words (`BRIEF.md`):

> One of your questions, owning SPY on Inflation and Jobs report days... There is a saying in trading... "Buy
> the Rumor and Sell the News"... I wonder if being long leading up to these report and switching the day of or
> the day before the news releases would be fruitful.

This is his "switching the day of" version: be long into the release and sell on the release day. CPI and the
Employment Situation (payrolls) come out at 08:30 New York time, an hour before the 09:30 open, and the lab has no
pre-market prices. The first moment a daily rule can sell on the release day is the 09:30 opening auction, an hour
after the number. So this version holds through the number. S08 is his other version, out at the close the day
before, which never holds the number.

## Originality
Transplant, and the rule is the owner's, not the lab's discovery. A pre-announcement drift is documented before FOMC
statements (Lucca and Moench) and, overnight, before payrolls, ISM and GDP (Hu et al.). This draft moves the idea to
the regular session before an 08:30 release and adds the night of the number. That is a thin claim to novelty, and
the draft says so.

## Mechanism
- **"Buy the rumor."** Hu, Pan, Wang and Zhu find that before payrolls, ISM and GDP releases the market earns a
  premium for "impact uncertainty", uncertainty about how much the news will move prices, which builds before the
  release. Per search excerpts: 10.1 bp per payrolls release from the previous 16:00 close to 08:25, against 0.69 bp
  on ordinary nights, with no abnormal variance before the number. Cocoma (2026) gives a theory for a rise just
  before any scheduled announcement, whatever the news: investors who disagree stop learning when the announcement
  is imminent, which lifts the risk premium. Implied volatility rises before scheduled releases and falls after
  them (Ederington and Lee 1996; the notes rate this ALIVE).
- **Who is on the other side:** holders who will not carry the number. Savor and Wilson's reading: someone who does
  not want the release's risk sells or stays out before it, and whoever holds is paid. Risk limits on scheduled
  events, and protection bought ahead of the release, are the usual forms.
- **Why it would persist:** the release time is fixed, the risk it resolves comes back every month, and limits on
  scheduled risk are written into risk systems, not decided each time.
- **"Sell the news."** Hu et al. find post-announcement returns small and insignificant despite high variance (search
  summary): after the number, holding adds risk without return. So the rule sells at the first chance.
- **What the window holds:** night[P] and day[P], the run-up session, which has no documented premium for CPI or
  payrolls; then night[N], which contains Hu et al.'s pre-release hours (16:00 to 08:25) and the first hour of
  reaction (08:30 to 09:30), where they put the variance.

## Prediction
When a scheduled CPI or Employment Situation release is due at 08:30 on date D, SPY held from the close two sessions
before D to the opening auction of the first session on or after D earns more, after costs and in excess of the
T-bill rate, than SPY held over the same pattern of segments at ordinary times of the same year.

## Rules
Parameters of `pre_release_run_up` (shared with S08):
- `symbol`: the fund held (SPY).
- `reports`: "CPI,EMPSIT" (both), or one of them.
- `lead`: the number of sessions in the run-up (1).
- `exit`: `open` (this draft: out at the opening auction after the number) or `close` (S08).

Release dates. The rows of `data/reference/macro_release_dates.csv` whose `report` is in `reports` and whose
`scheduled` value is not 0, exactly as in H013 and `qlab.strategies.incubator.load_macro_dates`. Rows with
`scheduled` 0 (13 delayed or moved releases) are left out because their dates were not on the calendar in advance.
Every row kept has `time_et` 08:30; the only other time in the file (1998-11-05, 13:30) has `scheduled` 0.

For each release date D:
- P(D) is the last session strictly before the calendar date D. Its closing auction is the last trade before the
  number.
- N(D) is the first session on or after D. Its opening auction is the first regular-session trade after the number.
  Usually N(D) = D. When D is not a session (ten releases from 1994 to 2021 fell on Good Friday; H013 erratum 1),
  P(D) is the Thursday before and N(D) the Monday after.
- The run-up R(D) is the `lead` sessions ending with P(D). With lead 1 it is P(D) alone.
- The release night of D is night[N(D)]. The 08:30 number falls inside it.

Weights, for exit `open`:
- day[s] = 1 if s is in the run-up R(D) of some release D in the set.
- night[s] = 1 if s is in some run-up R(D), or if s = N(D) for some release D in the set.
- Every other segment is 0 (cash).

So with lead 1, each trade buys SPY in the closing auction of the session before P, holds night[P], day[P] and
night[N], and sells in the opening auction of N. Held segments that join (for example a run-up that ends on the
session right after another release) form one trade, with no sale and re-purchase in between. With lead 5, a run-up
that contains another release's session simply holds through that number too, which is consistent with this version.

Calendar only. Every order (the closing auction where a trade starts, the opening auction where it ends) is fixed by
the calendar, so the rule is strict.

Start and end. The calendar starts with the release of 1994-02-04, so the first trade buys at the close of
1994-02-02. The SPY test starts on 1993-01-29 and holds nothing in 1993. A position open on 2021-12-31 pays no exit
cost (`research/CONVENTIONS.md`).

Dividends. SPY's ex-dividend dates (usually the third Friday of March, June, September and December) can fall inside
a held window: a CPI run-up session can be an expiration Friday, and five-session run-ups (the neighbour) often
contain one. The dividend is earned through total-return prices, credited in the ex-date's night segment
(`research/CONVENTIONS.md`); a window that is in cash that night neither earns the dividend nor suffers the price
drop. Nothing special is done.

Position size: 100% of the bot's capital in SPY while held; cash otherwise.

## When each input is known
The BLS publishes each year's release schedule in advance (`data/reference/macro_release_dates.README.md`: the
scheduled dates for December 2026 to December 2027 were already in the file on 2026-11-27). A moved release
(`scheduled` 0) had no date on the calendar in advance and is left out. No price is read.

## Baseline parameters and why
- `lead` 1, only the session before: every documented pre-announcement window in the notes sits in the last hours
  before the number (Hu et al.: the previous close to 08:25; Kurov et al.: the last 30 minutes; for FOMC, Lucca and
  Moench 2018: from the open of the day before). The notes give no multi-day run-up for CPI or payrolls. One session
  is the shortest run-up a daily rule can hold that ends right before the number.
- `exit` open: the owner's "day of", the earliest sale after an 08:30 number that daily bars allow.
- CPI and payrolls together: the owner's two reports.
- Neighbours: `lead` 5, a trading week, which reads "leading up to" as days and matches Hu et al.'s report that
  uncertainty (VIX) builds over up to six business days before FOMC announcements; and payrolls only, the one of
  the two reports for which the notes document a pre-release premium (CPI's status in Hu et al. is UNVERIFIED).

## Coin-flip twin
Custom: same pattern, ordinary dates. A trade is a run of consecutive held segments (with lead 1: night, day, night
over two consecutive sessions). For each strategy trade, a twin places the identical sequence of segments at a start
session drawn uniformly without replacement from the same calendar year, among the starts for which every session the
placed trade touches is ordinary. Ordinary means: not a CPI or Employment Situation release session N(D) (any row with
`scheduled` not 0, whatever `reports` is), not in any run-up R(D) of the run's own calendar, and not a scheduled FOMC
announcement session. Twin trades may not overlap or touch one another; a draw that would is redrawn (at most 100
tries; if none fits, that twin skips the trade and the runner logs it). A neighbour's twins use that neighbour's own
calendar and trade shapes. 500 twins.

What it randomises: the dates. It asks whether the run-up and the night of the number pay more than the same holding
pattern at ordinary times of the same year. The runner also reports the generic shift twins.

## Neighbours (declared before any run)
- `lead` 5.
- Payrolls only.

## The overlap with H013, declared
H013 (REJECTED) held night[D] and day[D] of each release session. Its declared night-only neighbour, "close before
the release to the open of the release session", is exactly this draft's last segment, night[N]. The only difference
is the ten Good Friday releases, for which H013 held nothing and this draft holds Thursday's close to Monday's open.
So this draft is S08 plus H013's night-only neighbour.

It is not H013 with a filter: it drops H013's release-day session and adds the session before, which is the owner's
own idea, requested in the brief. The author has seen only H013's registry line and its headline in
`PROJECT_STATUS.md` (mean +1.49% a year, rejected on seven gates), never the night-only neighbour's own result.

## Expected trades, costs and feasibility
About 24 trades a year from 1994: 662 run-ups from February 1994 to December 2021 (the calendar rows counted in
H013's card and erratum; a little fewer trades where two windows join). Cost: 3 bp a round trip, about 72 bp of
capital a year.

Feasibility and power, my arithmetic, with assumed volatilities (about 1.2% for an SPY session, consistent with the
lab's holding-SPY figure of a 0.51 Sharpe ratio at +9.58% a year; about 0.8% for a release night): the only
documented part of the window is Hu et al.'s payrolls night, about 10 bp. Averaged over CPI (unknown) and payrolls,
that is perhaps 5 to 10 bp a trade against a 9 bp bar. At that size the expected t-statistic over 1994 to 2021 is
about 1.4, against a hurdle of 3.0. The test can pass only if the effect is about twice the documented one.

Capacity: SPY's auctions are very deep.

## Why it may fail
- Notes' verdicts: "sell the news" at 08:30 releases is CONTESTED; Hu et al.'s overnight drift is CONTESTED (sample to
  2018, CPI unverified). The announcement-day premium held through the release is ALIVE in option prices through July
  2025 (Londono and Samadi), but its realized size is disputed (Management Science, 2025/26: mostly the policy surprise
  plus noise).
- Lucca and Moench (abstract): other major US macro announcements give no pre-announcement excess returns in stocks.
  Hu et al. say that null came from measuring only regular-session returns; the run-up session here is a regular
  session.
- The night of the number includes the reaction hour, 08:30 to 09:30, where Hu et al. put the variance, not the mean.
- An opposite story is on record: short-dated hedges bought before the print and lifted after it (CME, Hedgeye,
  Nasdaq/ORATS, PRACTITIONER), which would push prices down before the number and up after it.
- The graveyard. H013 (holding the release session, close to close) was REJECTED on seven gates and shares this
  draft's final night. H005 (FOMC day) failed its lockbox look; H006 (FOMC day when VIX is high) and H011 (the
  session before a holiday) were REJECTED. Holding SPY around scheduled days has failed repeatedly here.
- Low power, as above.
- Crowding: "buy the rumor, sell the news" is one of the most repeated sayings in trading.

## t hurdle
3.0. The owner's rule is not a published effect: Hu et al.'s window cannot be traded with regular-session prices,
and the run-up session has no published premium.

## Tombstone
Retire if the BLS changes the 08:30 release time or stops publishing on a fixed schedule; kill rules from the
bootstrap.

## Sources note
Hu et al., Lucca-Moench, Savor-Wilson, Ai-Bansal-Guo, Londono-Samadi, Cocoma, Ederington-Lee, Kurov et al., the
Management Science paper and the practitioner volatility pages are in
`research/papers/2026-11-29-macro-release-drift.md` (topics A1 to A5, B1, B2, B4, C1, C5, C6). Most were read as
abstracts or search excerpts. `post_publication_from` is the first date after Hu et al.'s September 1994 to May 2018
sample.
