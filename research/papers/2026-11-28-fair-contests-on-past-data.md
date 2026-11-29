# Fair contests on past data: picking a winner from many rules, how much the winner shrinks, and whether combining beats picking

_Compiled 2026-11-28 by a research agent for the lab. This file extends `2026-11-21-methods-and-base-rates.md` (items 1, 2, 3, 6, 7 and 8 there) and `2026-11-28-who-profits-from-trading-often.md` (item 19 and the top list there). It does not repeat them; where it re-checks or corrects them, it says so. Sources were opened by the agent unless an item is marked UNVERIFIED._

_**How the sources were read.** Every PDF fetched today came back as compressed binary that would not parse, and the local PDF renderer (pdftoppm) is not installed. So **almost every item below was read from an abstract or index page** (IDEAS/EconPapers, journal pages, arXiv abstract pages, software documentation), not from the full text. The formulas for the deflated Sharpe ratio, MinBTL, PBO and the Harvey-Liu haircut come from the 2026-11-21 file, whose author read those full PDFs; today's attempt to re-open the DSR PDF failed, so those formulas are carried over, not re-read. Wherever I worked a number out myself, it is marked **(my arithmetic)**. These are leads: re-open a source before relying on it, and add newer evidence below the original notes with a date._

## What a sound contest between many rules needs

These are documented facts and methods only, each with its item number. None of this is advice on which rule to trade.

1. **One table holding every candidate's returns on the same dates.** The Reality Check, SPA, StepM and MCS all take a T × K array: T dates by K candidates, one column per candidate, plus a benchmark series. The software also uses a block bootstrap (resampling blocks of consecutive days) that resamples whole rows, i.e. whole dates. PBO/CSCV needs the same T × N P&L matrix with "synchronous rows". Items 1–4 and 8.
2. **A count of every rule tried, including the dropped ones.** The DSR's luck threshold rises with the number of trials N. Bailey et al. say that without the number of configurations tried, "it is impossible to assess the risk of overfitting". Correlated trials should be reduced to an effective number of independent ones, for example by clustering (López de Prado & Lewis 2019). Items 5 and 7.
3. **A luck benchmark that grows with the number of rules.** If no rule has an edge, the best of K is still expected to show an annualised Sharpe ratio of about E[max of K normals] / √years. That is about 0.85, 1.13 and 1.46 over 5 years, and about 0.60, 0.80 and 1.03 over 10 years, for K = 20, 100 and 1,000 independent rules (my arithmetic, Item 5).
4. **A formal test of "the best is better than chance", run over all K rules together.** The tests in Items 1–4 answer different questions:
   - The Reality Check asks whether the best rule beats the benchmark.
   - SPA asks the same, but junk rules dilute it less.
   - Romano-Wolf StepM and stepwise SPA ask *which* rules beat the benchmark.
   - The MCS gives the set of rules that cannot be told apart from the best.

   Rink (2023) found significant in-sample winners in most of 41 markets using such a test, yet "recently best-performing rules perform significantly worse than simple buy-and-hold" afterwards. So passing a test on past data is not evidence that the winner will persist. Item 9.
5. **Expect the winner to shrink, and by a lot.**
   - Backtest Sharpe ratios explained R² < 0.025 of out-of-sample Sharpe across 888 Quantopian algorithms.
   - Median Sharpe fell about 73% from backtest to live across about 215 bank indices (secondary source).
   - Published anomalies lost 26% of their returns out of sample and 58% after publication.
   - Harvey and Liu's haircut is about 50% for a marginal Sharpe of 1.0 tested among 100 strategies, and smaller for higher Sharpe ratios.

   These figures come from the earlier files and Item 6.
6. **Simple equal-weight combinations often beat picking the best, but not always.**
   - The "forecast combination puzzle" (Smith & Wallis 2009; Timmermann 2006) is that simple averages often beat both the ex-ante best model and weighted combinations.
   - Stock & Watson (2004) found that the best combinations, such as the mean, were "the least sensitive to the recent performance" of the individual forecasts.
   - 1/N beat 14 optimised portfolio models out of sample (DeMiguel et al. 2009).
   - Conflicting: Kirby & Ostdiek (2012) report low-turnover timing rules that beat 1/N even with high costs. Aiolfi & Timmermann (2006) find persistence among top forecasting models and gains from conditioning on it.

   Items 10–14.
7. **Shifting weight toward recent winners has documented failure modes.**
   - Follow-the-leader "has poor performance for worst-case data" (de Rooij et al. 2014).
   - In Rink (2023), the recently best technical rules underperformed afterwards.
   - The best-known online portfolio algorithms were tested mostly without costs, on datasets with survivorship bias (Li & Hoi 2014; Li et al. 2018).

   Items 15–18.
8. **A forward test must be long, and longer when many rules are watched.** To make an observed Sharpe ratio significant at one-sided 95% with daily data, a forward test needs about:
   - 2,730 trading days (about 10.8 years) for SR 0.5;
   - 684 days (about 2.7 years) for SR 1;
   - 172 days (about 0.7 years) for SR 2.

   This uses Bailey & López de Prado's MinTRL with normal returns (my arithmetic), and gives only a 50% chance of detection if the true SR equals the target. Watching 20 rules with a Bonferroni correction about triples these figures, and watching 100 rules about quadruples them. Item 19.

---

## Part 1. Formal tests for "the best of K rules beats chance"

**1. White, "A Reality Check for Data Snooping," *Econometrica* 68(5) (Sep 2000) 1097–1126.** Peer-reviewed. DOI 10.1111/1468-0262.00152.
- Read: the Econometric Society abstract page.
- Question: is the best model found in a specification search truly better than a benchmark, or lucky? The abstract says data snooping is hard to avoid with time series because "researchers usually have only one historical record". White proposes "a straightforward procedure for testing whether the best model from a specification search has no predictive superiority over a benchmark."
- Null hypothesis: no candidate is better than the benchmark. Formally, the largest expected performance difference across candidates is ≤ 0. The statistic is the maximum over candidates of the (scaled) average performance difference.
- How it is computed (from the arch library's SPA documentation, which implements White and Hansen together):
  - Inputs are a T-vector of benchmark losses and a T × k array of candidate losses, where losses are "smaller values are preferred".
  - The default bootstrap is the "stationary" bootstrap, with circular-block and moving-block options. The default block length is √T.
  - The default is 1,000 replications.
  - The "upper" p-value "never recenters", and the docs equate it with the Reality Check.
- What resampling White's own paper uses (the Politis-Romano stationary bootstrap) is UNVERIFIED from an opened page; only the library default was seen.
- Limits: it gives a single yes/no answer about the best rule, not a list of good rules. The prior file notes it loses power when poor candidates are included; Hansen (2005) makes the same point.
- https://www.econometricsociety.org/publications/econometrica/2000/09/01/reality-check-data-snooping ; https://arch.readthedocs.io/en/latest/multiple-comparison/generated/arch.bootstrap.SPA.html

**2. Hansen, "A Test for Superior Predictive Ability," *Journal of Business & Economic Statistics* 23(4) (Oct 2005) 365–380.** Peer-reviewed. DOI 10.1198/073500105000000063.
- Read: abstract text via search-engine copies (Scilit, typeset/zendy) and the arch documentation. The journal page and the PDF did not open or parse. Bibliographic details are partly verified.
- Claim: SPA is "more powerful" than the Reality Check and "less sensitive to poor and irrelevant alternatives". It uses a studentised statistic, which "reduces the influence of erratic forecasts", and "a sample-dependent null distribution". The application is annual US inflation forecasts, not trading rules.
- How it is computed (arch docs): same inputs as the Reality Check, with `studentize=True` by default. It gives three p-values:
  - "lower" never recenters models worse than the benchmark;
  - "consistent" recenters only within a log(log(T)) bound;
  - "upper" never recenters, which is the Reality Check.
  - The docs say: "In general, the `consistent` p-value should be used."
- Extension: **Hsu, Hsu & Kuan, *Journal of Empirical Finance* 17(3) (2010) 471–484** (IDEAS abstract opened) make SPA stepwise, so it identifies which rules are superior. They show it is "more powerful than the stepwise Reality Check of Romano and Wolf". On growth and emerging-market indices, technical rules "have significant predictive power", but "such evidence weakens after the ETFs are introduced". https://ideas.repec.org/a/eee/empfin/v17y2010i3p471-484.html

**3. Romano & Wolf, "Stepwise Multiple Testing as Formalized Data Snooping," *Econometrica* 73(4) (Jul 2005) 1237–1282.** Peer-reviewed. DOI 10.1111/j.1468-0262.2005.00615.x.
- Read: the Econometric Society abstract page. This confirms the prior file.
- What it does: a stepwise procedure that asymptotically controls the familywise error rate (the chance of even one false "winner"). It is "more powerful than related single-step methods", and the authors recommend studentisation. It is developed for "comparing several strategies against a common benchmark".
- In practice (arch `StepM`): same inputs as SPA. It returns `superior_models`, the set of candidates judged better than the benchmark.
- https://www.econometricsociety.org/publications/econometrica/2005/07/01/stepwise-multiple-testing-formalized-data-snooping ; https://arch.readthedocs.io/en/latest/multiple-comparison/multiple-comparison_examples.html

**4. Hansen, Lunde & Nason, "The Model Confidence Set," *Econometrica* 79(2) (Mar 2011) 453–497.** Peer-reviewed. DOI 10.3982/ECTA5771.
- Read: the Econometric Society abstract page and the arch documentation. The author-hosted PDF downloaded, but only its table of contents was readable.
- What it does: the MCS is a set built to "contain the model with a given level of confidence", the best model, like a confidence interval. "Uninformative data yield a MCS with many models", and informative data yield few. There is no benchmark: all candidates are compared with each other.
- The table of contents shows sections on equivalence tests and elimination rules, quadratic-form and t-statistic tests, a bootstrap implementation and MCS p-values. The applications are inflation forecasts and Taylor rules, not trading.
- In practice (arch `MCS`):
  - Input is a T × k loss array, with size = 0.05 by default.
  - `method` is "R" (default) or "max".
  - The stationary bootstrap is the default, with block length √T and 1,000 replications.
  - Candidates "with a pvalue above the size are in the MCS". P-values are ordered from first eliminated to last.
- The elimination mechanics were not read in the original; UNVERIFIED in detail.
- https://www.econometricsociety.org/publications/econometrica/2011/03/01/model-confidence-set ; https://arch.readthedocs.io/en/latest/multiple-comparison/generated/arch.bootstrap.MCS.html

**What Part 1 needs from the lab.** This follows from the input definitions above.
- A daily return series for every candidate rule and for the benchmark (cash, or buy-and-hold) over the *same* dates, with no gaps that differ across rules.
- Returns net of the same cost model.
- The full list of K candidates, including the rejected ones.

Loss can be defined as minus the daily return; this translation is mine, not a quote. The bootstrap resamples blocks of whole dates, which keeps the cross-rule correlation intact, so every rule must have a value on every resampled date.

**Verdict, Part 1: ALIVE (as methods).** The four tests are standard, published in top journals, and implemented in maintained software.
- Their known weaknesses: the Reality Check loses power when junk rules are included; all four need block-length choices; and a pass on past data says nothing about persistence (Item 9).
- State variables that affect the tests: how many junk candidates are included (this hurts the Reality Check most); serial dependence, which drives the block length; and sample length.

---

## Part 2. Corrections to a winner's Sharpe ratio

**5. The expected maximum Sharpe ratio of K no-edge rules (DSR threshold), and worked numbers.**
- **Source:** Bailey & López de Prado, "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality," *Journal of Portfolio Management* 40(5) (2014) 94–107, DOI 10.3905/jpm.2014.40.5.094.
  - Today, the citation was checked via the SSRN listing and search records. The PDF did not parse.
  - The formula below is from the 2026-11-21 file's full-text read.
- **Formula (from that file):** SR0 = √V[{SR_n}] · ((1−γ)·Φ⁻¹[1 − 1/N] + γ·Φ⁻¹[1 − 1/(N·e)]). Here γ ≈ 0.5772 (the Euler-Mascheroni constant), Φ⁻¹ is the inverse standard normal CDF, and V[{SR_n}] is the variance of the trials' Sharpe ratios. Under no edge, a Sharpe ratio estimated from T years of roughly normal i.i.d. returns has a standard deviation of about 1/√T in annual units. So the expected best annual Sharpe ratio is about E_N / √T, where E_N is the bracketed term.
- **E_N for N = 20, 100 and 1,000 (my arithmetic, from normal-table values):**
  - N = 20: 0.4228 × 1.645 + 0.5772 × 2.088 ≈ **1.90**
  - N = 100: 0.4228 × 2.326 + 0.5772 × 2.68 ≈ **2.53**
  - N = 1,000: 0.4228 × 3.090 + 0.5772 × 3.375 ≈ **3.25**
  - Cross-check: Wicklin (SAS blog, 22 Jul 2019, opened) simulates the expected maximum of 1,000 standard normals at "about 3.2", and a Gumbel formula gives 3.26. https://blogs.sas.com/content/iml/2019/07/22/extreme-value-normal-data.html
- **Annual Sharpe ratio that luck alone produces for the best of N independent no-edge rules (my arithmetic):**

  | N rules | 5 years (÷√5 = 2.236) | 10 years (÷√10 = 3.162) |
  |---|---|---|
  | 20 | 0.85 | 0.60 |
  | 100 | 1.13 | 0.80 |
  | 1,000 | 1.46 | 1.03 |

- **Consistency check (my arithmetic):** with N = 45, E_N ≈ 0.4228 × 2.01 + 0.5772 × 2.40 ≈ 2.24, and (2.24/1)² ≈ 5.0 years. This matches the published MinBTL example: a 5-year backtest can show SR 1 from luck after about 45 trials. The EurekAlert release (opened) quotes "as few as 45 sample configurations" for 5 years of data. https://www.eurekalert.org/news-releases/817304
- **Limits:**
  - These are expected values for *independent* rules. Correlated rules (for example, the same rule with nearby parameters) count as fewer effective trials.
  - López de Prado & Lewis, *Quantitative Finance* 19(9) (2019) 1555–1565 (IDEAS abstract opened), propose "an unsupervised learning algorithm that determines the number of effectively uncorrelated trials", from clusters. https://ideas.repec.org/a/taf/quantf/v19y2019i9p1555-1565.html
  - Fat tails and serial correlation widen the noise further. Lo (2002) shows that serial correlation can overstate annualised Sharpe ratios by up to 65% (Item 19).
- **Newest evidence (arXiv 2608.27734, Gençay, Aug 2026, abstract opened):** an LLM-driven strategy-discovery system logged every evaluation and deflated by the trial count.
  - "Honest evaluation rejects every LLM-discovered strategy" across two frontier models, budgets of up to 100 candidates and five runs, with costs included. Passive benchmarks passed.
  - A deliberately leaky oracle with Sharpe 35 *passed* DSR and PBO. So these statistics do not catch look-ahead bias.
  - It is a single-author preprint and not peer-reviewed.
  - https://arxiv.org/abs/2608.27734

**6. Harvey & Liu, "Backtesting," *Journal of Portfolio Management* (Fall 2015).** Peer-reviewed.
- Read today: the Man Group article by Harvey (opened, undated) and a CFA Institute digest (opened). The Duke PDF was not re-read. The worked numbers are from the 2026-11-21 file's full read.
- Method: convert the Sharpe ratio to a t-ratio, adjust the p-value for the number of tests (Bonferroni, Holm or BHY), and convert back. The "haircut Sharpe ratio" is the Sharpe ratio "that would have resulted from a single test". The haircut is nonlinear: "the highest Sharpe Ratios are only moderately penalized while the marginal Sharpe Ratios are heavily penalized". A flat 50% rule is "a serious mistake".
- Example (prior file): annual SR 1.0 over 120 months, autocorrelation 0.1, 100 tests, average correlation 0.4. The SR is 0.912 after the autocorrelation correction and 0.438 after BHY, a 52% haircut.
- A secondary commentary in search results says SR 0.75 becomes 0.32, about a 60% haircut. That comes from a snippet only, and the settings are unknown: UNVERIFIED.
- Limits:
  - The number of tests is an assumption the user must supply.
  - The digest notes that the three example strategies ignore costs.
  - The Man article warns that negative-skew strategies inflate Sharpe ratios.
- A companion guide is Harvey, Liu, Saretto & Pontiff, "An Evaluation of Alternative Multiple Testing Methods for Finance Applications," *RAPS* 10(2) (2020) 199–248 (IDEAS abstract opened). It gives simulation evidence on which correction to use, and notes that with even five variables "a t-statistic of 2.0 is insufficient".
- https://www.man.com/insights/backtesting ; https://rpc.cfainstitute.org/research/cfa-digest/2016/03/backtesting-digest-summary ; https://ideas.repec.org/a/oup/rasset/v10y2020i2p199-248..html
- Correction to the prior file's author list for this companion: the published RAPS version lists four authors, including Pontiff.

**7. PBO by CSCV (Bailey, Borwein, López de Prado & Zhu): re-check and a critique.**
- The method is in the 2026-11-21 file. The venue (*Journal of Computational Finance* 20(4), 2017) is in the other 2026-11-28 file.
- The companion "Pseudo-Mathematics and Financial Charlatanism," *Notices of the AMS* 61(5) (May 2014) 458–471, has an opened WMU abstract. It says "high simulated performance is easily achievable after backtesting a relatively small number of alternative strategy configurations", and that under memory effects "backtest overfitting leads to negative expected returns out-of-sample". In that case the winner shrinks below zero, not just to zero. https://scholarworks.wmich.edu/math_pubs/40/
- **Critique:** Witzany, "A Bayesian Approach to Measurement of Backtest Overfitting," *Risks* 9(1) (2021) 1–22 (EconPapers abstract opened). It says out-of-sample backtesting itself is unreliable when selection uses many models on the holdout, and proposes an MCMC alternative tested on technical rules.
  - An aggregator summary says it finds CSCV "has biases depending on mean returns". That is snippet only; I did not see it on the opened page: UNVERIFIED.
  - https://econpapers.repec.org/RePEc:gam:jrisks:v:9:y:2021:i:1:p:18-:d:476849

**8. How the documented shrinkage compares (collected from the earlier files plus Item 6).**

| Setting | Backtest → later | Source file |
|---|---|---|
| 888 Quantopian algorithms | R² < 0.025 (in-sample Sharpe explains almost nothing) | earlier files |
| About 215 bank alternative-beta indices | median Sharpe −73% (secondary source) | 11-21 file |
| 97 published anomalies | −26% out of sample, −58% after publication | 11-21 file |
| Smart-beta ETFs | about 3% → 0.5–1% a year | 11-21 file |
| SR 1.0, 100 tests (Harvey-Liu) | about −52% statistical haircut | 11-21 file |
| No true edge, best of N | expected out-of-sample SR 0, so −100%; negative under memory effects (Notices 2014) | Items 5 and 7 |

**Verdict, Part 2: ALIVE.**
- The selection bias is a mathematical consequence of taking a maximum, and every opened empirical sample shows large shrinkage.
- CONTESTED in detail: the size of the right correction depends on the assumed number of trials and their correlation, and CSCV's bias is disputed (Witzany).
- State variables that widen the correction: the number of trials; low correlation between trials; a shorter sample; negative skew and fat tails; positive serial correlation; strategy complexity; and look-ahead leakage, which these statistics cannot detect.

---

## Part 3. Splitting history: walk-forward, purged cross-validation, CPCV, protocols

**9. Does walk-forward selection of a "best rule" keep working?**
- **Rink, "The predictive ability of technical trading rules: an empirical analysis of developed and emerging equity markets," *Financial Markets and Portfolio Management* 37(4) (Dec 2023) 403–456.** Peer-reviewed. DOI 10.1007/s11408-023-00433-2.
  - Read: the IDEAS abstract plus search snippets of the full text. Springer redirected to a login page.
  - Data: 6,406 rules on 23 developed and 18 emerging indices, over up to 66 years, tested with a stepwise SPA test.
  - In-sample: significant outperformance in most markets. Per snippets only, by Sharpe ratio this was 13 of 23 developed and 14 of 18 emerging markets.
  - "Predictability declines sharply over time", and almost no developed market is predictable after 2002 (snippet only).
  - With single-trip costs of at least 20 bp, only 5 developed and 4 emerging markets keep outperforming rules (snippet only).
  - **Out of sample: "Recently best-performing rules perform significantly worse than simple buy-and-hold strategies"** (abstract).
  - https://ideas.repec.org/a/kap/fmktpm/v37y2023i4d10.1007_s11408-023-00433-2.html
- **Taylor, "The rise and fall of technical trading rule success," *Journal of Banking & Finance* 40 (2014) 286–302.** Peer-reviewed. IDEAS abstract opened.
  - Data: momentum-type rules on all DJIA members, 1928–2012.
  - Profits "evolve slowly over time", are concentrated from the mid-1960s to the mid-1980s, and depend on the ability to short-sell.
  - https://ideas.repec.org/a/eee/jbfina/v40y2014icp286-302.html
- **Conflicting: Hsu, Taylor & Wang, "Technical trading: Is it still beating the foreign exchange market?," *Journal of International Economics* 102 (2016) 188–208.** Peer-reviewed. IDEAS abstract opened.
  - Data: over 21,000 rules, 30 currencies, 45 years of daily data, with a stepwise test.
  - They find "substantial predictability and excess profitability" in developed and emerging currencies, cross-validated out of sample, varying over time and by region.
  - https://ideas.repec.org/a/eee/inecon/v102y2016icp188-208.html
- **Sermpinis, Hassanniakalager, Stasinakis & Psaradellis (arXiv 1811.06766, v2 2019; abstract opened).**
  - Data: more than 21,000 rules in 12 MSCI markets, 2004–2015, using rolling-forward windows of several lengths and a discrete FDR selection.
  - They conclude that technical analysis "still has short-term value" and that results depend on financial stress and frequent rebalancing.
  - The abstract does not state costs.
  - https://arxiv.org/abs/1811.06766
- Also relevant (other file): Bajgrowicz & Scaillet (2012) found that investors could not pick the future best rules in advance; Allen & Karjalainen (1999) found genetic-algorithm rules trained on prior data did not beat buy-and-hold after costs.
- Sullivan, Timmermann & White (1998/1999), re-checked: the CEPR DP 1976 and LSE FMG DP 303 abstracts were opened. They confirm that STW apply the Reality Check to an expanded universe built from the 26 Brock-Lakonishok-LeBaron rules over 100 years of DJIA data. The universe size (about 7,846 or "nearly 8,000" rules) and the 1987–96 out-of-sample result **remain UNVERIFIED**. https://econpapers.repec.org/RePEc:cpr:ceprdp:1976

**10. Purged and embargoed k-fold and CPCV (López de Prado, *Advances in Financial Machine Learning*, Wiley 2018).**
- The book itself was not opened.
- skfolio's `CombinatorialPurgedCV` documentation, re-opened today:
  - Purging removes training observations next to each test block, on both sides.
  - The embargo also removes training observations right after a test block.
  - The defaults are 10 folds and 8 test folds, with purge and embargo sizes of 0.
  - Its example of 3 folds and 2 test folds gives 3 splits and 2 test paths. That matches the prior file's formula: C(N,k) splits and k·C(N,k)/N paths. For example, 3 × 2/3 = 2 (my arithmetic).
  - https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html
- **Arian, Norouzi Mobarekeh & Seco, *Knowledge-Based Systems* (2024), DOI 10.1016/j.knosys.2024.112477.** Peer-reviewed.
  - Read: search abstracts and the Scribd page of the SSRN version. The Elsevier page only redirected.
  - Findings: on synthetic data, CPCV gives lower PBO and higher DSR than the alternatives. Walk-forward shows "notable shortcomings in preventing false discoveries". Purged k-fold is about equal to plain k-fold. There is also a check on S&P 500 data.
  - No numbers were visible.
  - Limit: the data are synthetic, and the comparison measures overfitting statistics, not later live returns.
- Conflicting (prior file): Li (arXiv, Sep 2026) argues that CV schemes still train on future data, which purging "cannot repair" under non-stationarity. Walk-forward never trains on the future.

**11. Arnott, Harvey & Markowitz, "A Backtesting Protocol in the Era of Machine Learning," *Journal of Financial Data Science* 1(1) (2019) 64–74, DOI 10.3905/jfds.2019.1.064.**
- The citation was confirmed today via search records (Duke Scholars, SSRN 3275654). The seven-point protocol is in the 2026-11-21 file from its full read.
- The points most relevant to a contest:
  - log every model tried;
  - do not stop at the first good model;
  - "true out-of-sample exists only in live trading";
  - no out-of-sample "iterations";
  - minimal tweaking of a live model.
- It offers no empirical test of whether following the protocol improves later returns.

**Verdict, Part 3: WEAKENED** for "the walk-forward winner keeps winning".
- The largest recent study (Rink 2023, 41 markets) finds that recent best rules underperform buy-and-hold, and Bajgrowicz-Scaillet and Allen-Karjalainen agree.
- CONTESTED in FX (Hsu-Taylor-Wang 2016) and in MSCI short-horizon tests (Sermpinis et al.).
- Which splitting scheme is best is CONTESTED: CPCV wins on synthetic overfitting statistics, while Li argues it leaks the future.
- State variables:
  - the period (rule profits concentrated in the 1960s–80s);
  - market development (emerging markets were more predictable);
  - ETF introduction (weaker after it);
  - costs (20 bp single-trip removes most results);
  - the ability to short;
  - financial stress;
  - window length (results depend heavily on it, per the search summary of Mroziewicz & Ślepaczuk, arXiv 2602.10785, not opened: UNVERIFIED).

---

## Part 4. Pick one winner, or combine?

**12. DeMiguel, Garlappi & Uppal, "Optimal Versus Naive Diversification: How Inefficient is the 1/N Portfolio Strategy?," *Review of Financial Studies* 22(5) (May 2009) 1915–1953.** Peer-reviewed. DOI 10.1093/rfs/hhm075.
- Read: the IDEAS abstract.
- Findings: across 14 models and seven datasets, "none is consistently better than the 1-N rule in terms of Sharpe ratio, certainty-equivalent return, or turnover". "The gain from optimal diversification is more than offset by estimation error." Beating 1/N needs about 3,000 months of data with 25 assets and about 6,000 months with 50 assets.
- Limit: this is about combining *assets* with estimated weights, not combining trading rules. The analogy is the same estimation-error mechanism.
- https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html
- **Conflicting: Kirby & Ostdiek, "It's All in the Timing," *JFQA* 47(2) (2012) 437–467** (IDEAS abstract opened). They argue that DGU's design stresses high estimation risk and turnover. Their low-turnover volatility-timing rules "outperform naïve diversification even in the presence of high transaction costs." https://ideas.repec.org/a/cup/jfinqa/v47y2012i02p437-467_00.html

**13. The forecast-combination literature.**
- **Timmermann, "Forecast Combinations," *Handbook of Economic Forecasting* vol. 1, ch. 4 (2006) 135–196** (IDEAS abstract opened). Combinations "have frequently been found in empirical studies to produce better forecasts on average" than the ex-ante best individual model. Simple combinations often beat refined weighting schemes. https://ideas.repec.org/h/eee/ecofch/1-04.html
- **Smith & Wallis, "A Simple Explanation of the Forecast Combination Puzzle," *Oxford Bulletin of Economics and Statistics* 71(3) (2009) 331–355** (EconPapers abstract opened). Simple combinations "are repeatedly found to outperform sophisticated weighted combinations". The explanation is "finite‐sample error in estimating the combining weights". The evidence is a Monte Carlo study plus a re-analysis of Stock and Watson. https://econpapers.repec.org/RePEc:bla:obuest:v:71:y:2009:i:3:p:331-355
- **Stock & Watson, "Combination forecasts of output growth in a seven-country data set," *Journal of Forecasting* 23(6) (2004) 405–430** (IDEAS abstract opened). Data: 1959–1999, up to 73 predictors per country. Individual forecasts are unstable and on average worse than an autoregressive benchmark; combinations often beat it. The most successful combinations, "like the mean, are the least sensitive to the recent performance" of the individual forecasts. https://ideas.repec.org/a/jof/jforec/v23y2004i6p405-430.html
- **Rapach, Strauss & Zhou, "Out-of-Sample Equity Premium Prediction: Combination Forecasts and Links to the Real Economy," *RFS* 23(2) (2010) 821–862** (IDEAS abstract opened). Individual predictors fail out of sample (Welch-Goyal), but combining "delivers statistically and economically significant out-of-sample gains" relative to the historical average. https://ideas.repec.org/a/oup/rfinst/v23y2010i2p821-862.html
- **Neely, Rapach, Tu & Zhou, "Forecasting the Equity Risk Premium: The Role of Technical Indicators," *Management Science* 60(7) (2014) 1772–1791** (IDEAS abstract opened). Technical indicators have significant in- and out-of-sample power, matching or beating macro variables. Combining both kinds improves forecasts. https://ideas.repec.org/a/inm/ormnsc/v60y2014i7p1772-1791.html
- **M4 competition, Makridakis, Spiliotis & Assimakopoulos, *IJF* 34(4) (2018) 802–808** (University of Nicosia repository abstract opened): "Out Of the 17 most accurate methods, 12 were 'combinations' of mostly statistical approaches." Pure machine-learning methods did poorly. These were not financial returns. https://pure.unic.ac.cy/en/publications/the-m4-competition-results-findings-conclusion-and-way-forward/
- **Conflicting: Aiolfi & Timmermann, "Persistence in forecasting performance and conditional combination strategies," *Journal of Econometrics* 135(1–2) (2006) 31–53.** IDEAS was opened, but it shows no abstract; the abstract was seen only in search snippets, so the findings are UNVERIFIED on an opened page. They report "strong evidence of persistence among top and bottom forecasting models" in G7 macro data, and that conditional combinations (cluster by past performance, then shrink toward equal weights) did well. https://ideas.repec.org/a/eee/econom/v135y2006i1-2p31-53.html

**14. Direct "best single trading rule versus average of all rules" studies.**
- I found **no opened study that reports this head-to-head out of sample**.
- Rink (2023) builds equal-weighted portfolios of out-of-sample rules, per a search snippet, but I could not see those results.
- Sermpinis et al. (2019) pool signals with equal weight from FDR-selected rules, but the abstract gives no comparison with the single best rule.
- Wang (Cardiff, "Illusory Profitability", FX, 25,988 rules) cites Timmermann's point that a combination dominates the best individual forecast. The PDF returned 403: UNVERIFIED.
- **This is a gap.**

**Funds built on combining many models.**
- **Quantopian** (other file): a crowd-sourced fund built from community algorithms closed in Feb 2020.
- **Numerai** runs a stake-weighted "Meta Model" ensemble of many users' models.
  - Its own blog (26 Aug 2025, opened) reports a 2024 net return of 25.45%, "on a 2.75 Sharpe", with a single down month, for Numerai One. https://blog.numer.ai/jpmorgan-secures-500m-capacity/
  - Its CEO says in a sponsored press release (17 Jul 2025, opened) that the meta model "outperformed every individual model over the past year". https://decrypt.co/330629
  - These are company-reported and unaudited.
  - The 2023 loss of about 17% appears only in a secondary snippet (OKX): UNVERIFIED.

**Verdict, Part 4: ALIVE but CONTESTED** for "an equal-weight combination beats selecting the best".
- Strong in forecasting (Timmermann, Smith-Wallis, Stock-Watson, M4), in asset allocation (DGU), and for equity-premium predictors (Rapach et al.).
- Contested by Kirby-Ostdiek and Aiolfi-Timmermann.
- Untested on an opened page for trading rules specifically.
- State variables named:
  - estimation noise in weights (more noise favours equal weights);
  - the length of the history relative to the number of candidates;
  - instability of individual performance (more instability favours the mean);
  - turnover and costs;
  - whether real persistence exists among top candidates (Aiolfi-Timmermann).

---

## Part 5. Allocating among strategies as results arrive

**15. de Rooij, van Erven, Grünwald & Koolen, "Follow the Leader If You Can, Hedge If You Must," *JMLR* 15(37) (2014) 1281–1316.** Peer-reviewed. JMLR abstract opened.
- Follow-the-Leader "guarantees constant regret in the stochastic setting" but "has poor performance for worst-case data". Hedge-type methods have worst-case guarantees but can do much worse on easy data.
- Their FlipFlop algorithm combines the two.
- This is theory plus simulations; there are no trading data.
- https://jmlr.org/papers/v15/rooij14a.html

**16. Online portfolio selection.**
- **Li & Hoi, "Online Portfolio Selection: A Survey," *ACM Computing Surveys* 46(3) (2014)** (ar5iv full HTML, first 100,000 of 165,000 characters read).
  - Follow-the-winner methods (Cover's universal portfolio, exponentiated gradient) target the hindsight best constant-rebalanced portfolio, BCRP, which "can only be calculated with complete market sequences".
  - The best empirical performers (Anticor, PAMR, CWMR) are follow-the-*loser* heuristics, often with no theoretical guarantees.
  - PAMR "suffers significant performance degradation if the underlying single period mean reversion fails to exist" and failed on the DJIA dataset.
  - The core framework assumes no transaction costs, and constant rebalancing "will incur high transaction costs".
  - https://ar5iv.labs.arxiv.org/html/1212.2129
- **Li, Wang, Huang & Hoi, "Transaction cost optimization for online portfolio selection," *Quantitative Finance* 18(8) (2018) 1411–1424** (EconPapers abstract opened). The standard datasets "do not consider delisted firms" and so are subject to survivorship bias. https://econpapers.repec.org/RePEc:taf:quantf:v:18:y:2018:i:8:p:1411-1424
- **Borodin, El-Yaniv & Gogan, "Can We Learn to Beat the Best Stock," *JAIR* 21 (2004) 579–594** (JAIR page opened). Anticor gives "strong evidence" on historical data that it "can beat the best stock in the market". The abstract mentions no costs. https://www.jair.org/index.php/jair/article/view/10380
- **Bandits over strategies:** Zhu et al., arXiv 1911.05309 (2019, abstract opened), treat classic strategies as bandit arms with Thompson sampling. They claim "marked superiority". The datasets and costs are not on the abstract page, and the venue is unnamed. https://arxiv.org/abs/1911.05309

**17. Evidence that strategy returns do or do not persist (relevant to "follow the winner" among strategies).**
- **Ehsani & Linnainmaa, "Factor Momentum and the Momentum Factor," *Journal of Finance* 77(3) (2022) 1877–1919; NBER w25551** (NBER abstract opened). Most factors are positively autocorrelated: the average factor earns 1 bp a month after a losing year and 53 bp a month after a positive year. Strategies that time factors this way "crash when these autocorrelations break down." https://www.nber.org/papers/w25551
- **Asness, Chandra, Ilmanen & Israel, "Contrarian Factor Timing is Deceptively Difficult," *JPM* (2017)** (AQR page opened). Contrarian value timing of factors is "a weak addition" for investors who already hold diversified factor exposures. https://www.aqr.com/insights/research/journal-article/contrarian-factor-timing-is-deceptively-difficult
- **Against chasing among trading rules:** Rink (2023) found that recent best rules underperform; Bajgrowicz & Scaillet (2012) found that persistence fails. Stock & Watson (2004) found that combinations *least* sensitive to recent performance did best.

**18. Contests.** The M6 results, the Paris and CME contest persistence findings, and Quantopian's closure are in the other 2026-11-28 file (items 19–21). No new contest evidence was found today.

**Verdict, Part 5: CONTESTED.**
- Theory guarantees that Hedge-type learners track the best strategy in hindsight. Follow-the-leader fails on adversarial or switching data.
- Empirical claims for online portfolio algorithms rest mostly on cost-free, survivorship-biased datasets.
- Among published strategies, factor momentum supports following winners, but the evidence among trading rules (Rink, Bajgrowicz-Scaillet) and in forecasting (Stock-Watson) is against it.
- State variables:
  - persistence or autocorrelation of strategy returns (when it breaks, chasers crash);
  - the rate of regime switching;
  - turnover and costs;
  - survivorship in the test data;
  - the learning rate (how fast weights chase).

---

## Part 6. How long a forward test must run

**19. Sources and formula.**
- **Lo, "The Statistics of Sharpe Ratios," *Financial Analysts Journal* 58(4) (2002) 36–52, DOI 10.2469/faj.v58.n4.2453** (IDEAS abstract opened). Sharpe ratios are estimates with sampling error. Monthly Sharpe ratios "cannot be annualized by multiplying by √12 except under very special circumstances". Serial correlation can overstate a hedge fund's annual Sharpe "by as much as 65 percent". https://ideas.repec.org/a/taf/ufajxx/v58y2002i4p36-52.html
- **Bailey & López de Prado, "The Sharpe Ratio Efficient Frontier," *Journal of Risk* 15(2) (Winter 2012/13)** (IDEAS abstract opened). It establishes "the track record length needed to reject that a measured Sharpe ratio is below a threshold", which is the minimum track record length, MinTRL. https://ideas.repec.org/a/rsk/journ4/2223785.html
- **MinTRL formula, as implemented in R PerformanceAnalytics `MinTRL.R` (source opened):** `min_tr = 1 + (1 - sk*sr + ((kr-1)/4)*sr^2)*(qnorm(p)/(sr-refSR))^2`.
  - sr is the per-period Sharpe ratio, sk the skewness, kr the raw kurtosis, and p = 0.95 by default.
  - The result is in observations, here trading days.
  - https://rdrr.io/cran/PerformanceAnalytics/src/R/MinTRL.R
- What this formula answers: how long the record must be for the *observed* SR to be significant against refSR. If the true SR equals the observed one, that length gives only about a 50% chance of detection (my reading of the formula).

**Worked examples (my arithmetic).** Daily data, 252 days a year, normal returns (sk = 0, kr = 3), refSR = 0.

| Annual SR | Daily SR | MinTRL at one-sided 95% (≈50% power) | 80% power (× 2.29) |
|---|---|---|---|
| 0.5 | 0.0315 | ≈ 2,730 days ≈ 10.8 years | ≈ 24.7 years |
| 1.0 | 0.0630 | ≈ 684 days ≈ 2.7 years | ≈ 6.2 years |
| 2.0 | 0.126 | ≈ 172 days ≈ 0.7 years | ≈ 1.55 years |

- The 80% power column uses ((1.645 + 0.842)/1.645)² ≈ 2.29.
- Fat tails barely change the daily figures, because the per-day SR is small. With sk = −1 and kr = 6 at annual SR 1, the bracket becomes 1 + 0.063 + 1.25 × 0.004 ≈ 1.07, so about 730 days.
- Serial correlation (Lo) and look-ahead leakage are not captured by this formula.

**Watching K rules at once (my arithmetic, Bonferroni at a 5% familywise level, one-sided, 50% power).** The one-sided z-value rises from 1.645 to:
- 2.807 for K = 20;
- 3.291 for K = 100;
- 3.891 for K = 1,000.

The required years are (z/SR)²:

| K watched | SR 0.5 | SR 1 | SR 2 |
|---|---|---|---|
| 1 | 10.8 years | 2.7 years | 0.68 years (172 days) |
| 20 | 31.5 years | 7.9 years | 2.0 years (≈ 500 days) |
| 100 | 43.3 years | 10.8 years | 2.7 years (≈ 680 days) |
| 1,000 | 60.6 years | 15.1 years | 3.8 years (≈ 950 days) |

- Bonferroni is conservative when the rules are correlated. Romano-Wolf StepM (Item 3) uses their joint dependence and has more power.
- The prior file's t > 3.0 (Harvey, Liu & Zhu) and 3.84 / 3.38 (Chordia, Goyal & Saretto) hurdles are of the same size as the K = 100–1,000 rows.

**Verdict, Part 6: ALIVE** (the statistics are textbook and the implementations are open). The documented and computed lengths show that a forward test of weeks to months cannot separate an SR of 0.5 or 1 from luck. Only SR ≥ 2 becomes detectable within a year for a single pre-chosen rule.

State variables that lengthen the required test:
- a smaller true Sharpe ratio;
- more rules watched;
- negative skew and fat tails;
- positive serial correlation;
- a higher required power.

Reporting at a higher frequency helps only while returns stay i.i.d. (the Bailey-López de Prado abstract).

---

## Unverified or corrected

- Today no PDF parsed. The DSR, MinBTL, PBO and Harvey-Liu formulas and numbers are carried over from the 2026-11-21 file's full-text read, not re-read today.
- Hansen (2005): the abstract was seen only through search-engine copies; the journal page was not opened. Partly verified.
- White (2000) and Hansen (2005): that their own papers use the Politis-Romano stationary bootstrap is UNVERIFIED. Only the arch library's default was seen.
- MCS elimination mechanics (the T_R and T_max statistics): not read; only the table of contents and the software docs were seen.
- Sullivan, Timmermann & White: the universe size of about 7,846 rules and the 1987–96 out-of-sample result are still UNVERIFIED.
- Rink (2023): the country counts (13/23 and 14/18) and the 20 bp cost results come from snippets only; the out-of-sample sentence comes from the abstract.
- Arian et al. (2024): no numbers were seen.
- Witzany (2021): the claim that CSCV "has biases depending on mean returns" is snippet only.
- Aiolfi & Timmermann (2006): the findings were seen in search snippets only; IDEAS shows no abstract.
- Wang (Cardiff), "Illusory Profitability": 403, UNVERIFIED.
- Mroziewicz & Ślepaczuk (arXiv 2602.10785), on walk-forward window-size sensitivity: not opened, UNVERIFIED.
- The Harvey-Liu SR 0.75 → 0.32 example: snippet only, UNVERIFIED.
- Numerai: returns are self-reported and unaudited; the 2023 loss of about 17% is UNVERIFIED.
- **Gap:** no opened study directly compares "the single best backtested trading rule" with "the equal-weight average of all rules" out of sample.
- **Correction:** Harvey, Liu & Saretto (2020, RAPS) is published with a fourth author, Jeffrey Pontiff.
- The expected-maximum and forward-test tables are my own arithmetic from the cited formulas, using rounded normal quantiles. The independent-rule tables overstate luck for correlated rules and understate it for fat-tailed or autocorrelated returns.
