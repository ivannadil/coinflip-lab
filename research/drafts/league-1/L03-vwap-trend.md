---
id: L03
title: Own QQQ in every minute that follows a close above the session's VWAP
family: intraday_momentum
status: DRAFT
novelty: decay
engine: intraday
strategy: vwap_trend
params:
  symbol: QQQ
  buffer_bp: 0.0
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2023-10-01'
neighbors:
- label: enter only when the close is at least 5 bp above VWAP (exit below VWAP)
  params:
    buffer_bp: 5.0
- label: SPY
  params:
    symbol: SPY
sources:
- Zarattini & Aziz (2023), "VWAP: The Holy Grail for Day Trading Systems", SSRN 4631351, PRACTITIONER working paper
- QuantConnect/LEAN reproduction (embedded backtest page, author not named), PRACTITIONER
- QuantConnect forum thread 16706 (about March 2024), PRACTITIONER
- Krause, Fiegen & Guhr (2018), arXiv 1812.07369 (opening spreads)
---

## Why this draft exists
The owner named VWAP as his idea. This is the trend side of it, the published "Holy Grail" rule, and the most
trade-intensive rule in the notes. It is in the league mainly to show what a rule with several round trips a
day pays in costs. The notes call it DEAD net of realistic costs.

## Originality
What remains of a published effect after decay. The paper's sample is January 2018 to September 2023 and its
cost model has no spread. This card charges the lab's spread-based cost and holds the long side only.

## Mechanism
VWAP is the average price paid today, weighted by volume. Large institutions often trade toward it (it is their
execution benchmark). The claimed story: when price is above VWAP, today's buyers are in control and the
imbalance keeps going. Who is on the other side: sellers who are slow to adjust and execution algorithms that
must finish their orders regardless of price. Why it would persist: schedule-driven institutional orders keep
arriving through the day (Haendler et al. 2025 link the open's periodicity to VWAP-like trading; 2026-11-28
scanning note, 2a).

## Prediction
QQQ held in every minute that follows a minute closing above the session VWAP earns more, net of costs, than the
same holding patterns placed on random days of the same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. The holding during minute m uses
bars of minutes 0 to m-1 only and trades at the first price of minute m.

VWAP[k] = (sum over minutes j <= k with a bar of ((h[j] + l[j] + c[j]) / 3) x v[j]) / (sum over the same minutes
of v[j]). The typical price stands in for each bar's own VWAP, which the panel does not carry (see the README).

For every minute m from 1 to 389:
- If bar m-1 exists: the weight in minute m is 1 when c[m-1] > VWAP[m-1] x (1 + `buffer_bp` / 10,000) and the
  bot was flat, or when c[m-1] > VWAP[m-1] and the bot was holding; otherwise 0. With `buffer_bp` 0 this is
  simply "hold if the last close is above VWAP".
- If bar m-1 has no trade: the weight is unchanged from minute m-1.
- Minute 0 is always flat (nothing about today is known).
- Repeats: holding while the condition stays true is one trade. Each new cross from below is a new trade.
- Last usable minute of every input: m-1.

Early-close days: no trade.

Missing data: if QQQ has no trade yet today, flat. A position is sold at the close in any case.

Position size: 100% of capital while held.

## When each input is known
VWAP[m-1] and c[m-1] at the end of minute m-1, one minute before the order. Nothing from earlier days is used.

## Coin-flip twin
`day_shuffle`. Each day's minute-by-minute holding pattern is dealt to a random full session of the same year.
Twins hold QQQ in the same number of minutes, at the same times of day, with the same number of trades and the
same cost. What it randomises: which day's prices the pattern meets. It asks whether being above today's VWAP
predicts today's next minutes.

## Baseline parameters and why
- No buffer: the published rule switches on every cross.
- QQQ: the paper's instrument. SPY is the neighbour because it is the cheapest fund to trade.
- Start at minute 1: the literal rule. The forum thread says waiting a minute after the open changes the result;
  we do not choose a wait from that, because it is a result-driven detail.
- The 5 bp buffer neighbour: about four times the 1.3 bp round trip, the smallest gap at which a cross could pay
  for itself under the lab's three-times feasibility rule. The notes name a minimum price-VWAP gap as the state
  variable that matters.

## Expected trades and costs
The reproduction made about 17 orders a day long and short (my arithmetic in the notes). Long-only, every cross
up is an entry and every cross down an exit, so about 4 to 8.5 round trips a day, depending on how the
reproduction counted a reversing order (my arithmetic). At about 1.3 bp a round trip (QQQ is not measured yet;
the cost model gives about 1.2 bp at a $200 price), the cost is about 4 x 252 x 1.3 = 13% to 8.5 x 252 x 1.3 =
28% of capital a year.

Is the published gross edge larger? No. The reproduction puts break-even below about 1 bp a round trip. The
feasibility rule wants about 3.9 bp a trade. This draft fails the feasibility rule on the published numbers; it
is in the league because the owner asked for VWAP and the contest is meant to show what does not work.

## Why it may fail
- Notes' verdict: DEAD net of realistic costs. Out of sample from September 2023 the reproduction's Sharpe decays
  toward 0.7 before realistic costs. The forum found it "eaten alive by covid" and sensitive to small details.
- It loses on choppy days with many crosses: each cross pays the spread.
- Spreads are widest in the first minutes (Krause et al.), when VWAP is also noisiest. The lab's cost model uses
  one cost per day and does not see this.
- The pre-lockbox period 2018 to 2021 is inside the paper's sample; G6 can only be checked in the lockbox.
- Crowding: VWAP is on every retail charting screen and a staple of day-trading education (the authors run one).
- Registry: no rejected card is close.

## t hurdle
3.0. Not peer-reviewed; long-only and spread-charged is a different rule from the paper's.

## Tombstone
Kill rules from the bootstrap. Retire if live round trips exceed 1.5 times the backtest rate over 20 sessions, or
if measured cost per round trip exceeds the model by 1.5 times.

## Sources note
All items are in `research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2c) and
`research/papers/2026-11-28-conditional-and-relative-value-reversal.md` (topic 5). The paper was read through
its firm page and the reproduction only. Krause et al. are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md`
(topic 6).
