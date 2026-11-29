# Literature map: intraday rules that trade several times a day (liquid US ETFs, index futures, large stocks)

_Compiled 2026-11-28 by a research agent for the lab. This file builds on `2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 1-4, 9, 10: market intraday momentum, gamma, stocks-in-play ORB, periodicity, overnight/intraday reversal, end-of-day reversal) and on topic 5 (VWAP) of `2026-11-28-conditional-and-relative-value-reversal.md`. Those are not repeated here. Where I found newer evidence on an item already covered, I add it as a short follow-up and say so. I did not open anything in `research/reports/` and did not look at any backtest result of the lab._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title: an IDEAS/EconPapers/NBER/arXiv record, a journal or repository page, or an author or firm page. **No PDF rendered in this session.** WebFetch returned PDFs as compressed binary, and the local PDF reader failed because `pdftoppm` is not installed. So for nearly every peer-reviewed paper I read **the abstract or index record only**. Where an arXiv HTML version existed (Briola et al., Prata et al.) I read most of the full text.
- Numbers marked "(secondary)" come from a summary site such as CXO Advisory, which I opened, not from the paper. Numbers marked "(snippet)" come from a search-engine excerpt of a page I could not open. Treat both as UNVERIFIED until checked against the paper.
- **PRACTITIONER** means not peer-reviewed: the author's own backtest, a firm note, a blog, a forum post or a GitHub repository.
- "Trades a day" is my own arithmetic from reported trade counts when the source does not say it. I mark it "(my arithmetic)".
- Many 2026 items are preprints or blogs. They are the newest evidence but also the weakest-checked.

## What this means for testing rules that trade several times a day

These are facts about the evidence, costs and data. They are not recommendations.

1. **At 1 to 60 minutes, price-only predictability in index products is small, and its sign depends on the horizon.**
   - Order imbalance (signed trades) predicted large-stock returns for up to 30 minutes in 1996 but only up to 5 minutes by 2002, and past returns alone barely predicted anything at 5 minutes (Chordia, Roll, Subrahmanyam 2005, via a CFA digest).
   - In single US stocks, average autocorrelation is negative and strongest at 15 minutes. Below one minute it turns positive (continuation) (Baule, Schlie, Zhou 2025, abstract).
   - A 2024 test that is robust to intraday seasonality finds intraday returns "rarely autocorrelated". It also finds that the standard tests flag spurious autocorrelation (Li, Giraitis, Sucarrat, abstract).
2. **Where a gross edge exists at these horizons, it is about 0.1 to 2 bp per trade, which is the same size as costs.** The cost assumption therefore decides the sign of the result.
   - Two independent 2026 replications of intraday momentum found the edge on SPY gone at about 2 bp per trade. One is of Gao et al. (2018) on SPY, QQQ, IWM and DIA; the other is of a SPY intraday momentum variant.
   - One VWAP-rule reproduction reports break-even below about 1 bp round trip.
   - A 5-minute SPY mean-reversion signal with a gross Sharpe above 2 was unprofitable after costs in its own authors' test (Pagani and Zarattini 2026, PRACTITIONER).
3. **The best-known day-trading papers assume costs at or near zero, and their own authors' later work is weaker.**
   - The QQQ opening-range paper assumed zero slippage (secondary).
   - The VWAP paper's code assumed $0.0005 a share commission and no spread or slippage, per an independent reproduction.
   - The SPY intraday momentum paper assumed $0.0035 a share commission plus $0.001 slippage, which is about 0.1 bp per side at a $400 SPY price (my arithmetic).
   - Concretum's own later note finds the plain 5-minute opening-range breakout on SPY, 2008 to 2025, earns a net CAGR of 1.0% with Sharpe 0.14.
4. **Independent re-tests of the opening-range breakout disagree, and the disagreement tracks the cost assumption.**
   - Net is about zero on five index CFDs when spread and slippage are charged (Krueger 2026).
   - None of 14 OHLCV signal families on 5-minute MNQ survived a 2-point friction floor (Mesfin 2026).
   - The out-of-sample result stays positive on MNQ for 2023 to 2026 when only commission is charged and no slippage is mentioned (Arrabito 2026).
   - All three are PRACTITIONER.
5. **Relative-value trading between near-identical index products is not open to a trader who is not co-located.**
   - E-mini futures lead SPY in price discovery (Hasbrouck 2003).
   - The ES-SPY arbitrage window lasted a median of 97 ms in 2005 and 7 ms in 2011 (Budish, Cramton, Shim 2015, via a Richmond Fed summary).
   - SPY-IVV gaps of at least 0.2% came about 20 times a year in 2001 to 2010 and were sparse by the end (Marshall et al. 2013; secondary).
6. **Pairs trading on single stocks at intraday frequency is very sensitive to costs and delay.** On hourly FTSE 100 pairs in 2007, a 0.15% one-way cost cut net profit to under half of gross. A one-hour execution delay made it negative (Bowen, Hutchinson, O'Sullivan 2010; secondary). The one minute-data paper with a very large after-cost Sharpe (5.30) has no independent replication that I found.
7. **Order-book machine learning predicts direction well only a few price changes ahead, and the papers that check trading say this does not become profit for someone who pays the spread.**
   - The effective horizon is about two average price changes (Kolm, Turiel, Westray 2023).
   - High accuracy "does not necessarily correspond to actionable trading signals", and usefulness depends on low-latency hardware (Briola et al. 2025).
   - Models lose accuracy sharply on new data, and the only profit simulation found assumed zero costs (Prata et al. 2024).
8. **Data needs split sharply by family.**
   - Intraday momentum, opening range, gap, VWAP and time-of-day rules can be built and tested on 1-minute OHLCV bars with volume.
   - Their weakest point is the fill: minute bars do not show the bid and ask at the moment of a stop or a bar-close entry.
   - Order-imbalance signals, spread-aware execution, ETF-vs-ETF arbitrage and all order-book ML need quotes, trades or the full book.
   - Gamma-conditioned rules need options data. Closing-auction rules need imbalance feeds.
9. **Quoted spreads on SPY are tiny compared with the costs used in most backtests.** The issuer reports a spread cost of 0.07 bp against the midpoint as of June 2026, for a $25M VWAP order. That is issuer marketing and an institutional order type. A marketable retail order also pays slippage, latency and stop-fill effects, which is why replications charge 1 to 2 bp.
10. **The US pattern-day-trader rule no longer applies in its old form.** FINRA Regulatory Notice 26-10 replaced the day-trade count and the $25,000 minimum with intraday margin standards, effective 4 June 2026. Brokers may phase in until 20 October 2027. This answers the open caveat in the 2026-11-21 file. The lab is paper-only, so this matters only for any future live comparison.

---

## Per-topic entries

### 1. Short-horizon predictability inside the day (1 minute to 1 hour) in index ETFs and index futures

- **Canonical papers (opened):**
  - Chordia, Roll, Subrahmanyam (2005), "Evidence on the speed of convergence to market efficiency", JFE 76(2):271-292, doi 10.1016/j.jfineco.2004.06.004. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v76y2005i2p271-292.html) shows no abstract. I read the [CFA Institute digest](https://rpc.cfainstitute.org/en/research/cfa-digest/2005/11/evidence-on-the-speed-of-convergence-to-market-efficiency-digest-summary), not the paper.
  - Hasbrouck (2003), "Intraday Price Formation in U.S. Equity Index Markets", JF 58(6):2375-2400. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v58y2003i6p2375-2400.html), abstract only.
  - Budish, Cramton, Shim (2015), "The High-Frequency Trading Arms Race: Frequent Batch Auctions as a Market Design Response", QJE 130(4):1547-1621. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:oup:qjecon:v:130:y:2015:i:4:p:1547-1621), abstract only. Numbers from a [Richmond Fed summary](https://www.richmondfed.org/publications/research/econ_focus/2015/q3/research_spotlight).
- **Newer papers (opened):**
  - Baule, Schlie, Zhou (2025), "The Term Structure of Intraday Return Autocorrelations", CESA Working Paper 14. Not peer-reviewed. I read the [OptionMetrics description page](https://optionmetrics.com/?p=2611) only; the [PDF](https://www.fernuni-hagen.de/igas/docs/cesa_wp_14.pdf) did not render.
  - Li, Giraitis, Sucarrat (2024), "Are Intraday Returns Autocorrelated?", QMUL Working Paper 987. Not peer-reviewed. [IDEAS](https://ideas.repec.org/p/qmw/qmwecw/987.html), abstract only.
  - Portnaya (June 2026), "The Bounce Has No Direction: Sign, Magnitude, and the Microstructure of Equity Return Predictability", [arXiv 2606.29591](https://arxiv.org/abs/2606.29591). Preprint, abstract only.
  - Kitron, Wengrowicz (Aug 2026), "Short-horizon mean reversion in cryptocurrency markets: a matched cross-market measurement", [arXiv 2608.21888](https://arxiv.org/abs/2608.21888). Preprint, abstract only.
  - Pagani, Zarattini (Feb 2026), "QuanTip: Improving Performance with Fast Alphas; A Tactical Overlay for Intraday Trend Trading". **PRACTITIONER** (Concretum Group note). [Firm page](https://concretumgroup.com/quantip-improving-performance-with-fast-alphas-a-tactical-overlay-for-intraday-trend-trading/), summary only.
- **Mechanism claimed:**
  - Order imbalances persist, and sophisticated traders trade against them within minutes, which removes serial dependence (Chordia et al.).
  - Price discovery happens first in E-mini futures, and ETFs follow (Hasbrouck). The follow happens in milliseconds (Budish et al.).
  - Negative autocorrelation at minute scale comes from intermediaries' inventory management, from bid-ask bounce and from non-synchronous trading of index members.
  - Sub-minute continuation is linked to information asymmetry and option dealers' hedge adjustments (Baule et al.). Portnaya attributes SPY's lag-1 autocorrelation to bounce and non-synchronous trading, not to direction.
- **Original samples and magnitudes:**
  - **Chordia et al.:** 150 large NYSE stocks, years 1996, 1999 and 2002, TAQ trades. Order imbalance predicted returns up to 30 minutes ahead in 1996, 10 minutes in 1999 and 5 minutes in 2002. Past *returns* alone barely predict at 5 minutes. Costs were not studied.
  - **Baule et al.:** US single stocks; the sample period is not on the page. Reversal is strongest at 15 minutes. Sub-minute continuation is stronger in larger stocks, in stress and in the first half hour. No coefficients or costs on the page.
  - **Li et al.:** stocks and FX. Robust tests find returns "rarely autocorrelated". The few significant autocorrelations are "short-lived and erratic".
  - **Portnaya:** six US instruments, 1993-2026. The bar size is not stated on the abstract page, and a search summary describes daily data (UNVERIFIED). SPY lag-1 ρ = -0.081 (z = -7.4), but the sign channel is insignificant (p = 0.11). It reports a lag-3 directional reversal at p = 0.02. No costs.
  - **Kitron and Wengrowicz:** 15-minute bars, strictly out of sample. Only 2.7% of 187 US stocks and ETFs show significant directional reversal, against 90% of 183 crypto pairs. Even in crypto, the gross edge of about 1.3 bp per trade is below a 5 bp round-trip cost.
  - **Pagani and Zarattini (PRACTITIONER):** 5-minute SPY, 2007-2026, a streak-based mean-reversion signal. Gross: about 31.9% CAGR and Sharpe above 2. Net: "unprofitable" because of high turnover. The exact cost assumption is not on the page. Used as an entry-timing overlay on a trend strategy, it raised net CAGR by about 200 bp and Sharpe from 0.87 to 0.99.
  - **Budish et al.:** ES and SPY, 2005-2011. The two are almost perfectly correlated at one minute or longer, but the correlation breaks down at milliseconds. The median arbitrage duration fell from 97 ms to 7 ms while profit per opportunity stayed constant (secondary).
- **Follow-ups to the earlier file's entry 1 (market intraday momentum), newer evidence:**
  - Gao et al. (2018), via the SSRN PDF (snippet, UNVERIFIED): out-of-sample R² of 1.7% for the first half hour. Market-timing return of 7.96% before costs and 6.52% after.
  - Rosa (2022), JFM 42(12):2218-2234, [vLex record](https://law-journals-books.vlex.com/vid/understanding-intraday-momentum-strategies-1049461706), abstract and excerpt.
    - Data: 5-minute ES, Sept 1997 to Dec 2020.
    - Predictability "disappears in the out-of-sample period". Within 2014-2020, the high-predictability regime appeared only from March to December 2020.
    - Higher signal thresholds raise return per trade but cut the number of trades.
  - García Arano, "Replication: Intraday Momentum, Eight Years Later", [Dead Signals Lab, 30 Sept 2026](https://deadsignalslab.substack.com/p/replication-intraday-momentum-eight). **PRACTITIONER.**
    - Data: 1-minute SPY, QQQ, IWM and DIA, 2004/2011/2014 to 2026.
    - Cost: 2 bp per round trip.
    - Net: -2.30 bp a day (day-clustered t = -5.17), negative in every instrument and sub-window.
    - Gross: no momentum in SPY, QQQ or DIA (a slight reversal in SPY and DIA). IWM showed +1.40 bp a day gross before 2018 and +0.08 after.
    - Clustering by day cut the t-statistic by about 60%.
  - Nicolò, [intraday-momentum-replication (GitHub, Aug-Sept 2026)](https://github.com/francesco-nicolo/intraday-momentum-replication). **PRACTITIONER.**
    - Re-runs a BlackSwan Quants SPY intraday momentum strategy (not the Zarattini paper) over 8 years on QuantConnect, with decisions every 30 minutes.
    - That is 3,388 to 4,900 orders in 8 years, or about 1.7 to 2.4 orders a day (my arithmetic).
    - The quoted spread is included. Break-even is about 2.2 bp of extra slippage per trade.
    - It beats a no-signal benchmark, but against leveraged buy-and-hold the result is inconclusive once margin interest is counted.
  - Li, Sakkas, Urquhart (2022), "Intraday time series momentum: global evidence and links to market characteristics", JFM 57:100619. **UNVERIFIED.** I saw only search summaries, not a record page. They report the effect in 16 developed markets, stronger when liquidity is low, volatility high and news discrete.
- **Verdict:**
  - **DEAD** for price-only signals at 1 to 60 minutes traded alone in SPY, QQQ or ES by a trader who pays the spread. Gross effects exist, mainly reversal near 15 minutes in stocks, but they are about the size of costs or smaller, and two independent 2026 replications are net negative.
  - **ALIVE but out of reach** for order-flow and cross-market (ES-leads-SPY) predictability. It lives at seconds to milliseconds and needs trade or quote data and speed.
- **State variables:**
  - Market stress and high volatility strengthen both sub-minute continuation and reversal effects (Baule et al.; Rosa's 2020 regime).
  - Stock size: reversal is stronger in small stocks, continuation in large ones.
  - The first half hour (continuation).
  - Tick size and decimalization: the predictability window shrank between 1996 and 2002.
  - The growth of high-frequency trading (Budish; Gerig 2012 below).
- **Data and frictions:** Autocorrelation can be measured on 1-minute bars. Anything with order imbalance needs trades with quotes, so that trades can be signed. Bid-ask bounce makes minute-bar autocorrelation look like reversal even when no tradable reversal exists, so any minute-bar test needs quote data, or at least a bounce correction, before it can be read as a trading signal.

### 2. Rules built on the opening range, prior-day levels, the overnight gap, VWAP, or the time of day

**2a. Opening-range breakout (ORB) on index ETFs and index futures** (stocks in play are covered in the earlier file's entry 3)

| Item | Type | Sample | Instrument, bar | Trades a day | Cost assumed | Gross | Net | Read |
|---|---|---|---|---|---|---|---|---|
| Holmberg, Lönnbark, Lundström (2013), FRL 10(1):27-33, [IDEAS](https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html) | Peer-reviewed | not on page | Crude oil futures, daily OHLC | ≤1 | not on page (0.04% per trade, snippet, UNVERIFIED) | Returns "significantly above zero", success rate above a fair game | not on page | Abstract |
| Tsai, Wu, Syu, Lei, Wu, Ho, Wang (2019), IEEE Access 7:32061-32071, [NTUT record](https://ntut.elsevierpure.com/en/publications/assessing-the-profitability-of-timely-opening-range-breakout-on-i/) | Peer-reviewed | 2003-2013 | DJIA, S&P 500, NASDAQ, HSI, TAIEX futures, 1-minute | ≤1 | 0.01% per trade (snippet, UNVERIFIED) | >8% a year in all 5 markets, p < 3% | not separated on page | Abstract |
| Zarattini, Aziz, "Can Day Trading Really Be Profitable?" (2023/2024), [SSRN 4416622](https://papers.ssrn.com/abstract=4416622), [firm page](https://concretumgroup.com/can-day-trading-really-be-profitable/) | **PRACTITIONER** (working paper by the strategy's promoters) | Jan 2016 - Feb 2023 | QQQ / TQQQ, 5-minute opening range | about 1 (1,795 trades, secondary; my arithmetic) | zero slippage (secondary, [CXO](https://www.cxoadvisory.com/technical-trading/day-trading-with-an-opening-range-breakout-strategy) via search); firm page says alpha "net of commissions" | — | 33% alpha a year; 1,484% total (TQQQ) | Firm page only |
| Concretum, "Improving the Opening Range Breakout Strategy on SPY" (date not shown), [firm page](https://concretumgroup.com/improving-the-opening-range-breakout-strategy-on-spy/) | **PRACTITIONER** | Jan 2008 - Dec 2025 | SPY, 5-minute ORB | ≤1 | "commissions and market impact" (not specified) | "Gross edge" largely eaten by costs | **Plain rule: CAGR 1.0%, Sharpe 0.14, alpha 1.75% (insignificant).** With added filters, management and sizing: 12.1%, 0.84 | Paywalled preview |
| Krueger, "The opening-range breakout paper, replicated on five indices" ([MQL5, 25 Sept 2026](https://www.mql5.com/en/blogs/post/776235)) | **PRACTITIONER** | Jan 2015 - Jun 2026 | NQ, SPX, Dow, DAX, FTSE CFDs; M1 bars, 5-minute opening range | about 1 | Spread plus slippage in points: NQ 2.5, SPX 0.8, Dow 4.0, DAX 2.5, FTSE 1.5 | NQ +0.131 R a trade (matches the paper's +0.13 R) | NQ +0.002 R; 4 of 5 negative. 2021-26 out of sample: at best +0.06 R | Full post |
| Mesfin, "Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures" ([arXiv 2605.04004](https://arxiv.org/abs/2605.04004), v3 Sept 2026) | Preprint | 2021-2025 (947 days); out of sample 2023, 2024, 2025 | MNQ, 5-minute | not stated | 2.0-point friction floor | 11 of 14 families had 0.07-1.50 points gross, below the floor | ORB long: cleared friction but t = 0.88, unstable across years. **0 of 14 passed** | Abstract page |
| Arrabito, "Backtests, Not Signals" ([Substack, 4 Mar 2026](https://backtestsnotsignals.substack.com/p/opening-range-breakout-real-edge)) | **PRACTITIONER** | In sample 2020-02 to 2022-12; out of sample 2023-01 to 2026-02 | MNQ; bar size not stated | about 0.6 (474 trades out of sample; my arithmetic) | $0.68 a side commission; **no slippage mentioned** | — | Out of sample: CAGR 15.7%, Sharpe 1.10, profit factor 1.32, win rate 24.9%; behind buy-and-hold | Visible post; notebook paywalled |
| Fetna, "Opening-Range Breakout Does Not Survive Trading Costs: A Pre-Registered 225-Cell Study" (ResearchGate) | **UNVERIFIED** (page returned 403; snippet only) | "sixteen years" | 9 futures markets | — | $25 round trip (snippet) | +$1.57M in the confirmation period (snippet) | -$6.49M; 0 of 225 configurations pass (snippet) | Not opened |

- **Mechanism claimed:** Order-flow imbalance at the open continues through the day (Zarattini). Futures volume and volatility peak around the underlying stock market's open, and ORB signals line up with institutional flow in TAIEX (Tsai et al.).
- **What would break it, per the authors and re-testers:**
  - Spread and slippage at the open. Krueger says the first-candle edge of about 0.1 R is roughly what the spread costs.
  - Leverage: the 33% figure relies on 4x leverage and zero costs, per Krueger.
  - Sample choice: Krueger says 2015-2017 are left out.
  - Stop fills that differ live from minute bars: a QuantConnect commenter, in the [stocks-in-play thread](https://www.quantconnect.com/forum/discussion/18444/opening-range-breakout-for-stocks-in-play/), reports that live stops trigger more often than minute-bar backtests show.
- **Own sample vs after:**
  - The QQQ paper's own sample is 2016-2023.
  - After it, the best independent figure on NQ is +0.06 R for 2021-26 (Krueger, net).
  - The authors' own SPY note for 2008-2025 shows the plain rule at Sharpe 0.14 net.
  - The only clearly positive out-of-sample result (Arrabito) charges commission only.
- **Verdict: DEAD** for the plain ORB on index ETFs, CFDs and futures, net of realistic spread and slippage. Three independent tests and the authors' own later note agree. It is **CONTESTED** only under commission-only cost models. The "improved" versions add filters chosen on the same data and have no independent test yet.
- **State variables:** volatility at the open, the size of the first-bar range relative to costs (Krueger drops trades whose risk is under twice the cost), the overnight gap, and relative volume (the stocks-in-play version).

**2b. Noise-boundary intraday momentum (Zarattini, Aziz, Barbon "Beat the Market") — follow-up to the earlier file's entry 1**

- **Rules and costs** (from the [CXO summary](https://www.cxoadvisory.com/momentum-investing/complex-intraday-time-series-momentum-strategy-applied-to-spy/), secondary):
  - Data: 1-minute SPY with VIX and volume, May 2007 to April 2024.
  - Entry is checked only at HH:00 and HH:30, so at most about 13 checks a day. Reversal trades are allowed, and positions are flat at the close.
  - Leverage up to 4x under volatility targeting.
  - Costs: **$0.0035 a share commission plus $0.001 a share slippage**, about 0.1 bp a side at a $400 SPY price (my arithmetic).
  - Result: 19.6% a year net, Sharpe 1.33, maximum drawdown -25%. CXO flags data-snooping risk and the in-sample design.
- **Later work by the same group (PRACTITIONER):**
  - The Feb 2026 Pagani-Zarattini note reports a "baseline intraday trend-following strategy" on 5-minute SPY for 2007-2026 with Sharpe 0.87.
  - It is not stated whether this is the same configuration as the 2024 paper. If it is, it would be lower than 1.33 once 2024-2026 is added. UNVERIFIED.
- **Optimization follow-up:** Maróy (Jan 2025), "Improvements to Intraday Momentum Strategies Using Parameter Optimization and Different Exit Strategies", SSRN 5095349. Known only through the author's [forum post](https://forums.bearbulltraders.com/topic/4002-improvements-to-intraday-momentum-strategies-using-parameter-optimization-and-different-exit-strategies/). **PRACTITIONER.** It reports Sharpe above 3 and returns above 50% a year after optimizing "all parameters". The post mentions no out-of-sample test.
- **Verdict: CONTESTED** (unchanged from the earlier file). The cost assumption is about one-tenth of what the independent replications charge. The newest same-group number is lower. The 0DTE evidence in the earlier file points against the mechanism.

**2c. VWAP rules — follow-up to topic 5 of the 2026-11-28 reversal file**

- **Independent reproduction:** QuantConnect/LEAN reproduction of Zarattini and Aziz, "VWAP: The Holy Grail for Day Trading Systems" (SSRN 4631351). [Embedded backtest page](https://www.quantconnect.com/terminal/cache/embedded_backtest_b115d0894231d55994b1068202f6c0ae.html), author not named. **PRACTITIONER.**
  - Rule: 1-minute bars; long when the close is above the session VWAP, short below; reverse on each cross; flat before the close.
  - In sample, 2018-01-02 to 2023-09-28: the result reproduces across four engines (Sharpe 1.75 in this run, against 2.1 in the paper).
  - Cost model: $0.0005 a share, zero slippage and zero spread, as in the paper's section 3.4 per this page.
  - Trading frequency: 24,387 orders, or about 17 orders a day (my arithmetic). Win rate 17%. This is the most trade-intensive rule in this file.
  - The page says the **break-even cost is below about 1 bp round trip**, "well under real QQQ effective spreads".
  - **Out of sample from Sept 2023 with frozen parameters, Sharpe decays toward about 0.7**, before realistic costs.
- **Forum thread:** [QuantConnect thread](https://www.quantconnect.com/forum/discussion/16706/bear-bull-traders-039-paper-on-quot-the-holy-grail-quot-not-so-fast/) (about March 2024). Replicators doubted the paper. One found the rule "sensitive to the minimum filter" and "eaten alive by covid". Two unstated details (flattening one minute before the close and waiting one minute after the open) changed results.
- **Verdict: DEAD net of realistic costs** for VWAP trend-crossing on QQQ, per the only reproduction that models break-even. There is still no peer-reviewed VWAP reversion evidence; see the earlier file.
- **State variables:** whether the day trends or chops (the rule loses on choppy days with many crosses), and a minimum price-VWAP gap filter.

**2d. Overnight gap rules (gap-and-go, gap fill)**

- **Peer-reviewed tests:** I found **no peer-reviewed test** of gap continuation or gap-fill rules on US ETFs or index futures (UNVERIFIED as a negative). Search results were bachelor's and master's theses (Turku, Aalto, Erasmus), which I did not open or count. The overnight-to-intraday reversal literature is in the earlier file's entry 4.
- **Mesfin (2026, preprint):** on 5-minute MNQ for 2021-2025, the gap-fill fade failed. Gap-continuation short had +16.53 points gross but t = 1.46, and it failed the year-stability test and the per-fold trade minimum.
- **Zarattini and Stamatoudis (June 2024), "The Power Of Price Action Reading":** listed on the [Concretum papers page](https://concretumgroup.com/papers/). It tests a discretionary trader's gap selection. Not opened beyond the listing.
- **Verdict:** no supporting evidence found. Treat as **UNVERIFIED / untested**, not as ALIVE.

**2e. Prior-day high, low and support-resistance levels**

- **Kavajecz (2004):** "Technical Analysis and Liquidity Provision", RFS 17(4):1043-1071, [IDEAS](https://ideas.repec.org/a/oup/rfinst/v17y2004i4p1043-1071.html), abstract only. Peer-reviewed. IDEAS lists Kavajecz alone; other catalogues add Odders-White. Support and resistance levels coincide with **peaks in limit-order-book depth**, and the rules "identify depth already present on the order book". The finding is about where liquidity sits, not about returns.
- I found no peer-reviewed return test of prior-day-level rules on US ETFs (UNVERIFIED as a negative).
- **Verdict:** no return evidence. The one mechanism paper says the levels mark resting liquidity, which can only be seen with order-book data.

**2f. Time-of-day effects (first hour, lunch, last half hour)**

- **Harris (1986):** "A transaction data study of weekly and intradaily patterns in stock returns", JFE 16(1):99-117, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v16y1986i1p99-117.html), no abstract on the page. NYSE transactions, Dec 1981 to Jan 1983. Later papers cite it for higher returns and volatility at the start and end of the day (search snippet). Historical baseline only.
- **Bogousslavsky (2021):** "The cross-section of intraday and overnight returns", JFE 141(1):172-194, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v141y2021i1p172-194.html), abstract only. A mispricing factor earns positive returns through the day but "performs poorly at the end of the day", because arbitrageurs cut positions before overnight margin and lending fees. The pattern is **stronger in the second half of the sample.**
- **Bogousslavsky and Muravyev (2023):** "Who trades at the close? Implications for price discovery and liquidity", JFM 66:100852, [IDEAS](https://ideas.repec.org/a/eee/finmar/v66y2023ics1386418123000502.html), abstract only. The closing auction's share of volume rose from 3.1% (2010) to about 7.5% (2018). Auction price deviations "reverse quickly and almost entirely". A related 2022 slide deck says half reverses in 20 minutes after the close and the rest overnight (snippet).
- **Bowen et al. (2010), see topic 3:** about 75% of hourly pairs profit came in the first and last hours, mostly the first.
- **Lunch hour:** I found no paper on lunch-hour return predictability. The volume trough is an execution fact, not a return effect (UNVERIFIED as a negative).
- **Verdict:** time of day is **ALIVE as a conditioning variable**, because effects concentrate at the open and close. Periodicity and end-of-day reversal (earlier file) are the evidence-backed forms. "Lunch" rules have no evidence found.

### 3. Intraday mean reversion with several trades a day: pairs, ETF vs ETF, stock vs sector

| Item | Type | Sample | Instruments, bar | Trades a day | Cost assumed | Gross / net | What breaks it | Read |
|---|---|---|---|---|---|---|---|---|
| Bowen, Hutchinson, O'Sullivan (2010), "High Frequency Equity Pairs Trading: Transaction Costs, Speed of Execution and Patterns in Returns", J. Trading 5(3):31-38 (venue from catalogue snippet; the [EconBiz record](https://econbiz.de/Record/high-frequency-equity-pairs-trading-transaction-costs-speed-of-execution-and-patterns-in-returns-bowen-david/10003992724) was bot-blocked) | Practitioner journal (editorial review) | Calendar 2007 | FTSE 100 stocks, 60-minute bars from ticks; 264-hour formation, 132-hour trading; entry at 2-3 σ | not stated (hourly checks) | 0.15% one-way | Net under half of gross for the top 5 pairs (secondary, [CXO](https://www.cxoadvisory.com/technical-trading/success-factors-for-high-frequency-pairs-trading/)) | **A one-bar (60-minute) execution delay turns net negative.** About 75% of profit is in the first and last hours. Factors explain under 2% | CXO summary only |
| Marshall, Nguyen, Visaltanachoti (2013), "ETF arbitrage: Intraday evidence", JBF 37(9):3486-3498, [IDEAS](https://ideas.repec.org/a/eee/jbfina/v37y2013i9p3486-3498.html) | Peer-reviewed | Feb 2001 - Aug 2010 (working-paper version) | SPY vs IVV (and IUSA), intraday, first and last 5 minutes excluded | about 20 opportunities a year for SPY-IVV, about 0.08 a day (my arithmetic) | 15-second execution delay, fill-or-kill; net of spread, before broker fees (secondary, [CXO](https://cxoadvisory.com/technical-trading/etf-pairs-trading)) | About 0.3% a round trip, 6.7% a year for SPY-IVV, before broker fees (secondary, 2010 version) | Spreads widen just before gaps open (journal abstract). Opportunities sparse in 2009-2010. Gaps close fast | Abstract plus secondary |
| Stübinger, Endres (2018), "Pairs trading with a mean-reverting jump-diffusion model on high-frequency data", Quant. Finance 18(10):1735-1751, [EconPapers](https://econpapers.repec.org/RePEc:taf:quantf:v:18:y:2018:i:10:p:1735-1751) | Peer-reviewed | 1998-2015 | S&P 500 oil stocks, 1-minute; intraday and overnight | not on page | "after transaction costs"; model not on page | 60.61% a year, Sharpe 5.30, net (authors) | Faster mean reversion drives success. No independent replication found | Abstract |
| Kitron, Wengrowicz (2026), [arXiv 2608.21888](https://arxiv.org/abs/2608.21888) | Preprint | not stated for the US sample | 187 US stocks and ETFs, 15-minute | — | 5 bp round trip | Only 2.7% show significant out-of-sample directional reversal | — | Abstract |

- **Context papers (opened):**
  - Budish, Cramton, Shim (2015): see topic 1. Statistical arbitrage between ES and SPY exists only at millisecond scale.
  - Gerig (2012), "High-Frequency Trading Synchronizes Prices in Financial Markets", [arXiv 1211.1919](https://arxiv.org/abs/1211.1919), a preprint that was also an SEC DERA working paper. HFT makes related securities move together, which removes slower lead-lag between close substitutes.
- **Mechanism claimed:** Temporary order-flow pressure pushes one leg away from its substitute, and liquidity providers are paid to close the gap. For near-identical ETFs, the gap opens when liquidity is thin (spreads widen), which is exactly when crossing the spread costs most.
- **Own sample vs after:**
  - Bowen covers only 2007.
  - Marshall et al. already see SPY-IVV opportunities thinning in 2009-2010. Budish shows the speed needed falling from 97 ms to 7 ms over 2005-2011.
  - Daily pairs evidence (Do and Faff, in the reversal file) shows decay after 2002 and fewer opportunities after 2009.
  - I found no post-2015 peer-reviewed paper showing net profit from minute-level pairs trading in US large caps or ETFs for a trader who is not co-located (UNVERIFIED as a negative).
- **Verdict:**
  - ETF vs ETF on the same index (SPY/IVV/VOO, SPY/ES): **DEAD** for a trader who is not co-located. Opportunities are rare and last seconds to milliseconds.
  - Stock-vs-stock pairs at hourly or minute frequency: **WEAKENED / CONTESTED**. Gross profits are reported, but they are highly sensitive to cost and delay, and the one large net-of-cost claim (Stübinger and Endres) has no independent test.
  - Stock vs its sector ETF intraday: **no direct evidence found.** The only related out-of-sample measure (Kitron and Wengrowicz, 15-minute) finds almost no directional reversal in US names.
- **State variables:** market turbulence (helps reversal), widening spreads (gaps open with them), first and last trading hours, how fast the pair mean-reverts, and execution delay.
- **Data and frictions:** Hourly or minute bars can *form* pairs. Testing execution honestly needs bid and ask quotes for both legs at the same timestamp, because a gap between last-trade prices is often just stale prints or bounce. Long-short structure needs shorting. A long-only account holds only one leg.

### 4. Machine-learning prediction from minute bars or the order book

| Item | Type | Data | Horizon | Out-of-sample finding | Trading and costs | Read |
|---|---|---|---|---|---|---|
| Zhang, Zohren, Roberts (2019), "DeepLOB", IEEE Trans. Signal Processing 67(11), [arXiv 1808.03668](https://arxiv.org/abs/1808.03668) | Peer-reviewed | FI-2010 benchmark; one year of LSE quotes | LOB events | "Stable out-of-sample accuracy", and transfers to unseen instruments | No costs on the abstract page | Abstract |
| Sirignano, Cont (2019), "Universal features of price formation in financial markets", Quant. Finance 19(9):1449-1459, [arXiv 1803.06917](https://arxiv.org/abs/1803.06917v1) | Peer-reviewed | Billions of US equity quotes and trades | Next price move direction | Stable accuracy across stocks and time, including stocks not in training | No trading or costs | Abstract |
| Kolm, Turiel, Westray (2023), "Deep order flow imbalance", Math. Finance 33(4):1044-1081, [IDEAS](https://ideas.repec.org/a/bla/mathfi/v33y2023i4p1044-1081.html) | Peer-reviewed | 115 Nasdaq stocks, full-depth LOB | Several | Order-flow inputs beat raw-book inputs. **Effective horizon is about two average price changes** | Not in abstract. Kolm and Westray's 2025 Risk.net follow-up is [paywalled](https://www.risk.net/cutting-edge/7961982/deep-learning-alpha-signals-from-limit-order-books-practical-insights-and-lessons-learned) | Abstract |
| Prata et al. (2024), "LOB-Based Deep Learning Models for Stock Price Trend Prediction: A Benchmark Study", Artif. Intell. Rev., doi 10.1007/s10462-024-10715-4, [arXiv HTML](https://arxiv.org/html/2308.01915v2) | Peer-reviewed | FI-2010 (Finland, June 2010); 6 Nasdaq stocks, July 2021 and Feb 2022 (LOBSTER) | 1-10 events | 15 models; "all models exhibit a significant performance drop" on new data. DeepLOB F1 fell from 71.4 to 59.5 | **The profit simulation assumes no transaction costs** and mid-price fills. Profitable only on the 2 stocks with the largest daily rises. Authors: "inadequate for practical applications" | Most of full text |
| Briola, Bartolucci, Aste (2025), "Deep limit order book forecasting: a microstructural guide", Quant. Finance 25(7):1101-1131, [arXiv HTML](https://arxiv.org/html/2403.09267v4) | Peer-reviewed | 15 Nasdaq stocks, 2017-2019, LOBSTER, 10 levels | 10, 50, 100 LOB updates | Large-tick stocks are predictable (MCC about 0.26-0.36). Small-tick stocks fall to near random (MCC 0.01 at H100). "High forecasting power does not necessarily correspond to actionable trading signals" | No trading simulation. Usefulness "significantly dependent on the presence of low-latency hardware" | Full text (HTML) |
| Aït-Sahalia, Fan, Xue, Zhou/Zhu (2022 NBER w30366; Management Science 72(9), 2026), "How and When Are High-Frequency Stock Returns Predictable?", [NBER](https://www.nber.org/papers/w30366) | Peer-reviewed (journal version) | Trades and quotes | Ultra-short | Predictability is "large, systematic and pervasive over short horizons", unlike low frequency. They value each millisecond of data timeliness | No cost figures on the page | Abstract |
| Chinco, Clark-Joseph, Ye (2019), "Sparse Signals in the Cross-Section of Returns", JF 74(1):449-492, [NBER w23933](https://www.nber.org/papers/w23933) | Peer-reviewed | Cross-section of lagged 1-minute stock returns | 1 minute | LASSO improves out-of-sample fit and forecast-implied Sharpe. Signals are "unexpected, short-lived, and sparse" and tied to news | Costs not in abstract | Abstract |
| Ghosh, Neufeld, Sahoo (2022), FRL 46:102280, [arXiv 2004.10178](https://arxiv.org/abs/2004.10178) | Peer-reviewed | S&P 500 constituents, out of sample 1993-2018; features from open and close prices (not minute bars) | Open to close, once a day | Long top 10 / short bottom 10 earns 0.64% a day (LSTM) | **"Prior to transaction costs."** About 1 round trip a day in 20 names | Abstract |

- **Mechanism claimed:** Order flow (queue imbalance, aggressive trades) moves the next few prices in a stable, "universal" way. The information decays within a few price changes.
- **Own sample vs after:** Prata et al. are the main independent out-of-sample check. Models tuned on 2010 Finnish data degrade sharply on 2021-2022 Nasdaq data. Briola et al. show the result depends on tick size: predictable large-tick stocks have spreads pinned at one tick, so the predicted move is often no bigger than the spread.
- **For a trader who is not co-located and pays the spread:** none of the opened papers shows net profit after paying the spread. Two say explicitly that accuracy does not equal tradability (Briola; Prata). Aït-Sahalia et al. and Briola et al. both tie the value of the signal to latency.
- **Verdict:** predictive accuracy at event horizons is **ALIVE**. Net profit for a spread-paying, non-co-located trader is **DEAD**: no supporting evidence found, plus explicit negatives. ML on 1-minute price bars alone: **no net-of-cost evidence found** (UNVERIFIED as a negative). Chinco et al. report gains in Sharpe implied by forecasts, not traded results net of costs, as far as the abstract shows.
- **State variables:** tick size relative to price (large tick: more predictable, but the move is the size of the spread), information-rich stocks, prediction horizon in events rather than seconds, and data latency.
- **Data and frictions:** order-book models need LOBSTER-type full-depth message data (10+ levels), which is far beyond minute bars. Even then, the signal lasts about two price changes.

### 5. Data each family needs

| Family | Minimum data to test the signal | Extra data needed to test execution honestly | Needs more than minute bars? |
|---|---|---|---|
| Intraday momentum, noise boundary (2b, earlier entry 1) | 1-minute OHLCV for SPY; daily history for the boundary | Bid and ask at the signal minute; slippage on stop exits | Signal: no. Honest fills: quotes help |
| Gamma-conditioned intraday momentum (earlier entry 2) | 1-minute bars | **Options open interest and greeks** (SPX/SPY), model-dependent | **Yes (options)** |
| Opening-range breakout (2a) | 1-minute bars (5-minute range) | Quotes at the open, when spreads are widest; stop-fill realism | Signal: no. Fills: quotes |
| Stocks-in-play ORB (earlier entry 3) | 1-minute bars for the whole universe; daily relative-volume screen | Quotes; halts; borrow availability for shorts | Universe-wide minute data |
| Gap rules (2d) | Prior close plus 1-minute bars from the open | Opening auction price and imbalance (optional) | Auction feed is optional |
| VWAP rules (2c) | 1-minute bars **with volume**, to build session VWAP | Quotes; the rule makes about 17 orders a day, so cost per order dominates | Signal: no |
| Time-of-day, periodicity, end-of-day reversal (2f, earlier entries 4 and 10a) | 1-minute or 30-minute bars | Closing-auction mechanics (market-on-close cutoffs) | MOC/imbalance feed only for auction-based variants |
| Closing-auction reversal (Bogousslavsky-Muravyev) | Official closing auction price and after-close prices | **Auction imbalance feeds** (NYSE/Nasdaq NOII) | **Yes** |
| Order-imbalance prediction (topic 1, Chordia et al.) | **Trades with quotes** (TAQ-style), to sign trades | — | **Yes** |
| ETF vs ETF / ES vs SPY arbitrage (topic 3) | **Synchronized quotes** for both legs, millisecond timestamps | Co-location | **Yes**, and speed |
| Stock-stock pairs, hourly or minute (topic 3) | Minute or hourly bars to form and trigger | Quotes for both legs; borrow | Fills: quotes |
| Order-book ML (topic 4) | **Full-depth LOB messages** (LOBSTER, 10+ levels) | Latency model; queue position | **Yes, far more** |
| ML on minute bars (topic 4) | 1-minute bars | Quotes for cost | Signal: no |

**Costs and rules reference (opened):**
- **SPY spread:** the issuer reports a spread cost of 0.07 bp against the NBBO midpoint and 0.15 bp total for a $25M VWAP order traded 12:00 to 12:30, as of June 30, 2026 ([SSGA](https://www.ssga.com/us/en/etfs/insights/spy-liquidity-flexibility-to-navigate-any-market)). This is issuer marketing for a block order, not a retail marketable order.
- **Cost assumptions in the papers here:** from about 0.1 bp a side (Zarattini SPY) to 2 bp round trip (Dead Signals), 0.15% one-way (Bowen) and 5 bp round trip (Kitron).
- **Pattern-day-trader rule:** [FINRA Regulatory Notice 26-10](https://www.finra.org/rules-guidance/notices/26-10), published 20 April 2026, replaces the pattern-day-trader count and the $25,000 minimum with intraday margin standards. Effective 4 June 2026, with an optional phase-in until 20 October 2027.

---

## Conflicting findings

- **ORB on Nasdaq futures, 2023-2026:**
  - Positive out of sample with commission only (Arrabito).
  - About zero net with spread and slippage (Krueger).
  - Fails the friction floor and year stability (Mesfin).
  - The sign follows the cost model.
- **Intraday momentum on SPY:**
  - Positive net in the authors' backtest (Zarattini et al., about 0.1 bp a side).
  - Negative net in the Gao-style replication, with no gross momentum in SPY since 2014 (Dead Signals).
  - Positive but with break-even at about 2.2 bp in a different SPY variant (Nicolò).
  - These are three different rules, so they are not a single head-to-head test.
- **Sign at minute horizons:**
  - Reversal at 15 minutes but continuation under one minute (Baule et al.).
  - SPY lag-1 "reversal" is magnitude and bounce, not direction (Portnaya).
  - Robust tests find almost no autocorrelation (Li et al.).
- **Minute-data pairs:** a very large net-of-cost Sharpe of 5.30 on oil stocks for 1998-2015 (Stübinger and Endres) against high cost and delay sensitivity on hourly FTSE pairs (Bowen et al.) and near-zero 15-minute reversal in US names (Kitron and Wengrowicz).

## Funds launched to capture these effects

I found no ETF or public fund launched to trade intraday momentum, ORB, VWAP or intraday pairs on US ETFs (UNVERIFIED as a negative). Concretum Group, the firm behind the Zarattini papers, sells research and tools, and its papers page lists implementation notes. That is a commercial interest to note when reading its results.

## Sources I could not verify or read in full

- **No PDF rendered**, so all full-text tables are missing for: Chordia-Roll-Subrahmanyam; Hasbrouck; Budish et al.; Baule et al.; Stübinger-Endres; Marshall et al.; Bowen et al.; all three Zarattini papers; Kolm et al.; Aït-Sahalia et al.
- Downloaded but unrendered PDFs, for re-reading with a PDF tool:
  - `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/webfetch-1795932160391-87y90m.pdf` (St. Gallen bitstream, probably SSRN 4729284, the stocks-in-play ORB)
  - `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/webfetch-1795932160441-xehb9v.pdf` (St. Gallen bitstream, probably "Beat the Market")
- **UNVERIFIED items:**
  - Fetna's 225-cell pre-registered ORB study (ResearchGate 403; snippet only).
  - Li-Sakkas-Urquhart 2022 (search summaries only).
  - The Gao et al. 1.7% R² and 7.96% → 6.52% figures (snippet).
  - The Holmberg et al. and Tsai et al. cost figures (snippets).
  - The venue of Bowen et al. (catalogue snippet; EconBiz bot-blocked).
  - The Budish 97 ms → 7 ms figures (Richmond Fed summary, not the paper).
  - The CXO figures for Zarattini's costs and for Marshall et al.'s profits (secondary).
- **Paywalled:**
  - Concretum's "Improving the ORB on SPY" (preview only; date not shown).
  - Kolm-Westray 2025 (Risk.net).
  - The VWAP reproduction author is not named.
