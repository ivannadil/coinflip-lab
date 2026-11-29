# Literature map: who moves first among the lab's funds, and why (industries, linked industries, large vs small, stocks vs credit, commodities, US vs foreign hours)

_Compiled 2026-11-29 by the literature scout for slate 3. It builds on `2026-11-29-regime-variables-volatility-credit-dispersion.md` (entries 3-4: stocks lead corporate bonds at bond level; no Treasury-to-stock lead found) and `2026-11-28-intraday-rules-that-trade-often.md` (E-mini leads SPY in milliseconds; SPY/IVV twins; HFT synchronises prices). It does not repeat them. I did not open anything in `research/reports/` or `research/audits/` and looked at no backtest result or price file._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title (IDEAS, EconPapers, NBER, arXiv, a journal, author or firm page). **No PDF rendered in this run**, so for peer-reviewed papers I read **abstracts only**. One practitioner page (CXO) was read in full.
- "(search summary)" means the content came from a search-engine summary of a page I did not open: **UNVERIFIED**.
- **PRACTITIONER** marks a firm or blog analysis.
- Words used: a **lead-lag** effect means one series' past return predicts another's future return. **NAV** is a fund's net asset value, computed from the prices of what it holds; the fund's **price** is what it trades at on the exchange. **Synchronised hours** are the hours when a foreign fund's home market and the US market are both open.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **Every lead-lag effect in this file was found at monthly or weekly horizons in portfolios of stocks, or at tick scale in futures. None was tested on these 21 ETF prices at minutes to days**, except one practitioner check of HYG/LQD against SPY (most correlations peak at lag zero).
2. **The lead-lag effects that survive re-testing are small and die at moderate costs.** Large-leads-small portfolio lead-lag still exists in most of seven developed markets, but abnormal returns are insignificant once one-way costs exceed 40 bp (Gruener and Finke 2018). At tick scale the leader predicts the lagger's next quote change about 60% of the time, but a market-order strategy cannot profit after the spread (Huth and Abergel 2014).
3. **The headline industry-leads-market result weakened in its re-test.** With 1946-2013 data and 48 industries, only 1 to 7 industries predict the market, depending on the significance level and model, and the original 34-industry result is less significant after data revisions (Tse 2015). A random-forest re-test finds out-of-sample power again (Ciner 2019).
4. **Oil leading stocks fails in the comprehensive re-test.** The Driesprong-Jacobsen-Maat variable has an in-sample t of −1.47 and an out-of-sample R² of −0.12% in Goyal-Welch-Zafirov (2024).
5. **For bond and foreign funds the lag sits in the NAV or the home market, not necessarily in the ETF price.** Bond ETF returns predict their own NAV returns and the underlying bonds (Hao et al., search summary). Country ETFs trading while their home market is closed respond to the S&P 500 more strongly than the home index later does (Levy and Lieberman 2013). A test on the lab's fund prices therefore measures something different from the bond-level or index-level papers.
6. **The US leads foreign markets at a monthly horizon, out of sample to 2010, mostly in recessions** (Rapach, Strauss and Zhou 2013). No post-publication test was found.
7. **The lab lacks the series that several of these papers use:** oil, industrial metals and the dollar (downloads, for example FRED daily WTI and broad dollar index), fund NAV histories, foreign index closes or exchange rates, and industry portfolios finer than the nine sector SPDRs (Ken French's industry files, a download).

---

## Per-topic entries

### 1. Industries leading the market (Hong, Torous and Valkanov 2007) and its re-tests

- **Hong, Torous, Valkanov (2007), "Do industries lead stock markets?"**, *Journal of Financial Economics* 83(2):367-396. Peer-reviewed. Opened the [EconPapers JFE record](https://econpapers.repec.org/RePEc:eee:jfinec:v:83:y:2007:i:2:p:367-396) (no abstract) and the [EconPapers record of the 2002 UCLA working paper](https://econpapers.repec.org/RePEc:cdl:anderf:qt6x49x543) (abstract). Abstract only.
  - **Question:** does gradual diffusion of information across markets make industry returns predict the market?
  - **Data:** 34 industry portfolios and the market index (US); the published version adds the eight largest non-US markets (search summary). Monthly.
  - **Result:** retail, services, commercial real estate, metals and petroleum lead the market by **up to two months**. The market leads only a few industries. An industry's lead tracks its ability to forecast economic activity (industrial production growth).
  - **Mechanism:** investors who specialise in the market respond with a delay to industry news about fundamentals.
  - **Costs, t-statistics, sample dates:** not on the opened pages.
- **Tse (2015), "Do industries lead stock markets? A reexamination"**, *Journal of Empirical Finance* 34:195-203, doi 10.1016/j.jempfin.2015.10.003. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/empfin/v34y2015icp195-203.html). Abstract only.
  - 1946-2013, 48 industries, monthly. **Only 1 to 7 industries** have significant predictive ability, depending on the 10% or 5% level and the model. Some evidence runs the other way, from the market to industries. The market predicts economic growth better than industries do. With the original 34 industries and 1946-2002, results are **less significant after data revisions**. The author reads the results as consistent with efficient markets.
- **Ciner (2019), "Do industry returns predict the stock market? A reprise using the random forest"**, *Quarterly Review of Economics and Finance* 72:152-158, doi 10.1016/j.qref.2018.11.001. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:quaeco:v:72:y:2019:i:c:p:152-158). Abstract only.
  - With a random forest (linear and nonlinear), industry returns have **significant out-of-sample** power for the market return, and industries lead one another. Sample and out-of-sample window not on the page.
- **Rapach, Strauss, Tu, Zhou (2019), "Industry Return Predictability: A Machine Learning Approach"**, *Journal of Financial Data Science* 1(3):9-28, doi 10.3905/jfds.2019.1.3.009. Peer-reviewed. Opened the [WUSTL record](https://profiles.wustl.edu/en/publications/industry-return-predictability-a-machine-learning-approach/). Abstract only.
  - Lagged industry returns predict other industries' returns, after controls for post-selection inference and multiple testing. **Financial and commodity- and material-producing industries** have the widest predictive reach. A **long-short** industry-rotation portfolio earns an annualised alpha **above 8%** against leading factor models and does well in downturns, including the Great Recession. Data and sample not on the page; a related working paper uses 30 Ken French industries, 1960-2014, with adaptive LASSO (search summary, UNVERIFIED).
- **Mapping to the lab:** the nine SPDRs are coarse. HTV's leaders map loosely to XLF (financials), XLE (petroleum), XLB (metals) and XLY (retail); commercial real estate has no fund among the 21. Nine series give little power for a cross-industry regression (the 11-28 reversal file makes the same point).
- **Own sample vs after:** strong in HTV's sample; weak in Tse's extended sample (to 2013); back with a nonlinear method (Ciner). No test on sector ETFs found (UNVERIFIED as a negative).
- **Fund launched:** none found.
- **Verdict: CONTESTED.** Linear re-test finds 1-7 of 48 industries; nonlinear and LASSO re-tests find out-of-sample power, but long-short and monthly.
- **State variables:** recessions and downturns (Rapach et al. 2019); industries tied to economic activity (HTV); data vintage (Tse: revisions weaken it).
- **Horizon and size:** one to two months; no net-of-cost figure in any opened source.

### 2. Customer-supplier and economically linked industries (Menzly and Ozbas 2010; Cohen and Frazzini 2008)

- **Menzly, Ozbas (2010), "Market Segmentation and Cross-predictability of Returns"**, *Journal of Finance* 65(4):1555-1580, doi 10.1111/j.1540-6261.2010.01578.x. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1555-1580.html). Abstract only.
  - Stocks in economically related **supplier and customer industries** cross-predict each other's returns. The cross-predictability **declines with the number of informed investors** (analyst coverage, institutional ownership). Institutional holdings change the way the model's informed investors would trade.
  - **Mechanism:** investor specialisation and market segmentation slow the diffusion of value-relevant information.
  - **Sample:** 1963-2006 per an EconBiz tag (search summary, UNVERIFIED). Monthly. Magnitudes and costs not on the page.
- **Cohen, Frazzini (2008), "Economic Links and Predictable Returns"**, *Journal of Finance* 63(4):1977-2011, doi 10.1111/j.1540-6261.2008.01379.x. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/bla/jfinan/v63y2008i4p1977-2011.html). Abstract only.
  - Firm level, principal-customer links. News about a customer reaches the supplier's price late. A **long-short** "customer momentum" strategy earns monthly alphas **above 150 bp**. Attention constraints are the mechanism.
- **Pinchuk (2023), "Customer Momentum"**, [arXiv 2301.11394](https://arxiv.org/abs/2301.11394), preprint (q-fin). Opened the abstract page.
  - Replicates Cohen-Frazzini: long-short decile **122 bp a month equal-weighted (t > 4) and 106 bp value-weighted (t > 2.8)** against Fama-French models. Partly driven by small-large lead-lag. **In the post-discovery sample the effect is smaller and loses significance.** The post-discovery window is not defined on the page.
- **At the sector-fund level:** each SPDR aggregates many industries, so most customer-supplier links fall *inside* one fund. I found no test of linked-industry cross-predictability on sector ETFs or on the nine SPDR sectors (UNVERIFIED as a negative).
- **Verdict: WEAKENED** (firm level, post-discovery decay; declines with informed investors). **Untested** at sector-fund level.
- **State variables:** analyst coverage and institutional ownership (less predictability when high); attention.
- **Data:** BEA input-output tables to define links between sectors (download); firm-level customer data (Compustat segments) is not available to the lab.
- **Horizon:** one month.

### 3. Large stocks leading small (Lo and MacKinlay 1990) and SPY leading IWM inside the day

- **Lo, MacKinlay (1990), "When Are Contrarian Profits Due to Stock Market Overreaction?"**, *Review of Financial Studies* 3(2):175-205 (the MIT page prints 3(1), 175-206). Peer-reviewed. Opened [Lo's MIT page](https://web.mit.edu/Alo/www/Papers/lo-mackinlay-90b.html). Abstract only.
  - Weekly portfolio returns are strongly positively autocorrelated because of cross-autocorrelations; **"returns of large stocks lead those of smaller stocks"**. Sample not on the page.
- **Hou (2007), "Industry Information Diffusion and the Lead-lag Effect in Stock Returns"**, *RFS* 20(4):1113-1138, doi 10.1093/rfs/hhm003. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/oup/rfinst/v20y2007i4p1113-1138.html). Abstract only.
  - The big-to-small lead-lag is **mainly within industries**, driven by **slow adjustment to negative news**, stronger in small, less competitive and neglected industries, and tied to small firms' drift after big firms' earnings releases.
- **Chordia, Sarkar, Subrahmanyam (2011), "Liquidity Dynamics and Cross-Autocorrelations"**, *JFQA* 46(3):709-736. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/cup/jfinqa/v46y2011i03p709-736_00.html). Abstract only.
  - Informed trading passes from large to small stocks with a lag. The lead-lag **rises with lagged large-stock illiquidity**, is stronger when large-stock spreads are wide, and is **stronger before macro announcements and weaker after**. Sample and frequency not on the page (the NY Fed SR 303 version is described as daily in a search summary, UNVERIFIED).
- **Gruener, Finke (2018), "Lead-Lag Relationships in International Stock Markets Revisited: Are They Exploitable?"**, *International Journal of Financial Research* 9(1):8-30, doi 10.5430/ijfr.v9n1p8. Peer-reviewed, low-tier open-access journal. Opened the [IDEAS record](https://ideas.repec.org/a/jfr/ijfr11/v9y2018i1p8-30.html). Abstract only.
  - Portfolios sorted by size, analyst coverage and institutional ownership in seven developed markets. Lead-lag **continues to exist in most countries**. A simple strategy earns significant abnormal returns in several markets, but they **become insignificant at one-way costs above 40 bp**. Sample and horizon not on the page.
- **Huth, Abergel (2014), "High Frequency Lead/lag Relationships - Empirical facts"**, *Journal of Empirical Finance* 26:41-58 (journal details per a citing reference, search summary); preprint [arXiv 1111.7103](https://www.arxiv.org/abs/1111.7103v1), opened. Abstract only.
  - Tick data. The most liquid assets lead; cross-correlations are strongly asymmetric for futures against stocks; the lead varies inside the day and around macro announcements and the US open. About **60% accuracy** forecasting the lagger's next mid-quote change from the leader, but **a naive market-order strategy cannot profit because of the spread**.
- **SPY leading IWM inside the day today:** I found **no study** of SPY-IWM or E-mini S&P against Russell 2000 lead-lag at one minute or more (UNVERIFIED as a negative; two searches). What the opened evidence implies: price discovery runs through futures in milliseconds (Hasbrouck 2003; Budish et al. 2015, earlier file), and HFT synchronises related prices (Gerig 2012, earlier file). Any slow adjustment of small stocks would show in IWM's NAV, while IWM's price is arbitraged against futures. That last sentence is my inference.
- **Verdict:** large-leads-small in stock portfolios: **ALIVE but not exploitable after moderate costs** (Gruener-Finke). SPY-to-IWM at minutes on ETF prices: **no evidence either way**; the high-frequency papers point to a lag measured in milliseconds to ticks.
- **State variables:** large-stock illiquidity and wide spreads; the hours before macro announcements; bad news; neglected industries; costs.
- **Data:** SPY and IWM minute bars (have, from 2016); daily IWM from 2000. IWM NAV or Russell 2000 index values would separate a price lag from a NAV lag (download).

### 4. Stocks leading credit funds (HYG, LQD), and price against NAV

- **Tolikas (2018), "The lead-lag relation between the stock and the bond markets"**, *European Journal of Finance* 24(10):849-866. Peer-reviewed. Opened the [White Rose record](https://eprints.whiterose.ac.uk/id/eprint/196228) (this upgrades the regime note's snippet to an opened abstract). Daily returns: **stocks lead high-yield bond returns but not investment-grade**; stocks signal defaults earlier than bonds. Sample not on the page.
- **CFA Institute digest (Szudejko, June 2014), "What Does the Corporate Bond Market Know?"**, doi 10.2469/dig.v44.n6.22. Opened the [digest](https://rpc.cfainstitute.org/research/cfa-digest/2014/06/what-does-the-corporate-bond-market-know-digest-summary). **The original authors and journal are not named on the page (UNVERIFIED attribution).**
  - TRACE trades, 675 firms, July 2002-December 2008. **High-yield bond returns predict the same firms' stock returns** one month ahead; investment-grade bonds do not. A bottom-decile monthly abnormal bond return is followed by a **−1.42%** abnormal stock return (significant), −2.47% for firms whose stock had risen. Attributed to slow equity reaction to bad news and short-sale limits. This runs against "stocks lead bonds" and conflicts with Tolikas.
- **CXO Advisory (LeCompte), "Bond and Stock ETFs Lead-lag", 26 Apr 2018. PRACTITIONER.** Opened the [page](https://www.cxoadvisory.com/equity-premium/bond-and-stock-etfs-lead-lag/), read in full.
  - HYG, LQD and SPY, dividend-adjusted, **mid-April 2007 to March 2018**, daily, weekly and monthly lags (up to 21 days, 13 weeks, 6 months).
  - Most relations are **"unexploitably coincident"**, peaking at lag zero. Two leads flagged: SPY leading LQD by one week, and LQD leading SPY by one month (judged the more reliable after a split at October 2012).
  - Timing test (hold SPY when last month's LQD return is above 0% or above −1%, else cash; 0.1% switching cost; cash earns zero): net CAGR **8.6% and 11.1%** against 7.3% for SPY; maximum drawdown **−21% and −22%** against −51%; 66 and 32 switches. The gain comes from a left-tail effect, mostly **2008-2009**.
  - Cautions stated: mostly in-sample, short sample with one dominating crash, data snooping across pairs, frequencies and thresholds, dividend cycles.
- **Hao, Kim, Sul, Wang, "Underlying Bond Return Predictability by ETF Returns"**, SSRN working paper (Dec 2019; posted May 2020). **Search summary only, UNVERIFIED.** Bond ETF returns predict their own NAV returns and the underlying bonds' monthly returns, more so for illiquid bonds; authorised participants carry the information.
- **Fund price against NAV (from earlier files and this pass):** bond ETF discounts in March 2020 closed within days (11-28 reversal file); NAV adjusts slowly to ETF prices when creation baskets cover few holdings (Shim and Todorov, BIS WP 975, earlier file). An ICE note says LQD price-NAV gaps take several days to correct against about one day for an equity ETF (search summary, UNVERIFIED).
- **Verdict:** stocks leading HY bonds at bond level: **ALIVE** (Downing et al., Tolikas). On HYG/LQD *prices* against SPY: **CONTESTED**, one in-sample practitioner test with most correlations at lag zero and a monthly LQD-leads-SPY tail effect driven by one crash. Fund price leading its NAV: **ALIVE** (several sources), which means the bond-level lag is likely absorbed in the ETF price (my inference).
- **State variables:** credit quality (HY yes, IG no); bad news; market crashes (2008-09); bond illiquidity; dealer constraints.
- **Data:** HYG (from 2007) and LQD (from 2002) daily and minute bars (have); NAV histories (download) to test price against NAV.
- **Horizon:** daily for bond-level papers; one week to one month for the ETF practitioner test.

### 5. Oil, metals, gold, the dollar and Treasuries leading stocks or sectors

- **Driesprong, Jacobsen, Maat (2008), "Striking oil: Another puzzle?"**, *JFE* 89(2):307-327. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v89y2008i2p307-327.html). Abstract only.
  - Oil price changes predict stock market returns **worldwide**, developed and emerging; rises in oil **lower** future returns; they also predict negative excess returns, so not a risk premium. The monthly relation **strengthens when lags of several trading days are introduced**, read as delayed reaction. Sample and size not on the page (the 2003 working paper reports 12 of 18 developed markets, search summary).
- **Re-test:** Goyal, Welch, Zafirov (2024), *RFS* 37(11):3490-3557, table on [Ivo Welch's page](https://www.ivo-welch.org/home/card-eqpredict.html) (opened): row **DJM** (monthly), in-sample t **−1.47**, in-sample R² 0.29%, out-of-sample R² **−0.12%**. Fails both tests in the extended US sample.
- **Conflict:** Wang, Pan, Liu, Wu (2019), "Oil price increases and the predictability of equity premium", *Journal of Banking & Finance* 102:43-58, doi 10.1016/j.jbankfin.2019.03.009. **Search summary of the EconPapers abstract; page not opened (UNVERIFIED).** Oil price *increases*, not changes, predict returns in and out of sample, robust to subsample choice; channel through industrial production and discount rates.
- **Jacobsen, Marshall, Visaltanachoti (2019), "Stock Market Predictability and Industrial Metal Returns"**, *Management Science* 65(7):3026-3042, doi 10.1287/mnsc.2017.2933. **Search summary only (UNVERIFIED).** Copper and aluminium returns predict stock returns with a **sign that flips with the business cycle**: bad news in expansions, good news in recessions; a one-standard-deviation metal return predicts about −1.5% (expansion) and +0.5% (recession) monthly (search summary).
- **Gold and the dollar:** no opened source tests them as leaders of US stocks or sectors (UNVERIFIED as a negative).
- **Treasuries:** the regime note found no minutes-to-days lead. In GWZ's monthly table the T-bill rate (Campbell 1987) has out-of-sample R² **0.14%** (one asterisk) and the term spread 0.02% (not significant).
- **Verdict:** oil leading stocks: **DEAD** in the comprehensive monthly re-test (contested only by the "increases only" variant). Industrial metals: **ALIVE in-sample**, no post-publication test found. Gold, dollar: **no evidence found**. Treasuries leading stocks: **WEAKENED** (only the T-bill rate survives, weakly, monthly).
- **State variables:** the business cycle (metals sign flip); a lag of several trading days (oil).
- **Data:** the lab has no oil, metal or dollar series; XLE and XLB are stock funds, not commodity prices. Downloads would be needed (for example FRED daily WTI and the broad dollar index).

### 6. International funds (EFA, EEM): US hours against home-market hours

- **Rapach, Strauss, Zhou (2013), "International Stock Return Predictability: What Is the Role of the United States?"**, *Journal of Finance* 68(4):1633-1662, doi 10.1111/jofi.12041. Peer-reviewed. Opened the [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/11/international-stock-return-predictability-what-is-the-role-of-the-united-states-digest-summary) (the bibliographic details come from the EconPapers listing in search results).
  - Monthly, 11 industrialised countries, 1980-2010. Lagged US returns predict returns in **9 of 10** non-US countries; lagged foreign returns have little power for US returns. US shocks reach foreign prices with a lag; information frictions explain much of it. **Out-of-sample results are significant and concentrated in NBER recessions**, especially 2008-09. No coefficients on the page. The digest's author doubts persistence once the finding is known.
- **Levy, Lieberman (2013), "Overreaction of country ETFs to US market returns: Intraday vs. daily horizons and the role of synchronized trading"**, *Journal of Banking & Finance* 37(5):1412-1421, doi 10.1016/j.jbankfin.2012.03.024. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jbfina/v37y2013i5p1412-1421.html). Abstract only.
  - Intraday price formation of country ETFs. **In synchronised hours, ETF prices follow NAV returns. In non-synchronised hours, the S&P 500 dominates**, with an effect larger than the S&P 500's later effect on the foreign indices: an **overreaction** to US returns while foreign markets are closed. Sample, ETFs and whether the overreaction reverses are **not on the page**.
- **Jares, Lavin (2004), "Japan and Hong Kong Exchange-Traded Funds (ETFs): Discounts, Returns, and Trading Strategies"**, *Journal of Financial Services Research* 25(1):57-69, doi 10.1023/B:FINA.0000008665.55707.ab. **Search summary of the IDEAS record (UNVERIFIED).** Non-overlapping hours stop arbitrage; price-NAV deviations exist; current premium relates negatively to later performance, which allowed profitable rules in their sample.
- **Mechanism in plain terms:** EFA's holdings mostly close by late morning New York time and EEM's mostly before the US opens. Their US closing prices carry US-afternoon news that home markets price only the next day. The papers say the ETF price absorbs it at once (with possible overreaction), while NAV and home indices catch up later.
- **Verdict:** US leading foreign markets, monthly: **ALIVE** to 2010, recession-concentrated, no post-publication test found. Country-ETF overreaction in non-synchronised hours: **CONTESTED** (one peer-reviewed abstract; reversal not confirmed).
- **State variables:** recessions (RSZ); synchronised against non-synchronised hours (Levy-Lieberman); premium or discount size (Jares-Lavin).
- **Data:** EFA and EEM minute bars (have, from 2016) give the US-hours path; the European close at about 11:30 New York time splits EFA's day (time zones shift on daylight-saving weekends). Home-index closes, NAVs and exchange rates are downloads.

### 7. Sector-fund overnight moves leading index futures and VIX

- **Lee, Liao, Lee (2022), "Overnight returns of industry exchange-traded funds, investor sentiment, and futures market returns"**, *Journal of Futures Markets* 42(6):1114-1134, doi 10.1002/fut.22321. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/wly/jfutmk/v42y2022i6p1114-1134.html). Abstract only.
  - High overnight returns of industry ETFs go with sentiment-based trading. A sentiment measure built from the **co-movement of industry-ETF overnight returns Granger-causes VIX futures and stock index futures returns, not the reverse**, with significant out-of-sample predictive power. ETFs, sample and the sign of the prediction are not on the page.
- **Verdict: CONTESTED** (one paper, untested since). **Data:** overnight returns of the nine SPDRs from daily opens and closes (have, from late 1998); VIX futures are a download (the lab has the VIX index only).

---

## Own sample, after the sample, after publication

| Effect | Paper's sample | After | Fund launched |
|---|---|---|---|
| Industries lead market | US, to about 2002 (HTV) | 1-7 of 48 industries to 2013 (Tse); RF finds OOS power (Ciner) | None found |
| Customer momentum | to about 2004 (C-F) | Smaller and insignificant post-discovery (Pinchuk) | None found |
| Large leads small | weekly, older US data | Persists in 7 markets, not after 40 bp costs (Gruener-Finke) | None found |
| HYG/LQD vs SPY | 2007-2018 (CXO, in-sample) | — | — |
| Oil predicts stocks | to about 2003 (DJM) | Fails IS and OOS to early 2020s (GWZ) | None found |
| US leads foreign | 1980-2010 (RSZ) | No test found | None found |

## Conflicting findings

- Bonds and stocks: stocks lead high-yield bonds (Tolikas 2018) against high-yield bonds leading stocks after bad news (2014 digest).
- Industries: Tse (few industries, data revisions) against Ciner and Rapach et al. (out-of-sample power with nonlinear or LASSO methods).
- Oil: changes fail (GWZ) against increases work (Wang et al., unverified).

## Could not verify (open these before relying on them)

- HTV published abstract and international results; Menzly-Ozbas sample (1963-2006 tag); Chordia-Sarkar-Subrahmanyam frequency.
- The original authors and journal behind the 2014 CFA digest.
- Hao-Kim-Sul-Wang (SSRN); the ICE note on LQD correction speed.
- Wang-Pan-Liu-Wu (2019) and Jacobsen-Marshall-Visaltanachoti (2019) abstracts and magnitudes; Jares-Lavin findings.
- Whether Levy-Lieberman's overreaction reverses the next day, and their sample.
