# League 4: the brief (single stocks, the monthly top 200)

Written and committed 2026-11-29, before any league-4 research and before any stock price was read for a rule.
Paper trading only. The owner's decisions and words are in `APPROVED.md` in this folder.

## Why league 4

Fifty-one ideas on funds have been tested (33 daily, 18 intraday); only the two month-end bots survive. The owner
chose to move to individual stocks (the 200 most traded each month) and asked for a bot that trades much more often
than the month-end bots, with "a very high chance of working", "significantly better than a coin flip", built from
"lots of research into what these stock experts are saying and these research papers", ending in "a unique idea".

## What the lab can test (the hard limit)

- One-minute bars (open, high, low, close, shares, trade count, volume-weighted price) for the monthly top 200 S&P
  500 members, 2016-01-04 to 2026-11-27. Rankings start in April 2016. Prices are raw; splits and dividends come
  from the daily bars.
- Daily bars for every S&P 500 member since 2016, with split-adjusted and dividend-adjusted closes, so every
  ex-dividend date and amount and every split is known.
- The dated member list since 1996, so index additions and removals are known by their effective dates (not the
  announcement dates).
- The lab's 21 funds in minutes and days (SPY, QQQ, DIA, IWM, the nine sector SPDRs XLB to XLY, TLT, IEF, SHY, LQD,
  HYG, GLD, EFA, EEM), the VIX and the 13-week T-bill rate daily, and FOMC, CPI and payroll dates.
- **Not available:** earnings dates, news, analyst forecasts, options prices or open interest, short interest, order
  books, accounting data. An idea that needs one of these is listed with the free source that could supply it (for
  example SEC EDGAR filings for earnings dates), but not drafted: a new source needs the owner's yes.
- **Long-only.** Shorting is the owner's open decision. A draft may say how a short side would change it.
- **Stretches:** round 1 is 2016-04 to 2019-12; round 2 is 2020-2021; 2022 onward is held back for the final. Each
  costs the same: large stocks usually quote one cent wide, about 0.5 basis points a side on a $200 stock and 2 on
  a $50 stock, plus slippage. The cost model is fixed in a conventions page before any run.

## The owner's request in research terms

1. **"A very high chance of working."** Rank families by the evidence that the effect is still there: independent
   replications, survival after publication, presence in the largest stocks, size per trade against the cost of
   trading them, and results since 2016. A famous effect that died is not a high chance.
2. **"Higher volume."** Rules that act on most days across many stocks: hundreds to thousands of trades a year. The
   holding time must be long enough for the edge per trade to clear costs; from 30 minutes to about ten sessions.
3. **"Significantly better than a coin flip."** The twin buys random stocks from the same day's top 200 at the
   same moments and holds them for the same time. A rule beats it only by choosing better stocks, not by owning
   stocks. Win rate is not the test: H017 won 76% of its trades and failed.
4. **"A unique idea."** Either a mechanism that has not been tested on these stocks at this horizon, or a known
   effect joined to a mechanism that says when it should be strongest. Always a mechanism: who is forced or paid
   to trade predictably, and why it persists.
5. **"Changing it, and not changing it slightly."** Every draft declares up to four neighbours that differ in kind,
   not in decimals. One second try per family after round 1, under the rules in `APPROVED.md`.

## What the lab already knows (read first; do not repeat it)

- 2026-11-28 notes: `scanning-many-stocks-intraday` ("stocks in play" breakouts lost after realistic fills since
  publication), `half-hour-horizons-and-conditions` (the half-hour reversal in large stocks is alive before costs
  and dead after them), `intraday-rules-that-trade-often`, `conditional-and-relative-value-reversal`,
  `who-profits-from-trading-often`, `universe-and-costs-for-many-stocks`, `fair-contests-on-past-data`.
- 2026-11-29 notes: `52-week-and-all-time-high-anchors`, `behavioural-calendars`, `predictable-rebalancing-flows`,
  `options-pinning-and-dealer-gamma`, `payment-and-tax-calendars`, `settlement-and-roll-calendars`,
  `small-frozen-models`, `combination-forecasts-and-votes`, `lead-lag-among-the-funds`, `macro-release-drift`,
  `support-resistance-and-round-numbers`.
- The plan's own summary (`docs/STOCK-SCANNER-PLAN.md`): a sharp move with no news tends to partly reverse and a
  move on news tends to continue; published intraday edges in single stocks are about the size of a round trip's
  cost.
- The lab's results on funds: costs and the twin test removed nearly everything; the best intraday rule (L08,
  buying SPY after a large up gap) failed round 2.

## Five research questions, one scout each

- **A. What lasts.** Which short-horizon effects in single stocks (holding from 30 minutes to about two weeks) still
  exist after publication and after costs in the largest US stocks, and since 2016? Replication projects and
  meta-studies, trading-cost studies, the decay of daily statistical arbitrage in S&P 500 stocks.
- **B. Night and day.** The overnight and intraday parts of a stock's return: how persistent each part is, momentum
  in one and reversal in the other, buying at the open and institutional trading in the day, and rules that trade
  at the open and the close.
- **C. Predictable demand on known dates.** Dividend months and ex-dividend days, index additions and removals (with
  the member list's dates), monthly option expiration in single stocks, month-end and quarter-end flows into stocks,
  and any other forced flow the lab's data can date. For each: who must trade, how much, and whether it is still
  visible since 2016.
- **D. What practitioners use, tested by someone else.** Buying dips in an uptrend (Connors' two-day RSI and
  similar), buying gaps down (Ernest Chan), narrow-range and inside-day breakouts (Toby Crabel), new-high breakouts
  (William O'Neil, Mark Minervini), "episodic pivots" (a gap up on very large volume), internal bar strength, and
  others that "stock experts" teach. Only results on single large US stocks after costs, with independent tests
  where they exist.
- **E. A stock against its peers.** Industry-adjusted (residual) reversal, lead and lag between a stock, its sector
  fund and its peers inside the day and across days, catch-up of laggards, pairs, short-term momentum among
  high-turnover stocks, reversal profits that rise with volatility, and machine-learned daily rankings of S&P 500
  stocks with their documented decay.

## What each scout writes

One note in `research/papers/` named `2026-11-29-<topic>.md`, in the format of the existing notes: per topic, the
canonical papers opened, the mechanism, the sample and the size, conflicting evidence, evidence after publication
and since 2016, a verdict (ALIVE, WEAKENED, DEAD or CONTESTED), the state variables, what the lab's data can and
cannot measure, and the size per trade against a cost of 1 basis point a side. It ends with "What this means for
league 4": at most five candidates ranked by evidence, never by how a backtest might look.

## Then

A mechanism analyst reads the five notes and drafts at most six league-4 rules (`D01-<slug>.md` onward) with the
baseline, up to four neighbours that differ in kind, the twin, the expected trades a year, the cost per trade, the
gross edge per trade the rule must exceed, and why it may fail. Nobody reads a stock price, a report or an audit
while researching or drafting.

## Not allowed

- A rule already run on the funds, in leagues 1 to 3, slates 2 and 3 or the daily batches, in another form; a filter
  on a rejected card. On stocks, an idea the lab rejected on funds may enter only if the published effect is a
  single-stock effect (the plan's example: the sharp fall the market did not share, L09).
- Settings chosen from a result. Do not open `research/reports/`, `research/audits/` or any price file.
