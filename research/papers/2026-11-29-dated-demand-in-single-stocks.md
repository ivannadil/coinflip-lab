# Predictable demand on known dates in single stocks: dividend months and ex-days, dividend payments, S&P 500 additions and deletions, quarterly share changes, option expiration, month-end and quarter-end flows, December tax-loss selling, stock splits, and earnings dates (needs data)

_Compiled 2026-11-29 by the literature scout for league 4, question C. Sources were opened by the agent unless an item is marked UNVERIFIED or (snippet). These are leads, not recommendations. Re-open a source before relying on it, and add newer evidence below with a date. I did not open `research/reports/`, `research/audits/` or any price or backtest file._

**The question.** Someone is forced or paid to buy or sell particular stocks on dates the lab can compute in advance. Which of these flows still move prices in large US stocks since 2016? By how much, and which way do prices go afterwards? The lab trades the monthly top 200 S&P 500 members, long-only, holding from 30 minutes to about ten sessions, at a cost of about 1 basis point (bp) a side.

**What I could read.**
- No PDF rendered in this session (`pdftoppm` is not installed), so I read **no full texts**. "Opened" means an HTML abstract page, an index record (IDEAS, EconPapers), an author or journal page, or a practitioner page loaded. "Record only" means the page confirmed authors, year and title but showed no abstract.
- **(snippet)** means a search-engine excerpt only: UNVERIFIED.
- **PRACTITIONER** marks material that is not peer-reviewed: firm research, blogs, strategy databases.
- **The session's web-search budget ran out partway through.** After that I verified items only by opening their citation records directly and by following IDEAS "cited by" lists. Some leads were not chased; they are listed at the end.
- **Evidence tiers.** Every number taken from a source is T1 (published evidence). Event counts marked "my estimate" are T0. Arithmetic marked "my arithmetic" is mine.

**Already covered in other notes and not repeated here:**
- Market-wide dividend-payment pressure (Hartzmark-Solomon, AER 2025), the dividend-month premium's basic numbers (CXO summary), the S&P index effect's headline numbers, Carhart et al.'s "leaning for the tape", Duong-Meschke, the small-cap January effect and earnings-season items: `2026-11-29-scheduled-flows.md`, sections B, C, D, F and G.
- Etula et al.'s month-end "dash for cash" and the T+1 settlement shift: `2026-11-21-calendar-overnight-and-flow-effects.md` (entry 2) and `2026-11-29-payment-and-tax-calendars.md` (A1).
- Pinning, Ni-Pearson-Poteshman (2005), Ni et al. (2021), the SPY no-pinning preprint (Elms 2026) and the third-Friday morning settlement: `2026-11-29-options-pinning-and-dealer-gamma.md`. OPEX week at index level: the 2026-11-21 note, entry 6.
- Round numbers in stock prices (Bhattacharya-Holden-Jacobsen 2012): `2026-11-29-support-resistance-and-round-numbers.md`.

**Words used below.**
- **Ex-dividend date (ex-date):** the first day a buyer no longer receives the declared dividend. The price usually falls that morning. The **cum-day** is the last day before it.
- **Drop ratio:** the price fall from the cum-day close to the ex-day close, divided by the dividend. **Ex-day premium:** the part of the dividend that the price fall does not remove. A drop ratio of 0.8 leaves a premium of 20% of the dividend.
- **Predicted dividend month:** a month in which a stock is expected to go ex-dividend because it paid 3, 6, 9 or 12 months earlier (Hartzmark-Solomon's construction, as summarised in the scheduled-flows note).
- **Abnormal return:** a stock's return minus a benchmark (the market, or a factor model).
- **Effective date:** the day at whose close an index change takes effect. Index funds trade in that day's **closing auction**, the 4 p.m. single-price auction that sets the official close.
- **Migration:** a stock moving between the S&P 500 and the S&P MidCap 400.
- **OPEX:** monthly option expiration, the third Friday of the month (moved for holidays).
- **IVOL (idiosyncratic volatility):** the volatility of the part of a stock's return the market does not explain.
- **Deep in-the-money call:** a call option whose strike is far below the stock price, so it is almost sure to be exercised.

---

## What this means for league 4 (facts about the evidence, ranked by evidence, not by how a backtest might look)

**The direct answer.** Since 2016, in large US stocks, the only dated flows with measured price effects in what I read are these:
- Index events. The S&P 500 addition effect is under 1% and has reversed sign for stocks migrating from the S&P 400.
- Index share changes. Their effect is a fraction of a basis point.
- A month-end cycle in which institutions sell losing stocks for cash. It is a working paper with data to 2025.

The dividend effects have long, replicated histories, but **I found no US test after 2011**. Quarter-end "pumping" has been absent since 2011. The December and split effects are small-stock or old-sample effects.

**Candidates for the mechanism analyst, best evidence first.**

1. **Buying pressure before predicted ex-dividend dates (the dividend-month premium).**
   - Evidence: Hartzmark-Solomon (JFE 2013) report a long-short t-statistic of 16.2 (equal-weighted, 1927-2011). The value-weighted four-factor alpha is 0.24% a month (CXO summary of the 2011 draft). It is replicated in Germany (peer-reviewed), including after 2013 (snippet), and across many markets (a 2024 working paper; the sample of 44 markets, 1993-2018, is from a snippet). It failed in Japan (1991-2014). Per the 2013 abstract, prices rise before the ex-day and reverse after it.
   - Mechanism: many investors treat dividends as free income (Hartzmark-Solomon, JF 2019), and some mutual funds buy just before payouts to "juice" their yield (Harris-Hartzmark-Solomon, JFE 2015).
   - For the lab: the dates can be computed from its own daily bars. That gives about 560-640 events a year in the top 200 (my estimate, T0). The gross size is up to about 24 bp per event in value-weighted data from before 2010, against a 2 bp round trip. How much survives in the largest stocks since 2016 is unknown.
2. **The ex-day itself: the price falls by less than the dividend.**
   - Evidence: this has been documented since 1970. US events from 1999 to 2007 earned 10 bp market-adjusted from the cum-day close to the ex-day close, shrinking to 6 bp after the 2003 tax cut (Henry-Koski, JF 2017, via a CXO summary of the 2014 draft). Spreads then averaged 15 bp, against about 1 bp now. Institutions lost 6 bp after commissions; only skilled traders profited.
   - The evidence on why it exists, and on whether the 2003 tax cut changed it, conflicts.
   - I found no US numbers after 2007.
   - For the lab: the same roughly 600 events, with a one-night hold. It is a pre-tax effect, so a taxable owner would not keep all of it.
3. **Month-end cash selling of losing stocks (the "intramonth momentum cycle").**
   - Evidence: Nathan-Suominen-Tasa (SSRN 6426026, revised November 2026; working paper, read only through PRACTITIONER summaries) cover 1980-2025, value-weighted, and 19 developed markets.
   - Momentum profits concentrate in the six trading days ending four days before month-end. The bottom tenth of past losers falls by 7.2 bp a day in that window.
   - When US settlement moved to T+1 in May 2024, the selling moved one day later, as a settlement-driven flow should. The difference-in-differences estimate is +85.9 bp, t = 2.55 (from the 2026-11-21 note).
   - The documented leg is the losers' fall, which a long-only lab cannot take directly. No source I read sizes a winners-only leg or a rebound after the window.
   - About 240 stock-events a year per side (my estimate, T0). The lab tested a sector-fund version (H022, per the 52-week note). The published effect is a single-stock effect, which the brief allows on stocks.
4. **Selling pressure on and after option-expiration Friday.**
   - Cao-Chordia-Zhan (Management Science 2021): the usual positive Friday return of high-IVOL stocks is missing on the third Friday "because of selling pressure from stocks delivered at option expiration". Removing the third Friday and the following Monday cuts the monthly IVOL effect by at least 40%.
   - Chiang (JEF 2014): stocks with many deep in-the-money calls fall 0.8 percentage points on expiration day, then partly reverse.
   - Stivers-Sun (JBF 2013): large optionable stocks earned 0.45% a week in expiration weeks against 0.12% in other weeks (1996-2008, CXO summary). That timing effect is shared by every top-200 stock, so the random-stock twin would earn it too.
   - All three are peer-reviewed, but none has a re-test after publication. IVOL can be computed from the lab's bars; option open interest cannot.
   - About 480 stock-events a year if the top fifth by IVOL is used (my estimate, T0).
5. **S&P 500 deletions and additions at and after the effective date.**
   - The effect is under 1% in 2010-2020 (Greenwood-Sammon, JF 2025). In 2016-2020 the sign flipped for migrations: additions from the S&P 400 lost 2.48% and deletions to it gained 1.37% around the announcement (Vijh-Wang, FM 2022). The lab cannot date announcements.
   - Closing-auction price deviations revert "quickly and almost completely" (Bogousslavsky-Muravyev, JFM 2023).
   - Discretionary deletions beat additions by 22% over the next year (Arnott et al., FAJ 2023; the authors' firm sells a deletions index).
   - Very few such events fall inside the top 200: added stocks are not members before the effective date, and deleted stocks are usually the smallest members (my inference). Any rule must enter at or after the effective-day close, because the lab does not know when a change was announced.

**Not candidates, and why.**
- **Quarterly index share changes:** a 2% share change moves the close by about 0.15 bp and reverses by about 0.55 bp (Dimensional 2025, PRACTITIONER). That is far below 1 bp a side.
- **Quarter-end portfolio pumping:** +30 bp on the last day and −25 bp the next in 2000-2010. There is no evidence of it in 2011-2019 (Cui-Kolokolova, JCF 2025).
- **December tax-loss selling and the January rebound:** this is mainly a small-cap effect (Haug-Hirschey 2006). For large stocks I found only practitioner claims of fading.
- **Stock splits:** a handful of events a year. Post-split drift is measured over months from an announcement the lab cannot date, and it fades with each repeat split (Walker 2021), which is the mega-cap case.
- **Earnings dates, buyback blackouts and the end of employee trading blackouts:** they need earnings dates (Item 2.02 8-K filings on SEC EDGAR). Not drafted.

**Hazards that apply to every rule in this note.**
- **Dividends must be credited.** The lab's minute bars are raw prices, so the ex-day drop appears as an overnight loss unless the dividend is added back. The same applies to the twin's random picks. Whether the paper broker credits dividends is UNVERIFIED here.
- **Look-ahead on index dates.** The member list gives effective dates only. Trading before the effective date can use information that was not yet public.
- **Sizes against costs.** The best per-event sizes found for large stocks (6-24 bp) come from samples ending in 2007-2011. Across 204 anomalies, Chen-Velikov (JFQA 2023) put the average return net of costs, after publication and in the modern era, at 4 bp a month.

---

## 1. Timing reference and direction of the move

| Dated event | Who is forced or paid to trade | Date rule | Lab can compute? | Before the date | After the date | Latest size found | Evidence since 2016? |
|---|---|---|---|---|---|---|---|
| Predicted ex-dividend month | Dividend seekers and yield-juicing funds buy | Ex-date 3, 6, 9 or 12 months earlier | **Yes** (ex-dates from adjusted against raw daily closes) | Price rises into the ex-day (HS 2013) | Partial reversal after the ex-day / next month (HS 2013; Hameed et al. 2024) | 0.24%/month value-weighted alpha, 1927-2009 (CXO) | No US test; global working paper to 2018 (snippet) |
| Ex-day | Taxable holders sell before; short-term traders capture | The ex-date | **Yes** | — | Price falls by less than the dividend | 6-10 bp market-adjusted per event, 1999-2007 | None found |
| Dividend pay date | Holders reinvest, including dividend reinvestment plans | Pay date, usually weeks after the ex-date | **No** (needs pay dates) | — | Higher returns on and after the pay date (1962-1989) | Not on page | Only at market level, to 2020 |
| S&P 500 addition (effective) | Index funds buy at the close | Member-list effective date | **Yes** (effective date only) | Rise from announcement to effective date (old samples) | Reversion in the 2000s (Patel-Welch) | Under 1%, 2010-2020; migrations −2.48% at announcement, 2016-2020 | Yes |
| S&P 500 deletion (effective) | Index funds sell at the close | Same | **Yes** | Fall | Closing-auction deviations revert; deletions beat additions over a year | −0.6% (NBER draft) or "0.1%" (JF) in 2010-2020; migrations +1.37%, 2016-2020 | Yes |
| Quarterly share change | Index funds trade at the close | Third Friday of Mar/Jun/Sep/Dec | Date yes; size no | +0.15 bp per 2% increase | −0.55 bp by the next open | Sub-basis-point | Yes, 2019-2023 (PRACTITIONER) |
| Option-expiration week and Friday | Dealers unwind hedges; holders who exercise sell the delivered shares | Third Friday; the following Monday | **Yes** (dates); options data no | Expiration week strong in optionable large stocks | Weak week after; selling on the third Friday and Monday in high-IVOL stocks | 0.45% vs 0.12% a week (1996-2008); −0.8 pp on expiry for deep-ITM-call stocks | None found |
| Month-end cash window | Institutions raise cash, mostly by selling losers | About τ−9 to τ−4 (τ = last trading day); one day later since T+1 | **Yes** | Losers fall | Not sized in what I read | −7.2 bp/day for the loser tenth | Yes, to 2025 (working paper) |
| Last day of the quarter | Funds pump stocks they hold | Quarter-end close | **Yes** (date); holdings no | Rise into the close | Reverses next day | +30 / −25 bp, 2000-2010 | **None** in 2011-2019 |
| Late December | Individuals sell losers for tax | Last weeks of the year | **Yes** | Individual-heavy stocks lag | They lead in early January | Mainly small caps | Practitioner only |
| Split ex-date | New, less sophisticated buyers | Split ex-date | **Yes** (ex-date); announcement no | — | Positive ex-day return (anchoring); drift over months | Drift 8-9% a year, old samples | No mega-cap study found |
| End of trading blackout after earnings | Employees paid in stock sell | Days after earnings | **No** (needs earnings dates) | — | High stock-pay firms −117 bp over 4 days | Working paper 2022 | Needs data |

---

## 2. Per-topic entries

### 2.1 The dividend-month premium (buying before predicted ex-dates)

**Mechanism.** Investors who like dividends buy before the ex-date, because they treat the dividend as free income. Some mutual funds do the same to raise the dividends they report. The flow is predictable because firms keep their dividend calendars. It is not news-driven, because the date is known in advance.

**Papers opened.**
- **Hartzmark, S. M. and D. H. Solomon (2013), "The dividend month premium."** *JFE* 109(3):640-660, peer-reviewed, doi 10.1016/j.jfineco.2013.02.015. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:109:y:2013:i:3:p:640-660). Abstract only.
  - Firms earn positive abnormal returns in months when they are predicted to pay. These are high against other firms and against payers in non-dividend months, so risk is an unlikely explanation. The premium is "as large as the value premium, but less volatile".
  - **Key for timing:** liquidity and dividend-demand measures go with "larger price increases before the ex-day", when no news is released, "and with larger reversals afterward".
  - Mechanism claimed: price pressure from dividend-seeking investors.
- **Chen, A. Y. and T. Zimmermann, "Open Source Cross-Sectional Asset Pricing."** FEDS 2021-037; journal version 2022. [Fed page](https://www.federalreserve.gov/econres/feds/open-source-cross-sectional-asset-pricing.htm) (abstract) and the project's [signal list](https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv) (CSV, read).
  - The signal "DivSeason" (Hartzmark-Solomon) is in their reproduced set. The original paper's figures, per the list: sample **1927-2011**, long-short portfolio, **0.36% a month, t = 16.19**, equal-weighted, price above $5.
  - Across 161 clearly significant predictors, 98% of their reproductions have t above 1.96. I found **no DivSeason-specific post-publication number**.
- **Kreidl, F. and H. Scholz (2021), "Exploiting the dividend month premium: evidence from Germany."** *Journal of Asset Management* 22(4):253-266, peer-reviewed. [IDEAS](https://ideas.repec.org/a/pal/assmgt/v22y2021i4d10.1057_s41260-021-00215-3.html). Abstract only.
  - A robust premium, highest after positive dividend surprises. High returns between the announcement and the ex-date are the main driver. Simple strategies survive tracking error and costs.
  - (snippet) "similar results, even if we only consider the period after the publication of Hartzmark and Solomon (2013)".
- **Hameed, A., J. Xie and Y. Zhong (June 2024), "Preferences for dividends and stock returns around the world."** University of Macau FBA Working Paper 202405, not peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:boa:wpaper:202405). Abstract only.
  - Payers beat non-payers by about 0.58% a month after global and regional factors.
  - The premium comes from payers' returns **in ex-dividend months**, and it **partly reverses the next month**.
  - It does not vary with dividend tax rates. It is larger after market downturns, and it co-moves across countries whose ex-dates cluster in the same months.
  - (snippet) 44 markets, 1993-2018.
- **Ta, C. (2015), "Is There A Dividend Month Premium? Evidence From Japan."** *Review of Business and Economics Studies* 3(2):15-20, a minor journal. [IDEAS](https://ideas.repec.org/a/scn/00rbes/y2015i2p15-20.html). Abstract only.
  - 2,263 Japanese firms, January 1991 to October 2014: **no significant premium**. Payers had negative abnormal returns against non-payers.
- **Mechanism papers:**
  - **Hartzmark, S. M. and D. H. Solomon (2019), "The Dividend Disconnect."** *JF* 74(5):2153-2199, doi 10.1111/jofi.12785. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v74y2019i5p2153-2199.html). Abstract only. Investors, funds and analysts treat dividends as separate from price changes. "Demand for dividends is systematically higher in periods of low interest rates and poor market performance."
  - **Harris, L. E., S. M. Hartzmark and D. H. Solomon (2015), "Juicing the dividend yield."** *JFE* 116(3):433-451. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v116y2015i3p433-451.html). Abstract only. Some funds buy stocks before dividend payments. In 7.4% of fund-years, funds paid more than twice the dividends their holdings imply. This costs their investors 0.57-1.52% of assets a year. No price effect is given.
  - **Andres, C. and U. Hofbaur (2017), "Do what you did four quarters ago."** *Journal of Corporate Finance* 43:139-158. [IDEAS](https://ideas.repec.org/a/eee/corfin/v43y2017icp139-158.html). Abstract only. "Nearly 60% of all dividend increases" are announced in four-quarter cycles, so the dividend calendar is predictable and investors expect it.
- **From the scheduled-flows note (F1; CXO page opened there, PRACTITIONER):** for 1927-2009, expected payers returned 1.38% a month against 1.01% for others. The four-factor alpha is 0.41% a month equal-weighted and **0.24% value-weighted**. The premium is larger in less liquid and higher-yield stocks and in recessions. No costs were applied.
- (snippet) Alpha Architect gives 1.47% against 0.94% for the same comparison, from another draft. Ainsworth (undated) finds the premium in eleven developed markets.

**In large stocks.** The value-weighted alpha (0.24%) is about 60% of the equal-weighted one (0.41%), and the premium is larger in less liquid stocks. So the top 200 should show less than the headline. No large-cap-only figure was found.

**Conflicting evidence.** Japan shows no premium. The two practitioner summaries of different drafts give different monthly figures. There is no US test after 2011, so post-publication survival in the US is unknown.

**Verdict: ALIVE** in the original sample and in independent tests abroad. It is untested in the US after 2011 and in the largest stocks.

**Events a year in the top 200.** Most payers pay quarterly. If 70-80% of the top 200 pay, that is about 560-640 ex-dates a year (my estimate, T0; the lab can count them exactly).

**What the lab can and cannot measure.**
- Can measure: ex-dates and amounts from its daily bars; the predicted month from earlier ex-dates (four-quarter cycles make this reliable); the path into and out of the ex-date in minute bars.
- Cannot measure: declaration (announcement) dates, which is where the German premium starts; dividend surprises; who is buying.

**Gross edge per trade.** Up to about 24 bp per event if the value-weighted monthly alpha accrues in the days before the ex-date, as the abstracts suggest. That is my arithmetic on a 1927-2009 average, against a 2 bp round trip. The size in the largest stocks since 2016 is unknown.

**State variables.** Low interest rates and poor recent market returns raise dividend demand (HS 2019; Hameed et al.). Less liquid and higher-yield stocks and recessions show a larger premium (CXO summary). Positive dividend surprises matter in Germany. The lab has the 13-week T-bill rate and SPY returns, so the first two can be computed.

### 2.2 The ex-dividend day (the price falls by less than the dividend)

**Mechanism.**
- **Tax view (Elton-Gruber).** Taxable holders prefer to sell before the ex-date and collect the payout as a capital gain. The price drop then reflects the marginal holder's tax rates.
- **Short-term-trader view (Kalay).** Traders arbitrage the gap until costs bind.
- **Microstructure view (Frank-Jagannathan).** Trades cluster at the bid before the ex-date and at the ask after it, and tick sizes are discrete.
- **Sentiment view (Paudel et al.).** In both of the last two views, who must trade is a tax clientele or a dividend-capture trader.

**Papers opened.**
- **Elton, E. J. and M. J. Gruber (1970), "Marginal Stockholder Tax Rates and the Clientele Effect."** *Review of Economics and Statistics* 52(1):68-74, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:tpr:restat:v:52:y:1970:i:1:p:68-74). Record only. (snippet) The drop ratio averages about 0.8 in their data, per Paudel et al.'s related paper.
- **Kalay, A. (1982), "The Ex-Dividend Day Behavior of Stock Prices: A Re-Examination of the Clientele Effect."** *JF* 37(4):1059-1070. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v37y1982i4p1059-70.html). Record only. (snippet) Short-term traders bound the drop ratio, and it should be closer to 1 for higher-yield stocks.
- **Frank, M. and R. Jagannathan (1998), "Why do stock prices drop by less than the value of the dividend? Evidence from a country without taxes."** *JFE* 47(2):161-188. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v47y1998i2p161-188.html). Abstract only. In Hong Kong, with no dividend or capital-gains taxes, the average dividend was HK$0.12 and the average price drop HK$0.06 (1980-1993, snippet for the years). They explain this by microstructure.
- **Graham, J. R., R. Michaely and M. R. Roberts (2003), "Do Price Discreteness and Transactions Costs Affect Stock Returns? Comparing Ex-Dividend Pricing before and after Decimalization."** *JF* 58(6):2611-2636. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v58y2003i6p2611-2636.html). Abstract only. NYSE abnormal ex-day returns **rose** in the 1/16 and decimal eras against the 1/8 era. That is the opposite of what microstructure explanations predict. They also rose with the May 1997 capital-gains tax cut, as a tax story predicts.
- **Chetty, R., J. Rosenberg and E. Saez (2005), "The Effects of Taxes on Market Responses to Dividend Announcements and Payments: What Can We Learn from the 2003 Dividend Tax Cut?"** NBER w11452; book chapter 2007. [NBER](https://nber.org/papers/w11452). Abstract only. The ex-day premium rose from 2002 to 2004, but the link to tax rates is "very fragile" and depends on the sample. Large year-to-year swings make tax effects hard to detect.
- **Zhang, Y., K. A. Farrell and T. A. Brown (2008), "Ex-Dividend Day Price and Volume: The Case of 2003 Dividend Tax Cut."** *National Tax Journal* 61(1):105-127. [IDEAS](https://ideas.repec.org/a/ntj/journl/v61y2008i1p105-27.html). Abstract only. After the cut, the drop ratio rose (the premium fell), clienteles weakened, and abnormal ex-day volume in high-yield stocks fell.
- **Bali, R. and J. C. Francis (2016), "Ex day effects of the 2003 dividend tax cut."** *International Review of Economics & Finance* 41:11-22. [IDEAS](https://ideas.repec.org/a/eee/reveco/v41y2016icp11-22.html). Abstract only. There is no significant change in raw returns or drop ratios around the cut. Volatility and high-yield volume fell. One-week price patterns before and after support a microstructure reading.
- **Henry, T. R. and J. L. Koski (2017), "Ex-Dividend Profitability and Institutional Trading Skill."** *JF* 72(1):461-494, doi 10.1111/jofi.12472. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v72y2017i1p461-494.html) (record only). The numbers come from [CXO Advisory, 3 Apr 2014](https://www.cxoadvisory.com/?p=25092), a summary of the March 2014 draft (PRACTITIONER, opened).
  - **Data:** institutional trades with actual prices and commissions, 1999-2007, 24,741 ex-dividend events in 1,351 firms. Returns are value-weighted closing-price returns. The sample is split into three regimes at decimalization and the 2003 tax reform.
  - **Size:** the ex-day return is 17 bp raw and **10 bp market-adjusted**. Market-adjusted by regime: **20, 10 and 6 bp**.
  - **After costs:** institutions earned 11 bp before commissions and **−6 bp after**. Average spreads were 62, 31 and 15 bp by regime, and commissions 15, 15 and 9 bp. One standard deviation more execution skill adds 10 bp after commissions, and the top tenth beat the bottom tenth by 40 bp.
  - **Conclusion:** "highly skilled, low-cost traders" can exploit it. Dividend-capture trades are 6% of institutional buys but 15% of abnormal returns (snippet from the abstract).
- **Paudel, S., S. Silveri and M. Wu (2022), "Investor sentiment and asset prices: Evidence from the ex-day."** *JBF* 139:106492, doi 10.1016/j.jbankfin.2022.106492. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v139y2022ics0378426622000917.html). Abstract only. High sentiment cuts the ex-day price drop by about 8% of the dividend, more in sentiment-sensitive stocks. The sample period is not on the page.

**In large stocks.** The Henry-Koski figures are value-weighted, so they lean toward large stocks. Kalay's argument and the tax view both say higher-yield stocks have drop ratios closer to 1. Since 2016, penny spreads leave the microstructure explanation almost nothing to explain in the largest stocks. Any remaining premium would have to come from taxes or demand. That is my inference from Frank-Jagannathan and Graham et al.

**Conflicting evidence.**
- Microstructure (Hong Kong; Bali-Francis) against tax (Graham et al.'s decimal-era rise).
- After the 2003 cut, the premium rose (Chetty et al., fragile), fell (Zhang et al.) or did not change (Bali-Francis).

**After publication and since 2016.** The effect persisted through 2007 but shrank across regimes (20, 10, 6 bp). **I found no US measurement after 2007.**

**Verdict: WEAKENED.** It shrank as costs and tax gaps fell. After commissions it paid only skilled traders. There is no post-2007 US number.

**Events a year.** The same 560-640 ex-dates as 2.1 (my estimate, T0).

**What the lab can and cannot measure.**
- Can measure: the close-to-open and close-to-close total return across each ex-date. The dividend comes from the daily adjustment, and the timing from the minute bars.
- Cannot measure: taxes, clienteles, or whether the paper broker credits the dividend (UNVERIFIED).

**Gross edge per trade.** About 6-10 bp per one-night event in 1999-2007 (market-adjusted), against a 2 bp round trip. It scales with the dividend. With the premium at 20% of the dividend, a 40 bp quarterly dividend leaves about 8 bp (my arithmetic). It is pre-tax: a taxable owner would pay ordinary-income tax on a dividend held this briefly. That is a real-world caveat outside the lab's measurement.

**State variables.** Dividend yield (a higher yield gives a drop ratio nearer 1); the tax gap between dividends and capital gains (1997, 2003); tick size (decimalization in 2001); sentiment (Paudel et al.); execution skill (Henry-Koski).

### 2.3 Dividend payment dates (reinvestment into the paying stock)

**Mechanism.** On the pay date, holders in dividend reinvestment plans and brokerage reinvestment programs buy more of the same stock. Funds receive cash to reinvest. The pay date is announced weeks ahead.

**Papers opened.**
- **Ogden, J. P. (1994), "A Dividend Payment Effect in Stock Returns."** *Financial Review* 29(3):345-369, peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/finrev/v29y1994i3p345-69.html). Abstract only.
  - NYSE and AMEX stocks, July 1962 to December 1989. Excess returns are relatively high on quarterly pay dates and several days after.
  - Not explained by the January, monthly or dividend-yield anomalies. Larger for higher yields and for firms with reinvestment plans.
  - Mechanism: reinvestment into the paying firm's stock. No magnitudes on the page.
- **Hartzmark, S. M. and D. H. Solomon, "Predictable Price Pressure."** NBER w30688 (November 2022). [NBER](https://www.nber.org/papers/w30688). Abstract only. The published version is "Market-Wide Predictable Price Pressure", *AER* 115(9):3171-3213 (2025), [EconPapers](https://econpapers.repec.org/RePEc:aea:aecrev:v:115:y:2025:i:9:p:3171-3213).
  - The 2022 draft says predictable uninformed cash flows forecast "market and individual stock returns".
  - The published version is market-wide: the top quintile of payment days earns about four times the bottom, and the price multiplier is 1.9.
  - Details are in the scheduled-flows note F3. Its stock-level result is in 2.11 below.

**Verdict for single stocks: CONTESTED (untested since 1989).** The only stock-level evidence is Ogden's 1962-1989 sample. The modern evidence is market-wide, and the reinvested money may go to the market as a whole rather than to the payer.

**Events a year.** The same roughly 600 as above (my estimate, T0).

**What the lab can and cannot measure.** It cannot date pay dates: they are not in price bars. Pay dates would come from a corporate-actions feed or company announcements. Whether the lab's data vendor's feed carries them is UNVERIFIED, and a new source needs the owner's yes. **Needs data.**

**Gross edge per trade.** Not sized in what I read.

### 2.4 S&P 500 additions and deletions, around and after the effective date

**Mechanism.** Index funds must hold the new list at the effective-day close. They buy additions and sell deletions in the closing auction. The size is the indexed share of each stock's float. Arbitrageurs and active funds take the other side. In recent years most changes pair a 500 addition with a 400 deletion (migrations), so the forced flows partly offset.

**Papers opened.**
- **Chen, H., G. Noronha and V. Singal (2004), "The Price Response to S&P 500 Index Additions and Deletions: Evidence of Asymmetry and a New Explanation."** *JF* 59(4):1901-1930, doi 10.1111/j.1540-6261.2004.00683.x. [UCF repository](https://stars.library.ucf.edu/scopus2000/5545). Abstract only. Additions show a permanent price rise and deletions no permanent fall. Explanation: changes in investor awareness.
- **Petajisto, A. (2011), "The index premium and its hidden cost for index funds."** *Journal of Empirical Finance* 18(2):271-288. [IDEAS](https://ideas.repec.org/a/eee/empfin/v18y2011i2p271-288.html). Abstract only.
  - 1990-2005, from announcement to effective date: S&P 500 additions **+8.8%**, deletions **−15.1%**.
  - The premia peaked in 2000 and declined after. Demand is more elastic for larger firms.
  - Cost to index funds: at least 21-28 bp a year for the S&P 500.
- **Patel, N. and I. Welch (2017), "Extended Stock Returns in Response to S&P 500 Index Changes."** *Review of Asset Pricing Studies* 7(2):172-208. [IDEAS](https://ideas.repec.org/a/oup/rasset/v7y2017i2p172-208..html). Abstract only. 1979-2015. "Solid evidence for reversion appears in the 2000s." Stocks no longer see permanent shifts in demand when added or removed.
- **Vijh, A. M. and J. Wang (2022), "Negative returns on addition to the S&P 500 index and positive returns on deletion? New evidence on the attractiveness of S&P 500 versus S&P 400 indexes."** *Financial Management* 51(4):1127-1164, doi 10.1111/fima.12391. [IDEAS](https://ideas.repec.org/a/bla/finmgt/v51y2022i4p1127-1164.html) and [Tippie news](https://tippie.uiowa.edu/node/4361). Abstract only.
  - **2016-2020:** "upward additions" from the S&P 400 had a 3-day announcement excess return of **−2.48%**. "Downward deletions" to the S&P 400 had **+1.37%**.
  - Explanation: rising institutional, mostly active, ownership of S&P 400 stocks.
- **Kumar, R., E. R. Lawrence, A. Prakash and I. M. Rodriguez (2023), "Additions to and deletions from the S&P 500 index: A resolution to the asymmetric price response puzzle."** *JBF* 154:106976. [Repository](https://commons.emich.edu/fac_sch2023/117). Abstract only. With a different abnormal-return method and outlier correction, both true additions and true deletions show **permanent** effects, once moves between S&P indices are separated out.
- **Arnott, R. D., C. Brightman, V. Kalesnik and L. Wu (2023), "Earning Alpha by Avoiding the Index Rebalancing Crowd."** *Financial Analysts Journal* 79(2), doi 10.1080/0015198X.2023.2173506, peer-reviewed. The authors work at Research Affiliates. [CFA page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2023/earning-alpha-by-avoiding-the-index-rebalancing-crowd). Abstract only.
  - In the year after a change, discretionary deletions beat additions by **22%** on average.
  - Trading ahead of index funds, or delaying by 3-12 months, adds up to 23 bp a year to the index.
  - (snippet) The firm sells a deletions-based index (ticker NIXT). Its 2024 note concedes deletions did not beat the Nasdaq-100, S&P 500 or Russell 1000 over the last decade.
- **Greenwood, R. and M. Sammon (2025), "The Disappearing Index Effect."** *JF* 80(2):657-698, doi 10.1111/jofi.13410. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v80y2025i2p657-698.html) and [NBER w30748](https://www.nber.org/papers/w30748). Abstracts only.
  - Additions: 3.4% (1980s), 7.6% (1990s; 7.4% in the JF version), **0.8%** (2010-2020).
  - Deletions in 2010-2020: **−0.6%** in the NBER draft, but "only 0.1%" in the JF abstract (sign not given).
  - (snippet) Migrations rose from about 40% of additions in the 1990s to over 80%. Front-running played a limited role. Lower trading costs do not explain the decline. More liquidity around events does.
- **Bogousslavsky, V. and D. Muravyev (2023), "Who trades at the close? Implications for price discovery and liquidity."** *Journal of Financial Markets* 66:100852. [IDEAS](https://ideas.repec.org/a/eee/finmar/v66y2023ics1386418123000502.html). Abstract only.
  - Closing auctions were 7.5% of daily volume in 2018, up from 3.1% in 2010. The closing price usually equals the pre-close bid or ask.
  - Auction price deviations "revert quickly and almost completely". S&P 500 additions raise auction-to-intraday volume, and it stays higher.

**In large stocks.** Petajisto finds demand more elastic for larger firms, so the effect is smaller in big stocks. Most changes now involve mid-caps moving between the 400 and the 500.

**Conflicting evidence.** Permanent effect for additions only (Chen et al.), for both (Kumar et al.), or reversion for both (Patel-Welch). The deletion return for 2010-2020 differs between the two Greenwood-Sammon versions. The migration sign flipped in 2016-2020 (Vijh-Wang).

**Since 2016.** Small or reversed effects around announcements, and quick reversal of closing-auction pressure. There is no opened measurement of the effective-day-to-next-days return since 2016.

**Fund launched.** A deletions-index ETF (NIXT, snippet only, UNVERIFIED).

**Verdict: WEAKENED.** The effect is under 1% in 2010-2020 and of reversed sign for migrations in 2016-2020. Long-horizon deletion outperformance is reported by a firm with a product.

**Events a year in the top 200.** Few. The universe is chosen at the start of each month from members, so a stock added mid-month is not in that month's list. Deleted stocks are usually the smallest members (my inference, T0). The lab can count these from its member list.

**What the lab can and cannot measure.**
- Can measure: effective dates; the effective-day close; the next days.
- Cannot measure: announcement dates, so any entry before the effective close is a look-ahead risk. It also cannot tell migrations from other changes, because S&P 400 membership is not in the lab's data.

**Gross edge per trade.** Under 1% per event in 2010-2020 around the event window. The after-effective-date part is not sized in what I read.

**State variables.** Migration against direct addition (Vijh-Wang; Greenwood-Sammon); institutional ownership of mid-caps (Vijh-Wang); liquidity around events (Greenwood-Sammon); the size of the closing auction (Bogousslavsky-Muravyev).

### 2.5 Quarterly index share changes and rebalance days (third Fridays of March, June, September, December)

**Mechanism.** Index providers update share counts and float factors each quarter, and index funds trade the differences at the close.

**Papers opened.**
- **Liu, J. and T. Roberts (Dimensional, 29 Aug 2025), "Another Hidden Cost for Index Funds: Index Share Changes."** PRACTITIONER, from an index-fund manager. [Page](https://www.dimensional.com/us-en/insights/another-hidden-cost-for-index-funds-index-share-changes) (full page).
  - **Data:** 10 US indices, 2019-2023, excluding mergers, spin-offs and splits.
  - **Size of changes:** the median absolute share change is under 1% for S&P and CRSP indices and about 2% for Russell. Closing-auction volume on rebalance days is 8-27 times the prior 30-day median.
  - **Price effect:** a 2% share increase goes with about **+0.15 bp** into the close and **−0.55 bp** by the next open. A 2% decrease shows the mirror image.
  - **Largest example:** Tesla, 16 Sep 2022: share count up about 5%, auction volume 17-fold, +4 bp into the close, about −3.5 bp by the next open.
  - S&P 500 cumulative reversal, 2019-2023: 0.33 bp.

**Verdict: ALIVE but untradeable.** The effect is real and measured since 2019, but it is a fraction of a basis point, against 1 bp a side.

**Events a year.** 4 dates, many stocks each.

**What the lab can measure.** The dates, and the close-to-open path. It cannot measure the share-change sizes (S&P data).

**Gross edge per trade.** Well under 1 bp. **Does not clear costs.**

### 2.6 Monthly option expiration in single stocks

**Mechanism.**
- Option dealers who are short stock as a hedge buy it back as expiry nears (Stivers-Sun).
- Holders who exercise in-the-money calls receive shares and sell them on the Friday or the following Monday (Chiang; Cao-Chordia-Zhan).
- Dealers' hedge rebalancing pulls closes toward strikes (Ni-Pearson-Poteshman; options note).

**Papers opened.**
- **Stivers, C. and L. Sun (2013), "Returns and option activity over the option-expiration week for S&P 100 stocks."** *JBF* 37(11):4226-4240, doi 10.1016/j.jbankfin.2013.07.030. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v37y2013i11p4226-4240.html). Abstract only.
  - Expiration-week returns "tend to be high" against less option-active stocks, against the same stocks' other weeks, and in alphas. Fourth-Friday weeks "underperform modestly".
  - Explanations: dealers reduce short-stock hedges; implied volatility falls over the week.
  - **Numbers from PRACTITIONER summaries.** [CXO, 26 Mar 2010](https://cxoadvisory.com/calendar-effects/option-expiration-week-stock-return-drill-down), of the March 2010 draft:
    - 28 large-cap optionable stocks, 1996-2008.
    - Expiration weeks average **0.45% against 0.12%** for other weeks. The week after averages **−0.03% against 0.18%**.
    - Weeks with the highest option-to-stock volume: 0.83%.
    - The S&P 500 shows the pattern in 1983-2008 but not before 1983. Small caps do not show it.
  - [Quantpedia](https://quantpedia.com/strategies/option-expiration-week-effect): split-half spreads of 67.9 and 70.7 bp. No costs and no post-publication results.
- **Chiang, C.-H. (2014), "Stock returns on option expiration dates: Price impact of liquidity trading."** *JEF* 28:273-290, doi 10.1016/j.jempfin.2014.03.003. [IDEAS](https://ideas.repec.org/a/eee/empfin/v28y2014icp273-290.html). Abstract only. Stocks with many deep in-the-money calls drop **0.8 percentage points** on expiration dates, followed by a short-term reversal. The cause is exercisers selling the shares they receive. The sample period is not on the page.
- **Cao, J., T. Chordia and X. Zhan (2021), "The Calendar Effects of the Idiosyncratic Volatility Puzzle: A Tale of Two Days?"** *Management Science* 67(12):7866-7887, doi 10.1287/mnsc.2020.3803. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v67y2021i12p7866-7887.html). Abstract only.
  - The negative IVOL-return relation is concentrated in the third week of the month. It is negative on Mondays and positive on Fridays, but the positive Friday effect is missing on the third Friday "because of selling pressure from stocks delivered at option expiration".
  - Removing the third Friday and the following Monday cuts the monthly IVOL effect by **at least 40%**.
  - (snippet) Retail traders drive the selling. No magnitudes or sample period on the page.
- **Ni, Pearson and Poteshman (2005)** *JFE* 78(1):49-87. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v78y2005i1p49-87.html), record only. **Ni, Pearson, Poteshman and White (2021)** *RFS* 34(4). See the options note: closes cluster at strikes, with returns shifted by at least 16.5 bp per expiration.
- (snippet, UNVERIFIED) An undated working paper on 93 stocks with weekly options since 2010 finds pinning not significant on weekly expirations but still present on monthly ones. A 2025 working paper (Garcia-Ares and Muravyev) finds option order-flow imbalances on the third Friday and especially the following Monday, from covered-call rollovers. It concerns option returns, not stocks.

**In large stocks.** Stivers-Sun is about S&P 100 stocks: the effect lives in large, option-active stocks. Cao-Chordia-Zhan's universe is not on the page.

**Conflicting evidence.** At index level, the lab rejected OPEX week. A preprint finds no pinning in SPY in 2016-2025 (options note). Weekly options may have spread or diluted the monthly effect (snippet).

**Since 2016.** **None found** for single stocks.

**Verdict: CONTESTED.** There are three peer-reviewed in-sample results with a clear mechanism, but no re-test after publication, a changed options market (weeklies, 0DTE), and a rejected index-level version.

**Events a year.** 12 monthly expirations. If the top fifth by IVOL is taken, about 480 stock-events a year (my estimate, T0).

**What the lab can and cannot measure.**
- Can measure: third Fridays and the following Mondays (holiday-shifted by the exchange calendar); IVOL from daily bars; intraday paths.
- Cannot measure: open interest, deep in-the-money call positions, or the option-to-stock volume ratio. These need OCC or Cboe data.

**Gross edge per trade.**
- Stivers-Sun's 0.33% a week extra (1996-2008) is a timing effect the random twin shares, so it is not an edge against the twin.
- Chiang's −0.8 pp needs options data.
- Cao-Chordia-Zhan's size is not on the page.

**State variables.** IVOL; deep in-the-money call open interest; the option-to-stock volume ratio; monthly against weekly expirations; the retail share of trading (snippet).

### 2.7 Month-end cash needs in single stocks (dash for cash; the intramonth momentum cycle)

**Mechanism.** Pension, wage and fund payments fall at the turn of the month. Institutions sell holdings a few days before month-end, timed by the settlement lag, and buy back in the new month (Etula et al., covered elsewhere). At the stock level they sell their "most dispensable" holdings, disproportionately losers.

**Papers opened.**
- **Nathan, D. R., M. Suominen and J. Tasa, "The Intramonth Momentum Cycle."** SSRN 6426026, working paper. A revised version was posted 6 Nov 2026 per [the author's page](https://danielrnathan.com/) (opened); SSRN returned 403. Numbers come from PRACTITIONER summaries: [Quantpedia](https://quantpedia.com/sectoral-intramonth-momentum-cycle/) (opened) and [The Idea Farm](https://theideafarm.com/?p=9652) (opened).
  - **Data:** US stocks, 1980-2025, value-weighted winners-minus-losers portfolios.
  - Momentum returns concentrate "in just six trading days per month, ending four trading days before month-end". Holding only those days turns $1 into $18.78, against $2.37 for the rest of the month. Those days carry 77% of the cumulative return in 29% of trading days.
  - The bottom-tenth losers underperform by **7.2 bp a day** in the window. The pattern is driven by losers, not winners.
  - The same pattern appears in 19 developed markets.
  - (snippet, Alpha Architect) Crash risk concentrates near the start of the month.
  - **T+1 test** (from the 2026-11-21 note, which cites the internet appendix): after May 2024, loser selling moved from τ−4 to τ−3. The difference-in-differences estimate is +85.9 bp (t = 2.55), and placebo days show nothing.
- Etula et al. (*RFS* 2020): see the payment-and-tax note A1. Per the 2014 draft (secondary summary), reversals are stronger where mutual-fund ownership is large.

**In large stocks.** The portfolios are value-weighted, so large stocks dominate. A top-200-only result was not seen.

**Conflicting evidence.** At index level the turn-of-month effect has faded since 2001 (Han-Han-Tian 2025, 11-21 note). This paper says the mechanism lives in the cross-section.

**Since 2016.** It is in the sample to 2025. The T+1 shift is an out-of-sample check of the mechanism, not of the return.

**Verdict: ALIVE in sample.** It is an unpublished working paper read only through summaries, but its data run to 2025 and it includes a natural experiment that moved the effect as predicted.

**Events a year.** 12 windows. Taking the top or bottom tenth of the top 200 gives about 240 stock-events a year per side (my estimate, T0).

**What the lab can and cannot measure.**
- Can measure: past returns and month-end dates; the T+1 switch date (28 May 2024, SEC press release in the who-profits note); minute paths.
- Cannot measure: mutual-fund ownership (13F or N-PORT data); who sells.

**Gross edge per trade.** On the short side, about −43 bp over six days for the losers (my arithmetic: 7.2 bp × 6). A long-only lab cannot take that directly. The winner side and any rebound after the window are **not sized** in what I read.

**State variables.** The settlement lag (T+2 until 27 May 2024, T+1 after), the loser decile, mutual-fund ownership, and the month-end against quarter-end cash need.

### 2.8 Quarter-end window dressing and portfolio pumping

**Mechanism.** Funds that report quarterly returns and holdings buy stocks they already hold in the last minutes of the quarter (pumping), or buy recent winners and sell losers before the report (window dressing).

**Papers opened.**
- **Ben-David, I., F. Franzoni, A. Landier and R. Moussawi (2013), "Do Hedge Funds Manipulate Stock Prices?"** *JF* 68(6):2383-2434. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:68:y:2013:i:6:p:2383-2434). Abstract only.
  - Stocks in the top quartile of hedge-fund holdings earn **+0.30%** on the last day of the quarter and **−0.25%** the next day. Much of it comes in the last minutes.
  - It is stronger for funds with ranking incentives.
- **Cui, X. and O. Kolokolova (2025), "Do hedge funds still manipulate stock prices?"** *Journal of Corporate Finance* 92:102765, peer-reviewed. [Lancaster EPrints](https://eprints.lancs.ac.uk/id/eprint/228283). Abstract only.
  - The pumping pattern is confirmed for 2000-2010. There is **no evidence in 2011-2019**.
  - Fund flows no longer respond to quarter-end returns. SEC litigation and press coverage deterred it.
- **Hu, G., R. D. McLean, J. Pontiff and Q. Wang (2014), "The Year-End Trading Activities of Institutional Investors: Evidence from Daily Trades."** *RFS* 27(5):1593-1614. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v27y2014i5p1593-1614..html) and the [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2014/12/the-year-end-trading-activities-of-institutional-investors-evidence-from-daily-trades-digest-s). Abstract and digest.
  - Abel Noser institutional trades, 1999-2010.
  - Year-end price inflation comes from institutions **not selling**, not from buying more. They tend to buy stocks in which they already hold large positions.
  - **No window dressing** at year-end or quarter-end.
- **Gormley, T. A., Z. Kaplan and A. Verma (2022), "More informative disclosures, less informative prices? Portfolio and price formation around quarter-ends."** *JFE* 146(2):665-688. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v146y2022i2p665-688.html). Abstract only.
  - Funds speed up trades that complete positions before quarter-end and delay new positions until after it.
  - Price informativeness and commissions fall at quarter-end. No return sizes on the page.
- (snippet) **Agarwal, Gay and Ling (2014)**, *RFS* 27(11):3133-3170: window dressers are poor performers; 2,623 funds, 1998-2008.

**Verdict: DEAD** for pumping since 2011. Window dressing is not found in daily institutional trades.

**Events a year.** 4. **The lab** can date quarter-ends but has no holdings data (13F). **Gross edge:** none since 2011.

### 2.9 December tax-loss selling and January rebounds in large stocks

**Mechanism.** Taxable individuals sell losing stocks in December to realise losses, then buy back in January.

**Papers opened.**
- **Sias, R. W. and L. T. Starks (1997), "Institutions and individuals at the turn-of-the-year."** *JF* 52(4):1543-1562. [University of Arizona page](https://experts.arizona.edu/en/publications/institutions-and-individuals-at-the-turn-of-the-year/). Abstract only. After controlling for size, stocks with more individual interest **underperform** institution-heavy stocks in late December and **outperform** them in early January, for prior winners and losers alike. This is most consistent with tax-loss selling.
- **Starks, L. T., L. Yong and L. Zheng (2006), "Tax-Loss Selling and the January Effect: Evidence from Municipal Bond Closed-End Funds."** *JF* 61(6):3049-3067. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v61y2006i6p3049-3067.html). Abstract only. Funds held mostly by individuals show a January effect that their assets do not. Tax-loss selling "largely" explains it, and more so at brokerage-affiliated funds.
- **Haug, M. and M. Hirschey (2006), "The January Effect."** *FAJ* 62(5):78-88. [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v62y2006i5p78-88.html). Abstract only. The effect is "primarily a small-cap phenomenon". It was not removed by the 1986 Tax Reform Act. Momentum stocks show a negative January effect.
- **Grinblatt, M. and T. J. Moskowitz (2004)**, *JFE* 71(3):541-579, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v71y2004i3p541-579.html): record only, no abstract.
- **Scheduled-flows note D2** (PRACTITIONER): small or non-existent in 2000-2023.

**Verdict for large stocks: WEAKENED.** It is documented mainly in small caps, in samples ending by 2004. Large-cap evidence after 2000 is practitioner-only.

**Events a year.** One window, perhaps 20-40 year-to-date losers in the top 200 (my estimate, T0).

**What the lab can and cannot measure.** It can measure past returns and dates. It cannot measure who holds the stock or their tax status. **New for paper trading:** from 2026 the Russell US indexes also reconstitute in December, effective after the close on 11 Dec 2026 (scheduled-flows note B1). That puts a second dated flow inside the tax-loss window.

**Gross edge per trade.** Not sized for large stocks.

### 2.10 Stock splits in large stocks

**Mechanism.** Splits lower the share price. Less sophisticated buyers then trade more (Dhar-Goetzmann-Zhu). The split also signals management's confidence, and the market underreacts to it (Ikenberry et al.).

**Papers opened.**
- **Ikenberry, D. L., G. Rankine and E. K. Stice (1996), "What Do Stock Splits Really Signal?"** *JFQA* 31(3):357-375. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v31y1996i03p357-375_00.html). Abstract only.
  - 1,275 two-for-one splits. Announcement return **+3.38%**. Post-split excess returns **+7.93%** in year one and **+12.15%** over three years.
  - The drift is inversely related to the pre-split run-up, so it is not momentum.
- **Ikenberry, D. L. and S. Ramnath (2002), "Underreaction to Self-Selected News Events: The Case of Stock Splits."** *RFS* 15(2):489-526. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v15y2002i2p489-526.html). Abstract only. A drift of **9%** in the year after the announcement, in recent cases. It is not a benchmark artefact.
- **Dhar, R., W. Goetzmann and N. Zhu, "The Impact of Clientele Changes: Evidence from Stock Splits."** Yale SOM working paper ysm369 (2004, revised 2009). [IDEAS](https://ideas.repec.org/p/ysm/somwrk/ysm369.html). Abstract only. After splits, less sophisticated investors buy more and professionals buy less. Serial correlation and co-movement rise, and the new buyers explain part of the drift.
- **Minnick, K. and K. Raman (2014), "Why are Stock Splits Declining?"** *Financial Management* 43(1):29-60. [IDEAS](https://ideas.repec.org/a/bla/finmgt/v43y2014i1p29-60.html). Abstract only. The share of firms splitting fell from 23% (1982) to under 1% (2009).
- **Chan, K., F. Li and T.-C. Lin (2019), "Earnings management and post-split drift."** *JBF* 101:136-146. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v101y2019icp136-146.html). Abstract only. The drift is **concentrated in the first three months**, tied to earnings management, and partly reverses later.
- **Chang, E. C., T.-C. Lin, Y. Luo and J. Ren (2019), "Ex-Day Returns of Stock Distributions: An Anchoring Explanation."** *Management Science* 65(3):1076-1095. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v65y2019i3p1076-1095.html). Abstract only. Ex-day returns rise with the split factor because investors anchor on the cum-day price. This holds before and after decimalization. It is weaker for stocks traded by experienced investors.
- **Walker, S. (2021), "Post-split underreaction: The importance of prior split history."** *IRFA* 78:101945. [IDEAS](https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002660.html). Abstract only. The first three splits show underreaction. It **fades with each later split**.
- **Li, F., J.-C. Lin, T.-C. Lin and L. Shang (2023), "Behavioral bias, distorted stock prices, and stock splits."** *JBF* 154:106939. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v154y2023ics0378426623001449.html). Abstract only. Firms split near their 52-week highs, and the post-split drift is more positive.
- **Perez, M. F., A. Shkilko, N. Tang and P. van Nes (2025), "Stock split signalling: Evidence from short interest."** *JBF* 172:107394. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v172y2025ics0378426625000159.html). Abstract only. Short interest falls after split announcements. They say return-based tests give conflicting results.
- **Grinblatt, Masulis and Titman (1984)**, *JFE* 13(4):461-490, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v13y1984i4p461-490.html): record only.

**Conflicting evidence.** The drift is real (Ikenberry et al.), short-lived and partly earnings management (Chan et al.), or fading for repeat splitters (Walker). Perez et al. call return tests unreliable. I did not open Byun-Rozeff (2003) or Boehme-Danielsen (2007), the usual critiques (UNVERIFIED).

**Since 2016.** **No study of the 2020s mega-cap splits found.** The search budget ran out before a dedicated search.

**Verdict: WEAKENED** for large stocks. They are repeat splitters, the drift is measured from an announcement the lab cannot date, and it lasts months.

**Events a year.** A handful in the top 200 (my inference, T0); the lab can count them from its split dates.

**What the lab can and cannot measure.** It can measure split ex-dates and ratios, and the ex-day and following days in minute bars. It cannot measure announcement dates or split history before 2016.

**Gross edge per trade.** Not sized at a horizon of ten sessions or less.

### 2.11 Earnings-related dates (needs data; not drafted)

- **Earnings-announcement premium** (scheduled-flows note G2-G4: Savor-Wilson 2016, Frazzini-Lamont 2007, Barber et al. 2013). It is large in sample and attention-driven.
- **End of employee trading blackouts.** Hartzmark-Solomon's 2022 draft ([NBER w30688](https://www.nber.org/papers/w30688), abstract): "High stock expense firms have lower returns from selling pressure after blackout periods, by 117 b.p. in four days."
  - The page does not define the terms. My reading, an inference: firms that pay employees a lot in stock see employee selling when the post-earnings trading window opens.
  - The result is not in the published AER version's abstract.
- **Buyback blackout windows.** (snippet) Dittmann, Li, Obernberger and Zheng (ECGI working paper 909/2023): the earnings calendar and blackout periods drive the timing of both buybacks and equity pay.
- **Free source for the dates.** SEC EDGAR Form 8-K filings under **"Item 2.02 Results of Operations and Financial Condition"**. The item title is confirmed on the [SEC's Form 8-K interpretations page](https://www.sec.gov/rules-regulations/staff-guidance/compliance-disclosure-interpretations/exchange-act-form-8-k) (updated 21 Oct 2026). Using filing timestamps as event dates is my inference about method. A new source needs the owner's yes.
- **Events a year:** about 800 (4 × about 200, my estimate, T0). **Verdict: not judged (needs data).**

### 2.12 Context: what survives publication

- **Chen, A. Y. and M. Velikov (2023), "Zeroing In on the Expected Returns of Anomalies."** *JFQA* 58(3):968-1004, doi 10.1017/S0022109022000874. [Cambridge](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/zeroing-in-on-the-expected-returns-of-anomalies/945133D5A3ECEEAF466AEE91551FD225). Abstract only.
  - 204 anomalies, net of effective spreads, post-publication effects and the modern trading era (from the early 2000s): the average expected return is "a measly 4 bps per month". The strongest anomalies give at best about 10 bp after a data-mining control.
  - This is the base rate any dated-demand candidate here should be judged against.

---

## 3. Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication | Fund launched |
|---|---|---|---|---|
| Dividend-month premium | 1927-2011 (HS) | Germany to about 2020 (snippet); global to 2018 (working paper, snippet); Japan 1991-2014: none | US: no test found | None found |
| Ex-day premium | From 1970 onward | Shrinking across 1999-2007 regimes (20, 10, 6 bp) | No US number after 2007 | None found (not searched) |
| Pay-date reinvestment (stock level) | 1962-1989 | — | Market-level version published 2025 | None found |
| S&P index effect | 1990-2005 (Petajisto) | Under 1% in 2010-2020; sign flipped for migrations 2016-2020 | Greenwood-Sammon published 2025 | Deletions ETF (NIXT, snippet) |
| Index share changes | 2019-2023 | — | Practitioner, 2025 | — |
| Option-expiration week (S&P 100) | 1996-2008 | Nothing found | Nothing found | None found |
| Expiration-day selling (deep ITM calls; high IVOL) | Not on pages | Nothing found | Nothing found | None found |
| Month-end loser selling | 1980-2025 | T+1 shift 2024-2025 matches the mechanism | Not yet published | None |
| Quarter-end pumping | About 2000-2010 | **None 2011-2019** | Gone | None |
| December tax-loss (large caps) | To 2004 (Haug-Hirschey) | Practitioner: faded 2000-2023 | — | None found |
| Post-split drift | Pre-2000 samples | Short-lived; fades for repeat splitters | No mega-cap study found | None found |

## 4. Conflicting findings

- **Dividend-month premium:** robust in the US to 2011, in Germany and in a global working paper, but absent in Japan (1991-2014). Two practitioner summaries of different drafts give different monthly returns (1.38% against 1.01%, and 1.47% against 0.94%).
- **Why the ex-day premium exists:** microstructure (Frank-Jagannathan; Bali-Francis) against taxes (Graham et al.: the premium rose after decimalization and after the 1997 tax cut).
- **The ex-day premium after the 2003 tax cut:** it rose (Chetty et al., called fragile), fell (Zhang et al.) or did not change (Bali-Francis).
- **Are index effects permanent?** For additions only (Chen et al. 2004), for both (Kumar et al. 2023), or neither, with reversion in the 2000s (Patel-Welch 2017).
- **Deletions in 2010-2020:** −0.6% (Greenwood-Sammon NBER draft) against "0.1%" (the same authors' JF abstract).
- **Migrations, 2016-2020:** the classic signs reversed (Vijh-Wang).
- **Option expiration:** high expiration-week returns in optionable large stocks (Stivers-Sun) against expiration-day selling in some of the same stocks (Chiang; Cao-Chordia-Zhan). These may be different days of the same week. At index level the lab's OPEX test failed, and a preprint finds no pinning in SPY 2016-2025.
- **Year-end:** pumping by not selling (Hu et al.) against active buying in the last minutes (Ben-David et al., to 2010), and neither for hedge funds after 2011 (Cui-Kolokolova).
- **Splits:** a long drift (Ikenberry et al.) against a short-lived drift tied to earnings management (Chan et al.), and Perez et al.'s view that return tests are unreliable.

## 5. Verdicts (one line each)

- **Dividend-month premium: ALIVE.** Peer-reviewed with t = 16 in 1927-2011 and replicated abroad, but untested in US data after 2011 and in the largest stocks.
- **Ex-day premium: WEAKENED.** It shrank to about 6 bp market-adjusted by 2003-2007, paid only skilled traders after commissions, and has no post-2007 US measurement.
- **Stock-level pay-date reinvestment: CONTESTED (untested since 1989).** The modern evidence is market-wide.
- **S&P 500 additions and deletions: WEAKENED.** Under 1% in 2010-2020 and of reversed sign for migrations in 2016-2020; the lab sees few such events in the top 200.
- **Quarterly share changes: ALIVE but untradeable.** Under 1 bp.
- **Single-stock option expiration (expiration week; Friday and Monday selling): CONTESTED.** Peer-reviewed in sample, never re-tested, and the index version failed in the lab.
- **Month-end cash selling of losers: ALIVE in sample.** A working paper with data to 2025 and a T+1 natural experiment; the documented leg is short-side.
- **Quarter-end pumping and window dressing: DEAD.** None in 2011-2019.
- **December tax-loss selling in large stocks: WEAKENED.** A small-cap effect, with practitioner-only evidence after 2000.
- **Stock splits in large stocks: WEAKENED.** Repeat splitters, an undatable announcement, and months-long horizons.
- **Earnings-related dates: not judged.** They need earnings dates.

## 6. State variables named by the literature

- **Dividend demand:** low interest rates and poor recent market returns (HS 2019); downturns (Hameed et al.); recessions, low liquidity and high yield (CXO summary of HS 2013); positive dividend surprises (Kreidl-Scholz); investor sentiment (Paudel et al.).
- **Ex-day premium:** dividend yield (Kalay); the tax gap (Graham et al.; Zhang et al.); tick size (Graham et al.); execution skill (Henry-Koski).
- **Index events:** migration against direct addition; mid-cap institutional ownership (Vijh-Wang); event liquidity (Greenwood-Sammon); closing-auction volume (Bogousslavsky-Muravyev); demand elasticity rising with firm size (Petajisto).
- **Option expiration:** IVOL (Cao-Chordia-Zhan); deep in-the-money call open interest (Chiang); the option-to-stock volume ratio (Stivers-Sun); the retail share of trading (snippet).
- **Month-end:** the settlement lag (T+1 from 28 May 2024); the loser decile; mutual-fund ownership (Etula et al., 2014 draft).
- **Quarter-end:** fund ranking incentives (Ben-David et al.); flow sensitivity to quarter-end returns (Cui-Kolokolova); disclosure timing (Gormley et al.).
- **Year-end:** the individual-investor share (Sias-Starks); size (Haug-Hirschey).
- **Splits:** first-time against repeat splitter (Walker); nearness to the 52-week high (Li et al.); investor sophistication (Chang et al.).

## 7. Data each idea would need

- **From the lab's own data:**
  - Ex-dates and dividend amounts (the daily adjustment), predicted dividend months, and split ex-dates and ratios.
  - S&P 500 effective dates.
  - Third Fridays and the following Mondays, quarter-ends and month-end windows.
  - The T+1 date, the 13-week T-bill rate, SPY returns, IVOL and past returns.
  - Minute paths around all of these.
- **The lab must add:**
  - The dividend to raw minute-bar returns across every ex-date, for the rule and the twin alike.
  - A check of whether the paper broker credits dividends (UNVERIFIED).
- **Would need a new source (the owner's yes):**
  - Dividend declaration and pay dates (a corporate-actions feed or company releases).
  - Earnings dates (EDGAR 8-K Item 2.02).
  - S&P announcement dates and S&P 400 membership.
  - Option open interest and volume by stock (OCC or Cboe).
  - Institutional and hedge-fund holdings (SEC 13F, quarterly with a lag).
  - Index share-change files (S&P).

## 8. Could not verify, or not chased (open these before relying on them)

- **Full texts of every paper above.** No PDF rendered. Saved but unread: the NBER PDF of Greenwood-Sammon and the AEA PDF of Cao-Chordia-Zhan, under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`.
- **Kreidl-Scholz's post-2013 result** and **Hameed et al.'s sample** (snippets).
- **Henry-Koski's published numbers.** Mine are from a 2014-draft summary.
- **Nathan-Suominen-Tasa at the source.** SSRN returned 403; I used summaries.
- **The size and sample of Cao-Chordia-Zhan's third-Friday effect.**
- **Not chased after the search budget ran out:**
  - Any US ex-day study with data after 2007.
  - Studies of the 2020-2024 mega-cap splits and fractional shares.
  - Byun-Rozeff (2003) and Boehme-Danielsen (2007) on split drift.
  - Ivković-Poterba-Weisbenner (2005) on tax-motivated trading.
  - The usual gap between S&P announcement and effective dates.
  - Any fund launched for dividend capture.
- **The weekly-options pinning working paper and the Garcia-Ares-Muravyev option-rollover paper:** snippets only.
