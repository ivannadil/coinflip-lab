# Literature map: regime variables that switch reversion and trend on or off (realised volatility, VIX, credit, Treasuries, dispersion)

_Compiled 2026-11-29 by the literature scout for the lab. This file builds on earlier notes and does not repeat them: `2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 5: Nagel 2012, VIX and reversal; entry 7: Moreira-Muir 2017, Cederburg et al. 2020, DeMiguel et al. 2024, VIX term structure), `2026-11-28-index-reversal-and-price-bands.md` (topic 5: Drechsler-Moreira-Savov; Campbell-Grossman-Wang), `2026-11-28-conditional-and-relative-value-reversal.md` (Connolly-Stivers 2003 on turnover and dispersion; bond-ETF discounts) and `2026-11-28-half-hour-horizons-and-conditions.md` (topic 2: volatility, VIX and announcement days as intraday conditioning variables). Here I add the critics of volatility management, VIX-level evidence, the stock-bond lead-lag literature and return dispersion. I did not open anything in `research/reports/` and did not look at any backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. **No PDF rendered in this run**, so for peer-reviewed papers I read **abstracts only**.
- "(snippet)" means a search-engine excerpt of a page I could not open: UNVERIFIED. "(secondary)" means a summary site I did open.
- **PRACTITIONER** marks a firm or blog analysis.
- Words used below: **realised volatility** is the standard deviation of past returns measured from the data (for example from the past month's daily returns). **Volatility-managed** or **volatility-targeted** exposure scales the position down when recent volatility is high and up when it is low. A **spanning regression** asks whether the managed portfolio earns a positive alpha against the unmanaged one; a positive alpha there does not by itself mean a trader could have earned it in real time. **Return dispersion** is how spread out the returns of many assets are on the same day or month.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **Volatility management of the market alone is contested once look-ahead and real-time constraints are removed.**
   - Moreira and Muir (2017) report large alphas from scaling exposure by the inverse of last month's realised variance.
   - Liu, Tang and Zhou (2019) show the usual market version uses a scaling constant fitted on the whole sample (look-ahead). Corrected, the maximum drawdown is **68% to 93%** in almost all cases, and the strategy beats the market only in the financial crisis.
   - Cederburg et al. (2020), on 103 strategies: real-time versions usually earn **lower** Sharpe ratios than the unmanaged portfolios, mainly because the spanning regressions are unstable.
   - Barroso and Detzel (2021) find the **market** is the one factor whose volatility management survives costs, and only **when investor sentiment is high**.
   - Harvey et al. (2018), 60+ assets with daily data: volatility targeting reliably **reduces extreme returns** and raises Sharpe ratios for equities and credit, but has negligible effect for bonds, currencies and commodities.
2. **High VIX is associated with higher subsequent index returns in older studies, but the VIX level alone is a weak predictor in later work.** Giot (2005) and Banerjee, Doran and Peterson (2007) report positive relations (snippets). Johnson's working paper (earlier file) finds VIX alone has little power while the VIX term structure does. For reversal strategies specifically, high VIX predicts higher profits (Nagel 2012, earlier file), and the losses come when volatility jumps further (Drechsler-Moreira-Savov, earlier file).
3. **I found no evidence that a VIX *change* switches daily or intraday effects on or off** (UNVERIFIED as a negative; same as the half-hour file).
4. **In the stock-bond lead-lag literature, stocks lead corporate bonds, not the other way round.**
   - Hourly stock returns lead returns on junk and BBB bonds (Downing, Underwood, Xing 2009).
   - Past equity winners become corporate-bond winners (Haesen, Houweling, van Zundert 2017, monthly).
   - Daily stock returns lead high-yield but not investment-grade bond returns (Tolikas 2018, snippet). An older study of 55 high-yield bonds found no lead (Hotchkiss and Ronen 2002, snippet).
   - A practitioner test finds high-yield spread levels and changes "show little power to predict next-month SPY returns" (CXO, 1996-2022).
   - None of these tests the lab's ETFs. HYG and LQD trade on exchange, and an ETF price can move before the bonds it holds (11-28 reversal file, topic 3). So the bond-level lead of stocks over bonds does not automatically carry over to SPY over HYG.
5. **Treasury-to-equity lead-lag at tradable horizons has no support in what I opened.** The only high-frequency evidence found (Federal Reserve staff, 2015) shows the **E-mini leading cash Treasuries by about 5 milliseconds**, not the reverse, with little cross-market activity. I found no paper showing Treasury moves leading stock moves at minutes to days (UNVERIFIED as a negative).
6. **Return dispersion predicts with a documented sign, but in stocks, not sectors.** High cross-sectional dispersion of stock returns forecasts **lower** market excess returns at several horizons, out of sample (Maio 2016). It forecasts a **higher** value premium and a **lower** momentum premium (Stivers and Sun 2010). Weekly index autocorrelation rises after dispersion shocks (Connolly and Stivers 2003, earlier file). Dispersion across 9 sector SPDRs is a coarser variable, and I found no test of it.
7. **Data the lab has and lacks for these variables.**
   - Has: realised volatility from daily and minute bars; daily VIX; daily HYG, LQD, IEF, TLT and SHY prices (HYG only from 2007); sector dispersion from the nine SPDRs (from late 1998).
   - Lacks (download needed): VIX term structure (for example 9-day and 3-month VIX indices) and intraday VIX; credit spreads in yield terms (the ICE BofA high-yield option-adjusted spread used by CXO); stock-level returns for stock dispersion; investor-sentiment indices (for Barroso-Detzel's condition); Treasury futures for intraday lead-lag.

---

## Per-topic entries

### 1. Realised volatility and volatility-managed exposure

- **Moreira and Muir (2017), "Volatility-Managed Portfolios"**, *Journal of Finance* 72(4):1611-1644. Peer-reviewed. Opened the [NBER w22208 page](https://www.nber.org/papers/w22208) (April 2016 working paper). Abstract only.
  - **Definition:** scale monthly returns by the inverse of the previous month's realised variance (abstract wording via search; the NBER page confirms the idea).
  - **Result:** large alphas, higher factor Sharpe ratios and utility gains for the market, value, momentum, profitability, return-on-equity and investment factors and the currency carry trade. Changes in volatility are not offset by proportional changes in expected returns. The strategy takes less risk in recessions yet earns high average returns.
- **Liu, Tang, Zhou (2019), "Volatility-managed portfolio: Does it really work?"**, *Journal of Portfolio Management* 46(1):38-51, doi 10.3905/jpm.2019.1.107. Peer-reviewed practitioner journal. Opened the [WUSTL record](https://profiles.wustl.edu/en/publications/volatility-managed-portfolio-does-it-really-work/). Abstract only.
  - **Look-ahead:** the usual market version calibrates the scaling weight on the unconditional volatility of the whole sample (snippet wording; the abstract says the typical application "suffers from look-ahead bias").
  - **Corrected result:** maximum drawdown 68%-93% in almost all cases; outperformance only in the financial crisis; three alternative volatility-timing rules also fail to beat the market.
- **Cederburg, O'Doherty, Wang, Yan (2020), "On the performance of volatility-managed portfolios"**, *JFE* 138(1):95-117, doi 10.1016/j.jfineco.2020.04.015. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117). Abstract only.
  - 103 equity strategies. Managed versions do not systematically beat unmanaged ones in direct comparisons. Spanning-regression alphas are positive, but the implied strategies cannot be run in real time, and reasonable out-of-sample versions usually earn **lower** certainty-equivalent returns and Sharpe ratios. Cause: structural instability in the regressions.
- **Barroso and Detzel (2021), "Do limits to arbitrage explain the benefits of volatility-managed portfolios?"**, *JFE* 140(3):744-767, doi 10.1016/j.jfineco.2021.02.009. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:140:y:2021:i:3:p:744-767). Abstract only.
  - After costs, with six cost-mitigation methods, volatility management of factors **other than the market** generally gives zero abnormal returns and lower Sharpe ratios.
  - The **managed market** strategy's abnormal returns survive costs, are concentrated in the most easily arbitraged stocks, and appear **only when sentiment is high**.
- **Harvey, Hoyle, Korgaonkar, Rattray, Sargaison, Van Hemert (2018), "The Impact of Volatility Targeting"**, *Journal of Portfolio Management* 45(1):14-33, doi 10.3905/jpm.2018.45.1.014. Peer-reviewed practitioner journal; authors at Man Group. Opened the [Man Group summary](https://www.man.com/maninstitute/the-impact-of-volatility-targeting).
  - 60+ assets, daily data, US equities from 1926.
  - Volatility targeting lowers the chance of extreme returns in every asset class and raises Sharpe ratios for equities, credit, and balanced and risk-parity portfolios. For bonds, currencies and commodities the Sharpe effect is negligible.
  - **Mechanism:** the "leverage effect" (returns and volatility are negatively related in risk assets), so scaling by volatility adds a short-term momentum element.
  - **Numbers (secondary, UNVERIFIED):** US equity Sharpe from about 0.40 to 0.48-0.51; volatility of volatility from 4.6% to 1.8%. Costs are not discussed on the opened page.
- **DeMiguel, Martín-Utrera, Uppal (2024)** (earlier file): a multifactor volatility-timed portfolio beats the static one out of sample and net of costs. It is a multifactor, long-short setting.
- **Goyal, Jegadeesh, Subrahmanyam (2025)**, *Review of Finance* 29(1):241-273, opened [journal page](https://academic.oup.com/rof/article/29/1/241/7772889): internationally, momentum is stronger in rising and in less volatile markets.
- **Fund launched:** not checked in this run.
- **Verdict: CONTESTED** for timing the market alone by realised volatility to raise returns or Sharpe (two real-time critiques against two supportive papers). **ALIVE** as a way to reduce extreme returns in equities and credit (Harvey et al.).
- **State variables:** investor sentiment (Barroso-Detzel); asset class (helps equities and credit, not bonds, FX or commodities); the leverage effect; recessions and crises (Moreira-Muir; Liu-Tang-Zhou find the gain only in the crisis).

### 2. VIX level (and changes) as a switch

- **Banerjee, Doran, Peterson (2007), "Implied volatility and future portfolio returns"**, *Journal of Banking & Finance* 31(10):3183-3199. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jbfina/v31y2007i10p3183-3199.html), which has no abstract. Per secondary snippets: VIX is positively related to the next 30-day returns, and expected excess returns relate positively to squared VIX and to its innovations (UNVERIFIED).
- **Giot (2005)**, "Relationships between implied volatility indexes and stock index returns", *Journal of Portfolio Management* (snippet only, **UNVERIFIED**): high VIX periods predict positive 60-day S&P 100 returns.
- **Contrary evidence:** Johnson (working paper, earlier file): VIX alone has little power; its term structure predicts one-month to one-year returns. A York University quantile study (student journal, snippet, not counted) finds the sign varies by quantile.
- **For reversal:** Nagel (2012): VIX predicts the returns of short-term reversal, even at industry level (earlier file). Drechsler, Moreira, Savov: reversal returns are pay for volatility risk and fall when volatility jumps (earlier file).
- **VIX changes:** no opened study found at daily or intraday horizons.
- **Verdict: CONTESTED.** Older positive studies, newer work saying the level alone is weak; clearer support only as a condition for reversal profits.
- **Data:** the lab's daily VIX close is enough for the level; the term structure and intraday VIX need a download.

### 3. Credit signals: corporate bonds and high-yield against stocks and Treasuries

- **Downing, Underwood, Xing (2009), "The Relative Informational Efficiency of Stocks and Bonds: An Intraday Analysis"**, *JFQA* 44(5):1081-1102. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/cup/jfinqa/v44y2009i05p1081-1102_99.html). Abstract only.
  - Transaction data for both markets. "Hourly stock returns lead bond returns for nonconvertible junk- and BBB-rated bonds", and for convertibles of all ratings. The predictable nonconvertible bonds are mostly of firms in distress. Bonds are less informationally efficient than stocks.
- **Haesen, Houweling, van Zundert (2017), "Momentum spillover from stocks to corporate bonds"**, *Journal of Banking & Finance* 79:28-41, doi 10.1016/j.jbankfin.2017.03.003. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jbfina/v79y2017icp28-41.html). Abstract only.
  - "Past winners in the equity market are future winners in the corporate bond market." The strategy carries large default-risk exposure and suffers drawdowns when markets switch from bear to bull. Ranking on firm-specific equity returns halves that exposure and doubles the Sharpe ratio.
- **Tolikas (2018)** (daily stock returns lead high-yield but not investment-grade bond returns) and **Hotchkiss and Ronen (2002)** (no lead in 55 high-yield bonds; joint reaction to news): search excerpts only, **UNVERIFIED**. They conflict.
- **PRACTITIONER:** CXO Advisory (LeCompte), "High-yield bond spread and stock market returns", 5 Jul 2022, [page](https://www.cxoadvisory.com/equity-premium/high-yield-bond-spread-and-stock-market-returns), opened. ICE BofA US High Yield OAS against SPY, end-1996 to mid-June 2022, daily and monthly. Spread levels and changes "show little power to predict next-month SPY returns". In-sample and descriptive.
- **Goyal-Welch-Zafirov (2024)**, via the [UCLA Anderson Review](https://anderson-review.ucla.edu/46-possible-stock-market-strategies-from-academics-get-a-retest) (opened): among five variables significant out of sample to December 2020 is **crdstd**, a credit-standards measure (a survey variable, not a market price). None of the five reliably beat buy-and-hold in the investment tests.
- **Fund launched:** none found.
- **Verdict:** "credit prices lead stocks" at daily to monthly horizons: **not supported** in what I opened (DEAD as a stated effect). "Stocks lead corporate bonds": **ALIVE** at hourly to monthly horizons, mostly in distressed and high-yield names. On the lab's ETFs (HYG or LQD against IEF, TLT or SPY): **untested** in any opened source.
- **State variables:** credit quality (junk and BBB, not investment grade); financial distress; bear-to-bull transitions (spillover drawdowns).

### 4. Treasury moves leading stock moves

- **Dobrev and Schaumburg (2015), "High-Frequency Cross-Market Trading in U.S. Treasury Markets"**, Federal Reserve Bank of New York, *Liberty Street Economics*, 19 Aug 2015, [page](https://libertystreeteconomics.newyorkfed.org/2015/08/high-frequency-cross-market-trading-in-us-treasury-markets), opened (Fed staff blog).
  - Millisecond data on 10-year notes (BrokerTec) and Treasury futures (CME), mainly October 2014.
  - Cash and futures each lead the other at times (spikes at −5 and +5 ms). Cross-market trading is up to 20% of cash activity on many days.
  - Between Treasuries and the E-mini: activity is "much lower", and "the E-mini market leads the cash Treasury market (+5 millisecond offset) but not vice versa".
  - A related conference paper by the same authors finds price discovery mainly in futures for both markets (snippet).
- **Earlier-file item:** a practitioner study finds a 13:00-13:30 SPY/QQQ/IWM half-hour effect only on Treasury-auction days (half-hour file). That is an event effect, not a price lead-lag.
- **Verdict: no supporting evidence found** for Treasury moves leading stock moves at minutes to days (UNVERIFIED as a negative). The one measured lead runs from equities to Treasuries, at milliseconds.
- **Data:** the lab's minute bars for TLT, IEF and SHY against SPY could measure lead-lag at one minute and up; Treasury futures (download) are where the papers say price discovery happens.

### 5. Return dispersion (across stocks or sectors)

- **Maio (2016), "Cross-sectional return dispersion and the equity premium"**, *Journal of Financial Markets* 29:87-109, doi 10.1016/j.finmar.2015.09.001. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/finmar/v29y2016icp87-109.html). Abstract only.
  - Stock return dispersion "consistently forecasts a decline in the excess market return" at multiple horizons, beats alternative predictors out of sample, and a trading strategy gives an economically significant certainty-equivalent gain. Stronger for big and growth stocks. Sample and frequency not on the page.
- **Stivers and Sun (2010), "Cross-Sectional Return Dispersion and Time Variation in Value and Momentum Premiums"**, *JFQA* 45(4):987-1014. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/cup/jfinqa/v45y2010i04p987-1014_00.html). Abstract only.
  - Recent dispersion is **positively** related to the subsequent value premium and **negatively** to the subsequent momentum premium, after macro controls. Dispersion may be a leading countercyclical state variable.
- **Garcia, Mantilla-García, Martellini**, "A Model-Free Measure of Aggregate Idiosyncratic Volatility and the Prediction of Market Returns" (CIRANO working paper 2013; a JFQA 2014 version is cited elsewhere). Snippet only, **UNVERIFIED**: cross-sectional variance strongly predicts aggregate market returns at the daily frequency. The sign is not confirmed on an opened page.
- **Earlier-file item:** Connolly and Stivers (2003): weekly index autocorrelation rises with unexpected dispersion; dispersion shocks cluster in macro-announcement weeks.
- **Verdict: CONTESTED** for use as a regime switch on ETFs. The stock-level predictive results are peer-reviewed and partly out of sample (Maio), but no test uses sector-fund dispersion, and the published effects point in different directions for different targets (market premium down, value up, momentum down, index autocorrelation up).
- **Data:** dispersion across the nine sector SPDRs can be computed from the lab's daily closes from late 1998 and from minute bars since 2016. Stock-level dispersion needs stock data.

---

## State variables in one place (what the opened literature says each one does)

| Variable | Strengthens | Weakens or reverses | Source |
|---|---|---|---|
| High realised volatility | Short-term reversal profits; intraday momentum (in-sample splits) | The market's reward per unit of risk (expected returns do not rise in proportion) | Nagel 2012; half-hour file; Moreira-Muir 2017 |
| High VIX | Reversal profits; later index returns (older studies) | Momentum (stronger in less volatile markets internationally) | Nagel 2012; Banerjee et al. 2007 (snippet); Goyal-Jegadeesh-Subrahmanyam 2025 |
| Volatility jumps | — | Liquidity-provision and reversal strategies (losses) | Drechsler-Moreira-Savov; Khandani-Lo (earlier file) |
| High investor sentiment | Volatility management of the market | — | Barroso-Detzel 2021 |
| Rising market | Momentum | — | Goyal-Jegadeesh-Subrahmanyam 2025 |
| High return dispersion | Value premium; weekly index autocorrelation | Market excess return; momentum premium | Stivers-Sun 2010; Connolly-Stivers 2003; Maio 2016 |
| Stock moves | Later corporate-bond moves (junk, BBB, distressed) | — | Downing et al. 2009; Haesen et al. 2017 |
| Credit spread level or change | — | No power for next-month SPY (practitioner) | CXO 2022 |

## Conflicting findings

- **Volatility management of the market:** Moreira-Muir and Barroso-Detzel (works, the latter only in high sentiment) against Cederburg et al. and Liu-Tang-Zhou (fails in real time; look-ahead).
- **VIX level:** positive prediction (Giot; Banerjee et al.; snippets) against little power alone (Johnson).
- **Stocks leading high-yield bonds:** Downing et al. and Tolikas (yes) against Hotchkiss and Ronen (no, joint reaction to news).
- **Dispersion:** lower future market returns (Maio) while the Garcia et al. sign is unconfirmed; dispersion raises value returns but lowers momentum returns (Stivers-Sun).

## Could not verify (open these before relying on them)

- Harvey et al. (2018) Sharpe and vol-of-vol figures (secondary snippets).
- Giot (2005) and Banerjee et al. (2007) findings (snippets; IDEAS has no abstract).
- Tolikas (2018) and Hotchkiss and Ronen (2002) (snippets).
- Garcia, Mantilla-García, Martellini: publication details and sign.
- Maio (2016) sample and frequency.
- The exact Moreira-Muir scaling constant and its full-sample calibration (described by Liu-Tang-Zhou via snippet).
- Whether any fund was launched to run market volatility targeting (not checked).
