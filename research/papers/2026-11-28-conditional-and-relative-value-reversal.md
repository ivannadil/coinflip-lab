# Literature map: conditional and relative-value forms of reversal

_Compiled 2026-11-28 by a research agent for the lab. This file builds on `2026-11-21-intraday-liquidity-trend-and-niches.md`, whose entries 4 and 5 already cover overnight/intraday reversal and Nagel (2012). It does not repeat them. Index-level serial dependence, Bollinger/RSI-type rules and win-rate evidence belong to another scout and are left out here. I did not open anything in `research/reports/`._

**How to read this file.** "Opened" means I loaded a page that confirms authors, year and title: the journal page, an IDEAS/EconPapers/NBER/SSRN record, or an institutional page. **I could not render any PDF in this session.** Every PDF I fetched came back as compressed binary, and no local PDF tool was available. So for almost every paper below I read the **abstract or index record only, not the full text**. Sample periods, t-statistics and table numbers that appear only in full texts are therefore mostly missing or marked UNVERIFIED. A number marked "(snippet)" came from a search-engine excerpt of a page I could not open, so treat it as UNVERIFIED. Re-open a source before you rely on it, and add newer evidence below with a date.

## What this means for testing on daily ETF bars (facts about evidence and data, not recommendations)

1. **Volume-conditioned reversal was measured mostly on pre-2000 data, and at two different horizons with opposite signs.** At the daily horizon, Campbell, Grossman and Wang (1993) find that index returns reverse more after high-volume days. At the weekly horizon, Connolly and Stivers (2003) find that index returns *continue* after weeks with unexpectedly high turnover and *reverse* after weeks with low turnover. For stocks, Medhat and Schmeling (2022) find that high-turnover stocks show one-month *momentum*. "High volume means it comes back" is therefore not a settled finding. The sign depends on the horizon and the level (index or stock).
2. **The lab's 21 ETFs give ETF volume, not the volume of the underlying market.** The canonical tests use exchange-wide or stock-level volume, detrended. ETF volume grows with assets under management and with how much the fund is used for hedging, so it is a different variable. I found no published test of the CGW or Llorente et al. relation on sector or bond ETF volume.
3. **Across industries and countries, the one-month evidence points to continuation, not reversal.** Moskowitz and Grinblatt (1999) and Grobys and Kolari (2020) find that US industries continue at one month. Da, Liu and Schaumburg (2014) find that the across-industry part of the stock reversal is momentum. Zaremba, Long and Karathanasopoulos (2019) find one-month momentum in country equity indices over two centuries. Reversal shows up *within* industries (Hameed and Mian 2015) and in single stocks. Neither is testable here yet.
4. **Weekly industry evidence is split by market.** US weekly industry portfolios show continuation from their own serial correlation (Du 2009, abstract). Taiwan weekly industry data show reversal (Liu and Fu 2011, abstract). I found no peer-reviewed paper testing weekly or daily reversal across the nine sector SPDRs. The only direct sector-ETF item is a paywalled practitioner backtest (Concretum, 2026), which I could not read and do not count as evidence.
5. **The ETF-specific mechanisms mostly need data the lab does not have.** Brown, Davies and Ringgenberg (2021) need daily shares outstanding (creations and redemptions). Petajisto (2017), the bond-ETF premium/discount papers and the March 2020 discount studies need daily NAV. With prices alone, the lab can see a large one-day drop in LQD or HYG relative to IEF or SHY. It cannot tell whether the drop is a discount to NAV or a real move in the bonds.
6. **The classic pairs-trading result is long-short and single-stock, and it has decayed.** For US stocks the profit fell from about 0.86% to 0.24% a month across three subperiods (Do and Faff 2010). It was largely unprofitable after 2002 once costs were included (Do and Faff 2012), and opportunities became rarer after 2009 (Rad, Low and Faff 2016). ETF-pair evidence is thin: one 2025 journal paper on 30 ETF pairs (I read only its abstract, which does not mention costs) and one working paper on international ETFs that I could not open. A long-only account can hold only one leg of a pair.
7. **VWAP reversion needs intraday prices and volume.** VWAP is the volume-weighted average of all trades in the session. Daily OHLCV cannot reproduce it; (H+L+C)/3 is a different number. I found no peer-reviewed paper showing that price deviations from VWAP mean-revert. The best-known VWAP trading paper (Zarattini and Aziz 2023) is a trend rule (long above VWAP), not a reversion rule. Parked: not testable here yet.
8. **Across this literature, stress strengthens reversal-type effects.** That means market declines, high volatility and constrained liquidity providers (Hameed and Mian 2015; Do and Faff 2010; Rad et al. 2016; Nagel 2012 in the earlier file). March 2020 bond-ETF discounts closed within days of Fed announcements. That is one episode, not a sample.

---

## Per-topic entries

### 1. Volume-conditioned reversal

- **Canonical papers:**
  - Campbell, Grossman, Wang (1993), "Trading Volume and Serial Correlation in Stock Returns", QJE 108(4):905–939. Peer-reviewed. [IDEAS (NBER w4193)](https://ideas.repec.org/p/nbr/nberwo/4193.html), [NBER w4193](https://www.nber.org/papers/w4193), [EconPapers (Harvard DASH record)](https://econpapers.repec.org/RePEc:hrv:faseco:3128710). Abstract only. The open Harvard PDF returned HTTP 429 (too many requests).
  - Llorente, Michaely, Saar, Wang (2002), "Dynamic Volume-Return Relation of Individual Stocks", RFS 15(4):1005–1047, doi 10.1093/rfs/15.4.1005. Peer-reviewed. [NBER w8312](https://www.nber.org/papers/w8312). Abstract only. The NYU PDF would not render.
- **Related papers opened (abstract only):**
  - Conrad, Hameed, Niden (1994), "Volume and Autocovariances in Short-Horizon Individual Security Returns", JF 49(4):1305–1329, [IDEAS](https://ideas.repec.org/a/bla/jfinan/v49y1994i4p1305-29.html).
  - Connolly, Stivers (2003), "Momentum and Reversals in Equity-Index Returns During Periods of Abnormal Turnover and Return Dispersion", JF 58(4):1521–1556, [IDEAS](https://ideas.repec.org/a/bla/jfinan/v58y2003i4p1521-1556.html).
  - Avramov, Chordia, Goyal (2006), "Liquidity and Autocorrelations in Individual Stock Returns", JF 61(5):2365–2394, [IDEAS](https://ideas.repec.org/a/bla/jfinan/v61y2006i5p2365-2394.html).
  - Gervais, Kaniel, Mingelgrin (2001), "The High-Volume Return Premium", JF 56(3):877–919, [author page](https://sites.duke.edu/sgervais/?p=64).
- **Mechanism:**
  - CGW: risk-averse market makers absorb selling (or buying) by liquidity traders and are paid through a temporary change in expected returns. A price fall on high volume is more likely to be such a liquidity shock, so it is more likely to reverse.
  - Llorente et al.: volume from hedging or risk-sharing trades produces reversal. Volume from speculative, informed trades produces continuation. The sign of the volume effect should therefore vary with how much informed trading a stock has.
- **Original sample and magnitude:**
  - CGW: the abstract says the first-order daily autocorrelation "tends to decline with volume" for stock indices and large individual stocks. **Level: index and large stocks, daily.** The exact sample, the volume detrending method and the coefficient sizes and t-statistics are UNVERIFIED, because the full text could not be opened.
  - Llorente et al.: NYSE and AMEX stocks, daily. The relation between volume and autocorrelation varies across stocks with proxies for informed trading, as the model predicts. **Level: single stocks.** Sample dates and magnitudes UNVERIFIED.
  - Conrad, Hameed, Niden: weekly single-stock returns. Heavily traded stocks reverse; lightly traded stocks show positive autocovariance. This agrees with CGW in sign.
  - Avramov, Chordia, Goyal: the largest reversals are in high-turnover, illiquid stocks, but the contrarian profits are smaller than likely transaction costs.
- **Conflicting evidence:**
  - Connolly and Stivers (2003): **weekly** index, index-futures and stock returns show *momentum* when the second week's turnover is unexpectedly high and *reversal* when it is unexpectedly low. Autocorrelation also rises with unexpected cross-sectional dispersion, and big turnover or dispersion shocks cluster in macro-announcement weeks. At the weekly index level this is the opposite sign to "high volume, then reversal".
  - Gervais, Kaniel, Mingelgrin (2001): stocks with unusually high volume over a day or a week tend to *rise* over the following month. This is a visibility story, not reversal.
  - Medhat and Schmeling (2022), "Short-term Momentum", RFS 35(3):1480–1526, [IDEAS](https://ideas.repec.org/a/oup/rfinst/v35y2022i3p1480-1526..html). Abstract only. Sorting US and international stocks on the prior month's return and turnover gives *reversal* among low-turnover stocks and *momentum* among high-turnover stocks. The momentum survives costs and is strongest in the largest, most liquid stocks.
- **Post-publication evidence:**
  - Wang, Qian, Wang (2018), "Dynamic trading volume and stock return relation: Does it hold out of sample?", IRFA 58:195–210, [EconPapers](https://econpapers.repec.org/RePEc:eee:finana:v:58:y:2018:i:c:p:195-210). Abstract only. Out of sample, higher US returns follow heavier trading, mainly before 2000. The economic gain is small (about 0.73% a year for a risk-averse investor), and the predictive power is mostly absent in other major markets. This tests volume and returns generally, not CGW's interaction term specifically.
  - Kang (2023), "ETFs and information asymmetry of underlying securities: evidence on the volume-conditioned return autocorrelation", Applied Economics 55(46):5434–5450, [IDEAS](https://ideas.repec.org/a/taf/applec/v55y2023i46p5434-5450.html). Abstract only. Stocks with more ETF ownership, and higher turnover in the ETFs that hold them, show *weaker* volume-conditioned reversals. This is a stock-level test. It suggests the CGW-type reversal in stocks has weakened as ETF ownership has grown (my reading of the abstract).
  - I searched the IDEAS cited-by lists for CGW and Llorente et al. and found **no published test of the volume-conditioned autocorrelation on US sector, bond or country ETFs** (UNVERIFIED as a negative; the lists were truncated and titles only).
- **Verdict: CONTESTED.** In single stocks the daily reversal-after-volume result is old and now reported weaker. At the weekly index level the published sign is the opposite (Connolly and Stivers), and high turnover predicts momentum in stocks at one month (Medhat and Schmeling).
- **State variables:** whether volume is unexpectedly high or low relative to its trend; the horizon (daily or weekly); how much informed trading there is (Llorente et al.); illiquidity (Avramov et al.); cross-sectional return dispersion and macro-announcement weeks (Connolly and Stivers); ETF ownership of the underlying stocks (Kang).
- **Data and frictions:**
  - Daily volume and returns are enough for the index version. The canonical tests use market-wide or stock volume, detrended because volume trends up over decades.
  - The lab has ETF volume, which also trends with fund growth and changes in how the fund is used. That makes it a different variable. Testable here only as a proxy.
  - The single-stock versions (Llorente et al., Conrad et al., Medhat and Schmeling) are not testable here yet.

### 2. Cross-sectional reversal among industries, sectors, countries and ETFs, by horizon

- **Canonical papers:**
  - Moskowitz, Grinblatt (1999), "Do Industries Explain Momentum?", JF 54(4):1249–1290. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:54:y:1999:i:4:p:1249-1290), [AQR page](https://www.aqr.com/insights/research/journal-article/do-industries-explain-momentum). Abstract only.
  - Da, Liu, Schaumburg (2014), "A Closer Look at the Short-Term Return Reversal", Management Science 60(3):658–674, doi 10.1287/mnsc.2013.1766. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v60y2014i3p658-674.html); earlier version [NY Fed SR 513 (2011)](https://www.newyorkfed.org/research/staff_reports/sr513.html). Abstracts only.
  - Hameed, Mian (2015), "Industries and Stock Return Reversals", JFQA 50(1–2):89–117. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v50y2015i1-2p89-117_00.html), [Cambridge](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/industries-and-stock-return-reversals/92B5101FBEA7B40717D46DB60913BF41). Abstract only; the NUS PDF returned 404 and the CORE PDF returned 403.
- **Mechanism:** Reversal is pay for supplying liquidity against non-informational order flow. Industry-wide moves tend to carry common news and continue. Moves of a stock relative to its industry peers carry more noise and reverse.
- **Original sample and magnitude, by horizon:**
  - **One month, across industries: continuation.**
    - The Moskowitz and Grinblatt abstract establishes strong industry momentum at intermediate (6–12 month) horizons and says that stock momentum built on very short formation periods is weak.
    - The specific claim that industry momentum is *strongest at the one-month horizon*, with a sign opposite to one-month stock reversal, came to me only through search snippets quoting the paper and later papers. It is UNVERIFIED on the full text.
    - Grobys and Kolari (2020), "On Industry Momentum Strategies", J. Financial Research 43(1):95–119, [IDEAS](https://ideas.repec.org/a/bla/jfnres/v43y2020i1p95-119.html). Abstract only. Industries that did well in the prior month earn significantly higher returns over the holding period. One-month and six-month industry momentum are only weakly correlated. Sample period UNVERIFIED.
  - **One month, decomposition.**
    - Da, Liu, Schaumburg (SR 513 abstract): 1982–2009. The standard reversal profit splits into across-industry momentum, within-industry expected returns, within-industry cash-flow news and a residual. Only the residual (the non-fundamental price move) is significantly positive.
    - A strategy on the residual earns about 3 times the risk-adjusted return of standard reversal (SR 513) or about 4 times (Management Science abstract). The two versions report different multiples.
    - Liquidity shocks drive the long (loser) side; sentiment and short-sale limits drive the short side.
  - **One month, within industries: reversal.** Hameed and Mian (abstract): intra-industry monthly reversals are larger than conventional reversal, persist over time, and appear in large and liquid stocks. They are stronger after market declines and in volatile periods. Sample and t-statistics UNVERIFIED.
  - **One week, across industries: mixed.**
    - Du (2009), "Momentum and reversals in industry portfolio returns", Int. Research J. of Finance and Economics 33:50–63, [NAU record](https://experts.nau.edu/en/publications/momentum-and-reversals-in-industry-portfolio-returns/). Abstract only; low-tier journal. US weekly industry portfolios show weekly momentum, mostly from own serial correlation. Six-month momentum comes mostly from cross-serial correlation.
    - Liu and Fu (2011), "Sources of Industry Momentum Effect: Weekly Data Evidence", J. Economics and Management 7(1):23–42, [IDEAS](https://ideas.repec.org/a/jec/journl/v7y2011i1p23-42.html). Abstract only. In Taiwan, weekly industry data show a significant industry *reversal* effect, mainly from negative own-autocorrelation.
    - Lewellen (2002, RFS 15(2)): industry, size and book-to-market portfolios show negative autocorrelation and cross-serial correlation at intermediate horizons. I saw this only in a search summary of the abstract and did not open the record, so it is UNVERIFIED.
  - **One day, across sectors:** I found no peer-reviewed paper on daily cross-sectional reversal among US sector portfolios or sector ETFs (UNVERIFIED as a negative).
  - **Countries, one month: continuation.**
    - Zaremba, Long, Karathanasopoulos (2019), "Short-term momentum (almost) everywhere", J. Int. Financial Markets, Institutions and Money 63, [IDEAS](https://ideas.repec.org/a/eee/intfin/v63y2019ics1042443119300976.html). Abstract only. In equity indices, bonds, bills, commodities and currencies over two centuries, the most recent month's return *positively* predicts the next month's.
    - A [CXO Advisory summary](https://cxoadvisory.com/momentum-investing/asset-class-short-term-momentum-over-the-long-run) (secondary) adds:
      - The sample: 45 equity indices, with the equity tests starting in 1934.
      - Every class except government bonds shows the effect.
      - Returns are gross, with possible survivorship bias.
      - The effect is strongest with high idiosyncratic volatility and high return dispersion.
    - Zaremba, Umutlu, Karathanasopoulos (2019), "Alpha momentum and alpha reversal in country and industry equity indexes", J. Empirical Finance 53:144–161, [EconPapers](https://econpapers.repec.org/RePEc:eee:empfin:v:53:y:2019:i:c:p:144-161). Abstract only. 51 markets, 1973–2018. Short-term *alphas* predict higher returns and long-term alphas lower returns. The abstract says this holds after trading costs.
  - **Countries, multi-year: reversal.** Richards (1997), via a [Quantpedia page](https://quantpedia.com/Screener/Details/16) (secondary): 16 national indices, 1969–1995, about 6.4% a year at a 3-year horizon, gross of costs. Quantpedia rates its own out-of-sample test as weak. The original paper is UNVERIFIED (I did not open it).
- **Post-publication evidence:**
  - Grobys and Kolari (2020) and Zaremba et al. (2019) both report continuation after one month across industries and countries.
  - The earlier file's entry 5 (Blitz et al. 2023; Dai et al. 2023) reports that stock reversal revives once industry momentum is hedged out. That is consistent with Da, Liu, Schaumburg: the industry part pulls the other way.
  - A 2026 Economics Letters paper, "Short-term reversal persists globally—if properly measured" (64 countries, industry-adjusted 0.53% a month, Sharpe 0.74): the page returned 403, so it is UNVERIFIED. It is about stocks, not indices.
  - **Direct sector-ETF tests:** I found none peer-reviewed. Concretum Research, "A Mean-Reversion Model for US Sectors" ([preview](https://concretumgroup.com/a-mean-reversion-model-for-us-sectors/), 2026, practitioner, paywalled, not peer-reviewed): eleven SPDR sector ETFs, June 2018 to July 2026. The method is hidden, and the headline numbers are the authors' own backtest. Not counted as evidence.
- **Verdict:**
  - Across industries, sectors and countries at one month: **reversal is not supported (DEAD as a reversal claim). The published sign is continuation.**
  - Within-industry (stock-level) reversal: **ALIVE** (Hameed and Mian; Da, Liu, Schaumburg; supported by the 2023 papers in the earlier file).
  - Weekly across industries: **CONTESTED**. Sign varies by market, and the evidence is thin and low-tier.
- **State variables:** market declines and high volatility (stronger within-industry reversal); return dispersion and idiosyncratic volatility (stronger short-term country and asset momentum); whether the move came with news (non-news moves reverse more).
- **Data and frictions:**
  - Monthly or weekly cross-sectional tests on the 9 sector SPDRs or EFA/EEM are possible with daily closes.
  - Nine or eleven assets is a very small cross-section compared with 48–49 industries or 45–51 countries in the papers, so statistical power is low.
  - Within-industry reversal needs single stocks: not testable here yet.

### 3. ETF-specific mechanisms

- **Canonical papers:**
  - Brown, Davies, Ringgenberg (2021), "ETF Arbitrage, Non-Fundamental Demand, and Return Predictability", Review of Finance 25(4):937–972, doi 10.1093/rof/rfaa027. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/revfin/v25y2021i4p937-972..html), [Arizona record](https://experts.arizona.edu/en/publications/etf-arbitrage-non-fundamental-demand-and-return-predictability/). Abstract only.
  - Petajisto (2017), "Inefficiencies in the Pricing of Exchange-Traded Funds", FAJ 73(1):24–54, doi 10.2469/faj.v73.n1.7. Peer-reviewed practitioner journal. [CFA page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2017/inefficiencies-in-the-pricing-of-exchange-traded-funds). Abstract only.
- **Mechanism:**
  - BDR: when non-fundamental demand pushes an ETF away from its holdings, authorized participants create or redeem shares. The change in shares outstanding therefore reveals the demand shock, and prices later revert.
  - Petajisto: arbitrage is limited, so ETF prices drift from NAV, especially when the holdings are illiquid or trade in other time zones. The deviations revert.
- **Original sample and magnitude:**
  - BDR:
    - Shorting high-flow ETFs and buying low-flow ETFs earns 1.1–2.0% a month in excess returns.
    - The sample is 2,196 US ETFs, January 2007 to December 2016, per the 2018 AEA conference draft (snippet). I could not render the PDF, so the sample is UNVERIFIED.
    - The signal is the daily change in shares outstanding, with monthly sorts (snippet).
  - Petajisto:
    - Deviations from NAV are typically within about 200 bps. After a peer-group adjustment for stale prices the average band is about 100 bps, and larger for international and illiquid funds.
    - Strategies earn "substantial" abnormal returns before costs. About 7% a year, per the earlier file and secondary summaries. Costs are not netted. Sample period UNVERIFIED.
  - Bond-ETF premiums (Fulkerson, Jordan, Riley, "Predictability in Bond ETF Returns"): premiums persist up to about 30 days; long-discount and short-premium earns about 0.96% a month; data from CRSP 2007–2011. **UNVERIFIED.** The Alpha Architect summary returned 403, and I could not confirm the venue or year.
- **Stress episode, March 2020 (bond ETFs):**
  - Bohák and Janosik, [MSCI blog, Apr 8 2020](https://www.msci.com/research-and-insights/blog-post/bond-etfs-and-underlying-price-uncertainty) (practitioner). On March 19, LQD traded at a 5.08% discount, AGG at 4.4% and BND at 6.2%; HYG was at a 0.85% *premium*. They attribute this mostly to price uncertainty in the underlying bonds, not low volume.
  - Aramonte and Avalos, [BIS Bulletin 6, Apr 14 2020](https://www.bis.org/publ/bisbull06.pdf). Corporate bond ETFs traded at steep discounts amid volatility, reduced dealer risk-taking and reactions to policy. The key-takeaways page has no numbers.
  - Haddad, Moreira, Muir (2020), [NBER w27168](https://www.nber.org/papers/w27168) (later in RFS 2021, not checked). Liquid bond ETFs traded at large discounts to NAV, the largest in Treasury, muni and IG ETFs and smaller in HY. The disruptions "disappeared nearly as fast as they appeared" after the Fed's March 23 and April 9 announcements.
  - Kirilenko, Kraus, Linton, Xiao (2025), [FCA Occasional Paper 68](https://www.fca.org.uk/publications/occasional-papers-fca-research/occasional-paper-68-etf-mispricing). 128 ETFs, 2018–2022, regulatory trade data. AP inventory and investor demand explain deviations from NAV, including the severe March 2020 mispricing. Summary page only.
  - Shim and Todorov (2021), [BIS WP 975](https://www.bis.org/publ/work975.htm). Corporate bond ETFs whose creation baskets cover only a fraction of holdings show persistent premiums and discounts, linked to NAV adjusting slowly to ETF prices. Abstract only.
  - Rappoport and Tuzun (2020), [FEDS 2020-097](https://www.federalreserve.gov/econres/feds/arbitrage-and-liquidity-evidence-from-panel-of-exchange-traded-funds.htm). Liquidity matters for ETF arbitrage, and it is weaker in less liquid bond ETFs. The half-lives of 0.44 days overall, 1.36 days for bond ETFs and 0.37 for equity ETFs are from a snippet: UNVERIFIED.
- **Post-publication evidence:** I found no independent out-of-sample replication of BDR or of Petajisto's trading strategy (UNVERIFIED as a negative). The 2020–2025 work above studies the causes of mispricing, not its tradability.
- **Verdict:** The mispricing itself is **ALIVE**, larger in bond and international funds, and it surged in March 2020. Whether it is tradable net of costs is **CONTESTED**: no cost-netted, independent replication was found.
- **State variables:** illiquid holdings (corporate bonds, foreign markets closed during US hours); dealer balance-sheet constraints; volatility; policy announcements (the Fed, March 2020); creation baskets that hold only part of the fund.
- **Data the lab does not have (stated plainly):**
  - **BDR needs daily shares outstanding** (creations and redemptions).
  - **Petajisto, Fulkerson et al., and every premium/discount test need daily NAV**, and the international versions also need fair-value-adjusted NAV.
  - **March 2020 discount studies need NAV or intraday bond prices.**
  - With closing prices only, the lab can measure LQD/HYG/EEM/EFA moves *relative to peers* (Petajisto's peer-group idea uses prices of similar ETFs). It cannot separate a discount from a true change in value. Without NAV and flow data these mechanisms are not testable here yet.

### 4. Pairs and relative-value trading, and its decline

- **Canonical papers:**
  - Gatev, Goetzmann, Rouwenhorst (2006), "Pairs Trading: Performance of a Relative-Value Arbitrage Rule", RFS 19(3):797–827. Peer-reviewed. [NBER w7032](https://nber.org/papers/w7032). Abstract only.
  - Do, Faff (2010), "Does Simple Pairs Trading Still Work?", FAJ 66(4):83–95, [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v66y2010i4p83-95.html). Abstract only.
  - Do, Faff (2012), "Are Pairs Trading Profits Robust to Trading Costs?", J. Financial Research 35(2):261–287, [Strathprints](https://strathprints.strath.ac.uk/41722/). Abstract only.
  - Avellaneda, Lee (2010), "Statistical arbitrage in the US equities market", Quantitative Finance 10(7):761–782, [IDEAS](https://ideas.repec.org/a/taf/quantf/v10y2010i7p761-782.html). Abstract only.
- **Mechanism:** Close substitutes temporarily diverge, through liquidity shocks or noise traders, and then converge. The trade is a risky arbitrage: the spread can widen further, or the two may never converge.
- **Original sample and magnitude:**
  - GGR: matches pairs by minimum distance between normalized prices, with 6-month trading periods. The working paper covers 1962–1997 and the published version 1962–2002 (snippet). Up to about 12% a year in excess returns on self-financing portfolios of top pairs, above conservative cost estimates for most of the period. Bootstrap tests say this is distinct from plain reversal. **Single stocks, long-short.**
  - Avellaneda and Lee: stock residuals against PCA factors or against **sector ETFs**, traded contrarian, market-neutral.
    - PCA strategies: Sharpe 1.44 net of costs over 1997–2007, falling to about 0.9 over 2003–2007.
    - ETF-residual strategies: Sharpe 1.1 over 1997–2007, with a similar decline after 2002.
    - Adding volume ("trading time") lifts the ETF version to Sharpe 1.51 over 2003–2007.
    - The cost assumptions are not in the abstract.
- **Post-publication evidence (the decline):**
  - Do and Faff (2010): July 1962 to June 2009, top-20 pairs. Mean excess return 0.86% a month over 1962–88, 0.37% over 1989–2002 and 0.24% over 2003–09. Worsening arbitrage risks explain up to 70% of the drop. The strategy did well in prolonged turbulence (2000–02, 2007–09).
  - Do and Faff (2012): 1963–2009, after commissions, market impact and short fees. About 30 bps a month for well-matched pairs within refined industries, 24 bps in the largest 30% of stocks. Both pairs trading and industry-relative reversal are "largely unprofitable" after 2002.
  - Rad, Low, Faff (2016), Quantitative Finance 16(10):1541–1558, [EconPapers](https://econpapers.repec.org/RePEc:taf:quantf:v:16:y:2016:i:10:p:1541-1558).
    - 1962–2014, time-varying costs. Monthly excess returns of 91, 85 and 43 bps before costs (distance, cointegration, copula methods), and 38, 33 and 5 bps after costs.
    - Trades are much rarer after 2009 for the distance and cointegration methods.
    - All methods do better when volatility is high.
  - Jacobs, Weber (2015), J. Financial Markets 23:75–97, [EconPapers](https://econpapers.repec.org/RePEc:eee:finmar:v:23:y:2015:i:c:p:75-97). Across 34 countries, abnormal returns "are a persistent phenomenon". Time variation comes from the type of news behind the divergence, investor attention and limits to arbitrage. **Conflict:** this paper reads the evidence as persistent, while Do and Faff (2012) find it largely unprofitable after 2002 net of costs.
- **ETF-pair evidence:**
  - Chen, Alexiou (2025), "Cointegration-based pairs trading: identifying and exploiting similar exchange-traded funds", J. Asset Management 26(5):464–488, [IDEAS](https://ideas.repec.org/a/pal/assmgt/v26y2025i5d10.1057_s41260-025-00416-0.html). Abstract only. 30 ETF pairs, 2000–2024. Profit depends on whether the cointegration stays stable, and the short windows where cointegration holds limit long-run profit. The abstract does not say how costs were treated.
  - Schizas, Thomakos, Wang, "Pairs Trading on International ETFs" (SSRN 1958546): the SSRN page returned 403, so it is **UNVERIFIED**. Per [Quantpedia](https://quantpedia.com/strategies/pairs-trading-with-country-etfs) (secondary), it covers 22 international ETFs over 1996–2009, about 20.6% a year for the top 5 pairs, with costs not reported. Quantpedia's own out-of-sample test was negative.
  - Schizas, Thomakos (2015), "Market timing and trading strategies using asset rotation", Quantitative Finance 15(2):285–298, [IDEAS](https://ideas.repec.org/a/taf/quantf/v15y2015i2p285-298.html). This tests rotating between two ETFs, which is a timing rule, not pairs convergence. Results depend on the data, and frictions were excluded in the working-paper version, per [CXO](https://cxoadvisory.com/technical-trading/etf-pair-trading-based-on-relative-returnsvolatilities).
- **Funds:** I found no fund dedicated to pairs trading. On single-stock reversal in general: the **Vesper US Large Cap Short-Term Reversal Strategy ETF (UTRN)** launched in September 2018 (weekly reconstitution, 25 S&P 500 stocks). Exchange Traded Concepts announced its liquidation on March 4, 2025, with last trading on or about March 25, 2025 ([PR Newswire](https://www.prnewswire.com/news-releases/exchange-traded-concepts-to-close-and-liquidate-the-vesper-us-large-cap-short-term-reversal-strategy-etf-nyseutrn-302391701.html)). No reason was given, and I did not find its return record (the CXO analysis is paywalled).
- **Verdict:**
  - Classic stock pairs: **WEAKENED.** The profit decayed steadily, was small or zero after costs after 2002, and opportunities have been rarer since 2009. Profits survive mainly in turbulent periods.
  - ETF pairs: **CONTESTED.** The evidence is thin and mostly gross of costs, and stable cointegration is short-lived.
- **State variables:** market turbulence and high volatility (helps); arbitrage risk, especially fundamental divergence (hurts); type of news behind the divergence (Jacobs and Weber); how stable the cointegration is.
- **Data and frictions:** Daily closes are enough to form pairs. The canonical trade is long-short, so a long-only account can hold only the "cheap" leg, which is not the strategy the papers tested. Among the lab's 21 ETFs the natural close substitutes are few, which limits the number of pairs.

### 5. Reversion to VWAP and other intraday mean reversion (parked)

- **What VWAP is in the literature:**
  - VWAP is mainly an **execution benchmark**. Berkowitz, Logue, Noser (1988, JF 43(1)) used day-VWAP to measure NYSE execution costs (about 23 bps total). Madhavan (2002, "VWAP Strategies", Institutional Investor trading guide) covers how to execute against it.
  - Both items are UNVERIFIED: I saw them only through search snippets, and the Madhavan PDF would not render.
  - The intraday periodicity literature in the earlier file (entry 4) attributes repeating half-hour patterns partly to VWAP-scheduled institutional orders. That is a flow story about *when* trades happen, not evidence that price reverts to VWAP.
- **VWAP trading evidence:**
  - Zarattini, Aziz (2023), "Volume Weighted Average Price (VWAP): The Holy Grail for Day Trading Systems", SSRN 4631351, working paper, not peer-reviewed. [Authors' firm page](https://concretumgroup.com/volume-weighted-average-price-vwap-the-holy-grail-for-day-trading-systems/).
    - The rule is **trend-following**: long above VWAP, short below. Tested on QQQ and TQQQ, January 2018 to September 2023.
    - The authors report Sharpe 2.1 net of commissions; slippage is not detailed.
    - A [QuantConnect forum thread](https://www.quantconnect.com/forum/discussion/16706/bear-bull-traders-039-paper-on-quot-the-holy-grail-quot-not-so-fast/) disputes it. I did not open the thread.
    - The paper itself is evidence *against* a simple "reverts to VWAP" story in QQQ over that window.
  - I found **no peer-reviewed paper** showing that price deviations from VWAP mean-revert (UNVERIFIED as a negative). The search turned up only a TradingView blog post and a 2025 HEC Montréal master's thesis, neither opened nor counted.
- **Other intraday reversal in ETFs:** Vlasiuk, Smirnov (2025), "Push-response anomalies in high-frequency S&P 500 price series", [arXiv 2511.06177](https://arxiv.org/abs/2511.06177). Preprint, abstract only. SPY NBBO event-time data, about 1,500 days. Short-lag responses are near zero. At longer lags, large pushes predict nonzero responses, and large *negative* pushes are followed by stronger positive responses. That is asymmetric reversal at tick scale.
- **Verdict:** VWAP reversion: **no supporting peer-reviewed evidence found.** The one prominent VWAP rule is momentum. Intraday reversal at tick scale in SPY: **CONTESTED**, a single preprint.
- **Data needed:** minute or tick bars with volume, to compute VWAP and to trade inside the session. The lab trades only in the opening and closing auctions on daily bars, so **this is not testable here yet.** Daily OHLCV cannot recover VWAP.

---

## Sources I could not verify or read in full

- Every PDF in this session (CGW at Harvard DASH, Llorente et al. at NYU, Hameed–Mian, the BDR AEA draft, Madhavan, Da–Shive, Arnott et al.). None could be rendered, so all magnitudes from full texts are missing.
- Specific items:
  - Fulkerson–Jordan–Riley bond-ETF premiums (venue and year).
  - Schizas–Thomakos–Wang on international ETF pairs.
  - The Rappoport–Tuzun half-lives.
  - The Lewellen 2002 abstract (seen in a search summary, not opened).
  - Moskowitz–Grinblatt's specific one-month result.
  - The 2026 Economics Letters global-reversal paper.
  - The Zaremba 2019 review (403).
  - Berkowitz–Logue–Noser and Madhavan on VWAP.
- Downloaded but unrendered PDFs are in `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`, for re-reading with a PDF tool:
  - `webfetch-1795924447701-xwwmau.pdf` (Llorente et al.)
  - `webfetch-1795924449175-ycvyy7.pdf` (Da–Liu–Schaumburg SR 513)
  - `webfetch-1795924543478-aquwt4.pdf` (BDR AEA draft)
  - `webfetch-1795924744618-ftxyrm.pdf` (Madhavan)
  - `webfetch-1795924746451-zpeci8.pdf` (Arnott et al. draft)
  - `webfetch-1795924668392-nkzkao.pdf` (Da–Shive)
