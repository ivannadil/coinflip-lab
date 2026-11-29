---
id: H028
title: Own SPY in the session before a CPI or payrolls release, out at that session's close (the owner's "day before")
family: event_risk_premium
status: CARD
novelty: transplant
engine: daily
strategy: pre_release_run_up
params:
  symbol: SPY
  reports: CPI,EMPSIT
  lead: 1
  exit: close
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
- Lucca & Moench (2015), JF 70(1) (NY Fed abstract; evidence against)
- Cocoma (2026), JFQA 61(4) (abstract)
- Lucca & Moench (2018), Liberty Street Economics (full post)
- Kurov, Sancetta, Strasser & Wolfe (2019), JFQA 54(1) (abstract)
- Ederington & Lee (1996), JFQA 31(4) (excerpts)
- Savor & Wilson (2013), JFQA 48(2)
drafted_as: S08
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S08-pre-release-run-up.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The owner's idea, in his words (`BRIEF.md`):

> One of your questions, owning SPY on Inflation and Jobs report days... There is a saying in trading... "Buy
> the Rumor and Sell the News"... I wonder if being long leading up to these report and switching the day of or
> the day before the news releases would be fruitful.

This is his "switching ... the day before" version: be long in the run-up and sell at the close of the session
before the release. CPI and payrolls come out at 08:30 New York time, before the open, so a position held over the
night before the release session would hold through the number. This version never does: it is always in cash when
the number comes out. S04 is his other version, which holds through the number and sells at the next open.

## Originality
Transplant, and the rule is the owner's. A pre-announcement drift is documented before FOMC statements, from the
morning of the day before in recent years (Lucca and Moench 2018), and overnight before payrolls, ISM and GDP (Hu et
al.). This draft moves the idea to the regular session before an 08:30 release, the only pre-release window a daily
rule can hold while staying out of the number. A thin claim to novelty.

## Mechanism
- **"Buy the rumor."** A risk premium that builds as a scheduled release approaches. Hu et al. call it a premium for
  "impact uncertainty", uncertainty about how much the news will move prices. Cocoma (2026) derives an upward drift
  just before any scheduled announcement, whatever the news, with low volatility and low volume, because investors
  who disagree stop learning when the announcement is imminent. Implied volatility rises before scheduled releases
  (Ederington and Lee 1996; ALIVE in the notes).
- **Who is on the other side:** holders who cut exposure or hedge as the number approaches. On Savor and Wilson's
  reading, someone who does not want the release's risk sells or stays out before it.
- **Why it would persist:** the release dates are fixed and published, and limits on scheduled risk are mechanical.
- **"Sell the news," and more:** the position is closed before the number, so it carries none of the post-release
  variance (Hu et al.: post-announcement returns are small and insignificant despite high variance).
- **What the window holds, and what it misses:** night[P] and day[P], the session before the release. It does not
  hold the night before the number, which is where Hu et al. measured their premium (16:00 to 08:25). So this draft
  tests whether any "rumor" premium reaches back into the previous regular session.

## Prediction
When a scheduled CPI or Employment Situation release is due at 08:30 on date D, SPY held over the last session before
D (from the close two sessions before D to the close of the session before D) earns more, after costs and in excess
of the T-bill rate, than SPY held over the same pattern of segments at ordinary times of the same year.

## Rules
The class `pre_release_run_up`, its parameters, the release dates, P(D), N(D), the run-up R(D) and the release nights
are defined exactly as in S04 (same file, same `scheduled` rule, same treatment of the ten Good Friday releases). The
only difference is `exit` = `close`.

Weights, for exit `close`:
- day[s] = 1 if s is in the run-up R(D) of some release D in the set.
- night[s] = 1 if s is in some run-up R(D) and night[s] is not a release night, that is, s is not N(D') for any
  release D' in the set. A release night is never held.
- Every other segment is 0 (cash).

So with lead 1, each trade buys SPY in the closing auction of the session before P and sells it in the closing auction
of P, earning night[P] and day[P]. Three cases are stated so that nothing has to be asked:
- If P is itself the release session of another report in the set (two releases on consecutive sessions; rare, and
  the backtester should log each case), night[P] holds that other number and is left out: the fund is bought in the
  opening auction of P instead and sold at its close. That day[P] is the release-day session H013 held for the other
  report.
- With lead 5 (neighbour), a run-up that contains another release's session is split around that release night: sold
  in the closing auction before it and bought back in the opening auction after it.
- For a Good Friday release, P is the Thursday: the fund is sold at Thursday's close, before the Friday number.

Calendar only: strict. Start, end, missing values and position size are as in S04.

Dividends. SPY's ex-dividend dates (usually the third Friday of March, June, September and December) can fall inside a
held window, for example when a CPI release falls on the Monday after an expiration Friday; five-session run-ups often
contain one. The dividend is earned through total-return prices, credited in the ex-date's night segment
(`research/CONVENTIONS.md`), exactly as for any other holding. Nothing special is done.

## When each input is known
As in S04: the BLS schedule is published in advance; moved releases (`scheduled` 0) are left out; no price is read.

## Baseline parameters and why
- `lead` 1: every documented pre-announcement window in the notes ends in the last hours before the number (Hu et
  al.; Kurov et al., the last 30 minutes; Lucca and Moench 2018 for FOMC, from the morning of the day before). The
  notes give no multi-day run-up for CPI or payrolls. The session before is the closest a daily rule can come while
  staying out of the number.
- `exit` close: the owner's "day before".
- Neighbours: `lead` 5 (a trading week; Hu et al. report uncertainty building over up to six business days before
  FOMC announcements) and payrolls only (where the notes document a pre-release premium). They are the same two as
  S04's, so that the difference between the two drafts is the release night in every setting.

## Coin-flip twin
Custom: same pattern, ordinary dates, exactly as in S04. Each trade's sequence of segments (here the night and day of
one session) is moved to a start drawn uniformly without replacement from the same calendar year, among ordinary
sessions: not a CPI or Employment Situation release session, not in any run-up of the run's own calendar, and not a
scheduled FOMC announcement session. Twin trades may not overlap or touch. 500 twins. It asks whether the session
before a release pays more than an ordinary session of the same year. The runner also reports the generic shift twins.

## Neighbours (declared before any run)
- `lead` 5.
- Payrolls only.

## Overlap with existing cards
- H013 (REJECTED) held the release session. This draft never holds a release night, and holds a release-day session
  only in the rare consecutive-release case above. It holds the session before H013's.
- H011 (REJECTED: own SPY on the session before a market holiday) is the same kind of rule, "the session before a
  calendar event", for a different event.
- S04 holds this draft's segments plus the release night: the two are one correlated pair.

## Expected trades, costs and feasibility
About 24 trades a year from 1994 (662 run-ups from February 1994 to December 2021, as in S04). Cost: 3 bp a round
trip, about 72 bp of capital a year.

Feasibility and power: the notes document no premium for this window, so there is no published size to set against
the 9 bp bar. Under the notes the expected t-statistic is about zero. The test can pass only if an undocumented effect
of roughly 15 bp a session or more exists (my arithmetic: that size gives a t-statistic near 3 over 662 sessions, with
a session standard deviation of about 1.2%).

## Why it may fail
- Notes' verdict: CONTESTED, and the evidence that bears directly on this window is against it. Lucca and Moench
  (abstract): other major US macro announcements give no pre-announcement excess equity returns in the regular session.
- Hu et al.'s premium sits in the night this rule skips.
- The run-up may be when protection is bought: implied volatility rises before scheduled releases, and dealers who
  sell that protection may hedge by selling the market. That would push prices down in the run-up ("sell the rumor").
- No documented size, so little power.
- The graveyard: H013 (holding the release session) and H011 (the session before holidays) were REJECTED; H005 (FOMC
  day) failed its lockbox look.
- Crowding: "buy the rumor, sell the news" is among the most repeated sayings in trading.

## t hurdle
3.0. Not a published effect.

## Tombstone
Retire if the BLS changes the 08:30 release time or stops publishing on a fixed schedule; kill rules from the bootstrap.

## Sources note
All sources are in `research/papers/2026-11-29-macro-release-drift.md` (A1 to A5, B1, C1, D2), read as abstracts,
excerpts or one full blog post. `post_publication_from` is the first date after Hu et al.'s September 1994 to May 2018
sample, the closest documented window.
