# The earnings announcement premium in individual US stocks: how big it is now, where in the window it sits, and whether predicted dates catch it

_Compiled 2026-12-04 by the literature scout. These are leads, not recommendations. Re-open a source before relying on a number, and add newer evidence below with a date. I did not open `research/memory/`, `research/reports/` or any backtest file._

**The graveyard first.** `STRATEGY_REGISTRY.md` has **no** earnings-announcement test in single stocks. The nearest rejected family is `event_risk_premium` at index level: FOMC (H005, H006, H023, H027) and CPI/payrolls (H013, H025, H028) all failed. Those are market-wide announcements in SPY or TLT, not firm announcements. The only earlier notes on this topic are short: `2026-11-29-scheduled-flows.md` G1-G4 (abstract or excerpt level) and `2026-11-29-dated-demand-in-single-stocks.md` section 2.11 ("needs data; not judged"). This note builds on those. It does not repeat the market-level earnings-season item (Lombardi, G1).

**What I could read.**
- `pdftoppm` is not installed, so the Read tool cannot render PDFs. I read PDFs by sending their public URLs through a text-conversion reader (r.jina.ai) and asking the fetch tool's summarising model for the numbers. **"Full text (via fetch)"** below means that: the whole paper was converted and searched, but I saw the numbers through a summariser, not the tables themselves. Spot-check tables before relying on any single number.
- **Abstract only** means an index or journal page. **(snippet)** means a search-engine excerpt: UNVERIFIED.
- **PRACTITIONER** marks material that is not peer-reviewed research.
- "My arithmetic" and "my inference" are mine, not the sources'.

**Words used below.**
- **Earnings announcement premium (EAP):** stocks earn more in the days, week or month in which they report quarterly earnings than at other times.
- **Day 0:** the announcement day. For a report after the 4 p.m. close, the price reaction comes the next morning, so "the announcement return" is mostly an overnight return for after-close reporters.
- **Predicted (expected) date:** a date guessed from the firm's own past calendar, usually the same quarter a year earlier. The actual date is set by the firm and published, typically weeks ahead, but is not in price data.
- **Initial reporters:** firms that report in the first half of an earnings season (Gutierrez-Pfiffer's term). **Follow-on reporters:** the rest.
- **VW / EW:** value-weighted / equal-weighted.

---

## Summary for the mechanism analyst (facts about the evidence, not recommendations)

1. **Size in large US stocks after about 2010.** The sources disagree. Ranked from smallest to largest:
   - **About zero.** Heitz-Narayanamoorthy-Zekhnini (working paper, 2020): announcer minus non-announcer, weekly, **2005-2016: 0.3 bp EW (t = 0.05), 8.7 bp VW (t = 0.97)**, against 43 bp EW and 33 bp VW in 1994-2003.
   - **About 8-12 bp in the release session.** Liu-Mao-Tang-Zhou (working paper, 2023), S&P 500 firms, **2010-2021**, 3,817 announcements: the realized return over the session that carries the news averages **12 bp**, against **4 bp** on non-announcement days. The paper gives no t-statistic; from its own mean and standard deviation (3.86%) I get t of about 1.9 for the 12 bp (my arithmetic), and less for the 8 bp excess.
   - **About 15 bp, priced in advance.** The same paper estimates the **ex-ante** announcement risk premium from option prices: **15 bp per announcement on average**, about **10 bp for above-median-size firms** and 20 bp below.
   - **About 16 bp a week for large firms, all years.** Gutierrez-Pfiffer (working paper, 2024), 1995-Q1 2022: large-firm announcement-week CAPM abnormal return **0.16% (t = 2.36)**. Only initial reporters earn it: **0.30% (t = 2.73) in 2009-2022**; follow-on reporters about zero since 2008. EW only.
   - **About 23-30 bp a week.** Ogneva-Xia-Ye (working paper, 2024): after 2004, the announcing-week portfolio in the **top 500** earns a five-factor-plus-momentum alpha of **0.30% VW (t = 3.90)** and in the **top 100** **0.23% VW (t = 2.42)**. They also say the all-stock strategy has made nothing since 2011 while the largest stocks "continue" to.
   - **36 bp per report (upper bound).** A PRACTITIONER Substack (August 2026): current S&P 500 members, two sessions around each report minus SPY, 2006-2026: **+36 bp, t = 11.2**, positive in 18 of 19 years 2006-2024, but **−2 bp in 2021, −35 bp in 2025 (t = −2.15)**, +21 bp in 2026 to date. Current members only, so survivorship inflates it; the author says so.
   - **Best single estimate for a top-200 stock, 2010 onward: roughly 10-15 bp gross per event**, concentrated in the release session. Source: Liu et al. (realized 12 bp against 4 bp normal; options-implied 15 bp, 10 bp for the larger half), bracketed by Heitz et al. (about zero, to 2016) and Ogneva et al. (23-30 bp a week, VW, large stocks). No source nets out trading costs.
2. **Where in the window.** The old and new evidence differ.
   - **Old (1973-2004, Frazzini-Lamont):** most of the premium is **outside** the three-day window: days −10 to −2 +25 bp, days −1 to +1 +21 bp, days +2 to +10 +30 bp. Global (Barber et al., 1991-2010): pre-announcement days average 6.9 bp a day against 1.4 bp after.
   - **Newer (1995-2022, Gutierrez-Pfiffer):** **no** premium on days −2 to −1 (−0.03%, t = −0.21). A small post-announcement return (days +1 to +2) that does **not** hold in 2009-2022. That leaves the announcement day or night itself.
   - **Linnainmaa-Zhang (1985-2016):** the weeks before an announcement are **negative** on average (CAPM −1.36 bp a day, t = −2.36), but only in the two smallest size quintiles. In the largest quintile the pre-announcement weeks are +0.64 bp a day (t = 0.90, not significant).
   - **Aboody-Lehavy-Trueman (1971-2005):** past-12-month top-percentile winners earn **+1.58%** on days −4 to 0 and give back **−1.86%** on days +1 to +5 (attention buying, then reversal).
3. **Predicted dates.** They work at the month and roughly at the week, and lose information at the day.
   - Frazzini-Lamont: the prior-year month is right 80% of the time (93% for firms with four reports the year before). The prior-year method earns **61 bp a month (t = 5.30)** against **60 bp (t = 5.82)** with actual dates.
   - Barber et al.: expected-month and actual-month premia are not significantly different.
   - Savor-Wilson: the prior year's date plus 52 weeks lands in the right **week** under 50% of the time; their refined rule about 60%.
   - Gutierrez-Pfiffer: "on-time" reporters (within ±1 day of the predicted date and in the same week) earn 0.39% (t = 4.44), close to 0.42% for all.
   - **The miss is not random.** Firms that schedule later than expected report worse news (Johnson-So, JFQA 2018). Late announcers earn −0.45% (t = −4.89) against regular ones, early announcers +0.24% (Savor-Wilson draft). A rule on predicted dates mixes in the late (bad) reporters without knowing it.
4. **Trading costs.** No paper reports a net-of-cost EAP return. The global paper's summaries say turnover is about 100% a month and costs could eat "substantially all" of it in small stocks (PRACTITIONER digests). The large-stock premium is smaller but cheaper to trade.
5. **Funds.** I found **no ETF or fund launched to harvest the EAP.** Search results were only option-income ETFs launched near earnings dates (for example a covered-call Nvidia fund in May 2025), which are a different trade.

---

## 1. Paper records

### 1.1 Background

**Beaver, W. H. (1968), "The Information Content of Annual Earnings Announcements."** *Journal of Accounting Research* 6:67-92, doi 10.2307/2490070. [EconPapers](https://econpapers.repec.org/RePEc:bla:joares:v:6:y:1968:i::p:67-92). Record only (no abstract on the page).
- (snippet) Trading volume and return variability both rise around earnings announcements. Background only: it is about information content, not a return premium.

**Chari, V. V., R. Jagannathan and A. R. Ofer (1988), "Seasonalities in security returns: the case of earnings announcements."** *JFE* 21(1):101-121, doi 10.1016/0304-405X(88)90033-5; Minneapolis Fed Staff Report 110 (1987). [Minneapolis Fed page](https://www.minneapolisfed.org/research/staff-reports/seasonalities-in-security-returns-the-case-of-earnings-announcements). Abstract only.
- Small firms earn large positive abnormal returns around quarterly announcements, with a large rise in return variability. Good-news firms announcing early explains only part of it.
- **Large firms show no abnormal returns** around announcements and a much smaller rise in variability.
- Sample not on the page. This is the first warning that the effect may be a small-firm effect.

### 1.2 The attention / volume version

**Frazzini, A. and O. Lamont (2007), "The Earnings Announcement Premium and Trading Volume."** NBER Working Paper 13090 (May 2007), not peer-reviewed. [NBER](https://www.nber.org/papers/w13090). **Full text (via fetch).**
- **Question:** do stocks earn more in months they are expected to announce, and is it tied to volume and small-investor buying?
- **Data:** CRSP common stocks with Compustat announcement dates, 1972-2004 (returns 1973-2004); a fiscal-year-end version back to 1927. TAQ order flow 1993-2000.
- **Predicted-date method (the Lamont-Frazzini method):** the expected announcement **month** is the month the firm announced in a year earlier. Right 80% of the time; 93% for firms with four reports in the prior year. An alternative uses the four most common announcement months for the firm's fiscal year-end (73% right). Monthly portfolios mean buying about two weeks before and selling about two weeks after the expected date.
- **Size (value-weighted long-short, expected announcers minus others):**
  - Prior-year method, 1973-2004: **61 bp a month (t = 5.30)**, about 7% a year. Four-factor alpha essentially unchanged (0.613, t = 5.13).
  - Actual dates (not implementable): 60 bp (t = 5.82).
  - Sub-periods: 40 bp (1973-83, t = 2.21), 52 bp (1984-93, t = 3.79), **92 bp (1994-2004, t = 3.58)**: it grew to the end of their sample.
  - 1927-2004 (fiscal-year-end method): 52 bp (t = 5.91).
- **Event time (abnormal returns, actual dates):** days −10 to −2 **+24.9 bp (t = 8.19)**; days −1 to +1 **+21.0 bp (t = 7.13)**; day 0 alone +8.9 bp (t = 5.11); days +2 to +10 **+29.6 bp (t = 11.58)**; about 76 bp through day +10. Their words: "Most of the premium is not earned in the three-day window surrounding the announcement."
- **By size:** "not concentrated in small stocks". Prior-year method: **largest decile 62 bp a month (t = 3.48)**, smallest decile 2 bp (t = 0.27). With the other dating method the smallest decile earns 71 bp, so the size pattern depends on the method, and they warn that small-firm dates in Compustat are unreliable.
- **Cross-section:** stocks whose volume is concentrated in announcement months earn 153 bp (t = 6.34) against 39 bp (t = 1.79). Stocks with a high past premium keep earning it (top quintile 137 bp against 44 bp).
- **Mechanism claimed:** attention. Small-trade (retail-proxy) buying "soars on the announcement day"; institutions buy in the days before, peaking about a day ahead of retail. High-volume-concentration stocks give back part of the premium in other months, which they read as temporary price pressure. Risk (CAPM, factors, idiosyncratic volatility) does not explain it in their tests.
- **Costs:** not modelled ("before considering trading costs").
- **Limits:** working paper; order-flow evidence "suggestive"; sample ends 2004.

**Aboody, D., R. Lehavy and B. Trueman (2010), "Limited attention and the earnings announcement returns of past stock market winners."** *Review of Accounting Studies* 15(2):317-344, doi 10.1007/s11142-009-9104-9, peer-reviewed. [Springer](https://link.springer.com/article/10.1007/s11142-009-9104-9) (search snippet of the open-access article; I did not open the page). **UNVERIFIED in detail (snippet).**
- (snippet) 1971 to Q3 2005. Top-percentile past-12-month winners earn **+1.58%** market-adjusted on days −4 to 0 and **−1.86%** on days +1 to +5. Explanation: limited attention of smaller investors who buy recent winners just before the release.
- The clearest "pre-earnings run-up then reversal" result. It is about extreme winners, not the average stock.

### 1.3 The risk version

**Savor, P. and M. Wilson (2016), "Earnings Announcements and Systematic Risk."** *JF* 71(1):83-138, doi 10.1111/jofi.12361, peer-reviewed. [IDEAS record](https://ideas.repec.org/a/bla/jfinan/v71y2016i1p83-138.html) (record, no abstract); [vLex record](https://law-journals-books.vlex.com/vid/earnings-announcements-and-systematic-855658475) (record, DOI). Numbers from the [December 2011 draft](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Draft20111215p_edited.pdf): **full text (via fetch)**. The published headline (9.9% a year abnormal) is from a search snippet: UNVERIFIED.
- **Data:** Compustat quarterly dates, 1974-2009, NYSE/AMEX/Nasdaq, about 600,000 announcements.
- **Measure:** weekly long-short, firms announcing that week minus non-announcers.
- **Size:** **EW 0.39% a week (t = 14.31)**; **VW 0.23% a week (t = 5.67)**; alphas above 0.20% a week VW. EW by sub-period: 0.38% (1974-85), 0.46% (1986-97), 0.33% (1998-2009). "Not restricted to small stocks", but no large-firm split.
- **Expected dates:** same quarter last year plus 52 weeks; under 50% in the right week. Their adjusted rule reaches about 60%.
- **Timing:** early announcers +0.24% (t = 3.92) and **late announcers −0.45% (t = −4.89)** against regular ones (five-day abnormal returns).
- **Mechanism claimed:** announcements carry news about aggregate earnings that investors cannot fully separate from firm news, so announcers carry extra market risk at that moment. The announcement portfolio's return predicts next-quarter aggregate earnings growth (t = 2.48), and an announcement factor prices 40 test portfolios.
- **Costs:** not in what I read.

**Barber, B. M., E. T. De George, R. Lehavy and B. Trueman (2013), "The earnings announcement premium around the globe."** *JFE* 108(1):118-138, doi 10.1016/j.jfineco.2012.10.006, peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v108y2013i1p118-138.html) (abstract); [author PDF](https://webuser.bus.umich.edu/rlehavy/BDLT.pdf): **full text (via fetch).**
- **Data:** about 200,000 annual announcements, 28,772 firms, 46 countries, returns 1991-2010. Prior-year announcement month as the expected month (61-82% accurate by month).
- **US:** long-short **75.9 bp a month (t = 3.35)**. Firm-level VW across countries 59.7 bp.
- **By size:** small 113.9 bp, medium 95.9 bp, **large 41.2 bp**; small minus large 72.7 bp, significant. Large firms still positive.
- **Over time:** positive every year 1991-2010, significant in 16 of 20.
- **Window:** most of the return comes **before** the announcement: 6.88 bp a day before against 1.43 bp after; three-day window 13.92 bp.
- **Predicted against actual months:** 113.4 bp with actual months, not significantly different.
- **Mechanism:** strongest where idiosyncratic volatility rises most around announcements (uncertainty about the coming news). Attention is **rejected**: higher pre-announcement volume goes with a smaller premium. No link to aggregate earnings growth, and the long-short beta is about zero, which works against Savor-Wilson's systematic-risk story outside the US.
- **Costs:** (PRACTITIONER digests of this paper) turnover about 100% a month; costs could absorb most of it, especially in small stocks. [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/11/the-earnings-announcement-premium-around-the-globe-digest-summary) (snippet).

### 1.4 Newest evidence: has it shrunk?

**Heitz, A. R., G. Narayanamoorthy and M. Zekhnini (24 June 2020), "The Disappearing Earnings Announcement Premium."** Working paper (Tulane), not peer-reviewed. [SSRN 3296537](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3296537) (403 when fetched); [IIMB conference copy](https://www.iimb.ac.in/ARC2020/Papers/The_Disappearing_Earnings_Announcement_Premium.pdf): **full text (via fetch, first 100,000 of 124,000 characters).**
- **Data:** CRSP daily, 1994-2016, 2004 dropped.
- **Weekly announcer minus non-announcer:**

| Period | EW | VW |
|---|---|---|
| 1994-2016 | 20.5 bp (t = 5.18) | 20.4 bp (t = 3.26) |
| 1994-2003 | 43.4 bp (t = 8.22) | 32.6 bp (t = 3.51) |
| **2005-2016** | **0.3 bp (t = 0.05)** | **8.7 bp (t = 0.97)** |

- Firm-level regressions: the post-2004 drop is −35.7 bp a week (t = −13.92). Three-day and five-day windows give an implied post-2004 premium of about −2 to −8 bp (factor-adjusted).
- **Mechanism claimed:** the August 2004 SEC 8-K rule (four-business-day deadline, items up from 12 to 22) spread news across many filing dates. The premium "appears to have shifted from earnings announcement periods to 8-K filing periods": 8-K weeks earn about 19-32 bp more after 2004.
- **By size:** no split reported. The VW figure after 2004 is positive but insignificant.
- International: nine countries where the post-2004 premium persists.
- **Limits:** unpublished; the 8-K story is one explanation, not proven.

**Ogneva, M., J. Xia and T. Ye (March 2024), "Earnings News Spillovers and Risk Premium: Evidence from High-frequency Identification."** Working paper, not peer-reviewed. [PDF](https://ytgmyweb.s3.us-east-2.amazonaws.com/OXY_20240311.pdf): **full text (via fetch).**
- **Data:** weekly returns 1991-2022 with I/B/E/S dates; spillover tests on S&P 500 e-mini futures, 15-minute bars, 2004-2022, 41,755 announcement windows of the 500 largest firms (36,613 of them overnight).
- **Premium (actual dates, weekly, announcers minus non-announcers, weeks with fewer than five announcers skipped), after 2004, FF5 + momentum:**
  - **Top 500: 0.298% EW (t = 4.25), 0.300% VW (t = 3.90).**
  - **Top 100: 0.248% EW (t = 2.86), 0.228% VW (t = 2.42).**
  - **All stocks:** no significant abnormal return after 2004; per their Figure 1 the all-stock strategy "has not generated a positive return since 2011" while the largest stocks "continue to be profitable".
- **Mechanism claimed:** large firms' announcements move the index (absolute index returns 0.48 bp higher in announcement windows, about 7% of a normal 15-minute move), so their announcements carry market risk. This is Savor-Wilson's story, confined to the firms big enough to move the market.
- **Costs:** not discussed.
- **This directly contradicts Heitz et al. for large stocks after 2004.** Differences I can see: Ogneva et al. restrict to the top 500 or 100 and use factor alphas; Heitz et al. use all CRSP stocks to 2016.

**Gutierrez, R. C. and C. Pfiffer (31 August 2024), "The Earnings Announcement Premium across an Earnings Season."** Working paper (Oregon, Stanford GSB), not peer-reviewed. [PDF](https://www.rogutierrez.net/files/Earnings-AnnPrem_Aug2024.pdf): **full text (via fetch).**
- **Data:** 286,893 announcements, 11,445 firms, 1995 to Q1 2022; price above $5. **EW only**; no VW, no costs.
- **Main result:** only **initial reporters** (the first half of each season) earn it: announcement-week CAPM abnormal **0.42% (t = 4.41)**; follow-on reporters −0.13% (t = −1.31).
  - Initial reporters: 0.52% (t = 3.54) in 1995-2008, **0.30% (t = 2.73) in 2009-2022**. Calendar time, 200-firm filter: 0.64% then **0.36% (t = 3.26)**. "The follow-on premium is zero since 2008."
  - Week by week: about 0.61% in the season's first week, falling to 0.33% in the third; the fourth week is not significant.
- **By size:** small initial reporters 0.59% (t = 4.56), **large 0.16% (t = 2.36)**.
- **Window:** days −2 to −1: **−0.03% (t = −0.21)**, no pre-announcement premium. Days +1 to +2: 0.29% (t = 2.05), not holding in 2009-2022.
- **Predicted dates:** "on-time" reporters (within ±1 day of the predicted date, same week) 0.39% (t = 4.44) against 0.42% for all.
- **Mechanism claimed:** learning. Early reports teach investors about the economy (resolving systematic uncertainty); by later in the season there is little left to learn.

**Liu, H., Y. Mao, X. Tang and G. Zhou (October 2023), "Earnings Announcements: Ex-ante Risk Premia."** Working paper, AEA 2024 session, not peer-reviewed. [AEA page](https://www.aeaweb.org/conference/2024/program/paper/5GGEki7i): **full text (via fetch).**
- **Data:** **357 S&P 500 firms, 3,817 announcements, January 2010 to December 2021**; CRSP, OptionMetrics; dates where Compustat and I/B/E/S agree. Announcements during trading hours (about 8%) dropped. Day 0 is the last session before the news: the release day for after-close reports (48%), the prior session for pre-open reports (44%).
- **Ex-ante premium from options:** **15 bp per announcement** on average ("highly significant"); volatility of the estimate 16 bp (14 bp across firms, 9 bp across time). **Below-median size about 20 bp, above-median about 10 bp.** About 14 bp excluding post-COVID announcements.
- **Realized:** close of day 0 to close of day 1 (the session that contains the news), **12 bp** mean (median 7 bp, s.d. 3.86%), against **4 bp** on non-announcement days. No t-statistic given; about 1.9 for the 12 bp by my arithmetic.
- **Sorting on the ex-ante premium:** top tercile 31 bp, bottom −1 bp, spread **32 bp (t = 2.10)** over day 0 to 1.
- **This is the cleanest large-stock, post-2010 number found.** It also says the premium can be ranked ahead of time with option prices, which the lab does not have.

**Linnainmaa, J. T. and C. Y. Zhang (November 2018), "The Earnings Announcement Return Cycle."** Working paper (USC), AEA 2019 session, not peer-reviewed. [AEA page](http://www.aeaweb.org/conference/2019/preliminary/paper/YrbKK6Zn): **full text (via fetch).**
- **Data:** 1985-2016, stocks with at least five analysts.
- Stocks earn **negative** abnormal returns in the weeks **before** announcements and positive ones after. Pre-announcement CAPM −1.36 bp a day (t = −2.36). About half is explained by an analyst-optimism cycle.
- **By size (four-factor, bp a day):** largest quintile pre +0.64 (t = 0.90), post +1.43 (t = 2.20); smallest quintile pre −2.30 (t = −2.44), post +4.61 (t = 5.13). In the largest stocks neither leg is strong.
- The full-sample EAP from two weeks before to one week after is about 20 bp.

### 1.5 Options and announcement risk

**Dubinsky, A., M. Johannes, A. Kaeck and N. J. Seeger (2019), "Option Pricing of Earnings Announcement Risks."** *RFS* 32(2):646-687, doi 10.1093/rfs/hhy060, peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v32y2019i2p646-687..html). Abstract only.
- Options price a separate announcement-day jump in volatility. It is "quantitatively large", varies over time and predicts realized volatility. (snippet, conference slides) implied announcement jump volatility tends to exceed what is realized: a volatility premium on the option side.

**Gao, C., Y. Xing and X. Zhang (2018), "Anticipating Uncertainty: Straddles around Earnings Announcements."** *JFQA* 53(6):2587-2617, peer-reviewed. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v53y2018i06p2587-2617_00.html). Abstract only.
- At-the-money straddles bought 3 days before the announcement and held to it earn **3.34%** on average (highly significant), although straddles usually lose. More so in smaller, more volatile, less traded firms. They read it as investors underestimating announcement uncertainty. This is on the option side; it argues against a large stock-side premium for bearing announcement risk (my inference: if investors underprice the risk, they are not demanding a large premium for it).

**Johnson, T. L. and E. C. So (2018), "Time Will Tell: Information in the Timing of Scheduled Earnings News."** *JFQA* 53(6):2431-2464, doi 10.1017/S0022109018000492, peer-reviewed. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v53y2018i06p2431-2464_00.html). Abstract only.
- Firms that schedule announcements **later than expected** go on to report worse news than those scheduling earlier. Stock prices do not reflect this until the announcement itself; options do. (snippet) Calendar-time alphas of 62-138 bp a week for advancers minus delayers, using Wall Street Horizon calendar data.
- **For predicted dates:** the gap between the predicted and the scheduled date carries news. A rule that only knows the predicted date cannot see it.

### 1.6 Practitioner

**Torres H, N. (21 August 2026), "Every earnings reaction in the current S&P 500 since 2006, measured against the index."** Substack "What Works in Trading?", PRACTITIONER. [Post](https://whatworksintrading.substack.com/p/every-earnings-reaction-in-the-current). Full page.
- 503 current members, 36,369 scored reports, September 2006 to August 2026. Close before the report to close of the session after (two sessions), minus SPY.
- **+36.2 bp per report (t = 11.18).** Positive in 18 of 19 full years 2006-2024 (exception 2021, −2.1 bp). **2025: −34.7 bp (t = −2.15, n = 1,985).** 2026 to date: +21.3 bp (t = 1.03). 52.7% of reports closed higher.
- **Survivorship:** current members only, so firms that failed or left are missing; the author calls 36 bp an upper bound.
- Useful mainly for the recent years: the largest-stock premium was negative in 2025.

### 1.7 Not found

- **A fund or ETF** that buys stocks before scheduled earnings: none found (search turned up only option-income ETFs launched near a report).
- **A net-of-cost EAP result** in any paper: none found.
- **A study of the 2020s in the largest stocks with VW returns and day-by-day windows:** none beyond Liu et al. (to 2021), Ogneva et al. (to 2022) and the Substack (to 2026).
- Chen-Zimmermann's open-source anomaly list has no EAP signal (checked their signal list; only the post-announcement "AnnouncementReturn" and "EarningsStreak").

---

## 2. Own sample, after the sample, after publication

| Study | Own sample | Later years | Large stocks |
|---|---|---|---|
| Chari et al. 1988 | Pre-1988 | — | **None** in large firms |
| Frazzini-Lamont 2007 | 1973-2004: 61 bp/month VW, rising to 92 bp in 1994-2004 | — | Largest decile 62 bp/month (t = 3.48) |
| Savor-Wilson 2016 | 1974-2009: 0.23%/week VW | — | "Not restricted to small stocks" |
| Barber et al. 2013 | US 1991-2010: 76 bp/month | — | Large 41 bp/month |
| Heitz et al. 2020 | 1994-2003: 33 bp/week VW | **2005-2016: 8.7 bp VW (t = 0.97), 0.3 bp EW** | No split |
| Ogneva et al. 2024 | Post-2004 | Largest stocks still profitable after 2011 (figure) | **Top 500: 0.30%/week VW (t = 3.9); top 100: 0.23% (t = 2.4)** |
| Gutierrez-Pfiffer 2024 | 1995-2022 | Initial reporters 0.30% (2009-2022); follow-on zero since 2008 | Large 0.16% (t = 2.36), EW |
| Liu et al. 2023 | S&P 500 2010-2021 | Ex-ante 14 bp excluding COVID | 15 bp ex-ante (10 bp larger half); realized 12 vs 4 bp |
| Substack 2026 | S&P 500 (survivors) 2006-2026 | 2021 −2 bp; **2025 −35 bp**; 2026 +21 bp | All large |

After publication (2007 working paper, 2013 and 2016 journal articles): the broad, all-stock, equal-weighted premium shrank to about zero after 2004-2011 (Heitz et al.; Ogneva et al.'s full sample). What remains is reported in large and early-reporting firms (Ogneva et al.; Gutierrez-Pfiffer), at about 10-30 bp per event, from working papers only.

## 3. Conflicting findings

- **Small or large firms?** Chari et al. (to 1988): only small firms. Frazzini-Lamont: largest decile strongest under one dating method. Barber et al.: small firms strongest, large still positive. Ogneva et al.: after 2004, **only** the largest firms. These cannot all be the same effect in the same years.
- **Gone or alive after 2004?** Heitz et al.: gone (VW 8.7 bp, t = 0.97, to 2016). Ogneva et al.: alive in the top 500 (VW 30 bp, t = 3.9). Gutierrez-Pfiffer: alive for initial reporters (30 bp, 2009-2022), dead for the rest.
- **Before or at the announcement?** Frazzini-Lamont and Barber et al. (older samples): mostly before. Gutierrez-Pfiffer (to 2022): nothing on days −2 to −1. Linnainmaa-Zhang: the weeks before are negative (small stocks) or flat (large). Liu et al.: the release session.
- **Attention or risk?** Frazzini-Lamont: attention (volume, retail buying). Barber et al.: attention rejected; idiosyncratic-volatility rise. Savor-Wilson and Ogneva et al.: systematic risk. Gutierrez-Pfiffer: learning about the economy early in the season. Gao-Xing-Zhang: investors under-price announcement uncertainty in options, which sits awkwardly with a risk premium paid on the stock.
- **Recent years:** the Substack's survivor-biased series is negative in 2021 and 2025.

## 4. Verdict

**CONTESTED.** The broad premium was large and robust to about 2004 and appears to have vanished in all-stock samples since; for the largest US stocks after 2010, working papers disagree between about zero (Heitz et al., to 2016) and 23-30 bp a week (Ogneva et al.), with the cleanest S&P 500 estimate (Liu et al., 2010-2021) at about 8-15 bp per event, and no peer-reviewed post-2010 large-stock test and no net-of-cost result.

## 5. State variables named by the literature

- **Firm size and index weight.** Pre-2004: larger in small firms (Chari et al.; Barber et al.). Post-2004: only in the largest firms (Ogneva et al.). Liu et al.: ex-ante premium 10 bp above median size, 20 bp below.
- **Position in the earnings season.** Initial reporters (first two to three weeks) earn it; follow-on reporters do not since 2008 (Gutierrez-Pfiffer).
- **Early or late against the expected date.** Late schedulers report worse news (Johnson-So); late announcers −0.45%, early +0.24% (Savor-Wilson draft).
- **Option-implied announcement risk.** The ex-ante premium from options ranks stocks: top tercile 31 bp, bottom −1 bp (Liu et al.). Implied announcement jump volatility (Dubinsky et al.).
- **Rise in idiosyncratic volatility at announcements** (Barber et al.).
- **Volume concentration in announcement months and the stock's own past premium** (Frazzini-Lamont; Savor-Wilson persistence).
- **Past 12-month return:** extreme winners run up in days −4 to 0 and reverse (Aboody et al.).
- **Analyst optimism cycle** (Linnainmaa-Zhang).
- **8-K filing frequency** and the 2004 8-K rule (Heitz et al.).
- **Economic uncertainty** (Gutierrez-Pfiffer report a link to weekly premium size; direction as given in their Table 6).
- **Calendar year / regime:** negative in 2021 and 2025 for current S&P 500 members (PRACTITIONER).

## 6. What the lab can and cannot measure

- **Can, from price bars:** size and index weight; past returns; volume concentration around past announcement-like spikes; overnight against intraday paths in minute bars; a predicted date if past dates exist.
- **Cannot without a new source (the owner's yes):** actual announcement dates and times (before open or after close). SEC EDGAR 8-K Item 2.02 gives dates after the fact (section 2.11 of the 2026-11-29 note); a forward calendar (the firm's own scheduling notice, or a vendor such as Wall Street Horizon) is what tells late from early. Option-implied announcement risk needs options data.
- **Look-ahead hazard:** using actual dates or release times that were not yet public at entry. Predicted-from-last-year dates avoid it but hit the right week only about 50-60% of the time (Savor-Wilson), and the misses are informative (Johnson-So).
- **Events a year:** about 800 in the top 200 (4 a year each; my estimate, T0, as in the 2026-11-29 note).
- **Size against costs:** about 10-15 bp gross per event (my reading of Liu et al.) against a 2 bp round trip, before any check that it survives in 2022-2026.

## 7. Could not verify, or not chased

- Savor-Wilson's published abstract (9.9% a year): snippet only; Wiley returned 403.
- Aboody et al.: snippet only.
- The last 24,000 characters of Heitz et al. and the last third of Ogneva et al.'s text were not read for anything beyond the points above.
- Whether Liu et al.'s "day 0 to day 1" is close-to-close (it reads that way, not confirmed in a table).
- Ogneva et al.'s Figure 1 (post-2011 performance) was described in text only.
- Not chased: Engelberg-McLean-Pontiff (2018) on anomaly returns on news days; So-Wang (2014) on reversals around announcements; any 2023-2026 SSRN papers on retail (Robinhood) buying before earnings in large stocks.
