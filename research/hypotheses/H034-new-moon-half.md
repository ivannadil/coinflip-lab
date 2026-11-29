---
id: H034
title: Own SPY on the sessions within seven days of each new moon, cash around full moons
family: calendar_behavioural
status: CARD
novelty: replication
engine: daily
strategy: lunar_new_moon_window
params:
  symbol: SPY
  half_width_days: 7
'null': shift
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2009-01-01'
neighbors:
- label: EEM (effects reported larger in less developed markets)
  params:
    symbol: EEM
- label: within two days of each new moon only
  params:
    half_width_days: 2
sources:
- Yuan, Zheng & Zhu (2006), Journal of Empirical Finance 13(1) (IDEAS listing; excerpt)
- Dichev & Janes (2001 working paper; journal venue UNVERIFIED) (via CXO and secondary sources)
- Keef & Khaled (2011), Journal of Empirical Finance 18(1) (abstract)
- CXO Advisory, "Lunar Cycle and Stock Returns" (to Aug 2018), PRACTITIONER (full page; evidence against)
- Meeus (1998), Astronomical Algorithms, 2nd ed., chapter 49 (author's knowledge; the mean-phase formula below)
drafted_as: T06
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T06-new-moon-half.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief allows lunar phases "only where a peer-reviewed test exists". Two peer-reviewed papers and a long working
paper report higher returns around new moons than around full moons, in the US and abroad. This draft is the plain
replication on SPY, with the lunar calendar computed by a fixed formula. The evidence is weak and the draft says so.

## Originality
Replication with a re-test after the sample. Keef and Khaled's sample ends in 2008 and finds only the new-moon side;
CXO's S&P 500 count to 2018 finds the effect small and inconsistent. The lab's 2009 to 2021 years are after the
peer-reviewed samples.

## Mechanism
- **Claimed by the papers:** mood. Lunar phases are linked in other literatures to sleep and mood; lower mood around full
  moons would lower investors' willingness to buy (Yuan, Zheng and Zhu).
- **Who would be on the other side:** less mood-driven investors, who would have to be too few or too constrained to
  remove a predictable 15-day cycle. That is the weak point: no flow is documented.
- **Why it might persist:** the effect is too small per trade, and too odd, for funds to trade it.

## Prediction
SPY held only on the sessions within seven days of a new moon earns more than the same holding pattern shifted to other
dates, and a positive excess return after costs.

## Rules
New moons, computed by the lab (Meeus eq. 49.1, the mean new moon; no table needed):
- For integers k, JDE(k) = 2451550.09766 + 29.530588861 k + 0.00015437 T^2 - 0.000000150 T^3 + 0.00000000073 T^4,
  with T = k / 1236.85 (k = 0 is the new moon of January 2000; negative k before it).
- As a UTC time, the instant is 1970-01-01 00:00 + (JDE - 2440587.5) days (the difference between terrestrial and
  universal time, about a minute, is ignored).
- N(k) = the New York calendar date of that instant (`America/New_York`).
- The mean phase differs from the true new moon by up to about 14 hours (Meeus), so N(k) can be a day off an almanac's
  date. The rule is defined on the mean phase.
- Checks before registration (author's arithmetic and knowledge, not from a note): k = 0 gives about 2000-01-06 14:20 UTC
  (the true new moon was about 18:14 UTC that day); k = 259 gives about 2020-12-15 00:30 UTC, New York date 14 December
  2020 (the true new moon, a solar eclipse, was on the 14th).

Window: a session s is "in" if its date lies within `half_width_days` (7) calendar days of some N(k): N(k) - 7 <= date
<= N(k) + 7, a 15-day window (Dichev and Janes's "15 days around new moons"). Windows of consecutive new moons never
touch (about 14.5 days apart).

Position: weight 1 on night[s] and day[s] for every session s that is in: bought in the closing auction of the last
session before the window, sold in the closing auction of its last session. Calendar only: strict.

Start: SPY from 1993-01-29. EEM (neighbour) from 2003-04-14.

Position size: 100% on held segments; cash otherwise.

## When each input is known
Only the formula's dates, known centuries ahead.

## Coin-flip twin
Shift: the same holding pattern moved by a random number of whole sessions. Because the windows recur about every 20
sessions, a shift moves them to other lunar phases. It asks whether these 15-day windows pay more than the same pattern
at other dates.

## Baseline parameters and why
- Fifteen days centred on the new moon: Dichev and Janes's split of the lunar month into new-moon and full-moon halves.
- SPY: the papers' US results are for major US indexes.
- Neighbours: EEM, because Keef and Khaled report larger lunar effects in less developed markets; and a five-day window
  (CXO's shorter window) as the sharper version.

## Expected trades, costs and feasibility
About 12.4 windows a year, about 360 trades from 1993 to 2021 (calendar count). Cost 3 bp a round trip, 0.37% a year.
Exposure about 50%. Feasibility and power, my arithmetic: Yuan et al.'s gap of 3% to 5% a year between full-moon and
new-moon periods, split across two halves, gives this rule an edge of about 0.75% to 1.25% a year over a random half.
With about 13% annual volatility at half exposure, the standard error over 29 years is about 2.4% a year: the expected
t-statistic of the lunar part alone is about 0.4. G2 may still be passed on the equity premium, as H019 did; G3 and G8
need the lunar part. A pass is unlikely unless the effect is several times the published size.

## Why it may fail
- Notes' verdict: WEAKENED. The new-moon side partly survived one re-test to 2008; small and inconsistent in the S&P 500
  to 2018; the two peer-reviewed papers disagree on which half carries the effect.
- No documented flow; the mechanism is mood.
- Power is very low (above).
- The calendar is the mean phase, not the true one.

## t hurdle
2.0. A replication of a peer-reviewed effect on an index its samples include.

## Tombstone
Kill rules from the bootstrap. No structural retirement condition: nothing about the moon will change.

## Sources note
Yuan-Zheng-Zhu, Dichev-Janes, Keef-Khaled and CXO are in `research/papers/2026-11-29-behavioural-calendars.md` (G1 to G4).
The formula is from Meeus's book as the author knows it, not from a note. `post_publication_from` is the first date after
Keef and Khaled's 1988 to 2008 sample.
