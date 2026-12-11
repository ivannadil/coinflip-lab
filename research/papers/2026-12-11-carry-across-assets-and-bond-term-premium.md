# Literature map: carry across asset classes and the Treasury term premium (KMPV "Carry", bond-slope timing, credit and equity carry, ETF yields, the record after publication, FRED data)

_Compiled 2026-12-11 by the literature scout.

**Graveyard check first.** `STRATEGY_REGISTRY.md` has no carry or term-premium hypothesis. This mechanism has never been tried here, so this is a first look, not a re-research. The nearest relatives in the registry are:
- H035: split capital between SPY and IEF by a vote of a credit signal and the T-bill rate. REJECTED.
- H022: five asset-class funds above their ten-month average. REJECTED.
- H004 and H007: SHADOW. Calendar trades in the same bond funds.

**Already covered elsewhere.**
- `2026-11-29-combination-forecasts-and-votes.md` covers the term spread, the T-bill rate and the dividend-price ratio as single predictors of the stock market. Goyal-Welch-Zafirov 2024 gives the term spread an out-of-sample R² of 0.02% and the T-bill rate 0.14%. This file does not redo that.
- `2026-11-29-regime-variables-volatility-credit-dispersion.md` reports that high-yield spreads show little power for next-month SPY returns.

I did not open `research/memory/` or `research/reports/` and looked at no backtest result._

**How to read this file.**
- "Full text" means I rendered and read the whole paper. "Abstract" means I opened a page that confirms authors, year, title and abstract, and nothing more.
- "(search summary)" means content from a search-engine summary of a page I did not open: **UNVERIFIED**.
- "(chart reading)" means I read the number off a chart. It is approximate.
- Words used, defined once:
  - **Carry**: what an asset returns if market prices do not move. Koijen, Moskowitz, Pedersen and Vrugt (**KMPV**) define it as the return on a futures contract if the spot price stays the same.
  - **Bond carry**: the bond's yield minus the short rate (the **slope**), plus **roll-down**. Roll-down is the price gain as the bond ages into a shorter maturity, which on an upward-sloping curve has a lower yield.
  - **Term spread** or **slope**: a long yield minus a short yield. In this file it is 10-year minus 3-month unless stated.
  - **Excess bond return**: the bond's return minus the T-bill return over the same period.
  - **Cross-sectional carry**: within one asset class, long the high-carry assets and short the low-carry ones. Dollar-neutral, rank-weighted, monthly.
  - **Time-series carry (timing)**: long one asset when its own carry is positive (or above its average), **short** otherwise. I found no published version that is long-or-cash.
  - **Expectations hypothesis (EH)**: a long yield equals the average expected future short rate plus a constant. Under EH the slope cannot predict excess bond returns.
  - **Spanning hypothesis**: everything that predicts bond returns is already in today's yield curve (its level, slope and curvature).
  - **Certainty-equivalent (CER) gain** and **performance fee**: the yearly return a mean-variance investor would give up to use a forecast instead of the benchmark forecast. GISW is a related measure.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **Published carry is a long-short futures strategy.**
   - The strong numbers come from ranking 10 to 24 futures within an asset class, going long the top and short the bottom, with leverage. The KMPV global carry factor has a Sharpe ratio of 1.20 over 1983-2012.
   - The lab can short nothing and has no futures.
   - Two pieces map onto long-only funds: the **Treasury slope** (bond carry in one country, through time) and the **credit spread** (HYG and LQD against IEF). KMPV test neither in a long-only form.
2. **For government bonds, carry is almost the term spread.**
   - In KMPV the bond carry strategy is **94.4% correlated** with a plain yield-spread strategy and adds no significant alpha over it (t 1.22).
   - Two long-history studies define bond carry simply as "10-year yield minus 3-month rate": Ilmanen et al. 2021 and Baltussen et al. 2021. That is the lab's T10Y3M.
3. **The slope predicts excess Treasury returns in sample, and this survives robust inference. Its value to a real-time investor does not clearly survive.**
   - Bauer and Hamilton (2018): slope predictability is real and consistent with the spanning hypothesis. But in 1985-2016 the slope's own t-statistic ranges from 1.56 to 3.32 across specifications.
   - Thornton and Valente (2012): forward-spread forecasts gave no economic value out of sample over 1970-2010 (performance fees about −1% a year recursively). They beat the no-predictability benchmark only in the 1970s.
   - Sarno, Schneider and Wagner (2016): no out-of-sample economic value over EH.
4. **How big is the effect long-only?** No paper I opened tests "own IEF when 10y−3m is high, otherwise bills". The closest analogues:
   - **Andreasen et al. (2021)**: monthly forecasts, portfolio weights between 0 and 1.5, no shorting. Out-of-sample CER gains of **0.32% a year (2-year bond) to 1.30% (10-year)**. **None is significant** (largest t 1.56).
   - **Newfound Research (2018, blog, gross)**: long or short a 10-year Treasury against bills, using the 10y−1y spread's rank in its prior 10 years, 1972-2018. Excess return 2.6% against 2.1% for buy-and-hold; Sharpe 0.33 against 0.27. No long-or-cash version.
   - **KMPV Table 6**: US Treasury timing, long or short. Sharpe 0.60 with the signal measured against zero, or 0.31 against its expanding mean. No long-only version.
5. **The slope's sign flips near turning points** (Andreasen et al.).
   - In recessions, identified in real time by a manufacturing PMI below 44.5, the slope coefficient on monthly excess Treasury returns turns **negative**: −2.59 for 2-year and −1.13 for 10-year bonds.
   - In expansions it is positive: 0.41-0.50, t about 3 to 4.6.
   - Without the switch, the plain monthly slope regression is not significant for 2- to 5-year bonds (t 1.22 for 2-year) and has R² of at most 1.7%.
6. **Bond carry shrank after the 1980s, in the US and across countries.**
   - Ilmanen et al. (2021), cross-country bond carry: Sharpe 0.96 in 1926-72, 1.26 in 1973-82, **0.37 in 1984-2020**. The drop from before to after is significant (t −2.70). Structural break: January 1986.
   - Thornton and Valente: the forecasts did worst in the 2000s.
   - In KMPV's own 1983-2012 sample, the passive equal-weight bond long (Sharpe 0.74) beat the bond carry ranking (0.52).
7. **Credit carry exists in sample, but it is crash-shaped, and the best credit-timing variables are not the spread.**
   - In KMPV, credit carry (spread plus roll-down, duration-adjusted) has a Sharpe of 0.47. Ranking on the raw yield spread gives only 0.07.
   - Credit carry returns have kurtosis 18 and "extreme negative returns ... around recessions".
   - Greenwood and Hanson (2013) and López-Salido, Stein and Zakrajšek (2017): falling issuer quality and aggressive credit pricing predict low credit returns and later spread widening.
8. **Equity-index carry is weak over long samples.**
   - KMPV's Sharpe of 0.91 uses dividend yields implied by futures prices, 1988-2012.
   - Over 1926-2020 Ilmanen et al. get **0.17 (t 1.70)**, and 0.16 after 1984.
   - The US time-series version (dividend yield and T-bill rate) is already DEAD in the lab's Goyal-Welch note.
9. **ETF yields: I found no published test of cross-asset carry built from ETF distribution yields or SEC yields among a few asset-class funds.**
   - The closest is Newfound (2019), within 17 fixed-income ETFs: carry = yield-to-worst minus the risk-free rate, about two decades, gross.
   - Higher carry came with higher return and higher volatility. Scaling carry by risk did not help.
10. **After publication.**
    - Ilmanen et al.'s 1984-2020 period includes the whole KMPV sample. Multi-asset carry there has a Sharpe of 0.73 (against 1.11 in 1973-82), with no significant decay from arbitrage (p 0.31).
    - The two pure-carry exchange-traded products are gone. The iPath currency carry ETN was delisted in April 2018. Invesco's G10 currency carry fund (DBV) was wound down in March 2023 because it was small relative to its costs.
    - AQR's multi-style fund (QSPIX) lost money in 2018-2020 and recovered afterwards. Carry is one of its four styles. The yearly numbers are from a search summary, and AQR blames value, not carry.
11. **The 2022-2024 rate shock and inversion are not in any peer-reviewed out-of-sample test I found.**
    - The 10y−3m spread was positive until **25 October 2022** and stayed inverted until **13 December 2024** (US Bank page; T10Y3M itself can confirm).
    - So a rule keyed to a positive slope held duration through most of the 2022 rise in yields. How much that cost is a fact in the lab's own IEF bars, not in the literature.
12. **Data.**
    - All slope inputs are free on FRED with long histories: T10Y3M from 1982, DGS10 from 1962, DTB3 from 1954, and monthly series from 1934 and 1953.
    - Credit-spread history before 2023 must come from Moody's series (BAA10Y daily from 1986, monthly from 1953). FRED now shows only the last three years of the ICE BofA high-yield and investment-grade spreads.

---

## Per-paper entries

### A. Carry across asset classes

### 1. Koijen, Moskowitz, Pedersen and Vrugt (2018), "Carry"

- **Koijen, Moskowitz, Pedersen, Vrugt (2018), "Carry"**, *Journal of Financial Economics* 127(2):197-225, DOI [10.1016/j.jfineco.2017.11.002](https://doi.org/10.1016/j.jfineco.2017.11.002). Peer-reviewed.
  - Opened the [NBER w19325 page](https://www.nber.org/papers/w19325) (August 2013, revised December 2013).
  - Read the **full text** of the [accepted manuscript](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf).
- **Question:** does an asset's carry predict its return in every major asset class, both across assets and over time?
- **Carry definitions:**
  - **General:** C = (S − F)/F for a fully collateralized futures position. This is the return if the spot price does not change.
  - **Equity indexes:** the expected dividend yield implied by futures prices, minus the local risk-free rate. It looks forward and is not the trailing dividend-price ratio.
  - **Government bonds:** for a synthetic 10-year zero-coupon bond future, carry = (forward rate minus risk-free rate)/(1 + risk-free rate). That is approximately (yield minus short rate) minus modified duration times the drop in yield as the bond's maturity shortens: the slope plus roll-down. A separate **slope** strategy trades 10-year-minus-2-year positions.
  - **US Treasury maturities:** duration-adjusted carry across CRSP maturity buckets from 1-12 months to 61-120 months, computed from Gürkaynak-Sack-Wright yields. TLT's 20-plus-year maturities lie outside these buckets.
  - **Credit:** spread plus roll-down on the credit curve, duration-adjusted. The universe is Barclays US investment-grade indexes (AAA, AA, A, BAA), intermediate (duration about 5) and long (about 10).
  - **Commodities:** the slope of the futures curve (convenience yield minus the risk-free rate).
  - Also currencies (interest-rate differential) and index options.
- **Data and samples:**
  - 13 equity index futures, March 1988 to September 2012.
  - 10 government bonds as synthetic 10-year futures, from November 1983. Their correlation with actual futures is above 0.95.
  - US Treasuries by maturity, August 1971 to September 2012.
  - Credit indexes, January 1973 to September 2012.
  - 24 commodities from January 1980; 20 currencies from November 1983; options January 1996 to December 2011.
- **Returns:** monthly futures or synthetic-futures excess returns, rebalanced monthly.
  - "carry1m" uses current carry.
  - "carry1-12" averages the last 12 months. This smooths dividend seasonality and cuts turnover.
- **Cross-sectional results (Table 2A, carry1m, Sharpe ratio; the passive equal-weight long in the same class for comparison):**

| Asset class | Mean (%/yr) | Volatility | Sharpe | Passive | Notes |
|---|---|---|---|---|---|
| Equity indexes | 9.58 | 10.48 | 0.91 | 0.33 | a trailing D/P ranking: 0.36 |
| Government bonds, 10-year level | 3.85 | 7.45 | 0.52 | **0.74** | passive beat carry |
| Government bonds, 10y−2y slope | 0.68 | 0.66 | 1.03 | | |
| US Treasury maturities | 0.46 | 0.67 | 0.68 | 0.57 | kurtosis 10.46 |
| Credit | 0.24 | 0.52 | 0.47 | 0.34 | raw yield-spread ranking 0.07; skew 1.31, kurtosis 18.18 |
| Commodities | | | 0.60 | 0.08 | |
| Currencies | | | 0.68 | | skew −0.68 |
| Global carry factor | 7.18 | 5.96 | **1.20** | 0.40 | skew −0.03, kurtosis 5.40 |

  - The average Sharpe across asset classes is 0.78.
  - carry1-12 Sharpe: equities 0.58, bond level 0.46, slope 0.35, Treasuries 0.78, commodities 0.65, currencies 0.55, credit 0.46, global factor 1.12.
- **Panel predictive regressions (Table 4; coefficient on carry, t-statistic in brackets):**
  - Significant: equities 1.22 (4.18); bond level 1.44 (3.08); slope 0.81 (4.91); Treasuries 0.45 (2.65); currencies 1.09 (2.69); puts 0.60 (4.16).
  - Credit: 1.46 (2.01), and 2.07 (2.97) without fixed effects.
  - Not significant: commodities 0.01 (0.13); calls 0.16 (0.77).
  - With contract fixed effects only, Treasuries fall to 0.60 (1.68), not significant. This is my reading of a rotated table.
- **Is carry just a known signal? (Table 3, spanning tests):**
  - **Bonds:** the carry strategy has beta 0.91 (t 24.16) on a yield-spread strategy and alpha 0.05 (t 1.22). The correlation is 94.4%.
  - **Equities:** carry has alpha of 0.77% a month over a D/P strategy (t 4.36). The correlation is 9%.
  - **Credit:** alpha 0.02 (t 2.96).
- **Time-series timing results (Table 6; long or short each asset; Sharpe with the signal measured against zero / against its expanding mean):**
  - equities 0.41 / 0.75; bond level 0.65 / 0.69; slope 0.44 / 0.46;
  - **US Treasuries 0.60 / 0.31** (the mean version has skew −1.26 and kurtosis 22.34);
  - commodities 0.40 / 0.75; currencies 0.78 / 0.53; credit 0.64 / 0.59; global factor 0.93 / 0.94.
  - **No long-only or long-or-cash version is reported.**
- **Average carry against next month's average return (Table 5, correlation):** equities 8.7%, bonds 10.6%, Treasuries 9.1%, credit 18.5%, currencies 16.4%.
- **Costs (Table 9; Sharpe at 0, 1, 2 and 5 times the estimated half-spread):**
  - Treasuries carry1m: 0.68, 0.63, 0.57, 0.39 (annual turnover 2.5).
  - Treasuries carry1-12: 0.78, 0.76, 0.75, 0.71 (turnover 0.5).
  - Bond level: 0.52 falling to 0.49. Equities: 0.91 falling to 0.82.
  - Puts collapse, from 1.80 to −2.71.
- **Risk exposures (Table 11):**
  - Treasury carry loads **positively** on volatility shocks (0.10, t 2.37), with alpha 0.94% a month (t 5.98). It behaves like a hedge.
  - Currency carry loses when volatility rises (−0.15, t −4.46) and loads on liquidity (2.19, t 3.01).
  - Credit carry loads on liquidity (3.89, t 3.34).
  - The estimated price of volatility risk is −2.28 (t −2.65); of liquidity risk, 0.16 (t 3.53).
  - Downside betas are significant for the bond level strategy (0.36, t 2.28), commodities, currencies and options.
- **Crashes and recessions:**
  - The global carry factor's worst drawdowns: August 1972 to September 1975, March 1980 to June 1982, and August 2008 to February 2009. May 1997 to October 1998 is the third-longest.
  - These coincide with global recessions, and every carry strategy does poorly in them.
  - Depths, from my chart reading of their Fig. D.1: about −27% in 1980-82, about −20% in 1974-75, about −6.5% in 2008-09.
  - Negative skew belongs to currencies and options. Credit carry has "extreme negative returns ... around recessions", followed by even larger positive returns.
- **Mechanism claimed:** carry is a model-free measure of expected return if prices stay unchanged. It predicts returns because expected returns vary. The premium is partly pay for global-recession and liquidity risk.
- **Limits:**
  - Long-short and leveraged; futures or synthetic futures only.
  - Most classes start in the 1980s.
  - The bond results are cross-sections of 10 countries, not a timing test in one country.
  - Moskowitz and Pedersen have been AQR principals, and AQR runs carry products.
- **Verdict (cross-sectional multi-asset carry): ALIVE.** See the after-publication record below.

### 2. KMPV, May 2012 draft

- **Koijen, Moskowitz, Pedersen, Vrugt (2012 draft), "Carry"**, working paper. Not peer-reviewed in this form. Read the **full text** of the [May 2012 draft](https://www.fmg.ac.uk/sites/default/files/2020-08/Ralph-Koijen-paper.pdf). Its sample runs to February 2011.
- Sharpe ratios by asset class are 0.5 to 0.9. The diversified carry portfolio has 1.41.
- **Aggregate bond carry did not predict the passive bond return.** The coefficients are 0.72 (t 0.65) and 1.11 (t 0.96).
  - For comparison: equities 1.84 (t 1.49) and 3.38 (t 2.10); currencies about 2.5 (t about 3.0).
- **The "carry of the carry trade"** did not predict carry-trade returns (Table 7). This is how far the longs' carry exceeds the shorts'.
- **Downturns** as defined there: August 1992 to March 1993, April 1997 to December 1998, June 2007 to January 2009.
  - Passive fixed income returned 12.76 (annualized, their units) in downturns against 2.90 otherwise. Bonds were the hedge.
  - Carry's losses in downturns came mostly from its passive component.
- These numbers changed in the published version (item 1). I report them because the aggregate bond timing result is the closest thing in KMPV to the lab's question.

### 3. Ilmanen, Israel, Lee, Moskowitz and Thapar (2021), a century of factor premia

- **Ilmanen, Israel, Lee, Moskowitz, Thapar (2021), "How Do Factor Premia Vary Over Time? A Century of Evidence"**, *Journal of Investment Management* 19(4):15-57.
  - JOIM is a practitioner-academic journal. I did not confirm its review process.
  - All five authors list AQR. Moskowitz also lists Yale and NBER.
  - Read the **full text** ([AQR PDF](https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JOIM_How-Do-Factor-Premia-Vary-Over-Time.pdf)). SSRN 3400998 not opened.
- **Question:** do the value, momentum, carry and defensive premia hold before, during and after their original samples? Do they vary with the economy, and can they be timed?
- **Carry definitions** (KMPV's):
  - Equity indexes: the futures-to-spot discount; **before 1990, the dividend yield in excess of cash**.
  - **Bonds: "the 10-year term spread (10-year yield minus 3-month interest rate)"**. This is the same slope as the lab's.
  - Commodities: nearest versus next contract.
  - Currencies: the 3-month rate differential.
- **Data:** monthly, July 1926 to November 2020 (currencies from 1974).
  - Equity indexes of 23 countries, government bonds of 13 nations, 20 currencies, 30 commodities.
  - Sources: Global Financial Data, Bloomberg, Datastream.
- **Construction:** rank-weighted, dollar-neutral long-short within each class. Classes are combined by inverse 36-month volatility. Gross of costs.
- **Century results (Table 1, carry):**

| Asset class | Mean | Volatility | Sharpe | t | Skew | Kurtosis |
|---|---|---|---|---|---|---|
| Commodities | 4.6% | 16.8% | 0.28 | 2.58 | −0.5 | 2.5 |
| Equity indexes | 2.2% | 12.8% | **0.17** | **1.70** | −0.5 | 4.1 |
| Fixed income | 2.9% | 4.4% | **0.65** | **6.33** | 0.3 | 8.4 |
| Currencies (from 1974) | 2.8% | 6.6% | 0.42 | 2.90 | −0.6 | 3.4 |
| All asset classes | 2.6% | 4.5% | 0.57 | 5.54 | −0.4 | 3.6 |

- **Before, during and after the original sample (Table 2, Panel C; returns scaled by prior 36-month volatility).**
  - The "original sample" for carry is 1973-1982: Meese-Rogoff (1983) and Fama (1984), on the forward-premium puzzle in currencies.
  - So "post" means 1984-2020 and **contains the whole KMPV sample**. It is not a test of the years after KMPV's publication.

| Carry in | Pre (1926-72) | Original (1973-82) | Post (1984-2020) | Post minus pre (t) |
|---|---|---|---|---|
| Commodities | 0.21 | 0.40 | 0.58 | 0.37 (1.56) |
| Equity indexes | 0.29 | 0.22 | 0.16 | −0.13 (−0.59) |
| **Fixed income** | **0.96** | **1.26** | **0.37** | **−0.60 (−2.70)** |
| Currencies | n/a | 0.33 | 0.51 | |
| All asset classes | 0.72 | 1.11 | 0.73 | 0.02 (0.08) |

  - Joint F-tests:
    - Original versus out-of-sample: p = 0.24.
    - Overfitting (original minus pre): p = 0.39.
    - Arbitrage decay (post minus pre): p = 0.31.
    - Out-of-sample carry is "about three-quarters" of the original.
  - Structural-break tests (Table B2):
    - The multi-asset carry mean changes by decade (p = 0.002).
    - Fixed-income carry breaks over 20-year periods (p = 0.019).
    - The sup-Wald break date for fixed-income carry is **January 1986**.
- **Macro exposure (Table 3):** no carry coefficient survives a Bonferroni correction. The largest are:
  - lagged equity-market volatility: +0.0862 (t 2.08);
  - lagged global slope (10-year minus 1-year): +0.1340 (t 1.85);
  - lagged contraction dummy: −0.0085 (t −2.23).
  - Carry's correlation across asset classes is lower in high-volatility periods and slightly lower in recessions (Fig. 3).
- **Timing:**
  - The carry factor's own "characteristic spread" is a weak timing signal (information ratio 0.09, not significant).
  - Across all signals, real-time timing adds little. Break-even trading costs are about 2 basis points per dollar traded.
- **Mechanism claimed:** the premia are not data-mined, as the pre-sample evidence shows, and have not been arbitraged away. Macro risk does not explain how they vary over time.
- **Limits:**
  - Long-short and gross, written by a firm that sells these strategies.
  - The bond carry factor ranks countries by term spread. It is not a US timing rule.
  - Years after 2018 are not reported separately.
- **Verdicts:** multi-asset carry **ALIVE**. Cross-country bond carry **WEAKENED**: the drop after 1984 is significant.

### 4. Baltussen, Swinkels and van Vliet (2021), "Global factor premiums"

- **Baltussen, Swinkels, van Vliet (2021), "Global Factor Premiums"**, *Journal of Financial Economics* 142(3):1128-1154, DOI [10.1016/j.jfineco.2021.06.030](https://doi.org/10.1016/j.jfineco.2021.06.030). Peer-reviewed.
  - Opened the abstract (EconPapers) and Robeco's [presentation slides](https://alphaarchitect.com/wp-content/uploads/2021/03/2021-03-25-AlphaArchitect-event_GFP_GuidoBaltussen_Robeco.pdf).
  - Did not read the paper.
- **Carry definitions (slides):**
  - Equities: the futures-implied dividend yield minus the risk-free rate. Before futures existed, it is estimated from total-return minus price indexes.
  - **Government bonds: "10-year -/- 3-month yield"**.
  - Currencies: the 3-month rate differential.
  - Commodities: the slope of the futures curve.
  - Construction: rank weights, volatility scaling, monthly.
- **Data:** about 1800 to 2016. The pre-sample runs about 1800-1980; the replication sample about 1981-2011.
- **Results (chart readings, approximate):**
  - Multi-asset carry: Sharpe about 1.07 in the replication sample, about 0.88 out of sample (1800-1980).
  - Pre-sample by class: equities about 0.55 (p 0.00), bonds about 0.56 (p 0.00), commodities about 0.19 (p about 0.67), currencies about 0.49 (p 0.00).
  - Replication sample by class: equities about 1.03 (p 0.00), **bonds about 0.47 (p 0.36)**, commodities about 0.49 (p 0.23), currencies about 0.59 (p 0.10).
  - An update chart to 2020 shows the carry line falling in 2020.
- **Mechanism claimed:** genuine premia survive a long pre-sample test after a correction for p-hacking.
- **Limits:** the numbers are chart readings; the strategies are long-short; Robeco runs factor products.
- **Verdict:** supports **ALIVE** for multi-asset carry. Bond carry is not significant in their 1981-2011 replication.

### 5. Baltas (2017), "Optimising Cross-Asset Carry"

- SSRN working paper, May 2017. Not peer-reviewed as far as I know.
- **Opened only the [CXO Advisory summary](https://cxoadvisory.com/value-premium/carry-trade-across-futures-asset-classes)**; did not open the paper.
- **Data:** 52 futures, January 1990 to January 2016, monthly: 20 commodities, eight 10-year government bonds, nine currencies, 15 equity indexes. Carry is the futures roll yield.
- **Results (gross):**
  - Cross-sectional Sharpe: 0.19 (commodities) to **0.85 (government bonds)**.
  - Time-series Sharpe: 0.10 (commodities) to **0.88 (government bonds)**.
  - Multi-class: cross-sectional 0.79 (maximum drawdown 4.2%); time-series 0.99 (6.4%). Levered to 7% volatility, the drawdowns rise to about 18-19%.
  - Time-series stock-index carry had a **61.9%** maximum drawdown.
- **Limits:** gross of trading and leverage costs; one sample covering few cycles; the optimized version carries snooping risk.

### 6. Baltussen, Swinkels, van Vliet and van Vliet (2023), inflation regimes

- **"Investing in Deflation, Inflation, and Stagflation Regimes"**, *Financial Analysts Journal* 79(3):5-32, DOI 10.1080/0015198X.2023.2185066. Peer-reviewed. Opened the abstract ([EconPapers](https://econpapers.repec.org/RePEc:taf:ufajxx:v:79:y:2023:i:3:p:5-32)).
- Data from 1875.
- Moderate inflation gives the highest returns across asset classes and factor premiums.
- High inflation, and above all stagflation, brings negative real equity and bond returns.
- Factor premiums stay positive in those "bad times".
- Carry-specific numbers appear only in a search summary ("carry performed slightly worse during inflationary times"): **UNVERIFIED**.

### B. The Treasury slope, the term premium and excess bond returns

### 7. Fama and Bliss (1987)

- **Fama, Bliss (1987), "The Information in Long-Maturity Forward Rates"**, *American Economic Review* 77(4):680-692. Peer-reviewed.
  - Opened the [IDEAS record](https://ideas.repec.org/a/aea/aecrev/v77y1987i4p680-92.html). It confirms authors, year and title but has no abstract.
  - What I say here comes from the full texts of items 10 and 12, which re-estimate it.
- **Claim:** the spread between an n-year forward rate and the 1-year yield predicts the 1-year excess return on an n-year bond. That goes against the expectations hypothesis.
- In Thornton and Valente's data, the Fama-Bliss in-sample adjusted R² is 0.06-0.12 over 1952-2010 and 0.07-0.17 over 1964-2003.

### 8. Campbell and Shiller (1991)

- **Campbell, Shiller (1991), "Yield Spreads and Interest Rate Movements: A Bird's Eye View"**, *Review of Economic Studies* 58:495-514. Peer-reviewed. Opened the [NBER w3153 page](https://www.nber.org/papers/w3153) (October 1989). Abstract only.
- **Result:** when the long-short spread is high, long yields tend to **fall**. That is the opposite of what the expectations hypothesis implies. So a steep curve has been followed by capital gains on long bonds, on top of their higher yield.

### 9. Cochrane and Piazzesi (2005)

- **Cochrane, Piazzesi (2005), "Bond Risk Premia"**, *American Economic Review* 95(1):138-160. Peer-reviewed. Opened the [NBER w9178 page](https://www.nber.org/papers/w9178) (September 2002). Abstract only.
- **Result:** a single tent-shaped combination of forward rates predicts 1-year excess returns on 1- to 5-year bonds, with R² up to 43%. The factor is countercyclical.
- In Thornton and Valente's data, its in-sample adjusted R² is 0.30-0.36 over 1964-2003 but only 0.16-0.20 over 1952-2010.

### 10. Thornton and Valente (2012)

- **Thornton, Valente (2012), "Out-of-Sample Predictions of Bond Excess Returns and Forward Rates: An Asset Allocation Perspective"**, *Review of Financial Studies* 25(10):3141-3168, DOI 10.1093/rfs/hhs069. Peer-reviewed.
  - Opened the IDEAS record.
  - Read the **full text** of [St. Louis Fed WP 2010-034B](https://fraser.stlouisfed.org/docs/publications/frbsl_wp/2010-034.pdf) (February 2012).
- **Question:** do Fama-Bliss forward spreads or the Cochrane-Piazzesi factor give an investor economic value out of sample? The benchmark assumes a constant premium (EH).
- **Data:** monthly 1- to 5-year zero-coupon yields, June 1952 to December 2010. Excess returns average 0.4-1.0% a year.
- **Design:**
  - Out of sample January 1970 to December 2010.
  - A mean-variance investor (risk aversion 5) picks bond weights between −1 and 2 each month, so shorting is allowed.
  - Recursive, 120-month rolling and 240-month rolling estimation. No costs.
- **Results:**
  - **Recursive:** the constant-premium benchmark has a Sharpe ratio of 0.464, against 0.211 for Fama-Bliss (p 0.01) and 0.272 for Cochrane-Piazzesi. Performance fees are about **−1% a year**.
  - **120-month rolling:** 0.304 against 0.261 (Fama-Bliss) and 0.304 (Cochrane-Piazzesi). Fees about −0.1%.
  - **240-month rolling:** Cochrane-Piazzesi fees +0.2 to +0.3% a year.
  - **Over time:** the forecasts beat the benchmark **only in the 1970s** and were **worst in the 2000s**. In 2007-09 they lost about 5% a year (GISW measure).
  - They also note that Cochrane and Piazzesi's own real-time trading profits were about half their full-sample profits.
- **Limits:** 1- to 5-year bonds only; shorting and leverage allowed; ends in 2010.
- **Finding:** no systematic economic value from forward rates out of sample.

### 11. Sarno, Schneider and Wagner (2016)

- **Sarno, Schneider, Wagner (2016), "The Economic Value of Predicting Bond Risk Premia"**, *Journal of Empirical Finance* 37:247-267, DOI 10.1016/j.jempfin.2016.02.001. Peer-reviewed. Abstract only.
- **Result:** their term-structure model forecasts excess returns with high in-sample R². Out of sample, it gives no economic value over the expectations hypothesis.
- The value is positive when macro uncertainty is high and negative when it is low.

### 12. Bauer and Hamilton (2018)

- **Bauer, Hamilton (2018), "Robust Bond Risk Premia"**, *Review of Financial Studies* 31(2):399-448, DOI 10.1093/rfs/hhx096. Peer-reviewed. Read the **full text** of [NBER w23480](https://www.nber.org/papers/w23480) (June 2017).
- **Question:** are the well-known bond-return predictors real once you correct the small-sample biases? Those biases come from persistent predictors and overlapping returns.
- **Results:**
  - **Slope:** slope predictability (Fama-Bliss, Campbell-Shiller) is "perfectly consistent with the spanning hypothesis". The slope is part of the yield curve. Rejections of EH survive the small-sample (Stambaugh) bias.
  - **Extra predictors:** conventional tests of predictors beyond the yield curve have a true size of 8-61%, against a nominal 5%.
  - **Re-estimated on 1985-2016:** adjusted R² of the regression on three yield-curve factors (level, slope, curvature), in each study's setting, original sample → 1985-2016:
    - JPS 0.19 → 0.17; LN 0.25 → 0.14; CP 0.26 → 0.15; CPO 0.12 → 0.16.
    - JPS: Joslin-Priebsch-Singleton macro factors. LN: Ludvigson-Ng. CP: Cochrane-Piazzesi. CPO: Cooper-Priestley output gap.
  - **The slope factor itself is not uniformly significant after 1985.** Across the four specifications its t is 1.64 (p 0.10), 3.32 (p 0.001), 1.56 (p 0.12) and 2.25 (p 0.025). In 1971-2011 it had t 2.50 in the first of these.
  - **Out of sample through 2016:** mean-squared-error ratio from adding the extra predictors (above 1 means worse): CP 1.21 (p 0.10), JPS 2.16 (p 0.005), CPO 3.21 (p 0.006), LN 0.78 (p 0.31).
- **Limits:** statistical tests only; no economic value, no costs.
- **Finding:** slope predictability is real in sample. Most of the famous "extra" predictors are not.

### 13. Gargano, Pettenuzzo and Timmermann (2019)

- **Gargano, Pettenuzzo, Timmermann (2019), "Bond Return Predictability: Economic Value and Links to the Macroeconomy"**, *Management Science* 65(2):508-540, DOI 10.1287/mnsc.2017.2829. Peer-reviewed. Abstract only.
- **Result:** out-of-sample economic gains appear once the model allows time-varying volatility and adds a macro factor.
- A search summary says the gains concentrate in recessions and in periods of high inflation uncertainty and low growth: **UNVERIFIED**.

### 14. Bianchi, Büchner and Tamoni (2021)

- **Bianchi, Büchner, Tamoni (2021), "Bond Risk Premiums with Machine Learning"**, *Review of Financial Studies* 34(2):1046-1089, DOI 10.1093/rfs/hhaa062. A corrigendum follows at pp. 1090-1103. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v34y2021i2p1046-1089..html).
- **Result:**
  - Neural networks and extreme trees find strong statistical predictability.
  - Forecasts built from macro data plus yields give larger economic gains than yields alone.
  - The forecasts correlate with proxies for risk aversion and uncertainty.
- **Corrigendum** (search summary, **UNVERIFIED**): after removing data not available in real time, out-of-sample R² falls but stays significant.
- **Limit for the lab:** it needs a large real-time macro panel that the lab does not have.

### 15. Andreasen, Engsted, Møller and Sander (2021)

- **Andreasen, Engsted, Møller, Sander (2021), "The Yield Spread and Bond Return Predictability in Expansions and Recessions"**, *Review of Financial Studies* 34(6):2773-2812, DOI 10.1093/rfs/hhaa107. Peer-reviewed.
  - IDEAS and EconPapers also list Stijn Van Nieuwerburgh as an author. The 2016 working paper, "Bond Market Asymmetries across Recessions and Expansions", lists four.
  - Opened the IDEAS record and read the **full text** of the [accepted version](https://pure.au.dk/ws/files/297166385/predictabilityboomrecUpdate_v31_withNewTable4.pdf).
- **Question:** does the yield spread predict monthly excess Treasury returns differently in expansions and recessions?
- **Data:** Gürkaynak-Sack-Wright yields, June 1961 to December 2016. Monthly excess returns. The spread is measured against the 1-year yield.
- **Results:**
  - **Plain regression:** coefficient 0.21-0.34; t 1.22 (2-year) to 2.71 (10-year); R² 0.9-1.7%. Not significant at 2-5 years.
  - **With the recession switch** (manufacturing PMI below 44.5, known in real time):
    - Expansion coefficient 0.41-0.50 (t about 3 to 4.6).
    - Recession coefficient **−2.59 (2-year) to −1.13 (10-year)**.
    - R² 14.6% (2-year) to 5.8% (10-year).
    - The result survives the Bauer-Hamilton bootstrap and holds back to 1926.
  - **Robustness:**
    - When the spread is measured against the 3-month T-bill, the change in the coefficient between expansions and recessions is not significant.
    - At the annual horizon the switch is not significant either.
  - **Out-of-sample CER gains** (weights 0 to 1.5, risk aversion 5, 15-year initial window, no costs):
    - No switching: **0.32% a year (2-year) to 1.30% (10-year)**. None is significant (largest t 1.56).
    - With switching: 0.85-2.30% a year, significant only at the 10% level, for short and long maturities.
- **Mechanism claimed:** the link between the spread and bond risk premia differs between expansions and recessions. I did not record the authors' full economic explanation.
- **Limits:** the recession indicator comes from PMI; costs not included; ends in 2016.
- **Finding:** this is the closest published analogue to the lab's monthly long-only question. Without the recession switch, its answer is a small gain that is not significant.

### 16. Borup, Eriksen, Kjær and Thyrsgaard (2024)

- **Borup, Eriksen, Kjær, Thyrsgaard (2024), "Predicting Bond Return Predictability"**, *Management Science* 70(2):931-951, DOI 10.1287/mnsc.2023.4713. Peer-reviewed. Opened the abstract ([EconPapers](https://econpapers.repec.org/RePEc:inm:ormnsc:v:70:y:2024:i:2:p:931-951)).
- **Result:**
  - Out-of-sample predictability of bond returns varies with economic activity and uncertainty. So violations of the expectations hypothesis depend on the business cycle.
  - "Dynamically combined forecasts exhibit strong countercyclical behavior and peak during recessions."
- A search summary instead says returns are predictable "in high-activity or low-uncertainty states". That is **UNVERIFIED**, and it conflicts with the abstract's emphasis on recessions.

### 17. Newfound Research (2018), "A Carry-Trend-Hedge Approach to Duration Timing"

- Practitioner blog post, October 15, 2018. Not peer-reviewed. [Opened](https://blog.thinknewfound.com/2018/10/a-carry-trend-hedge-approach-to-duration-timing/).
- **Data:**
  - Excess returns of a constant-maturity 10-year Treasury index over a short Treasury index (1-year before 1982, 3-month after).
  - Yields from FRED and the Kenneth French library. The carry rule's sample is 1972-2018.
- **Carry rule:**
  - The spread is the 10-year minus the 1-year yield. Each month-end it is ranked against its daily values over the prior 10 years.
  - Long if the rank is in the top two-thirds, **short** if in the bottom third.
  - Trades at the close of the next month's first trading day.
- **Results (gross, hypothetical):**
  - Buy-and-hold: excess return 2.1% a year, volatility 7.6%, Sharpe 0.27.
  - Carry long-short: 2.6%, 7.7%, Sharpe 0.33.
  - No long-or-cash version, no drawdowns, no sub-period split.
- **Finding:** a small improvement over buy-and-hold. It is long-short, gross, and ends in 2018.

### C. Credit carry and credit timing

### 18. Asvanunt and Richardson (2017), "The Credit Risk Premium"

- **Asvanunt, Richardson (2017), "The Credit Risk Premium"**, *Journal of Fixed Income* 26(3):6-24. Peer-reviewed. The volume and pages come from a search summary.
- Opened the [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/The-Credit-Risk-Premium). It shows only Richardson's name and the abstract.
- **Result:**
  - Earlier work found little credit premium because it mishandled term risk.
  - After correct duration matching, there is "strong evidence" of a credit risk premium, over 80 years in the US and nearly 20 in Europe.
  - The premium "is not spanned by other known risk premia" and "exhibits time variation related to economic growth and aggregate default rates".
- No numbers on the page.

### 19. Greenwood and Hanson (2013)

- **Greenwood, Hanson (2013), "Issuer Quality and Corporate Bond Returns"**, *Review of Financial Studies* 26(6):1483-1525, DOI 10.1093/rfs/hht016. Peer-reviewed. Opened the abstract ([EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:26:y:2013:i:6:p:1483-1525)).
- **Result:**
  - Issuer credit quality worsens in credit booms, and that decline predicts low excess returns to corporate bondholders.
  - "A significant decline in issuer quality is a more reliable signal of credit market overheating" than fast growth in aggregate credit.
- From the working-paper versions (search summary, **UNVERIFIED**):
  - Univariate R² up to 30% at a 3-year horizon.
  - Power beyond credit spreads, short rates and the term spread.

### 20. López-Salido, Stein and Zakrajšek (2017)

- **López-Salido, Stein, Zakrajšek (2017), "Credit-Market Sentiment and the Business Cycle"**, *Quarterly Journal of Economics* 132(3):1373-1426. Peer-reviewed.
  - The journal citation comes from the RePEc handle; that page was not opened.
  - Opened the [NBER w21879 page](https://www.nber.org/papers/w21879). Abstract only.
- **Data:** US, 1929-2013.
- **Result:**
  - Elevated credit-market sentiment in year t−2 predicts lower economic activity in years t and t+1.
  - When credit risk is priced aggressively, spreads later widen, and the widening lines up with the start of a contraction.
  - Time-varying expected returns to credit investors can drive the business cycle.

### 21. Newfound Research (2019), "Quantitative Styles and Multi-Sector Bonds"

- Practitioner blog post, June 10, 2019. Not peer-reviewed. Read through the [carry category page](https://blog.thinknewfound.com/category/risk-premia-style-premia/carry), which reproduces the post.
- **Universe:** 17 fixed-income exposures, each an ETF, with index data before each ETF's launch. About two decades of data.
- **Carry:** "yield-to-worst minus the risk-free rate". Non-Treasury yields are adjusted for expected defaults and recovery. A variant divides carry by recent volatility.
- **Results:**
  - Higher carry came with higher return and higher volatility.
  - Carry-to-risk worked backwards: low carry-to-risk beat high by about 100 basis points a year.
  - Gross of fees and costs, net of fund fees. Exact Sharpe ratios are only in charts, not in the text.
- **This is the only study I found that builds carry from the yields of a set of ETFs.** It covers fixed-income sectors only, not stocks, gold or commodities.

### D. Funds and products launched to capture carry, and what became of them

### 22. AQR Style Premia Alternative Fund (QSPIX)

- **Fund pages opened:**
  - [AQR fund page](https://funds.aqr.com/funds/aqr-style-premia-alternative-fund):
    - Inception 10/30/2013. "Invests long and short in a variety of asset classes globally based on well-established investment styles."
    - Since inception: **8.34% a year** to November 30, 2026. Assets **$3,779 million** (December 10, 2026).
    - Management fee 1.30%. Net expense ratio 6.13%, which includes short-sale dividends and borrowing costs; 1.53% adjusted for those.
  - [Stockanalysis.com](https://stockanalysis.com/quote/mutf/QSPIX) shows 8.07% a year since inception and $3.63 billion in assets.
- **Styles:** value, momentum, carry and defensive, across stocks, equity indexes, bonds, currencies and commodities. The style names come from a search summary and from AQR's century paper. The fund page does not name them.
- **Yearly returns** (search summary, **UNVERIFIED**):
  - 2019 −8.2%, 2020 about −22%, 2021 +24.8%, 2022 +30.6%, 2023 +12.8%, 2024 +21.0%.
  - 2018 about −12%, compounded from quarterly figures by the search tool.
  - Worst three months −12.56%, March to May 2020.
  - The Yahoo performance page I opened showed no data.
- **Outflows:** [Institutional Investor, November 18, 2020](https://www.institutionalinvestor.com/article/b1p9nxxx1d47xk/aqr-to-liquidate-some-funds-after-persistent-outflows) (opened).
  - AQR was liquidating several smaller funds, including the Style Premia Alternative **LV** Fund ($39 million at the end of October 2020).
  - Morningstar described "persistent outflows" starting in 2018, after good years in 2015-2017.
- **AQR's own account:** [Maloney and Moskowitz, "Academic Alpha", August 2026](https://www.aqr.com/-/media/AQR/Documents/White-Papers/Academic-Alpha-A-Re-Introduction-to-Style-Premia-Investing.pdf). Full text, 7 pages, marketing material.
  - "A number of ARP strategies suffered losses during the 'Quant Winter' of 2018-2020 ... some products closed, others continued and experienced a strong recovery."
  - The losses came from "risks of value strategies materializing as wide value spreads got wider", not from crowded unwinds.
  - It gives no carry-specific figures.
- **Reading:** a multi-style fund's record is not a carry record. The opened sources blame value for the 2018-2020 drawdown.

### 23. AQR Alternative Risk Premia Fund (QRPRX / QRPIX)

- Search summary only, **UNVERIFIED**:
  - Still operating, with assets of about $428 million (February 2026).
  - 2020 return about −20.9%.
- No fund page opened: a third-party page returned 403, and I did not open AQR's page for this fund.

### 24. Invesco DB G10 Currency Harvest Fund (DBV)

- Opened the [SEC prospectus supplement of January 23, 2023](https://www.sec.gov/Archives/edgar/data/1354730/000119312523013247/d407214d424b3.htm). The fund tracked the "Deutsche Bank G10 Currency Future Harvest Index - Excess Return".
- **Fate:** wound down.
  - Creations stopped after February 24, 2023.
  - The last day of trading was March 3, 2023, and liquidation was set for around March 10, 2023.
  - Reason: fund size relative to costs made it "unreasonable and imprudent to continue the Fund's business".
- The supplement does not describe how the index picks currencies.

### 25. iPath Optimized Currency Carry ETN (ICI)

- Opened the [Barclays SEC filing (2018)](https://www.sec.gov/Archives/edgar/data/0000312070/000110465918002653/a18-2032_65424b2.htm). The ETN is linked to the Barclays Optimized Currency Carry Index; the notes are due January 28, 2038.
- **Fate:**
  - Delisting announced January 11, 2018.
  - **Delisted from NYSE Arca after the close on April 12, 2018.**
  - A search summary adds that no new notes were issued after that.
  - The notes stay outstanding and redeemable.
- No reason is given. The ticker "ICI" is not in the filing; it comes from the search summary.

### 26. Industry context (title only)

- Bloomberg, September 9, 2020: "A $200 Billion Exotic Quant Trade Is Facing Existential Doubts".
- Paywalled. I saw only the title and a one-line summary: alternative risk premia underperforming in 2020, managers losing assets. **UNVERIFIED**.

---

## Own sample, after the sample, after publication

| Idea | Own sample | Before the sample | After the sample / after publication |
|---|---|---|---|
| Multi-asset carry (long-short futures) | KMPV 1983-2012: Sharpe 1.20 (1.12 smoothed) | Robeco about 1800-1980: about 0.88 (chart); AQR 1926-72: 0.72 | AQR 1984-2020: 0.73 (contains the KMPV years; not split after 2013). Robeco update: dip in 2020 (chart). Pure-carry ETPs closed (2018, 2023). |
| Cross-country bond carry (rank term spreads) | KMPV 1983-2012: 0.52, below the passive long's 0.74 | AQR 1926-72: 0.96; Robeco pre-1980: about 0.56 (p 0.00) | AQR 1984-2020: **0.37** (drop t −2.70; break January 1986). Robeco 1981-2011: about 0.47 (p 0.36). Baltas 1990-2016: 0.85 gross. |
| US slope timing | Cochrane-Piazzesi 1964-2003: R² up to 43% (1-year horizon, in sample) | Andreasen: switching result holds back to 1926 | Thornton-Valente 1970-2010: no value. Bauer-Hamilton 1985-2016: slope t 1.56-3.32. Andreasen out of sample to 2016: 0.3-1.3% a year, not significant. Newfound 1972-2018: Sharpe 0.33 against 0.27. **2017-2026, including the 2022 shock and the 2022-24 inversion: no peer-reviewed test found.** |
| US Treasury maturity carry | KMPV 1971-2012: 0.68 (0.78 smoothed) | none found | none found |
| Credit carry | KMPV 1973-2012: 0.47 cross-section, 0.64/0.59 timing | López-Salido-Stein-Zakrajšek 1929-2013 (sentiment reverses) | none found |
| Equity-index carry | KMPV 1988-2012: 0.91 | AQR 1926-72: 0.29; Robeco pre-1980: about 0.55 (chart) | AQR 1984-2020: **0.16**; century 0.17 (t 1.70) |

## Conflicting findings

1. **Equity-index carry: strong in 1988-2012, weak over a century.**
   - KMPV: 0.91 (futures-implied dividends, 13 markets).
   - AQR: 0.17 (t 1.70) over 1926-2020, and 0.16 after 1984.
   - Robeco: about 0.55 before 1980 (chart reading).
   - The signal also differs: AQR uses dividend yield before 1990, while the others use futures-implied yields.
2. **Bond carry before and after 1980.**
   - Both long-history studies find it significant before 1980.
   - AQR finds a significant drop after 1984, to 0.37. Robeco's 1981-2011 replication is not significant (p 0.36).
   - Baltas (1990-2016, gross) still finds 0.85 to 0.88.
   - Over 1983-2012, the passive bond long beat the carry ranking in KMPV.
3. **Does aggregate bond carry time the bond market?**
   - No: KMPV's 2012 draft (t 0.65 and 0.96).
   - Yes, modestly: KMPV's published timing results (bond level 0.65 / 0.69, long-short), and a 10.6% correlation with next-month returns.
   - Only at 10 years: Andreasen's plain monthly regression is significant at 10-year maturity (t 2.71) but not at 2-5 years.
4. **Economic value out of sample.**
   - None: Thornton and Valente; Sarno, Schneider and Wagner.
   - Small and not significant: Andreasen without the switch; Newfound (gross).
   - Positive:
     - Gargano-Pettenuzzo-Timmermann, with time-varying volatility and a macro factor.
     - Bianchi-Büchner-Tamoni, with machine learning; smaller after the corrigendum, per a search summary.
     - Andreasen with the recession switch, at the 10% level only.
5. **When is bond predictability highest?**
   - Sarno et al.: value is positive when macro uncertainty is high.
   - Borup et al. (abstract): combined forecasts peak in recessions. A search summary of the same paper says low-uncertainty states; that is UNVERIFIED and conflicting.
   - Andreasen: recessions are exactly where the simple slope's sign turns negative.
6. **Credit: the spread alone versus carry.**
   - KMPV's raw spread ranking earns 0.07, while duration-adjusted carry with roll-down earns 0.47.
   - The time-series predictors with the best record (issuer quality, credit sentiment) are not the spread.
   - The lab's regime note already found high-yield spreads weak for next-month SPY.
7. **Is carry a recession bet?**
   - KMPV: carry drawdowns coincide with global recessions.
   - AQR's century study: no carry macro exposure survives a multiple-testing correction. The strongest is a lagged contraction dummy (t −2.23).
   - Both can hold: KMPV look at drawdown episodes, AQR at average monthly loadings.
8. **Arbitrage after publication.**
   - AQR finds no aggregate decay (p 0.31) but a significant fall in bond carry.
   - The retail carry products closed anyway. DBV's notice cites size relative to costs, not returns.

## Verdicts in one place

| Idea | Verdict | One line |
|---|---|---|
| Multi-asset carry, long-short futures (KMPV global factor) | **ALIVE** | Sharpe 1.20 in 1983-2012, about 0.7-0.9 in two long pre-samples, 0.73 in AQR's 1984-2020 period; not tradable long-only with ETFs. |
| Government-bond carry across countries (rank term spreads) | **WEAKENED** | AQR: 0.96 before 1973 and 1.26 in 1973-82, then 0.37 after 1984 (drop t −2.70); Robeco's 1981-2011 replication not significant. |
| US Treasury maturity carry (which maturity to hold) | **ALIVE (in sample only)** | KMPV 1971-2012 Sharpe 0.68-0.78, cheap to trade with the smoothed signal; long-short and duration-adjusted; no test after 2012 found. |
| Long-only slope timing: intermediate Treasuries when 10y−3m is high, else bills | **WEAKENED** | The slope predicts excess returns in sample (robust), but out-of-sample value is 0 to about 1.3% a year and not significant (Andreasen), negative over 1970-2010 (Thornton-Valente), and untested through 2022-24. |
| Slope timing that flips in recessions or adds macro or machine learning | **CONTESTED** | Single studies find out-of-sample gains (Andreasen 0.85-2.30% at the 10% level; Gargano et al.; Bianchi et al.); another finds none (Sarno et al.); needs real-time PMI or a macro panel. |
| Credit carry (spread plus roll-down → credit excess return) | **CONTESTED** | Works in sample when duration-adjusted (KMPV 0.47 cross-section; 0.64 timing) but not on the raw spread (0.07); crash-prone around recessions; the best timing variables are issuer quality and sentiment; no out-of-sample test of high-yield, investment-grade and Treasury timing found. |
| Equity-index carry (dividend yield minus bill rate) | **WEAKENED** | 0.91 with futures-implied yields in 1988-2012, but 0.17 (t 1.70) over 1926-2020 and 0.16 after 1984; the US time-series version is DEAD in the Goyal-Welch note. |
| Cross-asset carry from ETF distribution or SEC yields among a few asset-class funds | **No study found** | The closest is Newfound 2019 within 17 fixed-income ETFs (gross): higher carry, higher return and volatility; carry-to-risk did not help. |

## State variables in one place

| Variable | What the literature reports | Source (how read) |
|---|---|---|
| Global recessions | every carry strategy loses; worst drawdowns 1972-75, 1980-82, 2008-09 | KMPV (full text) |
| Recession by real-time PMI below 44.5 | the slope's coefficient on monthly excess Treasury returns turns negative (−2.59 to −1.13) | Andreasen et al. (full text) |
| Volatility shocks | Treasury carry gains (hedge, t 2.37); currency carry loses (t −4.46) | KMPV Table 11 (full text) |
| Liquidity shocks | credit and currency carry lose when liquidity dries up (t 3.34, 3.01) | KMPV Table 11 (full text) |
| Lagged 36-month equity volatility | higher carry-factor returns next period (t 2.08; not significant after Bonferroni) | Ilmanen et al. Table 3 (full text) |
| Lagged global slope (10y−1y) | higher carry-factor returns (t 1.85) | Ilmanen et al. Table 3 (full text) |
| Lagged GDP-based contraction | lower carry-factor returns (t −2.23; not significant after Bonferroni) | Ilmanen et al. Table 3 (full text) |
| Macro uncertainty | bond forecasts add value when it is high and lose it when it is low | Sarno et al. (abstract) |
| Business cycle | combined bond forecasts are countercyclical and peak in recessions | Borup et al. (abstract) |
| Issuer quality and credit sentiment | falling issuer quality and aggressive credit pricing predict low credit returns and later spread widening | Greenwood-Hanson; López-Salido-Stein-Zakrajšek (abstracts) |
| Post-1980s falling-rate era | bond forecasts beat EH only in the 1970s and did worst in the 2000s; the bond carry factor breaks in January 1986 | Thornton-Valente; Ilmanen et al. (full texts) |
| Inflation regime | factor premiums positive in all regimes; carry "slightly worse" in inflation (search summary) | Baltussen et al. 2023 (abstract) |
| Choice of short rate | measured against the 3-month bill instead of the 1-year yield, the expansion-recession change in the slope coefficient is not significant | Andreasen et al. (full text) |
| Signal smoothing | a 12-month average of carry cuts Treasury turnover from 2.5 to 0.5 and keeps the Sharpe after costs (0.71 at five times the half-spread) | KMPV Table 9 (full text) |
| The carry spread itself ("carry of carry") | does not time carry returns | KMPV 2012 draft; Ilmanen et al. (information ratio 0.09) |

## Data each idea would need

**Where the dates come from.** Start dates are from FRED category listing pages ([115](https://fred.stlouisfed.org/categories/115), [116](https://fred.stlouisfed.org/categories/116), [33446](https://fred.stlouisfed.org/categories/33446), [32348](https://fred.stlouisfed.org/categories/32348)) and series pages.

**Sizes.** FRED states no file sizes. Row counts are my estimates, assuming one row per weekday for daily series. Each daily file is well under 0.5 MB; each monthly file is under 30 KB. **No data file was downloaded.**

| Series (URL fred.stlouisfed.org/series/…) | What | Frequency | Starts | Rows to date (estimate) |
|---|---|---|---|---|
| [T10Y3M](https://fred.stlouisfed.org/series/T10Y3M) | 10-year minus 3-month constant-maturity yield | daily | 1982-01-04 | about 11,700 |
| T10Y3MM | same, monthly | monthly | 1982-01 | about 540 |
| DGS10 | 10-year constant-maturity yield | daily | 1962-01-02 | about 17,000 |
| GS10 | same, monthly | monthly | 1953-04 | about 885 |
| DGS3MO | 3-month constant-maturity yield | daily | 1981-09-01 | about 11,800 |
| GS3M | same, monthly | monthly | 1981-09 | about 545 |
| DTB3 | 3-month bill, secondary market, discount basis | daily | 1954-01-04 | about 19,000 |
| TB3MS | same, monthly | monthly | 1934-01 | about 1,115 |
| DTB6 | 6-month bill | daily | 1958-12-09 | about 17,700 |
| DGS1MO | 1-month | daily | 2001-07-31 | about 6,600 |
| DGS1 / DGS5 | 1-year / 5-year | daily | 1962-01-02 | about 17,000 each |
| DGS2 | 2-year | daily | 1976-06-01 | about 13,200 |
| DGS7 | 7-year | daily | 1969-07-01 | about 15,000 |
| DGS30 | 30-year | daily | 1977-02-15 | about 12,000-13,000 |
| T10Y2Y | 10-year minus 2-year | daily | 1976-06-01 | about 13,200 |
| T10YFF | 10-year minus fed funds | daily | 1962-01-02 | about 17,000 |
| BAA10Y | Moody's Baa yield minus 10-year Treasury | daily | 1986-01-02 | about 10,700 |
| BAA10YM | same, monthly | monthly | 1953-04 | about 885 |
| AAA10Y | Moody's Aaa minus 10-year | daily | 1983-01-03 | about 11,500 |
| DBAA / BAA | Moody's Baa yield | daily / monthly | 1986-01-02 / 1919-01 | about 10,700 / 1,295 |
| DAAA / AAA | Moody's Aaa yield | daily / monthly | 1983-01-03 / 1919-01 | about 11,500 / 1,295 |
| [THREEFYTP10](https://fred.stlouisfed.org/series/THREEFYTP10) | Kim-Wright 10-year term premium (model) | daily | fitted from 1990 | about 9,600 |
| [BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) (and BAMLC0A0CM) | ICE BofA high-yield (investment-grade) option-adjusted spread | daily | only 2023-12-12 on FRED | about 780 |

- **Slope timing (10y−3m):**
  - T10Y3M covers 1982 on. Its FRED notes say it is BC_10YEAR minus BC_3MONTH, taken directly from the Treasury since 2019-06-21. The latest value is 0.51 on 2026-12-11.
  - Before 1982: DGS10 minus DTB3 (daily from 1962), or GS10 minus TB3MS (monthly from 1953).
  - The lab's ^IRX is a 13-week bill rate. T10Y3M uses the constant-maturity 3-month yield, while DTB3 is on a discount basis. Mixing the two shifts the spread's level slightly. I did not measure by how much.
- **Roll-down by fund:**
  - IEF (7-10 years): DGS7 and DGS10.
  - SHY (1-3 years): DGS1, DGS2 and DGS3 (DGS3 not checked).
  - TLT (20+ years): DGS20 (not checked) and DGS30. I believe DGS30 has a gap around 2002-2006; not checked.
- **Term-premium models:** THREEFYTP10 (daily, fitted from 1990). The New York Fed's ACM term premium page did not render: **UNVERIFIED**.
- **Credit carry:**
  - Moody's series: BAA10Y daily from 1986 and AAA10Y from 1983; BAA10YM monthly from 1953; BAA and AAA monthly from 1919.
  - The ICE BofA spreads on FRED show only 2023-12-12 onward. The page says "Starting in April 2026, this series will only include 3 years of observations", and their licence is restrictive. So they cannot cover the 1993-2015 development years.
  - The yields of HYG and LQD themselves are not in the lab's price bars.
- **Equity carry:** needs a dividend history, which is not in price bars. The T-bill rate is ^IRX. Already covered by the Goyal-Welch note.
- **Cross-asset ETF yields:** SEC 30-day yields and distribution yields are not in daily bars, and I found no free bulk history (not checked in depth). GLD pays no yield.
- **A carry factor record after 2018:** AQR's ["Century of Factor Premia, Monthly" dataset page](https://www.aqr.com/Insights/Datasets/Century-of-Factor-Premia-Monthly) hosts a data file I did not download. A search summary says it was updated in February 2026: **UNVERIFIED**.

## Could not verify

- **Brooks and Moskowitz, "Yield Curve Premia"** (NBER conference draft 2017; [PDF link](https://conference.nber.org/conf_papers/f96333/f96333.pdf) not opened). Search summary only, **UNVERIFIED**: value, momentum and carry capture the information in the yield curve's level, slope and curvature, across countries.
- **Baltussen et al. multi-asset carry Sharpe of 1.15.** From an Advisor Perspectives search summary; the page gave 403.
- **QSPIX yearly returns for 2018-2024** and its worst three months. Search summaries; the Yahoo page I opened was empty.
- **QRPRX status and its 2020 return.** Search summary.
- **Bloomberg, September 2020.** Paywalled; title only.
- **Gargano et al.:** gains concentrated in recessions and in periods of inflation uncertainty. Search summary.
- **Borup et al.:** "high-activity or low-uncertainty states". Search summary; conflicts with the abstract.
- **Bianchi et al. corrigendum.** Search summary.
- **Asvanunt-Richardson:** numbers and full citation. Only the abstract page was opened.
- **Greenwood-Hanson:** R² up to 30% at three years. Working-paper search summary.
- **Baltussen et al. 2023:** carry in inflation regimes. Search summary.
- **The 2022-2024 inversion length.**
  - The opened [US Bank page](https://www.usbank.com/investing/financial-perspectives/market-news/treasury-yields-invert-as-investors-weigh-risk-of-recession.html) gives "From October 25, 2022 until December 13, 2024" and calls it the longest inversion in 45 years.
  - It shows a page date of January 3, 2024, which conflicts with its own content.
  - A search summary gave 780 days. T10Y3M settles it.
- **Fama-Bliss content.** No abstract page exists; the content is from re-estimations inside other full texts.
- **Chart readings** of Robeco and KMPV Fig. D.1 are approximate.
- **The ACM term premium page** did not render.
- **Baltas (2017)** itself. Only the CXO summary was opened.
- I found no source on how cross-country bond carry or US slope timing did in 2022 specifically.
