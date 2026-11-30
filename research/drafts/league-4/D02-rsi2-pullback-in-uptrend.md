---
id: D02
title: Buy top-200 stocks above their 200-session average after a two-session RSI of 5 or less, in the closing auction; sell at the first close above the 5-session average or after ten sessions
family: liquidity_provision
status: DRAFT
novelty: decay remainder
engine: stocks
strategy: rsi2_pullback_uptrend
params:
  bar_minutes: 30
  rsi_sessions: 2
  rsi_entry_max: 5
  trend_filter: true
  trend_sma_sessions: 200
  exit_sma_sessions: 5
  max_hold_sessions: 10
  max_positions: 20
  rank_vol_sessions: 60
  trade_at: close
  ibs_max: null
'null': stock_swap
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2008-01-01'
neighbors:
- label: no 200-session trend filter (same 200-session history requirement)
  params:
    trend_filter: false
- label: signals from the official close, every trade in the next opening auction
  params:
    trade_at: open
- label: only when the 15:30 price is in the bottom quarter of the day's range so far (IBS below 0.25)
  params:
    ibs_max: 0.25
sources:
- Connors & Alvarez (2008), Short Term Trading Strategies That Work (book not opened; rules from StockCharts ChartSchool and CXO, 26 Jan 2009; PRACTITIONER)
- Alvarez Quant Trading blog posts of 2013, 2015, 2018, 2019 and 2022 (the book's co-author; PRACTITIONER)
- Quantitativo, "A different indicator" (26 Sep 2024) (PRACTITIONER)
- Trading Time Machine (Johnson), 4 Mar 2026 and 6 Aug 2026 (PRACTITIONER)
- Hill (Jul 2016), StockCharts, run with Alvarez's help (PRACTITIONER)
- de Groot, Huij & Zhou (2012), Journal of Banking & Finance 36(2) (abstract; background)
- Cheng, Hameed, Subrahmanyam & Titman (2017), JFQA 52(1) (abstract; evidence against the trend filter)
- Medhat & Schmeling (2022), RFS 35(3) (abstract; evidence against, high-turnover stocks)
---

## Why this draft exists
The owner asked what "stock experts" teach. Of the eight practitioner families in the notes, one has positive results
on single large US stocks after 2016 in tests by people other than the seller: buying a short pullback in a stock that
is in an uptrend, Larry Connors and Cesar Alvarez's two-session RSI rule (practitioner note, rank 1). Its two known
risks are the two things this lab tests best:
- whether it beats random stocks held over the same days (no published test does this);
- whether its fills are honest.

## Originality
**What remains of a published effect after decay.** The co-author's own count shows the average trade halving: 0.89%
in 2003-07, 0.52% in 2010-18 and 0.33% in 2017-18, before costs (Alvarez 2019, Russell 3000). This draft measures
what remains in the top 200 since 2016, with honest fills (the decision uses a 15:30 price, the purchase is at the
official close) and against the volatility-matched twin.

Graveyard: pullback rules on funds were rejected (H008, SPY after a three-day fall; H017 and H018, Bollinger bands;
H019, SPY serial dependence). The brief admits the stock form because the published rule and its tests are on single
stocks: the book's tests on "a large set of stocks"; Alvarez on Russell 1000, Russell 3000 and S&P 500 members;
Quantitativo on S&P 500 members. The assets and the indicator differ, so it is not H017 with a filter added.

## Mechanism
- **Who must trade.** A seller who must sell now pushes a stock down for two or three days: a fund meeting
  redemptions, a risk limit, stop orders, a frightened retail holder (practitioner note, topic 1).
- **Who is paid.** Whoever buys from that seller is paid the bounce. It is the same liquidity-provision pay as D01's,
  measured on raw two-day falls instead of weekly residuals.
- **Why the trend filter.** It is meant to skip stocks that are falling on real bad news. A stock above its long
  average is less likely to be in a fundamental decline.
- **Why it persists:**
  - it needs daily monitoring of hundreds of stocks;
  - it holds stocks that keep falling: there is no stop, and the average loss is larger than the average win (payoff
    ratio 0.69 in Quantitativo; +2.33% against −3.02% and +3.16% against −3.25% in Trading Time Machine's two tests);
  - statistical-arbitrage desks compete for it, which shrinks it ("As more people trade mean reversion the smaller
    the edge gets", Alvarez 2019).

## Prediction
When a top-200 stock is above its 200-session average and its two-session RSI is 5 or less (both read at 15:30),
buying it in that day's closing auction and selling it at the first close above its 5-session average, or after ten
sessions, earns more than random top-200 stocks of the same volatility quintile bought and sold at the same closes.
Net of costs, the rule's mean daily excess return is positive with t ≥ 3.0, and it beats its stock-swap twin
(p ≤ 0.05).

## Rules
All fields are those of `research/CONVENTIONS-STOCKS.md` version 1.1, as built (`ENGINE-NOTES.md` in this folder).
Bar prices are raw; everything compared across days is built from total returns.

### Terms
- Session d, bar b. **L(d) = n_bars[d] − 2**, which equals `close_bars()[d] − 1` (engine notes P14): the last bar
  ending at or before the 15:45 decision (bar 11 on a full session, bar 5 on a 13:00 early close).
- **P(d,k)** = c[d, b*, k], with b* the largest b ≤ L(d) where c[d, b, k] is finite (the last trade at or before
  15:30); undefined if there is none.
- **Daily total return** of an earlier session j: r(j,k) = (1 + night[j,k]) × C[j,k] / O[j,k] − 1.
  **Today to 15:30:** y(d,k) = (1 + night[d,k]) × P(d,k) / O[d,k] − 1.
- **Total-return index:** T(j,k) = T(j−1,k) × (1 + r(j,k)) when r(j,k) is finite, and T(j,k) = T(j−1,k) when it is
  missing. T = 1 before the key's first finite return in the panel. (A missing session makes the key ineligible while
  it is inside a window; see below.) **Today's 15:30 value:** T*(d,k) = T(d−1,k) × (1 + y(d,k)), undefined when
  y(d,k) is.
- **Averages including today's 15:30 value:**
  - A200*(d,k) = [T*(d,k) + Σ over j = d−199 … d−1 of T(j,k)] / 200;
  - A5*(d,k) = [T*(d,k) + Σ over j = d−4 … d−1 of T(j,k)] / 5.
- **Two-session RSI** (Wilder's smoothing with n = 2):
  - for each session j: Δ(j) = T(j) − T(j−1); AvgUp(j) = (AvgUp(j−1) + max(Δ(j), 0)) / 2; AvgDn(j) =
    (AvgDn(j−1) + max(−Δ(j), 0)) / 2. Both start at 0 before the key's first change.
  - Today's value uses the 15:30 index: Δ* = T*(d) − T(d−1); AvgUp* = (AvgUp(d−1) + max(Δ*, 0)) / 2; AvgDn* =
    (AvgDn(d−1) + max(−Δ*, 0)) / 2; RSI*(d,k) = 100 × AvgUp* / (AvgUp* + AvgDn*), or 50 when both are 0.
  - AvgUp and AvgDn for later sessions always use true closes, never the 15:30 value.
  - Changes of a total-return index make the RSI blind to ex-dividend drops and splits. The level of T depends on
    where the panel starts, but the RSI and both average tests do not, because they are ratios.
- **Volatility:** σ60(d,k) = the standard deviation of r(j,k) over j = d−60 … d−1, with at least 40 present. This is
  the twin's own definition (section 9; engine notes T4).

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Exits first.** A key bought at the close of session d0 is sold in the closing auction of d if
   T*(d,k) > A5*(d,k) × (1 + 1e−7), or if d = d0 + 10. If T*(d,k) or any of the five values in A5*(d,k) is missing
   (for example, no trade in bars 0 to L(d)), only the ten-session exit applies that session.
2. **Entry conditions**, for a key that is not held and was not sold at this close:
   - U[d,k] = 1;
   - r(j,k) finite for every j from d−199 to d−1, and y(d,k) finite;
   - T*(d,k) > A200*(d,k) × (1 + 1e−7) (the trend filter);
   - RSI*(d,k) ≤ 5.
3. **Places:** at most 20 keys are held. If more keys qualify than places are free, take them in order of σ60,
   highest first (keys with unknown σ60 last; ties by key name, ascending).
4. **Weights:** N[d,k] = 1/20 for every key held after the close, 0 for the rest. W[d+1, b, k] = N[d,k] for every bar
   b < n_bars[d+1]. Weights change only at closes.

### Which returns are earned
A key bought at the close of d0 and sold at the close of d1 earns the close-to-close total returns of sessions d0+1
to d1, at most ten sessions.

### Corporate actions, early closes, halts and the universe
- **Ex-dividend, split and spin-off days:** T is a total-return index, so neither the RSI nor the averages see a false
  fall. A held key earns the dividend through `night`.
- **Early-close sessions:** decision at 12:45 with L(d) = 5; trades at the 13:00 close.
- **Universe:** entry needs U[d,k] = 1. A held key that leaves the top 200 is held to its exit; if it has no bars
  then (a year outside its download plan), only the time exit can fire, and the engine fills it at the official close
  (engine notes P2).
- **Halts:** the rule does not test for them. On a session with no daily bar the engine keeps the held weight until
  the first transition it can fill (engine notes E1) and counts the move across the gap (E2). A key that stops
  trading is ended by the engine (section 4; E3).
- **Start:** the 200-session history exists from about 18 October 2016, because the daily files begin on 2016-01-04.
  Build the panel with `history_from` = 2016-01-04. There is no trade before that date.

### Ties
The two average tests compare today's 15:30 value with averages built from earlier closes. They therefore use the
tolerance of `CONVENTIONS-INTRADAY.md` section 2: "above" means more than the average times (1 + 1e−7), and a value
within one part in ten million of the average counts as equal (not above). RSI* ≤ 5 is compared exactly. Ranking ties
go to the key name.

### Position size
1/20 of capital per key, at most 20 keys, never more than 1 in total.

## Neighbours (each differs in kind; declared before any run)
1. **No trend filter** (`trend_filter: false`): drop the test T* > A200*. Keep the 200-session history requirement, so
   the neighbour starts on the same date. Alvarez (2019) found the filter "does not add anything". Cheng, Hameed,
   Subrahmanyam and Titman (2017) find reversals stronger after a quarter of declines, which is exactly what the
   filter excludes.
2. **Trade at the opens** (`trade_at: open`). The conditions are computed after the official close of d, with T(d,k)
   in place of T* and both averages and the RSI on true closes. Every trade goes to the next opening auction:
   - buy at the open of d+1 (W[d+1, 0, k] = 1/20, which needs U[d+1, k] = 1);
   - a key whose exit condition holds at the close of d1 is sold at the open of d1+1;
   - the time exit sells at the open of the eleventh session after the signal (ten sessions held);
   - places and ranking as in the baseline, counted at each open.

   This is the implementation of Alvarez (2019) and Quantitativo (2024). It reads the true close, and it moves every
   trade to the time of day with the widest spreads: the fill risk the practitioner note names.
3. **Close near the day's low** (`ibs_max: 0.25`): one added entry condition, IBS*(d,k) = (P − Lo) / (Hi − Lo) < 0.25,
   where Hi and Lo are the highest h and lowest l of bars 0 to L(d) of day d (a key with Hi ≤ Lo does not qualify).
   In Alvarez (2022), on S&P 500 members, keeping only IBS below 25 kept 63% of the trades and raised the average
   trade by 21%.

## When each input is known
- T(j), AvgUp(d−1), AvgDn(d−1), the earlier terms of both averages, and σ60: after the close of d−1.
- night[d,k] and O[d,k]: from bar 1 of d.
- P(d,k) and the day's range so far: at 15:30.
- U[d,k]: on session d.

Orders go to the closing auction of d. In neighbour 2, everything is known after the close of d, and orders go to the
opening auction of d+1.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`. The practitioner note's first cross-cutting fact is that "costs do not
decide these rules; the twin does":
- an average large stock rises about 15 to 25 bp over 4 to 5 sessions;
- in 2014 the Russell 1000 RSI(2) trade averaged about 0.13%, while the index made about 0.22% over the same 4.8
  days.

Signals cluster on market down days. The matched twin buys stocks of the same jumpiness at the same closes, so it
shares the market's bounce, and the rule wins only if the pulled-back stocks beat random stocks bought on those same
days. Reported, not deciding: the unmatched twin, and the beta and alpha against SPY.

## Baseline parameters and why
- **RSI(2) at 5 or less, the 200-session filter, the exit on a close above the 5-session average, no stop:** Connors'
  published rule (StockCharts; CXO's review). Connors found "buy below 5" did better than "below 10", and that stops
  hurt for stocks.
- **The ten-session time exit:** not in Connors. It is the brief's horizon limit and the time exit Alvarez (2018)
  uses.
- **Decide at 15:45 from the 15:30 price, buy at the official close:** Connors enters "just before the close", and a
  rule cannot buy at the close it reads (practitioner note, the fills). With 30-minute bars the last readable price
  is 15:30.
- **20 places of 5%:** a tenth of the universe, as in D01. The published tests use 4 to 20 places (Trading Time
  Machine 4, Quantitativo 10, Hill 20).
- **Highest volatility first:** "most tests rank candidates high-volatility first" (practitioner note; Quantitativo,
  Alvarez). The 60-session window is the twin's, so the ranking and the twin's quintiles measure the same thing.
- **A total-return index:** the practitioner note warns that unadjusted prices make an ex-dividend drop look like a
  pullback.

## Expected trades, costs and feasibility
- **Start:** mid-October 2016, so round 1 is about 3.2 years for this rule.
- **Trades:** Alvarez (2015) found 6.7% of Russell 1000 stock-days on the signal. If about half of those are new
  entries, that is about 1,700 a year across 200 stocks without the filter. The filter and the 20 places cut it, and
  signals bunch on market down days, when places run out. About 500 to 900 a year, or 1,600 to 2,900 in round 1 (my
  arithmetic). A signal-only count before registration would settle it.
- **Holding time:** about 4 to 5 sessions (Alvarez 2015: 4.1 to 5.1 days), at most 10. Exposure varies: often full
  after market falls, partly in cash during calm rises.
- **Cost per round trip:** both sides in the closing auction, about 1.7 bp for a $100 stock with a one-cent spread
  (1.2 to 2.7 bp across prices), or about 0.4% to 0.8% of capital a year. Neighbour 2 pays two opening-auction sides
  at the measured `open` half-spread, which this draft did not read (perhaps 3 to 7 bp a round trip; T0).
- **Gross edge per trade needed:** about 1.7 bp to break even; about 5 bp under the three-round-trip feasibility rule.
- **Published size per trade (gross, before costs):**
  - +0.33%: Alvarez, Russell 3000, 2017-18;
  - +0.36%: Quantitativo, S&P 500 members, 2004 to 2024;
  - about +0.90%: Trading Time Machine, Nasdaq-100, 2016-2026, with limit orders filled whenever touched.
  - Less a random stock's drift over the same days (15 to 25 bp), that leaves perhaps 10 to 65 bp over the twin
    (practitioner note's arithmetic). This clears 5 bp, if the comparison with random stocks holds; no test has made
    that comparison.

## Why it may fail
- **The notes' verdict: WEAKENED.**
  - It has never been peer-reviewed, and the co-author's count shows it halved.
  - His simpler live strategy lost money in 2017 and 2018.
  - It has never been compared with random stocks.
- **The twin.** The published gross results may be mostly the drift of the market and of volatile stocks, which the
  twin shares.
- **The fill.**
  - The 15:30 price misses the last half hour, when the day's losers tend to bounce (the end-of-day reversal), so some
    signals have already reversed by the purchase.
  - The best recent test assumed limit orders filled whenever touched, which overstates.
- **The universe.** The top 200 are high-turnover stocks, where Medhat and Schmeling find one-month continuation.
- **Strong up years.** The rule lagged the index in strongly rising years (2019, 2023 and 2024 in Trading Time
  Machine). Rounds 1 and 2 include 2017, 2019 and 2021.
- **No stop.** A stock falling on news is held up to ten sessions.
- **Cost sensitivity:** low in the baseline (well under 1% a year). Neighbour 2's opening spreads could matter.

## t hurdle
3.0. The rule's record is practitioner-only and has never been peer-reviewed, so, as for H017 and H018, the higher
bar applies. Its mechanism, short-term reversal, is peer-reviewed; the rule is not.

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.

## Sources note
Every source is in `research/papers/2026-11-29-practitioner-rules-on-large-stocks.md`: topic 1 for the rule and its
tests, topic 3 for IBS, and "Three facts that cut across all families" for the twin and the fills.
`post_publication_from` is the first date after the book's 1995-2007 test sample. The book itself was not opened, and
its rules come from StockCharts and CXO, so they should be checked against the book before registration. Engine
behaviour is cited from `ENGINE-NOTES.md` in this folder.
