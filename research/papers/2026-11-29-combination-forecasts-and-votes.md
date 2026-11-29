# Literature map: combining timing signals (forecast combination, technical plus macro, Welch-Goyal and its re-test, Campbell-Thompson restrictions, votes of simple rules)

_Compiled 2026-11-29 by the literature scout for slate 3. `2026-11-28-fair-contests-on-past-data.md` (Part 4) already covers the forecast-combination puzzle (Timmermann; Smith-Wallis; Stock-Watson; M4; DeMiguel-Garlappi-Uppal) and gives one-line abstracts of Rapach-Strauss-Zhou (2010) and Neely-Rapach-Tu-Zhou (2014). `2026-11-29-52-week-and-all-time-high-anchors.md` uses Goyal-Welch-Zafirov for the Li-Yu rows. This file adds what survived out of sample, after costs, for which assets, and the full Goyal-Welch-Zafirov table. I did not open `research/reports/` or `research/audits/` and looked at no backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. **No PDF rendered**, so peer-reviewed papers are **abstract only**, plus the results table on Ivo Welch's web page.
- "(search summary)" means content from a search-engine summary of a page I did not open: **UNVERIFIED**.
- Words used: the **historical average** is the forecast "the equity premium will equal its average so far". **Out-of-sample R²** compares a predictor's real-time forecasts with that average; negative means worse than the average. A **combination forecast** averages the forecasts of several single-predictor models. **Campbell-Thompson restrictions** set a forecast to zero (or the average) when the fitted coefficient has the wrong sign, and floor the forecast premium at zero. **Sum-of-the-parts** (Ferreira and Santa-Clara 2011) forecasts the return as dividend yield plus earnings growth plus multiple growth, each estimated separately.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **Single macro predictors of the US market mostly fail out of sample, in every comprehensive re-test.** Welch and Goyal (2008); Goyal, Welch and Zafirov (2024: most of 54 rows have negative out-of-sample R²); Dichtl, Drobetz, Neuhierl and Wendt (2021: after a data-snooping correction "almost all" published strategies fail to beat the mean).
2. **Technical indicators are the one family that is both monthly-computable from the lab's own prices and still positive out of sample in the newest re-test, but only just.** The Neely-Rapach-Tu-Zhou variable has out-of-sample R² **0.20%** (one asterisk) in GWZ, with an in-sample t of only **1.61**. Baetje and Menkhoff (2016) report stable value from technical indicators 1966-2014 and a **Sharpe ratio of 0.55 after costs**.
3. **Combination forecasts were re-tested as a class only by Dichtl et al. (2021), and only sum-of-the-parts variants survived snooping control and costs.** GWZ has no row for the Rapach-Strauss-Zhou combination.
4. **Campbell-Thompson restrictions improve forecasts but leave them small.** Their own abstract: out-of-sample power is "small" but "economically meaningful", and a genuine predictor can underperform for an extended period.
5. **Where predictability is reported, it sits in recessions and turning points.** Technical indicators catch the fall in the premium near business-cycle peaks; macro variables catch the rise near troughs (Neely et al.); combination and international gains are concentrated in recessions (Rapach-Strauss-Zhou 2010 and 2013).
6. **These are monthly or quarterly results on the S&P 500 or CRSP market.** For a long-only rule on 21 funds, a monthly signal gives about 12 decisions a year per fund. The variables that survive best in GWZ (accruals, consumption growth, investment, short interest) need data the lab does not have.
7. **Equal-weight votes of simple timing rules:** I found no study that tests an equal-weight vote of a few price-only rules against its best member out of sample after costs. This is the same gap the fair-contests note reports.

---

## Per-paper entries

### 1. Welch and Goyal (2008)

- **Goyal, Welch (2008), "A Comprehensive Look at the Empirical Performance of Equity Premium Prediction"**, *RFS* 21(4):1455-1508. Peer-reviewed. Opened the [NBER w10483 page](https://nber.org/papers/w10483) (2004 working paper; the page misprints Goyal as "Goval"). Abstract only.
- **Question:** would any proposed predictor (dividend-price and earnings-price ratios, payout and issuing ratios, book-to-market, interest rates, cay) have beaten the prevailing historical mean in real time?
- **Result:** none did, and most did worse. The published abstract (search summary) adds that the models predicted poorly in and out of sample for 30 years, were unstable, and would not have helped an investor time the market.
- **Verdict for single predictors: DEAD** (and confirmed again in 2024, below).

### 2. Campbell and Thompson (2008)

- **Campbell, Thompson (2008), "Predicting Excess Stock Returns Out of Sample: Can Anything Beat the Historical Average?"**, *RFS* 21(4):1509-1531. Peer-reviewed. Opened the [NBER w11468 page](https://nber.org/papers/w11468) (July 2005). Abstract only.
- **Restrictions:** the sign of the coefficient and of the forecast premium; the published version also restricts coefficient size to steady-state values, for example via the Gordon growth model (search summary).
- **Result:** variables significant in-sample "generally have a better out-of-sample performance than a forecast based on the historical average" once restricted. The out-of-sample power is **small but economically meaningful**. A genuine predictor with a stable coefficient can perform poorly out of sample **for an extended period**.
- **Verdict: ALIVE as a method**, small effect. Dichtl et al. (below) find that, after snooping control, only sum-of-the-parts strategies remain robust.

### 3. Rapach, Strauss and Zhou (2010): combination forecasts

- **Rapach, Strauss, Zhou (2010), "Out-of-Sample Equity Premium Prediction: Combination Forecasts and Links to the Real Economy"**, *RFS* 23(2):821-862. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/oup/rfinst/v23y2010i2p821-862.html) (earlier file and this pass). Abstract only.
- **Result:** model uncertainty and instability impair single predictive regressions; combining "delivers statistically and economically significant out-of-sample gains relative to the historical average consistently over time". Two reasons: combining pools information while reducing forecast volatility, and the combined forecasts are linked to the real economy.
- **Data:** quarterly US returns and about 12 predictors, equal-weighted combinations of univariate models (search summary; out-of-sample R² and utility gains **not on any page I opened**).
- **After publication:** GWZ (2024) has no row for the combination; Dichtl et al. (2021) include published combination-type strategies and find almost all fail after snooping control (abstract does not list which).
- **Verdict: CONTESTED.**

### 4. Neely, Rapach, Tu and Zhou (2014): technical indicators with macro predictors

- **Neely, Rapach, Tu, Zhou (2014), "Forecasting the Equity Risk Premium: The Role of Technical Indicators"**, *Management Science* 60(7):1772-1791, doi 10.1287/mnsc.2013.1838. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/inm/ormnsc/v60y2014i7p1772-1791.html). Abstract only.
- **Result:** technical indicators show "statistically and economically significant in-sample and out-of-sample predictive power", matching or beating macro variables. **Technical indicators detect the typical decline in the premium near business-cycle peaks; macro variables detect the rise near troughs.** Combining both improves forecasts significantly.
- **Not on the page:** sample period, number and type of indicators, costs, asset-allocation results.
- **Re-test:** GWZ (2024) row **NRTZ** (monthly): in-sample coefficient t **1.61** (not significant), in-sample R² 0.47%, out-of-sample R² **0.20%** with one asterisk (the page gives no legend for asterisks).
- **Verdict: WEAKENED but ALIVE:** positive out of sample in the extended sample, insignificant in-sample.

### 5. Baetje and Menkhoff (2016): stability of technical against economic indicators

- **Baetje, Menkhoff (2016), "Equity premium prediction: Are economic and technical indicators unstable?"**, *International Journal of Forecasting* 32(4):1193-1207, doi 10.1016/j.ijforecast.2016.02.006. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:intfor:v:32:y:2016:i:4:p:1193-1207). Abstract only.
- **Result:** out of sample **1966-2014**, technical indicators deliver **stable** economic value, improving slightly over time and beating alternatives in many sub-periods. Economic indicators predict well **only until the 1970s**, including failure in the last crisis. A standard strategy on the technical forecasts earns an average **Sharpe ratio of 0.55 a year after transaction costs**, for any entry date. The cost level is not on the page.
- **Verdict: ALIVE** to 2014 (one paper; no later test besides GWZ's 0.20%).

### 6. Dichtl, Drobetz, Neuhierl and Wendt (2021): data snooping across published strategies

- **Dichtl, Drobetz, Neuhierl, Wendt (2021), "Data snooping in equity premium prediction"**, *International Journal of Forecasting* 37(1):72-94, doi 10.1016/j.ijforecast.2020.03.002 (erratum in 37(3)). Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:intfor:v:37:y:2021:i:1:p:72-94). Abstract only.
- **Result:** a comprehensive set of strategies, each reported to beat the mean, tested jointly with a multiple-testing correction: **almost all fail out of sample**. Only a few **sum-of-the-parts** strategies give robust, significant gains **after snooping control and transaction costs**. Number of strategies and sample are not on the page.
- **Verdict:** sum-of-the-parts **ALIVE** after correction; everything else in their set **DEAD**.
- **Data:** sum-of-the-parts needs dividend yield and earnings growth for the index (download; for example the Welch-Goyal data or Shiller's series).

### 7. Goyal, Welch and Zafirov (2024): the comprehensive re-test

- **Goyal, Welch, Zafirov (2024), "A Comprehensive 2022 Look at the Empirical Performance of Equity Premium Prediction"**, *RFS* 37(11):3490-3557, doi 10.1093/rfs/hhae044. Peer-reviewed. Opened the [results table on Ivo Welch's page](https://www.ivo-welch.org/home/card-eqpredict.html) (54 rows; columns: frequency, variable, paper, in-sample coefficient and t, half-sample coefficients, in-sample R², out-of-sample R²). The page says: "Most variables have already lost their empirical support, but a handful still perform reasonably well" and "Overall, the predictive performance remains disappointing." The UCLA summary (52-week note) adds that none of the survivors reliably beat buy-and-hold in investment tests.
- **Rows with positive, starred out-of-sample R² (monthly unless stated):** short interest (Rapach-Ringgenberg-Zhou 2016) **0.74%** (in-sample t −1.28); Neely et al. technical **0.20%**; T-bill rate (Campbell 1987) **0.14%**; inflation (Fama-Schwert 1977) 0.11%; Chen-Eaton-Paye (2018) 0.11%; consumption growth (Moller-Rangvid 2015) 6.85% (monthly row as printed); quarterly: Chava-Gallmeyer-Park 2.61%, Pollet-Wilson 1.09%, investment-capital ratio (Cochrane 1991) 2.26%; annual: accruals (Hirshleifer-Hou-Teoh 2008) 16.68% and 12.49%, cash flow 5.16%, Piazzesi-Schneider-Tuzel 0.59%.
- **Rows that bear on earlier lab notes (materially new evidence):**
  - Oil (Driesprong et al. 2008): t −1.47, out-of-sample R² **−0.12%** (lead-lag note).
  - The two Maio variables (JFM 2016 and RF 2013; one is the dispersion paper the regime note relies on; the page does not define the abbreviations): out-of-sample R² **−1.24% and −1.39%**. This weakens the regime note's "dispersion forecasts lower market returns out of sample".
  - Martin (2017) SVIX: in-sample t 1.69, out-of-sample R² **−2.90%**, which adds to the regime note's evidence that option-implied volatility levels predict poorly alone.
  - Huang-Jiang-Tu-Zhou (2015) aligned sentiment: in-sample t 2.66, out-of-sample **−1.24%**; Kelly-Pruitt (2013): t 3.44, out-of-sample **−2.21%**.
- **What the lab could compute from its own data:** technical indicators (prices, volume), the T-bill rate and inflation (CPI is a calendar the lab has, the index level is a download). The others need accounting, macro or short-interest data.

### 8. Other assets

- **Corporate bonds:** Lin, Wu, Zhou (2018), "Forecasting Corporate Bond Returns with a Large Set of Predictors: An Iterated Combination Approach", *Management Science* 64(9):4218-4238, doi 10.1287/mnsc.2017.2734. **Search summary of the abstract (UNVERIFIED; page not opened).** 27 macro, stock and bond predictors; corporate bond returns are "highly predictable" with an iterated combination, out of sample, with utility gains; the low-grade bond premium is the main source and forecasts the business cycle. Relevant to LQD and HYG; costs unknown.
- **The market from anomaly returns:** Dong, Li, Rapach, Zhou (2022), "Anomalies and the Expected Market Return", *JF* 77(1):639-681, doi 10.1111/jofi.13099. **Search summary (UNVERIFIED).** Long-short anomaly portfolio returns predict the market excess return out of sample (shrinkage and combination methods). Needs stock-level anomaly returns (download).
- **International:** US lagged returns predict foreign markets out of sample, in recessions (Rapach-Strauss-Zhou 2013; lead-lag note).
- **Treasuries and gold:** nothing opened in this pass.

### 9. Equal-weight votes of simple timing signals

- No opened study tests an equal-weight vote of a few simple price rules against the best single rule, out of sample, net of costs (the fair-contests note found the same gap).
- The nearest evidence: Neely et al. summarise 14 indicators (moving-average, momentum and volume rules per the paper's design; **count UNVERIFIED** on an opened page) by principal components, not by a vote; Baetje-Menkhoff's strategy uses the technical forecasts as a group, with Sharpe 0.55 after costs.
- The forecast-combination theory in the fair-contests note (simple averages beat estimated weights because weights are noisy) is the stated mechanism for why a vote might beat its members. It is a statistical mechanism, not a market one.

---

## Verdicts in one place

| Idea | Verdict | One line |
|---|---|---|
| Single macro predictors of the market | DEAD | Fail out of sample in WG 2008, GWZ 2024 and Dichtl 2021 |
| Combination of single-predictor forecasts | CONTESTED | Consistent gains in RSZ's sample; not in GWZ; nearly all published strategies fail Dichtl's snooping control |
| Technical indicators (alone or with macro) | WEAKENED (still ALIVE) | OOS R² 0.20% in GWZ with insignificant in-sample t; Sharpe 0.55 after costs to 2014 |
| Campbell-Thompson restrictions | ALIVE as a method, small | Improve forecasts, but gains are small and can be absent for long stretches |
| Sum-of-the-parts | ALIVE | Survives snooping control and costs (Dichtl); needs earnings and dividend data |
| Corporate-bond return combination | ALIVE in-sample | One paper, unverified abstract, no post-publication test |
| Equal-weight vote of simple price rules | No direct evidence | Gap in the literature |

## State variables named by the literature

- Business-cycle peaks (technical indicators) and troughs (macro variables) (Neely et al.).
- Recessions (combination and international gains concentrated there).
- Structural instability of coefficients (Campbell-Thompson; Welch-Goyal; GWZ half-sample columns).
- The 1970s break for economic indicators (Baetje-Menkhoff).
- Data snooping across published variants (Dichtl et al.).

## Data each idea would need

- Technical-indicator combinations: SPY (and other fund) closes and volume, monthly from 1993 (have).
- Macro combinations: the Welch-Goyal predictor set (free download from Goyal's site per common practice; not checked here), CPI levels, earnings and dividends.
- Corporate-bond combinations: bond-market predictors and LQD/HYG returns (HYG only from 2007).

## Could not verify

- RSZ 2010 out-of-sample R², utility gains and sample (no page showed them).
- Neely et al. indicator count and sample; Baetje-Menkhoff cost assumption.
- Lin-Wu-Zhou (2018) and Dong-Li-Rapach-Zhou (2022) abstracts (search summaries).
- The meaning of GWZ's asterisks (no legend on the page) and the Maio abbreviations.
- Whether any fund was launched to run combination forecasts (not checked).
