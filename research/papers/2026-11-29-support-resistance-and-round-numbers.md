# Literature map: support and resistance, prior highs and lows, trading-range breaks, round numbers and pivot points

_Compiled 2026-11-29 by the literature scout for the lab. This file builds on two earlier notes and does not repeat them: `2026-11-28-index-reversal-and-price-bands.md` (topic 2: Brock-Lakonishok-LeBaron 1992, Sullivan-Timmermann-White 1999, Bajgrowicz-Scaillet 2012, Hsu-Kuan 2005, Bollinger bands) and `2026-11-28-intraday-rules-that-trade-often.md` (entry 2e: Kavajecz 2004 abstract; entry 2a: opening-range breakout). Where I found something materially new about a rule the lab already tested, I say so. I did not open anything in `research/reports/` and did not look at any backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title: an IDEAS/EconPapers record, a Federal Reserve page, an arXiv page, a journal page, or a firm's own page.
- **No PDF rendered in this run.** WebFetch returned PDFs as compressed binary. So for most peer-reviewed papers I read **the abstract or index record only**. I read the full text of two preprints through arXiv's HTML mirror (Garzarelli et al.; Chung and Bellotti).
- "(snippet)" means a number came from a search-engine excerpt of a page I could not open. Treat it as UNVERIFIED.
- **PRACTITIONER** means not peer-reviewed: a blog, a vendor note or a firm's own backtest.
- Words used below: a **support** is a price below the current price where falls are said to stop; a **resistance** is a price above where rises are said to stop. A **take-profit order** closes a winning position at a set price. A **stop-loss order** closes a losing position once price passes a set level, and it becomes a market order when triggered. **Depth** is the quantity of resting limit orders at a price.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **"Support and resistance" mixes two separate claims, and the evidence for them is very different.**
   - Claim A, *where orders sit*: resting orders cluster at round numbers and at levels traders watch. This is well documented: in currency dealer order books (Osler 2003), in more than 100 million US stock trades (Bhattacharya, Holden, Jacobsen 2012) and in limit-order depth (Kavajecz and Odders-White 2004).
   - Claim B, *that returns are predictable at those levels after costs*: this is weak. Every opened test of a tradable rule on US index data either predates 2004 or fails after data-snooping corrections and costs.
2. **The mechanism has a sign that depends on which orders dominate.** Osler (2003) finds take-profit orders cluster *at* round numbers, which predicts reversals there. Stop-loss orders cluster *just beyond* round numbers, which predicts acceleration once the level breaks. Osler (2005) finds the acceleration is significant over hours but not over days, in currency data.
3. **The index "psychological barrier" evidence is old and disputed.** Donaldson and Kim (1993) found DJIA multiples of 100 acted as barriers, with larger moves after breaks. Cyree et al. (1999) found effects in conditional means in some of 8 indices and in variances in 7 of 8 (snippet). Later work using Benford's law argued the earlier tests rested on a wrong assumption about how digits are distributed (snippet). A practitioner count of S&P 500 closes from about 1995 to 2009 found no clustering below or above multiples of 100. **I found no peer-reviewed test of round-number barriers on US index levels or index ETFs with data after 2010** (UNVERIFIED as a negative).
4. **The cleanest modern evidence for "levels hold" is statistical, at seconds to hours, and not about trading.** In tick data for 9 London stocks in 2002, the chance that price bounces off a level rises with the number of earlier bounces. It is significant at 45-90 second scales but not at 180 seconds (Garzarelli et al. 2014). In minute data for 2018 (EURUSD, Lloyds, Brent), the same pattern holds, and the bounce probability **decays back to 0.5 within about 300 to 900 minutes** (Chung and Bellotti 2021). Neither paper tests a trading rule or costs.
5. **The classic "trading range break" is a breakout rule, and it failed out of sample.** Brock et al. (1992) buy when price exceeds its N-day high (earlier file). On fresh DJIA data for 1987-2011 the same rules showed no predictive power (Fang, Jacobsen, Qin 2014). Break-even one-way costs were 0.39% for the full sample and 0.22% since 1975 (Bessembinder and Chan 1998, snippet). Ready (2002) attributes the after-cost success of the moving-average rules to data snooping.
6. **The one intraday test on SPY found nothing.** On 5-minute SPDR (SPY) data for 2002-2003, none of 7,846 rules, including support-and-resistance and channel-breakout families, was profitable after data-snooping corrections, before costs (Marshall, Cahan, Cahan 2008). The sample is short and old.
7. **Pivot points have no academic test that I could find** (UNVERIFIED as a negative). Searches returned only general technical-analysis reviews.
8. **ETF prices are not index levels.** The round-number papers measure round numbers in the *index* (DJIA 100s) or in a *stock's own price* (whole dollars). SPY trades near one-tenth of the S&P 500 and DIA near one-hundredth of the DJIA, but those ratios are not exact and drift with dividends and fees. QQQ's ratio to the Nasdaq-100 is not a round number at all. So a round number in an ETF's price and a round number in its index are different events. Index levels are not in the lab's data and would need a download.
9. **A look-ahead trap is built into most level definitions.** A "local high" found with a window centred on the bar (for example a Bry-Boschan turning point) needs bars *after* it to be confirmed. A practitioner test across 22 ETFs reports an average breakout Sharpe of 1.61 across 158,391 configurations. That is much higher than any peer-reviewed result here. One possible reason, which is my reading and not checked, is that levels were confirmed with future bars. Levels must be defined from data available at the decision time.
10. **Data needs.**
    - From the lab's daily bars: prior-day, prior-week and prior-month highs and lows; N-day highs and lows; round numbers in each ETF's own price.
    - From the lab's minute bars: intraday touches of those levels, time since the level formed, number of earlier touches, and the move after a break.
    - Needs a download: index levels (S&P 500, DJIA, Nasdaq-100) to test round numbers in the index; limit-order depth at each price to test the Kavajecz mechanism; stop-loss and take-profit order data, which are not public for US equities (Osler's data were one bank's private book).

---

## Exact definitions found in the sources

| Object | Definition in the source | Source and how I read it |
|---|---|---|
| Round number (index) | Multiples of 100 in the DJIA (for example 2800, 2900, 3000) | Donaldson and Kim 1993, abstract |
| Round number (stocks) | Whole dollars, then half dollars, then smaller fractions. The imbalance is measured **one cent below and one cent above** each round number | Bhattacharya, Holden, Jacobsen 2012, abstract |
| Round number (currencies) | Take-profit orders cluster at rates ending in 00, and less at 50. Stop-loss orders cluster just beyond those numbers (buy stops just above, sell stops just below) | Osler 2003 abstract; the 00/50 detail and the above/below detail come from search excerpts of Osler's related papers (snippet) |
| Round number (gold) | Prices ending in 0 and in 00 | Aggarwal and Lucey 2007 (abstract); the 0/00 detail is from Lucey and O'Connor 2016 (snippet) |
| Round number (S&P 500, practitioner) | Multiples of 100 and 50; closes counted within 25 points below versus 25 points above each multiple of 100 from 600 to 1500 | CXO Advisory 2009, opened |
| Support/resistance stripe (tick data) | A local minimum (support) or maximum (resistance) found after sampling every τ ticks. The stripe width δ(τ) is the average absolute price change at scale τ. A **bounce** is price entering the stripe and leaving on the same side; a **cross** is leaving on the other side | Garzarelli et al. 2014, full text (arXiv version) |
| Support/resistance level (minute data) | Over a rolling window of i minutes (60 and 240 in the main tests), support = window minimum ± γ and resistance = window maximum ± γ, where γ is the average absolute price change of the series. Discovery pauses while price is inside a level. Bounce probability = exits on the original side / all exits, estimated as (n+1)/(N+2) | Chung and Bellotti 2021, full text (arXiv HTML) |
| Trading range break | Buy when price rises above its high of the last 50, 150 or 200 days | Brock et al. 1992 via the AAII summary in the 11-28 file |
| Prior-day, prior-week, prior-month high and low | No academic definition opened. The obvious construction is the regular-session high and low of the previous session, previous calendar week or previous calendar month | No source; definition is mine |
| Floor-trader pivot points | The common practitioner formula is P = (H + L + C)/3 of the previous session, R1 = 2P − L, S1 = 2P − H, R2 = P + (H − L), S2 = P − (H − L). **I did not open a source for this formula**; check it before use | No opened source |

---

## Per-topic entries

### 1. Where orders sit: clustering at round numbers and at published levels (mechanism)

- **Osler (2000), "Support for Resistance: Technical Analysis and Intraday Exchange Rates"**, FRBNY *Economic Policy Review* 6(2):53-68. Federal Reserve publication, edited but not refereed like a journal. Opened the [FedInPrint record](https://www.fedinprint.org/item/fednep/19790) and the [NY Fed abstract page](https://www.newyorkfed.org/research/epr/00v06n2/0007osle). The [PDF](https://www.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.html) did not render. Abstract only.
  - **Question:** do support and resistance levels that six FX firms sent to customers predict intraday trend interruptions?
  - **Data:** the abstract names six firms. One-minute indicative quotes during New York hours, compared with 10,000 sets of arbitrary levels (snippet). Currency pairs and dates are not on the opened pages.
  - **Result:** "strong evidence" that the levels help predict intraday trend interruptions; predictive power varies across currencies and firms (abstract). Search excerpts add that the power lasted at least five business days, that each firm's levels were stable day to day, and that firms did not agree much with one another (snippet).
  - **Returns and costs:** a hit-rate study, not a trading study. No costs.
- **Osler (2003), "Currency Orders and Exchange Rate Dynamics: An Explanation for the Predictive Success of Technical Analysis"**, *Journal of Finance* 58(5):1791-1819, doi 10.1111/1540-6261.00588. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:bla:jfinan:v:58:y:2003:i:5:p:1791-1819). Abstract only.
  - **Data:** the first data on individual stop-loss and take-profit orders. Per search excerpts, about 9,700 orders at one large dealing bank, 1 Sep 1999 to 11 Apr 2000, in dollar-yen, dollar-sterling and euro-dollar (snippet).
  - **Result:** take-profit orders cluster strongly at round numbers, which could explain why trends reverse at support and resistance. Stop-loss orders cluster just beyond round numbers, which could explain why trends speed up after a level is crossed.
  - **Limits:** one bank, eight months, currencies. Not a return test.
- **Osler (2005), "Stop-loss orders and price cascades in currency markets"**, *Journal of International Money and Finance* 24(2):219-241 (per the NY Fed page). Peer-reviewed. Opened the [NY Fed Staff Report 150 page](https://www.newyorkfed.org/research/staff_reports/sr150.html) (July 2002 version). Abstract only.
  - **Result:** trends are unusually fast when rates reach levels where stop-loss orders cluster. Rates react more strongly and for longer to stop-loss orders than to take-profit orders. **These effects are significant over hours but not over days.** Stop-loss cascades may help explain fat tails.
- **Kavajecz and Odders-White (2004), "Technical Analysis and Liquidity Provision"**, *Review of Financial Studies* 17(4):1043-1071, doi 10.1093/rfs/hhg057. Peer-reviewed. Abstract only (IDEAS record, opened in the 11-28 file; the EconBiz and Scilit records that list Odders-White as co-author were blocked this run, so the co-author is confirmed by search results only).
  - **Result:** support and resistance levels coincide with peaks in limit-order depth, and moving-average signals reveal where depth sits relative to the quote. The rules "locate depth already in place". A later Taiwan study found the same (snippet).
  - **Reading:** this is evidence about liquidity, not returns. Testing it needs order-book depth.
- **Bhattacharya, Holden, Jacobsen (2012), "Penny Wise, Dollar Foolish: Buy-Sell Imbalances On and Around Round Numbers"**, *Management Science* 58(2):413-431, doi 10.1287/mnsc.1110.1364. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/inm/ormnsc/v58y2012i2p413-431.html). Abstract only.
  - **Data:** a random sample of more than 100 million US stock transactions. The sample period is not on the page.
  - **Result:** liquidity demanders (traders who cross the spread) buy too much one cent *below* round numbers and sell too much one cent *above*. The imbalance is largest at whole dollars, then half dollars, and so on. 24-hour returns vary by price point, and the imbalances are a major cause. The authors put the losses to those traders near $1 billion a year.
  - **Mechanism:** three explanations are tested: a left-digit effect, a threshold trigger effect (both predict extra trading *after* a crossing), and limit orders clustering at round numbers with others undercutting them by one cent.
  - **Relevance:** this is single stocks, in cents. Whether it carries to ETF prices of $50 to $700 is untested in the opened sources.
- **Webb and Mitchell (2001), "Clustering and psychological barriers: the importance of numbers"**, *Journal of Futures Markets* 21(5):395-428. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/wly/jfutmk/v21y2001i5p395-428.html), which lists Robert I. Webb and Jason Mitchell; other catalogues list Mitchell alone (the lab's brief cites "Mitchell 2001"). Abstract only.
  - A review of cultural, economic and behavioural reasons for clustering. It finds clustering comes from a preference for certain numbers and a tendency to round, and finds no support for the idea that numbers themselves create barriers.
- **Verdict: ALIVE as a fact about order placement** (Osler; Bhattacharya et al.; Kavajecz and Odders-White). It is a liquidity fact, and none of these papers shows a net-of-cost trading return on US index products.

### 2. Psychological barriers in index and commodity levels (return tests)

- **Donaldson and Kim (1993), "Price Barriers in the Dow Jones Industrial Average"**, *JFQA* 28(3):313-330. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:cup:jfinqa:v:28:y:1993:i:03:p:313-330_00). Abstract only.
  - **Result:** DJIA rises and falls are restrained at multiples of 100, and once a multiple is broken the index moves further than otherwise expected. A Monte Carlo study and comparison indices support this. The authors say this does not imply inefficiency.
  - A search excerpt says the broader Wilshire 5000 showed no barriers (snippet), which suggests the effect follows the *watched* number, not the economy.
  - **Challenge:** a Monash University thesis (Lalor, not peer-reviewed, not opened) reports that the barrier tests suffer from problems such as autocorrelation and finds no evidence for daily DJIA barriers (snippet).
- **Cyree, Domian, Louton, Yobaccio (1999), "Evidence of psychological barriers in the conditional moments of major world stock indices"**, *Review of Financial Economics* 8(1):73-91. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/revfin/v8y1999i1p73-91.html), which has no abstract. Per the EconPapers abstract in a search excerpt: the Dow, the S&P 500 and six foreign indices; mean returns were significantly higher after an *upward* crossing in 5 of 8 indices and after a *downward* crossing in only 2 of 8; variance effects appeared in 7 of 8 (snippet).
- **Koedijk and Stork (1994)** (barriers in the S&P, FTSE and FAZ, few in Brussels and Nikkei) and **De Ceuster, Dhaene, Schatteman (1998)** (the uniform-digit assumption is wrong; with Benford's law most barrier evidence disappears): seen only in search excerpts. **UNVERIFIED.**
- **Aggarwal and Lucey (2007), "Psychological barriers in gold prices?"**, *Review of Financial Economics* 16(2):217-230. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/revfin/v16y2007i2p217-230.html). Abstract only. Daily and intraday gold series. Round-number prices act as barriers, with important effects on the conditional mean and variance. Sample period not on the page.
  - Lucey and O'Connor (2016): barriers at numbers ending in 0 and 00 for gold, none for silver (snippet; venue UNVERIFIED).
  - **Relevance:** GLD is about one-tenth of an ounce of gold less fees, so GLD's price and the gold price have different round numbers.
- **Newer, non-US evidence:** Lobão and Couto (2019, *Asian Academy of Management Journal of Accounting and Finance*): only weak signs of barriers in Singapore and China among six Asian indices (snippet, UNVERIFIED).
- **PRACTITIONER:** CXO Advisory (LeCompte), "Clustering of market closes near round numbers", 19 Oct 2009, [page](https://www.cxoadvisory.com/animal-spirits/clustering-of-market-closes-near-round-numbers), opened. S&P 500 daily closes above 495 (about 1995 to 2009). "No consistent tendency for closing levels to cluster either below or above 100s." The combined ratio of closes 25 points below to 25 points above was 1.0. Closes only; no intraday test.
- **Post-publication:** I found no peer-reviewed test on US index levels or index ETFs after 2010 (UNVERIFIED as a negative). No fund was launched to trade it.
- **Verdict: CONTESTED.** Positive in two 1990s papers with old samples. Disputed on method (Benford, autocorrelation). A practitioner null on S&P 500 closes. Nothing recent.

### 3. Bounce statistics at levels the price itself made (intraday)

- **Garzarelli, Cristelli, Pompa, Zaccaria, Pietronero (2014), "Memory effects in stock price dynamics: evidences of technical trading"**, *Scientific Reports* 4:4487 (per search; doi 10.1038/srep04487). Peer-reviewed. I read the **full text of the arXiv version** ([ar5iv 1110.5197](https://ar5iv.arxiv.org/html/1110.5197)), whose author list omits Pompa.
  - **Data:** tick prices of 9 LSE stocks (AZN, BP, GSK, HBOS, RBS, RIO, SHEL, ULVR, VOD), 251 days of 2002, time in seconds.
  - **Result:** the probability of a bounce given b earlier bounces is "well above 0.5" and rises with b; shuffled series stay near 0.5. Chi-square p-values are below 0.0001 at 45, 60 and 90 seconds, but 0.077 (resistance) and 0.318 (support) at 180 seconds.
  - Hurst exponents of 0.419 to 0.483 (mild anticorrelation) do not reproduce the effect in simulation, so the authors attribute it to traders' beliefs.
  - **Costs:** not tested. The authors say these "minor arbitrage opportunities are usually no more profitable" once costs and delays are included.
- **Chung and Bellotti (2021), "Evidence and Behaviour of Support and Resistance Levels in Financial Time Series"**, [arXiv 2101.07410](https://arxiv.org/abs/2101.07410v1). Preprint, not peer-reviewed. I read the **full text** (ar5iv HTML).
  - **Data:** minute prices for 2018: EURUSD (372,607 rows), Lloyds (127,606) and Brent (307,678).
  - **Result:** bounce probability rises with earlier bounces in the real series but not in shuffled ones (permutation statistic mostly above 0.95). For Lloyds the evidence holds only up to 5 earlier bounces.
  - **Decay:** for EURUSD a level with one earlier bounce falls to a 0.5 bounce probability at about 350 minutes, and one with four earlier bounces at about 900 minutes. Brent falls to 0.5 by about 300 minutes. Lloyds mostly does not decay to 0.5.
  - Simple AR(1) processes do not reproduce the pattern.
  - **No trading test, no costs.** One year, three assets, and small samples at high bounce counts.
- **PRACTITIONER:** EdgeTools on TradingView, "An Empirical Investigation of Price Level Trading Across Asset Classes", 31 Dec 2025, [page](https://www.tradingview.com/chart/NQ1!/E9llteXp-Support-and-Resistance-in-Financial-Markets/), opened. The account sells paid indicators.
  - **Data:** daily closes, Jan 2010 to Dec 2024, 22 instruments including **SPY, QQQ, IWM, DIA, EFA, EEM, GLD, TLT, IEF, LQD and HYG** (11 of the lab's 21 funds). 10 bp per trade.
  - **Levels:** local minima and maxima (Bry-Boschan style window), grouped by Mean Shift clustering with a tolerance as a percent of price. A support bounce counts if price h periods later is above the touch price plus the tolerance.
  - **Results:** mean support bounce rate 28.4% (s.d. 20.5%), resistance 23.3%, against an assumed 50% null (t above 55 in absolute value). Bounce-strategy Sharpe averaged −0.264 (US equities +0.453, fixed income −0.546). Breakout-strategy Sharpe averaged 1.610, positive in 81.3% of configurations.
  - **Caveats (my reading):** the bounce event is asymmetric (it needs a move beyond the tolerance within h bars), so 50% is not the right null. Turning points found with a centred window need future bars, which could inflate the breakout result. No independent check.
- **Verdict: ALIVE as a short-lived statistical regularity** at seconds-to-hours scales in stocks, FX and oil (two studies, 2002 and 2018 data). **No evidence that it is tradable after costs**, and none on US index ETFs from a peer-reviewed or preprint source.

### 4. Trading-range breaks, channel breakouts and N-day highs and lows as trading rules

- The canonical papers (Brock et al. 1992; Sullivan et al. 1999; Bajgrowicz and Scaillet 2012) are in the 11-28 band file. New here:
- **Bessembinder and Chan (1998), "Market Efficiency and the Returns to Technical Analysis"**, *Financial Management* 27(2). Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/fma/fmanag/bessembinder98.html) (abstract summary). The rules have statistically significant forecasting power, but returns are too small to cover trading costs. **Break-even one-way costs: 0.39% for the full sample, 0.22% since 1975** (snippet from the abstract). A 2002 Wollongong working paper with 412 rules reports negative break-even costs (−0.06%) in the 1990s (snippet).
- **Ready (2002), "Profits from Technical Trading Rules"**, *Financial Management* 31(3). Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/fma/fmanag/ready02.html). The after-cost success of the Brock et al. moving-average rules on the DJIA is likely a product of data snooping; consistent-looking patterns need not persist.
- **Fang, Jacobsen, Qin (2014), "Predictability of the simple technical trading rules: An out-of-sample test"**, *Review of Financial Economics* 23(1):30-45, doi 10.1016/j.rfe.2013.05.004. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/revfin/v23y2014i1p30-45.html). On fresh data for 1987-2011, and separately for 1885-1896, the rules Brock et al. found best show **no evidence of predicting stock markets**. The authors attribute the failure to bias in the original sample, not to markets becoming more efficient. **This is the cleanest post-publication test of the trading-range break.**
- **Marshall, Cahan, Cahan (2008), "Does intraday technical analysis in the U.S. equity market have value?"**, *Journal of Empirical Finance* 15(2):199-210. Peer-reviewed. Abstract via search excerpt; I opened the [CXO summary](https://www.cxoadvisory.com/?p=1253) of the Feb 2006 version (secondary).
  - **Data:** 5-minute SPY bars, 1 Jan 2002 to 31 Dec 2003. Five families: filter, moving average, **support and resistance**, **channel breakout** and on-balance volume. 7,846 rules.
  - **Result:** before data-snooping adjustment, 42 rules were significant at 1% and 163 at 5%. Channel breakout was the most profitable family. Each family's best rule was highly significant in 2002 but not in 2003. **After data-snooping adjustment, none was profitable**, in the full period or either half. Costs were not included.
- **Lo, Mamaysky, Wang (2000), "Foundations of Technical Analysis"**, *Journal of Finance* 55(4):1705-1765. Peer-reviewed. Opened the [author page abstract](https://web.mit.edu/~alo/www/Papers/techanal.html). Kernel-regression pattern detection on US stocks, 1962-1996. Several patterns "do provide incremental information and may have some practical value". The patterns include rectangle (trading-range) tops and bottoms and double tops and bottoms (CFA digest, snippet). Single stocks; it compares return distributions, not trading profits.
- **Verdict: DEAD** for the daily trading-range break and channel rules on US indices: they failed on fresh data after publication, their break-even costs are small, and the only intraday SPY test finds nothing after data-snooping corrections. **New relative to the lab's earlier notes:** Fang et al. (2014) supplies the true out-of-sample failure of the Brock et al. range rule, and Bessembinder and Chan supply the break-even cost.

### 5. Prior-day, prior-week and prior-month highs and lows; pivot points

- I found **no peer-reviewed or preprint return test** of rules built on yesterday's high and low, the prior week's or month's range, or floor-trader pivot points, for US ETFs or index futures (UNVERIFIED as a negative). The 11-28 rules file reached the same conclusion for prior-day levels.
- Price clustering exists in S&P 500 index futures, both floor-traded and E-mini (Chung and Chiang 2006, *Journal of Futures Markets*; snippet only, **UNVERIFIED**). That is clustering of trade prices, not a return effect.
- Vendor "initial balance" and pivot statistics exist but publish no method (see the 11-28 half-hour file, topic 3).
- **Verdict: no evidence found.** These levels can be computed from the lab's daily and minute bars, but there is no published effect to replicate.

---

## Verdicts in one place

| Effect | Verdict | One line of reasoning |
|---|---|---|
| Orders cluster at round numbers and watched levels | **ALIVE** (as a liquidity fact) | Three independent data sets (FX order book, US stock trades, limit-order depth) agree; none is a return test |
| Take-profit reversal at round numbers / stop-loss acceleration past them | **CONTESTED** for US ETFs | Shown in one bank's FX data for 1999-2000, significant over hours not days; untested on US index products |
| Round-number barriers in index levels | **CONTESTED** | Positive in 1990s DJIA and world-index papers; disputed on method; practitioner null for S&P 500 closes; nothing after 2010 |
| Bounces at self-made levels (intraday) | **ALIVE** statistically, **no tradability evidence** | Two studies (2002 LSE ticks, 2018 minute data) agree; effect fades within hours; no costs |
| Trading-range break / channel breakout / N-day high on US indices | **DEAD** | Failed on fresh 1987-2011 data; break-even cost 0.22% one-way since 1975; nothing survives on 5-minute SPY |
| Prior-day/week/month levels, pivot points | **No evidence found** | No return test located |

## State variables named by the literature

- **Roundness:** whole dollars > half dollars > smaller fractions (Bhattacharya et al.); 00 > 50 in FX (Osler, snippet); 0 and 00 in gold.
- **Visibility of the number:** the watched DJIA showed barriers, the Wilshire 5000 did not (snippet).
- **Number of earlier touches:** more earlier bounces mean a higher bounce probability (Garzarelli; Chung-Bellotti).
- **Time since the level formed:** the bounce edge decays to a coin flip within about 5 to 15 hours of minute data (Chung-Bellotti).
- **Time scale:** significant at 45-90 seconds, not at 180 seconds (Garzarelli); stop-loss cascades matter over hours, not days (Osler 2005).
- **Which order type dominates:** take-profit orders give reversal at the level; stop-loss orders give acceleration after it breaks (Osler 2003).
- **Direction of the crossing:** upward crossings show mean effects in more indices than downward ones (Cyree et al., snippet).
- **Era and data snooping:** profits concentrated before the mid-1980s and failed on fresh data (Fang et al.; Ready; the 11-28 file).

## Conflicting findings

- Donaldson and Kim (barriers exist in the DJIA) against the Lalor thesis and the Benford-law critique (they do not), and against CXO's null on S&P 500 closes.
- Osler (published levels predict trend interruptions) against the practitioner EdgeTools result (bounce rates of 23-28%, below their 50% null, on daily ETF data). The two use different definitions, data and horizons.
- EdgeTools reports breakouts working on daily ETF data for 2010-2024 (Sharpe 1.61 on average), while Fang et al. (DJIA 1987-2011) and Marshall et al. (5-minute SPY) find no breakout or channel predictability. The practitioner result is unreplicated and may contain look-ahead.

## Funds launched to capture these effects

None found (UNVERIFIED as a negative).

## Could not verify (open these before relying on them)

- Osler (2000) full text: currency pairs, dates, bounce definition, the 10,000 random-level comparison and the five-day persistence (snippets only).
- Osler (2003) sample details (9,700 orders, Sep 1999 to Apr 2000) and the 00/50 clustering detail (snippets).
- Kavajecz and Odders-White (2004): data and sample; the co-author is confirmed only by search results this run.
- Bhattacharya et al. (2012): sample period.
- Cyree et al. (1999) results; Koedijk and Stork (1994); De Ceuster et al. (1998); Lucey and O'Connor (2016); Lobão and Couto (2019); Chung and Chiang (2006); the Lalor thesis.
- Bessembinder and Chan's 0.39% and 0.22% figures and the Wollongong −0.06% (snippets).
- Marshall et al. (2008): the abstract was read through a search excerpt and a CXO summary only.
- The floor-trader pivot formula (no source opened).
- Unrendered PDFs saved for a later run with a PDF reader, under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`:
  - `webfetch-1795969907312-qintv3.pdf` (Osler 2000, NY Fed EPR)
  - `webfetch-1795969941564-52efto.pdf` (TCD IIIS discussion paper 459, title not confirmed; probably a psychological-barriers paper)
