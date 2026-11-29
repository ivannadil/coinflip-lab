---
id: L15
title: On CPI, payrolls and FOMC days, buy SPY for an hour after the first reaction to the release is a sharp fall
family: liquidity_provision
status: DRAFT
novelty: intersection
engine: intraday
strategy: scheduled_release_fall_fade
params:
  symbol: SPY
  move_mult: 1.0
  hold_minutes: 60
  lookback_sessions: 60
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2017-01-01'
neighbors:
- label: any fall (threshold 0)
  params:
    move_mult: 0.0
- label: hold 30 minutes
  params:
    hold_minutes: 30
sources:
- Xiao, Yin & Zhao (2020), JFR 43(3) (introduction only)
- Lee (2012), RFS 25(2) (abstract)
- Wen, Indriawan, Lien & Xu (2023), Energy J. 44(5) (abstract)
- Savor & Wilson (2013), JFQA 48(2) (via the 2026-11-21 calendar note)
- Ai, Bansal & Guo (2023), NBER w31923 (figures from a snippet, UNVERIFIED)
- Kurov, Wolfe & Gilbert (2021), FRL 40
- Gao, Han, Li & Zhou (2018), JFE 129(2) (abstract)
- Yang (2021), China Finance Rev. Int. 12(1) (abstract)
---

## Why this draft exists
"Intraday rules for scheduled-news days (FOMC afternoons, CPI and payrolls mornings)" is on the owner's list. The
lab has already rejected holding SPY through these releases (H005, H006, H013). This draft is a different bet:
not the premium for holding through the news, but the reversal after the market's first reaction to it.

## Originality
Intersection of two documented effects: in ETFs, jumps on scheduled news reverse, and negative jumps reverse more
(Xiao et al. 2020); and scheduled macro releases are when index jumps happen (Lee 2012). The card trades only
the reversal of a fall, which a long-only account can hold.

## Mechanism
Who is on the other side: traders who react to the headline number in the first minutes, and risk systems that
cut exposure on a sharp move, selling into thin liquidity right after the release. Liquidity providers who buy
from them are paid as the market digests the number. Why it would persist: the release time is fixed, the first
reaction is fast and crowded, and liquidity drains just before scheduled releases (Wen et al. 2023, for oil
inventory news). Against it: some releases change the outlook, and those moves continue.

## Prediction
On a scheduled CPI or payrolls day, when SPY opens at least one standard deviation of its recent overnight moves
below the previous close, SPY held from 09:31 to 10:30 earns more, net of costs, than SPY held over the same minutes
on random ordinary days of the same year. On a scheduled FOMC day, when SPY's move from 14:00 to 14:15 is at least
one standard deviation of that window's recent moves below zero, SPY held from 14:15 to 15:15 does the same.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P[m] is the last traded price at
the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the first price
of minute m. g = overnight[d], not usable at minute 0.

Event days (from the lab's reference files; both are calendars known in advance):
- Release day: a row of `data/reference/macro_release_dates.csv` with report CPI or EMPSIT whose `scheduled` value
  is not 0 (the same rule as H013). Both come out at 08:30 New York time, before the open.
- FOMC day: a row of `data/reference/fomc_dates.csv` with `scheduled` 1 and `kind` meeting. The statement comes
  out at 14:00 (the calendar note's window). The bar starting 14:00 is minute 270.
- How the rule learns the calendar: the information rule lets `aux` be used only up to day d-1. The flags are
  therefore stored in `aux` as "the next session is an event day" on day d-1 (see the README).

Morning trade (release days):
- sigmaN[d]: the standard deviation (dividing by n) of overnight[d'] over the previous 60 sessions; defined if at
  least 50 are known.
- If the first traded minute is 0 and g <= -`move_mult` x sigmaN[d], weight 1 in minutes 1 to `hold_minutes` (60);
  sold at the first price of minute 61.

Afternoon trade (FOMC days):
- a = P[284] / P[269] - 1 (from the end of the 13:59 bar to the end of the 14:14 bar).
- sigmaF[d]: the standard deviation (dividing by n) of the same quantity over the previous 60 full-length sessions
  that are neither FOMC nor release days; defined if at least 50 are known.
- If a <= -`move_mult` x sigmaF[d], weight 1 in minutes 285 to 284 + `hold_minutes` (344); sold at the first
  price of minute 345.

General:
- A day can have both trades (a CPI release on an FOMC day); they are separate holdings and never overlap.
- Last usable minute: overnight[d] and o[0] at minute 1 (morning); 284 (afternoon).
- Repeats: at most one morning and one afternoon trade a day.
- Early-close days: no trade (no scheduled FOMC statement falls on one).
- Missing data: no trade if overnight[d] or a yardstick is missing, or SPY has no bar at minute 0 (morning) or no
  trade by minute 269 (afternoon).
- Position size: 100% of capital while held.

## When each input is known
The calendars: weeks in advance. overnight[d] and o[0]: at 09:30, order at 09:31. P[284]: at 14:15, order at
14:15. Yardsticks: before the open.

## Coin-flip twin
Custom: keep the minutes, randomise the day. For each strategy trade, a twin draws, without replacement, a
full-length session of the same calendar year that is neither an FOMC nor a release day, and holds SPY over the
same minutes (09:31 to 10:30, or 14:15 to 15:15). 500 twins. What it randomises: whether the hour follows a
release-day fall. It asks whether that hour beats the same hour on ordinary days.

## Baseline parameters and why
- One standard deviation: Xiao et al.'s effect is about jumps, unusual moves; one standard deviation of the
  window's own recent history is the plainest definition of unusual.
- A 60-minute hold: Xiao et al. find no-news and scheduled-news jumps reverse for at least 60 minutes.
- The 14:00 to 14:15 reaction window: the first quarter hour after the statement; the press conference starts
  later and is a separate event.
- Sixty sessions for the yardsticks: about three months, so one stormy week does not set the bar.

## Expected trades and costs
About 32 event days a year (12 CPI, 12 payrolls, 8 FOMC). With a one-standard-deviation fall needed, perhaps 5 to
10 trades a year, about 0.02 to 0.04 round trips a day (my estimate). At 1.3 bp, about 0.1% of capital a year.

Is the published gross edge larger? There is no published size for the long-only reversal. The feasibility bar is
about 3.9 bp a trade; scheduled-news moves are often tens of bp, so a partial reversal would clear it.

Trade count: over 2016 to 2021 this may give only 30 to 60 trades, below G1's minimum of 60. A signal count (no
returns) must be made before registration; if it is below 60, the draft is INSUFFICIENT_DATA on free data and waits
for longer minute history.

## Why it may fail
- Notes' verdict on announcement days at intraday horizons: CONTESTED. The direction of the effect conflicts
  across markets (stronger momentum on news days in Gao et al.; stronger on no-news days in Yang 2021).
- Xiao et al. use detected jumps in many ETFs, 2002 to 2016; a one-standard-deviation fall in SPY is a cruder
  event.
- The first minute after the open is lost by rule on release mornings, and spreads are wide then.
- The graveyard. H005 (SPY on FOMC day), H006 (FOMC day when VIX is high) and H013 (into CPI and payrolls) were
  REJECTED. This draft is not a sub-window of them with a filter: it does not hold through the release, it buys
  after the reaction, and its claim is reversal, not a premium. But it lives on the same days, and anyone reading
  the registry should know that event-day SPY has failed three times here.
- Crowding: "fade the knee-jerk" on data days is a widely repeated desk saying.

## t hurdle
3.0. A new combination.

## Tombstone
Kill rules from the bootstrap. Retire if the release times change (an FOMC statement time other than 14:00, or a
CPI or payrolls time other than 08:30), because the windows are set by them.

## Sources note
Xiao et al. and Lee are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (topic 3). Savor-Wilson,
Ai-Bansal-Guo and Kurov-Wolfe-Gilbert are in `research/papers/2026-11-21-calendar-overnight-and-flow-effects.md`
(entries 4 and 5). Gao et al., Yang and Wen et al. are in `research/papers/2026-11-28-half-hour-horizons-and-conditions.md`
(topics 1a and 2). `post_publication_from` is the first date after Xiao et al.'s 2002-2016 sample.
