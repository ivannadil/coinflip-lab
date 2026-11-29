# Literature map: predictability at 15 minutes to 2 hours, the "situations" that change it, and machine learning at these horizons

_Compiled 2026-11-28 by a research agent for the lab. This file builds on `2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 1, 2 and 4: market intraday momentum, dealer gamma, periodicity and overnight/intraday reversal) and on `2026-11-28-intraday-rules-that-trade-often.md` (topics 1 to 4: 1-to-60-minute predictability, ORB, VWAP, gap and time-of-day rules, pairs, order-book ML). Those entries are not repeated. Where I found newer evidence on an item they cover, I add it as a short follow-up and say so. Daily-bar calendar effects (FOMC drift, announcement premium, OPEX week, turn of month) are in `2026-11-21-calendar-overnight-and-flow-effects.md`. This file covers only what those events do to returns at 15 to 120 minutes. I did not open anything in `research/reports/` and did not look at any backtest result of the lab._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title: an IDEAS or EconPapers record, an arXiv abstract or HTML page, a journal or repository page, or the author's or firm's own page.
- **No PDF rendered in this session.** WebFetch returned every PDF as compressed binary, and the local PDF reader failed because `pdftoppm` is not installed. So for nearly every peer-reviewed paper I read **only the abstract or index record**. Full text was read for one paper on arXiv's HTML mirror (Heston, Korajczyk and Sadka 2010) and for one arXiv HTML preprint (Ballarin et al.). Blog and firm posts were read in full where they were not paywalled.
- "(snippet)" means the number came from a search-engine excerpt of a page I could not open. "(secondary)" means it came from a summary site such as CXO Advisory, which I did open. Treat both as UNVERIFIED until checked against the paper.
- **PRACTITIONER** means not peer-reviewed: the author's own backtest, a firm note, a blog, a forum post or a GitHub repository. Several of them are from firms that sell data or recruit traders, and I note that interest.
- "Trades a day" is my own arithmetic when the source does not say it, and is marked "(my arithmetic)".
- A number of the 2026 items are preprints or blogs. They are the newest evidence but also the least checked.

## What this means for rules that trade a couple of times an hour

These are facts about the evidence, costs and data. They are not recommendations, and no parameter here comes from a backtest.

1. **There is no documented general "the last half-hour predicts the next half-hour" effect in US index ETFs.**
   - The studies that looked at many pairs of half-hours find predictability only at particular times of day, mainly into the last half-hour. Sun, Najand and Shen (2016, SPY 1998-2011) found that lagged half-hour *returns* predicted only the final half-hour.
   - A 2026 firm study tested all 78 ordered pairs of half-hours on SPY, QQQ and IWM for 2021-2026. It found one robust cell, 13:00-13:30 into 13:30-14:00, and that cell appears only on Treasury-auction days. That study is PRACTITIONER and ran 234 tests.
   - In single large stocks, the previous half-hour *reverses* slightly. That reversal is smaller than the bid-ask spread for every size group (Heston, Korajczyk, Sadka 2010, full text).
2. **The best-known half-hour effect, first half-hour into last half-hour on SPY, has not held up in US data after about 2013.** Three independent re-tests agree:
   - 2013-2019: slope t = 0.20 (PRACTITIONER).
   - 2014-2026, after 2 bp: net negative in SPY, QQQ, IWM and DIA (PRACTITIONER, in the earlier file).
   - 2022-2026 on SPX: flat in every year (PRACTITIONER).
   - One 2021-2026 study finds the sign *reversed* on SPY (t = -2.3).
   - The out-of-sample evidence from futures is the same (Rosa 2022, earlier file).
   - Outside the US the effect is reported in 12 of 16 developed markets (snippet), in China, in Chinese commodity futures, in the ruble market and in the oil ETF. All of those samples end in 2018 or earlier, and none that I could open reports results net of costs in its abstract.
3. **The gross edges at these horizons are a few basis points per trade.** The newest gross figures are about 2 to 5.5 bp per half-hour event (auction-day cell), about 1.3 bp per trade (15-minute reversal) and 1.75 to 3 bp per half-hour (large-stock periodicity). Breakeven costs reported by re-testers are about 1 to 2.2 bp per trade. Arithmetic only: at 2 bp per round trip, ten round trips a day cost about 20 bp a day, which is larger than every gross intraday edge in this file and the two earlier files.
4. **The "situations" with the most consistent support are high volatility, large opening moves and high volume.** Every paper that splits by them finds the effect stronger on volatile or high-volume days:
   - Gao et al. (2018), Li, Sakkas and Urquhart (2022) and Jin et al. (2020).
   - Yang (2021), Huddleston, Liu and Stentoft (2023) and Lundström (2013/2017).
   These are mostly **in-sample splits by the original authors**. I found no independent out-of-sample test of any of them as a filter at these horizons.
5. **Announcement days change *which* interval matters, and the direction of the effect is contested.**
   - Gao et al. report stronger momentum on major news days.
   - Yang (2021, China) reports a stronger effect on days *without* economic news.
   - In the oil ETF, the predictive interval moves to the half-hour just after the 10:30 EIA release (Wen et al. 2023). An earlier paper by the same group found the announcement information did not predict at all (Wen et al. 2021).
   - Any announcement-day test needs a dated event calendar (FOMC, CPI, payrolls, Treasury auctions). That calendar is not in minute bars.
6. **Implied volatility as a situation variable needs care with the lab's data.**
   - The intraday VIX studies use minute-by-minute VIX (Ferreira and Medeiros 2021; the Zarattini group). The lab has only daily VIX, so only the previous close's VIX is known during the day without look-ahead.
   - One firm note found no relation between the day's average VIX and short-trade PnL in its own intraday trend rule (p = 0.91, PRACTITIONER).
7. **Classifying a day early as "trend" or "range" has almost no academic evidence of its own.**
   - The one peer-reviewed paper is Chen (2013), on Taiwan index futures for 2001-2006. It finds that the first 10 minutes predict the rest of the day net of costs.
   - "Initial balance" and day-type statistics come from indicator vendors, with methods that are not published.
   - The most recent ML test, on 5-minute bars of the Nasdaq micro future (MNQ) for 2021-2025, could not predict 10:30-to-close direction better than the base rate (Mesfin 2026, preprint).
   - The documented early-day information is mainly about **how much** the market will move (volatility is persistent). It says little about **which way**.
8. **Machine-learning results at 5 to 30 minutes that report net-of-cost profits all come from the same group of authors, using samples that end in 2016 or earlier.**
   - Huddleston, Liu and Stentoft (2023, J. Financial Econometrics) report a Sharpe of 0.98 after costs for an ensemble forecasting 5-minute market returns.
   - Liu and Stentoft (2023, SSRN, 2004-2016) report net Sharpe up to 2.21 on ETFs, but "many method-horizon combinations were negative" (secondary). Their predictors are the lagged returns of every index member, which minute bars for the ETF alone cannot supply.
   - Huddleston et al. report that predictability fell after decimalization.
   - I found **no independent replication** and no result after publication. Other studies either do not net out costs or report negative out-of-sample R² (Ballarin et al., tested only on 2013).
9. **Combining signals is where the positive ML results come from.** An ensemble beat single models (Huddleston et al.), and a regularized model across hundreds of factor signals traded ETFs profitably after costs, mostly in high-uncertainty periods (Aleti, Bollerslev, Siggaard 2025). No study I opened tests a combination of a few price-only signals against its best single member, net of costs, at 15 to 120 minutes on a long-only ETF book.
10. **Long-only matters for reading these papers.** Almost every result is a symmetric long/short market-timing rule or a long-short stock portfolio. Few report the long side separately. One firm note on its own rule shows the short side's profitability does not depend on VIX (PRACTITIONER).

---

## Per-topic entries

### 1. Half-hour to two-hour predictability: does the previous interval, or the move since the open, predict the next interval?

**1a. Market and index level (time-series), papers after Gao, Han, Li and Zhou (2018)**

| Item | Type | Sample | Instrument, interval | Which interval predicts which | Size and statistics | Costs | Read |
|---|---|---|---|---|---|---|---|
| Gao, Han, Li, Zhou (2018), JFE 129(2):394-414 (earlier file, entry 1); abstract re-opened on a [Scribd copy](https://www.scribd.com/document/568229114/Indatray-Momentum) | Peer-reviewed | 1993-2013 | SPY and 10 other ETFs, half-hour | First half-hour (from the previous close) → last half-hour. The twelfth half-hour adds to it | Out-of-sample R² 1.2-1.4% (first alone), 1.8-2.0% with the twelfth half-hour; working-paper versions differ (snippet, UNVERIFIED). Stronger on high-volatility, high-volume, recession and major-news days (abstract) | "Transaction costs reduce average returns by only 1.22% to 4.30%" (snippet, UNVERIFIED); the earlier file has 7.96% → 6.52% a year from another snippet. The versions conflict | Abstract |
| Sun, Najand, Shen (2016), "Stock return predictability and investor sentiment: A high-frequency perspective", JBF 73:147-164, [IDEAS](https://ideas.repec.org/a/eee/jbfina/v73y2016icp147-164.html); [CXO summary](https://www.cxoadvisory.com/sentiment-indicators/high-frequency-investor-sentiment-and-stock-returns) | Peer-reviewed | 1998-2011 (secondary) | SPY, half-hour; Thomson Reuters MarketPsych sentiment | Lagged half-hour **sentiment** predicts the next half-hour, mostly in the last four half-hours. Lagged half-hour **returns** predict only the last half-hour | Gross Sharpe shown only in a chart (secondary) | Gross only. CXO: frequent trading and costly data "may" offset profits | Abstract + secondary |
| Zhang, Ma, Zhu (2019), "Intraday momentum and stock return predictability: Evidence from China", Econ. Modelling 76:319-329, [EconPapers](https://econpapers.repec.org/RePEc:eee:ecmode:v:76:y:2019:i:c:p:319-329) | Peer-reviewed | not on page | Chinese market, half-hour | First and/or seventh half-hour → last half-hour. Morning → afternoon (across the 90-minute lunch break) | Significant in and out of sample, with economic gains in market timing (abstract) | not on page | Abstract |
| Yang (2021), "Last hour momentum in the Chinese stock market", China Finance Rev. Int. 12(1):69-100, [IDEAS](https://ideas.repec.org/a/eme/cfripp/cfri-06-2021-0106.html) | Peer-reviewed | 2012-2017 | CSI 300 index and its ETF, half-hour | **Sixth half-hour → seventh, and seventh → eighth.** These are adjacent pairs, the closest to an "interval predicts the next interval" result I found | 9.673% annualized excess return for an ETF strategy, which is possible because of T+0 ETF trading. A search snippet gives R² 3.8% for the seventh half-hour (UNVERIFIED) | not on page | Abstract |
| Li, Sakkas, Urquhart (2022), "Intraday time series momentum: Global evidence and links to market characteristics", JFM 57:100619, [IDEAS](https://ideas.repec.org/a/eee/finmar/v57y2022ics138641812100001x.html) | Peer-reviewed | not on page (SSRN version 2019) | 16 developed markets, half-hour | First half-hour → last half-hour | "Economically sizable and statistically significant both in- and out-of-sample in most countries" (abstract). 12 of 16 markets significant (snippet). Stronger with low liquidity, high volatility and discrete news | not on page | Abstract. **This resolves the UNVERIFIED flag in the 2026-11-28 rules file** |
| Elaut, Frömmel, Lampaert (2018), "Intraday momentum in FX markets…", JFM 37:35-51, [IDEAS](https://ideas.repec.org/a/eee/finmar/v37y2018icp35-51.html) | Peer-reviewed | 2005-2014 | RUB-USD on MICEX (fixed trading hours), transaction data | First half-hour → last half-hour | Stronger in crises. Driven by liquidity providers who avoid holding overnight, not informed trading | not on page | Abstract |
| Jin, Kearney, Li, Yang (2020), "Intraday time-series momentum: Evidence from China", J. Futures Markets 40(4):632-650, [IDEAS](https://ideas.repec.org/a/wly/jfutmk/v40y2020i4p632-650.html) | Peer-reviewed | not on page | Copper, steel, soybean, soybean-meal futures | First half-hour → last half-hour | Strongest in metals on high-volume or high-volatility sessions. Strategy beats always-long and buy-and-hold | Not stated whether net | Abstract |
| Wen, Gong, Ma, Xu (2021), "Intraday momentum and return predictability: Evidence from the crude oil market", Econ. Modelling 95:374-384, [EconPapers](https://econpapers.repec.org/RePEc:eee:ecmode:v:95:y:2021:i:c:p:374-384) | Peer-reviewed | 2006-2018 | USO ETF, half-hour | Only the first half-hour → last half-hour. The **overnight part** of the first half-hour carries more of the information | "Substantial profits" from market timing (abstract) | not on page | Abstract |
| Wen, Indriawan, Lien, Xu (2023), "Intraday Return Predictability in the Crude Oil Market: The Role of EIA Inventory Announcements", Energy J. 44(5):149-172, [EconPapers](https://econpapers.repec.org/RePEc:sae:enejou:v:44:y:2023:i:5:p:149-172) | Peer-reviewed | not on page | USO (per search snippet), half-hour | On EIA Wednesdays: **third half-hour** (just after the 10:30 release) → last half-hour. Other days: first half-hour only, mostly through its overnight part | Snippet: Sharpe 19.54 (EIA-day rule) vs 9.28 (first half-hour, other days). Those Sharpe levels are implausibly high for a tradable rule and are UNVERIFIED | not on page | Abstract |
| Temperance, "Market intraday momentum replicates on SPY in 2000-2012 and is flat in 2013-2019" ([Substack, 19 Nov 2026](https://temperancecapital.substack.com/p/market-intraday-momentum-replicates)) | **PRACTITIONER** (the post describes its runs as coming from a "lab research snapshot") | Aug 2000 - Dec 2019, 4,785 sessions | SPY 1-minute → previous close to 10:00 vs 15:30-16:00 | First → last only | Slope 0.060, t = 3.30, R² 1.39% (full). 2000-07 t = 3.31; 2008-12 t = 2.64; **2013-19 slope 0.003, t = 0.20**; every year 2015-19 zero or negative. 2008 alone R² 7.0% | None. Mean absolute last-half-hour move 20.1 bp | Full post |
| FirmTape, "Is intraday momentum still alive? … 1,085 SPX sessions of the 0DTE era" ([DEV Community, Aug 2026](https://dev.to/firmtape/intraday-momentum-is-dead-in-the-0dte-era-we-measured-it-on-1085-spx-sessions-43g0)) | **PRACTITIONER**, sells dealer-positioning data | 14 Apr 2022 - 20 Aug 2026 | SPX; open to 15:30 vs last 30 minutes | Rest of day → last 30 minutes | Slope +0.006, t = +0.6 overall. Yearly t between -0.7 and +1.0, with signs alternating. **Conditional on short-gamma closes (about 15% of days, their own tape-signed 0DTE book): +0.055, t = +3.1**, positive in all five years. A public open-interest gamma book shows no such effect | Not discussed | Full post |
| Vortex Capital Group (VCG Research), "The 1PM Echo: Treasury Auctions Are the Last Living Signal on the Half-Hour Clock" ([firm page, 4 Jul 2026](https://www.vortexcapitalgroup.com/insights/the-1pm-echo-treasury-auctions-are-the-last-living-signal-on-the-half-hour-clock)) | **PRACTITIONER**, prop firm recruiting traders | 4 Jan 2021 - 2 Jul 2026, 1,370 sessions | SPY, QQQ, IWM (and TLT), 30-minute SIP bars | **All 78 earlier-to-later half-hour pairs**, with a cell counted only if \|t\| ≥ 2.5 in all three ETFs | 13:00→13:30 predicts 13:30→14:00: t = +7.0 / +5.9 / +6.5. Auction days t ≈ +8; non-auction days t ≈ 0. **First → last: t = -2.3 (SPY), -2.4 (IWM)**, the reverse of the published sign. 15:00-15:30 → close: t = +5.4 in 2021-22, -0.2 in 2023-26 | Gross. Auction-day rule +2.1 to +3.3 bp per event (hit rate 54-55%). Non-auction days -0.6 to -1.3 bp. First-half-hour rule -0.55 bp a day | Full post |

**Follow-ups to the earlier files (newer evidence):**
- Dead Signals Lab's replication (in the rules file) re-opened. It tests **only** the first-to-last specification and no conditioning variables.
- Vidovich, Zerjal (6 Nov 2026), "The End-of-Day Reversal After 2019: A Pre-Registered Test on S&P 500 Stocks Excluding Heavily Traded Names", [arXiv 2611.09286](https://arxiv.org/abs/2611.09286). Preprint, abstract page.
  - It is a follow-up to the end-of-day reversal (earlier file, entry 10a).
  - Results: 3.13 bp a day (t = 7.5) in 2016-2019, about zero in 2020-2022, 3.05 bp (t = 3.0) in 2023-2026, mostly from 2023.
  - Including the largest names, it falls from 3.40 to 0.74 bp.
  - The authors make "no claim net of costs".

**1b. Single large stocks (cross-section)**

- **Heston, Korajczyk, Sadka (2010), JF 65(4):1369-1407**, read in full on the [ar5iv mirror](https://ar5iv.labs.arxiv.org/html/1005.3535). The earlier file covers its periodicity result. New here, on lag 1 and costs:
  - Sample: 1,715 NYSE stocks, Jan 2001 - Dec 2005, 13 half-hours a day.
  - **Lag 1 (the previous half-hour) is the only significant reversal** once returns are measured bid-to-bid or at the midpoint. Reversal at longer lags is bid-ask bounce.
  - A "non-daily" strategy (lags 1-12) loses 3.74 bp per half-hour from 10:00 to 15:30. The daily-lag strategy earns 1.75 bp, and about 1-3 bp in medium and large stocks.
  - Paying the spread (buy at the ask, sell at the bid) makes **every size group and time of day negative**: about -14 bp for large stocks, -20 bp for medium and -24 to -25 bp for small, per four-trade round trip.
  - The authors: not a pure profit opportunity "without an exogenous reason to trade".
- **Baule, Schlie, Zhou (2025)** and **Kitron, Wengrowicz (2026)** are in the rules file. Reversal is strongest at 15 minutes in single stocks, and only 2.7% of 187 US names show out-of-sample 15-minute directional reversal.
- **Safari, Schmidhuber (2025)**, "Trends and Reversion in Financial Markets on Time Scales from Minutes to Decades", [arXiv 2501.16772](https://arxiv.org/abs/2501.16772). Preprint, abstract only.
  - Data: about 14 years of futures tick data plus longer daily and monthly series, across asset classes.
  - Markets are in a **reversion regime below "a few hours"** and trending from a few hours to a few years. In the trending regime, weak trends persist but often revert before becoming significant.
  - No costs and no intraday figures on the page.

**Mechanism claimed.** Infrequent rebalancers and late-informed traders trade in the morning's direction near the close (Gao). Dealers short gamma, and leveraged ETFs, hedge in the same direction (Baltussen, earlier file). Liquidity providers flatten before the overnight gap (Elaut). Noise-trader sentiment matters (Sun et al.; Yang). The Vortex study ties its auction-day cell to the 13:00 ET Treasury auction result feeding into equities. The lag-1 reversal in single stocks comes from temporary liquidity imbalances lasting under an hour (Heston et al.).

**Own sample vs after vs after publication.**
- Gao's sample is 1993-2013. In the years after it (2013-2019), the slope is about zero (Temperance). After publication (2018 onward), SPY is net negative at 2 bp (Dead Signals), flat in 2022-2026 (FirmTape) and reversed in 2021-2026 (Vortex).
- The international and Chinese papers have samples ending by 2018 at the latest. I found no post-publication re-test of any of them.
- The 15:00-15:30-into-close cell flips from t = +5.4 to -0.2 within the Vortex window. That is the most recent sign of instability.

**Verdict.**
- **US index ETFs, unconditional first-to-last: DEAD** after about 2013. Four independent post-2013 tests are flat or negative, though all four are PRACTITIONER.
- **General interval-to-interval at 30 to 60 minutes in US ETFs: no supporting evidence found** apart from one event-day cell from one practitioner. Call it **UNVERIFIED / untested independently**.
- **Large single stocks, previous half-hour reversal: ALIVE gross but DEAD net** when the spread is paid (Heston et al., full text).
- **International and futures first-to-last: WEAKENED.** It is significant in the authors' own samples, but none is re-tested after publication and costs are not shown on any opened page.

**State variables named by the literature.**
- Strengthen the effect: volatility of the day or of the first half-hour; volume; recessions and crises; news days (Gao), or no-news days (Yang, in conflict); low liquidity; negative dealer gamma.
- Change the timing: scheduled releases (EIA at 10:30; Treasury auctions at 13:00).
- Market structure: lunch breaks and T+0 ETF trading (China); fixed trading hours (MICEX).

**Data and frictions.** Every test in 1a needs only half-hour bars built from 1-minute bars. Event days need an external calendar. The gamma condition needs options data. The single-stock lag-1 reversal needs quotes to separate it from bounce.

### 2. Conditioning variables that can be computed from minute bars and daily data

| Variable | Papers (opened) | Sample | What it does at 15 to 120 minutes | Later tests | Status |
|---|---|---|---|---|---|
| **Overnight return** | Gao et al. (abstract; their first half-hour return includes the overnight move); Wen et al. (2021, 2023, abstracts); Rosa (2022, earlier file); Berkman, Koch, Tuttle, Zhang (2012), "Paying Attention: Overnight Returns and the Hidden Cost of Buying at the Open", JFQA 47(4):715-741, [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v47y2012i04p715-741_00.html) | USO 2006-2018; ES 1997-2020; stocks (period not on page) | Oil: the overnight part carries most of the first half-hour's information about the last half-hour. Stocks: high overnight returns reverse during the day, concentrated in high-attention, hard-to-value stocks (Berkman) | Rosa: overnight → last half-hour on ES **disappears out of sample**. Lou-Polk-Skouras (earlier files) work at quarterly horizons with smoothed signals | Index level: **DEAD out of sample** (Rosa). Stock-level overnight-intraday reversal: **CONTESTED** (earlier file, entry 4) |
| **Size of the opening move** | Gao et al. (snippet: predictability "minimal" when first half-hour volatility is low; UNVERIFIED); Rosa 2022 (higher thresholds raise return per trade, cut trade count); Chen (2013), Taiwan futures, [IDEAS](https://ideas.repec.org/a/eee/reveco/v25y2013icp272-281.html) | 1993-2013; 1997-2020; 2001-2006 | Larger opening moves go with stronger continuation | No independent out-of-sample test of an opening-size filter on US ETFs found | **CONTESTED / untested** out of sample |
| **Realized volatility so far today** | Gao et al.; Li, Sakkas, Urquhart (2022); Jin et al. (2020); Huddleston, Liu, Stentoft (2023): predictability higher on "high-volatility or illiquid days" and in crises; Lundström (2013, rev. 2017), "Day trading returns across volatility states", [IDEAS](https://ideas.repec.org/p/hhs/umnees/0861.html) | Various, mostly before 2018 | Every paper that splits by volatility finds stronger effects in high volatility. Lundström: the ORB daily return gap between the highest and lowest volatility states is about 150 bp a day for S&P 500 futures and 200 bp for crude (abstract; the size looks very large and the definition of the states is not on the page) | Rosa: the high-predictability regime in 2014-2020 appeared only from March to December 2020, a high-volatility period. Aleti et al.: ML gains concentrated in high-uncertainty periods | **ALIVE as a variable that tells you when an effect is larger**, consistently in-sample. Not tested independently as an out-of-sample filter |
| **VIX level** | Ferreira, Medeiros (2021), [arXiv 2112.15108](https://arxiv.org/abs/2112.15108): VIX is the strongest predictor of minute-level market returns, through an LSTM. Concretum, "Conditional profitability of intraday shorts" ([firm page](https://concretumgroup.com/conditional-profitability-of-intraday-shorts/)): no relation between the day's average VIX and short-trade PnL, p = 0.91. Concretum, "Can VIX improve intraday trend following?" ([firm page](https://concretumgroup.com/can-vix-improve-intraday-trend-following/)): paywalled. Nagel (2012, earlier file): daily reversal | 2005-2016 (snippet) for Ferreira-Medeiros; 2007-2024 for Concretum | Mixed: a predictor in one ML preprint with no costs, no help as a filter in one firm note | None independent | **CONTESTED.** Both intraday-VIX studies use intraday VIX, which the lab does not have |
| **VIX change** | No paper at 15 to 120 minutes found (UNVERIFIED as a negative). The FOMC item below notes VIX falling for about 45 minutes after announcements (snippet) | — | — | — | **No evidence found** |
| **Relative volume** | Gao et al.; Jin et al. (metals); Yang (2021): all stronger on high-volume days. Heston et al. (full text): volume shares the intraday pattern but does not explain returns | Mostly before 2018 | Higher volume goes with stronger momentum into the close | No independent out-of-sample test as a filter | **ALIVE in-sample, untested out of sample** |
| **Day of the week** | Sun et al. (secondary): the sentiment effect appears on most weekdays. "Beat the Market" tests day-of-week sensitivity (CXO, secondary; result not visible). The weekend effect is dead at daily level (calendar file) | — | Nothing documented at these horizons | — | **No evidence found** |
| **Macro-announcement days (FOMC, CPI, payrolls)** | Gao et al.: stronger on major news days (abstract). Yang (2021): stronger on days **without** economic news (China). Wen et al. (2023): the predictive interval moves to the post-release half-hour on EIA days. Wen et al. (2021): EIA information did not predict. Vortex (PRACTITIONER): Treasury-auction days drive the 13:00 cell. Kurov, Wolfe, Gilbert (FRL 2021, calendar file): pre-FOMC drift gone after 2015 | 1993-2013; 2012-2017; 2006-2018; 2021-2026 | Event days change which interval predicts. The sign of the change conflicts across markets | Pre-FOMC drift: WEAKENED (calendar file). Announcement premium at daily level: ALIVE (calendar file) | **CONTESTED** at intraday horizons |
| **Month-end** | No study of month-end at 15 to 120 minutes found (UNVERIFIED as a negative). Daily evidence is in the calendar file. Closing-auction share rose (Bogousslavsky-Muravyev, rules file), and Treasury volume at 4 p.m. on month-end rose to 20.4% in 2025 (calendar file) | — | — | — | **No evidence found** at these horizons |
| **Option-expiration days** | Ni, Pearson, Poteshman (2005), "Stock price clustering on option expiration dates", JFE 78(1):49-87, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v78y2005i1p49-87.html), no abstract on the page: optioned stocks close near strikes on expiry (from search summaries). Adams et al. (2026, earlier file): expiring 0DTE options dampen 10-minute volatility and intraday momentum. FirmTape (PRACTITIONER): momentum into the close only on short-gamma closes. Stoll-Whaley (expiration-hour volatility, reversal next morning): seen only in a snippet, UNVERIFIED | 1996-era equity options; 0DTE era 2022-2026 | Expiry tends to pin prices and dampen moves when dealers are long gamma | SPX options now expire every weekday, so "expiry day" is no longer a rare state for the index | **WEAKENED / changed.** The relevant variable is now dealer gamma, which needs options data |
| **Previous day's return** | Baltussen et al. (2021, earlier file): intraday momentum partly reverses over the next days. Heston et al.: the same half-hour on earlier days predicts positively for about 40 days. Schlie's dissertation (FernUni Hagen 2025) has a chapter "Interday Cross-Sectional Momentum", which I found only in search results and did not open (UNVERIFIED) | — | At index level, no direct test found of "yesterday's return → today's half-hours". At stock level, the same-half-hour periodicity is ALIVE (earlier file) | — | **No direct evidence** at index level |

**Mechanism claimed.** Volatility and volume proxy for how much uninformed flow arrives and how stretched liquidity providers are (Huddleston et al.; Li et al.; Nagel). Scheduled news concentrates informed trading and drains liquidity just before the release (Wen 2023). Expiry and dealer gamma decide whether hedging adds to or dampens the move (Baltussen; Adams; Ni et al.).

**Verdict.** Volatility (and its partners, volume and opening-move size) is the one situation variable with **consistent** support across papers, markets and decades. All of that support is the original authors' own in-sample splits. Announcement days are **CONTESTED** (the direction of the effect conflicts). Expiry is **changed** by daily 0DTE options. VIX is **CONTESTED**. Day of week, VIX change, month-end and the previous day's return have **no evidence at these horizons**.

**Data needs.**
- From minute bars alone: overnight return, opening-move size, realized volatility so far, relative volume (against the same minute on past days), weekday, month-end.
- Needs a dated external calendar: FOMC, CPI, payrolls, Treasury auctions, EIA. OPEX dates follow a rule (third Friday), with holiday exceptions.
- With the lab's daily VIX, only the previous close's VIX is known during the session.
- Dealer gamma needs options open interest.

### 3. Classifying the day early: "trend day" versus "range day"

| Item | Type | Sample | What is predicted | Result | Costs | Read |
|---|---|---|---|---|---|---|
| Chen (2013), "The predictability of opening returns for the returns of the trading day: Evidence from Taiwan futures market", IREF 25:272-281, [IDEAS](https://ideas.repec.org/a/eee/reveco/v25y2013icp272-281.html) | Peer-reviewed | 2001-2006 | TX index futures. The first two 5-minute bars predict the rest of the day | Predictive. The strategy is "profitable even after considering transaction costs"; robust across index futures | Cost level not on page | Abstract |
| Lundström (2013, rev. 2017), IDEAS above | Working paper (Umeå) | not on page | ORB returns by volatility state, S&P 500 and crude futures | Higher volatility states mean much higher ORB returns | not on page | Abstract |
| Holmberg, Lönnbark, Lundström (2013) | Peer-reviewed | — | Crude ORB | In the rules file. A search summary says the full-sample results are "not robust to time" and come mostly from the most recent, most volatile sub-period (snippet) | — | — |
| Mesfin (May 2026), "Sequential Structure in Intraday Futures Data: LSTM vs Gradient Boosting on MNQ", [arXiv 2605.17724](https://arxiv.org/abs/2605.17724) | Preprint | 944 days, 2021-2025; expanding walk-forward, three out-of-sample periods | Whether the close ends more than 10 points above the 10:30 price, from 5-minute bars up to 10:30 | Accuracy 50.0-50.9% (boosting) and 50.6% (LSTM), against a base rate of 51.8%. Permutation p = 0.135 and 0.515. Feature importance unstable | Not in abstract | Abstract |
| "Initial balance" / Market Profile day-type statistics, e.g. the TradingView scripts "[Initial Balance Statistical Mapping](https://www.tradingview.com/script/2iuvi66N-Initial-Balance-Statistical-Mapping/)" and "NQ IB Odds" | **PRACTITIONER** (indicator vendors) | NQ 1-minute, 2013-2025 (per search summary; pages not opened in full) | How often price breaks one side, both sides or neither side of the first-hour range | Methods not published. The vendors themselves warn the NQ numbers do not carry to other markets | — | Search summary only, **UNVERIFIED** |
| Safari, Schmidhuber (2025), see topic 1 | Preprint | Futures tick data, about 14 years | Trend vs reversion regime by time scale | Reversion below a few hours, trending above | None | Abstract |

- **Volatility versus direction.** What the first hour reliably carries is information about the *size* of later moves. Intraday volatility is persistent and U-shaped, and Huddleston et al., Li et al. and Gao et al. all condition on it.
  - I could not open a page confirming a specific paper on "morning realized volatility predicts afternoon realized volatility" for US index products. A Federal Reserve FEDS paper (2025-061) said in a search snippet to find an intraday volatility factor with a half-life of about an hour did not render. Its title and authors are UNVERIFIED.
- **Mechanism claimed.** Volatility expansion follows contraction (Lundström's "contraction-expansion principle"). Opening order flow reveals the day's imbalance (Chen; Zarattini, earlier file).
- **Own sample vs after.** Chen's sample ends in 2006, and I found no later test. The 2021-2025 ML test on MNQ found nothing in direction. The ORB re-tests in the rules file are net zero or negative after costs.
- **Verdict: CONTESTED for direction** (one positive peer-reviewed paper from 2001-2006 Taiwan against null recent tests). **No academic evidence found** that the first 30 to 60 minutes classify a US index day as trend or range, beyond the intraday momentum papers. Early-day *volatility* information is the better-documented part.
- **State variables:** first-hour range relative to recent ranges, overnight gap, volatility state, scheduled news.
- **Data:** 1-minute bars are sufficient. Any "trend day" label must be defined using only data available at decision time; the vendor statistics do not show they did this.

### 4. Machine learning on 5- to 60-minute bars for large stocks or index ETFs

| Item | Type | Data and sample | Horizon | Split in time | Result | Costs and net | Read |
|---|---|---|---|---|---|---|---|
| Huddleston, Liu, Stentoft (2023), "Intraday Market Predictability: A Machine Learning Approach", J. Financial Econometrics 21(2):485-527, [IDEAS](https://ideas.repec.org/a/oup/jfinec/v21y2023i2p485-527..html) | Peer-reviewed | Lagged returns of the market index's constituents; sample not on page | 5 minutes | not on page | Lasso, elastic net, random forest, gradient boosting and DNNs all show predictability. **Ensembles best.** More predictable mid-day, on high-volatility or illiquid days and in crises. **Fell after decimalization** | **Sharpe 0.98 after transaction costs.** Cost level not on page | Abstract |
| Liu, Stentoft (June 2023), "Intraday Stock Predictability Everywhere", SSRN; via [CXO Advisory](https://www.cxoadvisory.com/calendar-effects/robustness-and-exploitability-of-intraday-stock-return-prediction/) | Working paper | SPY, nine Select Sector SPDRs, S&P 500 stocks, transaction data, **Feb 2004 - Oct 2016** | 1, 5, 10, 15, 30 minutes | Rolling: train 10 months, validate 1, test 1. 142 test months | 17 ML methods. Net Sharpe "up to 2.21 for ETFs and 3.79 for long-short stock portfolios at short horizons". **"Many method-horizon combinations were negative"** | Trades only when the predicted return exceeds the bid-ask spread, and deducts the spread (secondary) | Secondary only. SSRN page not opened, **UNVERIFIED** beyond CXO |
| Ballarin, Capra, Dellaportas (2025, rev. Sept 2026), "Multi-Horizon Echo State Network Prediction of Intraday Stock Returns", [arXiv HTML](https://arxiv.org/html/2504.19623v2) | Preprint | AlgoSeek 1-minute SIP bars resampled to 10 minutes; 1,290 US stocks; **test year 2013 only**, tuned on Q4 2012 | 10, 30, 60 minutes, 2 hours, end of day | Rolling windows | **Out-of-sample R² negative at every horizon for every model** (30 minutes: -0.115 to -0.123). ESN slightly better than linear. 10-minute portfolio Sharpe ESN 1.53 vs equal-weight 1.42; random forest 0.17 | Gross vs net labeling inconsistent. Text: the passive equal-weight portfolio "can outperform the actively rebalanced forecast-based strategies net of transaction costs" | Most of full text (HTML; the last 18% not read) |
| Ferreira, Medeiros (2021), [arXiv 2112.15108](https://arxiv.org/abs/2112.15108) | Preprint | Minute-by-minute market returns and VIX; 2005-2016 (snippet) | 1 minute | Rolling window | VIX is the strongest predictor via LSTM. Random forest gives no gain | None | Abstract |
| Borovkova, Tsiamas (2019), "An ensemble of LSTM neural networks for high-frequency stock market classification", J. Forecasting 38(6):600-619, [IDEAS](https://ideas.repec.org/a/wly/jforec/v38y2019i6p600-619.html) | Peer-reviewed | Several US large caps, technical indicators; frequency and sample not on page | Intraday | Online, models weighted by recent performance | Beats lasso and ridge logistic and equal-weight ensembles on AUC | **No costs mentioned** | Abstract |
| Dixon, Klabjan, Bang (2016/2017), "Classification-based Financial Markets Prediction using Deep Neural Networks", [arXiv 1603.08604](https://arxiv.org/abs/1603.08604); Algorithmic Finance 6(3-4) per search | Preprint / journal | 43 commodity and FX futures mid-prices | 5 minutes | Walk-forward | Directional DNN plus a buy-hold-sell backtest | **No costs** in abstract; mid-prices | Abstract |
| Mesfin (2026), [arXiv 2605.17724](https://arxiv.org/abs/2605.17724) | Preprint | MNQ 5-minute, 2021-2025 | 10:30 → close | Expanding walk-forward | No significant edge | Not in abstract | Abstract |
| Chen (2026), "A Statistical-Finance Benchmark for Same-Day Directional Stock Prediction: Walk-Forward Evidence from SPY", [arXiv 2608.26106](https://arxiv.org/abs/2608.26106) | Preprint | Daily SPY 1993-2024; last 800 days reported | Same day, from the open price | Expanding walk-forward | Logistic 71.1%, XGBoost 58.5% accuracy for "close above the previous close". The target includes the overnight move already known at the open, so the high accuracy does not measure intraday predictability (my reading) | **No costs**. Author: "limited economic implications" | Abstract |
| Ghosh, Neufeld, Sahoo (2022) | Peer-reviewed | — | Open to close | — | In the rules file: 0.64% a day **before costs** | — | — |

- **Mechanism claimed.** Information spreads slowly from member stocks to the index. Slow-moving arbitrage capital leaves short-lived predictability that is larger in stress (Huddleston et al.; Aleti et al.).
- **Cost level at which profits vanish.**
  - None of the opened ML pages states it.
  - Liu and Stentoft avoid the question by trading only when the forecast exceeds the spread, which cuts the trade count. Huddleston et al.'s cost level is not on the page.
  - For context from non-ML rules (rules file): breakeven about 1 bp (VWAP), about 2.2 bp (a SPY intraday momentum variant), and negative at 2 bp (Gao-style). Kitron and Wengrowicz find a 1.3 bp gross edge against 5 bp costs.
- **How the data were split, and results after publication.**
  - Liu-Stentoft use a monthly rolling split, with the sample ending Oct 2016. Ballarin et al. test only one year (2013).
  - Mesfin uses expanding walk-forward with permutation tests. Huddleston et al.'s split is not on the page.
  - **No study reports results after its own publication date, and I found no independent replication of any net-positive ML result at these horizons** (UNVERIFIED as a negative).
- **Verdict: CONTESTED.**
  - One peer-reviewed paper (Sharpe 0.98 net) and one working paper report net profits. Both are from the same author group, both rely on cross-sectional constituent data, and both have samples ending by 2016.
  - The newer and independent tests find negative out-of-sample R² or no edge, though they use different horizons and markets.
- **State variables:** time of day (mid-day best in Huddleston et al.), volatility, illiquidity, crises, decimalization and tick size.
- **Data and frictions.**
  - The positive results use the **lagged returns of hundreds of index members**, not the ETF's own bars. The lab is collecting minute bars for ETFs and stocks, so that is possible in principle, but it needs synchronized minute bars for every member.
  - Honest costs need quotes.

### 5. Combining several weak intraday signals into one decision

| Item | Type | What is combined | Out of sample? | Result vs single signals | Costs | Read |
|---|---|---|---|---|---|---|
| Huddleston, Liu, Stentoft (2023) | Peer-reviewed | Several ML models over many constituent-return predictors | Yes ("across time") | **Ensemble models perform best across time** | Sharpe 0.98 after costs | Abstract |
| Aleti, Bollerslev, Siggaard (2025), Mgmt Sci 71(9):7731-7751, [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v71y2025i9p7731-7751.html) (earlier file 10d); [Duke listing](https://scholars.duke.edu/publication/1585816) | Peer-reviewed | Lagged high-frequency returns of a factor zoo, regularized by ML. The dataset has 272 high-frequency portfolios over 1996-2020 (snippet, from a related paper) | Yes | Sizeable out-of-sample Sharpe ratios and alphas on liquid ETFs, mostly in high-uncertainty periods, driven by a few tail-risk and liquidity factors | "After accounting for transaction costs"; level not on page | Abstract (PDF did not render) |
| Gao et al. (2018) | Peer-reviewed | First half-hour plus twelfth half-hour | Yes | Out-of-sample R² rises from 1.2-1.4% to 1.8-2.0% (snippet, UNVERIFIED) | — | Abstract |
| Zhang, Ma, Zhu (2019) | Peer-reviewed | First and seventh half-hours | Yes | Both predict (abstract) | not on page | Abstract |
| Borovkova, Tsiamas (2019) | Peer-reviewed | LSTM ensemble weighted by recent performance | Yes (online) | Beats an equal-weight ensemble and single linear models on AUC | None | Abstract |
| Pagani, Zarattini (2026) | **PRACTITIONER** | 5-minute reversal as an entry-timing overlay on an intraday trend rule | Not stated | Net CAGR +about 200 bp, Sharpe 0.87 → 0.99 (rules file). The reversal signal alone is unprofitable net | Not stated | Firm summary (rules file) |
| Mesfin (2026), [arXiv 2605.04004](https://arxiv.org/abs/2605.04004) | Preprint | 14 OHLCV signal families tested one by one (rules file) | Yes | 0 of 14 pass the friction floor. No combination test on the abstract page | 2-point floor | Abstract |
| Concretum VIX filter (PRACTITIONER, above) | Firm note | Intraday trend rule plus a VIX threshold on shorts | In sample | Adding the filter did not improve compounded returns | Not stated | Full note |

- **Mechanism claimed.** Each weak signal holds a small independent piece of information about the same short-lived imbalance, so averaging reduces noise (Huddleston; Aleti).
- **Verdict: ALIVE in the two peer-reviewed ML papers, but untested in the form the lab would use.**
  - In those two papers, combining many cross-sectional predictors beats single models out of sample after costs. Both samples end by 2016-2020, and neither is independently re-tested.
  - I found no study that combines a few price-only signals on one ETF (for example momentum, volatility and time of day) and shows the combination beating its best member net of costs at 15 to 120 minutes (UNVERIFIED as a negative).
  - Filters added on the same data have been neutral in the one note that reports it.
- **State variables:** high uncertainty (Aleti), crises and high volatility (Huddleston).
- **Data:** the positive combination results need cross-sectional minute data (constituents or factor portfolios), not a single ETF's bars.

---

## Conflicting findings

- **Sign of first-half-hour → last-half-hour on SPY after 2013.**
  - Flat in 2013-2019 (Temperance) and 2022-2026 (FirmTape).
  - Slight reversal in 2014-2026 (Dead Signals) and t = -2.3 in 2021-2026 (Vortex).
  - Positive and significant in 1993-2013 (Gao) and 2000-2012 (Temperance).
- **News days.** Stronger on major-news days (Gao, US) against stronger on no-news days (Yang, China). For oil, announcement information is useless (Wen 2021) against announcements moving the predictive interval (Wen 2023, same group).
- **VIX.** The strongest minute-level predictor (Ferreira-Medeiros, preprint, no costs) against no relation to trade PnL (Concretum, p = 0.91).
- **ML at minutes to hours.** Net Sharpe 0.98 to 2.21 (Huddleston et al.; Liu-Stentoft, samples to 2016) against negative out-of-sample R² at every horizon (Ballarin et al., 2013) and no edge (Mesfin, MNQ 2021-2025). The samples and targets differ, so this is not a head-to-head test.
- **Gao et al.'s own numbers differ across versions**: out-of-sample R² of 1.2%, 1.4% or 1.7%, and cost-adjusted returns quoted as "1.22% to 4.30% lower" or "7.96% → 6.52%". All are snippets.
- **The gamma condition.** Momentum into the close appears on short-gamma closes using one vendor's own tape-signed 0DTE book, but not with the public open-interest convention (FirmTape). The earlier file's Adams et al. (2026) find that dealer hedging needs predict *lower* momentum returns.

## Funds launched to capture these effects

I found no ETF or public fund launched to trade half-hour momentum, intraday ML signals or day-type classification (UNVERIFIED as a negative). The overnight-drift NightShares ETFs (calendar file) were the nearest intraday-timing products, and they closed in 2023. Concretum Group, FirmTape and Vortex Capital Group all have commercial interests in the results they publish.

## Sources I could not verify or read in full

- **PDFs that did not render.** They are saved for re-reading with a PDF tool under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`:
  - `webfetch-1795934739086-qfwu7g.pdf`: Li, Sakkas, Urquhart, FoFI 2020 version.
  - `webfetch-1795934748687-dcdg3u.pdf`: Baltussen et al., "Hedging demand and market intraday momentum".
  - `webfetch-1795934986157-o9i0ns.pdf`: Federal Reserve FEDS 2025-061; title and authors not confirmed.
  - `webfetch-1795935128024-auj4nm.pdf`: Aleti, Bollerslev, Siggaard, Management Science version.
- **Blocked pages:**
  - SSRN returned 403 for Sun-Najand-Shen and for SSRN 6809080 (Brown 2026, on one-minute ES memory; UNVERIFIED).
  - Wiley returned 403 for Rosa.
  - ScienceDirect returned 403 for Gao.
  - Alpha Architect returned 403.
  - Southampton eprints (Zeming Li's PhD thesis) returned 403.
  - The Reading repository was bot-blocked.
- **UNVERIFIED numbers:**
  - Gao et al.'s out-of-sample R² and cost figures (snippets; versions conflict).
  - Li et al.'s "12 of 16 markets" (snippet).
  - Yang's R² of 3.8% (snippet).
  - Wen et al. (2023)'s Sharpe of 19.54 and 9.28 (snippet), and that its data is USO (snippet).
  - The Liu-Stentoft figures (CXO secondary; SSRN not opened).
  - The Aleti et al. dataset description (snippet from a related paper).
  - The Stoll-Whaley expiration-hour result (snippet).
  - The initial-balance vendor statistics (search summary).
  - Schlie's interday momentum chapter (search result only).
  - The Ferreira-Medeiros 2005-2016 sample (snippet).
- **Not found (UNVERIFIED as negatives):**
  - A peer-reviewed post-2018 test of first-to-last momentum on US ETFs.
  - Any study of VIX change, day of week, month-end or the previous day's return at 15 to 120 minutes.
  - Any independent replication of a net-positive intraday ML result.
  - A combination-vs-best-single-signal test on one ETF net of costs.
