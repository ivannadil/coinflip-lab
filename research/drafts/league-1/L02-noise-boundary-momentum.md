---
id: L02
title: Own SPY after it breaks above a volatility band drawn from the open, checked every half hour
family: intraday_momentum
status: DRAFT
novelty: decay
engine: intraday
strategy: noise_boundary_momentum
params:
  symbol: SPY
  lookback_sessions: 14
  band_mult: 1.0
  exit_rule: band_or_vwap
'null': day_shuffle
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2024-05-01'
neighbors:
- label: exit only when the price falls back below the band (no VWAP stop)
  params:
    exit_rule: band
- label: QQQ
  params:
    symbol: QQQ
sources:
- Zarattini, Aziz & Barbon (2024), "Beat the Market", SSRN 4824172 / SFI 24-97, PRACTITIONER working paper (rules via CXO summary, secondary)
- Pagani & Zarattini (Feb 2026), Concretum note, PRACTITIONER
- Nicolo (Aug-Sept 2026), GitHub replication, PRACTITIONER
- Garcia Arano / Dead Signals Lab (Sept 2026), PRACTITIONER
- Adams et al. (2026), working paper
- Baltussen, Da, Lammers & Martens (2021), JFE 142(1)
---

## Why this draft exists
"Intraday momentum beyond a volatility band from the open" is the most-cited rule that trades a few times a day
in SPY. It is close to what the owner described: decisions twice an hour, depending on how the day is going.

## Originality
What remains of a published effect after decay. The authors' backtest runs to April 2024 and uses up to four
times leverage and about 0.1 bp a side in costs. This card is the unlevered, long-only version at the lab's
cost, and the notes' independent re-tests say the edge breaks even near 2 bp a trade.

## Mechanism
The same late-day flows as L01: dealers short gamma and leveraged ETFs that must buy into rallies, and
late-informed traders (Baltussen et al. 2021; Gao et al. 2018, in the 2026-11-21 note). The band is a
yardstick for "a move bigger than this time of day normally brings". A move beyond it is more likely to be an
order-flow imbalance that keeps going than noise. Why it would persist: hedging flows are forced and
price-insensitive.

## Prediction
When SPY's price at a half-hour mark is above the band, SPY held from that mark until a half-hour mark at which
it is back at or below the stop line (or until the close) earns more, net of costs, than the same holding
patterns placed on random days of the same year.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389 (15:59). P[m] is the last traded
price at the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the
first price of minute m. O is the day's opening price, o[f] at the first traded minute f. C0, yesterday's close
on today's scale, is O / (1 + overnight[d]), usable from minute f+1.

Band. For each minute k and day d, s[d, k] is the average over the previous `lookback_sessions` (14) full-length
sessions d' of |P[d', k] / O[d'] - 1|: how far, on average, SPY had moved from its open by that time of day.
The upper band is U[d, k] = max(O[d], C0[d]) x (1 + `band_mult` x s[d, k]). Using the larger of the open and
yesterday's close means a gap up does not by itself count as a breakout.

VWAP. VWAP[k] = (sum over minutes j <= k with a bar of ((h[j] + l[j] + c[j]) / 3) x v[j]) / (sum of v[j]). See
"Places the conventions do not fit" in the README: the panel has no per-bar VWAP field.

Check minutes: m in {30, 60, 90, ..., 360} (the holdings starting at 10:00, 10:30, ..., 15:30). Every input at
check m is taken at minute m-1.
- Entry: if flat and P[m-1] > U[d, m-1], hold from minute m.
- Exit (`band_or_vwap`): if holding and P[m-1] <= max(U[d, m-1], VWAP[m-1]), sell at minute m. With `band`,
  the stop line is U[d, m-1] alone.
- Between check minutes the weight does not change. A position open after the 15:30 check is held to the close.
- Re-entry: allowed at any later check minute if the entry condition holds again. A signal that repeats while
  holding changes nothing (no added size).

Last usable minute of each input: P, h, l, c and v up to minute m-1; overnight[d] from minute 1; earlier
sessions in full.

Early-close days: no trade. Earlier early-close sessions are skipped in the 14-session average.

Missing data: no entry at a check minute if O, C0 or P[m-1] is undefined, or if fewer than 10 of the previous 14
full sessions give a value of s[d, m-1]. An open position is checked with the carried-forward price.

Position size: 100% of capital while held. No leverage and no volatility targeting (the paper uses both).

## When each input is known
- O: at the first trade. C0 and overnight[d]: from minute 1.
- s[d, k]: before the open (earlier sessions only).
- P[m-1], VWAP[m-1]: at the end of minute m-1, one minute before the order.

## Coin-flip twin
`day_shuffle`. Each day's whole holding pattern (when it entered and left) is moved to a random full session in
the same year. Twins hold SPY for the same minutes of the day, trade as often and pay the same cost. What it
randomises: the day. It asks whether breaking the band on this day predicts this day's later returns, beyond
whatever drift SPY has at those times of day.

## Baseline parameters and why
- Half-hour checks at HH:00 and HH:30: the paper's schedule, per the CXO summary. It also limits trading to
  at most 13 checks a day.
- `lookback_sessions` 14: we believe this is the paper's window, but the notes do not show it (UNVERIFIED). It
  is the window the same authors use in their stocks-in-play paper (2026-11-28 scanning note, topic 1).
- `band_mult` 1.0: one average move. The band is the average distance from the open; a larger multiple would be
  a choice of ours.
- Exit at max(band, VWAP): our reading of the paper's trailing stop. The notes do not describe the exit, so this
  is UNVERIFIED; the neighbour without VWAP covers the other reading.
- SPY: the paper's instrument. QQQ is the neighbour because it trends more and costs about the same.

## Expected trades and costs
Roughly 0.5 to 1 round trip a day (my estimate; not counted). At 1.3 bp a round trip, the cost is about 1.6% to
3.3% of capital a year.

Is the published gross edge larger? The authors report 19.6% a year net at about 0.1 bp a side, but with up to
four times leverage. The Nicolo replication of a related SPY rule breaks even at about 2.2 bp of extra slippage
a trade, which suggests a gross edge of a few bp a trade (my reading). The feasibility rule wants about 3.9 bp.
The gross edge is at best about equal to that.

## Why it may fail
- Notes' verdict: CONTESTED. The cost assumption in the paper is about a tenth of what independent re-tests
  charge. The same group's 2026 note reports Sharpe 0.87 for a baseline trend rule over 2007 to 2026, lower
  than 1.33. Dead Signals finds no gross momentum in SPY since 2014.
- 0DTE options appear to dampen intraday momentum (Adams et al. 2026).
- The pre-lockbox period 2016 to 2021 is inside the paper's own sample (May 2007 to April 2024), so G6 can only
  be judged in the lockbox, and only from May 2024.
- Crowding: Concretum sells tools and research on this rule; it is widely discussed on trading forums. Assumed
  competed away until our data says otherwise.
- Long-only removes the short side, which the paper trades; and no leverage removes most of the headline return.
- Stop exits on minute bars fill at the next minute's first price; live stops are reported to trigger more often
  than minute-bar backtests show (2026-11-28 rules note, 2a).
- Registry: no rejected card is close. It shares its mechanism with L01, L11 and L16 (correlated trials).

## t hurdle
3.0. The source is not peer-reviewed, and the long-only, unlevered rule is not the published one.

## Tombstone
Kill rules from the bootstrap. Review if more than 10% of live exits fill more than 2 bp worse than the minute
open the backtest assumes. Retire if the live trade rate over 60 sessions is below half or above double the
backtest rate.

## Sources note
The rules and costs of "Beat the Market" are from the CXO summary quoted in
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2b); the paper itself was not opened.
Nicolo, Dead Signals and Pagani-Zarattini are in the same file (topic 1). Baltussen et al. and Adams et al. are
in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md`. `post_publication_from` is the month
after the paper's sample end (April 2024).
