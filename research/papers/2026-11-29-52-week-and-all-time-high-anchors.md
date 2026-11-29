# Literature map: nearness to the 52-week high and to the all-time high as anchors

_Compiled 2026-11-29 by the literature scout for the lab. No earlier lab note covers this topic. The slow trend rule and sector intramonth momentum (H009, H022) are related, and I note the overlap. I did not open anything in `research/reports/` and did not look at any backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title (IDEAS, EconPapers, a journal or author page, or a firm page). **No PDF rendered in this run**, so I read **abstracts only** for every peer-reviewed paper here, plus one table on an author's web page (Goyal-Welch-Zafirov).
- "(snippet)" means a search-engine excerpt of a page I could not open: UNVERIFIED.
- **PRACTITIONER** means a brokerage or asset-manager note, not peer-reviewed.
- Words used below: **nearness to the 52-week high** is today's price divided by the highest price of the past 52 weeks (a number at most 1). **Nearness to the all-time (historical) high** is today's price divided by the highest price ever. An **anchor** is a reference price that investors compare news against. **Out-of-sample R²** compares a predictor's forecasts with the historical-average forecast, using only data available at each date; a negative value means the predictor did worse than the average.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **The market-level result of Li and Yu (2012) did not survive its first comprehensive re-test.** Li and Yu found that nearness of the Dow to its 52-week high predicts *higher* market returns, and nearness to its historical high predicts *lower* returns. In Goyal, Welch and Zafirov's re-test (RFS 2024, samples extended to the early 2020s), the two variables have in-sample t-statistics of **0.40 and −0.32** and out-of-sample R² of **−0.57% and −0.07%**. Both fail.
2. **The stock-level 52-week-high effect (George and Hwang 2004) is borderline in replication.** Its original long-short t-statistic is 2.00, and Chen and Zimmermann note that small, immaterial changes move it near the 1.96 cut-off (snippet). It is a cross-sectional, long-short stock result.
3. **The version closest to sector funds is industry-level, gross of costs, long-short, and ends in 2009.** Hong, Jordan and Liu (2015): buying the 6 of 20 industries closest to their 52-week highs and selling the 6 furthest earned 0.60% a month gross, 1963-2009, with about two-thirds from the long side (CXO summary). I found no test on sector ETFs or after 2009.
4. **Record highs are attention events, and the in-sample effect is a next-day dip.** Yuan (2015): market-wide attention events, including Dow record highs, are followed by heavy selling by individuals when the market is high, which lowers market returns by **19 bp on the following day**. Only in-sample evidence exists, per a later paper (snippet).
5. **Practitioner counts find forward returns after all-time highs about equal to other days.** Fidelity (S&P 500 since 1920): the 1-year average after an all-time-high close is about 9.9%, only about 10 bp more than other days. These are brokerage notes, unadjusted for overlap or risk.
6. **The lab's own history limits the all-time-high variable.** Each fund's all-time high can only be measured from its launch: SPY from 1993, the sector SPDRs from late 1998, the bond funds and GLD from the early 2000s, HYG from 2007. Li and Yu used the Dow's history going back far earlier. An index-level all-time high needs index history (a download).
7. **Overlap with trend rules.** A price near its 52-week high has, by construction, risen over the past year. So any 52-week-high rule on 21 funds overlaps strongly with time-series momentum and slow trend rules the lab already drafted. The academic claim is that the anchor *adds* to past returns at stock level (George and Hwang). That has not been tested at fund level in anything I opened.

---

## Exact definitions found in the sources

| Variable | Definition | Source |
|---|---|---|
| Nearness to the 52-week high (stocks) | Current price divided by the highest price over the past 12 months. Winners are the top 30% by this ratio, losers the bottom 30% | George and Hwang 2004 (snippet) |
| Industry nearness to the 52-week high | Current industry index level divided by its 52-week high, using monthly closes and rolling 52-week *intraday* highs; 20 value-weighted SIC industries; buy top 6, sell bottom 6, hold 6 months | Hong, Jordan, Liu 2015, via CXO (secondary) |
| Market nearness to the 52-week high and to the historical high | Dow index level divided by its 52-week high, and by its historical high. The exact construction (daily or month-end prices, overlapping horizons) is **not on the opened page** | Li and Yu 2012, abstract |
| Market-wide attention event | Dow record highs and front-page stock-market news | Yuan 2015, abstract |
| All-time-high close (practitioner) | An S&P 500 close above every earlier close | Fidelity 2026 note |

---

## Per-topic entries

### 1. Market level: nearness to the 52-week high and to the all-time high

- **Li and Yu (2012), "Investor attention, psychological anchors, and stock return predictability"**, *Journal of Financial Economics* 104(2):401-419, doi 10.1016/j.jfineco.2011.04.003. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:401-419). Abstract only.
  - **Question:** do anchors explain under- and overreaction at the level of the whole market?
  - **Result:** "nearness to the 52-week high positively predicts future aggregate market returns", while nearness to the historical high predicts them *negatively*. The proxies carry information beyond macroeconomic predictors, hold across the G7, and survive Monte Carlo checks and the NYSE/Amex index.
  - **Mechanism claimed:** traders underreact to news when the market is near its 52-week high (they treat it as a ceiling), and overreact near a historical high (attention).
  - **Not on the page:** sample period, horizon, coefficients and t-statistics (UNVERIFIED).
- **Goyal, Welch, Zafirov (2024), "A Comprehensive 2022 Look at the Empirical Performance of Equity Premium Prediction"**, *Review of Financial Studies* 37(11):3490-3557 (per the IDEAS listing in search results), doi 10.1093/rfs/hhae044. Peer-reviewed. I opened [Ivo Welch's paper page](https://www.ivo-welch.org/home/card-eqpredict.html), which carries the working-paper title "A Comprehensive Look at the Empirical Performance of Equity Premium Prediction II" (SSRN 3929119) and a results table.
  - **Design:** re-tests 29 variables from 26 papers published after 2008, plus the original 17, extending each paper's sample forward.
  - **Li and Yu rows:** **LYdtoy**: in-sample coefficient 0.17, t = 0.40, R² 0.10%, out-of-sample R² −0.57%. **LYdtoat**: coefficient −0.09, t = −0.32, R² 0.03%, out-of-sample R² −0.07%. The page does not define the abbreviations; from the names and the Li-Yu source they are distance to the 52-week high and to the all-time high (my reading).
  - The data frequency of the table is not stated on the page (UNVERIFIED; the paper reports several).
  - **Context:** the [UCLA Anderson Review summary](https://anderson-review.ucla.edu/46-possible-stock-market-strategies-from-academics-get-a-retest) (9 Mar 2022, opened) says the original findings replicated on the original data for all but two papers, and that with data to December 2020 only 5 of 46 variables were significant out of sample. None of the five reliably beat buy-and-hold in the investment tests.
- **Yuan (2015), "Market-wide attention, trading, and stock returns"**, *JFE* 116(3):548-564, doi 10.1016/j.jfineco.2015.03.006. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v116y2015i3p548-564.html). Abstract only.
  - **Result:** on attention-grabbing days (Dow record highs, front-page market stories), investors sell heavily when the market is high, in aggregate and household data. This lowers market returns by **19 bp on the days after** such events. The sample period is not on the page.
  - A later paper says Li and Yu and Yuan appear to be the only aggregate attention-predictability studies and both are in-sample only (snippet).
- **PRACTITIONER:** Fidelity Capital Markets Strategy Group, "Are stock market record highs a warning sign?", updated 24 Aug 2026, [page](https://institutional.fidelity.com/advisors/insights/series/fidelity-market-signals-weekly/are-stock-market-record-highs-a-warning-sign), opened. S&P 500 since 1920, FactSet data to 30 Jun 2026. Average forward returns after all-time-high closes: about 9.9% (1 year), 36% (3 years), 63% (5 years), versus about 10 bp, 420 bp and 420 bp more than other days. Overlapping windows, no risk adjustment, no costs. Similar claims by Schwab and J.P. Morgan appeared only in search excerpts (UNVERIFIED; the Schwab page refused access).
- **Own sample vs after vs after publication:** strong in Li and Yu's sample (per the paper and GWZ's replication on the original data); insignificant even in-sample once the sample is extended, and negative out of sample (GWZ). Yuan's next-day effect has no post-publication test that I found.
- **Fund launched:** none found.
- **Verdict: DEAD** for the Li-Yu monthly market-timing predictors (both fail in-sample and out of sample in the extended re-test). **CONTESTED** for Yuan's next-day dip after record highs (in-sample only, untested since).
- **State variables named:** investor attention (front-page news, record highs); the level of the market (selling happens when the market is high, Yuan).

### 2. Stock and industry level: the 52-week high as a momentum anchor

- **George and Hwang (2004), "The 52-Week High and Momentum Investing"**, *Journal of Finance* 59(5):2145-2176. Peer-reviewed. **UNVERIFIED on an opened page**: I could not open a record page this run; the bibliographic details are consistent across several search results.
  - Per search excerpts of the paper: nearness to the 52-week high predicts returns better than past returns do, and its forecasts do not reverse in the long run. Winners and losers are the top and bottom 30% by the ratio of price to 52-week high (snippet).
  - **Replication:** Chen and Zimmermann's open-source replication (Critical Finance Review 11(2), 2022; Fed FEDS 2021-037) lists the 52-week high as a "likely predictor" with an original t-statistic of 2.00, and notes that an immaterial change can push it near 1.96 (snippet; the reproduced t-statistic was not visible).
- **Hong, Jordan, Liu (2015), "Industry information and the 52-week high effect"**, *Pacific-Basin Finance Journal* 32:111-130, doi 10.1016/j.pacfin.2015.02.011. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/pacfin/v32y2015icp111-130.html) and the [CXO summary](https://www.cxoadvisory.com/technical-trading/the-industry-52-week-high-effect/) of the March 2011 version (secondary).
  - **Result:** the 52-week-high effect is not explained by risk factors. It comes mainly from underreaction to *industry* news, more for good news. An industry-level 52-week-high strategy beats the stock-level one.
  - **Numbers (CXO):** NYSE/AMEX/NASDAQ stocks, July 1963 to 2009, 20 industries; top-6 minus bottom-6 industries earned **0.60% a month gross** against 0.43% for the stock-level version. The long side contributed about twice the short side. January was −0.94% for industries. Robust across subperiods and controls. No t-statistics shown; no costs.
  - **State variables:** works for stocks with high industry betas and high R² on factor models; sophisticated institutions trade with the effect.
- **Du (2008), "The 52-week high and momentum investing in international stock indexes"**, *Quarterly Review of Economics and Finance* 48(1):61-77. Search results only (**UNVERIFIED**). Using country indexes, momentum and reversal coexist, against George and Hwang's claim that they are separate. A later paper describes Du as finding that 52-week-high profits in 18 indexes reverse in the long run (snippet).
- **Wang and Lien (2023)**, *North American Journal of Economics and Finance* 67:101904, opened [IDEAS record](https://ideas.repec.org/a/eee/ecofin/v67y2023ics106294082300027x.html). Taiwan stocks: the lottery-stock anomaly lives mostly in stocks far from their 52-week highs, read as investors treating the 52-week high as a price ceiling. Stock level, abstract only.
- **Goyal, Jegadeesh, Subrahmanyam (2025), "Empirical determinants of momentum: a perspective using international data"**, *Review of Finance* 29(1):241-273, opened [journal page](https://academic.oup.com/rof/article/29/1/241/7772889) (first 100,000 characters). Limited attention (information arriving in small pieces) is the reliable driver of momentum internationally; momentum is stronger in rising and less volatile markets. The opened part does not discuss the 52-week high.
- **Own sample vs after:** the stock-level effect is borderline in replication; the industry version has no test after 2009 that I found; no sector-ETF or index-ETF test found (UNVERIFIED as a negative).
- **Fund launched:** none found.
- **Verdict: WEAKENED** (stock level, borderline replication). **CONTESTED** at industry and index level (one gross long-short paper ending 2009; conflicting international evidence; nothing on ETFs).
- **State variables:** industry beta and industry news (Hong et al.); investor sentiment (a Taiwan study, snippet); rising and low-volatility markets for momentum generally (Goyal et al. 2025).

---

## Conflicting findings

- **The sign at the all-time high.** Li and Yu: nearness to the historical high predicts *lower* returns. Practitioner counts (Fidelity, S&P 500 since 1920): returns after all-time-high closes are slightly *higher* than on other days. GWZ: no predictive power either way in the extended sample. The horizons and constructions differ.
- **Momentum versus reversal after nearness to highs.** George and Hwang: no long-run reversal. Du (2008, international indexes): momentum and reversal coexist and 52-week-high profits reverse (snippet).
- **Next day versus next year.** Yuan finds a 19 bp dip on the day after record-high attention events, while the practitioner notes find no 1-year penalty after record highs. Both can be true; they measure different horizons.

## Data each version needs

- **From the lab's daily closes:** each fund's 52-week high and nearness ratio (since each launch); each fund's own all-time high (truncated at launch); next-day returns after a fund's new high.
- **Needs a download:** the Dow, S&P 500 and sector index histories before the funds launched, to rebuild Li and Yu's variables and an index-level all-time high; front-page news or attention data for Yuan's event definition; stock-level data for George and Hwang or Hong et al.

## Could not verify (open these before relying on them)

- George and Hwang (2004): no record page opened; all details are snippets.
- Li and Yu (2012): sample period, horizon, coefficients and the exact construction.
- GWZ table frequency, and the meaning of the abbreviations dtoy and dtoat (inferred from the names).
- Chen and Zimmermann's reproduced t-statistic for the 52-week high.
- Du (2008) abstract and the "18 indexes reverse" description.
- The "only in-sample evidence" remark about Li-Yu and Yuan (snippet).
- Schwab and J.P. Morgan all-time-high figures (snippets; Schwab page refused access).
