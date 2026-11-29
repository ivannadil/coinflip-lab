---
id: H019
title: Own SPY for the next session when a declining-weight sum of its last four daily returns is negative
family: liquidity_provision
status: CARD
novelty: replication
strategy: weighted_reversal_index
params:
  symbol: SPY
  weights:
  - 4
  - 3
  - 2
  - 1
  lag: 0
'null': shift
t_hurdle: 2.0
registered: '2026-11-28'
neighbors:
- label: signal one close earlier (strict)
  params:
    lag: 1
- label: equal weights on the last four returns
  params:
    weights:
    - 1
    - 1
    - 1
    - 1
- label: QQQ
  params:
    symbol: QQQ
post_publication_from: '2017-01-01'
sources:
- Baltussen, van Bekkum & Da (2019), JFE 132(1)
- Portnaya (2026), arXiv 2606.29591 (preprint)
- Baltussen, Da, Lammers & Martens (2021), JFE 142(1)
- Drechsler, Moreira & Savov (2020), NBER w27959
---

## Why this card exists
The owner wants rules that trade through the whole month, and a mean-reversion idea with real academic
support. Baltussen, van Bekkum and Da (2019) find that day-to-day dependence in stock index returns turned
negative in the 2000s, across 20 indexes: an index that has fallen over the last few days tends to do a little
better over the next one. This card tests the long side of trading against that dependence in SPY.

## Originality
What remains of a published effect after its sample. The paper is peer-reviewed and its sample ends on
31 December 2016. The notes found no independent, peer-reviewed test of the direction of daily index reversal
after 2016, so the years 2017 to 2021 here, and the lockbox after them, are the first look at it outside the
paper. The card also departs from the paper in two declared ways (see "Departures from the paper").

## Mechanism
Who is on the other side: traders in index products. Futures, ETFs and index funds let investors buy or sell
the whole market in one trade. Arbitrage between those products and the underlying stocks passes the
products' order flow into the index. When that flow is noise (hedgers, rebalancers, investors who must trade
now), it pushes the index away from value for a few days, and whoever takes the other side earns the return as
it comes back (Baltussen et al., as recorded in the 2026-11-28 band note, topic 1). The authors support the
causal link with index weight changes in Japan and with S&P 500 membership tests.

A second channel points the same way: hedging flows near the close push the index in the direction of the day's
move, and that move partly reverses over the next days (Baltussen, Da, Lammers and Martens 2021, 2026-11-21
note, entry 2).

Why it would persist: indexing keeps growing, and the paper finds dependence becomes more negative as index
ownership rises (each 1% rise in exposure to index products goes with a fall of about 0.031 in serial
dependence, per the CFA digest).

## Prediction
When the weighted sum 4 x r[t] + 3 x r[t-1] + 2 x r[t-2] + 1 x r[t-3] of SPY's daily returns is negative at
the close of session t, SPY's next close-to-close session (night[t+1] and day[t+1]) earns more, after costs
and in excess of the T-bill rate, than SPY sessions held with the same pattern at other times. The excess is
more than plain exposure to SPY explains.

## Rules
Parameters of `weighted_reversal_index`:
- `symbol`: the fund traded (SPY).
- `weights`: the weights on the last four daily returns, most recent first (4, 3, 2, 1).
- `lag`: 0 means the signal computed at the close of t decides the position from the close of t to the close
  of t+1 (near-close). 1 means the signal computed at the close of t-1 decides that same position (strict).

Daily return: r[s] = adjusted close[s] / adjusted close[s-1] - 1, with total-return adjusted closes from
`CONVENTIONS.md`, so a dividend is not counted as a fall.

Signal at the close of t: X[t] = w1 x r[t] + w2 x r[t-1] + w3 x r[t-2] + w4 x r[t-3], with (w1, w2, w3, w4) =
`weights`. The signal is on when X[t] < 0. X[t] = 0 counts as off.

Segments earned, with `lag` 0 (baseline). If the signal is on at the close of t, the fund is held for night[t+1]
and day[t+1]: bought (or kept) in the closing auction of t, and sold in the closing auction of t+1 unless the
signal is on again at that close. In engine terms: the weight of night[s] and day[s] both equal the signal
computed at the close of s-1. Consecutive on-signals form one continuous holding with no sale and re-purchase in
between. The open is never traded.

Segments earned, with `lag` 1 (strict neighbour). The weight of night[s] and day[s] both equal the signal
computed at the close of s-2. The held segments are the same kind (a full close-to-close session), decided one
close earlier, so no stand-in price is needed.

A repeat signal while a position is open simply keeps the position. There is no added size.

Start of the data. X[t] needs five adjusted closes (t-4 to t). Before the fifth session of the test the bot is
in cash. The test starts on 1993-01-29 for SPY (1999-03-10 for QQQ).

Missing values. If any of the five closes is missing, the previous session's signal is carried: no order is
sent. Validated data should not contain such gaps; the backtester logs any it meets.

End of the test. A position open on 2021-12-31 pays no exit cost.

Position size: 100% of the bot's capital in the fund while the signal is on; cash otherwise.

Near-close declaration (`lag` 0 only). The class sets `near_close_proxy = True`. r[t] uses the price a few
minutes before the close as the stand-in for close[t]. This matters more here than in other cards: r[t] has
the largest weight, and on a quiet day a small difference between the stand-in and the official close can
flip the sign of X[t]. Only closes are read.

## When each input is known
- Closes of t-4 to t-1: known since the earlier closes.
- Close of t: with `lag` 0, the stand-in price a few minutes before the close of t; with `lag` 1, not used for
  the order at the close of t (the order uses the signal from the close of t-1).

## Departures from the paper (declared)
- The exact published formula is UNVERIFIED. The notes say the paper's measure, MAC(5), combines daily
  autocorrelations at lags 1 to 4 with linearly declining weights, but no opened page showed the formula, and
  the paper's own trading rule was not read. The card's rule is therefore its own: a sum of the last four
  returns with weights 4, 3, 2, 1. That is one natural reading of "linearly declining weights over four lags",
  not a copy of the paper. If the full text later shows a different rule, this card is not edited; a different
  formula is a new card.
- The paper's strategy is long and short, in futures, across 20 indexes. This card holds only the long leg,
  in one ETF, and sits in cash when the signal is off.

## Baseline parameters and why
- Four lags with weights 4, 3, 2, 1: the paper's measure covers lags 1 to 4 with declining weights (UNVERIFIED
  formula; see above). Declining weights also match the mechanism: a push from index flow should fade over a
  few days, so the most recent day should count most.
- `lag` 0: the paper measures dependence close to close, so the faithful trade is from the close of t to the
  close of t+1. That requires acting at the close of t, so the rule is near-close. The strict version is a
  neighbour.
- SPY: the S&P 500 is in the paper's sample, and the paper reports its trading result for it separately
  (Sharpe 0.67 "after" a date in 1999 per a search excerpt, UNVERIFIED).

## Coin-flip twin
Shift: the same on/off pattern moved by a random number of whole sessions. This keeps the number of trades,
their lengths, the time in the market and the costs, and destroys the link between the signal and the next
session. It asks whether sessions after a negative weighted sum pay more than other SPY sessions.

## Neighbours (declared before any run)
- Signal one close earlier (strict, `lag` 1): removes the stand-in price and tests whether the effect lasts
  one more day.
- Equal weights 1, 1, 1, 1 (the plain four-day return): the result should not depend on the exact weighting.
- QQQ: a second index fund with heavy index-product trading.

## Expected trades, costs and feasibility
Counted by the lead agent without returns: X[t] is negative on 41% of sessions, and the position changes about
66 times a year. Each change is one side, so that is about 33 round-trip trades a year (about 950 before the
lockbox), lasting about three sessions on average (41% of 252 sessions divided by 33). A check on the formula
alone, with no data: if daily returns were independent, consecutive values of X would have correlation 20/30,
and the sign would change on about 27% of sessions, or 67 times a year, which agrees with the count.

Cost: 66 changes x 1.5 basis points = about 99 basis points, or about 1.0% of capital a year. With costs
doubled (gate G4), about 2.0% a year. The feasibility rule wants a gross edge of at least three times the
round trip, 9 basis points a trade. The published long-short strategy had a break-even cost of about 11 basis
points one way (CXO's summary of the 2016 working paper). Our cost of 1.5 basis points a side is well inside
that, but the long leg alone earns only part of the long-short spread, so the true margin is smaller than the
two numbers suggest.

Capacity: SPY's closing auction is very deep.

## Why it may fail
- The sign may be noise. Portnaya (2026, a preprint, abstract only) finds SPY's lag-1 autocorrelation of about
  -0.081 comes from the size of moves, not their direction: a big move predicts a smaller next move, up or
  down. The sign-only test was not significant (p = 0.11); a directional reversal appeared only at lag 3
  (p = 0.02). The author attributes it to bid-ask bounce and stale prices. If that is right, a negative X says
  little about the next session's direction, and this rule fails. This card's rule weights returns by their
  size, so it is exactly the kind of test that separates the two readings in a tradable form.
- Costs. About 1% a year at our cost model is large next to a long-only leg of a strategy whose authors' digest
  says it "may not be profitable after transaction costs". CXO called the after-cost support thin.
- No post-2016 test exists. The effect may have been strongest before publication.
- The graveyard. H002 (hold SPY overnight after a down day) and H008 (buy SPY after a sharp three-day fall) were
  REJECTED. Both are short-horizon reversal bets in SPY, and negative serial dependence would have helped both.
  This card is not a filtered version of either: it is a different, published signal with its own holding
  rule. But their failures are evidence against short-horizon reversal in SPY in this lab's data.
- Crowding: "buy SPY after down days" is a staple of trading blogs and videos, so it is assumed competed away
  until our data says otherwise. The weighted multi-day form is less common, but the idea is the same.
- Long-only and in the market 41% of the time: much of any return is plain exposure. Gate G8 asks for alpha
  against holding SPY.
- Losses arrive together. Reversal strategies carry large negative exposure to volatility shocks (Drechsler,
  Moreira and Savov), so the worst sessions will be the start of crashes, when X is negative and keeps falling.
- The near-close stand-in can flip the signal on quiet days (see Rules).

## t hurdle
2.0. This is a replication of a published, peer-reviewed effect (negative index serial dependence, JFE 2019),
traded in the direction the paper trades it. The departures (our own formula, long leg only) are declared
above and make the test harder, not easier. The bar is not lowered for anything else.

## Tombstone
Kill rules from the bootstrap. Retire if, over any 60-session live window, the stand-in price gives a
different signal from the official close on more than 10% of sessions. A written review if measured slippage
exceeds 1.5 times the cost model, because at this turnover the cost model decides the result.

## Sources note
Baltussen et al. (2019), Portnaya (2026) and Drechsler et al. are recorded in
`research/papers/2026-11-28-index-reversal-and-price-bands.md` (topics 1 and 4). Baltussen et al. was read through
index records, the CFA digest and CXO's summary; the full text did not parse, so its t-statistics, its MAC
formula and its 0.63/0.67 Sharpe ratios are UNVERIFIED. Baltussen, Da, Lammers and Martens is in the 2026-11-21
note (entry 2). `post_publication_from` is the day after the paper's sample ends (31 December 2016).

## Feasibility counts (no returns were looked at)
From the lead agent, with weights 4, 3, 2, 1 on SPY: the sum is negative on 41% of sessions, and the position
switches about 66 times a year.
