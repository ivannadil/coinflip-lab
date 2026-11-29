---
id: L06
title: Each morning, take the equity fund with the most unusual opening volume and own it on an up first five minutes
family: intraday_momentum
status: DRAFT
novelty: transplant
engine: intraday
strategy: in_play_fund_breakout
params:
  universe: equity15
  rv_lookback_sessions: 14
  rv_min: 1.0
  range_minutes: 5
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2024-01-01'
neighbors:
- label: opening relative volume at least 2.0
  params:
    rv_min: 2.0
- label: all 21 funds, bonds and gold included
  params:
    universe: all21
sources:
- Zarattini, Barbon & Aziz (2024), "A Profitable Day Trading Strategy For The U.S. Equity Market", SFI RP 24-98, PRACTITIONER (tables via Tradoki and DanFin reviews, secondary)
- Sun (Aug-Sept 2026), "Pricing the Fill", GitHub, PRACTITIONER, pre-registered
- QuantConnect, "Opening Range Breakout for Stocks in Play", PRACTITIONER
- Xiao, Yin & Zhao (2020), JFR 43(3) (introduction only)
- Berkman, Koch, Tuttle & Zhang (2012), JFQA 47(4) (abstract)
---

## Why this draft exists
"Depending on the situation": the notes say the selection step, not the breakout, carries the stocks-in-play
result (3.2% a year unfiltered against 41.6% for the top-20 relative-volume names, secondary). This draft fixes
the situation in advance: a fund whose opening volume is unusually high.

## Originality
Transplant. The paper selects single stocks; the lab has 15 equity funds. Sector and country funds can be "in
play" too, when news hits one industry or region.

## Mechanism
When a fund trades far more than usual in its first five minutes, someone with news or a large order is active.
The paper's claim: that imbalance persists through the day. Who is on the other side: liquidity providers who
sell to the early buyers. Why it would persist: news-driven repositioning by institutions takes hours. Against
it: moves without news tend to reverse, and unscheduled-news moves continue (Xiao et al. 2020, for ETFs); bars do
not say which kind today is.

## Prediction
On days when the equity fund with the highest opening relative volume (at least its 14-session average) closes
its first five minutes up, that fund held from 09:35 to the close, sold early below its five-minute low, earns
more, net of costs, than the same rule applied to a randomly chosen fund that also opened up.

## Rules
Terms (from `research/CONVENTIONS-INTRADAY.md`). Minutes m = 0 (09:30) to 389. P_i[m] is fund i's last traded
price at the end of minute m. The holding during minute m uses bars of minutes 0 to m-1 only and trades at the
first price of minute m. R = `range_minutes` (5).

Universe `equity15`: SPY, QQQ, IWM, DIA, EFA, EEM, XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. `all21` adds IEF,
TLT, SHY, LQD, HYG, GLD.

Opening relative volume: OV_i[d] = sum of v_i[0..R-1]. RV_i[d] = OV_i[d] / (average of OV_i over the previous
`rv_lookback_sessions` (14) full-length sessions). RV is defined only if at least 10 of those 14 sessions have
OV > 0.

Selection at minute R: the fund with the highest RV_i (ties: the first in the list above). If its RV < `rv_min`,
no trade today.

Trade, for that one fund only (the same as L05):
- If P_i[R-1] > o_i[0], hold from minute R. Otherwise no trade today (a short in the paper).
- Stop: for m >= R+1, if P_i[m-1] < LOW_i (the lowest low of minutes 0 to R-1), sell at minute m. No re-entry.
- Otherwise hold to the close.

Last usable minute: R-1 for the selection and entry; m-1 for the stop.

Early-close days: no trade. Early-close sessions are skipped in the 14-session average.

Missing data: a fund with no bar at minute 0, or fewer than R-1 bars in minutes 0 to R-1, cannot be selected.

Repeats: one trade a day at most.

Position size: 100% of capital in the selected fund while held.

## When each input is known
The 14-session averages: before the open. OV_i, o_i[0], LOW_i, P_i[R-1]: at 09:35. Stop prices: one minute
before each order.

## Coin-flip twin
Custom: keep the days and the breakout rule, randomise the fund. On each day the strategy trades, a twin picks one
fund uniformly at random from the universe funds that are selectable that day and whose first five-minute bar
closed up, and applies the same entry, stop and close exit to it. On days the strategy does not trade, the twin
does not trade. 500 twins. What it randomises: the choice by relative volume. It asks whether the most unusual
opening volume picks a better fund than chance on the same mornings. Note: a twin's fund may cost more or less to
trade than the strategy's (XLF costs most); the report should show twin costs beside the strategy's.

## Baseline parameters and why
- Relative volume of the first five minutes against its 14-session average, at least 1.0: the paper's measure,
  window and threshold. The paper's "at least 100%" is read here as a ratio of at least 1.0 (UNVERIFIED reading).
- Top one fund: the paper takes the top 20 of more than 7,000 stocks, about 0.3%; one of 15 funds is the
  smallest possible selection.
- Equity funds only: the paper's universe is stocks, and its ATR filter exists to drop names whose moves are too
  small to pay costs. Short-term Treasuries (SHY) fail that by nature. The all-21 version is a neighbour.
- RV at least 2.0 as the other neighbour: the paper's average trade rises with relative volume.

## Expected trades and costs
At most one trade a day; about 0.4 round trips a day (an up first bar on about half the days, and RV of the top
fund below 1.0 on some; my estimate). The cost depends on the fund: about 1.3 bp for SPY or QQQ, about 1.7 to 3.2
bp for sector funds, more for XLF. At 2 bp on average, about 0.4 x 252 x 2 = 2.0% of capital a year.

Is the published gross edge larger? Unknown for funds. In stocks the only fill-priced independent test measured
+0.078 R gross a trade in 2020 to 2026 and was net negative after publication (-0.30 R, t = -3.94, 2024-2026).

## Why it may fail
- Notes' verdict: CONTESTED, leaning DEAD after realistic fill costs, in stocks. Cheap fills still lost after
  2023 in Sun's test.
- A fund's opening volume spikes for mechanical reasons (index rebalancing, option-expiry hedging, creations),
  which carry no news.
- Volume is raw shares; a share split inside a 14-session window would distort RV (see the README).
- Spreads are widest at 09:35.
- Crowding: "stocks in play" is a staple of day-trading courses (the authors run one).
- Registry: no rejected card is close. Correlated with L05 (the same breakout rule).

## t hurdle
3.0. A transplant of a practitioner result.

## Tombstone
Kill rules from the bootstrap. Retire if one fund takes more than half of live selections over 60 sessions (a sign
that RV measures a fund's quirk, not "in play").

## Sources note
The paper, its reviews, Sun and QuantConnect are in `research/papers/2026-11-28-scanning-many-stocks-intraday.md`
(topic 1); Xiao et al. and Berkman et al. in the same file (topics 3 and 4). The paper's table figures are from two
secondary reviews; the PDF did not render. `post_publication_from` is the first date after its 2016-2023 sample.
