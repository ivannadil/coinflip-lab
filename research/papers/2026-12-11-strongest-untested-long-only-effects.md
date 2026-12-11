# Literature map: the strongest untested effects for a long-only, unlevered trader of the lab's funds (seasonality across sectors and countries, Treasury-curve momentum and bond-to-stock signals, year-end and holiday effects outside stocks, Treasury and credit calendars other than month-end, and other recent out-of-sample candidates)

_Compiled 2026-12-11 by the literature scout. I did not open anything in `research/memory/` or `research/reports/` and looked at no backtest result. I read `STRATEGY_REGISTRY.md` and the verdict sections of the earlier notes. In `data/reference/` I opened only `quality_report.json` (fund start dates), `DATA_SOURCES.md` (what data exist), `fomc_dates.README.md` and four rows of `fomc_dates.csv` (to check two dates)._

## Graveyard check first

- **Survivors (SHADOW):** H004 (month-end rebalancing flow, SPY against IEF) and H007 (TLT in the last three sessions of the month).
- **Rejected ideas that touch this note:**
  - H003: turn of the month in SPY.
  - H011: SPY on the session before a market holiday.
  - H013, H025, H028: SPY around CPI and payroll releases.
  - H005, H006, H023: FOMC days and cycle in SPY.
  - H027: TLT in the session before an FOMC announcement.
  - H024: TLT for 15 sessions after an FOMC day on which TLT rose.
  - H022: five asset-class funds above their ten-month average.
  - H026: the three sector funds closest to their 52-week highs.
  - H009: the three strongest sector funds from D−10 to D−5 before month-end.
  - H035: SPY/IEF split by a vote of a credit signal and the T-bill rate.
  - H036: sector funds by a combination forecast from all nine sectors' last-month returns.
  - D03 and D08: single stocks bought before the ex-dividend date.
- H016 (stocks November to April) is **INSUFFICIENT_DATA**, not rejected.
- **None of the candidates below is in the registry.** Where a candidate shares a rule, a session or a signal with a registry idea, the verdict table says which. Candidates that are a rejected idea with a filter, a new parameter or a new universe are listed under "Rescues excluded" and were not researched further.

**Earlier notes this builds on (not repeated here).**
- `2026-11-29-what-lasts-in-single-stocks.md`, Part 3: same-calendar-month seasonality in **single stocks** (CONTESTED). This note covers the **index level**: sectors, countries, commodities, bonds.
- `2026-12-11-trend-following-century-and-long-only.md`, entry 4.4: Durham (Treasury curve) and Pitkäjärvi et al. (bond trend predicting stocks), abstracts only. This note follows both forward.
- `2026-12-04-treasury-auction-cycle.md`: the multi-day auction cycle is WEAKENED after 2010.
- `2026-11-29-macro-release-drift.md`, E7: pre-refunding Treasury gains, one line. This note adds the 2025 version and the overlap with FOMC and month-end sessions.
- `2026-11-29-scheduled-flows.md`, F3: market-wide dividend-payment price pressure, ALIVE. This note adds the published AER figures.
- `2026-11-29-behavioural-calendars.md`, F5: seasonal Treasury returns, ALIVE in sample.
- `2026-11-29-payment-and-tax-calendars.md`, section E: coupon reinvestment, no study found.
- `2026-11-29-combination-forecasts-and-votes.md`: the Goyal-Welch-Zafirov (GWZ) table. Rows used here were re-opened.

## How to read this file

- **Opened** means I loaded a page that confirms authors, year and title: a journal page, IDEAS or EconPapers, an author, school or firm page. **No PDF rendered in this run.** WebFetch returned binary for the NBER, AQR, EFMA and NY Fed PDFs, and the local reader needs `pdftoppm`, which is not installed. So **every peer-reviewed paper below was read as an abstract only**, plus opened secondary summaries marked **(secondary)**.
- **(search summary)** means content from a search-engine summary of a page I did not open. It is **UNVERIFIED**.
- **PRACTITIONER** marks a firm, blog or data-vendor page. These are not peer-reviewed.
- **The shared web-search budget ran out partway through this run.** After that I opened only pages whose addresses I already had. The forward ("cited by") search is therefore incomplete. See "Could not verify".
- **Lab fund start dates** (from `quality_report.json`):
  - SPY 1993-01-29; DIA 1998-01-20; QQQ 1999-03-10; IWM 2000-05-26.
  - EFA 2001-08-27; EEM 2003-04-14; GLD 2004-11-18; HYG 2007-04-11.
  - IEF, LQD, SHY and TLT 2002-07-30; the nine sector SPDRs 1998-12-22.
  - VIX and ^IRX 1990-01-02.
  - The only FRED file held is T10Y3M.
- **Words used:**
  - **Same-calendar-month seasonality ("same-month"):** rank assets by their average return in the same calendar month of past years (for example, all past Januaries) and hold the top ones in that month.
  - **Other-month return:** the average return in the other eleven months of past years.
  - **Seasonal reversal:** assets with high same-month returns earn low returns in the other months.
  - **Duration-neutral:** a mix of maturities whose average duration equals the index's, so a ranking bet is not a bet on the level of rates.
  - **TRA:** Treasury's quarterly refunding announcement of planned issuance. In the verified 2023 case it came at 8:30 a.m. ET.
  - **IR (information ratio):** excess return over the benchmark divided by tracking error, per year.
  - **Expected t at published size:** my arithmetic only. It is the per-period Sharpe ratio or IR times the square root of the number of periods in the lab's sample. It is **not a result**. It answers one question: if the published effect held exactly, how large a t-statistic would the lab's sample give?

---

## What this means for testing (facts about the evidence and data, not recommendations)

1. **No candidate I found has a published test after its own publication.** The best have long in-sample histories, tests in other countries, or a later test by other authors of a related design.
2. **Ranking by strength of evidence.** The table at the end has the facts behind each rank.
   1. **Market-wide dividend-payment price pressure** (Hartzmark-Solomon, *AER* 2025). It covers 1926-2020 and 58 countries. In a search summary, its estimates survive turn-of-month, day-of-week and Fed-day controls. No test after 2020 was found.
   2. **Pre-refunding Treasury gains** (Wang-Zhao, unpublished, version 2 July 2025). The authors say they are "intensifying" and date them from the 1990s. There are four events a year. In both verified quarters the event session was also the pre-FOMC session (H027) and fell inside H007's month-end window.
   3. **Same-month seasonality at the index level.** The peer-reviewed literature on single stocks is large. At the level the lab can trade it is weak:
      - 16 country indexes: 0.48% a month, t 2.20.
      - Commodities: seasonality only in early years (to 2023).
      - Country and industry anomalies in general weakened to 2018.
      - A practitioner test on the nine sector SPDRs found no edge.
   4. **Treasury-curve cross-sectional momentum, long-only and duration-neutral** (Durham, *FAJ* 2015): IR 0.46 over 1985-2013. A later peer-reviewed paper finds duration-adjusted cross-sectional **reversal** stronger.
   5. **ETF-flow reversal** (Brown-Davies-Ringgenberg, *RoF* 2021): 1.1-2.0% a month long-short across US ETFs. It is untested on large funds and needs shares-outstanding data.
   6. **Bond trend predicting stocks** (Pitkäjärvi-Suominen-Vaittinen, *JFE* 2020). The results are gross and partly in-sample, and the US gain is "modest". In GWZ 2024 the US version (last month's long-bond return) fails out of sample. The paper's exact equity rule is H022 plus a bond filter.
   7. **Leveraged-ETF "speculation sentiment"** (Davies, *JFQA* 2022). This is one paper. Sentiment predictors as a group fail out of sample in GWZ.
   8. **Year-end in credit funds.** The evidence conflicts, and there is at most one trade a year.
   9. **DEAD:** the variance risk premium as a monthly SPY predictor (GWZ out-of-sample R² −8.88%).
3. **On the lab's samples, statistical power is the binding limit.** At the published sizes, my arithmetic gives these expected t-statistics, all below the t of 3 required for a new idea:
   - About 1.3 to 1.9 for SPY on high dividend-payment days, 1993-2021.
   - About 2.2 for pre-TRA sessions in TLT, August 2002 to 2021. This assumes how the paper annualises its Sharpe ratio; see D1.
   - About 2.0 for Durham's curve momentum over 2003-2021, if IR 0.46 carried over to three funds.
4. **Overlaps with registry sessions that a test would have to separate:**
   - **Pre-TRA and H027/H007.**
     - TRA and the FOMC decision fell on the same Wednesday on 1 Nov 2023 and 30 Jul 2025. The lab's FOMC file lists both as scheduled decision days.
     - So the pre-TRA sessions were 31 Oct 2023 and 29 Jul 2025. Each was also the pre-FOMC session (H027's day) and one of the last three sessions of its month (H007's window).
     - Other quarters with FOMC decisions near the turn of the month (2023-02-01, 2023-05-03, 2024-01-31, 2024-05-01 in the lab's file) may coincide too. Their TRA dates are not verified here.
   - **Dividend-payment days and H003.** The lab can count how many top-quintile payment days fall in H003's turn-of-month window once it has the payment calendar. The paper reportedly controls for the turn of the month (search summary).
   - **Pitkäjärvi's equity rule** holds stocks only when the stock's own 12-month return and the bond's 12-month return are both positive. That is H022's own-trend test with a bond filter added.
5. **Data the lab lacks for the top candidates:**
   - dividend payment dates and amounts for index constituents (rank 1);
   - TRA dates (rank 2; FOMC dates are already in `data/reference/fomc_dates.csv`);
   - sector or industry return histories before December 1998, to form same-month signals early (rank 3);
   - fund durations, or FRED constant-maturity yields beyond T10Y3M (rank 4);
   - daily ETF shares outstanding (ranks 5 and 7).

---

## A. Same-calendar-month seasonality across industries, sectors, countries and commodities

**Mechanism claimed:**
- Factor expected returns vary by calendar month (KLN 2016).
- Or temporary mispricing that reverses in the other months (KLN 2021).
- No forced or paid trader is identified in what I opened.
- A search summary of the KLN working paper says consumer-related industries have low winter returns, so a sort on past returns picks up industry seasonality (UNVERIFIED).

**A1. Heston, S. L. and R. Sadka (2008), "Seasonality in the cross-section of stock returns."**
- *Journal of Financial Economics* 87(2):418-445, doi 10.1016/j.jfineco.2007.02.003. Peer-reviewed.
- Opened the [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v87y2008i2p418-445.html) (no abstract) and the [UMD news page](https://rhsmith.umd.edu/news/seasonality-stock-market-returns) (1 Jan 2008; secondary).
- **Data:** NYSE/AMEX monthly returns, 1963-2002.
- **Results:**
  - Decile-spread strategies "exceed 60 basis points per month".
  - They are significant for "up to 20 years" of annual lags.
  - They hold "across industries, across different sizes of companies, and independent of earnings announcements".
- t-statistics and costs are not on the page.
- **Level:** single stocks. The page implies that industry is not the driver but describes no formal test.

**A2. Heston, S. L. and R. Sadka (2010), "Seasonality in the Cross Section of Stock Returns: The International Evidence."**
- *Journal of Financial and Quantitative Analysis* 45(5):1133-1160. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/cup/jfinqa/v45y2010i05p1133-1160_00.html).
- **Data:** Canada, Japan and 12 European countries.
- **Results:**
  - Stocks that beat their home market in a month "continue to outperform the domestic market in that same calendar month for up to 5 years".
  - Global seasonal strategies "outperform similar nonseasonal strategies by over 1% per month".
  - The result is robust to size, beta and value, with global or local factors.
  - The strategies are not highly correlated across countries. The authors read this as not a premium for global systematic risk.
- **Level:** stocks within countries, not country indexes.

**A3. Keloharju, M., J. T. Linnainmaa and P. Nyberg (2016), "Return Seasonalities" (KLN 2016).**
- *Journal of Finance* 71(4):1557-1590, doi 10.1111/jofi.12398. Peer-reviewed.
- The working paper is NBER w20815 (December 2014), "Common Factors in Return Seasonalities".
- Opened the [EconPapers NBER abstract](https://econpapers.repec.org/RePEc:nbr:nberwo:20815) and the [vLex record](https://law-journals-books.vlex.com/vid/return-seasonalities-855628157), which confirms the journal details.
- **Abstract:**
  - A same-month stock strategy earns about 13% a year.
  - "Similar return seasonalities" appear in anomalies, commodities, international stock market indexes and at the daily frequency.
  - Seasonalities "overwhelm" unconditional differences in expected returns.
  - Correlations between the different seasonality strategies are "modest".
- **Country-index result** (Zaremba's 2019 review, A7, opened; secondary):
  - 16 equity indexes, sorted into tertiles.
  - High-same-month minus low-same-month: **0.48% a month (t 2.20)**.
  - The other-month sort: −0.36% (t −1.66).
  - The review calls it "admittedly weaker than in other asset classes but still visible".
- **Conflicting sample details (UNVERIFIED):**
  - A search summary of the same review says 15 countries, MSCI, 1970-2011.
  - Another search summary puts the commodity and country samples at January 1975 to December 2011.
- **Other figures (UNVERIFIED):**
  - A search summary attributes "1.88% per month (t = 6.43)" to an AQR-hosted version, for an unstated universe.
  - Commodity-strategy numbers were not on any opened page.
- Costs: none stated in what I opened.

**A4. Keloharju, M., J. T. Linnainmaa and P. Nyberg (2021), "Are return seasonalities due to risk or mispricing?" (KLN 2021).**
- *Journal of Financial Economics* 139(1):138-161, doi 10.1016/j.jfineco.2020.07.009. Peer-reviewed.
- Opened the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:jfinec:v:139:y:2021:i:1:p:138-161) and the [CUHK seminar page](https://www.bschool.cuhk.edu.hk/events/seasonal-reversals-in-expected-stock-returns) (23 Nov 2018, working title "Seasonal Reversals in Expected Stock Returns").
- **Results:**
  - Seasonalities are offset by seasonal reversals. Over the calendar year the two "add up to zero", which is "consistent with seasonalities being driven by temporary mispricing".
  - The reversals are economically large and highly significant, and distinct from long-term reversal.
  - A factor built from both same-month and other-month averages has **t = 9.93, robust over 1963-2016** (CUHK abstract; stocks).
- **Working paper (search summary, UNVERIFIED):** seasonal reversals also appear in daily stock returns, country equity indexes, commodity returns and country government bond indexes.
- **For a monthly long-only rotation:** the reversal result means other-month averages carry a negative signal. The pages I opened do not show whether the index-level versions keep their sign out of sample.

**A5. Li, Y., Q. Liu, D. Miao and Y. Tse (2024), "Return seasonality in commodity futures."**
- *International Review of Economics & Finance* 93(PB):448-462, doi 10.1016/j.iref.2024.04.038. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/eee/reveco/v93y2024ipbp448-462.html).
- **Data:** 26 commodities, monthly, 1970-2023.
- **Results:**
  - Only a few commodities show half-monthly or monthly seasonality, and **only in the early years**.
  - KLN's same-month strategy mostly beats the other-month strategy, especially in 1990-1999.
  - Seasonal effects have "weakened in recent years". The authors attribute this to market efficiency.
  - Combinations with momentum and reversal stay significant.
- This is the only after-the-sample test of KLN's commodity result I found.
- A replication of KLN over 1975-2011 at 1.02% a month (t 2.87) appears in a search summary. The source paper was not identified (UNVERIFIED).

**A6. Zaremba, A., M. Umutlu and A. Maydybura (2020), "Where have the profits gone? Market efficiency and the disappearing equity anomalies in country and industry returns."**
- *Journal of Banking & Finance* 121:105966, doi 10.1016/j.jbankfin.2020.105966. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/eee/jbfina/v121y2020ics0378426620302284.html).
- **Data:** 53 anomalies in country and industry indexes, 64 markets, 1973-2018.
- **Results:**
  - Cross-sectional predictability has declined in recent years, mainly through value and reversal.
  - The decline is largest in big developed markets.
  - Changing risk and learning from academic papers do not explain it. The authors attribute it to better market efficiency.
- The page does not say whether same-month seasonality is among the 53 or how it fared. A search summary of the 2020 EFMA version says "including seasonality" (UNVERIFIED).

**A7. Zaremba, A. (2019), "The Cross Section of Country Equity Returns: A Review of Empirical Literature."**
- *Journal of Risk and Financial Management* 12(4):165. Peer-reviewed review. Opened the [MDPI page](https://www.mdpi.com/1911-8074/12/4/165) (first half).
- Gives the KLN country numbers in A3.
- On the later KLN seasonal-reversal paper for countries: "consistent findings", but "the statistical significance was low".
- No out-of-sample, cost or post-publication evidence on country seasonality.

**A8. PRACTITIONER. Beluska, S. (19 Dec 2024), "Front-Running Seasonality in US Stock Sectors," Quantpedia.** [Opened](https://quantpedia.com/front-running-seasonality-in-us-stock-sectors/).
- **Data:** the nine Select Sector SPDRs, month-end closes, 22 Dec 1998 to 5 Sep 2024 (Yahoo).
- **The "true" same-month rule:**
  - Rank by the same month **of the prior year only** (one annual lag).
  - Buy the top 2, 5 or 7, monthly, November 2000 to November 2023.
  - Against an equal-weight benchmark of all nine: "at best, comparable". Short legs were ineffective.
- **A shifted variant** (rank by the following month's past return) beat the benchmark "particularly since 2009".
  - It is one of several variants tried, with no out-of-sample split and no costs.
  - The numbers are only in table images I could not read.
- **Limit:** one annual lag is far from the Heston-Sadka and KLN designs, which average up to 20 past years.

**A9. PRACTITIONER, UNVERIFIED. Hoffstein, C. (Newfound Research), "A Season for Sectors: Significant Source of Edge?," ETF Trends.** The page returned 403. Search summary only:
- US sectors over about 75 years: long the top three and short the bottom three by historical same-month average.
- Expanding, rolling 30-year and exponentially weighted windows.
- Seasonality was "economically significant" but unstable. In the cited example, Energy would have been a short in July in 1947 and a long in 2017.

**A10. Valadkhani, A. and B. O'Mahony (2024), "Sector-specific calendar anomalies in the US equity market."**
- *International Review of Financial Analysis* 95(A):103347, doi 10.1016/j.irfa.2024.103347. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/eee/finana/v95y2024ipas1057521924002795.html).
- **Data:** nine sector ETFs plus SPY, January 1999 to December 2023, two sample periods, month-of-year effects with volatility models.
- **Results:**
  - "Eight out of nine sectoral ETFs consistently yield positive returns in April and/or November and/or December."
  - In both periods, none of the ten series shows a significant anomaly in March, May, June, August, September or October.
- No trading test on the page.
- This is a **fixed-month calendar**, not a same-month ranking. It is close to H016's November-April window.

**Own sample, after the sample, after publication**

| Item | Own sample | After the sample | After publication |
|---|---|---|---|
| Heston-Sadka (US stocks) | 1963-2002: >60 bp a month | KLN 2021: combined factor robust to 2016 (t 9.93) | Jensen-Kelly-Pedersen: low replication for the seasonality theme (11-29 note, secondary) |
| KLN 2016: countries and commodities | To 2011: countries 0.48% a month (t 2.20) | Commodities: early years only, weaker recently (A5, to 2023). Country and industry anomalies declined to 2018 (A6; seasonality not singled out) | Sector SPDRs 2000-2023, one-lag version: at best equal to the benchmark (A8, PRACTITIONER). No peer-reviewed post-2016 test of country or sector same-month ranking found |
| Sector month-of-year (A10) | 1999-2023 | — | Published 2024 |

- **Fund launched:** none found. I did not search for one specifically.
- **Bets a year on the lab's data:**
  - Twelve monthly choices.
  - Using only SPDR history, ten annual lags first exist for months in 2009. That leaves about 156 monthly choices before 2022 (my arithmetic).
  - With an outside sector or industry history to form the signal, there are about 276 (1999-2021).
  - Country version: three funds (SPY, EFA, EEM), all present from April 2003.
- **Variant of a registry idea?**
  - Same-month ranking: **no.** It is not H036 (last-month returns), H009 (intramonth momentum) or H026 (52-week high).
  - Fixed-month sector calendars (A10): **close to H016**.
- **Verdict: WEAKENED at the index level** (CONTESTED overall).
  - It is strong in single stocks in the original samples.
  - It is offset by seasonal reversals (KLN 2021).
  - At the levels the lab trades, the effect is t ≈ 2.2 for countries in sample and has faded in commodities.
  - The one practitioner test on the sector SPDRs shows no edge.
- **State variables:**
  - the length of the lag window (US up to 20 years; abroad up to 5);
  - early versus recent years (A5);
  - large developed markets, where predictability declined (A6);
  - other-month returns, the reversal (A4);
  - advanced against emerging markets (stronger in advanced, per a search summary; UNVERIFIED).

---

## B. Momentum along the Treasury curve, and bond-market trend predicting stocks

**B1. Durham, J. B. (2015), "Can Long-Only Investors Use Momentum to Beat the US Treasury Market?"**
- *Financial Analysts Journal* 71(5):57-74, doi 10.2469/faj.v71.n5.3. Peer-reviewed. Opened the [CFA Institute abstract page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2015/can-long-only-investors-use-momentum-to-beat-the-us-treasury-market) (1 Sep 2015).
- **Design:**
  - The first study of trading rules along government bond term structures.
  - Index-duration-neutral and long-only, with "low trading costs".
  - An equal-weighted average across **20 lookback windows**.
- **Data:** US Treasury total returns, **March 1985 to December 2013**.
- **Results:**
  - **IR 0.46.**
  - Excess relative returns are positively skewed and "load favorably" on risk metrics.
  - They correlate with term-premium estimates and yield-curve factors, but much of their variance is unexplained.
- **From the trend note (Liberty Street, opened there):**
  - About 34 bp a year over the index.
  - The 1996-2013 Fed version: about 120 bp a year, IR 0.79. Bid-ask spreads would have to average 9-56 bp to erase significance.
- **After the sample:** no re-test of this design found.

**B2. Sihvonen, M. (2024), "Yield curve momentum."**
- *Review of Finance* 28(3):805-830, doi 10.1093/rof/rfae003. Peer-reviewed. Opened the [EconPapers abstract](https://econpapers.repec.org/RePEc:oup:revfin:v:28:y:2024:i:3:p:805-830.). The earlier version was Bank of Finland DP 15/2021 (search summary).
- **Results:**
  - Time-series momentum across the US Treasury term structure, driven mainly by the **level** factor.
  - Yield changes are partly caused by fed funds rate changes, so the momentum is **linked to post-FOMC drift**.
  - The factor is not spanned by today's term structure.
  - The author calls it inconsistent with standard term-structure, macro-finance and behavioural models.
- **Search summary (UNVERIFIED):** last month's return predicts next month's, strongest at short maturities. Sample not on the page.
- **For the lab:** time-series momentum in IEF or TLT is H022's signal with a new lookback (the trend note's reading of Levine-Pedersen), and its FOMC link touches H024.

**B3. Martellini, L., R. Rebonato and J.-M. Maeso (2022), "Cross-Sectional and Time-Series Momentum in the US Sovereign Bond Market."**
- *Journal of Fixed Income* 31(3), doi 10.3905/jfi.2021.1.127. Peer-reviewed. Opened the [EDHEC page](https://climateinstitute.edhec.edu/publications/cross-sectional-and-time-series-momentum-us-sovereign-bond-market).
- **Data:** security-level US Treasuries, "more than 40 years".
- **Results:**
  - Time-series momentum ("self" and "market") has significant positive Sharpe ratios for some lookbacks and holding periods.
  - **After duration adjustment, cross-sectional reversal has a larger Sharpe ratio and works over a wider range of periods.** The authors attribute it to mean reversion in the curve's slope.
  - The duration-adjusted reversal can be run long-only.
- No numbers on the page.
- **This conflicts with Durham's cross-sectional momentum.** I could not compare designs or periods.

**B4. Pitkäjärvi, A., M. Suominen and L. Vaittinen (2020), "Cross-asset signals and time series momentum."**
- *Journal of Financial Economics* 136(1):63-85, doi 10.1016/j.jfineco.2019.02.011. Peer-reviewed.
- Abstract on [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:136:y:2020:i:1:p:63-85) (trend note). Opened the [CXO summary](https://www.cxoadvisory.com/equity-premium/cross-asset-class-intrinsic-momentum) of the December 2016 version (24 Jan 2017; secondary).
- **Data:**
  - Stock and government-bond (constant 5-year maturity) total-return indexes of 20 developed countries.
  - Monthly, January 1980 to December 2015.
  - Excess returns over US one-month bills.
- **Rules (CXO):**
  - Stocks: long when the past stock **and** past bond returns are both positive; short when both are negative; flat otherwise.
  - Bonds: long when the past bond return is positive and the past stock return negative; short in the reverse case.
  - Main case: 12-month lookback, one-month hold, averaged across countries.
- **Results:**
  - Cross-asset momentum beat standard time-series momentum on gross Sharpe ratio in **18 of 20 countries**, with incremental alpha.
  - Gains were **modest for the US, UK and Canada and absent for Japan** (CXO).
  - The abstract reports a Sharpe ratio 45% higher than standard time-series momentum.
  - Joint positive stock and bond returns preceded higher industrial production, lower unemployment and below-average inflation.
- **Mechanism claimed:** slow-moving capital.
- **Limits (CXO):**
  - gross returns on indexes, with shorting;
  - lag analysis and performance tests use the same data;
  - one long bond bull market;
  - the gain may come from shifts in the stock-bond correlation.
- **For the lab:** the long-only equity leg holds SPY only when both 12-month returns are positive. That is H022's own-trend test plus a bond filter.

**B5. Goyal, A., I. Welch and A. Zafirov (2024), "A Comprehensive 2022 Look at the Empirical Performance of Equity Premium Prediction" (GWZ).**
- *Review of Financial Studies* 37(11):3490-3557. Peer-reviewed. Re-opened the [results table](https://www.ivo-welch.org/home/card-eqpredict.html) on Ivo Welch's page.
- Monthly predictors of the US equity premium (in-sample t; out-of-sample R²):

| Predictor | In-sample t | Out-of-sample R² |
|---|---|---|
| Long-term government bond return (FFltr; Fama-French 1989) | 1.53 | **−0.94%** (in-sample R² 0.20%) |
| T-bill rate (Campbell 1987) | −1.71* | 0.14%* |
| Term spread | 1.11 | 0.02% |
| Long yield | — | −0.63% |
| **Variance risk premium (Bollerslev-Tauchen-Zhou 2009)** | **0.12** | **−8.88%** |
| Martin SVIX | 1.69* | −2.90% |
| Huang-Jiang-Tu-Zhou sentiment | 2.66*** | −1.24% |
| Baker-Wurgler (annual) | — | −15.68% and −0.32% |

- **Reading:** last month's long-bond return, used alone to predict the US market, fails out of sample. It is a one-month, one-asset signal, not Pitkäjärvi's 12-month two-asset rule.

**B6. Suominen, M. and E. Hjalmarsson (June 2026), "Boundaries of Time Series Momentum."**
- SSRN 6867878, working paper. A Wiley *Financial Management* listing appears in one search-result title (UNVERIFIED). Opened the [CXO summary](https://www.cxoadvisory.com/fundamental-valuation/when-equity-market-momentum-does-and-does-not-work/) (10 Jul 2026), which is paywalled after its opening.
- **Data:** US stocks July 1927 to December 2024; 20 countries January 1989 to December 2024; gross.
- **Results:**
  - Equity time-series momentum (an average of 25 lookback and holding combinations) works at middle valuations and fails near historical extremes.
  - The "Boundaries" variable is the squared scaled term spread plus the squared scaled CAPE (or dividend yield). It also negatively predicts returns.
- **For the lab:** a valuation filter on H022, so a rescue.

**Own sample, after the sample, after publication**
- **Durham** (to 2013; published 2015):
  - No re-test of the design.
  - Martellini et al. find duration-adjusted reversal instead.
  - Sihvonen ties time-series momentum to the FOMC.
- **Pitkäjärvi et al.** (1980-2015; published 2020):
  - No independent re-test found.
  - The one-month US bond-return predictor fails in GWZ.
  - The same group's 2026 paper moves on to valuation boundaries.
- **Funds launched:** none found.
- **Bets a year on the lab's data:**
  - **Curve:** monthly rebalances on SHY, IEF and TLT from 30 Jul 2002, about 220 months to December 2021 after a 12-month warm-up (my arithmetic). Three maturity points, against Durham's set of buckets.
  - **Bond trend to SPY:** monthly decisions, but a 12-month signal changes sign rarely, so independent bets are few a year. The lab can count sign changes before any backtest. Bond returns before 2002 would need FRED yields beyond T10Y3M.

**Verdicts**
- **Treasury-curve cross-sectional momentum, long-only and duration-neutral: CONTESTED.** Durham reports IR 0.46 to 2013. Martellini et al. find reversal stronger after duration adjustment. No re-test after 2013.
- **Treasury time-series momentum (Sihvonen): ALIVE in one peer-reviewed paper.** For the lab it is a new lookback of H022 and overlaps H024.
- **Bond trend predicting stocks: CONTESTED.** Pitkäjärvi et al. is gross, partly in-sample and modest in the US. GWZ's one-month bond-return predictor fails out of sample.

---

## C. Pre-holiday and turn-of-the-year effects outside stocks

**C1. Pre-holiday in bonds, gold or commodities: a rescue of H011 (REJECTED), because it is a new universe.** Not researched further. Two sources seen:
- PRACTITIONER: [Dujava, Quantpedia, 14 Oct 2024](https://quantpedia.com/pre-holiday-effect-in-commodities/) (opened).
  - USO (from 2006) and UGA (from 2008) to August 2024.
  - D−4 to D−1 is the strongest window. The numbers are only in images.
  - Costs not stated; no academic citations.
- Fabozzi, Ma and Briley (1994) on T-bill, T-bond and gold futures: blog search summary only, journal not confirmed (UNVERIFIED).

**C2. Turn of the year in credit (HYG, LQD).**
- **Not a variant** of H003 (turn of the month) or H016.
- But it gives at most one event a year: 14 year-ends for HYG (2007-2021) and 19 for LQD (2002-2021), my count. So it **cannot reach the 60-trade gate**.
- **Kotomin, V. (2021), "The clientele effect around the turn of the year: evidence from the bond markets."**
  - *Journal of Economics and Finance* 45(4):637-653, doi 10.1007/s12197-021-09550-y. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/spr/jecfin/v45y2021i4d10.1007_s12197-021-09550-y.html).
  - **Data:** US Treasury, corporate and municipal bond index returns, 2004-2020.
  - **Results:**
    - High-yield munis: a strong turn-of-the-year effect (low December, high January). Investment-grade munis: weaker.
    - Investment-grade and high-yield corporate indexes: abnormally high **December** returns in years with capital losses.
    - High-yield corporates: high December returns even in years without losses. The author calls this "contrarian tendencies in December", a departure from earlier research.
    - For munis, he cites tax-sensitive households, opacity, illiquidity and the small role of ETFs.
  - Treasury findings are not in the abstract.
- **Dbouk, W., I. Jamali and L. Kryzanowski (2013), "The January effect for individual corporate bonds."** *International Review of Financial Analysis* 30:69-77, doi 10.1016/j.irfa.2013.06.001. Opened the [IDEAS abstract](https://ideas.repec.org/a/eee/finana/v30y2013icp69-77.html).
  - Positive January abnormal returns, "statistically (but not economically) significant".
  - Reversal and tax-loss selling are determinants. Sample not on the page.
- **Al-Khazali, O. M. (2001), "Does the January effect exist in high-yield bond market?"** *Review of Financial Economics* 10(1):71-80. The [IDEAS record](https://ideas.repec.org/a/eee/revfin/v10y2001i1p71-80.html) was opened but has no abstract. A search summary says it finds a robust January effect in data to 1993 (UNVERIFIED).
- **Chang and Pinegar (1986), *JFE*:** the January effect in long-term corporate bonds strengthens as ratings fall, consistent with tax-loss selling. Search summary only (UNVERIFIED).
- **Verdict: CONTESTED.** The older evidence points to January; the 2004-2020 indexes point to December. It is untestable at the lab's trade-count gate.

**C3. Seasonal Treasury returns (Kamstra, Kramer and Levi 2015, *Critical Finance Review*).** Covered in `2026-11-29-behavioural-calendars.md`, F5:
- An October peak and April trough more than 80 bp apart.
- ALIVE in sample, untested after publication.
- Its claimed mechanism (seasonal mood) is the same family as H016. One or two switches a year.

---

## D. Daily flow or calendar effects in Treasury or credit funds, other than month-end

**D1. Wang, C. and K. Zhao, "Pre-Refunding Announcement Gains in U.S. Treasurys."**
- SocArXiv xucf8: version 1 dated 21 Mar 2024, version 2 dated 17 Jul 2025. Working paper, **not peer-reviewed**.
- Opened the [IDEAS abstract](https://ideas.repec.org/p/osf/socarx/xucf8.html) (version 1) and the [Sciety record](https://sciety.org/articles/activity/10.31235/osf.io/xucf8_v2) (version 2).
- **Question:** do Treasuries earn abnormal returns before the quarterly refunding announcement?
- **Version 1:**
  - "Substantial positive returns on long-term Treasurys on the day before" TRAs.
  - Present since the 1990s and grown over two decades with deficits.
  - Distinct from known end-of-month patterns.
  - A sizable share of annual yield and term-premium changes.
  - Trading only those four days a year gives a Sharpe ratio "of over 4".
  - Driven by uncertainty reduction and information production.
  - The authors discuss implications for the pre-FOMC equity drift.
- **Version 2:**
  - "Substantial and intensifying positive returns in medium- and long-term Treasury bonds".
  - "Cannot be attributed to information leakage".
  - The main driver is lower Treasury-market uncertainty before TRAs, "particularly fiscal-related uncertainty".
  - Gains are stronger "when immediately following an FOMC meeting" and when debt nears the ceiling.
- **Not on the pages:** basis points per event, t-statistics, the end of the sample, costs, and how the Sharpe ratio is annualised.
- **Sharpe-ratio caveat (my arithmetic):**
  - Take a strategy in cash except on four days a year, with daily returns annualised by √252. Its annualised Sharpe ratio is at most 2 (it equals 2 × the mean over the root-mean-square of event returns, and that ratio is at most 1).
  - So "over 4" must use another scaling. One example: event-day mean over standard deviation × √252. That would mean about 0.25 standard deviations per event.
  - On that reading, the roughly 78 events in the lab's TLT and IEF data (August 2002 to December 2021) give an expected t of about 2.2 at published size.
- **Overlap with registry sessions:**
  - Treasury's refunding statement and the FOMC decision fell on the same Wednesday on **1 Nov 2023**: [NBC, 31 Oct 2023](https://nbcmiami.com/news/business/money-report/before-the-fed-decision-all-eyes-will-be-on-this-big-treasury-debt-announcement-wednesday/3146786) gives 8:30 a.m. for the statement and 2 p.m. for the Fed.
  - They also coincided in the week of **30 Jul 2025**: [Yardeni QuickTakes, 28 Jul 2025](https://www.yardeniquicktakes.com/wednesday-is-not-just-fed-day-but-also-treasurys-refunding-day/). The date is inferred from the post's date.
  - The lab's `fomc_dates.csv` lists both as scheduled decision days.
  - So the pre-TRA sessions (31 Oct 2023 and 29 Jul 2025) were **the pre-FOMC session (H027, REJECTED for TLT)** and **inside H007's last three sessions of the month**.
  - Other quarters may differ. The lab can count the overlap from TRA dates and its FOMC file.
- **Conflicts:**
  - Wang-Zhao say the gains are distinct from month-end effects.
  - The lab's macro-release note reports no pre-FOMC Treasury drift in Lucca-Moench and Indriawan et al., against a drift in Pan-Peng (UNVERIFIED there).
- **Mechanism (who is paid):** holders of duration, paid as fiscal and issuance uncertainty resolves (the authors' account).
- **Verdict: ALIVE in sample** (one unpublished paper; "intensifying" is within its own sample).

**D2. Treasury auction cycle.** See `2026-12-04-treasury-auction-cycle.md`:
- The multi-day cycle at the daily close is WEAKENED after 2010.
- Intraday pressure before the 1 p.m. result is ALIVE but not visible in daily bars.
- Not repeated here.

**D3. Coupon or distribution reinvestment in Treasury and credit funds.** No study found (11-29 payment note). Index rules move the reinvestment to month-end, which is H007's window.

**D4. Announcement-day premium in Treasuries** (Jones-Lamont-Lumsdaine 1998; Faust-Wright 2018; 11-29 macro note). The same mechanism as H013, H025 and H028 in a new universe, so a rescue.

**D5. Post-FOMC bond drift.** That is H024 (REJECTED). Sihvonen's momentum (B2) is partly this.

**D6. Nothing else found.** I found no other documented daily-frequency flow or calendar effect in Treasury or credit funds outside month-end. The search was cut short by the budget, so this negative is weak.

---

## E. Other candidates with published out-of-sample support in the last ten years

**E1. Hartzmark, S. M. and D. H. Solomon (2025), "Market-Wide Predictable Price Pressure."**
- *American Economic Review* 115(9):3171-3213, doi 10.1257/aer.20231725. Peer-reviewed.
- The NBER version is w30688 (November 2022), titled "Predictable Price Pressure".
- Opened the [AEA abstract](https://www.aeaweb.org/doi/10.1257/aer.20231725), the [NBER abstract on IDEAS](https://ideas.repec.org/p/nbr/nberwo/30688.html) and the [Chicago Booth Review](https://www.chicagobooth.edu/review/dividend-payouts-lead-stock-price-bumps) article (Maiello, 30 Aug 2021, on the June 2021 draft; secondary).
- **Question:** do predictable, uninformed cash flows move the whole market?
- **Data:** daily CRSP, Compustat and French data, 1926-2020, plus 58 international markets (Booth Review).
- **Measure:** dividends paid market-wide each day, which are announced weeks ahead, against value-weighted market returns.
- **Size:**
  - The top quintile of payment days earns **about four times** the bottom quintile (AER abstract).
  - High-dividend days average 8 bp and low-dividend days 2 bp. The week with the most payments averages "more than 17 basis points per day" (Booth Review, 2021 draft).
  - Price multiplier 1.9 (AER), 1.5-2.3 (NBER).
  - The effect is stronger when reinvestment is high and market liquidity low, and holds internationally.
  - The NBER abstract adds a stock-level case: after blackout periods, selling by firms with high stock-based pay lowers returns 117 bp over four days.
- **Search summaries (UNVERIFIED):**
  - top 5 payment days +13 bp, top 50 +5 bp (Alpha Architect, page 403);
  - largest in the first quarter (+6.4 bp per standard deviation of first-quarter dividends), none for fourth-quarter dividends;
  - survives day-of-week, turn-of-month and Fed-day controls and year-by-month fixed effects;
  - grew from about 1990 with mutual funds and ETFs.
- **Not seen:** t-statistics and costs.
- **Mechanism:** holders reinvest dividend cash in stocks generally; the abstract calls it "buying pressure from dividend payments". Index-tracking funds that put cash back to work are the closest thing to a forced buyer. That is my reading, not the paper's wording.
- **After the sample (2021-2026) and after publication (September 2025):** no test found. **Fund launched:** none found.
- **For the lab:**
  - SPY on high-payment days. By construction about 50 top-quintile days a year (one-fifth of about 252), clustered in runs, from 1993.
  - **Expected t (my arithmetic):** suppose the gap over the average day is 4-6 bp on 50 days a year and SPY's daily standard deviation is about 1.2%. Then 29 years (1993-2021) give t ≈ 1.3-1.9.
- **Variant of a registry idea?** Not of H003 by rule or mechanism, but dates may overlap; the lab can count them. It shares the family label "dividend_demand" with D03 and D08, but those are single-stock purchases before the ex-date.
- **Verdict: ALIVE.**

**E2. Brown, D. C., S. W. Davies and M. C. Ringgenberg (2021), "ETF Arbitrage, Non-Fundamental Demand, and Return Predictability."**
- *Review of Finance* 25(4):937-972, doi 10.1093/rof/rfaa027. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/oup/revfin/v25y2021i4p937-972..html).
- **Results:**
  - ETF creations and redemptions by authorized participants signal non-fundamental demand shocks.
  - A portfolio "short high-flow ETFs and long low-flow ETFs earns excess returns of 1.1–2.0% per month". Prices move away from fundamentals and revert.
  - Non-fundamental demand costs investors through underperformance.
- **Sample:** 2,196 US ETFs, January 2007 to December 2016, per the 2018 AFA version (search summary; UNVERIFIED).
- **Not on the page:** the flow horizon, results for large liquid ETFs, costs and sub-periods.
- **After publication:** none found.
- **For the lab:** a long-only choice among the 21 funds by recent flow. It needs daily shares outstanding, which the lab does not have.
- **Verdict: ALIVE in one paper**, untested on large funds.

**E3. Davies, S. W. (2022), "Speculation Sentiment."**
- *Journal of Financial and Quantitative Analysis* 57(7):2485-2515. Peer-reviewed. Opened the [IDEAS abstract](https://ideas.repec.org/a/cup/jfinqa/v57y2022i7p2485-2515_1.html) and the [CU Boulder page](https://www.colorado.edu/business/faculty-research/2022/11/09/speculation-sentiment) (9 Nov 2022).
- **Results:**
  - Arbitrage activity in leveraged ETFs measures speculative demand (the Speculation Sentiment Index).
  - The index moves opposite to contemporaneous market returns and negatively predicts future returns. The author reads this as "market-wide price distortions that later reverse".
- **Size:** a one-standard-deviation rise means 1.14-1.67% lower market returns the next month (search summary of the abstract; UNVERIFIED).
- **Sample:** not on the page. Leveraged ETFs exist from 2006.
- **Conflict (general):** sentiment predictors fail out of sample in GWZ (B5).
- **Verdict: ALIVE in one paper**, untested after publication, with a weak prior from its family.

**E4. Variance risk premium as a monthly SPY predictor** (Bollerslev-Tauchen-Zhou 2009). GWZ: in-sample t 0.12, out-of-sample R² −8.88%. **DEAD.**

---

## Rescues excluded (not researched further)

| Idea seen | Registry idea it would rescue | Why |
|---|---|---|
| Pre-holiday in bonds, gold, oil (C1) | H011 (REJECTED) | Same mechanism, new universe |
| Pitkäjärvi equity leg: own trend **and** bond trend (B4) | H022 (REJECTED) | A filter |
| Time-series momentum with valuation boundaries (B6) | H022 | A filter |
| Treasury time-series momentum in IEF/TLT (B2) | H022 (new lookback); H024 | New parameter; post-FOMC link |
| Announcement-day premium in Treasuries (D4) | H013, H025, H028 | New universe |
| Overnight holding of TLT or IEF | H001, H012 | New universe |
| Credit funds at month-end | H007 (survivor) | Excluded by the brief |
| Sector month-of-year calendars (A10); Sell in May across countries or sectors | H016 (INSUFFICIENT_DATA, not rejected) | Same calendar in a new universe. Quantpedia's [world-index page](https://quantpedia.com/strategies/market-seasonality-effect-in-world-equity-indexes) (opened) rates the global Sell-in-May "OOS back-test" as "significantly negative" |

---

## Own sample, after the sample, after publication (all candidates)

| Candidate | Own sample | After the sample | After publication |
|---|---|---|---|
| Dividend-payment pressure (E1) | 1926-2020, 58 markets | Not tested (2021-2026) | Published September 2025; no test found |
| Pre-TRA Treasuries (D1) | 1990s to about 2023-24 (end not seen) | — | Unpublished |
| Same-month at index level (A) | Countries and commodities to 2011 | Commodities faded (to 2023); country and industry anomalies declined (to 2018) | Sector SPDRs 2000-2023: no edge (one-lag, PRACTITIONER) |
| Curve momentum (B1) | 1985-2013 | No re-test; reversal found stronger in a different design (B3) | — |
| Bond trend to stocks (B4) | 1980-2015, 20 countries | No re-test | One-month US version fails in GWZ |
| ETF-flow reversal (E2) | 2007-2016 (UNVERIFIED) | — | None found |
| Speculation sentiment (E3) | Not seen | — | None found |
| Year-end in credit (C2) | To 1993 (UNVERIFIED); 2004-2020 | — | — |

---

## Conflicting findings

1. **Seasonality.**
   - For: Heston-Sadka and KLN (strong, many lags, many asset classes).
   - Against:
     - KLN 2021: offset by seasonal reversals.
     - Jensen-Kelly-Pedersen: low replication (11-29 note, secondary).
     - Li et al.: commodities only in early years.
     - Zaremba et al.: country and industry predictability declining.
     - Quantpedia: no edge in sector SPDRs with one lag.
   - Newfound reports economic significance over 75 years of sectors (UNVERIFIED).
2. **The Treasury curve.**
   - Durham: cross-sectional momentum, long-only, IR 0.46.
   - Martellini et al.: duration-adjusted cross-sectional **reversal** is stronger.
   - Sihvonen: time-series momentum in the level factor, tied to post-FOMC drift.
3. **Bonds to stocks.**
   - Pitkäjärvi et al.: 12-month bond returns predict equity returns positively (gross, in-sample, modest in the US).
   - GWZ: the one-month US long-bond return has out-of-sample R² −0.94%.
4. **Pre-TRA.**
   - Wang-Zhao: distinct from month-end and stronger after FOMC meetings.
   - But in both verified quarters the session was also H027's and inside H007's window.
   - The literature disagrees on a pre-FOMC Treasury drift (11-29 macro note).
5. **Credit at the turn of the year.** January (Chang-Pinegar, Al-Khazali; UNVERIFIED; Dbouk et al., not economically significant) against December (Kotomin, 2004-2020).
6. **Country seasonality sample.** 16 indexes (review, opened) against 15 countries, 1970-2011 (search summary).

---

## Verdicts in one place

Ranked by strength of evidence, strongest first. "Bets a year" refers to the lab's data.

| Rank | Candidate | Who is forced or paid | Best evidence | Size, t | Costs in source | After sample / publication | Bets a year | Variant of a registry idea? | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SPY on high market-wide dividend-payment days (E1) | Dividend reinvestors; index funds putting cash back to work | *AER* 2025; 1926-2020; 58 markets | Top quintile about 4× bottom; 8 bp against 2 bp a day; t not seen | Not seen | None found | About 50 days, clustered, from 1993 | **No.** Dates may overlap H003; the family label is shared with D03/D08, but the mechanism differs | **ALIVE** |
| 2 | TLT/IEF in the session before the TRA (D1) | Duration holders paid as fiscal uncertainty resolves | Unpublished WP, version 2 2025; since the 1990s | Sharpe "over 4" (scaling unknown); no bp seen | Not seen | None (unpublished) | 4; about 78 events from August 2002 to 2021 | **Borderline.** H027's template; in the two verified quarters the same session as H027 and inside H007's window | **ALIVE** (in sample) |
| 3 | Same-month ranking of sector SPDRs, or of SPY/EFA/EEM (A) | Not identified; mispricing (KLN 2021) | *JF* 2016, *JFE* 2021, *JFQA* 2010, *JFE* 2008; *IREF* 2024; *JBF* 2020 | Countries 0.48% a month, t 2.20; stocks 13% a year | Gross | Commodities faded; index anomalies declined; sector-ETF practitioner test: no edge | 12 choices; about 156 months (2009-2021) on SPDR-only history | **No** (not H036, H009 or H026). Fixed-month sector calendars are close to H016 | **WEAKENED** at the index level |
| 4 | Duration-neutral momentum across SHY/IEF/TLT (B1) | Term premium; no behavioural story found | *FAJ* 2015; 1985-2013 | IR 0.46; about 34 bp a year | "Low trading costs" | No re-test; reversal stronger in *JFI* 2022 | 12; about 220 months (2003-2021) | **No** if duration-neutral. A plain best-of-three rotation is close in kind to H026 | **CONTESTED** |
| 5 | Own the funds with the lowest recent ETF flows (E2) | Authorized participants carry non-fundamental demand into prices; it reverts | *RoF* 2021; 2007-2016 (UNVERIFIED) | 1.1-2.0% a month long-short | Not seen | None found | Weekly or monthly choices among 21 funds (needs data) | **No** (flow data, not price) | **ALIVE** in one paper |
| 6 | SPY timed by bond-market trend (B4) | Slow-moving capital | *JFE* 2020; 20 countries 1980-2015 | Sharpe +45% against TSMOM (gross); US gain modest | Gross | No re-test; the GWZ US one-month version fails | Monthly decisions, few sign changes | **Borderline.** The exact rule is H022 plus a filter, a rescue. A bond-only signal sits in H035's cross-asset family | **CONTESTED** |
| 7 | SPY timed by leveraged-ETF speculation sentiment (E3) | Gambling-like demand spread by arbitrage | *JFQA* 2022 | 1.14-1.67% a month per standard deviation (UNVERIFIED) | n/a | None found | Monthly, from 2006 | **No** | **ALIVE** in one paper; weak prior |
| 8 | HYG/LQD over the turn of the year (C2) | Tax-loss sellers; December contrarian buyers | *JEF* 2021 (2004-2020); *IRFA* 2013 | December high for high-yield corporates; January not economically significant | Index returns | Conflicting | 1 (14 to 19 events) | **No** | **CONTESTED**; fails the 60-trade gate |
| — | Seasonal Treasury months (C3) | Seasonal mood | *CFR* 2015 | More than 80 bp month gap | — | Untested after publication | 1-2 | Same mechanism family as H016 (not rejected) | **ALIVE** in sample (11-29 note) |
| — | Multi-day Treasury auction cycle (D2) | Dealer inventory | *RFS* 2013 | — | — | Weak after 2010 | About monthly | **No** | **WEAKENED** (12-04 note) |
| — | Treasury time-series momentum (B2) | Level factor, FOMC | *RoF* 2024 | Not seen | Not seen | — | Monthly | **Yes:** H022 with a new lookback; overlaps H024 | **ALIVE** in one paper (a rescue for the lab) |
| — | Variance risk premium as a SPY predictor (E4) | — | *RFS* 2009 | GWZ out-of-sample R² −8.88% | — | Fails | Monthly | **No** | **DEAD** |

---

## State variables named by the literature

| Variable | Effect | Source |
|---|---|---|
| Reinvestment intensity (first quarter; payout size) | Stronger dividend-day pressure | E1 (AER abstract; Q1 detail from a search summary) |
| Market liquidity | Low liquidity → stronger dividend-day pressure | E1 (AER abstract) |
| Growth of mutual funds and ETFs since about 1990 | Larger dividend-day pressure | E1 (search summary; UNVERIFIED) |
| Fiscal or Treasury-market uncertainty; debt-ceiling proximity; a just-finished FOMC meeting; deficits | Larger pre-TRA gains | D1 (abstracts) |
| Length of the seasonal lag window | US: significant up to 20 years; abroad: up to 5 | A1, A2 |
| Calendar era | Commodity seasonality only in early years; country and industry anomalies declining | A5, A6 |
| Large developed markets | Larger decline in index-level predictability | A6 |
| Other-month returns | Predict the opposite way (seasonal reversal) | A4 |
| Term premium; yield-curve level; fed funds changes | Drive Treasury momentum | B1, B2 |
| Slope mean reversion | Favours duration-adjusted cross-sectional reversal over momentum | B3 |
| Stock-bond correlation; bond bull market | May produce the cross-asset gain | B4 (CXO caution) |
| Valuation extremes (CAPE, dividend yield, term spread) | Equity trend fails near extremes | B6 |
| Down markets with heavy leveraged-long demand | Lower next-month returns | E3 |
| Year-to-date capital losses; household and tax-sensitive ownership; ETF share | Shape credit and muni year-end returns | C2 |

---

## Data each idea would need

- **E1, dividend days:**
  - Daily market-wide dividends by **payment date**, scaled by market cap, known before the payment (declaration date before pay date).
  - The lab's price bars carry no dividend events (`DATA_SOURCES.md`: "Dividends are not simulated").
  - Constituent membership exists in `data/reference/sp500/components.csv`. Payment dates and amounts for constituents (CRSP or another source) are a download.
- **D1, pre-TRA:**
  - TRA dates from Treasury's quarterly-refunding archives. The index page I opened lists categories only; the dates sit on the per-year pages.
  - FOMC dates (have: `data/reference/fomc_dates.csv`).
  - Optional: debt-ceiling episodes.
- **A, seasonality:**
  - Sector SPDR bars (have, from 22 Dec 1998).
  - To form signals before 2009: a long monthly history of S&P 500 GICS sector indexes, or Ken French industry portfolios (an imperfect map to GICS). Both are downloads, not checked.
  - Country version: EFA and EEM (have), or MSCI country indexes (download).
- **B1, curve momentum:** SHY, IEF and TLT (have, from 30 Jul 2002); fund durations (issuer data) for duration-neutral weights; FRED constant-maturity yields (DGS1 to DGS30; only T10Y3M is held) to rebuild buckets before 2002.
- **B4, bond trend to stocks:** IEF (have, from 2002); FRED long yields to rebuild bond returns from 1993.
- **E2, ETF flows:** daily shares outstanding for the 21 funds (issuer files; download).
- **E3, speculation sentiment:** leveraged-ETF shares outstanding, or the author's index (a search summary says his data are on his website; UNVERIFIED).
- **C2, credit year-end:** HYG and LQD (have); year-to-date returns to mark loss years (computable).

---

## Could not verify (open these before relying on them)

- **Search limits.** The shared web-search budget ran out in this run. Not done:
  - forward-citation searches for KLN 2016's country and commodity results, Durham 2015, Pitkäjärvi 2020, Hartzmark-Solomon 2025 and Brown-Davies-Ringgenberg 2021;
  - any search for funds launched to capture these effects;
  - industry-level seasonality papers beyond those listed.
- **KLN 2016:**
  - country sample (16 indexes against 15 countries, 1970-2011);
  - commodity and country sample dates (January 1975 to December 2011);
  - the 1.88% a month (t 6.43) figure and its universe;
  - commodity-strategy numbers;
  - the "consumer industries low in winter" statement.
- **KLN 2021 working paper:** seasonal reversals in country indexes, commodities and government-bond indexes.
- **Li et al. 2024:** the 1.02% a month (t 2.87) replication of KLN and its source.
- **Zaremba et al. 2020:** whether seasonality is among the 53 anomalies and how it fared.
- **Newfound sector study:** the page returned 403; every detail is from a search summary.
- **Quantpedia sector study:** all numeric results were in images.
- **Sihvonen 2024:** sample period; "strongest at short maturities".
- **Martellini et al. 2022:** sample dates, Sharpe ratios and the long-only results.
- **Suominen-Hjalmarsson 2026:** journal status; results beyond the CXO introduction.
- **Wang-Zhao:**
  - basis points per event, t-statistics, sample end;
  - how the Sharpe "over 4" is computed;
  - the full list of TRA dates and how many coincide with FOMC sessions or H007's window. Only 1 Nov 2023 and 30 Jul 2025 are verified, and the 2025 date is inferred from the post date.
- **Hartzmark-Solomon:**
  - t-statistics;
  - the Alpha Architect figures (13 bp and 5 bp);
  - the first-quarter +6.4 bp;
  - the calendar controls;
  - the growth since about 1990.
- **Brown-Davies-Ringgenberg:** sample (2,196 ETFs, 2007-2016); flow horizon; large-ETF results.
- **Davies 2022:** the 1.14-1.67% figure; sample; data availability.
- **Credit year-end:** Al-Khazali 2001 and Chang-Pinegar 1986 findings; Kotomin's Treasury results.
- **Fabozzi-Ma-Briley 1994:** journal and figures.
