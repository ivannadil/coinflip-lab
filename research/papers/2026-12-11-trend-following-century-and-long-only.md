# Literature map: trend following after the lab's rejection (the century evidence, long-only versions, and designs that differ in kind)

_Compiled 2026-12-11 by the literature scout for the lab. I did not open anything in `research/memory/` or `research/reports/` and did not look at any backtest result._

**Graveyard first.** The registry lists two trend cards, both **REJECTED**:
- **H022**: hold each of SPY, EFA, EEM, IEF and GLD, equal weight, only while its month-end price is above its ten-month average (failed G3, G8, G9).
- **H026**: own the three sector funds closest to their 52-week highs, each month's pick held six months (failed G2, G3, G8, G9).

Two related cards are also REJECTED: **H035** (split SPY/IEF by a credit signal and the T-bill rate; failed G3, G8) and **H036** (sector forecast combination). I did not look up any of their numbers. This note does not re-research the ten-month rule from scratch. It asks what the literature says would be **different in kind**, and whether any such design is supported for a long-only, unlevered trader.

**Earlier notes this builds on (not repeated here).**
- `2026-11-21-intraday-liquidity-trend-and-niches.md`, entry 6: a three-line entry on time-series momentum. A correction to it is at the end of this file.
- `2026-11-29-predictable-rebalancing-flows.md`, section C: trend-follower (CTA) flows, and Kurth et al. 2026.
- `2026-11-29-regime-variables-volatility-credit-dispersion.md`, topic 1: volatility management (Moreira-Muir, Cederburg et al., Liu-Tang-Zhou, Barroso-Detzel, Harvey et al. 2018).
- `2026-11-29-52-week-and-all-time-high-anchors.md`: the 52-week-high anchor behind H026.

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title: a journal record (IDEAS, EconPapers), an author or firm page, or arXiv. **No PDF rendered in this run** (the AQR, Yale and NBIM PDFs came back compressed or encrypted). So for every peer-reviewed paper I read the **abstract only**. Numbers beyond the abstract come from opened secondary summaries, marked "(secondary)".
- "(snippet)" means a search-engine excerpt of a page I could not open. It is UNVERIFIED.
- **PRACTITIONER** marks a firm, blog or data-vendor page. These are not peer-reviewed.
- Words used below:
  - **Time-series momentum (TSMOM)** or **absolute trend**: hold an asset long when its own past return over a **lookback** (the window of past data) is positive, and short (or out, for long-only) when it is negative.
  - **Relative or cross-sectional momentum**: rank several assets by past return and hold the best ones. It is always invested; only the choice of asset changes.
  - **Volatility scaling**: size each position by the inverse of its recent volatility, so each market carries about the same risk.
  - **Sharpe ratio**: average return above T-bills divided by the standard deviation of returns, per year.
  - **Drawdown**: the fall from a previous peak.
  - **The "smile"**: trend portfolios tend to earn most in the worst and in the best years for stocks.
  - **CTA** (commodity trading advisor) or **managed futures**: the funds that run trend portfolios in futures.
  - **Buy-and-hold**: owning the asset all the time.
  - **Bootstrap**: a resampling test that builds the distribution of a statistic from shuffled or resampled data.
  - **Look-ahead bias**: using information in a backtest that was not available at the time.

---

## What this means for testing (facts about the evidence and data, not recommendations)

1. **The century evidence is for a different design from H022.** Hurst, Ooi and Pedersen use 67 futures markets in four asset classes, long and short, with each market scaled to equal volatility and the portfolio scaled to 10% volatility, 1880-2016 (CXO summary, opened).
   - The average single market has a gross Sharpe ratio of about **0.4**. The range is from below 0.1 to above 1.0.
   - The diversified portfolio is reported at a net-of-fee Sharpe ratio of about **0.76** (a blog and search snippets; I could not open the paper's table).
   - The lab's universe has about five asset classes, one commodity (gold), no currencies and no shorting.
2. **Most of the portfolio Sharpe ratio comes from combining many weakly correlated markets.** This is my arithmetic, not a statement in the papers. If N single-market trend strategies each have Sharpe s and the average correlation between them is ρ, an equal-risk portfolio has Sharpe s × √(N / (1 + (N − 1)ρ)).
   - With s = 0.4 and 58 to 67 markets, a gross portfolio Sharpe of about 1.3 (Moskowitz-Ooi-Pedersen's figure, secondary, from a different sample) implies ρ ≈ 0.08. So about two-thirds of the gross portfolio Sharpe comes from combining markets.
   - With five markets and the same s, the ceiling is 0.89 at ρ = 0 and 0.60 at ρ = 0.3.
   - Baltas and Kosowski blame the weak post-2008 record on **higher pairwise correlations**, which is the same term in this formula.
3. **Without volatility scaling, time-series momentum looks like buy-and-hold** (Kim, Tse and Wald 2016). Their results:
   - Unscaled TSMOM beat buy-and-hold in **29 of 55** futures contracts (secondary).
   - Its alpha falls from 1.27% to 0.41% a month when the scaling is removed (secondary).
   - Jo and Kim (2019) disagree. They find the anomaly holds "regardless of the volatility scaling method".
4. **Asset by asset, the statistical evidence is weak** (Huang, Li, Wang and Zhou 2020). Predictability tests on single assets show little evidence, in or out of sample. The TSMOM strategy earns about the same as a rule that uses each asset's historical average return.
5. **Long-only moving-average timing of a stock index mostly changes risk, not return, after costs.**
   - Zakamulin (2014) tests out of sample with realistic costs. He finds at best marginally better risk-adjusted performance than buy-and-hold.
   - The gains come from a few severe bear markets: 1930-31, 1973-74, 2001-02 and 2007-08. Timing lagged buy-and-hold throughout 1975-1999.
   - In his 1860-2014 study, no rule was statistically better than the market in 1932-2014.
   - The classic Brock-Lakonishok-LeBaron rules showed no predictive power on fresh 1987-2011 data (Fang, Jacobsen and Qin 2014).
6. **Lower volatility alone does not show timing skill.**
   - Holding stocks at random half the time also cuts volatility by about 30% (Ilomäki, Laurila and McAleer 2018).
   - If prices follow a random walk, any rule that exits after losses lowers expected return (Kaminski and Lo 2014). Such rules add value only if returns trend or switch regimes.
   - Zakamulin's rules were only 1 to 3 percentage points more accurate than buy-and-hold at calling the market's state (secondary).
   - The lab's coin-flip twins with equal time in the market test exactly this.
7. **The literature treats moving averages, crossovers, time-series momentum and fixed blends of lookbacks as one family.** Levine and Pedersen (2016) show that, in their general forms, these are "equivalent representations" of linear price filters. They report that both perform similarly at all horizons. In the lab's terms, a new lookback, a crossover or a fixed blend is a new parameter of H022.
8. **Designs the literature treats as different sources of return** (detail in the table below):
   - volatility scaling (a sizing rule);
   - relative momentum (rank and always invested);
   - signals from another asset (bond trend predicting stocks);
   - momentum along the Treasury curve;
   - trends in economic data;
   - trends in long-short factor returns;
   - trends in volatility.
   Few of these have been tested long-only and unlevered.
9. **Crisis protection in the literature leans on short positions and on slow declines.**
   - Barring long equity positions raises protection (Harvey et al. 2019; Hamill et al. 2016).
   - Trend gives "no protection" against moves much shorter than its averaging window (Dao et al.).
   - In 2022, trend gains came mostly from fixed income, through **short** bond exposure (Man; SG).
   - Using bonds as the hedge depends on a negative stock-bond correlation. Harvey et al. call that correlation "atypical" before 2000.
10. **The industry record after publication is weaker than the backtests.**
    - SG Trend Index, January 2000 to August 2026: 5.59% a year, volatility 13.26%, Sharpe 0.36 (PRACTITIONER, Curvo).
    - Worst stretch: −20.7% from March 2015, not recovered until April 2021.
    - Best year: 2022, +27.35%. Then −20.4% from May 2024 to May 2025. 2025 ended +2.39%.
    - CTA investors earned about T-bill returns net of fees in 1994-2012 (Bhardwaj, Gorton and Rouwenhorst 2014).
11. **How documented regimes fall in the lab's windows** (facts from the sources, not results):
    - **Development (to 2015-12-31)** contains 2007-09. For SPY and the sector funds it also contains 2000-02. These are the slow bear markets where long-only timing earned its edge in Zakamulin and Faber. It also contains the start of the industry drought (2011 −7.9%; 2012 negative).
    - **Validation (2016-2021)** contains the industry's losing years 2016 (−6.19%) and 2018 (−8.2%). It also contains the fast February-March 2020 fall, shorter than a ten-month window.
    - **Lockbox (2022 on)** contains 2022, when stocks and bonds fell together and trend gains came mainly from short bonds and currencies. A long-only trader cannot hold those positions, and the lab has no currency fund. That last point is my inference from the SG and Man attributions. The lockbox also contains the 2024-25 whipsaw drawdown.
12. **Fast trend (days to weeks) broke after about 2009 in small-tick futures** (Kurth et al. 2026, preprint). The same preprint says the collapse on those contracts covered "all signal horizons". It does not say how its futures result maps to ETFs.

---

## Which trend designs the literature treats as different in kind from H022

H022's ingredients are: (a) each fund's own price, (b) a fixed linear filter (ten-month average), (c) all or nothing in each fund, (d) long-only, unlevered, (e) five asset-class funds, (f) monthly checks.

| Design | What changes | What the literature says about sameness | Evidence for a long-only, unlevered version | Verdict for that use |
|---|---|---|---|---|
| Other lookback, crossover, TSMOM sign, EMA, fixed blend of 1/3/12 months | (b) only | Levine-Pedersen 2016: equivalent linear filters; perform similarly at all horizons. Marshall et al. 2017: MA signals come earlier than TSMOM | Same as H022 | Parameter change, not a new kind (per Levine-Pedersen) |
| Dynamic blend of slow and fast trend at turning points | (b) becomes state-dependent | Goulding-Harvey-Mazzoleni 2023: blends turn market-cycle information into unconditional alpha (US stock market). 2024: trend breaks rose after 2008 | US stock market only in the abstract; no independent re-test found | ALIVE per one team; untested by others |
| Volatility scaling | (c) becomes continuous risk sizing | Kim-Tse-Wald 2016: scaling, not the trend sign, drives most of TSMOM's alpha. Contested by Jo-Kim 2019 | An unlevered trader can only scale down. Bongaerts et al. 2020: plain volatility targeting fails to consistently help global equities and can deepen drawdowns; a version acting only at extremes helps "with low turnover and leverage" | CONTESTED |
| Crisis hedge ("smile") | Not a signal; a property of the long-short portfolio | Fung-Hsieh 2001: trend returns resemble lookback straddles. Dao et al.: protection only for moves longer than the window | Protection is larger when longs are barred (Hamill; Harvey 2019). Long-only keeps only the "out" half. 2022 gains came from short bonds | WEAKENED for long-only |
| Trend in another asset's price (cross-asset signal) | (a) changes: bond trend times stocks; stock trend times bonds | Pitkäjärvi-Suominen-Vaittinen 2020: past bond returns predict equity returns positively; past equity returns predict bond returns negatively | 20 countries; Sharpe 45% above standard TSMOM (long-short). No re-test found | ALIVE in one paper |
| Momentum along the Treasury curve | (a) and (e): rank maturity buckets, duration-neutral | Durham 2013/2015: cross-sectional momentum along the curve | Tested long-only: information ratio 0.46, about 34 bp a year over the index (1985-2013) | ALIVE but small; one author |
| Trend in economic data (macro momentum) | (a): growth, inflation, policy-rate trends | Brooks 2017 (AQR): positive returns, low correlation, long-short | No long-only test found. The lab's T-bill signal card H035 is REJECTED | ALIVE per its authors only |
| Trend in volatility (VIX) | (a): VIX's own trend switches SPY | Babu et al. 2020 include volatility futures (long-short) | CXO 2016 (PRACTITIONER): VIX moving-average signals "do not work well" for SPY-SHY; no peer-reviewed test found | DEAD as a SPY switch (thin evidence) |
| Trend in a spread or factor | (a): a long-short return series | Ehsani-Linnainmaa 2022; Gupta-Kelly 2019 (snippet): factor returns are autocorrelated | Factors are long-short. ETF proxies (for example IWM against SPY) are untested in what I opened | ALIVE long-short; untested on ETFs |
| Relative (cross-asset) momentum | (c) and (d): rank, always invested | Goyal-Jegadeesh 2018: TS and CS differ mainly by TS's time-varying net long position; risk-scaled CS beats TS across asset classes | Long-short gross evidence over 215 years (Geczy-Samonov). The lab's sector version H026 is REJECTED | ALIVE long-short; close in kind to H026 |

---

## Per-topic entries

### 1. The century evidence: Hurst, Ooi and Pedersen (2017) and its corroborations

**1.1 Hurst, B. K., Y. H. Ooi and L. H. Pedersen (2017), "A Century of Evidence on Trend-Following Investing."** *Journal of Portfolio Management*, Fall 2017. A search-result title suggests volume 44, number 1 (UNVERIFIED). Peer-reviewed practitioner journal; the authors are at AQR. Opened the [AQR page](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing) (introduction only) and the CXO summary of the June 2017 SSRN version (SSRN 2993026) [(secondary)](https://www.cxoadvisory.com/momentum-investing/trend-following-with-intrinsic-momentum-over-the-very-long-run), dated 17 July 2017. PDF not readable.
- **Question:** is trend following's strong record a fluke of a few decades, or a robust effect across economic conditions?
- **Data:** 67 markets, 1880-2016 (137 years): 29 commodities, 11 equity indexes, 15 bond indexes and 12 currency pairs. Futures where available; otherwise cash index returns financed at local short rates.
- **Design:**
  - Monthly signals from 1-, 3- and 12-month past excess returns. Long if positive, short if negative.
  - Each market is scaled to equal volatility. The three lookbacks are combined equally.
  - The portfolio is scaled to 10% expected annual volatility, estimated over rolling 3-year windows.
- **Costs and fees:** trading frictions from current and historical estimates (they exclude futures roll costs). A 2% management fee plus 20% of gains above a high-water mark.
- **Results:**
  - Gross Sharpe ratios are positive for all 67 markets, from below 0.1 to above 1.0, **average 0.4**. The CXO page labels it gross in the chart and net in the text.
  - No single asset class dominates.
  - Net returns are positive in **every decade** since 1880. Each lookback alone is also positive in every decade.
  - Adding a one-month skip still leaves most decades positive but worsens results, more so for short lookbacks.
  - Performs well in **8 of the 10 worst drawdowns** of a 60/40 portfolio. Only "marginally better" in US equity bear markets (falls over 20%) than at other times.
  - Best in extreme up **and** extreme down years for US stocks.
  - Consistent across NBER expansions and recessions, war and peace, high and low rates and inflation, and rising or falling volatility.
- **Headline numbers (UNVERIFIED on the paper):**
  - A blog (opened, not peer-reviewed; see 2.3) quotes 7.3% net annual return, 9.7% volatility and zero correlation to stocks and bonds.
  - Search snippets give a net Sharpe of 0.76 (2017 version), and 0.77 for the 2014 white paper (1880-2013: 11.2% net, 9.7% volatility).
  - Snippets disagree on the gross return (14.9% or 18.0%) and on the weakest decade (the 1910s at 1.6% or 5.7% net).
- **Mechanism claimed:** initial underreaction and delayed overreaction to news, herding, central-bank behaviour and frictions. These are listed on the AQR page for their 2013 *Demystifying Managed Futures* paper, opened.
- **Limits (from CXO):**
  - Friction estimates are uncertain.
  - Some regime tests (NBER dating, inflation regimes) cannot be used in real time.
  - Investors could not have collected the data in time for much of the sample.
  - Feedback from trend traders is missing from the old data.
- **Full text or abstract:** introduction page plus a secondary summary.

**1.2 Lempérière, Y., C. Deremble, P. Seager, M. Potters and J.-P. Bouchaud (2014), "Two centuries of trend following."** [arXiv 1404.3274](https://arxiv.org/abs/1404.3274) (q-fin.PM), preprint. No journal reference on the arXiv page. Abstract only.
- Commodities, currencies, stock indexes and bonds. Futures since 1960; spot series back to 1800.
- After removing the markets' overall upward drift, t-statistics are about **5 since 1960** and **10 since 1800**.
- The signal "saturates" for strong trends. The authors read this as fundamentalist traders stepping in.
- **No statistical decline in long trends** in recent years; **shorter trends have clearly weakened**.

**1.3 Baltussen, G., L. Swinkels and P. van Vliet (2021), "Global factor premiums."** *JFE* 142(3):1128-1154, doi 10.1016/j.jfineco.2021.06.030. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:142:y:2021:i:3:p:1128-1154). Abstract only.
- 24 global factor premiums across equity, bond, commodity and currency markets, 1800-2016.
- Replication gives "ambiguous" evidence once p-hacking is accounted for. Out-of-sample tests (data before the original samples) show "strong and robust presence of the large majority" of premiums, with limited decay.
- The abstract does not single out trend. A secondary search says time-series momentum is one of the six core factors (UNVERIFIED on an opened page).

**Single market against the portfolio.**
- The century paper's per-market average Sharpe is about 0.4 gross.
- The diversified gross Sharpe in Moskowitz-Ooi-Pedersen is about 1.3 (secondary; 2.1).
- The arithmetic in point 2 above (mine) shows that this needs dozens of markets with average pairwise correlation near 0.08.
- Babu et al. (2020) list diversification as one of three drivers of trend returns, and find it did not decline in the 2010s (5.3).

- **Fund launched:** AQR's managed-futures mutual fund (5.4).
- **Verdict: ALIVE** in long-run backtests of diversified long-short portfolios (positive every decade, with two-century t-statistics near 10). This does not speak to a five-fund long-only version.

### 2. Moskowitz, Ooi and Pedersen (2012) and the re-tests

**2.1 Moskowitz, T. J., Y. H. Ooi and L. H. Pedersen (2012), "Time series momentum."** *JFE* 104(2):228-250, doi 10.1016/j.jfineco.2011.11.003. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:228-250), the [AQR data page](https://www.aqr.com/library/data-sets/time-series-momentum-original-paper-data) and [Quantpedia](https://quantpedia.com/strategies/time-series-momentum-effect/) (secondary). Abstract only.
- **Data:** 58 liquid futures and forwards: 24 commodities, 12 currency pairs, 9 developed equity indexes and 13 developed government bonds (Quantpedia). The AQR factor file covers January 1985 to December 2009. Quantpedia's table runs 1965-2009.
- **Rule:** long if the past 12-month excess return is positive, short if negative. Hold one month. Size positions inversely to volatility.
- **Results:**
  - Significant time-series momentum in "each" of the 58 instruments.
  - Returns persist 1 to 12 months, then partly reverse.
  - The diversified portfolio has little exposure to standard factors and "performs best in extreme markets".
  - Gross Sharpe **1.31**, and 1.1 in 1966-1985 (Quantpedia, secondary; costs excluded).
- **Mechanism claimed:** initial underreaction and delayed overreaction. Speculators profit at hedgers' expense (CFTC position data).
- **Limits:** gross of costs; uses volatility scaling (see 2.2); long-short futures.

**2.2 Kim, A. Y., Y. Tse and J. K. Wald (2016), "Time series momentum and volatility scaling."** *Journal of Financial Markets* 30:103-124, doi 10.1016/j.finmar.2016.05.003. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/finmar/v30y2016icp103-124.html) and the [Quantpedia summary](https://quantpedia.com/deconstructing-the-time-series-momentum-strategy/) (secondary). Abstract only.
- **Data:** 55 futures, 1985-2013. Alphas are compared over 1985-2009, MOP's period.
- **Result:**
  - MOP's alpha is "largely driven by volatility scaling" (risk-parity weighting), not by the trend sign.
  - **Without scaling, TSMOM and buy-and-hold give similar cumulative returns, and their alphas do not differ significantly.**
  - Alpha: 1.27% a month scaled; 0.41% unscaled; cross-sectional momentum 0.95% (secondary).
  - Unscaled TSMOM beat buy-and-hold in 29 of 55 contracts; scaled, in 31 (secondary).
- **Periods:** the advantage is concentrated before 2001. TSMOM underperforms buy-and-hold in 2009-2013 (secondary).
- t-statistics are not on the opened pages.

**2.3 Huang, D., J. Li, L. Wang and G. Zhou (2020), "Time series momentum: Is it there?"** *JFE* 135(3):774-794, doi 10.1016/j.jfineco.2019.08.004. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794). Abstract only.
- **Result:**
  - Asset-by-asset regressions show little predictability, in and out of sample.
  - The pooled regression's large t-statistic falls short of bootstrap critical values.
  - The strategy is profitable but performs about the same as a "time-series history" (TSH) rule. TSH goes long assets with positive historical average returns and needs no predictability.
- **Sample:** 55 assets, 1985-2015 (snippet, UNVERIFIED).
- **Numbers via a critic (PRACTITIONER blog, opened):** [Philosophical Multicore, 4 Feb 2026](https://buttondown.com/mdickens/archive/contra-time-series-momentum-is-it-there/).
  - Quoted from the paper: TSMOM 4.8% a year (t = 4.73); TSH 3.0% (t = 2.70); TSMOM four-factor alpha 1.81% (t = 1.94).
  - The blog's own regression: TSMOM on TSH alpha 4.17% (t = 4.14), R² 0.04. TSMOM equity beta −0.03 against 0.19 for TSH.
  - The blogger is confident the effect is real gross, and only "moderately confident" it survives costs. In his test, a live trend index's net alpha was 1.36% (t = 0.60).

**2.4 Jo, Y. and J. Kim (2019), "Revisiting the Time Series Momentum Anomaly."** *Annals of Economics and Finance* 20(2):767-782. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/cuf/journl/y2019v20i2jokim.html). Abstract only.
- A "significant and economically meaningful" TSMOM anomaly regardless of the volatility scaling method, still present "until recent years".
- Sample and assets are not on the page. Whether "no scaling" was one of the methods is not stated.

**2.5 Goyal, A. and N. Jegadeesh (2018), "Cross-Sectional and Time-Series Tests of Return Predictability: What Is the Difference?"** *RFS* 31(5):1784-1824, doi 10.1093/rfs/hhx131. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/oup/rfinst/v31y2018i5p1784-1824..html). Abstract only.
- Time-series strategies hold a time-varying net long position; cross-sectional strategies are zero-net. For stocks, that net long position explains most of the performance gap.
- Across international asset classes, risk-scaled cross-sectional strategies "clearly outperform" risk-scaled time-series ones.

**2.6 Babu, A., A. Levine, Y. H. Ooi, L. H. Pedersen and E. Stamelos (2020), "Trends Everywhere."** *Journal of Investment Management*, 28 Feb 2020. Peer-reviewed practitioner journal (AQR authors). Opened the [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Trends-Everywhere). Abstract only.
- "New out-of-sample evidence": 82 securities not previously studied, plus 16 long-short equity factors.
- Covers emerging equity index futures, rate swaps, emerging currencies, exotic commodities, CDS indexes, **volatility futures** and **long-short equity factors**.
- TSMOM "has worked" across these, over several horizons. Sample and Sharpe ratios are not on the page.

**2.7 Kurth, J. G., Z. Eisler, A. Rej and J.-P. Bouchaud (2026), "Is Trend Still Your Friend?"** [arXiv 2607.01550](https://arxiv.org/abs/2607.01550), preprint. Opened (re-opened for this note). Abstract only.
- About 100 futures, 1995-2025.
- Since about 2009, short-term trends stopped paying.
- On contracts with a small tick relative to volatility, post-2008 trend profit and loss "collapsed... across all signal horizons". Large-tick contracts were "essentially intact".
- Cause claimed: high-frequency market makers pull liquidity ahead of predictable trend flow, which breaks the self-reinforcing loop.
- Capacity, electronification and changes in CTA order flow do not fit the timing or the cross-section.

**2.8 Benhamou, E. et al. (2025), "Re-evaluating Short- and Long-Term Trend Factors in CTA Replication."** [arXiv 2507.15876](https://arxiv.org/html/2507.15876v1), preprint (cs.AI). Opened the HTML.
- Replicates the SG CTA Trend Index with 24 futures, January 2010 to June 2025.
- Long-term trend sleeve: Sharpe **1.25 in 2010-2015** and **0.40 in 2016-2020** (Tables 6 and 7).
- Short-term trend alone: Sharpe 0.20, against 0.39 for long-term.
- Blending the two improves return over maximum drawdown.

**Own sample, after sample, after publication (MOP: sample to 2009, published 2012).**
- **Own sample:** gross Sharpe about 1.3 (secondary).
- **After the sample (2010-2012):**
  - SG Trend Index: 2011 −7.9%; 2012 negative (5.1).
  - Kim-Tse-Wald: TSMOM below buy-and-hold in 2009-2013.
  - Baltas: the volatility-parity trend Sharpe fell to 0.31 in 2009-2013 (3.4 below).
- **After publication (2013-2025):**
  - A long drought to 2018, then 2019-2022 +61.3% cumulative and 2022 the best year on record.
  - Then a −20.4% drawdown in 2024-25 (section 5).
  - Benhamou's long-term sleeve: Sharpe 1.25 in 2010-15, then 0.40 in 2016-20.
- **AQR's TSMOM factor file** is updated monthly ("Time Series Momentum: Factors, Monthly", dated 29 May 2026, listed on the AQR data page). It would allow a direct after-publication check. I did not compute anything from it.

**Fund launched:** AQR Managed Futures Strategy Fund, January 2010 (5.4).

**Verdicts:**
- Diversified long-short TSMOM in futures: **WEAKENED.** It is robust gross over long histories and in new markets. Net of fees after 2008 it is much weaker, and its single-asset statistics are disputed.
- "Unscaled trend beats buy-and-hold": **CONTESTED.** Kim-Tse-Wald and Huang et al. say no; Jo-Kim say yes.
- Fast trend in small-tick futures: **DEAD** since about 2009 (preprint).

### 3. Long-only trend on a handful of funds

**3.1 Faber, M. (2007), "A Quantitative Approach to Tactical Asset Allocation."** *Journal of Wealth Management*, Spring 2007 (snippet; UNVERIFIED on a journal page). Updates in 2009 and February 2013 (SSRN 962461). Opened the [CXO summary of the 2013 update](https://www.cxoadvisory.com/technical-trading/long-term-outperformance-from-trends-defined-by-moving-averages) (secondary, 16 Aug 2013).
- **Design:**
  - Five total-return indexes: S&P 500, 10-year Treasury, MSCI EAFE, GSCI commodities and NAREIT.
  - Equal weight, monthly. Each index held only while above its 10-month simple moving average; otherwise 90-day T-bills.
  - **Frictions and taxes ignored.**
- **Results, gross (timing against buy-and-hold):**

| Test | Return | Volatility | Sharpe | Maximum drawdown |
|---|---|---|---|---|
| S&P 500, 1901-2012 | 10.2% vs 9.3% | 12.0% vs 17.9% | 0.55 vs 0.32 | −50.3% vs −83.5% |
| Five assets, 1973-2012 | 10.5% vs 9.9% | 7.0% vs 10.3% | 0.73 vs 0.44 | −9.5% vs −46.0% |
| Five assets, 2006-2012 (since publication) | CXO repeats the 1973-2012 figures, an apparent error | 6.0% vs 3.9% | 0.61 vs 0.16 | — |

- **Other details:**
  - Won "only three of seven years" in 2006-2012. The edge came mainly from **avoiding 2008**. It did not widen the gap over 1940-2000.
  - On average 70% invested. Three to four round trips a year.
  - Shorter averages (3, 6, 9 and 12 months) also beat buy-and-hold on gross Sharpe.
- **CXO caveats:** possible data snooping in the 10-month choice; indexes are not tradable; the multi-asset edge may rest on rare events like 2008.

**3.2 PRACTITIONER: the record after Faber's publication.**
- [Canadian Couch Potato, 30 Dec 2013](https://canadiancouchpotato.com/2013/12/30/the-failed-promise-of-market-timing/) (opened):
  - The model trailed buy-and-hold **every year in 2009-2012**: 4.95% a year against 11.64%.
  - By Faber's own data, it trailed in 12 of the 17 years from 1975 to 1991.
  - The **AdvisorShares/Cambria Global Tactical ETF (GTAA)** launched in October 2010, with Faber and Richardson as managers. It lost 7.29% in 2011 while the five-fund model gained 2.49%.
  - Its three-year return to 27 Dec 2013 was 0.42% a year, against 6.83% and 6.27% for five- and ten-fund buy-and-hold.
  - A later report says Faber left the sub-adviser role (etf.com snippet, UNVERIFIED). Current status not verified.
- [Concretum Research, 23 Jun 2026](https://concretumgroup.substack.com/p/global-tactical-asset-allocation) (opened, behind a paywall after the first screen):
  - Faber's five-asset rule re-run without changes. In-sample 1972-2005: Sharpe 0.81, CAGR 11.7%, maximum drawdown 9.5%.
  - Out of sample, January 2006 to March 2025: Sharpe 0.68, CAGR 6.05%, maximum drawdown 11.7%.
  - No buy-and-hold comparison and no cost figure are visible.
- A 2018 "Revisited 10 Years Later" update in the *Journal of Portfolio Management* is reported by search snippets only (UNVERIFIED).

**3.3 Zakamulin, V. (2014), "The real-life performance of market timing with moving average and time-series momentum rules."** *Journal of Asset Management* 15(4):261-278, doi 10.1057/jam.2014.25. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/pal/assmgt/v15y2014i4d10.1057_jam.2014.25.html) and the [CXO summary](https://www.cxoadvisory.com/technical-trading/net-performance-of-sma-and-intrinsic-momentum-timing-strategies) of the November 2013 version (secondary).
- **Data:** S&P Composite, Dow, long-term and intermediate-term US government bonds, monthly, 1926-2012. Out of the market means T-bills.
- **Rules:** moving average and TSMOM with 2- to 24-month lookbacks. Re-optimised on data to date, then tested out of sample. A bootstrap that keeps serial correlation is also used.
- **Costs:** one-way 0.5% for stock indexes and 0.1% for bond indexes.
- **Results (net Sharpe):**
  - Out of sample, 1930-2012: 3 of 8 combinations beat buy-and-hold: SMA on S&P +10%, TSMOM on S&P +12%, SMA on intermediate bonds +10%.
  - Bootstrap: 2 of 8 beat it.
  - "At best marginally better risk-adjusted performance than buy-and-hold."
- **Where it came from:**
  - Severe bear markets in 1930-31, 1973-74, 2001-02 and 2007-08. Timing lagged throughout 1975-1999.
  - Timing lost to buy-and-hold in about 80% of the spells between an exit and the next entry.
  - For stocks, timing returns had **fatter left tails and thinner right tails**.
  - Stronger serial correlation in an index went with better timing.
  - The abstract calls published performance "highly overstated".

**3.4 Zakamulin, V. (2015), "A Comprehensive Look at the Real-Life Performance of Moving Average Trading Strategies."** Working paper, SSRN 2677212. Opened the [CXO summary](https://www.cxoadvisory.com/technical-trading/long-run-moving-average-horse-race-for-timing-the-u-s-stock-market) (secondary, 9 Nov 2015). Not peer-reviewed in this version.
- S&P Composite, monthly, 1860-2014. Out-of-sample from 1870. Four rule types. One-way switching cost 0.25%.
- Every rule had a higher Sharpe than the market in all periods. That is because returns fell less than volatility.
- **Statistically superior:** only two rules over the full period and one in 1860-1942; **none in 1932-2014** (Sharpe 7-14% higher, not significant).
- Gains came from bear markets in the 1870s, 1900s, 1930s, 1970s and 2000s.
- The rules missed the biggest up months along with the biggest down months.
- A snippet of the SSRN abstract says the shape of the weighting function does not improve results (UNVERIFIED).

**3.5 Glabadanidis, P. (2015), "Market Timing With Moving Averages,"** *International Review of Finance* 15(3):387-425, doi 10.1111/irfi.12052 ([EconPapers](https://econpapers.repec.org/RePEc:bla:irvfin:v:15:y:2015:i:3:p:387-425)), **and the reply, Zakamulin, V. (2018), "Revisiting the Profitability of Market Timing with Moving Averages,"** *IRF* 18(2):317-327, doi 10.1111/irfi.12132 ([EconPapers](https://econpapers.repec.org/RePEc:bla:irvfin:v:18:y:2018:i:2:p:317-327)). Both peer-reviewed; abstracts only.
- **Glabadanidis:** US decile portfolios, seven international markets and 18,000 stocks. Risk-adjusted returns of **3-7% a year after costs**. The rule behaves like an at-the-money protective put.
- **Zakamulin:** the result is "too good to be true" because of **look-ahead bias**. Without it, the moving-average rule is statistically indistinguishable from buy-and-hold.

**3.6 Clare, A., J. Seaton, P. N. Smith and S. Thomas.** Peer-reviewed. Abstracts only.
- **(2013), "Breaking into the blackbox: Trend following, stop losses and the frequency of trading – The case of the S&P500,"** *Journal of Asset Management* 14(3):182-194, doi 10.1057/jam.2013.11 ([IDEAS](https://ideas.repec.org/a/pal/assmgt/v14y2013i3d10.1057_jam.2013.11.html)).
  - About 60 years of the S&P 500.
  - Simple rules including the 200-day average "dominate the long-only, passive investment".
  - Stop-losses add no value. Month-end decisions beat more frequent trading.
  - Costs are not stated on the page.
- **(2016), "The trend is our friend: Risk parity, momentum and trend following in global asset allocation,"** *Journal of Behavioral and Experimental Finance* 9:63-80, doi 10.1016/j.jbef.2016.01.002 ([IDEAS](https://ideas.repec.org/a/eee/beexfi/v9y2016icp63-80.html); [York WP 12/25](https://ideas.repec.org/p/yor/yorken/12-25.html)).
  - Equities, bonds, commodities and real estate.
  - Trend following gives a "substantial improvement in risk-adjusted performance" over buy-and-hold, and beats risk parity.
  - Combining relative momentum with trend keeps momentum's higher return "with much reduced volatility and drawdowns".
  - Sample and numbers are not on the pages.

**3.7 Tests of classic moving-average rules after publication.** All peer-reviewed; abstracts only.
- **Bajgrowicz, P. and O. Scaillet (2012),** *JFE* 106(3):473-491, doi 10.1016/j.jfineco.2012.06.001 ([EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491)).
  - Daily Dow, 1897-2011, with false-discovery-rate controls.
  - The best rules could not be picked in advance. Performance is "completely offset by the introduction of low transaction costs".
- **Fang, J., B. Jacobsen and Y. Qin (2014),** *Review of Financial Economics* 23(1):30-45, doi 10.1016/j.rfe.2013.05.004 ([IDEAS](https://ideas.repec.org/a/eee/revfin/v23y2014i1p30-45.html)).
  - The exact Brock-Lakonishok-LeBaron rules on fresh 1987-2011 data: "no evidence" of predictability.
  - Bias in the original study is more likely than markets becoming efficient.
- **Taylor, N. (2014), "The rise and fall of technical trading rule success,"** *JBF* 40:286-302, doi 10.1016/j.jbankfin.2013.12.004 ([IDEAS](https://ideas.repec.org/a/eee/jbfina/v40y2014icp286-302.html)).
  - Dow members, 1928-2012.
  - Profits are "confined to particular episodes primarily from the mid-1960s to mid-1980s" and "rely on the ability of investors to short-sell".
- **Marshall, B. R., N. H. Nguyen and N. Visaltanachoti (2017), "Time series momentum and moving average trading rules,"** *Quantitative Finance* 17(3):405-421, doi 10.1080/14697688.2016.1205209 ([IDEAS](https://ideas.repec.org/a/taf/quantf/v17y2017i3p405-421.html)).
  - Moving-average rules signal earlier than TSMOM, with "meaningful return gains".
  - "Both rules perform best outside of large stock series."
- **Neely, C., D. Rapach, J. Tu and G. Zhou (2014), "Forecasting the Equity Risk Premium: The Role of Technical Indicators,"** *Management Science* 60(7):1772-1791, doi 10.1287/mnsc.2013.1838 ([EconPapers](https://econpapers.repec.org/RePEc:inm:ormnsc:v:60:y:2014:i:7:p:1772-1791)).
  - Technical indicators predict the US equity premium in and out of sample, as well as macro variables do.
  - They "better detect the typical decline in the equity risk premium near business-cycle peaks". Macro variables catch the rise near troughs.
  - Sample not on the page.

**3.8 Random timing and stop rules.**
- **Kaminski, K. M. and A. W. Lo (2014), "When do stop-loss rules stop losses?"** *Journal of Financial Markets* 18:234-254, doi 10.1016/j.finmar.2013.07.001 ([IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html)). Peer-reviewed; abstract only.
  - A framework for the value a stop-loss adds or subtracts.
  - On index futures, "certain stop-loss policies can increase expected return while substantially reducing volatility" at longer sampling frequencies.
  - The random-walk result (stops always lower expected return; they help only with momentum or regime switching) comes from search excerpts (snippet).
- **Ilomäki, J., H. Laurila and M. McAleer (2018), "Market Timing with Moving Averages,"** Econometric Institute Research Paper EI 2018-28, Erasmus ([record](https://repub.eur.nl/pub/110015)). Working paper; abstract only.
  - Lower-frequency moving-average checks give higher average returns with volatility about unchanged. Volatility falls about 30% against buy-and-hold.
  - **The same 30% cut appears when an investor holds stocks at random half the time.**
- A Complutense working paper (Chang) reportedly finds the 200-day rule had a lower Sharpe than random timing unless checked monthly (snippet, UNVERIFIED).

**3.9 PRACTITIONER: live long-only trend products.**
- **Pacer Trendpilot US Large Cap ETF (PTLC).** It moves between 100%, 50% and 0% S&P 500 by the index's 200-day average (snippet). Listed June 2015; expense ratio 0.60%.
  - [etfcentral](https://www.etfcentral.com/compare-etfs/PTLC-vs-SPY) (opened; as of 9 Dec 2026; the page does not say whether figures are cumulative or include dividends): 3 years +37.64% against SPY +62.63%; 5 years +45.33% against +66.19%.
  - A Morningstar article title says "This Fund Followed the Rules. That Was the Problem" (snippet; page refused access).
- [Klement, CFA Institute blog, 5 Dec 2016](https://rpc.cfainstitute.org/blogs/enterprising-investor/2016/dumb-alpha-tactical-errors) (opened):
  - Cites a study in which none of 57 tactical allocation funds beat a balanced index fund over three or five years. Average underperformance was 5-6% a year.
  - A reader comment disputes the benchmark choice.

**Verdicts:**
- Long-only moving-average timing of a large-stock index **to raise return**: **DEAD.** The post-publication and out-of-sample tests above find nothing significant after costs, and live products lagged.
- The same rule **to cut drawdowns in slow, deep bear markets**: **ALIVE.** It is consistent across Faber, Zakamulin and Clare. Its cost is lagging in long bull markets, and part of the volatility cut is mechanical.
- Long-only multi-asset trend (Faber type; H022 REJECTED here): **WEAKENED.** Risk reduction persists. The return edge rests on 2008-type episodes, and the live ETF lagged.

### 4. Designs the literature treats as different in kind

**4.1 Volatility scaling.**
- Kim-Tse-Wald (2.2): scaling is the main source of TSMOM's alpha. Contested by Jo-Kim (2.4).
- **Bongaerts, D., X. Kang and M. van Dijk (2020), "Conditional Volatility Targeting,"** *FAJ* 76(4):54-71, doi 10.1080/0015198X.2020.1790853 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v76y2020i4p54-71.html)). Peer-reviewed; abstract only.
  - "Conventional volatility targeting fails to consistently improve performance in global equity markets" and can deepen drawdowns.
  - Changing exposure only in extreme high- and low-volatility states improves Sharpe, drawdowns and tail risk "with low turnover and leverage", in major equity markets and for momentum factors.
  - Sample not on the page. The abstract does not say whether the version without leverage alone works.
- Earlier note (11-29, topic 1): Moreira-Muir (works) against Cederburg et al. and Liu-Tang-Zhou (fails in real time). Harvey et al. 2018: volatility targeting helps equities and credit, not bonds.
- **Verdict: CONTESTED** for long-only, unlevered use.

**4.2 Blends of horizons and turning points.**
- **Levine, A. and L. H. Pedersen (2016), "Which Trend Is Your Friend?"** *FAJ* 72(3):51-66, doi 10.2469/faj.v72.n3.3 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v72y2016i3p51-66.html)). Peer-reviewed; abstract only.
  - 58 instruments, 1985-2015.
  - TSMOM and moving-average crossovers are "equivalent representations in their most general forms". They also capture Hodrick-Prescott, Kalman and other linear filters.
  - "Both strategies perform similarly for all horizons."
- **Goulding, C. L., C. R. Harvey and M. G. Mazzoleni (2023), "Momentum turning points,"** *JFE* 149(3):378-406, doi 10.1016/j.jfineco.2023.05.007 ([EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:149:y:2023:i:3:p:378-406)). Peer-reviewed; abstract only.
  - Slow and fast TSMOM define four US stock-market phases: bull, correction, bear and rebound.
  - Steep declines in bear phases predict **negative** expected returns.
  - "Intermediate-speed" blends of slow and fast momentum turn this into positive unconditional alpha.
- **Goulding, Harvey and Mazzoleni (2024), "Breaking Bad Trends,"** *FAJ* 80(1):84-98, doi 10.1080/0015198X.2023.2270084 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v80y2024i1p84-98.html)). Peer-reviewed; abstract only.
  - Trend breaks hurt monthly trend strategies. **They became more frequent in the US expansion after 2008.**
  - A dynamic rule that uses corrections and rebounds "repairs" the strategies.
- Benhamou et al. 2025 (2.8): blending short and long trend improves return over drawdown in the CTA replication.
- **Verdicts:** fixed blends, **same family as H022** (Levine-Pedersen). Dynamic turning-point blends, **ALIVE per one research team**; no independent re-test found.

**4.3 Trend as a crisis hedge (the smile).**
- **Fung, W. and D. A. Hsieh (2001), "The Risk in Hedge Fund Strategies: Theory and Evidence from Trend Followers,"** *RFS* 14(2):313-341 ([EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:14:y:2001:i:2:p:313-41)). Peer-reviewed; abstract only.
  - Trend-follower returns are option-like and are explained by lookback straddles better than by asset indexes.
- **Hamill, C., S. Rattray and O. Van Hemert (2016), "Trend Following: Equity and Bond Crisis Alpha,"** Man AHL working paper (co-authors per snippet). Opened the [Man summary](https://www.man.com/maninstitute/trend-following-equity-and-bond-crisis-alpha). Not peer-reviewed.
  - Bonds, commodities, currencies and equity indexes, 1960-2015.
  - Best performance in the worst equity and bond environments, with a "bond smile" more marked than the equity smile.
  - **Restricting the strategy from being long equities or bonds** raises crisis alpha but lowers general performance. A long-only restriction was **not** tested.
  - Lags 1-4 and 9-11 months worked; lags 5-8 underperformed.
- **Harvey, C. R., E. Hoyle, S. Rattray, M. Sargaison, D. Taylor and O. Van Hemert (2019), "The Best of Strategies for the Worst of Times: Can Portfolios Be Crisis Proofed?"** *JPM* 45(5):7-28, doi 10.3905/jpm.2019.45.5.007 ([Duke record](https://scholars.duke.edu/publication/1454243); [Man summary](https://www.man.com/maninstitute/can-a-portfolio-be-crisis-proofed)). Peer-reviewed practitioner journal; abstract and summary only.
  - 1985-2018, eight S&P 500 drawdowns of more than 15%.
  - Puts are the most reliable hedge but cost "nearly 8% per year". Treasuries' post-2000 negative correlation with stocks is "atypical", so bonds may be "an unreliable crisis hedge". Gold's long-run return is "close to zero".
  - Futures TSMOM did well in drawdowns. "Restricting these strategies from taking long equity positions further enhances their protective properties."
- **Dao, T.-L., T.-T. Nguyen, C. Deremble, Y. Lempérière, J.-P. Bouchaud and M. Potters, "Tail protection for long investors: Trend convexity at work,"** *Journal of Investment Strategies* ([IDEAS](https://ideas.repec.org/a/rsk/journ6/5376716.html); [arXiv 1607.02410 HTML](https://ar5iv.labs.arxiv.org/html/1607.02410)). Peer-reviewed; I read the arXiv HTML.
  - Trend profit equals long-term minus short-term realised variance.
  - It gives no protection against moves on time scales much shorter than its window: "it is wrong to expect a 6 to 9 months trending system rebalanced every week" to hedge a crash of a few days.
  - Uses S&P 500 futures 1983-2015 and an SG CTA replication 2000-2015.
- **Man Group, "Gaining Momentum: Where Next for Trend-Following?"** (PRACTITIONER, data to May 2022, [page](https://www.man.com/maninstitute/gaining-momentum-trend)).
  - Bond gains in crises usually come from long bonds. 2022 was "the notable exception", with gains from **short** bond exposure.
- **Verdicts:** **ALIVE** for diversified long-short portfolios. **WEAKENED** for long-only: no short side; protection only in declines longer than the window; and the bond leg depends on the stock-bond correlation.

**4.4 Trend applied to a different object.**
- **Treasury curve.** **Durham, J. B. (2015), "Can Long-Only Investors Use Momentum to Beat the US Treasury Market?"** *FAJ* 71(5):57-74, doi 10.2469/faj.v71.n5.3 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v71y2015i5p57-74.html)). Peer-reviewed; abstract only. Also NY Fed Staff Report 657 (2013) and [Liberty Street Economics, 7 May 2014](https://libertystreeteconomics.newyorkfed.org/2014/05/can-investors-use-momentum-to-beat-the-us-treasury-market) (opened).
  - Cross-sectional momentum across maturity buckets. Long-only and index-duration-neutral.
  - FAJ version, March 1985 to December 2013, average of 20 lookbacks: **information ratio 0.46**, about **34 bp a year** over the index (up to 57 bp).
  - Fed version, six Barclays buckets, December 1996 to July 2013: about 120 bp a year, tracking error 153 bp, information ratio 0.79. Bid-ask spreads would need to average 9-56 bp to erase significance.
  - Positively skewed. Weakly tied to the state of the Treasury market. Partly linked to term-premium estimates.
  - **Verdict: ALIVE but small; one author; no re-test found.**
- **Another asset's trend.** **Pitkäjärvi, A., M. Suominen and L. Vaittinen (2020), "Cross-asset signals and time series momentum,"** *JFE* 136(1):63-85, doi 10.1016/j.jfineco.2019.02.011 ([EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:136:y:2020:i:1:p:63-85)). Peer-reviewed; abstract only.
  - 20 countries. Past bond returns predict equity returns **positively**; past equity returns predict bond returns **negatively**.
  - A diversified cross-asset portfolio has a Sharpe "45% higher" than standard TSMOM.
  - Mechanism: slow-moving capital. Sample not on the page; long-short.
  - **Verdict: ALIVE in one paper; no replication found.**
- **Economic data.** **Brooks, J. (2017), "A Half Century of Macro Momentum,"** AQR white paper, stated as published in *JPM* ([AQR page](https://www.aqr.com/insights/research/white-papers/a-half-century-of-macro-momentum)). Summary only.
  - Long assets whose macro fundamentals improve, short those that worsen. "Low correlation to traditional asset classes"; may diversify in falling equity markets and rising yields.
  - A 2023 follow-up uses 12-month changes in short-term yields as the policy signal (snippet).
  - **Verdict: ALIVE per its authors; no independent test found.**
- **Volatility.**
  - Babu et al. 2020 (2.6) include volatility futures (long-short).
  - [CXO, "Exploitable VIX Trends?", 11 Oct 2016](https://www.cxoadvisory.com/equity-premium/exploitable-vix-trends) (PRACTITIONER, opened). VIX 10- to 200-day averages switching SPY to SH or SHY, June 2006 to September 2016: "The signals do not work well for timing SPY-SH, SPY-SHY". Short sample; snooping warned.
  - **Stanley, S. T. and W. J. Trainor (2021),** *Journal of Investment Strategies* 10(3), doi 10.21314/JOIS.2021.013 ([risk.net](https://www.risk.net/journal-of-investment-strategies/7902976/forecasting-volatility-and-market-returns-using-the-cboe-volatility-index-and-its-options)). Peer-reviewed; abstract only. A rule buying the S&P 500 when VIX and the VIX-option smirk all fall earns 1.96% a month against 0.84%, but fires about 10% of the time and "would not beat" buy-and-hold. The abstract does not make clear whether the signal is known before the return.
  - **Verdict: DEAD as a SPY switch (thin evidence, one practitioner test); no peer-reviewed test of a VIX moving-average rule found.**
- **A spread or factor.**
  - **Ehsani, S. and J. T. Linnainmaa (2022), "Factor Momentum and the Momentum Factor,"** *JF* 77(3):1877-1919, doi 10.1111/jofi.13131 ([EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:3:p:1877-1919)). Peer-reviewed; abstract only. The average factor earns about 6 bp a month after a losing year and 51 bp after a winning year. Momentum "times other factors".
  - Gupta and Kelly (2019, *JPM*): time-series factor momentum Sharpe 0.84 over 65 factors (snippet, UNVERIFIED).
  - **Verdict: ALIVE for long-short factors; ETF spread proxies untested in what I opened.**

**4.5 Relative (cross-asset) momentum.**
- **Asness, C. S., T. J. Moskowitz and L. H. Pedersen (2013), "Value and Momentum Everywhere,"** *JF* 68(3):929-985 ([AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Value-and-Momentum-Everywhere); [IDEAS](https://ideas.repec.org/a/bla/jfinan/v68y2013i3p929-985.html)). Peer-reviewed; abstract only.
  - "Consistent value and momentum return premia across eight diverse markets and asset classes".
  - Momentum returns correlate more across asset classes than passive exposures do. Funding liquidity risk is a partial source.
- **Geczy, C. and M. Samonov (2015), "215 Years of Global Multi-Asset Momentum: 1800-2014."** Working paper. Opened the [CXO summary](https://www.cxoadvisory.com/momentum-investing/asset-class-price-momentum-over-the-very-long-run/) (secondary).
  - 47 country equity markets, 301 sectors, 43 bond series, 76 commodities and 48 currencies. 12-2 month momentum, top third against bottom third.
  - Significant in all classes except commodity spot prices. Country equities 0.88% a month; bonds 0.13%. Multi-asset combination 0.45% a month gross.
  - **Many negative 10-year spells**, more before 1950. Cross-class momentum correlations "have recently risen".
  - Gross and frictionless, and the short side matters.
  - A snippet says cross-sectional momentum beat trend in significance (UNVERIFIED).
- **Blitz, D. C. and P. van Vliet (2008), "Global Tactical Cross-Asset Allocation: Applying Value and Momentum Across Asset Classes,"** ERIM ERS-2008-033-F&A ([IDEAS](https://ideas.repec.org/p/ems/eureri/12598.html)). Working paper; a JPM publication is reported but not verified.
  - 12 asset classes, 1986-2007. Long top quartile, short bottom quartile on value plus momentum: about 12% a year. Stable, and "sufficiently high to overcome transaction costs".
- Clare et al. 2016 (3.6): combining relative momentum with trend lowers volatility and drawdowns.
- Antonacci's "dual momentum" (absolute plus relative) appears in a *Journal of Management & Entrepreneurship* 2017 citation (snippet; the repository page refused connection; UNVERIFIED).
- **Verdict: ALIVE** gross and long-short over two centuries. A long-only top-k selection among a few funds is untested in what I opened. The lab's sector version (H026) is REJECTED.

### 5. The industry record after publication

**5.1 SG Trend Index** (PRACTITIONER). An equal-weighted index of large trend-following CTAs, net daily returns, reconstituted yearly ([SG page](https://cib.societegenerale.com/en/prime-services-indices/), opened; its numbers are stale, from 2015).

| Year | SG Trend | Source |
|---|---|---|
| 2008 | +20.9% | [Curvo](https://curvo.eu/backtest/en/market-index/sg-trend?currency=usd), [Cambridge Associates](https://www.cambridgeassociates.com/insight/does-trend-followings-recent-struggle-signal-that-the-strategy-is-structurally-broken/) |
| 2011 | −7.9% | Curvo |
| 2012 | negative (size not found) | [Hedgeweek, 6 Jan 2017](https://www.hedgeweek.com/cta-indices-post-positive-returns-december-after-difficult-year/): 2016 was "the first negative year's performance since 2012" |
| 2014 | about +19.75% (Newedge Trend Index, the earlier name) | snippet, UNVERIFIED |
| 2016 | −6.19% | Hedgeweek 2017 |
| 2018 | −8.2% | Curvo |
| 2019 | +9.22% ("best year since 2014") | [Hedgeweek, 9 Jan 2020](https://www.hedgeweek.com/ctas-close-best-year-2014-trend-followers-lead-performance-2019/) |
| 2020 | about +6.3% | snippet, UNVERIFIED; consistent with the 2019-22 total below |
| 2021 | +9.25% ("trend-followers") | [Hedgeweek, 7 Jan 2022](https://hedgeweek.com/december-gains-complete-best-year-ctas-2014) |
| 2022 | +27.35%, the record | [Hedgeweek, 10 Jan 2023](https://hedgeweek.com/news/flat-december-sees-ctas-complete-record-year-2022); [SG review via AlphaWeek](https://alpha-week.com/2022-cta-index-performance-review) |
| 2023 | about −4.2%; March −7.7% | snippets, UNVERIFIED |
| 2024 | about +2.6% | snippet, UNVERIFIED |
| 2025 | +2.39% (BTOP50 +2.81%; S&P 500 total return +17.89%) | [Top Traders Unplugged, 23 Jan 2026](https://www.toptradersunplugged.com/trend-following-performance-report-december-2025/) |

- January 2000 to August 2026: 5.59% a year, volatility 13.26%, Sharpe 0.36. Positive in 18 of 25 years. **Deepest and longest drawdown −20.7%, March 2015 to April 2021** (Curvo, USD).
- **May 2024 to May 2025: −20.4%**, the second-largest since 2000. There have been 16 drawdowns over 10% since 2000 (Cambridge Associates, 19 Aug 2025).
- SG's 2022 review: the Trend Index gained 61.3% over the four years to 2022. 27 of 30 constituents were positive. SG's simple replicator (the Trend Indicator) had 0.9 correlation with the index and about half its risk-adjusted return.
- 2022 sources: fixed income was the best sector, then currencies, then commodities (Hedgeweek). Bond gains came from short exposure (Man, 4.3).

**5.2 Bhardwaj, G., G. B. Gorton and K. G. Rouwenhorst (2014), "Fooling Some of the People All of the Time: The Inefficient Performance and Persistence of Commodity Trading Advisors."** *RFS* 27(11):3099-3132, doi 10.1093/rfs/hhu040 ([EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:27:y:2014:i:11:p:3099-3132.); [NBER w14424](https://www.nber.org/papers/w14424)). Peer-reviewed; abstract only.
- 1994-2012: CTA excess returns to investors (net of fees) were **insignificantly different from zero**. Gross excess returns were 6.1%.
- There is no gross alpha against simple public futures strategies. Database bias adjustments still leave an upward bias.
- The 2008 NBER version (1994-2007): net 85 bp a year over T-bills; gross 5.4%.

**5.3 Why the 2010s were weak: competing explanations.**
- **Fewer large moves.** **Babu, A., A. Levine, Y. H. Ooi, S. Schroeder and E. Stamelos (2020), "You Can't Always Trend When You Want,"** *JPM*, 31 Mar 2020 ([AQR page](https://www.aqr.com/Insights/Research/Journal-Article/You-Cant-Always-Trend-When-You-Want)). Summary only.
  - Lower returns came from "fewer large moves across markets". There was no evidence of a lower ability to profit from trends, or of less diversification. Uses the SG Trend Index.
  - Asness ([AQR, 25 Feb 2020](https://www.aqr.com/Insights/Perspectives/Sic-Transit-Gloria-Mundi), PRACTITIONER) says the same. He adds that risk limits on "one-way equity risk or bond risk" hurt AQR's fund.
- **Higher correlations.** **Baltas, N. and R. Kosowski (2015), "Demystifying Time-Series Momentum Strategies,"** SSRN working paper ([Imperial record](https://spiral.imperial.ac.uk/handle/10044/1/41472)). Abstract only.
  - 1974-2013. Poor post-2008 performance is due to "an increased level of pairwise correlations".
  - Better volatility estimators and trend detection cut turnover. A correlation-based leverage adjustment helps after costs.
  - Baltas (SSRN 2673124, via [Quantpedia](https://quantpedia.com/influence-of-correlations-on-time-series-momentum-strategies/), secondary): volatility-parity trend Sharpe 1.31 over 1988-2013 but **0.31 in 2009-2013**. Correlation-aware weights give 1.48 and 0.78.
- **Central banks.** **Georgopoulou, A. and J. Wang (2017), "The Trend Is Your Friend: Time-Series Momentum Strategies across Equity and Commodity Markets,"** *Review of Finance* 21(4):1557-1592, doi 10.1093/rof/rfw048 ([IDEAS](https://ideas.repec.org/a/oup/revfin/v21y2017i4p1557-1592..html)). Peer-reviewed; abstract only.
  - Robust TSMOM 1969-2015 across conventional asset classes.
  - Central-bank interventions "have distorted correlations across assets", which challenges such portfolios.
  - Mutual funds' trend exposure is mainly on the long side.
- **More trend breaks.** Goulding et al. 2024 (4.2): breaks became more frequent in the post-2008 expansion.
- **After crises.** **Hutchinson, M. C. and J. J. O'Brien, "Is This Time Different? Trend Following and Financial Crises,"** SSRN 2375733 (December 2013 version). Venue UNVERIFIED. Opened the [CXO summary](https://www.cxoadvisory.com/momentum-investing/futures-momentum-strategies-and-financial-crises/) and the authors' [Firstlinks article, 29 Aug 2014](https://www.firstlinks.com.au/time-different-trend-following-funds) (secondary).
  - 1921-2013: 21 equity indexes, 13 bonds, nine currencies and 21 commodities. Net of 2/20 fees.
  - Full sample: 12.1% excess, 11.0% volatility, Sharpe 1.1. Since 1980: 6.5%, 9.2%, Sharpe 0.71.
  - **First 24 months after six global crises: 4.0% against 13.6%** in other months. Over 48 months: 6.0% against 14.9%.
  - Spells of zero excess return lasted 18 to 54 months, about three years on average. Small crisis sample.
- **Microstructure.** Kurth et al. 2026 (2.7).
- **Inflation regimes as a tailwind.** **Neville, H., T. Draaisma, B. Funnell, C. R. Harvey and O. Van Hemert (2021), "The Best Strategies for Inflationary Times,"** *JPM* 47(8):8-37, doi 10.3905/JPM.2021.1.274 ([Duke record](https://scholars.duke.edu/publication/1494610)). Peer-reviewed; abstract only.
  - US, UK and Japan, about 95 years. Trend following gave the "most reliable protection during important inflation shocks"; bonds and equities suffered.

**5.4 Funds launched to capture the effect.**
- **AQR Managed Futures Strategy Fund (AQMIX), launched 5 January 2010** ([AQR fund page](https://funds.aqr.com/funds/aqr-managed-futures-strategy-fund), opened).
  - To 30 Nov 2026, net: **4.10% a year since inception** against 1.51% for T-bills; 10 years 5.62% against 2.48%.
  - AUM $3.6 billion (10 Dec 2026). The fund now "combines insights from both price trends and economic trends".
  - Calendar years ([AAII](https://www.aaii.com/fund/ticker/AQMIX), opened, data to 31 Oct 2026): 2016 −8.4%, 2017 −1.0%, 2018 −8.9%, 2019 +1.9%, 2020 −0.4%, 2021 −1.1%, 2022 +35.4%, 2023 +1.8%, 2024 +8.4%, 2025 +14.6%, 2026 to October +14.5%.
- **Cambria/AdvisorShares GTAA ETF (2010)** and **Pacer Trendpilot (2015)**: see 3.2 and 3.9.

**Verdict for the industry record after publication: WEAKENED.** The net Sharpe since 2000 is about 0.36, there was a six-year drawdown from 2015, 2022 was strong, and 2024-25 was deep. Investors' net returns were about T-bills in 1994-2012.

---

## Own sample, after sample, after publication

| Item | Own sample | After the sample | After publication |
|---|---|---|---|
| MOP TSMOM (sample to 2009; published 2012) | Gross Sharpe about 1.3 (secondary) | 2010-12: SG Trend 2011 −7.9%, 2012 negative. TSMOM below buy-and-hold in 2009-13 (KTW) | Drought to 2018. 2019-22 +61.3%. 2022 +27.35%. 2024-25 −20.4%. Long-term sleeve Sharpe 1.25 (2010-15) then 0.40 (2016-20) |
| HOP century (to 2016; published 2017) | Positive every decade since 1880; net Sharpe about 0.76 (UNVERIFIED) | 2018 −8.2% (SG Trend) | As above for 2019-2025 |
| Faber long-only (to 2005; published 2007) | 1973-2005 in-sample Sharpe 0.81 (practitioner re-run) | — | Won 3 of 7 years in 2006-12 (2008 the key year). Trailed every year 2009-12. 2006-Mar 2025 Sharpe 0.68 (practitioner). The live ETF lagged |
| Brock-Lakonishok-LeBaron moving averages (to 1986; published 1992) | Strong in-sample | 1987-2011: "no evidence" (Fang et al.) | Same; Dow member profits confined to the mid-1960s to mid-1980s (Taylor) |
| Zakamulin out-of-sample timing (to 2012/2014) | Marginal risk-adjusted gain; none significant 1932-2014 | No later test found | — |
| Durham curve momentum (to 2013) | Information ratio 0.46 (FAJ) | No later test found | — |
| Cross-asset signals (Pitkäjärvi et al. 2020) | Sample not on the page | No later test found | — |
| Turning-point blends (2023-24) | US stock market | No later test found | — |

---

## Conflicting findings

- **Is time-series momentum real asset by asset?** MOP find it in all 58 instruments. Huang et al. find little asset-by-asset evidence once tested properly. A critic accepts the statistical point but argues the portfolio still adds value against equities.
- **Is volatility scaling the source?** Kim-Tse-Wald say yes: unscaled TSMOM is about buy-and-hold. Jo-Kim say the anomaly holds "regardless of the volatility scaling method".
- **Time-series against cross-sectional.** Kim-Tse-Wald: cross-sectional alpha (0.95% a month) is about equal to scaled TSMOM and above unscaled. Goyal-Jegadeesh: risk-scaled cross-sectional "clearly outperform" risk-scaled time-series across asset classes.
- **Why the 2010s were weak.** Six explanations:
  - fewer large moves, with ability and diversification intact (Babu et al.; Asness);
  - higher pairwise correlations (Baltas-Kosowski);
  - central-bank distortions (Georgopoulou-Wang);
  - more trend breaks (Goulding et al.);
  - post-crisis weakness (Hutchinson-O'Brien);
  - microstructure on small-tick contracts (Kurth et al.).
  The first explicitly finds no loss of diversification; the second blames correlations.
- **Have slow trends weakened?** Lempérière et al. find "no statistical decline in long trends" (to 2013). Kurth et al. find a collapse "across all signal horizons" on small-tick contracts after 2008. Benhamou et al.'s long-term sleeve fell from Sharpe 1.25 to 0.40.
- **Moving-average timing of stocks.** Glabadanidis: 3-7% a year after costs. Zakamulin: look-ahead bias; indistinguishable from buy-and-hold. Clare et al.: the 200-day rule "dominates" passive holding (costs not on the page). Fang et al.: nothing on 1987-2011 data.
- **Long or short in crises.** Hamill and Harvey: barring long equity or bond positions raises protection. Asness: limits on one-way equity and bond bets hurt recent results.
- **Bonds as the hedge.** Hamill: crisis alpha comes from bonds as well as equities, and not only from the bond rally. Harvey: the post-2000 negative stock-bond correlation is atypical. 2022 confirmed that bonds can fall with stocks.
- **Net Sharpe of the century backtest against the live index.** About 0.76 net (backtest, UNVERIFIED) and 1.1 net (Hutchinson-O'Brien, 1925-2013) against 0.36 for the SG Trend Index since 2000.

---

## Verdicts (one line each)

- **Diversified long-short trend in futures (the HOP/MOP design): WEAKENED.** Robust gross over a century and in new markets; much weaker net of fees after 2008.
- **Unscaled trend against buy-and-hold: CONTESTED.** Kim-Tse-Wald and Huang et al. against Jo-Kim.
- **Long-only moving-average timing of a large-stock index, for higher return: DEAD.** Nothing significant after costs out of sample or after publication; live products lagged.
- **The same, for smaller drawdowns in slow bear markets: ALIVE.** Consistent across studies, but it costs return in long bull markets and part of the volatility cut is mechanical.
- **Long-only multi-asset trend (Faber type; H022 rejected here): WEAKENED.** The risk cut persists; the return edge rests on 2008-type episodes; the live ETF lagged.
- **Volatility scaling for a long-only, unlevered trader: CONTESTED.** Plain targeting fails for global equities (Bongaerts); the conditional version helps but uses some leverage.
- **Fixed blends of lookbacks:** not a new kind per Levine-Pedersen. **Dynamic turning-point blends: ALIVE** per one team, untested by others.
- **Crisis hedge: ALIVE** long-short; **WEAKENED** long-only (no short side, slow declines only, depends on the bond leg).
- **Treasury-curve momentum, long-only: ALIVE but small** (one author, to 2013).
- **Bond trend predicting stocks (cross-asset): ALIVE** in one JFE paper, never re-tested.
- **Macro momentum: ALIVE** per its authors only.
- **VIX trend as a SPY switch: DEAD** (thin, practitioner-only evidence).
- **Factor momentum: ALIVE** long-short; untested on ETF spreads.
- **Relative cross-asset momentum: ALIVE** gross long-short; long-only top-k untested; close in kind to H026.
- **Industry record after publication: WEAKENED.**
- **Fast trend in small-tick futures: DEAD** since about 2009 (preprint).

---

## State variables in one place

| Variable | Strengthens trend | Weakens trend | Source |
|---|---|---|---|
| Size of market moves (trend strength) | Large moves across markets | Muted moves (2010s) | Babu et al. 2020; Asness 2020 |
| Frequency of trend breaks | — | More corrections and rebounds (post-2008 expansion; 2025 tariff whipsaw) | Goulding et al. 2024; Cambridge Associates 2025 |
| Pairwise correlation across markets | Low correlation (more independent bets) | High correlation (post-2008); central-bank-distorted correlations | Baltas-Kosowski; Baltas; Georgopoulou-Wang |
| Time since a global financial crisis | — | About 4 years after a crisis starts | Hutchinson-O'Brien |
| Extreme equity years | Both very bad and very good years (smile) | Middling years | HOP; MOP; Hamill et al. |
| Inflation shocks | Accelerating inflation above about 5% | — | Neville et al. 2021 |
| Stock-bond correlation | Negative (bond leg hedges stocks) | Positive (2022: bonds fell with stocks) | Harvey et al. 2019; Man 2022 |
| Speed of declines | Declines longer than the lookback window | Sharp falls of days to weeks | Dao et al.; Zakamulin |
| Long bull markets | — | Long-only timing lags (1975-1999; 2009-2012) | Zakamulin 2014; Couch Potato 2013 |
| Serial correlation of the asset | Stronger autocorrelation | Near-random-walk series | Zakamulin 2014; Kaminski-Lo |
| Business-cycle stage | Near cycle peaks (trend signals catch the fall in the premium) | Near troughs (macro variables do better) | Neely et al. 2014 |
| Type of series | Outside large-stock series; young markets | Large-stock indexes | Marshall et al. 2017 |
| Ability to short | Short legs (stock-level technical profits needed them; crisis alpha) | Long-only constraint | Taylor 2014; Hamill; Harvey 2019 |
| Tick size and market making | Large-tick contracts | Small-tick contracts after about 2009 (HFT front-running) | Kurth et al. 2026 |
| Fees and costs | — | 2/20 fees absorbed gross CTA returns (1994-2012) | Bhardwaj-Gorton-Rouwenhorst 2014 |
| Volatility level | HOP: consistent whether volatility rises or falls | Plain volatility targeting can deepen equity drawdowns | HOP (CXO); Bongaerts et al. 2020 |

---

## Data each idea would need

- **From the lab's daily closes (have):**
  - each fund's own trend at any lookback;
  - realised volatility for scaling;
  - fast and slow signals for turning-point states;
  - IEF and TLT trend as a signal for SPY and the reverse (cross-asset);
  - SHY, IEF and TLT as three maturity buckets (Durham used six);
  - VIX's own trend;
  - spread series between funds (for example IWM against SPY, HYG against IEF);
  - relative ranks across funds.
  Start dates range from 1993 to 2007, so a multi-fund panel starts at its latest fund.
- **From the lab's T-bill yield (have):** the short-rate trend that Brooks's macro momentum uses. This is close to the signal in the rejected H035.
- **Needs a download:**
  - Treasury constant-maturity yields (for example FRED) for yield-trend signals and more curve buckets;
  - Barclays/Bloomberg maturity-bucket total-return indexes to rebuild Durham's six buckets;
  - growth and inflation forecasts (for example the Philadelphia Fed survey) for macro momentum;
  - Ken French factor returns for factor momentum;
  - country bond and equity indexes for Pitkäjärvi et al.'s 20-country design;
  - AQR's free monthly TSMOM factor file (to May 2026) for an after-publication check of MOP;
  - SG Trend Index daily history for industry comparisons;
  - CFTC Commitments of Traders data for the speculator-hedger mechanism.
- **Not usable by the lab:** futures and shorting (the century design); volatility futures; currencies.

---

## Could not verify (open these before relying on them)

- **HOP 2017:** journal volume and issue; the net Sharpe (0.76 or 0.77), the gross return (14.9% or 18.0%) and the weakest decade (1.6% or 5.7%); whether the 0.4 per-market average is gross or net.
- **MOP 2012:** the gross Sharpe of 1.31, the 1966-1985 Sharpe of 1.1 and Table 3 details (Quantpedia, secondary).
- **Kim-Tse-Wald:** alphas and the 29-of-55 count (Quantpedia, secondary); t-statistics not seen.
- **Huang et al.:** sample (55 assets, 1985-2015) and the return and t figures (a blog and a snippet).
- **Jo-Kim 2019:** whether "no scaling" was one of the methods tested.
- **Faber:** the original *JWM* volume and pages; the 2018 *JPM* "Revisited 10 Years Later" update and its numbers; the CXO 2006-2012 row, which repeats the 1973-2012 numbers.
- **Cambria GTAA ETF:** later history (Faber leaving; current status).
- **PTLC:** whether the etfcentral figures are cumulative and include dividends; the Morningstar article (refused access).
- **Kaminski-Lo:** the random-walk statement (snippet).
- **Ilomäki et al.:** published version. Chang's random-timing working paper (could not open).
- **Hutchinson-O'Brien:** publication venue.
- **SG Trend Index:** 2012 (size), 2013-2015, 2017, 2020, 2023 and 2024 figures (snippets); the 2014 Newedge figure.
- **Gupta-Kelly:** the 0.84 Sharpe. **Antonacci:** journal details. **Blitz-van Vliet:** *JPM* publication.
- **Geczy-Samonov:** "cross-sectional beats trend" and "bond momentum leads equities" (snippets).
- **Stanley-Trainor:** whether the VIX signal is known before the return it predicts.
- **Kurth et al.:** which contracts count as small-tick (for example S&P, Treasury and gold futures) is not in the abstract. How the result maps to ETFs is not stated.
- **Hamill et al.:** co-author list (the Man page names only Hamill).

## Correction to an earlier note

- The 2026-11-21 note (entry 6) says slow trend is "broadly comparable to before 2008, per a 2025 CTA-replication paper" (arXiv 2507.15876). I opened that paper's HTML. The sentence is in its **literature review**, citing Lempérière et al. (2014), Baz et al. (2015) and Baltas and Kosowski (2020). It is not the paper's own test. Its own long-term trend sleeve had Sharpe **1.25 in 2010-2015 and 0.40 in 2016-2020**. Baltas and Kosowski's own abstract (5.3) blames poor post-2008 performance on higher correlations.
