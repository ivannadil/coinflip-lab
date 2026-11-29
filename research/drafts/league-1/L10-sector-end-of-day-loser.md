---
id: L10
title: At 15:30 buy the sector fund that has fallen most since yesterday's close and sell at the close
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: sector_end_of_day_loser
params:
  signal_end_minute: 329
  relative_to_spy: false
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2025-01-01'
neighbors:
- label: signal measured to 15:30 instead of 15:00
  params:
    signal_end_minute: 359
sources:
- Baltussen, Da & Soebhag, "End-of-Day Reversal", SSRN 5039009, working paper (abstract and summaries)
- Vidovich & Zerjal (Nov 2026), arXiv 2611.09286, preprint, pre-registered (abstract plus secondary summary)
- Bogousslavsky (2021), JFE 141(1) (abstract)
- Bogousslavsky & Muravyev (2023), JFM 66 (abstract)
---

## Why this draft exists
"Late-day reversal" is on the owner's list. The lab's own card for it, H014, waits on single-stock data. This
draft tests the same idea on what the lab has: the nine sector funds.

## Originality
Transplant. Baltussen, Da and Soebhag find that stocks that fell earlier in the day are bought back in the last
30 minutes, carried mainly by the losers. This card moves the losers' leg from single stocks to sector funds.

## Mechanism
Who is on the other side, per the paper: retail investors who buy the dip near the close, and short sellers who
cut risk before the night (buying back what fell). Bogousslavsky (2021) adds that arbitrageurs close positions
before the overnight margin and lending charges. Why it would persist: overnight risk limits are fixed rules, and
retail attention to the day's losers is habitual. For sector funds, the short-seller channel is the plausible
one: sector funds are among the most shorted hedging tools.

## Prediction
The sector fund with the lowest return from the previous close to 15:00, held from 15:30 to the last trade,
earns more, net of costs, than a randomly chosen sector fund held over the same half hour.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P_i[m] is fund i's last traded
price at the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the
first price of minute m. C0_i = o_i[f_i] / (1 + overnight_i[d]). Universe: XLB, XLE, XLF, XLI, XLK, XLP, XLU,
XLV, XLY.

- Signal: r_i = P_i[`signal_end_minute`] / C0_i - 1 (to 15:00, minute 329). With `relative_to_spy`, rank
  r_i - r_SPY instead.
- Selection: the fund with the lowest r_i (ties: first in the list).
- Holding: weight 1 in that fund for minutes 360 to 389; sold at the session's last traded price. Every
  full-length day has a trade.
- Last usable minute: 329 (359 for the neighbour). The order at 360 uses nothing later than 359.
- Repeats: one trade a day.

Early-close days: no trade.

Missing data: a fund is not ranked if overnight_i[d] is missing or it has no trade by the signal minute. If fewer
than seven funds are ranked, no trade that day.

The exit is the last trade before 16:00, not the closing auction print: the 16:00 bar is outside the minute grid.
Vidovich and Zerjal measure to the last trade before the auction, which matches.

Position size: 100% of capital in the chosen fund.

## When each input is known
overnight and the first trade: at the open. P_i[329]: at 15:00. The order: 15:30.

## Coin-flip twin
Custom: keep the half hour, randomise the fund. On every day the strategy trades, a twin holds one of the nine
sector funds chosen uniformly at random over minutes 360 to 389. 500 twins. What it randomises: the choice of
the loser. It asks whether the day's worst sector beats a random sector in the last half hour. It does not ask
whether the last half hour itself pays; both hold a sector fund then. Twin costs are reported beside the
strategy's (XLF costs most).

## Baseline parameters and why
- Signal from the previous close to 15:00, holding 15:30 to the close: the window of the only independent,
  pre-registered test (Vidovich and Zerjal). Leaving 15:00 to 15:30 out keeps the signal apart from the holding.
- One fund: the most extreme loser of nine, the long-only analogue of the paper's bottom quintile.
- Neighbours: the signal to 15:30 (closer to the published paper's own timing, UNVERIFIED), and ranking relative to
  SPY so a market-wide fall does not decide which fund is chosen.

## Expected trades and costs
One round trip every full-length day. Sector funds cost about 1.7 to 3.2 bp a round trip, more for XLF, so about
252 x 1.7 = 4.3% to 252 x 3.2 = 8.1% of capital a year (about 6.3% at 2.5 bp).

Is the published gross edge larger? No. The effect is about 3 bp a day gross, long-short, in stocks; the long leg
in sector funds is unknown and probably smaller. The feasibility rule wants about 7.5 bp a trade. This draft fails
the feasibility rule on published numbers; it is in the league because late-day reversal is on the owner's list.

## Why it may fail
- Notes' verdict: WEAKENED. The first independent test found it absent in 2020-2022 and not significant in the
  full S&P 500 since 2023 (0.74 bp, t = 0.55). It is weakest in the largest, most traded names, and sector funds
  are among the most traded securities there are.
- None of the pre-registered mechanism tests passed in that study.
- The closing auction's share of volume has grown; price moves into the auction reverse after the close
  (Bogousslavsky and Muravyev), which a flat-by-the-close rule cannot earn.
- Registry: H014 is the parked single-stock version. No rejected card is close.
- Crowding: an award-winning recent paper (Quantpedia awards 2025, per the notes); assume it is being traded.

## t hurdle
3.0. A transplant from stocks to funds.

## Tombstone
Kill rules from the bootstrap. Review if the measured round-trip cost of sector funds in the last half hour
exceeds 1.5 times the model over 60 sessions.

## Sources note
Baltussen et al. and Vidovich-Zerjal are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md` (2b) and
`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (10a). The Bogousslavsky papers are in
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` (2f). `post_publication_from` follows the later
draft's 1993-2024 sample.

## Correction before registration (2026-11-29)
The draft first declared a second neighbour, "rank sector returns relative to SPY". The agent that coded the
rule showed it is not a neighbour at all: taking the same number (SPY's return) off all nine funds never
changes which one is lowest, so it picks the baseline's fund on every day. It was removed from the header
before any run. The parameter `relative_to_spy` stays in the rule's code and is not used by the contest.
