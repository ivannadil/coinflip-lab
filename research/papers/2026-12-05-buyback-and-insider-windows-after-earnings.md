# Corporate trading windows after quarterly earnings reports in large US stocks: the buyback blackout, the end of employee and insider blackouts, and returns in the days and weeks after a report

_Compiled 2026-12-04 by the literature scout (file dated 2026-12-05 as asked). Paper trading research only. These are leads, not recommendations. Re-open a source before relying on a number, and add newer evidence below with a date. I did not open `research/memory/lessons.yaml`, `research/memory/regimes/`, `research/reports/`, `research/audits/` or any backtest result._

**The graveyard first.**
- `STRATEGY_REGISTRY.md` has **no** rule built on buyback windows, employee trading windows or insider selling after reports. Ids checked: H037, R001, D01, D05, D07, D09, and the `event_risk_premium` family (H005, H006, H013, H023, H025, H027, H028).
- The nearest entry is **H037** (own a top-200 stock from five sessions before its predicted report through the session that carries the report): **REJECTED** (failed G2, G3, G5, G8, G9). It tested the **pre-report** window and a risk-premium story. This note is about the **post-report** window and two **flow** stories: the company buying its own stock again, and employees and insiders selling again. That is what is different. Whether any data is spent for this topic is a question for the lab's bank rules, not for this note.
- **R001** (drop stocks with an Item 2.02 8-K from D09's formation window): REJECTED. It used report dates as a filter, not as an event.
- Already in the lab's notes and not repeated here:
  - The earnings-announcement premium, including days +1 to +10: `2026-12-04-earnings-announcement-premium.md`.
  - Classic post-earnings drift, recorded as **DEAD** in large caps since about 2006, and So-Wang's reversal across announcements: `2026-11-30-reversal-after-news-and-sec-filings.md`.
  - Insider purchases and the SEC insider data sets: `2026-12-04-insider-purchases.md`.
  - The market-wide dividend-reinvestment result: `2026-11-29-scheduled-flows.md`, F3.
- The earlier leads for this topic were one-liners in `2026-11-29-dated-demand-in-single-stocks.md` (section 2.11 and the last row of the table in section 1). This note replaces them.

**What I could read.**
- PDFs were read by sending the public URL through a text-conversion reader (r.jina.ai) and asking the fetch tool's summarising model for the numbers, as in the 12-04 notes. **"Full text (via fetch)"** means the paper was converted and searched, but I saw the numbers through a summariser, not the tables themselves. Spot-check a table before relying on a single number. Where only part of a long text was read, I say how much.
- **"Abstract only"** means an index or journal page. **(snippet)** means a search-engine excerpt: UNVERIFIED.
- **PRACTITIONER** marks material that is not peer-reviewed: asset-manager papers, bank strategists quoted in the press, law-firm surveys, blogs.
- SSRN abstract pages returned 403 or a bot check every time.
- "My arithmetic" and "my inference" are mine, not the sources'.

**Words used below.**
- **Blackout (closed window):** days when a company's insiders, and usually the company's own discretionary buyback, do not trade. Typically from some weeks before the fiscal quarter-end until one or two trading days after the earnings release.
- **Open window:** the days after the blackout lifts, until the next one starts.
- **10b5-1 plan:** a trading plan set up in advance. Trades under it may execute during a blackout. Companies use them for buybacks, insiders for sales.
- **Stock expense:** the accounting cost of stock-based pay (restricted stock, options), here divided by market value.
- **Characteristic-adjusted return:** the stock's return minus that of a portfolio matched on size, book-to-market and momentum (the DGTW method).
- **Fiscal month 1, 2, 3:** the months of a firm's fiscal quarter. For a calendar-year firm, January is month 1 of Q1.
- **Repurchase intensity:** shares bought back in a month as a percentage of shares outstanding.
- **VW / EW:** value-weighted / equal-weighted.

---

## Summary for the mechanism analyst (facts about the evidence, not recommendations)

1. **The flows are real and dated.**
   - **Buybacks.** Repurchase intensity is **more than twice as high** in months with under 25% blackout days as in months with over 75% (Dittmann et al., JAE 2025; US 2006-2019; monthly data). Volume rises **42%** from fiscal month 1 to month 2. A full month of blackout cuts intensity by about 0.146% of shares outstanding, close to the sample mean of 0.152% a month.
   - **Insiders.** CEO sales in the 20 days after an earnings announcement are about **four times** those in the 20 days before (Dittmann et al. 2022 draft, t = 15.7). Non-plan insider sales are "very few" in the four weeks before a report and numerous in the week after (Sen 2008, 2003-2006).
   - **Dates.** S&P 100 insider policies filed in 2025 reopen trading **one to two full trading days** after the release, more often one (Gibson Dunn survey, PRACTITIONER). Windows estimated from insiders' trades open a median **3 calendar days** after the report and close 17-22 days before quarter-end (Guay-Kim-Tsui, 2014-2020).
2. **Buyback side: no return evidence.** I found no academic test of returns in a stock's open window against its blackout, and none comparing stocks just out of blackout with stocks still in it on the same day. Two PRACTITIONER tests find nothing:
   - **SSGA (2019).** The 100 heaviest repurchasers in the S&P 500 (EW) against the EW S&P 500, monthly, 1994-2018. Five-factor alpha **0.18% a month in the month before reporting months (t = 1.78), 0.10% in the reporting month (t = 1.01), 0.18% in the month after (t = 1.79).** Before and after are the same, so there is no window effect.
   - **OSAM (2016).** Top decile by buybacks among US large stocks (EW), 1983-2016: annualized excess return **+3.3% in the open window, +3.2% in the blackout window**, +4.5% in the earnings window. No statistical tests.
   - Academic hints point the same way. Dittmann et al.: "We do not find evidence of a positive price impact in the month of the repurchase." Ben-Rephael-Oded-Wohl's 2011 S&P 500 draft: abnormal returns after repurchases for smaller S&P 500 firms only; "These findings do not hold for large S&P 500 firms."
   - Nothing value-weighted, nothing per event or per day, nothing after 2018.
3. **Employee and insider side: one test, and it is not in the published paper.** Hartzmark-Solomon, NBER w30688 (November 2022), Table XI:
   - All CRSP common stocks, earnings announcements 2002-2020, about 300,000 of them. OLS per announcement, so effectively **EW**. Characteristic-adjusted returns. Base group: firms with zero stock expense. No costs.
   - **Days 0 to +3:** top 5% by stock expense over market value **−1.165% (t = −5.50)**; 90th-95th −0.774% (t = −4.83); 80th-90th −0.332% (t = −2.93); the other firms with positive expense −0.184% (t = −3.69).
   - **Days +1 to +3**, with the day-0 return controlled: top 5% **−0.875% (t = −5.77)**; the bottom 80% of payers −0.002% (t = −0.05). Outside the top fifth, nothing is left after the announcement day.
   - **Reversal**, top 5%: +0.455% (t = 2.06) on days +4 to +10 and +0.924% (t = 2.46) on days +4 to +20. The authors call it partial: about −50 bp remains four weeks after the report.
   - No size split, no VW, no subperiods. The published version (AER, September 2025, retitled "Market-Wide Predictable Price Pressure") does not have it in its abstract or online appendix. I found no replication.
4. **Which flow dominates for the largest stocks: no direct evidence.**
   - No paper nets a firm's buybacks against its employees' sales.
   - Against a big employee-selling pulse in the largest firms: most S&P 100 policies put only directors, officers and a designated subset of employees under quarterly blackouts (Gibson Dunn). About half of officer and director sales run through 10b5-1 plans, which do not wait for the window (52.5% in 2021-2023; Kim-Kim-Rajgopal). Executives "more often than not retain vested stock" (Johannesson-Kim, authors' blog summary).
   - For a stronger buyback calendar in the largest firms: alignment of buybacks with the calendar is stricter in firms with more analysts and larger size (Dittmann et al.).
   - The two flows often sit in the same firms: firms buy back partly to offset employee options (Kahle 2002, snippet-level).
   - Order of magnitude (my arithmetic; the multiplier is an assumption): for a repurchasing firm the open window adds about 0.07-0.15% of shares outstanding a month of buying. With a price multiplier of 1 to 2 (the AER paper's market-level estimate is 1.9), that is 0.1-0.3% of price over a month, roughly 0.5-1.5 bp a trading day. Small enough to fit the null practitioner tests.
5. **Other post-report returns that are not classic drift.**
   - Institutions sell abnormally on days −10 to 0 and buy on days +1 to +3 (Di Maggio-Franzoni-Kogan-Xing, Journal of Finance in press; trade data 1999-2014). I found no post-report return result in the parts I read.
   - The reversal across announcements (So-Wang, 1996-2011, in the 11-30 note) is about zero in 2012-2024 according to one working paper I could not open (Crooker, SSRN 7702000; snippet only).
   - Days +1 to +10 in general: the 12-04 EAP note records that post-announcement premia do not hold in 2009-2022 (Gutierrez-Pfiffer). In Hartzmark-Solomon's table, firms with zero stock pay earn +0.099% (t = 2.24) on days 0 to +3 and +0.082% (t = 2.03) on days +4 to +10 (EW, all stocks, 2002-2020; my reading of the regression constants).
6. **Best-supported size for large stocks after 2010: none.** No source isolates large or S&P 500 stocks after 2010 for any effect in this note. The nearest numbers are about zero for buyback windows (EW, to 2016 and 2018) and −1.17% over four days for the top 5% of all stocks by stock pay (EW, 2002-2020, unpublished).
7. **Funds.** None found that trades windows. An S&P 500 buyback-yield ETF (SPDR S&P 500 Buyback ETF, SPYB) closed in 2020 (snippet; the press release returned 403).

---

## 1. Paper records

### 1.1 When companies buy: the corporate calendar

**Dittmann, I., A. Y. Li, S. Obernberger and J. Zheng (2025), "Equity-based compensation and the timing of share repurchases: the role of the corporate calendar."** *Journal of Accounting and Economics* 80(1), article 101798, doi 10.1016/j.jacceco.2025.101798, peer-reviewed. ECGI Finance Working Paper 909/2023. Earlier title: "The corporate calendar and the timing of share repurchases and equity compensation", Tinbergen Institute Discussion Paper TI 2021-101/IV.
- **Read:** [IDEAS record of the JAE article](https://ideas.repec.org/a/eee/jaecon/v80y2025i1s0165410125000345.html) (abstract); [Tinbergen draft of 12 April 2022](https://papers.tinbergen.nl/21101.pdf), full text (via fetch); [ECGI version revised June 2025](https://www.ecgi.global/sites/default/files/2026-10/fin-909-2023_equity-based_compensation_and_the_timing_of_share_repurchase.pdf), first 100,000 of 172,000 characters (via fetch).
- **Question:** do CEOs use buybacks to sell their own shares at inflated prices? Answer: the overlap in timing comes from the corporate calendar.
- **Data:** repurchases hand-collected from 10-Q and 10-K filings (the monthly table under Item 703 of Regulation S-K). Final version: US firms in CRSP with at least one open-market repurchase, 2006-2019, financials and utilities excluded; 2,377 firms, 6,303 programs, 59,082 repurchasing months, 251,642 firm-months. CEO pay from Equilar; insider trades from Thomson Reuters.
- **Blackout used (final version):** from 20 days before the fiscal quarter-end to 3 days after the Compustat report date, following Guay et al. Mean length 58 days; average share of days in blackout 0.64. The 2022 draft used quarter-end to report date (mean 31.7 days) and called that a lower bound, citing Jagolinzer et al.'s 46 days.
- **The buyback flow:**
  - Volume rises **42%** from fiscal month 1 to month 2 (final). The 2022 draft gives 71% in Section 5.1.1 and 50% in its introduction.
  - Month 2 has the fewest blackout days: 7, against 29 in month 1 and 22 in month 3 (final).
  - Intensity in months with under 25% blackout days is more than twice that in months with over 75% (final, Figure 2). Draft: 0.167% of shares a month in months without blackout days against 0.095% in all-blackout months.
  - A half-month of blackout lowers intensity by 0.073% of shares (= 50% × 0.1463); mean intensity 0.1523% a month (final).
  - Most program announcements fall in fiscal months 2, 5, 8 and 11, and most coincide with the earnings announcement (draft, Figure 1).
  - Alignment with the calendar is stricter where governance is strong or monitoring is high: more analysts, larger size (final, Table 5).
- **Insiders:**
  - CEO sales are higher after earnings announcements than before (draft, Table 6 Panel B): 0.0007 in the 2 days before against 0.0042 in the 2 days after (difference t = 7.00); **0.0064 in the 20 days before against 0.0271 in the 20 days after (t = 15.70)**. Units are not stated in what I read. About 4 to 6 times more after (my arithmetic). The summariser described these as vesting months; not confirmed.
  - Vesting and CEO sales roughly double in fiscal month 2 against months 1 and 3 (draft, Figure 4).
  - Without blackout days in the event window, CEO sales before and after buyback announcements are equal.
  - Once the calendar is controlled, CEO selling goes with **less** repurchasing. Blockholders trade against the firm.
- **Prices:**
  - "We do not find evidence of a positive price impact in the month of the repurchase" (draft, Table 9 Panel A; constant at [0,0] 0.0002, t = 0.21).
  - Firms buy at a discount to the month's average price: 0.70% in vesting months and 0.80% in other months (final, Table 8).
  - Calendar-time abnormal returns after repurchases: 0.25%, 0.23%, 0.20% and 0.19% a month over 12, 24, 36 and 48 months, EW, three-factor (draft; "highly significant"; t-statistics not in what I read). Final: programs earn 0.22% a month over 48 months, 10.7% cumulative.
- **Limits:** monthly data; no returns in the days after reports; no large-firm or S&P 500 return split.
- **Cited by:** the IDEAS page shows related items only, no citation list. Related items include Moore (2023, *JBF*), Bratten-Huang-Jenkins-Xie (2025, *JAE*) and Cziraki-Lyandres-Michaely (2021, *JCF*); not opened. The 2022 draft is cited in the U.S. Chamber's April 2022 comment letter to the SEC (section 1.3).

**Busch, P. and S. Obernberger (2017), "Actual Share Repurchases, Price Efficiency, and the Information Content of Stock Prices."** *RFS* 30(1):324-362, doi 10.1093/rfs/hhw071, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:30:y:2017:i:1:p:324-362.) (abstract); [authors' summary, Harvard Law forum, 16 Nov 2016](https://corpgov.law.harvard.edu/2016/11/16/actual-share-repurchases-price-efficiency-and-the-information-content-of-stock-prices/). Abstract and summary only.
- **The data are monthly, not daily:** about 6,500 programs of almost 3,000 US firms, 2004-2010, almost 40,000 repurchase months, from SEC filings.
- Repurchases make prices more efficient and lower idiosyncratic risk; the effects are "primarily driven by repurchases in down markets". The authors conclude repurchases give "price support at fundamental values". No evidence that managers use repurchases to manipulate prices when selling their own holdings.
- No numbers on the pages I read. Nothing on earnings windows.

**Hillert, A., E. Maug and S. Obernberger (2016), "Stock repurchases and liquidity."** *JFE* 119(1):186-209, doi 10.1016/j.jfineco.2015.08.009, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:119:y:2016:i:1:p:186-209). Abstract only.
- Monthly realized repurchases: 50,204 repurchase months, 2004-2010.
- Repurchases "unequivocally improve liquidity" (instrumental variables). "Repurchases provide liquidity when other investors sell the firm's stock or in times of crisis." No evidence that firms reduce liquidity when trading on private information.
- **Correction to the brief:** neither Obernberger paper uses daily repurchases. Public US repurchase data are monthly (the 10-Q and 10-K table). The SEC's 2023 rule that would have required daily repurchase data, disclosed quarterly, was vacated by the Fifth Circuit on 19 December 2023 ([Covington alert, 21 Dec 2023](https://www.cov.com/en/news-and-insights/insights/2023/12/court-vacates-secs-share-repurchase-disclosure-rule); full page). I found no US study with daily repurchases that measures returns around reports.

**Ben-Rephael, A., J. Oded and A. Wohl (2014), "Do Firms Buy Their Stock at Bargain Prices? Evidence from Actual Stock Repurchase Disclosures."** *Review of Finance* 18(4):1299-1340, peer-reviewed (citation shown on the [IDEAS page of the 2011 draft](https://ideas.repec.org/p/zbw/cfswop/201117.html)). [Tel Aviv University WP 4/2013](https://en-coller.tau.ac.il/sites/coller-english.tau.ac.il/files/WP_4-2013_Ben%20Rephael_Oded_Wohl.pdf): full text (via fetch), first 100,000 of 117,000 characters.
- **Data:** monthly repurchases hand-collected from 10-Q and 10-K filings for 620 US firms (62 drawn at random from each NYSE size decile), 2004-2009; 13,624 repurchase months.
- Firms usually disclose the quarter's repurchases with the earnings release, several days before the 10-Q (about 87% of 500 quarters checked).
- **After the report:** a portfolio of all firms that repurchased in the quarter, held 30 calendar days from the earnings announcement, earns a four-factor alpha of **0.791%** (Panel 9B; probably weighted by repurchase yield, not stated explicitly for that panel). Two-month alpha 1.265%, about 5.1% a year. The authors read it as underreaction to repurchase information. The size interaction in the announcement response is not significant.
- **The 2011 draft (CFS WP 2011/17) used S&P 500 firms.** Its abstract: repurchases by smaller S&P 500 firms are followed by "a positive and significant abnormal return which lasts up to three months"; "These findings do not hold for large S&P 500 firms." Large firms' repurchases are "more focused on the disbursement of free cash".
- This is the closest academic evidence that repurchasing stocks do better in the weeks after a report. In the authors' reading it is an information effect, not buying pressure; it is from 2004-2009; and the S&P 500 draft finds it absent in the large firms.

**Fu, F. and S. Huang (2016), "The Persistence of Long-Run Abnormal Returns Following Stock Repurchases and Offerings."** *Management Science* 62(4):964-984, doi 10.1287/mnsc.2015.2150, peer-reviewed. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v62y2016i4p964-984.html). Abstract only.
- Long-run abnormal returns after buyback and equity-offering announcements "disappear" for events in 2003-2012. Reasons offered: more institutional investment, lower trading costs, better liquidity, tighter governance and disclosure rules; firms became less opportunistic.
- Context only: it concerns program announcements and multi-year horizons, not windows.

**Kahle, K. M. (2002), "When a buyback isn't a buyback: open market repurchases and employee options."** *JFE* 63(2):235-261, peer-reviewed. [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v63y2002i2p235-261.html) (record only; no abstract on the page). Findings from search summaries (**snippet**): firms announce buybacks when executives hold many options and employees hold many exercisable options; the size of the buyback tracks employees' exercisable options; the market reacts less to buybacks by firms with many non-managerial options.
- Bearing: firms that pay heavily in stock also tend to buy back to offset dilution, so the two window flows can partly cancel inside one firm (my inference).

**Edmans, A., V. W. Fang and A. H. Huang (2022), "The Long-Term Consequences of Short-Term Incentives."** *Journal of Accounting Research* 60(3):1007-1046, doi 10.1111/1475-679X.12410, peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:joares:v:60:y:2022:i:3:p:1007-1046). Abstract only.
- CEO equity vesting in a quarter goes with more and larger repurchases and more M&A. Repurchases in vesting quarters are followed by "more negative long-term returns over two to three years". CEOs sell shortly after the firm buys.
- (snippet) Sample 2006-2015.
- Dittmann et al. reproduce the negative correlation and attribute it to a mechanical link with the stock price (final, Table 10). The two papers disagree on whether vesting drives buybacks.

**Lewis, C. M. and J. T. White (24 September 2021), "Corporate Liquidity Provision & Share Repurchase Programs."** Vanderbilt; commissioned by the U.S. Chamber of Commerce; not peer-reviewed. [PDF](https://uschamber.com/assets/documents/4-01-22-CCMC_StockBuybacks2022-9.pdf): full text (via fetch), first 100,000 of 162,000 characters.
- Quarterly Compustat repurchases, 2004-2020, 10,928 firms. Quarters with buybacks go with spreads 15.5 bp lower (17.9% of the mean) and return volatility 5.0 points lower (about 10%).
- No test of returns or of timing around reports. Sponsored work.

### 1.2 Returns in blackout and open windows

**Bartolini, M. J. and A. Kaplanian (September 2019), "Buyback Blackout Periods Do Not Negatively Impact Performance."** State Street Global Advisors (SPDR Americas Research) white paper. PRACTITIONER. [PDF](https://www.ssga.com/library-content/pdfs/etf/us/b27-buyback-blackout-periods-do-not-negatively-impact-performance.pdf): full text (via fetch).
- Same design and figures as [Alpha Architect's post of 18 January 2019](https://alphaarchitect.com/2019/01/buyback-blackout-periods-do-not-negatively-impact-market-performance/) (403 directly; read through the reader; no author named in the text I saw). A 2019 Finom Group article attributes an Alpha Architect blackout study to Wes Gray. I treat them as one study.
- **Portfolio:** the S&P 500 Buyback Index (EW; the 100 S&P 500 members with the highest buyback ratio over the past 12 months; rebalanced quarterly) against the S&P 500 Equal Weighted Index. Monthly, March 1994 to October 2018.
- **Windows are market-wide, not per firm:** date ranges where the count of earnings releases is one standard deviation above the daily average, chained into a "month prior", "month of" and "month after", 136 months each.
- **Five-factor alphas:** month prior **0.183% (t = 1.78)**; month of **0.102% (t = 1.01)**; month after **0.178% (t = 1.79)**. Months with positive excess return: 51%, 51%, 57%.
- **Conclusion:** no blackout effect. **Limits:** EW; monthly; windows are not each firm's own; it compares heavy repurchasers with the rest rather than one firm's open and closed windows; no costs.
- Context: SSGA ran an S&P 500 buyback ETF at the time (SPYB, section 2).

**Meredith, C. (October 2016), "Buybacks Bears and Bulls."** O'Shaughnessy Asset Management (OSAM) research commentary. PRACTITIONER. [PDF](https://www.osam.com/pdfs/research/_20_Commentary_BuybacksBearsBulls_Oct-2016.pdf): full text (via fetch).
- US "Large Stocks" (market value above the universe average), EW. Top decile by trailing 12-month buybacks. 1983 to June 2016.
- Windows are set per firm, around its own report: earnings window one week before to two days after; blackout five weeks to one week before. The figure's label for the open window overlaps the others, and the source does not resolve this.
- Annualized excess return of the top decile: **open window +3.3%, blackout window +3.2%, earnings window +4.5%**. Whole sample 3.9% a year. No statistical tests. Hypothetical, no costs.
- Relayed without method by [BigPic Solutions](https://markets.bigpicsolutions.com/research/supplementary/buyback-blackouts/december-equity-buyback-blackouts.html) (PRACTITIONER, undated). The same page says "45% of S&P 500 companies begin blackouts about 14 days before quarter close" and "76% resume within 1-2 trading days" of earnings, with no source: UNVERIFIED.

**Bank strategists (PRACTITIONER, secondary only).** None gives a return comparison.
- **Deutsche Bank:** "more than 80%" of S&P 500 companies were in blackout in the week of 11 April 2024, up from under 5% a month earlier ([Bloomberg, 11 Apr 2024](https://www.bloomberg.com/news/articles/2024-04-11/s-p-500-is-heading-for-a-rough-patch-as-buyback-blackouts-arrive), paywalled; **snippet**). In June 2024, companies holding "nearly half of the S&P 500's market capitalization" were to enter blackout within about a week ([Investing.com via Yahoo, 22 Jun 2024](https://ca.finance.yahoo.com/news/got-first-time-deutsche-bank-100145385.html); opened).
- **J.P. Morgan (Kolanovic),** quoted by [Finom Group, 9 Sep 2019](https://www.finomgroup.com/the-buyback-blackout-period-myth-dont-be-fooled/) (opened): "We estimate that ~60% of buyback programs are not affected by the blackout"; "blackout periods only affect discretionary buyback programs". **BofA (Hall),** same article: buybacks "tend to be strong during earnings seasons and seasonally peak in mid/late May". Original notes not seen: UNVERIFIED at source.
- **Goldman Sachs:** a 2014 note (via Business Insider, **snippet**) says most companies cannot repurchase in the five weeks before earnings. A 2024 Scott Rubner note (via AOL, **snippet**) dates a blackout for about 50% of companies from 13 September. RIA's Lance Roberts (19 March 2024, [opened](https://realinvestmentadvice.com/resources/blog/blackout-of-buybacks-threatens-bullish-run/)) says corporate demand "will drop by 35%" in blackout, with no source.
- **Bespoke:** nothing found on buyback blackouts.

### 1.3 When insiders and employees can sell

**Old policy evidence.**
- **Bettis, J. C., J. L. Coles and M. L. Lemmon (2000), "Corporate policies restricting trading by insiders."** *JFE* 57(2):191-220, peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v57y2000i2p191-220.html) (record, no abstract). Via Hartzmark-Solomon's footnote 25: 78% of firms had explicit blackout periods as of 2000. (snippet) Over 92% had some policy.
- **Jagolinzer, A. D., D. F. Larcker and D. J. Taylor (2011),** *JAR* 49(5):1249-1274 (search summary; not opened). Via Hartzmark-Solomon's footnote 25: blackouts lift a mean of **0.8 calendar days** after the announcement (25th percentile 0, 75th percentile 1). Dittmann et al.'s draft cites the same paper for a mean blackout length of about 46 days.

**Gibson Dunn (9 October 2025), "Survey of insider trading policies filed by S&P 100 companies."** Law-firm survey. PRACTITIONER. [PDF](https://www.gibsondunn.com/wp-content/uploads/2025/10/survey-of-insider-trading-policies-filed-by-s-p-100-companies-10.09.25.pdf): full text (via fetch).
- The policies are **Exhibit 19 to Form 10-K** (Item 601(b)(19) of Regulation S-K), in the first year of the requirement.
- **Start:** 78% say when quarterly blackouts start: "anywhere from quarter-end to four weeks or more prior to quarter-end". 8% use a floating blackout that closes a set number of days after the window opens.
- **End:** 83% say when they end: "one to two full trading days after the release of earnings", more often one.
- **Who:** a "significant majority" put directors, Section 16 officers and a designated subset of employees under quarterly blackouts. "Only a minority" put all covered persons under them.
- **The company's own trading (buybacks):** 54% of policies address it; of those, 85% only say the company will follow the law.

**Guay, W., S. Kim and D. Tsui (April 2021 draft), "Determinants of Insider Trading Windows."** Working paper (Wharton), not peer-reviewed in the version read. Dittmann et al. cite a 2022 version; venue not verified. [PDF](https://accounting.wharton.upenn.edu/wp-content/uploads/2021/04/Guay_Kim_Tsui_Determinants-of-Insider-Trading-Windows_4_22_21.pdf): full text (via fetch), 100,000 of 104,500 characters.
- Windows estimated from 234,200 open-market trades by officers and directors (10b5-1 trades excluded). Trades 2012-2020; windows 2014-2020; 39,762 firm-quarters; average market value about $10 billion. Checked against 16 firms that publish their policies (correlations 0.43-0.49).
- **The window opens a median 3.0 calendar days after the report** (mean 3.85; quartiles 2 and 5). It **closes a median 17-22 days before quarter-end**, depending on the cutoff. The median window lasts about 40 days. About 10% show no close before quarter-end.
- Trades are "concentrated right after earnings announcements and decrease over the quarter"; the median trade comes about 20 days after the report.
- **Larger firms open their windows sooner** and close them earlier.
- Returns are studied only for special (ad hoc) blackouts: negative abnormal returns during them, positive after; about 1% higher one-year three-factor return than other quarters. Nothing on the regular opening.

**Sen, R. (2 November 2008), "Are Pre-planned Insider Sales Strategically Timed?"** Job-market paper (NYU Stern), not peer-reviewed. [PDF](https://pages.stern.nyu.edu/~rsen/RikSen_JobMktPaper-2.pdf): full text (via fetch).
- 170,274 insider sales (44,944 under plans), 4,332 firms, January 2003 to June 2006.
- Non-plan sales are "very few" in the four weeks before a report and numerous in the week after. Plan sales show a much smaller difference, because plans let trades execute in blackouts.
- Returns after sales (EW, annualized): non-plan days +1 to +10 −4.74% (t = −4.23); +1 to +22 −2.42% (t = −2.73). Plan sales not significant. Plan and non-plan do not differ significantly.

**Kim, S., S. Kim and S. Rajgopal (October 2025), "Insider Trading After the 2022 Rule 10b5-1 Amendment."** Working paper (Columbia; Baruch), not peer-reviewed. [PDF](https://accounting.wharton.upenn.edu/wp-content/uploads/2025/10/KimKimRajgopal.pdf): full text (via fetch), first 100,000 of 136,000 characters.
- 174,634 officer and director sales, 2021-2024 (SEC DERA data). The cooling-off rule took effect on 27 February 2023.
- **Share of sales under 10b5-1 plans: 52.5% before the amendment, 50.3% after** (peak 61% in 2021 Q3). Plan sales within 90 days of adoption fell from 31.1% to 1.7%.
- After the amendment, 30-day abnormal returns after plan sales rose by 1.9 points (p < 0.01). No size split. Nothing on returns after reports.
- Bearing: about half of insider selling in 2021-2024 ran through plans that need not wait for the window (my inference from this and Sen).

**Johannesson, E. and S. Kim (8 November 2017), "What Do Corporate Insiders Do with Newly Vested Equity?"** Authors' summary on the [CLS Blue Sky blog](https://clsbluesky.law.columbia.edu/2017/11/08/what-do-corporate-insiders-do-with-newly-vested-equity/?noamp=mobile) of the working paper "Invested in Vested Stock: Abnormal Returns on Silently Retained Equity" (SSRN 3054071; not opened). Summary only.
- Equilar vesting schedules of directors and senior executives. Insiders "more often than not retain vested stock" beyond the tax withholding at vesting; 43% of observations sold within 180 days. Years not on the page.
- This cuts against the "sell as fast as possible" assumption behind Hartzmark-Solomon's test, at least for senior insiders.

**SEC Commissioner Jackson's buyback analysis.** [Data appendix of 7 March 2019](https://SEC.gov/files/data-appendix-030619-letter.pdf), office of Commissioner R. J. Jackson Jr. Full text (via fetch). Not peer-reviewed.
- Insider selling rises on buyback-announcement days and stays high for ten days. 2017-2018: average net selling of about $5.07 million in that window (p = 0.015, 614 announcements). Buybacks announced within 12 days of an earnings announcement were excluded.
- Lewis and White's addendum to the [Chamber's April 2022 comment letter](https://www.sec.gov/comments/s7-20-21/s72021-20122318-278366.pdf) (opened; sponsored) say Jackson's earlier fivefold figure is driven by outliers and by blackout timing. Dittmann et al. agree on the timing point.

### 1.4 Does the selling move prices? Hartzmark and Solomon

**Hartzmark, S. M. and D. H. Solomon (November 2022), "Predictable Price Pressure."** NBER Working Paper 30688, not peer-reviewed. [NBER PDF](https://nber.org/system/files/working_papers/w30688/w30688.pdf): full text (via fetch); Section III.G, Table XI and Figure 6 read. [IDEAS record](https://ideas.repec.org/p/nbr/nberwo/30688.html): abstract and three citing papers (Chen 2025, *JFE*; van der Beck-Bouchaud-Villamaina 2024, arXiv; Liu et al. 2025, *PBFJ*); none re-tests this result.
- **Published version:** "Market-Wide Predictable Price Pressure", *American Economic Review* 115(9):3171-3213, September 2025, doi 10.1257/aer.20231725, peer-reviewed ([AEA page](https://www.aeaweb.org/doi/10.1257/aer.20231725), abstract). The abstract is market-wide only: dividend payments predict higher VW market returns, with a price multiplier of 1.9. The [online appendix](https://ftp.aeaweb.org/articles/materials/23797) (full, via fetch) has no stock-expense, blackout or post-report test; it controls for large firms' earnings surprises only. I did not read the published main text. **So the stock-level test appears only in the working paper.**
- **What was measured:**
  - **Universe:** CRSP common stocks (share codes 10 and 11) on NYSE, Nasdaq and Amex. Earnings announcements 2002-2020, with Compustat and I/B/E/S dates; about 300,000. No price filter is stated for this section.
  - **Day 0:** the first trading day the announcement can affect prices (the next day for after-close reports).
  - **Blackouts are not observed.** The paper assumes employees "are usually allowed to trade immediately after the earnings announcement".
  - **Stock expense:** stock-based pay from Compustat over market value one day before the announcement. Panel A: the annual expense reported in the prior quarter's release, known in advance. Panel B: the current quarter's expense, not known before the release.
  - **Groups:** zero expense (the base group), positive below the 80th percentile, 80th-90th, 90th-95th, above the 95th.
  - **Returns:** characteristic-adjusted (DGTW). OLS per announcement, so effectively **EW**. Standard errors clustered by date and firm. **No costs.**
- **Table XI, Panel A (prior-quarter expense).** Coefficients in percent, t-statistics in brackets:

| Group | Days 0 to +3 | Days +1 to +3 | Days +4 to +10 | Days +4 to +20 |
|---|---|---|---|---|
| Positive, below 80th pct | −0.184 (−3.69) | −0.002 (−0.05) | −0.011 (−0.27) | +0.030 (0.50) |
| 80th to 90th | −0.332 (−2.93) | −0.101 (−1.36) | +0.238 (2.70) | +0.097 (0.76) |
| 90th to 95th | −0.774 (−4.83) | −0.236 (−2.04) | +0.152 (1.19) | +0.477 (2.37) |
| **Above 95th** | **−1.165 (−5.50)** | **−0.875 (−5.77)** | **+0.455 (2.06)** | **+0.924 (2.46)** |
| Constant (zero expense) | +0.099 (2.24) | −0.050 (−1.34) | +0.082 (2.03) | +0.047 (0.79) |
| Day-0 return control | No | Yes | Yes | Yes |
| Observations | 300,456 | 300,473 | 299,789 | 298,274 |

- **Panel B (current expense):** above the 95th −1.271 (t = −5.65) on days 0 to +3 and −0.884 (t = −5.81) on days +1 to +3. The reversal is weaker: +0.222 (t = 1.02) and +0.453 (t = 1.31).
- **Figure 6:** about −25 bp at an expense of 0.1% of market value, −80 bp at 0.2%, −120 bp at 0.3%, nearly −150 bp at 0.4%. "For the two highest groups the underperformance lessens, but is still around −50 b.p. four weeks after the announcement."
- **Mechanism claimed:** employees paid in stock want to diversify and sell as soon as they may. The flow is known in advance, so it carries no news. The authors discuss earnings news, drift and the announcement premium as alternatives. The tables control for the day-0 return, not for the earnings surprise.
- **Limits:** no size split, no VW, no subperiods, no costs. Blackouts are assumed, not observed. The paper does not describe which firms are in the top 5%. It gives no dollar volume of selling. The fall per unit of expense (about 25 bp per 0.1% of market value) is large for a flow of that size unless most of a period's stock pay is sold in the first days (my inference).
- **Discussion:** [Vayanos's slides, NBER Asset Pricing, November 2021](https://personal.lse.ac.uk/vayanos/Discussions/HS_Vayanos_discussion.pdf) (full, via fetch) quote "−120bps for firms above 95% percentile of stock grants" and call it "more profitable" than the dividend trade. No critique of this result.
- **Facts for a long-only lab (not advice):** the documented leg is a fall on days 0 to +3. The positive leg is the later partial reversal on days +4 to +20, in the top tenth by stock pay.

### 1.5 Other flows and returns in the days after a report

**Di Maggio, M., F. Franzoni, S. Kogan and R. Xing, "Avoiding Idiosyncratic Volatility: Flow Sensitivity to Individual Stock Returns."** *Journal of Finance*, in press (per the [Swiss Finance Institute listing of 10 Nov 2025](https://www.sfi.ch/en/publications/avoiding-idiosyncratic-volatility-flow-sensitivity-to-individual-stock-returns), opened); NBER w31360 (search result). [September 2023 version](https://www.bwl.uni-mannheim.de/media/Lehrstuehle/bwl/Area_Finance/Finance_Area_Seminar/FSS_2024/Francesco_Paper.pdf): full text (via fetch), 200,000 of 222,500 characters.
- Ancerno institutional trades, 1999-2014; 339,901 announcements.
- Institutions sell abnormally on days −10 to 0 and buy on days +1 to +3. Order flow on day −1 is about 5.5% of average daily volume below normal; the two-week shortfall is about 30%; day +1 is about +1.5%. They do not fully rebuy within the window. The pattern holds for good, bad and no-surprise reports.
- **Mechanism:** fund investors pull money after extreme losses in single holdings, so managers cut exposure before volatile events. Stronger for funds more exposed to outflows.
- **Prices:** the two weeks ending on the report earn +75 bp abnormal on average (19 bp on day 0). The most-sold stocks earn more on day 0 (0.27%) than the most-bought (0.07%; spread t = 3.94). **No post-report return result in the text I read.** No size split. Data end in 2014.

**Edmans, A., L. Goncalves-Pinto, M. Groen-Xu and Y. Wang (2018), "Strategic News Releases in Equity Vesting Months."** *RFS* 31(11):4099-4141, peer-reviewed (citation from the [NBER w20476 page](https://www.nber.org/papers/w20476)). Abstract only.
- CEOs release 5% more discretionary news in months when their equity vests. The news brings a temporary rise in price and liquidity, and CEOs cash out shortly after. Vesting months link back to the earnings calendar because grants cluster after reports (Dittmann et al.).

**Hartzmark, S. M. and K. Shue, "A Tough Act to Follow: Contrast Effects in Financial Markets."** [NBER conference draft, 19 Oct 2015](https://conference.nber.org/conf_papers/f82449/f82449.pdf): full text (via fetch), first 100,000 of 123,000 characters. Journal publication (*Journal of Finance*, 2018) known only from a search-result title: UNVERIFIED.
- 1984-2013, 76,062 announcements. A report's price reaction is lower when a large firm reported a good surprise the day before: moving yesterday's surprise from the worst to the best decile lowers today's reaction by 43 bp. Holds for large firms. The mispricing is "fully reversed within the next couple of months". It needs analyst surprises, which the lab does not have.

**Crooker, J., "Earnings-Announcement Reversals After 2011: A Reassessment."** SSRN 7702000. **UNVERIFIED (snippet only; SSRN showed a bot check).** Per the search excerpt: the earnings-specific reversal is about 0.73 percentage points in 1996-2011 and −0.06 (95% interval −0.28 to 0.16) in 2012-2024, using placebo dates for the same firms. If this holds, the So-Wang reversal recorded in the 11-30 note is gone after 2011.

**Vamossy, D. F. (Nov-Dec 2025), "Retail Investor Horizon and Earnings Announcements."** [arXiv 2512.00280](https://arxiv.org/abs/2512.00280), q-fin.PR, not peer-reviewed. Abstract only.
- StockTwits holding-period labels, 2010-2021. Short-horizon retail activity looks like overreaction: high sentiment before, weaker returns and reversals after. Long-horizon activity goes with stronger drift. Long-short alpha 0.43% a month. No size information in the abstract.

**Already in the lab's notes (numbers from those notes, not re-opened here):**
- Post-announcement days +1 to +2: 0.29% (t = 2.05) in 1995-2022, not holding in 2009-2022 (Gutierrez-Pfiffer). Largest size quintile after the announcement +1.43 bp a day (t = 2.20), 1985-2016 (Linnainmaa-Zhang). Days +2 to +10 +29.6 bp, 1973-2004 (Frazzini-Lamont). All in the 12-04 EAP note.
- Seconds-fast pricing of reports in large caps, 2008-2020, with no elevated returns after the first minutes (Christensen et al.): 11-30 note.

### 1.6 Context: flow and price

- Hartzmark-Solomon (AER 2025): predictable, uninformed market-wide flows move prices with a multiplier of 1.9 (abstract). The stock-level analog was not published.
- [Haghani and White, Elm Wealth, dated 6 Oct 2025](https://elmwealth.com/wp-content/uploads/2026/04/Elm-Impact-of-US-Stock-Buybacks.pdf), PRACTITIONER, full text (via fetch): quotes Gabaix-Koijen's "every $1 of buybacks moves the market up by $5" and argues that is far too high; they put a 3% annual buyback rate at a 3-5% price effect. No window analysis. Gabaix-Koijen was not opened.

---

## 2. Own sample, after the sample, after publication

| Effect | Own sample | After the sample | After publication | Large stocks |
|---|---|---|---|---|
| Buybacks fall in blackout (a flow, not a return) | 2006-2019 (Dittmann et al.) | Bank notes in 2024-2026 still describe it (PRACTITIONER) | JAE 2025 | Calendar stricter in larger, more-watched firms |
| Heavy repurchasers earn more in open windows | 1983-2016: 3.3% vs 3.2% a year (OSAM); 1994-2018: alphas the same before and after reports (SSGA) | Nothing found | Not academic | Both EW; OSAM large stocks, SSGA S&P 500 |
| Repurchasers earn more after the report that discloses their buying | 2004-2009: 0.79% over 30 days (Ben-Rephael et al.) | Nothing found | RoF 2014 | Not in large S&P 500 firms (2011 draft) |
| Long-run returns after buyback announcements | Before 2003 | Gone for 2003-2012 events (Fu-Huang) | MS 2016 | — |
| Selling pressure when employee windows open | 2002-2020: top 5% by stock pay −1.17%, days 0 to +3 | Nothing found | Left out of the AER 2025 version (abstract and appendix checked) | No size split; EW |
| Insider sales bunch after reports | 2003-2006 (Sen); 2014-2020 (Guay-Kim-Tsui); 2006-2019 (Dittmann et al.) | About half of sales in 10b5-1 plans, 2021-2024 (Kim-Kim-Rajgopal) | — | Larger firms open windows sooner |
| Institutions sell before reports, rebuy after | 1999-2014 | — | JF, in press (2025) | No split |
| Reversal across announcements (So-Wang) | 1996-2011 | About zero in 2012-2024 (Crooker; UNVERIFIED) | JFE 2014 | — |

**Funds.**
- No fund found that trades buyback windows or employee windows.
- SPDR S&P 500 Buyback ETF (SPYB): a buyback-yield fund, not a window fund. A 2015 prospectus filing appears in search results; State Street announced its closure on 21 May 2020, last trading day 29 May 2020 (**snippets**; the press release returned 403 and the SEC filing I opened did not name the fund).
- Other buyback-yield ETFs were not checked.

## 3. Conflicting findings

- **Do employees sell into the open window?** Hartzmark-Solomon assume they sell at once and find −1.17% for the top 5%. Against the size of that flow in large firms: most S&P 100 policies leave rank-and-file employees outside quarterly blackouts (Gibson Dunn), so their selling need not bunch at the opening; about half of insider sales run through plans that ignore windows (Kim-Kim-Rajgopal; Sen); senior insiders more often keep vested stock (Johannesson-Kim). None of these is a re-test of the price effect.
- **Do buybacks support prices?** Busch-Obernberger: price support at fundamental values, mainly in down markets. Hillert et al.: liquidity when others sell. Lewis-White (sponsored): lower volatility. Against: no positive price impact in the month of the repurchase (Dittmann et al.) and no open-window return difference (SSGA; OSAM). Support may show up as fewer and smaller falls rather than as a higher average return (my inference).
- **Do vesting and buybacks go together?** Yes, with long-run underperformance (Edmans-Fang-Huang). No, once the calendar is controlled; then CEO selling goes with less repurchasing (Dittmann et al.).
- **Insider sales after buyback announcements.** Opportunistic, even excluding buybacks within 12 days of reports (Jackson's 2019 appendix). Blackout timing (Lewis-White; Dittmann et al.: no before-after difference without blackout days).
- **Returns after repurchases.** Positive for 30 days after the disclosing report, size not mattering (Ben-Rephael et al., published, 2004-2009), against only for smaller S&P 500 firms (their own 2011 draft). Long-run returns gone for 2003-2012 announcements (Fu-Huang), against positive calendar-time returns after actual repurchases in 2006-2019 (Dittmann et al.; t-statistics not seen). The events and models differ.
- **When the window opens.** A mean of 0.8 calendar days after the announcement (Jagolinzer et al., via Hartzmark-Solomon); a median of 3 calendar days (Guay-Kim-Tsui); one or two full trading days (Gibson Dunn).
- **When the blackout starts.** "Five weeks before earnings" (Goldman via the press); 20 days before quarter-end (Dittmann et al.); from quarter-end to four weeks or more before it (Gibson Dunn); a close 17-22 days before quarter-end (Guay-Kim-Tsui).
- **Size of the month-1-to-month-2 rise in buybacks.** 50% and 71% in two places of the 2022 draft; 42% in the final version.

## 4. Verdict

**CONTESTED.** The flows are documented (buybacks roughly halve in blackout months; insider sales rise several-fold after reports), but the return evidence is thin and points different ways: heavy repurchasers earn no more in open windows (two practitioner tests, EW, to 2016 and 2018), while the top 5% of firms by stock pay fall 1.17% over the four days after reports (one unpublished all-stock test, 2002-2020, left out of the published paper), and no source isolates large stocks after 2010.

By part:
- **A buyback open-window premium in large stocks: DEAD (never shown).** Two practitioner tests find no difference; no academic test finds one; Dittmann et al. find no price impact in the month of the repurchase; Ben-Rephael et al.'s S&P 500 draft finds no post-repurchase return in the large firms.
- **Selling pressure when employee windows open: CONTESTED.** t = −5.5 in all stocks, 2002-2020, but EW, unreplicated, dropped from the publication, concentrated in the top tenth by stock pay, and the flow it assumes is smaller in large firms than the paper's story needs.
- **Non-directional post-report returns and reversals in large stocks after 2010: WEAKENED.** Post-announcement premia do not hold after 2009 (EAP note). The So-Wang reversal is about zero after 2011 per one unverified paper. The institutional rebuy on days +1 to +3 has no measured price effect in what I read.

## 5. State variables named by the literature

- **Share of blackout days in the month, and the fiscal month.** Buybacks peak in fiscal month 2; intensity more than doubles from mostly-blackout to mostly-open months (Dittmann et al.).
- **Repurchase intensity or buyback yield** (Dittmann et al.; SSGA; OSAM; Ben-Rephael et al.).
- **Discretionary against 10b5-1 repurchase programs.** Plans keep buying in blackout; "~60% of buyback programs are not affected" (J.P. Morgan via Finom; UNVERIFIED at source).
- **Governance and monitoring.** Stricter calendar alignment with strong governance, more analysts and larger size (Dittmann et al.).
- **Market direction.** Repurchase price support is mainly in down markets (Busch-Obernberger); repurchases supply liquidity when others sell or in crises (Hillert et al.).
- **Size within the S&P 500.** Post-repurchase returns in smaller S&P 500 firms only (Ben-Rephael et al., 2011 draft).
- **Stock expense over market value.** A monotone fall after reports: −0.18%, −0.33%, −0.77%, −1.17% by group, days 0 to +3 (Hartzmark-Solomon).
- **Who is covered by blackouts.** Designated insiders only, in most S&P 100 policies (Gibson Dunn).
- **How fast the window opens.** One or two full trading days; a median of 3 calendar days; sooner in larger firms (Gibson Dunn; Guay-Kim-Tsui).
- **The 10b5-1 share of insider sales and the 2023 cooling-off rule.** About half of sales; plan sales do not bunch after reports (Kim-Kim-Rajgopal; Sen).
- **CEO vesting months.** More discretionary news and a temporary price rise (Edmans et al. 2018); vesting and CEO sales double in fiscal month 2 (Dittmann et al.).
- **Fund outflow risk and the stock's idiosyncratic volatility.** Stronger institutional selling before reports and rebuying after (Di Maggio et al.).
- **Whether insiders keep vested stock** (Johannesson-Kim).
- **Yesterday's earnings surprise of a large firm** (Hartzmark-Shue; needs analyst data).

## 6. What the lab can and cannot measure

**Events.** About 800 reports a year in the top 200 and about 1,600 with ranks 201-400 (four a year each; my estimate). About 8,000 and 16,000 over 2016-2026.

| What a finding needs | Used by | In the lab's data? | Free source if not, and size |
|---|---|---|---|
| Report date and time, before the open or after the close | All | **Yes:** 8-K Item 2.02 acceptance times | — |
| Day the insider window opens | Gibson Dunn; Guay-Kim-Tsui; Hartzmark-Solomon | **Derivable:** report plus one or two full trading days, as a rule of thumb | Each firm's own rule is in Exhibit 19 to its 10-K, from 2025 filings only (inside filings the lab already indexes; needs text parsing) |
| Day the blackout starts | Dittmann et al. (20 days before fiscal quarter-end) | **Needs the fiscal quarter-end.** The 10-Q and 10-K period of report gives it, if the index stores it | The data.sec.gov submissions file carries a report-date field (my understanding; not confirmed on an opened page) |
| Pulse of insider filings after the report | Dittmann et al.; Sen; Guay-Kim-Tsui | **Yes, as a count:** Form 4 filing dates. A count mixes sales with grants, tax withholding at vesting and option exercises (my inference) | — |
| Direction, size and plan flag of insider trades | Sen; Kim-Kim-Rajgopal; Dittmann et al. | No | SEC Insider Transactions Data Sets: from 2006 Q1, quarterly ZIPs (2026 Q3 = 8.26 MB, per the 12-04 insider note); 10b5-1 flag only for 2023 on |
| Repurchase amounts | Dittmann et al.; SSGA; OSAM; Ben-Rephael et al. | No | XBRL facts: data.sec.gov `companyfacts/CIK##########.json` per firm, or the nightly bulk `companyfacts.zip` (size not stated by the SEC); or the SEC Financial Statement Data Sets, from 2009, 57-122 MB a quarter in 2025-2026. Quarterly cash-flow figures only; the monthly split is in the HTML repurchase table of each 10-Q and 10-K, which Dittmann et al. collected by hand |
| Stock expense over market value | Hartzmark-Solomon | No | The same XBRL sources (stock-based pay from the cash-flow statement) times shares outstanding from the filing cover page, with the lab's own prices. Element names such as ShareBasedCompensation and EntityCommonStockSharesOutstanding are from the US-GAAP and DEI taxonomies, not confirmed on an opened page |
| Shares outstanding (to scale buybacks) | Dittmann et al. | No | XBRL cover page, as above |
| Earnings surprise | Hartzmark-Shue; Hartzmark-Solomon's alternatives | No | Analyst consensus (I/B/E/S): not free |
| Institutional order flow | Di Maggio et al. | No | Proprietary trade data (Ancerno): not available |

**What the lab's own data can already test without anything new** (descriptions of measurement, not proposals):
- The average return of its universe on days +1 to +3, +4 to +10 and +4 to +20 after each report, from the 8-K time and the 15-minute and daily bars. These are Hartzmark-Solomon's windows, without the stock-pay split.
- Whether Form 4 filings bunch in the days after each report in its own universe and years, and whether the size of that bunch goes with the return after the report.
- With fiscal quarter-ends from its 10-Q and 10-K index, a blackout or open label for every stock-day under Dittmann et al.'s rule. Then, on the same calendar day, the returns of stocks just out of blackout against stocks still in it. That same-day comparison is what the question "do stocks just out of blackout beat stocks still in it" requires, and no source I found has done it.

**Hazards.**
- **Look-ahead.** Hartzmark-Solomon's Panel B uses the current quarter's stock expense, which is public only at or after the report. XBRL figures arrive with the 10-Q, often days to weeks after the release (my inference). Panel A, with the prior quarter's figure, avoids this.
- **The buyback window is not observed.** Company 10b5-1 plans buy through blackouts, and firms set their own windows. Any rule for windows is a proxy.
- **Clustering.** Most of the universe reports in the same few weeks, so window days line up with earnings-season and index-level moves. The base rate of the lab's random twins is affected the same way (my inference).
- **Sizes against costs.** The only large effect (−1.17% over four days) is short-side, EW and mostly in small or mid-sized firms as far as the paper says. The partial rebound for the top 5% is +0.46% to +0.92% over days +4 to +20. Nothing has been measured for the top 400 S&P 500 members.

## 7. Could not verify, or not chased

- **Crooker, SSRN 7702000** (reversals after 2011): snippet only; SSRN bot check.
- **The published AER main text** of Hartzmark-Solomon: not read. Only the abstract and the online appendix were checked for the stock-expense test.
- **The 2021 draft of Hartzmark-Solomon** ([SJTU copy](https://www.acem.sjtu.edu.cn/sffs/2021w/pdfs/1.pdf)): not opened. A search excerpt says it already had "more than −117 b.p." for the top 5%.
- **Bank originals** (Goldman Sachs, J.P. Morgan, Deutsche Bank, BofA): only press or blog quotations; no return statistics anywhere. Bespoke: nothing found.
- **Alpha Architect's 2019 post:** 403 directly, read through the reader; the author was not named in the text I saw.
- **SPYB launch and closure:** snippets; the press release returned 403.
- **Bettis-Coles-Lemmon and Jagolinzer-Larcker-Taylor:** no abstracts opened; figures relayed through Hartzmark-Solomon's footnote 25.
- **Lee-Lemmon-Li-Sequeira (2014, *JCF* 29:158-178)** on voluntary trading restrictions: search summary only.
- **Kahle (2002):** record only; findings from search summaries.
- **Edmans-Fang-Huang:** sample years from a snippet.
- **Hartzmark-Shue:** journal publication not confirmed on an opened page.
- **Guay-Kim-Tsui:** the published version and venue.
- **Dittmann et al.:** the last 72,000 characters of the June 2025 version (including Table A6, CEO sales before and after reports) were not read; the units of the draft's Table 6 were not seen.
- **Ben-Rephael et al.:** the 3-day announcement coefficients (Table 7) were not in the text read; the weighting of the 30-day portfolio is inferred.
- **Not chased:** Hong-Wang-Yu (2008, *JFE*), "Firms as buyers of last resort"; Bargeron-Bonaime-Thomas (2017, *JFQA*) on when repurchase returns accrue; Moore (2023, *JBF*); Cziraki-Lyandres-Michaely (2021, *JCF*); Bratten et al. (2025, *JAE*); Massa-Schumacher-Wang (2025, *JFQA*, "Repurchases for Price Impact: Evidence from Fragile Stocks"; abstract seen, no numbers); Field-Hanka (2001) on IPO lock-up expiries as a dated-supply analog; Gabaix-Koijen; any study of rank-and-file RSU vest dates in large tech stocks (none found in one search); a 2025 Portuguese master's thesis on S&P 500 reports in 2022-2024 (blocked by a bot check); "Nyllinge and Oldenburg (2025)", which a search summary says finds a larger large-cap drift after 2020 (not found; it would conflict with the lab's DEAD verdict on classic drift and needs checking); Brown-Pinder (2026, *Journal of Financial Research*) on daily repurchase entry and exit (snippet; the country is not known).
