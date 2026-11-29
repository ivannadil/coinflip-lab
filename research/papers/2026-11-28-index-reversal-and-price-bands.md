# Literature map: index-level reversal, price-band rules, and win rate versus payoff

_Compiled 2026-11-28 by a research agent for the lab. This file builds on entry 5 ("Short-term reversal as pay for providing liquidity") in `2026-11-21-intraday-liquidity-trend-and-niches.md`. It does not repeat Nagel 2012, Dai-Medhat-Novy-Marx-Rizova 2023, Blitz 2023 or "Asymmetric Reversals"; see that file for those._

**How to read this file.** "Opened" means I loaded a page that confirms the authors, year and title. Most of what I opened were abstract pages or index records (IDEAS, EconPapers, NBER, CFA Institute, BIS), not full texts. My fetch tool **could not read most PDFs in this run** (it returned compressed binary). So many numbers below come from abstracts or from secondary summaries, and I say which. Anything I could not confirm on an opened page is marked UNVERIFIED. Practitioner backtests are labelled PRACTITIONER: they are not peer-reviewed, they are the author's own backtest, and they usually leave out costs. Re-open a source before relying on it, and add newer evidence below the original notes with a date.

## What this means for testing on daily ETF bars (facts about evidence and data, not recommendations)

1. **The best academic evidence for index-level reversal is about the index as a whole, and it ends in 2016.** Baltussen, van Bekkum and Da (JFE 2019) find that serial dependence in index returns turned negative in the 2000s across 20 indexes. Their sample ends 31 Dec 2016. I found no independent, peer-reviewed test of the direction of daily index reversal on 2017–2026 data. Any test the lab runs on SPY/QQQ/IWM/DIA after 2016 is, in effect, the first out-of-sample look at it.
2. **A negative lag-1 autocorrelation is not the same as "a down day predicts an up day".** A 2026 arXiv preprint (Portnaya) finds SPY's lag-1 autocorrelation of about −0.081 is driven by the size of moves, not their sign. The sign-only test was not significant (p = 0.11). A test on daily bars should separate the two.
3. **The classic academic "range" rule points the other way.** Brock, Lakonishok and LeBaron's (1992) "trading range break" buys when price rises *above* its recent high: a breakout (trend) rule, not a fade. So that paper is evidence about trend, not about "outside the range, it comes back".
4. **For mature US indices, the technical-rule literature after data-snooping corrections and costs is mostly negative.** Hsu and Kuan (2005) found no significantly profitable rules on the DJIA or S&P 500 after data-snooping checks. Bajgrowicz and Scaillet (2012) found the DJIA results are wiped out by low transaction costs, and the best rules could not be picked in advance. Any band rule tested here should be compared against the number of variants tried.
5. **Bollinger Bands specifically have thin academic evidence.** Two short letters from 2003 and 2007 exist. One (Lento et al. 2007) finds the bands cannot beat buy-and-hold after costs and do better when used contrarian (buy the lower band). I found no peer-reviewed test of Bollinger-type fades on US index ETFs with costs after 2010.
6. **The practitioner rules (2-period RSI, IBS) have no peer-reviewed post-publication tests that I could find.** The independent re-tests I opened are small or mixed. One re-test of the original out-of-sample period had 12 trades. Another (Kinlay) reports that IBS returns on SPY fell after about 2013. That decline was significant at 95% but not at 99%.
7. **Timing matters for auction-only trading.** IBS, RSI and "close below the band" all use the day's close. Several of the re-tests below assume you buy *at that same close*. A rule that can only trade in the closing auction must have its signal decided before the order cutoff, and the order cannot use the final close. The NYSE market-on-close cutoff time is UNVERIFIED here; check it. Otherwise the signal must be traded at the next open or close, and the published numbers do not describe that.
8. **High win rates are normal for buy-the-dip rules on rising assets and say little on their own.** Documented cases below include a 70%-win ETF rule whose worst trade was −13.4%, and short-volatility notes that lost 84–90%+ in one day after years of gains. A test should report the full distribution of trade returns, the worst trades, the drawdown and the sample size, not only the win rate.
9. **Daily data limits.** The lab's daily OHLCV, VIX and T-bill data are enough to measure index-level serial dependence, IBS, RSI, bands, and VIX or volume conditioning. They are not enough for the dealer-gamma conditioning in the newest papers, which needs options open interest. That part is "not testable here yet".

---

## Per-topic entries

**1. Index-level serial dependence (indexing and reversal)**
- **Canonical paper:**
  - Baltussen, van Bekkum, Da (2019), "Indexing and stock market serial dependence around the world", *Journal of Financial Economics* 132(1):26–48, peer-reviewed. [doi 10.1016/j.jfineco.2018.07.016](https://econpapers.repec.org/RePEc:eee:jfinec:v:132:y:2019:i:1:p:26-48). Author PDF: [nd.edu](https://academicweb.nd.edu/~zda/Indexing.pdf). I opened the EconPapers record, the [EUR repository record](https://repub.eur.nl/pub/113320), the [CFA Institute digest (Dec 2019)](https://rpc.cfainstitute.org/research/cfa-digest/2019/12/dig-v49-n12-3) and [CXO Advisory's summary of the May 2016 working paper](https://www.cxoadvisory.com/technical-trading/effect-of-tracking-products-on-short-term-equity-index-trendingreversal). **I could not read the full text** (the PDF did not parse).
- **Question:** Has index-return serial dependence changed sign, and is the change caused by index products?
- **Data and sample:** 20 major indexes in 15 countries (North America, Europe, Asia). Per the CFA digest, each index runs from its start date to 31 Dec 2016, using Bloomberg data on indexes, index futures and ETFs. The DJIA is excluded because it overlaps the S&P 500. The 2016 working paper used 21 indexes with data to mid-May 2013 (per CXO).
- **How serial dependence is measured:** First-order autocorrelation, plus a multi-lag measure, MAC(q). Per the search-engine excerpt of the paper, MAC(5) combines daily autocorrelations at lags 1 to 4, and it is mapped to a variance-ratio-type test with linearly declining weights on higher lags. I did not see the formula on an opened page, so the exact definition is UNVERIFIED.
- **Magnitude:**
  - Abstract: dependence was positive until the 1990s and has been negative since the 2000s. The authors call it statistically and economically significant.
  - Per the CFA digest: each 1% rise in an index's exposure to index products goes with a −0.031 fall in serial dependence.
  - Per CXO, from the 2016 working-paper version (data to 2013):
    - Pooled lag-1 daily autocorrelation was +0.038 before index futures, −0.005 after, and −0.040 in the last five years.
    - The S&P 500 1-week autocorrelation was +0.026 before futures and −0.087 after.
    - The 1-week autocorrelation was negative for 21 of 21 indexes after futures.
    - Each 1% rise in indexing lowered dependence by 0.038, and the sign flips at about 1% indexing.
  - **t-statistics: UNVERIFIED.** No opened page reported them.
- **When it turned negative:** Around the introduction and growth of index products. The abstract dates it to "since the 2000s", and the paper's figure runs from 1951 to 2016 (per a search excerpt).
- **Trading strategy and costs:**
  - Per the search-engine excerpt, trading against MAC(5) gives an annual Sharpe of 0.63 on all indexes and 0.67 on the S&P 500 alone, "after" a date in 1999. The qualifier is cut off, so this is UNVERIFIED.
  - Per CXO (2016 version): a futures strategy with an absolute Sharpe of about 0.4 and a break-even one-way cost of about 11 bp. CXO said the support for "economically significant after costs" was thin.
  - The CFA digest says the strategy "requires frequent rebalancing and may not be profitable after transaction costs."
- **Mechanism claimed:** Arbitrage between index products (futures, ETFs, index funds) and the underlying stocks passes the products' negative dependence into the index. The authors also mention noise in index-level demand, with liquidity providers earning the reversal. They support the causal link with Nikkei 225 weight changes and S&P 500 membership tests.
- **Post-sample and post-publication evidence (2017–2026):**
  - Portnaya (June 2026), "The Bounce Has No Direction", [arXiv 2606.29591](https://arxiv.org/abs/2606.29591). Preprint, not peer-reviewed; I read the abstract page only.
    - Using SPY over 1993–2026, the lag-1 autocorrelation is about −0.081 (z = −7.4). But it is all "magnitude": a big move predicts a smaller move, whatever its direction. The author attributes this to bid-ask bounce and non-synchronous trading.
    - The sign-only test has p = 0.11. A directional reversal appears at lag 3 (p = 0.02).
    - Mean reversion appears in exchange-traded equities and sovereign bonds, not in credit ETFs, commodities, FX or crypto.
    - No costs are included, and there is no post-2016 split.
    - **This conflicts with reading the negative autocorrelation as a tradable directional reversal.**
  - Dim, Eraker, Vilkov, "0DTEs: Trading, Gamma Risk and Volatility Propagation" (SSRN 4692190; I opened only the [Oxford seminar abstract, April 2024](https://www.maths.ox.ac.uk/node/67396)). High 0DTE open-interest gamma does not propagate volatility, and 0DTE volume shocks do not amplify recent index returns. This is intraday evidence against a strong gamma-feedback story.
  - Adams et al. (2026, in the 11-21 file) find that expiring 0DTE options *dampen* intraday volatility. That fits more mean reversion within the day, but it is intraday.
  - Baule, Schlie, Zhou (2025), "The Term Structure of Intraday Return Autocorrelations", CESA WP 14 ([PDF](https://www.fernuni-hagen.de/igas/docs/cesa_wp_14.pdf), did not parse). Per search excerpts only, autocorrelations are mostly negative, positive dealer gamma goes with negative autocorrelation, and negative gamma with positive autocorrelation. **UNVERIFIED** (I could not read the page). Intraday.
  - Jones, Pyun, Wang (2016 draft), "Implied Variance and Market Index Reversal" ([draft PDF](https://sjpyun.github.io/Rev.pdf), did not parse). Per search excerpts, the S&P 500 index, its futures and SPY show strong daily reversal when implied variance is high, mostly after negative returns, and more strongly when option open interest is high. **UNVERIFIED** (I could not open a page confirming the findings). If confirmed, it is directly about daily index and SPY bars.
  - Baltussen, Da, Lammers, Martens (2021, in the 11-21 file): hedging-driven intraday momentum *partly reverses over the next days*. This is a daily-scale reversal channel tied to negative gamma.
  - **I found no post-2016 replication of the Baltussen et al. sign result on daily index data.**
- **Fund launched to capture it:** None found.
- **Verdict: CONTESTED.** The sign change to negative is peer-reviewed and well supported through 2016. But I found no post-2016 directional test, the new SPY evidence says the lag-1 effect is magnitude rather than direction, and the authors' own trading result is thin after costs.
- **State variables (per the literature):**
  - More indexing means more negative dependence (Baltussen et al.).
  - High implied variance or VIX strengthens daily index reversal (Jones-Pyun-Wang, UNVERIFIED; consistent with Nagel 2012).
  - Positive dealer gamma means more reversal, negative gamma means more momentum (Barbon-Buraschi, intraday; Baule et al., UNVERIFIED).
  - High volume weakens autocorrelation (Campbell-Grossman-Wang, topic 5).
- **Data and frictions:** Daily closes for SPY/QQQ/IWM/DIA/EFA/EEM are enough to compute lag-1 and MAC(5)-style statistics. Bid-ask bounce in close prices can create negative lag-1 autocorrelation that isn't tradable. Gamma conditioning needs options open interest (not testable here yet).

**2. Band, envelope and channel trading rules (academic record)**
- **Canonical papers:**
  - Brock, Lakonishok, LeBaron (1992), "Simple technical trading rules and the stochastic properties of stock returns", *Journal of Finance* 47(5):1731–1764, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:5:p:1731-64). Abstract only, plus [AAII summary, July 1993](https://www.aaii.com/journal/article/two-technical-analysis-rulespass-academic-muster).
    - Data: daily DJIA, 1897–1986. Rules: moving averages and the "trading range break".
    - The trading range break buys when price moves **above** the high of the last 50, 150 or 200 days (per AAII). It is a breakout rule.
    - AAII: across six range rules, the average 10-day return was +0.63% after buy signals, −0.24% after sell signals and +0.17% unconditionally.
    - No costs in the headline tests; AAII notes the authors warned costs must be considered.
    - Returns are inconsistent with random walk, AR(1), GARCH-M and EGARCH nulls (abstract).
  - Sullivan, Timmermann, White (1999), "Data-snooping, technical trading rule performance, and the bootstrap", *Journal of Finance* 54(5):1647–1691, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:5:p:1647-1691). Abstract only; the PDFs did not parse.
    - They extend Brock et al.'s 26 rules to a much larger universe and apply White's Reality Check on 100 years of DJIA data.
    - Out-of-sample 1987–1996 result: search excerpts say the rules lose their predictive power after the mid-1980s. **The exact p-values are UNVERIFIED.**
  - Park and Irwin (2007), "What do we know about the profitability of technical analysis?", *Journal of Economic Surveys* 21(4):786–826, peer-reviewed survey. [IDEAS](https://ideas.repec.org/a/bla/jecsur/v21y2007i4p786-826.html). Abstract only.
    - Of 95 modern studies, 56 positive, 20 negative and 19 mixed.
    - Early studies found profits in FX and futures, not stocks.
    - Modern studies found profits "at least until the early 1990s".
    - Most studies suffer from data snooping, ex post rule selection, and poor handling of risk and costs.
- **Post-publication and out-of-sample evidence:**
  - Hsu and Kuan (2005), *Journal of Financial Econometrics* 3(4):606–628, peer-reviewed, [IDEAS](https://ideas.repec.org/a/oup/jfinec/v3y2005i4p606-628.html), abstract only. They apply the Reality Check and Hansen's SPA test to the DJIA, S&P 500, NASDAQ Composite and Russell 2000.
    - No significantly profitable rules in the "mature" DJIA and S&P 500.
    - Significant rules in the "young" NASDAQ and Russell 2000, which beat buy-and-hold after costs in most in- and out-of-sample periods.
    - Sample periods are UNVERIFIED.
  - Shynkevich (2012), *Journal of Banking & Finance* 36(1):193–208, peer-reviewed, [EconPapers](https://econpapers.repec.org/RePEc:eee:jbfina:v:36:y:2012:i:1:p:193-208), abstract only. Tech-sector and small-cap portfolios, 1995–2010.
    - In the first half, rules were predictive after the data-snooping adjustment and some were profitable after small-to-moderate costs.
    - In the second half, no portfolio beat buy-and-hold.
  - Bajgrowicz and Scaillet (2012), "Technical trading revisited: False discoveries, persistence tests, and transaction costs", *JFE* 106(3):473–491, peer-reviewed, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v106y2012i3p473-491.html), abstract only. DJIA 1897–2011, using the false discovery rate.
    - An investor "would never have been able to select ex ante" the future best rules.
    - Even in-sample, performance is "completely offset" by low transaction costs.
  - Taylor (2014), "The rise and fall of technical trading rule success", *Journal of Banking & Finance* 40:286–302, peer-reviewed, [IDEAS](https://ideas.repec.org/a/eee/jbfina/v40y2014icp286-302.html), abstract only. Momentum-type rules on DJIA members, 1928–2012.
    - Profits are concentrated in the mid-1960s to mid-1980s, and they need short selling.
- **Bollinger Bands and envelopes specifically:**
  - Leung and Chong (2003), "An empirical comparison of moving average envelopes and Bollinger Bands", *Applied Economics Letters* 10(6):339–341, peer-reviewed (short letter). [EconPapers](https://econpapers.repec.org/RePEc:taf:apeclt:v:10:y:2003:i:6:p:339-341), abstract only.
    - Bollinger Bands do not outperform moving-average envelopes.
    - Market, sample and costs are UNVERIFIED.
  - Lento, Gradojevic, Wright (2007), "Investment information content in Bollinger Bands?", *Applied Financial Economics Letters* 3(4):263–267, peer-reviewed (short letter). [IDEAS](https://ideas.repec.org/a/taf/raflxx/v3y2007i4p263-267.html), abstract only.
    - After costs, the bands are "consistently unable to earn profits in excess of buy-and-hold".
    - Profitability improves with a contrarian approach.
    - Markets and sample are UNVERIFIED. A secondary mirror says the DJIA and FX.
  - Leeds (2013), "Bollinger Bands Thirty Years Later", [arXiv 1212.4890](https://ar5iv.arxiv.org/html/1212.4890). Preprint, partly read.
    - Contrarian band trades on the S&P 500 / Nikkei log price *ratio* (a pairs trade, not a single index), 2003–2011.
    - No costs. Mixed year-by-year results.
    - It proves a trade's return is non-negative only if its duration is at most the window length. Losing trades ran longer (20.5 days vs 8.6 for winners in 2004).
  - PRACTITIONER: EdgeTools on TradingView, "Buy the Panic: What 20 Million Bollinger Tests Found" ([page](https://www.tradingview.com/chart/ES1!/FwfqO55g-Buy-the-Panic-What-20-Million-Bollinger-Tests-Found/), read; the year is not shown and it promotes a paid indicator).
    - 14 liquid ETFs, about 20 years of daily data, about 19.8 million rule variants, with a Bonferroni correction.
    - The author reports a long lower-band "penetration" edge of +1.22 percentage points, against 0.10–0.15 pp round-trip costs.
    - Squeeze-breakout and middle-band-cross variants had zero significant results.
    - Caveats: fills are assumed at the signal bar's close, and holding periods run up to 252 days, where the "edge" grows. The baseline it is measured against is unclear, so part of it may be ordinary equity drift (my reading).
    - A search-engine summary of the same page gave different numbers (a −0.10 pp long edge). The page I opened says +1.22. **Conflicting.**
  - Jashnani, "Analysis of the Bollinger bands and Ornstein-Uhlenbeck model mean reversion trading strategy in S&P 500 equities", SSRN 5713082. **UNVERIFIED** (SSRN returned 403). Per the search excerpt it is single stocks, 2010–2024, gross of costs.
- **Fund launched:** None found.
- **Verdict:**
  - Simple MA and range-break rules on the major US indices: **DEAD**. They were profitable before the mid-1980s and are not significant after data-snooping corrections and costs.
  - Bollinger and envelope fades: **CONTESTED**. The academic evidence is two short letters plus non-peer-reviewed tests, with no post-2010 peer-reviewed test on US index ETFs with costs.
- **State variables:** Market maturity and liquidity (younger or smaller markets show more; Hsu-Kuan, Shynkevich). Era (the mid-1960s to mid-1980s were best; Taylor). Ability to short (Taylor). Transaction costs (Bajgrowicz-Scaillet).
- **Data and frictions:** Daily OHLC is enough. The main friction is statistical: how many band lengths and widths are tried. The literature above shows the result depends on correcting for that.

**3. Practitioner short-term rules on index ETFs (2-period RSI, IBS, close below the band)**
- **Canonical sources (all PRACTITIONER):**
  - Connors and Alvarez, *Short Term Trading Strategies That Work*, TradingMarkets, 2008 (some listings say 2009). The book exists per bookseller records ([AbeBooks listing](https://www.abebooks.com/Short-Term-Trading-Strategies-Work-Larry/31620720826/bd), search results only). **I did not open the book.** Per a search excerpt, its SPY tests cover Jan 1993 to Dec 2007; UNVERIFIED.
  - Pagonidis, "The IBS Effect: Mean Reversion in Equity ETFs", NAAIM, 2013. A PDF exists at [naaim.org](https://www.naaim.org/wp-content/uploads/2014/04/00V_Alexander_Pagonidis_The-IBS-Effect-Mean-Reversion-in-Equity-ETFs-1.pdf), but it did not parse, so I read it only via [Kinlay's summary](https://jonathankinlay.com/?p=2199).
    - IBS = (Close − Low) / (High − Low).
    - The average next-day return was +0.35% after IBS < 0.2 and −0.13% after IBS > 0.8.
    - The effect was stronger with high volatility and wide ranges, and in US index ETFs it showed only on high-volume days. It was strongest from Monday's close to Tuesday's close.
- **Mechanism claimed:** Overreaction within the day, corrected the next day. This is essentially liquidity provision at the daily horizon (see the 11-21 entry 5).
- **Independent re-tests after publication:**
  - CXO Advisory (LeCompte, 19 Mar 2009), [page](https://www.cxoadvisory.com/technical-trading/out-of-sample-tests-of-bullish-regime-2-day-rsi-signals). PRACTITIONER, independent. TradingMarkets' 2-day RSI rules, which are not the book's exact rules, tested on trades from Jan 2007 to Mar 2009, after a rule-selection period ending in 2006. No costs.
    - **XLK:** 24 trades, 70% winners, +0.25% average per trade, worst trade −13.4%. Costs above 0.25% a round trip erase the profit.
    - **SPY:** 12 trades, all in 2007, 83% winners, +0.69% average per trade, worst trade −7.7%.
    - Verdict: "limited" and "mixed", with possible data-snooping bias.
  - Kinlay (blog, posted 2 Jul 2019, data to May 2016), [page](https://jonathankinlay.com/?p=2199). PRACTITIONER, independent.
    - SPY IBS rule, 1999–2016, buying and selling at the close: about 13% CAGR with no costs.
    - Returns shrank and were negative in 2015 and 2016 to date.
    - A bootstrap of SPY's last 100 trades fell below the 95% band but stayed inside the 99% band.
    - A QQQ variant with costs ($0.005 a share commission plus $0.02 a share slippage) was "distinctly less encouraging".
  - Pandey and Joshi (2023), "Using Internal Bar Strength as a Key Indicator for Trading Country ETFs", [arXiv 2306.12434](https://arxiv.org/abs/2306.12434v1). Preprint, abstract only. About 10 years of country ETFs, entry at the close and exit at the next close, costs not mentioned, no numbers on the abstract page.
  - Johnson (Trading Time Machine Substack, 4 Mar 2026), [page](https://backtest.substack.com/p/the-2-period-rsi-a-simple-system). PRACTITIONER.
    - RSI(2) < 10 above the 200-day MA on Nasdaq-100 *stocks*, Dec 2006 to 2025.
    - 64% winners, average win +2.33%, average loss −3.02%, max drawdown 29%.
    - No costs, possible survivorship bias, no out-of-sample split. Single stocks, so not testable here yet.
  - Backtrex (run 2 Oct 2026), [page](https://backtrex.com/en/backtests/connors-rsi-2-sp-500). PRACTITIONER vendor.
    - StockCharts' RSI(2) version, long *and short*, on an S&P 500 CFD, Oct 2016 to Oct 2026, with 0.02% commission a side.
    - 73 trades, 71% winners, but +1.7% CAGR against +13.5% for buy-and-hold, and a −21.5% drawdown.
    - It includes short trades, so it is not the lab's long-only setting.
- **No peer-reviewed post-publication test of RSI(2) or IBS on index ETFs was found.**
- **Fund launched:** None found.
- **Verdict: CONTESTED.** The only evidence is practitioner backtests. The independent post-publication checks are small (12 to 24 trades) or show decay after about 2013, and costs and same-close fills matter a great deal.
- **State variables (claimed):** High volatility, wide daily range, high volume (Pagonidis via Kinlay). Day of week (Monday to Tuesday). Trend filter (price above its 200-day MA, used in most RSI versions).
- **Data and frictions:**
  - Daily OHLC is enough to compute the signals.
  - Most published tests buy at the signal day's close, which an auction-only account cannot do if the signal needs the final print.
  - The tests rarely include the bid-ask spread.

**4. Win rate versus payoff (high win rate, rare large loss)**
- **Arithmetic (not from a paper):** The expected return per trade is p × (average win) − (1 − p) × (average loss).
  - At a 97% win rate with a +1% average win, one loss of about −32% per 33 trades erases the edge.
  - With small samples the win rate itself is uncertain. Ten wins in 12 trades (CXO's SPY test) has a 95% Wilson interval of roughly 55% to 95% (my calculation).
- **Documented cases:**
  - **XIV (VelocityShares Daily Inverse VIX Short-Term ETN), 5 Feb 2018.** [BIS Quarterly Review, March 2018](https://www.bis.org/publ/qtrpdf/r_qt1803t.htm), read.
    - The VIX rose 20 points while the S&P 500 fell 4%, the largest daily VIX rise since 1987.
    - XIV "fell 84% and the product was subsequently terminated". The termination trigger was a loss of 80% or more from the prior day's indicative close.
    - Mechanism: leveraged and inverse VIX products all bought VIX futures in the last hour (volume of 115,862 contracts in one minute at 16:08), creating a feedback loop.
    - Select leveraged and inverse VIX ETPs held about $4bn at end-2017. The BIS calls low-vol bets "collecting pennies in front of a steamroller".
  - Augustin, Cheng, Van den Bergen (2021), "Volmageddon and the Failure of Short Volatility Products", *Financial Analysts Journal* (Q3 2021), peer-reviewed, [CFA page](https://rpc.cfainstitute.org/en/research/financial-analysts-journal/2021/volmageddon-failure-short-volatility-products), summary only. Short-vol ETPs (XIV, SVXY) lost more than 90% in one day through rebalancing feedback.
  - Lo (2001), "Risk Management for Hedge Funds: Introduction and Overview", *FAJ* 57(6):16–33, peer-reviewed, [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v57y2001i6p16-33.html), abstract only; the PDF did not parse. It includes a hypothetical fund, "Capital Decimation Partners", that sells leveraged out-of-the-money S&P 500 puts.
    - Per [Hamilton, Econbrowser, 20 Nov 2005](https://econbrowser.com/?p=8515): over 1992–1999 it returned 41% a year compounded and was positive every year, against 16% for the S&P 500, despite a small chance of huge loss.
    - Lo's own table (monthly statistics) is UNVERIFIED.
  - Duarte, Longstaff, Yu (2007), "Risk and return in fixed-income arbitrage: Nickels in front of a steamroller?", *Review of Financial Studies* 20(3):769–811, peer-reviewed, [IDEAS](https://ideas.repec.org/a/oup/rfinst/v20y2007i3p769-811..html), abstract only.
    - **This conflicts with the steamroller label.** Strategies needing more "intellectual capital" earn significant alphas after fees, and many fixed-income arbitrage strategies have *positively* skewed returns.
    - Which strategies were negatively skewed, and the sample period, are UNVERIFIED.
  - Reversal and liquidity provision lose when volatility jumps:
    - Drechsler, Moreira, Savov, "Liquidity and Volatility" (NBER w27959, 2020), working paper, [IDEAS](https://ideas.repec.org/p/nbr/nberwo/27959.html), abstract only. Short-term reversal portfolios have large *negative* betas to volatility shocks. That risk explains their average return, and why the VIX predicts it.
    - Khandani and Lo, "What happened to the quants in August 2007?" (NBER w14465; published in the *Journal of Financial Markets* 2011 per the NBER page), [NBER](https://www.nber.org/papers/w14465), abstract only. A simple market-making (contrarian) strategy was significantly negative in the week of 6 Aug 2007 and positive before and after.
  - CXO's XLK RSI(2) test (topic 3): 70% winners, but the worst trade (−13.4%) was more than 50 times the average trade (+0.25%).
- **Verdict:** Not an effect, so no verdict. The literature is consistent that strategies paid for providing liquidity or selling insurance show many small gains and occasional large losses, concentrated when volatility jumps. **The exception is Duarte et al.**, who find positive skew for many fixed-income arbitrage strategies.
- **State variables:** Volatility shocks (Drechsler et al.). Crowding or concentration in the hedging trade (BIS, Augustin et al.). Leverage.

**5. State variables for index-level reversal (summary across sources)**
- **VIX / implied variance (strengthens reversal):**
  - Nagel 2012 (11-21 file) for industry-level reversal.
  - Jones-Pyun-Wang for daily S&P 500 and SPY reversal (UNVERIFIED).
  - Drechsler-Moreira-Savov: the higher expected return is pay for volatility risk, so losses arrive as volatility rises further.
- **Trading volume (weakens autocorrelation; conflicting practitioner claim):**
  - Campbell, Grossman, Wang (1993), "Trading volume and serial correlation in stock returns", *Quarterly Journal of Economics* 108(4):905–939, peer-reviewed, [NBER w4193](https://www.nber.org/papers/w4193), abstract only.
    - Daily index autocorrelations are lower (more negative) on high-volume days.
    - A price drop on high volume is more likely to raise expected returns, which predicts reversal.
    - Sample period UNVERIFIED (pre-1993).
  - Pagonidis (via Kinlay) agrees for IBS: it works only on high-volume days.
- **Dealer gamma sign:**
  - Positive gamma goes with reversal and negative gamma with momentum, intraday: Barbon and Buraschi, "Gamma Fragility" (working paper, last revised 19 Mar 2021, [author page](https://abarbon.com/papers/gamma-fragility), abstract only). The effect is stronger in illiquid stocks.
  - At the daily horizon, hedging-driven momentum partly reverses over the next days (Baltussen-Da-Lammers-Martens 2021, 11-21 file).
  - Counter-evidence: 0DTE gamma does not propagate volatility (Dim-Eraker-Vilkov).
  - A Nov 2026 SSRN paper (Mathurawale and Sharma, SSRN 7718000) reportedly finds the gamma level predicts the size but not the direction of next-day S&P 500 moves. **UNVERIFIED** (SSRN returned 403).
  - Not testable here yet (needs options open interest).
- **Indexing level:** More index-product ownership means more negative dependence (Baltussen et al.).
- **Crisis periods:** Reversal returns spike in crises (Nagel 2012: 2007–09). But the strategy also takes its worst losses at the onset of volatility shocks (Khandani-Lo August 2007; Drechsler et al.).
- **Microstructure:** Bid-ask bounce and stale prices inflate measured negative lag-1 autocorrelation without a tradable signal (Portnaya 2026).

---

## Could not verify (open these before relying on them)
- The full text of Baltussen, van Bekkum, Da (2019): the t-statistics, the exact MAC(q) formula, and the 0.63/0.67 Sharpe and its qualifier.
- Sullivan, Timmermann, White (1999): the out-of-sample 1987–1996 p-values.
- Jones, Pyun, Wang (2016 draft): all findings.
- Baule, Schlie, Zhou (2025): all findings.
- Mathurawale and Sharma (SSRN 7718000) and Jashnani (SSRN 5713082): SSRN blocked.
- The Pagonidis (2013) original numbers: seen only through Kinlay.
- The Connors and Alvarez (2008) book: not opened, and its in-sample period comes from a search excerpt only.
- Leung and Chong (2003) and Lento et al. (2007): data, markets and cost levels.
- Lo (2001) Capital Decimation Partners table.
- The NYSE closing-auction order cutoff time.

Saved PDFs that did not parse (for a later run with a working PDF reader) are in `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`:
- `webfetch-1795924440842-1ql9vl.pdf`: Baltussen et al., nd.edu.
- `webfetch-1795924454981-zxs2x4.pdf`: Baltussen et al., EUR accepted manuscript.
- `webfetch-1795924597584-3fjguo.pdf`: Sullivan-Timmermann-White.
- `webfetch-1795924504076-qohgf2.pdf`: Baule et al.
- `webfetch-1795924859789-vs394i.pdf`: Jones-Pyun-Wang.
- `webfetch-1795924726025-xk7src.pdf`: Pagonidis.
- `webfetch-1795924804290-av804z.pdf`: Lo 2001.
- `webfetch-1795924547798-kaxjs6.pdf`: Barbon-Buraschi.
