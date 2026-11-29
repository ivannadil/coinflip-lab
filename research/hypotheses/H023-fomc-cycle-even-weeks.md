---
id: H023
title: Own SPY in the even weeks of the FOMC cycle
family: event_risk_premium
status: CARD
novelty: decay
engine: daily
strategy: fomc_cycle
params:
  symbol: SPY
  weeks:
  - 0
  - 2
  - 4
  - 6
'null': shift
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2017-01-01'
neighbors:
- label: weeks 2, 4 and 6 only (week 0, which holds every announcement day, left out)
  params:
    weeks:
    - 2
    - 4
    - 6
- label: QQQ
  params:
    symbol: QQQ
sources:
- Cieslak, Morse & Vissing-Jorgensen (2019), JF 74(5) (record; week definitions from a CFA Institute digest summary, UNVERIFIED in the paper)
- CXO Advisory (19 Sept 2016), PRACTITIONER summary of the paper's 1994-2015 test
- Nagel & Xu (2024), NBER w32884 (abstract)
- Knox & Vissing-Jorgensen (2026), FEDS 2026-023 (abstract and Brookings summary)
- Lucca & Moench (2015, 2018), JF 70(1) and Liberty Street Economics
- Kurov, Wolfe & Gilbert (2021), FRL 40
- Yun & Kwon (2023), FRL 58 (abstract)
drafted_as: S02
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S02-fomc-cycle-even-weeks.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
"Anything else you can think of" around scheduled Fed news. After the announcement day itself, the best-documented
FOMC calendar effect in the notes is the FOMC cycle. Cieslak, Morse and Vissing-Jorgensen (CMVJ) found that from
1994 to 2016 the US equity premium was earned in the even weeks of the cycle between FOMC meetings. The notes found
no independent test after 2016 (macro-release note, D5). This draft is that test, on SPY.

## Originality
What remains of a published effect after decay. The paper is peer-reviewed (JF 2019); its sample is 1994 to 2016,
and the authors say the pattern held in 2014 to 2016, after their first draft. The lab's years 2017 to 2021, and
the lockbox after them, are the first independent look. The rule is the paper's calendar as the notes record it;
the lab holds only the long side.

## Mechanism
- What the paper documents, as recorded in the notes: returns are high in weeks 0, 2, 4 and 6 of the cycle counted
  from each scheduled announcement, and low in the odd weeks. The explanation in the 2026-11-21 note is informal
  Fed communication in the even weeks; the paper's own evidence for that channel was not read.
- Nagel and Xu (2024) re-attribute most of the stock-market cycle to an FOMC cycle in the yield curve: the same
  weeks, but working through discount rates rather than the equity premium. That changes the story, not the
  calendar this rule trades.
- Who is on the other side: there is no forced flow. It is an information-timing story. The other side is everyone
  who holds less of the market in the even weeks than this rule does, without knowing that news about the Fed's
  stance is more likely to reach prices then.
- Why it would persist: the Fed's meeting calendar is fixed and published, and Fed communication moves prices
  outside the announcement windows too (Knox and Vissing-Jorgensen 2026, abstract).

## Prediction
SPY sessions in the even weeks of the FOMC cycle earn more than other SPY sessions, enough that owning SPY only in
those weeks gives a positive excess return after costs, and an alpha against holding SPY.

## Rules
Parameters of `fomc_cycle`:
- `symbol`: the fund held (SPY).
- `weeks`: which even weeks are held, [0, 2, 4, 6] at baseline.

Announcement sessions. The rows of `data/reference/fomc_dates.csv` with `scheduled` 1
(`qlab.strategies.incubator.load_fomc_dates()`). Each `date` is the last day of a scheduled meeting, the day of
the statement, and is a session. Unscheduled actions are left out: they were not on the calendar in advance.

Cycle day of a session s:
- k(s): the number of sessions from the latest announcement session at or before s to s. k = 0 on an announcement
  session, 1 on the next session, and so on.
- j(s): the number of sessions from s to the next announcement session after s. j = 1 on the session before an
  announcement.
- Days are counted in sessions (trading days), as the digest's definitions imply. The paper's own count was not
  read (UNVERIFIED).

The even weeks, from the digest: week 0 = days -1 to +3; week 2 = days 9 to 13; week 4 = days 19 to 23; week 6 =
days 29 to 33.
- With `weeks` [0, 2, 4, 6], session s is held if j(s) = 1, or k(s) is in {0, 1, 2, 3, 9, 10, 11, 12, 13, 19, 20,
  21, 22, 23, 29, 30, 31, 32, 33}.
- With `weeks` [2, 4, 6], s is held if k(s) is in {9, ..., 13, 19, ..., 23, 29, ..., 33}.
- Days 34 and later, when meetings are far apart, are odd week 7 and are not held. When the next announcement
  comes first, k restarts from it.

Position. For a held session s, the weight of night[s] and of day[s] is 1: the fund is bought in the closing
auction of s-1 (if not already held) and sold in the closing auction of the last held session of the run.
Consecutive held sessions are one trade, with no sale and re-purchase in between. Every other segment is cash.

Calendar only, so the rule is strict.

Start and end. Before the first announcement in the file (1994-02-04), k is undefined and only the session before
it (j = 1) can be held. The SPY test starts on 1993-01-29 (QQQ on 1999-03-10) and holds nothing in 1993. A
position open on 2021-12-31 pays no exit cost, as `research/CONVENTIONS.md` says.

Dividends. Held runs cross SPY's quarterly ex-dividend dates (usually the third Friday of March, June, September
and December). The dividend is earned through total-return prices, credited in the ex-date's night segment
(`research/CONVENTIONS.md`), as in every daily card. Nothing special is done.

Position size: 100% of capital on held sessions; cash otherwise.

## When each input is known
The FOMC calendar is published about a year ahead (`data/reference/fomc_dates.README.md`: the 2027 dates were
already in the file on 2026-11-21, tentative until confirmed at the preceding meeting). No price is read.

## Baseline parameters and why
- The four even weeks and their day ranges: the paper's definition as the notes record it. Any other split would
  be the lab's own choice.
- Sessions rather than calendar days: per the digest. If the paper turns out to count calendar days, this card is
  not edited; that version would be a new card.
- SPY: the paper studies the US stock market.
- Neighbours: weeks 2, 4 and 6 only, because week 0 contains every announcement session (H005's whole holding)
  and the session before it, so the cycle claim should stand without them; and QQQ, a second large-cap index.

## Coin-flip twin
Shift: the same on/off pattern moved by a random number of whole sessions (the runner's standard 2,000 twins).
This keeps the number of trades, their lengths, the time in the market and the costs, and asks whether even-week
sessions pay more than other SPY sessions. The pattern repeats about every 32 sessions, so a twin shifted by
about a whole cycle lines up partly with the even weeks again. That makes the test slightly harder to pass, not
easier.

## Neighbours (declared before any run)
- Weeks 2, 4 and 6 only: the cycle without the announcement week.
- QQQ.

## Expected trades, costs and feasibility
Three or four trades a cycle (week 0, week 2, week 4 and, in longer cycles, week 6), eight cycles a year: about
26 to 32 trades a year (CXO's summary implies about 26 round trips; mine is a count from the definition, not from
data). In the market a little over half of the sessions. 223 scheduled announcements fall in 1994 to 2021 (2020
had seven). Cost at 3 bp a round trip: about 0.8% to 1.0% of capital a year.

Feasibility. CXO's summary of the paper's test: 11.8% a year in excess return for even-week holding (gross, 1994 to
2015) against 8.3% for buy-and-hold. At about 26 trades a year that is roughly 45 bp a trade gross (my arithmetic),
far above the 9 bp bar. Power, my arithmetic: if the even weeks still carried the whole equity premium (holding SPY
earned +9.58% a year at a Sharpe ratio of 0.51 over 1993 to 2021, `PROJECT_STATUS.md`), the expected t-statistic over
1994 to 2021 would be about 3.6 and the alpha t-statistic about 2.4. If the premium is spread evenly over the cycle,
the alpha is about zero.

Capacity: SPY's closing auction is very deep.

## Why it may fail
- Notes' verdict: CONTESTED. No independent test after 2016, and the leading recent paper says the cycle runs
  through yields rather than the equity premium.
- Only part of the history is new: the development years (1994 to 2015) are inside the paper's sample. Gate G6
  is judged on 2017 onward.
- The channel may have changed. Since 2019 every FOMC meeting has had a press conference (macro-release note, D2),
  and Kurov, Wolfe and Gilbert tie the fading pre-FOMC drift to lower uncertainty after 2015. More regular
  communication leaves less to arrive informally.
- In the market more than half of the time, so much of any return is plain market exposure. Gate G8 asks for alpha
  against holding SPY.
- Known since 2016 (CXO summary) and published in 2019: assumed crowded until the data say otherwise.
- Overlaps. Week 0 contains every FOMC announcement session, which is all of H005's holding; H005 passed to 2021
  and failed its one lockbox look. The weeks 2, 4 and 6 neighbour removes those sessions. Week 0's day -1 is the
  session S06 holds in Treasuries. CPI and payrolls sessions fall in even weeks about half the time (S04, S08).
- The week definitions come from a digest summary, not the paper.

## t hurdle
2.0. A replication of a peer-reviewed effect with the paper's own calendar (as the notes record it), on years after
its sample. If the lead judges that H005's results, which cover every week-0 announcement session, make this a new
test, the hurdle becomes 3.0, as happened to H013.

## Tombstone
Kill rules from the bootstrap. Retire if the FOMC moves away from eight scheduled meetings a year, which changes the
cycle the rule counts.

## Sources note
CMVJ, the CXO summary, Nagel and Xu, Knox and Vissing-Jorgensen, Kurov-Wolfe-Gilbert, Yun-Kwon and the Lucca-Moench
items are in `research/papers/2026-11-29-macro-release-drift.md` (D1, D2, D5 to D8) and
`research/papers/2026-11-21-calendar-overnight-and-flow-effects.md` (entry 4). `post_publication_from` is the first
date after the paper's 1994 to 2016 sample.
