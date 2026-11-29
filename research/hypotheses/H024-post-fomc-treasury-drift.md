---
id: H024
title: After an FOMC announcement day on which long Treasuries rose, own TLT for the next 15 sessions
family: post_announcement_drift
status: CARD
novelty: intersection
engine: daily
strategy: post_fomc_bond_drift
params:
  symbol: TLT
  hold_sessions: 15
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2021-01-01'
neighbors:
- label: IEF
  params:
    symbol: IEF
- label: hold 10 sessions
  params:
    hold_sessions: 10
sources:
- Indriawan, Jiao & Tse (2021), JBF 123 (abstract)
- Brooks, Katz & Lustig (2018, rev. 2019), NBER w25127 (abstract)
- Hillenbrand (2025), RFS 38(4) (abstract; evidence against)
- Knox & Vissing-Jorgensen (2026), FEDS 2026-023 (abstract and Brookings summary)
- Pan & Peng (2025/26), SAIF working paper (excerpts; conflicting)
- Lucca & Moench (2015), JF 70(1)
drafted_as: S03
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S03-post-fomc-treasury-drift.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The owner's saying has a second half: what happens after the news. For stocks the notes find nothing reliable after
the number. For Treasuries they record a peer-reviewed post-FOMC drift: long bond prices keep moving for about 15
days in the direction of the policy surprise. A long-only fund can hold the half in which yields fall. This is a
creative draft: who trades predictably after the announcement, and why.

## Originality
Intersection of two documented effects. First, FOMC announcement windows carry most of the moves in long Treasury
yields: a narrow window around FOMC meetings accounts for the whole decline in Treasury yields since 1989
(Hillenbrand 2025), and about three quarters of the stock market's reaction to a policy surprise goes through
Treasury yields (Knox and Vissing-Jorgensen 2026, via a Brookings summary). Second, those moves continue: a sizable
post-announcement drift lasting about 15 days in long-term bond futures (Indriawan, Jiao and Tse 2021), and long
yields that keep moving after target changes (Brooks, Katz and Lustig).

The papers measure the surprise from the rate decision or from futures; the lab has no surprise data. So this draft
uses the market's own reading of the announcement: the sign of the fund's total return on the announcement session.
That stand-in is the draft's own construction (T0), and the reason for the higher hurdle.

## Mechanism
- **Who trades predictably:** investors in bond funds. Brooks, Katz and Lustig find that long yields keep moving
  after fed funds target changes because bond-fund investors sell short and intermediate funds after hikes, and
  arbitrageurs absorb that supply only slowly. Indriawan et al. add that order flow becomes more informative after
  announcements, which fits slow adjustment.
- **Who is on the other side:** the arbitrageurs and dealers who take the other side of those fund flows. Their
  capital is limited, so they are paid by a price that adjusts over days, not minutes.
- **Why it would persist:** retail bond-fund flows follow recent rate news, and the balance sheets that absorb
  them are limited (the same dealer constraint the auction literature names, scheduled-flows note, topic A).
- **Long-only:** only the windows after an announcement that lowered long yields are held. The notes describe the
  flow after hikes (outflows); this draft assumes the mirror flow after easings (inflows), which no opened source
  states.

## Prediction
After a scheduled FOMC announcement session on which TLT's total return is positive, TLT held from the next open to
the close 15 sessions later earns more, after costs and in excess of the T-bill rate, than the same 15-session
windows after FOMC announcements picked at random from the same year.

## Rules
Parameters of `post_fomc_bond_drift`:
- `symbol`: the fund (TLT).
- `hold_sessions`: H, the length of the window in sessions (15).

Announcement sessions A: the rows of `data/reference/fomc_dates.csv` with `scheduled` 1, as in S02.

Signal, after the close of A: r_A = adjusted close[A] / adjusted close[A-1] - 1 for the fund, on total-return
closes, so an ex-dividend drop is not counted as a fall. The signal is on if r_A > 0. r_A = 0, or a missing close,
counts as off.

Position. If the signal is on, the fund is bought in the opening auction of A+1 and sold in the closing auction of
A+H. Returns earned: day[A+1], night[A+2], day[A+2], ..., night[A+H], day[A+H]. In engine terms: the weight of
day[s] is 1 for s = A+1 to A+H, and the weight of night[s] is 1 for s = A+2 to A+H. If two windows overlap or touch,
the weights are their union and they form one trade. That cannot happen with scheduled meetings, which are at least
about five weeks apart, but the rule is stated so that the programmer need not ask.

Strict: decided after the close of A, from that close, and traded at the next open. The sale at the close of A+H is
fixed when the position is opened.

Start and end. TLT and IEF start on 2002-07-30; the first announcement session in the test is 2002-08-13. The
window after the announcement of 2021-12-15 runs into January 2022; it is marked to the close of 2021-12-31 and pays
no exit cost (`research/CONVENTIONS.md`).

Dividends. TLT and IEF pay every month, so windows routinely cross ex-dividend dates. The dividend is earned through
total-return prices and credited in the ex-date's night segment (`research/CONVENTIONS.md`). If A+1 is an ex-date,
the dividend falls in night[A+1], which this rule does not hold; the twins are treated the same way. Nothing special
is done.

Position size: 100% of capital in the fund while a window is open; cash otherwise.

## When each input is known
- The FOMC calendar: about a year ahead.
- The close of A: after 16:00 on A. The order goes to the opening auction of A+1.
- The sale: fixed at entry.

## Baseline parameters and why
- 15 sessions: Indriawan et al.'s drift "lasting about 15 days".
- The sign of the announcement-session return, with threshold 0: the papers condition on the direction of the
  surprise, and the sign is the plainest stand-in. A size threshold would be the lab's own choice.
- The close-to-close return of session A: the statement (in the afternoon) and the press conference both fall inside
  that session, and its close is the first daily price after both.
- TLT: Indriawan et al. study long-term bond futures. IEF, the neighbour, is where Brooks et al.'s fund flows sit
  (short and intermediate funds).
- Neighbours: IEF; and a 10-session window, to see whether the result depends on the exact length.

## Coin-flip twin
Custom: keep the post-FOMC windows, randomise which announcements. For each calendar year y in which the strategy has
n_y windows among the N_y scheduled announcements of year y in the test, a twin draws n_y of those N_y announcements
uniformly at random without replacement and holds the fund over the same H-session windows after them, with the same
entry and exit rules. The strategy's own announcements are in the pool. 500 twins.

What it randomises: the direction signal. It asks whether announcements after which long yields fell are followed by
better windows than a coin-flip pick of announcements. It does not ask whether post-FOMC windows beat other weeks;
the generic shift twins, which the runner also reports, ask that.

## Neighbours (declared before any run)
- IEF: intermediate Treasuries.
- Hold 10 sessions.

## Expected trades, costs and feasibility
155 scheduled announcements fall in TLT's pre-lockbox history (2002-08-13 to 2021-12-15, a calendar count; 2020 had
seven). If about half are "on", that is about 78 trades, about 4 a year, each 15 sessions long; in the market about
a quarter of the sessions. Cost: 3 bp a round trip, about 12 bp of capital a year. A signal count (the funds'
announcement-session returns only, no later returns) must be made before registration. If it is below 60, gate G1
fails and the draft is INSUFFICIENT_DATA.

Feasibility. The notes give no size: the drift is "sizable", and the long-short rule earns up to four times the
buy-and-hold Sharpe ratio. The bar is 9 bp a trade. Fifteen sessions of a long-bond fund's carry plus any drift could
clear it; nothing in the notes shows that it does.

## Why it may fail
- Notes' verdict: post-FOMC bond drift ALIVE in-sample. It is peer-reviewed but not re-tested, and its direction
  needs a surprise measure, which this draft replaces with a stand-in.
- Hillenbrand points the other way outside the windows: yield moves outside FOMC windows reverse. If the drift is
  part of what reverses, this rule loses.
- The stand-in mixes the decision with the statement, the press conference and any other news that day. The papers'
  own surprise measures were not read.
- Brooks et al.'s flow follows target changes. From 2009 to 2015 and in 2020 to 2021 the target did not move.
- Long-only keeps only the easing windows, while the documented flow is described after hikes.
- Low power: about 78 trades.
- TLT fell heavily in 2022, inside the lockbox.
- Overlaps. Windows cross month-ends, where H007 (TLT in the last three sessions of the month, in shadow and on watch)
  also holds TLT; the report should give the share of held sessions inside H007's windows (no returns needed). S06
  holds the session before each announcement in the same fund, so S03 and S06 are disjoint windows on one calendar.
  Pan and Peng's claim (a pre-FOMC Treasury drift) and Lucca and Moench's (none) are about the days before, not
  after.
- Crowding: the Fed and the Treasury market are among the most watched trades there are.

## t hurdle
3.0. An intersection that rests on a stand-in of the lab's own.

## Tombstone
Kill rules from the bootstrap. Retire if scheduled FOMC statements stop coming at a fixed time inside the trading
session.

## Sources note
Indriawan-Jiao-Tse, Brooks-Katz-Lustig, Hillenbrand, Pan-Peng, Knox-Vissing-Jorgensen and Lucca-Moench are in
`research/papers/2026-11-29-macro-release-drift.md` (A1, D8, E3 to E6), all read as abstracts or excerpts.
`post_publication_from`: Indriawan et al.'s sample end is not in the notes; the paper appeared in volume 123 of the
Journal of Banking & Finance (2021), so 2021-01-01 is certainly after its sample.
