---
id: L09
title: Buy a sector fund for 30 minutes after a sharp 30-minute fall that SPY did not share
family: liquidity_provision
status: DRAFT
novelty: intersection
engine: intraday
strategy: sector_residual_fall_reversal
params:
  z_entry: 2.0
  hold_minutes: 30
  lookback_sessions: 20
  check_every: 15
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2017-01-01'
neighbors:
- label: only falls of at least three residual standard deviations
  params:
    z_entry: 3.0
- label: hold 60 minutes
  params:
    hold_minutes: 60
sources:
- Xiao, Yin & Zhao (2020), JFR 43(3) (introduction only)
- Zawadowski, Andor & Kertesz (2004), arXiv cond-mat/0406696 (full text)
- Avellaneda & Lee (2010), Quantitative Finance 10(7) (abstract)
- Heston, Korajczyk & Sadka (2010), JF 65(4) (full text)
- Baule, Schlie & Zhou (2025), CESA WP 14 (description page only)
- Rif & Utz (2021), QREF 81 (abstract)
- Kitron & Wengrowicz (2026), arXiv 2608.21888 (abstract)
- Baldi-Lanfranchi, Collin-Dufresne & Daniel, NBER w35840 (abstract)
---

## Why this draft exists
The owner's list includes "reversal after a sharp 15 to 30 minute fall in a sector fund that the market as a
whole did not share". The notes say moves without news tend to reverse. Requiring that SPY did not move is the
lab's stand-in for "no macro news", since macro news moves every fund at once.

## Originality
Intersection of two documented effects: no-news jumps in ETFs reverse, and negative ones reverse more (Xiao et
al.); and stock returns measured against their sector ETF revert (Avellaneda and Lee). Here the "stock" is a
sector fund and the yardstick is SPY.

## Mechanism
Who is on the other side: a large seller in one sector fund, such as a fund redeeming, a hedge being put on
against a sector, or a big rebalance, who sells faster than buyers arrive. With no market-wide news, the fall is
pressure rather than information, and liquidity providers are paid by the rebound. Why it would persist: such
flows arrive at random and intraday liquidity is thin for one sector at a time. Negative shocks reverse more than
positive ones (Baldi-Lanfranchi et al.; Zawadowski et al.), which suits a long-only rule.

## Prediction
When a sector fund's last-30-minute return, net of what its beta to SPY explains, is at least two residual
standard deviations below zero while SPY's own move is ordinary, that fund held for the next 30 minutes earns
more, net of costs, than a randomly chosen sector fund held over the same 30 minutes.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P_i[m] is fund i's last traded
price at the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the
first price of minute m. Universe: the nine sector funds XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. SPY is
the market yardstick and is never held.

Estimation, before the open, over the previous `lookback_sessions` (20) full-length sessions: take the 13
half-hour returns of each session (minute 0 to 29 measured from the open o[0]; then P[30s+29] / P[30s-1] - 1 for
s = 1 to 12) for every sector fund and for SPY. For each fund i: beta_i = the least-squares slope of its
half-hour returns on SPY's; sigma_e_i = the standard deviation of the residuals. sigma_M = the standard deviation
of SPY's half-hour returns.

Check minutes: m = 45, 60, 75, ..., 345 (every `check_every` = 15 minutes, 10:15 to 15:15). At check m, for each
fund: r_i = P_i[m-1] / P_i[m-31] - 1, r_M the same for SPY, e_i = r_i - beta_i x r_M, z_i = e_i / sigma_e_i.

- Entry, only if flat: if |r_M| <= sigma_M (the market's move is ordinary) and the lowest z_i is at most
  -`z_entry` (2.0), hold that fund (ties: first in the list) for minutes m to m + `hold_minutes` - 1.
- Exit: the position is sold at minute m + `hold_minutes`. There is no other exit.
- While holding, no other entry is considered. At the check minute when a holding ends, a new entry may be made;
  if it is the same fund, the holding simply continues (no sale and re-purchase).
- Last usable minute: m-1 for every price.

Early-close days: no trade. Early-close sessions are skipped in the 20-session window.

Missing data: a fund cannot be chosen at check m unless it has a trade at or before minute m-31 today; no entry
at all if SPY does not. Beta needs at least 200 complete half-hour pairs.

Position size: 100% of capital in the chosen fund.

## When each input is known
beta, sigma_e, sigma_M: before the open. r_i and r_M: at the end of minute m-1, one minute before the order.

## Coin-flip twin
Custom: keep the moments, randomise the fund. Each twin holds a fund drawn uniformly from the nine sector funds
over exactly the strategy's holding minutes, a new draw for each holding. 500 twins. What it randomises: which
sector is bought. It asks whether the fund that fell beats a random sector over the same half hour. The runner
should also report `time_shift`, which asks whether the same fund held at other times of the day does as well.
Cost note: a random fund may cost more or less than the one chosen; twin costs are reported beside the
strategy's.

## Baseline parameters and why
- A 30-minute fall and a 30-minute hold: the reversal horizon documented in the notes is under an hour (Heston et
  al.'s lag-1 half-hour reversal is a liquidity effect lasting 30 to 60 minutes); Xiao et al. see no-news jumps
  reverse for at least 60 minutes, which is the neighbour.
- Two residual standard deviations: a fall that happens by chance about 2% of the time per fund under a normal
  curve, so "sharp" means unusual for that fund.
- |SPY move| within one standard deviation: an ordinary market half hour, so a fall in one sector is unlikely to
  be macro news.
- Checks every 15 minutes: "a couple of times per hour", as the owner asked, and the 15-minute horizon where
  stock reversal is strongest (Baule et al.).
- No checks before 10:15 or after 15:15: spreads are widest at the open, and the last half hour is L10's and
  L12's territory.

## Expected trades and costs
Roughly 1 to 2 round trips a day (my estimate; not counted). Sector funds cost about 1.7 to 3.2 bp a round trip
(XLF more). At 2.5 bp, about 1 x 252 x 2.5 = 6.3% to 2 x 252 x 2.5 = 12.6% of capital a year.

Is the published gross edge larger? Unknown for sector funds. The feasibility rule wants about 7.5 bp a trade. The
nearest number is Zawadowski et al.'s +0.44% after the spread for NYSE stocks after moves of at least 4% in
2000-2002, not significant; a two-sigma sector half hour is far smaller.

## Why it may fail
- Notes' verdict: CONTESTED for tradability. Modern evidence puts most of a reversal inside one minute (Rif and
  Utz), too fast for a rule that fills at the next minute. Only 2.7% of US names show out-of-sample 15-minute
  reversal (Kitron and Wengrowicz). Spreads widen right after sharp moves (Zawadowski et al.).
- A sector-only fall can be sector news (an oil shock for XLE, a bank headline for XLF), which tends to continue.
- Registry: H018 (sector Bollinger reversion, daily) was REJECTED. This is a different horizon and a market-relative
  condition, not H018 with a filter.
- Crowding: sector "relative value" is common in quant shops; at this size and horizon there is no ETF product.

## t hurdle
3.0. A new combination.

## Tombstone
Kill rules from the bootstrap. Retire if measured sector-fund round-trip cost exceeds 1.5 times the model over 60
trades.

## Sources note
Xiao et al., Zawadowski et al., Rif and Utz are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md`
(topic 3). Avellaneda and Lee are in `research/papers/2026-11-28-conditional-and-relative-value-reversal.md`
(topic 4). Heston et al., Baule et al. and Kitron-Wengrowicz are in the half-hour and rules notes.
Baldi-Lanfranchi et al. are in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 5).
`post_publication_from` is the first date after Xiao et al.'s 2002-2016 sample.
