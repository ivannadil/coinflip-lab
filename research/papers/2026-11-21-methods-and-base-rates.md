# Methods and base rates: overfitting statistics, decay after publication, retail outcomes, language-model look-ahead

_Compiled 2026-11-21 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; several numbers come from abstracts or index pages rather than full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

The sources for all 11 items are below. A few points rest on search-engine abstracts or news reports and are marked; where I could not open the source, I say so. The DSR, MinBTL, PBO and Arnott-Harvey-Markowitz items were read from the papers' full PDFs.

**1. PSR, DSR, MinBTL**
- **PSR(SR\*)** = Z[ (SR^ − SR\*)·sqrt(T−1) / sqrt(1 − g3·SR^ + ((g4−1)/4)·SR^2) ]. Z is the standard normal CDF, g3 is skewness and g4 is raw kurtosis (normal = 3). Sharpe ratios are not annualised.
- **DSR** is the PSR with SR\* replaced by SR0, the expected maximum Sharpe ratio under N trials:
  SR0 = sqrt(V[{SR_n}]) · ((1−γ)·Zinv[1 − 1/N] + γ·Zinv[1 − 1/(N·e)])
  where γ ≈ 0.5772 (Euler-Mascheroni) and e is Euler's number.
- **Inputs:** the selected strategy's SR^, T, g3 and g4; N independent trials (use PCA or clustering if trials are correlated); the variance of Sharpe ratios across trials.
- **Threshold:** the paper's example judges significance at the 95% level, so DSR ≥ 0.95. Its example strategy (SR 2.5, 5 years of daily data, skewness −3, kurtosis 10) fails at DSR ≈ 0.90. With N = 46 it would have reached 0.9505.
- **MinBTL (years)** ≈ ( ((1−γ)·Zinv[1−1/N] + γ·Zinv[1−1/(N·e)]) / E[maxN] )^2, which is below 2·ln(N)/E[maxN]^2.
  - With 5 years of data, at most 45 independent configurations, or an in-sample Sharpe of 1 is expected from noise. With 2 years, about 7.
  - The paper calls it "a necessary, non-sufficient condition."
- https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf ; https://carmamaths.org/jon/backtest.pdf

**2. PBO via CSCV (Bailey, Borwein, López de Prado, Zhu)**
1. Build a T×N matrix of P&L for all N configurations tried, with synchronous rows.
2. Split the rows into an even number S of equal blocks. Form all C(S, S/2) combinations; S = 16 gives 12,780.
3. For each combination, the chosen S/2 blocks are in-sample and the complement is out-of-sample. Pick the in-sample best configuration n\*.
4. Take n\*'s out-of-sample relative rank w = rank/(N+1) and compute the logit λ = ln(w/(1−w)).
5. PBO = share of combinations with λ ≤ 0, i.e. the in-sample winner falls below the out-of-sample median.
- **Reading it:** near 0 means the selection carries over. 0.5 or above means choosing the backtest winner does no better than random. The paper also reports performance degradation, probability of out-of-sample loss and stochastic dominance.
- https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf

**3. Multiple-testing hurdles**
- **Harvey, Liu & Zhu (RFS 2016):** a new factor needs t > 3.0, not 2.0. They conclude "most claimed research findings in financial economics are likely false." https://www.nber.org/papers/w20592
- **Harvey & Liu, "Backtesting" (JPM Fall 2015):**
  - The haircut is nonlinear: high Sharpe ratios are penalised mildly, marginal ones heavily. They call the flat 50% rule "a serious mistake."
  - Example: annualised SR 1.0 over 120 months, autocorrelation 0.1, 100 tests, average correlation 0.4. This gives 0.912 after autocorrelation correction and 0.438 after the BHY adjustment, a 52.0% haircut. Bonferroni and Holm are also given.
  - https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF
- **Chordia, Goyal & Saretto (RFS 2020), from 2 million+ random strategies:**
  - t thresholds are 3.84 for time-series and 3.38 for cross-sectional tests.
  - Without the correction, 45.3% of rejections would be false.
  - https://www.sfi.ch/en/publications/anomalies-and-false-rejections

**4. Post-publication decay**
- **McLean & Pontiff (JF 2016), 97 predictors:**
  - Returns are 26% lower out-of-sample and 58% lower after publication.
  - The 26% is an upper bound on data mining. About 32% is attributed to publication-informed trading.
  - https://www.gwern.net/doc/economics/2016-mclean.pdf
- **Jacobs & Müller (JFE 2020):** 241 anomalies in 39 markets. The US is the only country with a reliable post-publication decline. https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:1:p:213-230
- **Chen & Zimmermann (CFR 2022):** 319 characteristics. 98% of the 161 originally clear predictors reproduce with t > 1.96; reproduced vs original t-stats have slope 0.90 and R² 83%. https://www.federalreserve.gov/econres/feds/files/2021-037pap.pdf
- **Jensen, Kelly & Pedersen (JF 2023):** 153 factors in 93 countries. The replication rate is 82.4% (Bayesian; posterior SE 2.8%), and 75.6% under the Benjamini-Yekutieli correction. https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf
- **Hou, Xue & Zhang (RFS 2020):** 447 anomalies, value-weighted with NYSE breakpoints. 64% are insignificant at 5% and 85% at t < 3. https://www.nber.org/papers/w23394

**5. Backtest-to-live shortfall**
- **Wiecki, Campbell, Lent & Stauth (Quantopian 2016), 888 algorithms:**
  - Backtest Sharpe predicts out-of-sample Sharpe with R² < 0.025.
  - Volatility, drawdown and hedging features predict better.
  - More backtesting goes with a larger gap.
  - A machine-learning classifier reaches R² 0.17.
  - https://c.mql5.com/forextsd/forum/208/ (PDF of the paper)
- **Suhonen, Lennkh & Perez (JPM 2017):** I could not open the paper; these figures come from a secondary summary.
  - About 215 bank alternative-beta indices.
  - Median Sharpe falls 73% from backtest to live.
  - Only 18 (8.4%) matched or beat their backtest; 30% were negative live.
  - The most complex strategies had haircuts more than 30 points larger.
  - https://hedgefundalpha.com/strategies/alternative-beta-strategies-complexity-magical-backtests/
- **Huang, Song & Xiang, "The Smart Beta Mirage" (JFQA 2024):** market-adjusted index returns fall from about 3% "on paper" to about 0.5–1% after the ETF lists. They attribute this to data mining. https://www.cambridge.org/core/services/aop-cambridge-core/content/view/35CA1CEA091A485DDA960BB2D9930BC9/S0022109023000674a.pdf/smart_beta_mirage.pdf
- **Liu (arXiv, Apr 2026):** 1,726 bank structured strategies. Backtests mostly reflect the factor regime before launch, and results are worse after extreme factor runs. https://arxiv.org/abs/2604.18821

**6. Arnott, Harvey & Markowitz (JFDS 2019): seven-point protocol (Exhibit 2)**
1. **Research motivation:** an economic foundation stated before the research.
2. **Multiple testing:** log every model and variable tried; account for all interactions; do not stop at the first good model.
3. **Data and sample:** justify inclusions and exclusions; check data integrity; fix transformations in advance and test their robustness; reasonable outlier rules; one pre-chosen winsorisation rule.
4. **Cross-validation:** true out-of-sample exists only in live trading; no out-of-sample "iterations"; include costs and data revisions.
5. **Model dynamics:** resilience to structural change; crowding risk; minimal tweaking of a live model.
6. **Complexity:** avoid the curse of dimensionality; simplest workable specification; interpret rather than treat as a black box.
7. **Research culture:** reward good science, not winners; accept that most tests fail; delegate with truth-seeking expectations.
- https://www.smallake.kr/wp-content/uploads/2023/04/SSRN-id3275654.pdf (SSRN 3275654)

**7. Data-snooping tests**
- **White's Reality Check (Econometrica 2000):** tests whether the best model from a search beats a benchmark, using a bootstrap. It is a single yes/no test on the best model. It loses power when poor models are included. https://www.econometricsociety.org/publications/econometrica/2000/09/01/reality-check-data-snooping
- **Hansen's SPA (JBES 2005):** a studentised version that is more powerful and less sensitive to poor or irrelevant alternatives. Use it instead of the Reality Check when the candidate set contains junk. (Abstract checked via search index only.)
- **Romano-Wolf step-down (Econometrica 2005):** controls the familywise error rate and identifies which strategies beat the benchmark, not just whether one does. It is more powerful than single-step methods. https://www.econometricsociety.org/publications/econometrica/2005/07/01/stepwise-multiple-testing-formalized-data-snooping

**8. Purged k-fold, embargo, CPCV (López de Prado 2018).** I did not open the book; the definitions are from skfolio's implementation of it.
- **Purging:** remove from training any observation whose label window overlaps a test label.
- **Embargo:** also remove training observations immediately after each test block, because features are serially correlated.
- **CPCV:** split into N groups and test on every k-group combination. That gives C(N,k) splits and k·C(N,k)/N full backtest paths, so you get a distribution of path Sharpe ratios.
- **Criticisms:**
  - Li (arXiv, Sep 2026): CV schemes still train on future data, and purging or embargo "cannot repair the part of causality demanded by non-stationarity." https://arxiv.org/abs/2609.29530
  - Arian, Norouzi & Seco (Knowledge-Based Systems 2024): on synthetic data CPCV scores best on PBO and DSR, walk-forward does worse, and purged k-fold is about equal to plain k-fold. (Abstract via search only.)
  - Source code: https://skfolio.org/_modules/skfolio/model_selection/_combinatorial.html

**9. Retail base rates**
- **Barber, Lee, Liu & Odean (JFM 2014), Taiwan 1992–2006:** less than 1% of day traders earn predictable positive abnormal returns after fees. The previous year's top 500 then earn 37.9 bp/day after fees. https://econpapers.repec.org/RePEc:eee:finmar:v:18:y:2014:i:c:p:1-24
- **Chague, De-Losso & Giovannetti:** Brazilian futures day traders who lasted 300+ days. 97% lost money, only 0.4% earned more than a bank teller, and there was no learning. The revised SSRN version reportedly says 1.1% beat the minimum wage (search snippet only). https://ideas.repec.org/p/fgv/eesptd/525.html
- **SEBI (India, FY22–24):** 93% of individual F&O traders lost money, about ₹2 lakh each on average. Of profits, 97% for FPIs and 96% for proprietary traders came from algorithms. https://www.tribuneindia.com/news/business/93-retail-traders-lost-money-in-fo-in-3-years-sebi-study/amp ; FY26: 87.7% lost (press report): https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14
- **ESMA (2018):** 74–89% of retail CFD accounts lose money, with average losses of €1,600–€29,000. https://www.esma.europa.eu/node/84933
- **Retail algo users:** Ghosh, Li & Zhang (2025, NSE India) find that investors who adopt algorithms get better market-adjusted returns and Sharpe ratios, and that unprofitable algo traders quit. This is the only direct study I found. https://afajof.org/management/viewp.php?n=152460

**10. LLM look-ahead and memorisation**
- **Glasserman & Lin (2023):** inside the training window, anonymised headlines beat the originals. The "distraction" effect outweighs look-ahead, and more so for large firms. https://arxiv.org/abs/2309.17322
- **Sarkar & Vafa (ICML 2025):** they find look-ahead bias in earnings-call risk and election forecasts. Prompting fixes are limited; the remedy is models trained only on text from before the analysis period. https://icml.cc/virtual/2025/48685
- **Lopez-Lira, Tang & Zhu (v2 Dec 2025):** models recall exact economic values before their cutoff. Instructions and masking fail, and "Post-cutoff, we observe no recall." https://arxiv.org/abs/2504.14765
- **Gao, Jiang & Yan (2025/26):** a look-ahead propensity measure is positive before the cutoff and about zero after. The extra predictive power loses significance after the cutoff. https://arxiv.org/abs/2512.23847
- **FINSABER (KDD 2026), 2004–2024, 100+ symbols:** previously reported LLM timing advantages largely disappear. The strategies are too cautious in bull markets and lose heavily in bear markets. https://arxiv.org/abs/2505.07078
- **StockBench:** most models fail to beat equal-weight buy-and-hold, and costs are not modelled. https://arxiv.org/abs/2510.02209
- **LiveTradeBench:** 21 LLMs over 50 live days. High LMArena scores do not imply better trading. https://arxiv.org/abs/2511.03628
- **Agent Market Arena:** the agent framework matters more than the model backbone. https://arxiv.org/abs/2510.11695
- **Alpha Arena S1 (Oct 18–Nov 3 2025, $10k each, crypto perpetuals):** only Qwen3-Max (about +22%) and DeepSeek finished in profit; GPT-5 ended near $3,733. This comes from news reports; I could not open the official site. https://www.gncrypto.news/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/
- **Overall:** before the cutoff, results cannot tell skill from recall. After the cutoff, live and long-horizon tests show little or no edge over simple baselines.

**11. Execution costs for small orders**
- **Schwarz, Barber, Huang, Jorion & Odean (JF 2025):** 85,000 simultaneous market orders across 6 accounts at 5 brokers. Round-trip cost was 0.07%–0.46% excluding commissions, and payment for order flow did not explain the gap. These were stocks, not ETFs specifically. https://ideas.repec.org/a/bla/jfinan/v80y2025i5p2507-2541.html
- **Dyhrberg, Shkilko & Werner (2023 draft, Rule 605 data 2019–22):** wholesalers give price improvement of 24% of the quoted spread on average and 44% in S&P 500 stocks, versus 3% and 6% on exchanges. ETF results are in their appendix tables, which I could not extract. Rule 605 data exclude odd lots. https://conference.nber.org/conf_papers/f187847/f187847.pdf
- **Amended Rule 605 (adopted 6 Mar 2024):**
  - Covers brokers with 100,000+ accounts.
  - Size buckets by dollar value, with odd-lot and fractional categories.
  - New metrics: effective/quoted spread and size improvement.
  - https://www.sec.gov/files/34-99679-fact-sheet.pdf
- **Auctions:**
  - Bogousslavsky & Muravyev (JFM 2023): the close was 7.5% of volume in 2018. Closing prices usually match pre-close bid or ask, price impact is lower than in continuous trading, and deviations revert almost fully. https://ideas.repec.org/a/eee/finmar/v66y2023ics1386418123000502.html
  - Goyal, Jegadeesh & Wu (JFQA, Dec 2025): the close is about 10% of volume. Price impact is lower there except in Nasdaq microcaps, and opening auctions are illiquid. https://jfqa.org/wp-content/uploads/2026/01/25551_Price_Impact.pdf

**Unverified or corrected:**
- The "3.79" Chordia-Goyal-Saretto threshold does not appear in the abstract; the published figures are 3.84 and 3.38.
- I found no ETF-specific retail effective-spread figure I could quote.
- I found no study of US retail algorithmic traders' outcomes.
- The PDFs are saved in /private/tmp/claude-501/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/scratchpad/dl and the extracted text in /private/tmp/claude-501/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/scratchpad/txt.
