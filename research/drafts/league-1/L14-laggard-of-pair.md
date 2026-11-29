---
id: L14
title: When SPY and DIA drift apart over 30 minutes, buy the one that lagged and hold it 30 minutes
family: liquidity_provision
status: DRAFT
novelty: transplant
engine: intraday
strategy: laggard_of_pair_reversion
params:
  pair: SPY,DIA
  z_entry: 2.0
  hold_minutes: 30
  lookback_sessions: 20
  check_every: 15
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2010-09-01'
neighbors:
- label: QQQ and XLK
  params:
    pair: QQQ,XLK
- label: only gaps of at least three standard deviations
  params:
    z_entry: 3.0
sources:
- Marshall, Nguyen & Visaltanachoti (2013), JBF 37(9) (abstract plus secondary)
- Budish, Cramton & Shim (2015), QJE 130(4) (abstract and Richmond Fed summary)
- Gerig (2012), arXiv 1211.1919
- Bowen, Hutchinson & O'Sullivan (2010), J. Trading 5(3) (secondary; venue UNVERIFIED)
- Heston, Korajczyk & Sadka (2010), JF 65(4) (full text)
- Do & Faff (2010, 2012) (abstracts)
- Chen & Alexiou (2025), J. Asset Management 26(5) (abstract)
---

## Why this draft exists
"Relative-value reversion between closely related index funds, long the laggard only" is on the owner's list. The
notes rate same-index ETF arbitrage DEAD for anyone not co-located. This draft uses two funds that track
different indexes but hold mostly the same large companies, where gaps can last longer than milliseconds.

## Originality
Transplant. Pairs trading between close substitutes is documented in stocks (decayed) and between ETFs on the same
index (gone). The notes have nothing on SPY against DIA. This card moves pairs reversion to that pair, keeps only
the long leg, and tests at a half-hour horizon.

## Mechanism
Who is on the other side: a large order in one fund (a hedge in DIA, a program in SPY) moves it away from its
near-substitute. Liquidity providers who arbitrage the two are paid when the gap closes. Why it may not exist at
this speed: high-frequency traders synchronize related prices within milliseconds (Gerig 2012; Budish et al.
2015). What is left after a minute is more likely to be a real difference between the indexes (DIA is
price-weighted and holds 30 stocks) than mispricing.

## Prediction
When DIA's 30-minute return falls at least two standard deviations behind SPY's (or SPY's behind DIA's), the fund
that lagged, held for the next 30 minutes, earns more, net of costs, than the other fund held over the same 30
minutes.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P_i[m] is fund i's last traded
price at the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the
first price of minute m. A and B are the two funds of `pair` (A = SPY, B = DIA).

Gap over the last 30 minutes at check m: x[m] = ln(P_B[m-1] / P_B[m-31]) - ln(P_A[m-1] / P_A[m-31]).

Yardstick, before the open: sigma_x = the standard deviation of the same quantity over the 13 half hours of each of
the previous `lookback_sessions` (20) full-length sessions (the first half hour measured from each fund's own
open).

Check minutes: m = 45, 60, ..., 345 (every 15 minutes, 10:15 to 15:15). Only if flat:
- if x[m] <= -`z_entry` x sigma_x, B lagged: hold B for minutes m to m + 29;
- if x[m] >= +`z_entry` x sigma_x, A lagged: hold A for minutes m to m + 29.
The holding is sold at minute m + `hold_minutes`. While holding, no other entry. At the check minute when a
holding ends, a new entry may be made; if it is the same fund, the holding continues without a sale.

Last usable minute: m-1.

Early-close days: no trade. Early-close sessions are skipped in the 20-session window.

Missing data: no entry at check m unless both funds have a trade at or before minute m-31 today. sigma_x needs at
least 200 complete half hours.

Position size: 100% of capital in the fund held. Long-only: the other leg of the pair is never shorted.

## When each input is known
sigma_x: before the open. x[m]: at the end of minute m-1.

## Coin-flip twin
Custom: keep the moments, flip a coin for the leg. At each strategy entry the twin holds A or B with probability
one half each, over exactly the same minutes. 500 twins. What it randomises: the choice of the laggard. It asks
whether the fund that lagged beats a coin flip between the two over the next half hour. Both legs cost about the
same, so costs stay fair.

## Baseline parameters and why
- SPY and DIA: the two broad large-cap US index funds in the lab's list, the closest pair of substitutes it has
  that are not the same index.
- Thirty minutes: the horizon at which intraday pairs and reversal are documented (hourly pairs in Bowen et al.;
  the half-hour lag-1 reversal in Heston et al.).
- Two standard deviations: the usual pairs-entry distance (Bowen et al. enter at 2 to 3 standard deviations).
- QQQ and XLK as neighbour: heavily overlapping technology holdings.

## Expected trades and costs
Roughly 0.5 to 1 round trip a day (my estimate). At about 1.2 to 1.3 bp, about 0.5 x 252 x 1.3 = 1.6% to 3.3% of
capital a year.

Is the published gross edge larger? No published number for this pair. SPY-IVV gaps of 0.2% or more came about 20
times a year in 2001-2010 and were sparse by its end. The feasibility bar is about 3.9 bp a trade.

## Why it may fail
- Notes' verdict: same-index ETF arbitrage DEAD for non-co-located traders; minute pairs WEAKENED / CONTESTED,
  very sensitive to cost and delay. A one-bar delay turned Bowen et al.'s hourly pairs negative; this rule always
  fills one minute late.
- Long-only holds one leg, so it carries the whole market's move for 30 minutes, not just the gap.
- A gap between SPY and DIA is often a real move in a few heavy DIA names (price weighting), which need not reverse.
- Bar prices are last trades; a gap between last trades is often stale prints or bounce (notes, topic 3).
- Registry: no rejected card is close.
- Crowding: statistical arbitrage desks trade these exact relationships at far higher speed.

## t hurdle
3.0.

## Tombstone
Kill rules from the bootstrap. Retire if live entries fall below half the backtest rate over 60 sessions.

## Sources note
Marshall et al., Budish et al., Gerig and Bowen et al. are in `research/papers/2026-11-28-intraday-rules-that-trade-often.md`
(topics 1 and 3); Do and Faff and Chen-Alexiou in `research/papers/2026-11-28-conditional-and-relative-value-reversal.md`
(topic 4); Heston et al. in the half-hour note (1b). `post_publication_from` is the first date after Marshall et
al.'s February 2001 to August 2010 sample.
