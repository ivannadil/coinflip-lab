# Pre-release drift, "sell the news" and implied volatility around scheduled US macro releases (CPI, payrolls, PPI, retail sales, GDP, ISM, FOMC, Treasury refunding)

_Compiled 2026-11-29 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; many numbers come from abstracts, landing pages or search-engine excerpts of PDFs, not full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

**What I could read.** No PDF could be turned into text in this session: every PDF fetch came back as compressed binary, and local rendering was unavailable. Each entry below therefore rests on an HTML abstract page (journal, IDEAS/EconPapers, NBER, Federal Reserve, NY Fed, BIS, SSRN listing) or on search-engine excerpts of the PDF. Each entry says which. Numbers marked **(excerpt)** were seen only in a search-engine excerpt of the paper, not on a page I opened. I read no full texts.

**Already in the lab (not redone):** SPY from the close before an FOMC day to its close; SPY on CPI and payroll days (close before to close of day); the 2026-11-21 calendar file's entries on Lucca-Moench, Cieslak-Morse-Vissing-Jorgensen, Kurov-Wolfe-Gilbert and Savor-Wilson / Ai-Bansal-Guo. Only material that is new is added here.

---

## 1. Timing: what each paper's window contains

CPI and the Employment Situation are released at 8:30 a.m. ET, before the 9:30 ETF open. Faust-Wright say macro releases "mostly come out at 8:30am". The release times of ISM (10:00 a.m.) and the FOMC statement (2:00 p.m. in recent years) used below are market convention. I did not confirm them from a source opened in this session, so check them against the lab's calendars.

| Paper | Event | Window as defined by the paper | Includes the release? | What regular-hours ETF bars can reproduce |
|---|---|---|---|---|
| Lucca-Moench (2015) | FOMC | 2 p.m. day before → 2 p.m. announcement day (24 h ending just before the statement, per the earlier note) | No | close(t−1)→14:00(t) with the lab's minute bars since 2016; before 2016 only close(t−2)→close(t−1) as a proxy |
| Lucca-Moench Liberty Street update (2018) | FOMC with press conference, 2011–2018 | Open of the day before → about lunchtime on announcement day | No | open(t−1)→~12:00(t) with minute bars |
| Hu-Pan-Wang-Zhu (2022) | Payrolls, ISM, GDP (and FOMC) | Previous 4 p.m. close → 5 minutes before the release **(excerpt)** | No | For 8:30 releases the window ends at 8:25, before the ETF open. It cannot be traded or measured with regular-session bars. close(t−1)→open(t) adds the 8:30–9:30 reaction. For a 10:00 release (ISM) the window ends at 9:55, so close(t−1)→9:55 can be measured with minute bars |
| Kurov-Sancetta-Strasser-Wolfe (2019) | 20–30 releases | The last ~30 minutes before the official release time | No | Only for releases inside 9:30–16:00 (10:00 releases such as ISM). 8:30 releases fall in pre-market |
| Savor-Wilson (2013); Ai-Bansal-Guo (2023) | CPI, PPI, employment, FOMC | Close of day before → close of release day | **Yes** (the 8:30 number falls inside the window) | close(t−1)→close(t) (already tested by the lab) |
| Cieslak-Morse-Vissing-Jorgensen (2019) | FOMC cycle | Day 0 = scheduled announcement day (second day of a two-day meeting). Week 0 = days −1 to +3, week 2 = days 9–13, week 4 = days 19–23, week 6 = days 29–33 (CFA Institute digest summary; check the paper) | Week 0 includes the announcement | Daily bars suffice |
| Neuhierl-Weber (2020) | FOMC | Drift starts about 25 days before the meeting and continues 15 days after | Yes | Daily bars, plus a measure of the upcoming policy surprise |
| Pan-Peng (WP 2025/26) | FOMC, Treasuries | FOMC[−1]: the trading day before the announcement (daily yields) **(excerpt)** | No | IEF/TLT close(t−2)→close(t−1) |
| Wang-Zhao (2024) | Treasury quarterly refunding announcement (TRA) | The day before the TRA | No | IEF/TLT daily bars **plus a TRA date list (download)** |
| Indriawan-Jiao-Tse (2021) | FOMC, bond futures | Post-announcement drift lasting about 15 days | n/a (after) | Daily bars; the direction depends on the sign of the surprise |
| Fernandez-Perez-Frijns-Tourani-Rad (2017) | FOMC, VIX | VIX falls for about 45 minutes after the statement **(excerpt)** | After | Intraday VIX is not in the lab; daily VIX shows only the close-to-close change |
| Hu et al. (VIX) | FOMC | VIX builds up over up to 6 business days before **(excerpt)** | Before | Daily VIX, close(t−6)→close(t−1) |
| Londono-Samadi (2025) | CPI, NFP, FOMC, GDP | Option forward premium spanning the release, averaged over the week before | Before (ex-ante) | Needs SPX daily-expiry option data (download); not in the lab |

---

## 2. Paper records

### A. Returns before the number (the "buy the rumor" leg)

**A1. Lucca, D. and E. Moench (2015), "The Pre-FOMC Announcement Drift."** *Journal of Finance* 70(1):329–371, peer-reviewed, doi 10.1111/jofi.12196. NY Fed SR 512 (2011, rev. 2013): https://www.newyorkfed.org/research/staff_reports/sr512.html
- New relative to the lab's earlier note: the abstract says that **other major US macro announcements do not give rise to pre-announcement excess equity returns**, and that there is **no pre-FOMC effect in Treasuries or money-market futures**. The drift is larger when the curve is flat, VIX is high and past pre-FOMC returns were high. The authors find no reversal in later days (search excerpt of the PDF).
- Read: NY Fed abstract page (paraphrased by the fetch tool).

**A2. Hu, G. X., J. Pan, J. Wang and H. Zhu (2022), "Premium for Heightened Uncertainty: Explaining Pre-Announcement Market Returns."** *JFE* 145(3):909–936, peer-reviewed. NBER w25817 (May 2019, rev. March 2021; earlier title "Solving the FOMC Puzzle"): https://www.nber.org/papers/w25817 ; https://econpapers.repec.org/RePEc:eee:jfinec:v:145:y:2022:i:3:p:909-936
- **Question:** Do releases other than FOMC have a pre-announcement return, and why?
- **Data/sample:** Sept 1994–May 2018 **(excerpt)**. Index futures, so the overnight session can be measured. The instrument was not confirmed on an opened page.
- **Window:** 4 p.m. previous close → 5 minutes before the release **(excerpt)**. It excludes the release.
- **Size:** payrolls **10.1 bp**, ISM **9.1 bp**, GDP **7.5 bp** per event, "all statistically significant" (t-statistics not seen), against **0.69 bp** on non-announcement overnights **(excerpt)**. The abstract says these returns come "with no abnormal variance". Post-announcement returns are small and insignificant despite high variance (search summary). The paper also reports that VIX builds up over up to 6 business days before FOMC announcements, and that returns are disproportionately large on days after large VIX spike-ups.
- **Mechanism claimed:** "impact uncertainty", meaning uncertainty about how much the news will move prices. It builds before the release and is resolved before the number comes out.
- **Costs:** none.
- **Limits:** CPI is not named in the abstract, so whether CPI shows the pattern is **UNVERIFIED**. The sample ends in 2018 and I found no later test. For 8:30 releases the window cannot be reached with regular-hours ETF trading.
- **Why it matters for "sell the news":** in this paper the mean return accrues *before* the number and the variance *after* it. That is the statistical version of the owner's saying. It directly contradicts Lucca-Moench's null for non-FOMC releases. The authors attribute the earlier null to measuring only regular-session returns.
- **Read:** NBER abstract page. Numbers come from search excerpts of the PDF.

**A3. Kurov, A., A. Sancetta, G. Strasser and M. H. Wolfe (2019), "Price Drift Before U.S. Macroeconomic News: Private Information about Public Announcements?"** *JFQA* 54(1):449–479, peer-reviewed. https://econpapers.repec.org/RePEc:cup:jfinqa:v:54:y:2019:i:01:p:449-479_00
- **Data:** second-by-second E-mini S&P 500 and 10-year T-note futures, January 2008–March 2014, 30 announcements (2017 draft, **excerpt**).
- **Finding:** prices start moving in the direction of the coming surprise about **30 minutes** before release. The pre-release drift averages about **40% of the total price adjustment**. The published abstract says 9 of 20 market-moving announcements show it. Other versions say "7 of 21" and "12 of 18", so the count changed across versions. The abstract does not name which announcements.
- **Mechanism:** leakage, plus superior forecasting from proprietary data.
- **Limits:** the sample ends in 2014. It is direction-of-surprise drift, not a positive premium, so a long-only rule cannot use it without knowing the surprise.
- **Read:** EconPapers abstract; sample from an excerpt.

**A4. Kurov, A., A. Sancetta and M. H. Wolfe (2022), "Drift Begone! Release policies and preannouncement informed trading."** *Journal of International Money and Finance* 128:102718, peer-reviewed, doi 10.1016/j.jimonfin.2022.102718. https://ideas.repec.org/a/eee/jimfin/v128y2022ics0261560622001218.html
- **Finding:** when the UK ended pre-release access to official data in 2017, the pre-announcement drift weakened and the reaction at the official release time grew stronger **(excerpt)**.
- **Relevance:** the 30-minute drift depends on release policy. In the US, the University of Michigan and Thomson Reuters ended paid early release of the sentiment index in July 2013 (news history via search; not a paper). I found no study of US policy changes after 2014.
- **Read:** search excerpts only. **UNVERIFIED** beyond the title, authors and DOI.

**A5. Cocoma, P. (2026), "Disagreement and Scheduled Announcements: Explaining the Pre-Announcement Drift."** *JFQA* 61(4):1723–1764 (online September 2025), peer-reviewed, doi 10.1017/S0022109025102160. https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/disagreement-and-scheduled-announcements-explaining-the-preannouncement-drift/D95FE7194D48A9430B26876EDEBBA9C3
- A theory paper. Investors who disagree "optimally decide to stop learning when an announcement is imminent", which raises the risk premium just before the announcement. The model predicts an upward pre-announcement drift *regardless of content*, with low volatility and low volume.
- There is no new empirical sample on the page. Read: abstract.

**A6. Monaco, E. and L. M. Murgia (2023), "Retail attention and the FOMC equity premium."** *Finance Research Letters* 53:103597, peer-reviewed, doi 10.1016/j.frl.2022.103597. https://ideas.repec.org/a/eee/finlet/v53y2023ics1544612322007735.html
- Google search attention builds the day before FOMC, stays flat through the event and drops right after. Attention "contributes to and heightens" the FOMC equity premium. The authors explicitly do not claim causality. No sample period or magnitudes on the page. Read: abstract.

### B. Holding through the number: the announcement-day premium and what comes after

**B1. Savor, P. and M. Wilson (2013).** *JFQA* 48(2):343–375, peer-reviewed. https://ideas.repec.org/a/cup/jfinqa/v48y2013i02p343-375_00.html
- Events: CPI, **PPI**, employment and FOMC days, 1958–2009. Excess return is 11.4 bp on announcement days against 1.1 bp on other days, and over 60% of the cumulative annual excess return is earned on 13% of days (search excerpts).
- Window: close to close, so it **includes** 8:30 releases. Read: excerpts. The lab already holds the details.

**B2. Ai, H., R. Bansal and H. Guo (2023), "Macroeconomic Announcement Premium."** NBER w31923 (Nov 2023, rev. Dec 2023), working paper. https://www.nber.org/papers/w31923
- New detail **(excerpt)**: sample 1961–2023. The event set is the top 5 pre-scheduled monthly-or-less-frequent announcements by Bloomberg attention, with PPI and CPI combined into one "inflation" event. A secondary write-up gives **16.33 bp per announcement from January 2020 to August 2023**, against 10.68 bp in the full sample. I could not confirm this in the paper.
- Read: abstract page.

**B3. Ernst, R., T. Gilbert and C. Hrdlicka, "More than 100% of the equity premium: How much is really earned on macroeconomic announcement days?"** University of Washington working paper (drafts July 2021; AEA 2022 program), not peer-reviewed as far as I found. https://aeaweb.org/conference/2022/preliminary/paper/ktNibY2Y
- **(excerpt)** Their concentration measure averages 31.4% for the three macro variables, against 12.4% for random days of the same count. Day-of-month fixed effects do not remove it. The CAPM's good fit on those days reflects high ex-post market returns, not special risk.
- Read: search excerpts only. **UNVERIFIED** in detail.

**B4. Anonymous on the pages I saw, "Is There a Macro-Announcement Premium?"** *Management Science* (2025/26), peer-reviewed, doi 10.1287/mnsc.2024.06960. https://pubsonline.informs.org/doi/10.1287/mnsc.2024.06960 (403 when fetched)
- **(excerpt of the abstract)** The large average announcement-day return is mostly the monetary-policy surprise plus small-sample components that "do not average out in-sample", so the estimated premium is small. Conditional volatility "hardly falls" on announcement days. Models without an announcement premium fit the joint return-volatility pattern; models with one do not.
- **Authors UNVERIFIED.** Read: search excerpt of the abstract only.
- **This conflicts directly with B1–B3.**

**B5. Zhang, C. and S. Zhao (2023), "The macroeconomic announcement premium and information environment."** *Journal of Monetary Economics* 139:55–73, peer-reviewed, doi 10.1016/j.jmoneco.2023.06.005. https://ideas.repec.org/a/eee/moneco/v139y2023icp55-73.html
- The premium is high when risk is high, but low when the information environment is poor, because a poor environment hampers learning. The authors link this to business cycles. No numbers on the page. Read: abstract.

**B6. Fisher, A., C. Martineau and J. Sheng (2022), "Macroeconomic Attention and Announcement Risk Premia."** *RFS* 35(11):5057–5093, peer-reviewed, doi 10.1093/rfs/hhac011. https://ideas.repec.org/a/oup/rfinst/v35y2022i11p5057-5093..html
- News-based attention indices for unemployment, monetary policy, inflation and other topics predict announcement risk premia **and implied-volatility changes**. The effect is largest for unemployment and FOMC. Read: abstract via search and the IDEAS listing.

**B7. Kroner, T. N. (2025), "How Markets Process Macro News: The Importance of Investor Attention."** FEDS 2025-022 (March 2025), Fed working paper, not peer-reviewed. https://www.federalreserve.gov/econres/feds/how-markets-process-macro-news-the-importance-of-investor-attention.htm
- **Finding (abstract):** in intraday data, market reactions to CPI surprises rose sharply during the 2021–2023 inflation surge in bond yields, market-implied inflation expectations and other assets. Reactions to other releases were largely unchanged. Attention around CPI was exceptionally high, and higher pre-release attention predicts stronger reactions. Attention matters similarly for the Employment Report and Fed announcements. **Markets tend to overreact to high-attention announcements.** A search excerpt adds that CPI's impact on yields was "more than an order of magnitude stronger" in the high-inflation period.
- **Relevance:** this is the clearest regime evidence. It is about reaction size and overreaction, not signed average returns. The overreaction finding is relevant to the lab's existing report-morning fade.
- Read: Fed abstract page; the order-of-magnitude figure is an excerpt.

**B8. Gu, C., A. Kurov and M. H. Wolfe (2018), "Relief Rallies after FOMC Announcements as a Resolution of Uncertainty."** *Journal of Empirical Finance* 49:1–18, peer-reviewed, doi 10.1016/j.jempfin.2018.08.003. https://ideas.repec.org/a/eee/empfin/v49y2018icp1-18.html
- **(excerpt)** Uncertainty measures are higher on FOMC days with an SEP and a press conference. Positive **post**-announcement returns on those days disappear once the VIX change is controlled for. On the days that matter, the after-the-news leg is a relief rally tied to the fall in VIX.
- Read: search excerpts.

**B9. Practitioner tallies (PRACTITIONER, small samples, mostly absolute moves rather than signed returns).**
- Market Rebellion (2022): FOMC days ±1.88% against CPI days ±1.60%. https://marketrebellion.com/news/fomc-cpi-analysis-how-much-does-the-fed-move-the-market
- Dow Jones data via Futunn: 2022 CPI days averaged 1.9% moves (search excerpt only).
- Russell Rhoads (Substack, 10 Dec 2023), last 12 events: SPX ±0.64% on CPI days against ±1.07% on average days, and FOMC days ±1.20% against ±0.84%. One-day ATM straddles underpriced the last two FOMC moves. https://russellrhoads.substack.com/p/historical-index-and-option-price
- These conflict with one another and say nothing about the sign of the drift.

### C. Implied volatility before and after releases

**C1. Ederington, L. and J. H. Lee (1996), "The Creation and Resolution of Market Uncertainty: The Impact of Information Releases on Implied Volatility."** *JFQA* 31(4):513–539, peer-reviewed. https://ideas.repec.org/a/cup/jfinqa/v31y1996i04p513-539_02.html
- In T-bond, Eurodollar and DM options, implied volatility rises before scheduled releases (employment report, PPI and others) and falls after them. Unscheduled news pushes it up. The Friday fall and Monday rise in implied volatility come from the weekday pattern of scheduled releases. Read: search excerpts of the abstract.

**C2. Beber, A. and M. Brandt (2006), "The Effect of Macroeconomic News on Beliefs and Preferences: Evidence from the Options Market."** *JME* 53(8):1997–2039, peer-reviewed. NBER w9914: https://www.nber.org/papers/w9914
- Releases reduce the uncertainty in the option-implied distribution's second moment **regardless of content**. Higher moments move with good or bad news. Read: excerpts.

**C3. Fernandez-Perez, A., B. Frijns and A. Tourani-Rad (2017), "When no news is good news – The decrease in investor fear after the FOMC announcement."** *Journal of Empirical Finance* 41:187–199, peer-reviewed. https://econpapers.repec.org/RePEc:eee:empfin:v:41:y:2017:i:c:p:187-199
- **(excerpt)** VIX and VIX futures fall at the FOMC announcement. The fall is gradual over about **45 minutes**, about 3% for VIX and 1.4% for the front future. It is inversely related to the rise in realized volatility. Read: excerpts.

**C4. Knox, B., J. M. Londono, M. Samadi and A. Vissing-Jorgensen, "Equity Premium Events."** Working paper (Aug 2024; Aug 2025 draft on the AEA 2026 program), not peer-reviewed. https://business.rutgers.edu/sites/default/files/documents/mehrdad-samadi.pdf ; https://www.aeaweb.org/conference/2026/program/paper/Nny5ieGN
- **(excerpt)** Uses daily SPX expirations to find days with abnormally high option-implied equity premia. The 39 most significant events include 13 FOMC meetings, 9 CPI releases and 7 payroll releases. **Abnormal premia for FOMC and CPI rose notably in 2022 and 2023.** Event days account for a much *smaller* share of the total expected return than realized-return studies (B1–B3) imply.
- Read: search excerpts only (the PDFs did not decode). **UNVERIFIED** numbers.

**C5. Londono, J. M. and M. Samadi (2025), "Which Days Matter for Global Equity Markets? Using Options to Price Events in the Global Calendar."** FEDS Notes, 3 Oct 2025, Fed note. https://www.federalreserve.gov/econres/notes/feds-notes/which-days-matter-for-global-equity-markets-using-options-to-price-events-in-the-global-calendar-20251003.html
- **Method:** forward premium = LVIX from options spanning the release minus options expiring just before it, averaged over the week before. Sample September 2023–July 2025, excluding the April–May 2025 tariff days.
- **US-equity event coefficients (bp annualized, t):** US CPI **45 (10.4)**, FOMC **49 (4.7)**, payrolls **53 (8.8)**, GDP **4 (0.5)**. The text and the table disagree on whether 53 belongs to FOMC or payrolls.
- **Relevance:** option prices *after* the 2021–23 surge still charge a premium for CPI, payroll and FOMC days, but not for GDP.
- Read: full HTML note.

**C6. Practitioner evidence on vol "crush" around CPI (PRACTITIONER).** CME Group, Hedgeye (citing Tier1 Alpha) and Nasdaq/ORATS describe short-dated implied volatility ramping into CPI and falling sharply after it. Short-term hedges come off after the print. CME's event-volatility tool put the implied E-mini move at about 55 points for one CPI. Sources: https://cmegroup.com/openmarkets/interest-rates/2023/How-CPI-Drives-Interest-Rate-Volatility.html ; https://www.nasdaq.com/articles/overlooked-macro-event-why-cpi-crucial-zero-week-0wte-traders . Read: search summaries.

### D. Pre-FOMC drift decay and the FOMC cycle after publication

**D1. Kurov, A., M. H. Wolfe and T. Gilbert (2021), "The disappearing pre-FOMC announcement drift."** *FRL* 40:101781, peer-reviewed, doi 10.1016/j.frl.2020.101781. https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html
- New detail: the sample runs to **December 2019**. The drift "essentially disappeared after 2015" for meetings **with and without** press conferences, and the authors suggest reduced uncertainty. A concurrent study by Ben Dor and Rosa finds no pre-FOMC drift from April 2011 to December 2017. I know of it only as cited in a search excerpt, so it is **UNVERIFIED**.
- "Cited by" on IDEAS lists: Hu et al. (2022), Monaco-Murgia (2023), Marmora (2025, *JEBO* 234), Wang-Zhao (2024), and Yun-Kwon (2023).

**D2. Lucca, D. and E. Moench (26 Nov 2018), "The Pre-FOMC Announcement Drift: More Recent Evidence."** Liberty Street Economics, Fed blog. https://libertystreeteconomics.newyorkfed.org/2018/11/the-pre-fomc-announcement-drift-more-recent-evidence.html
- **April 2011–June 2018:** the drift survived only at meetings with a Chair press conference. It was about **40 bp from the open of the day before to about lunchtime on announcement day**, plus about **30 bp more by the end of the press conference**. It now starts on the *morning* of the day before. At non-press-conference meetings it was insignificant and post-statement returns were negative but insignificant.
- The authors read the earlier start as possible arbitrage, which "should eventually fade". From 2019 every meeting has a press conference.
- **Conflict with D1:** in 2016–2018 the two disagree on press-conference meetings.
- Read: full blog post.

**D3. Neuhierl, A. and M. Weber (2020), "Monetary Momentum."** BFI working paper (9 April 2020). Publication status not checked. https://bfi.uchicago.edu/working-paper/monetary-momentum
- Stocks drift up from about **25 days before** expansionary surprises and down before contractionary ones. The cumulative gap is about **2.5% by the decision** and **over 4.5% by 15 days after**. The effect is stronger when uncertainty is high. Cumulative pre-meeting returns predict the surprise, and a simple strategy raises the Sharpe ratio about fourfold over buy-and-hold.
- No sample period on the page; no costs.
- Data need: a measure of the coming surprise, such as fed funds futures, which would have to be downloaded. The lab's 13-week T-bill is a possible but untested proxy.
- Read: abstract page.

**D4. Arif, S., Z. Da and W. Lin (2025), "Informative Price Pressure."** Working paper (12 Feb 2025). https://www3.nd.edu/~zda/FOMC.pdf
- **(excerpt)** The average return on the day before recent FOMC meetings predicts the market **negatively** for up to two years. A one-standard-deviation (0.43%) lower average pre-FOMC return goes with about 15.5% higher returns over two years. The authors read pre-FOMC dips as informed hedging.
- This is a slow state variable, not an event trade. Read: excerpts only, **UNVERIFIED**.

**D5. Cieslak, A., A. Morse and A. Vissing-Jorgensen (2019), "Stock Returns over the FOMC Cycle."** *JF* 74(5):2201–2248, peer-reviewed. https://econpapers.repec.org/RePEc:bla:jfinan:v:74:y:2019:i:5:p:2201-2248 ; SSRN 2687614.
- After the paper's sample (1994–2016), the authors say the pattern held in 2014–2016, after their first draft (keynote slides, excerpt).
- CXO Advisory (PRACTITIONER, 19 Sept 2016) summarises the paper's 1994–2015 test: even-week holding earned 11.8% excess a year (SD 13.3%, Sharpe 0.88) against 8.3% for buy-and-hold (Sharpe 0.43). Returns are gross and imply about 26 round trips a year. https://www.cxoadvisory.com/calendar-effects/hold-stocks-only-during-fomc-even-weeks
- **I found no independent test of the even-week pattern on data after 2016.** That makes the lab's own test the first post-publication test I know of.

**D6. Nagel, S. and Z. Xu (2024), "Movements in Yields, not the Equity Premium: Bernanke-Kuttner Redux."** NBER w32884 (Aug 2024), working paper. https://www.nber.org/papers/w32884
- Using dividend futures, they find that most of the stock reaction to FOMC surprises comes from the default-free yield curve, not the equity premium. **The even/odd-week FOMC cycle in stocks "is also largely due to an FOMC cycle in the yield curve."**
- Implication (my inference): if this is right, the cycle should appear in IEF/TLT as well as in SPY.
- Read: abstract.

**D7. Yun, J. and K. Y. Kwon (2023), "Biweekly performance of low-risk anomalies over the FOMC cycle."** *FRL* 58:104498, peer-reviewed. https://ideas.repec.org/a/eee/finlet/v58y2023ipcs154461232300870x.html
- A dynamic betting-against-risk strategy timed on the FOMC cycle beats the static one. It uses the cycle cross-sectionally; it is not a re-test of the market pattern. Read: abstract via search.

**D8. Knox, B. and A. Vissing-Jorgensen (2026), "The Effect of the Federal Reserve on the Stock Market: Magnitudes, Channels and Shocks."** FEDS 2026-023 (1 May 2026), Fed working paper (survey). https://www.federalreserve.gov/econres/feds/the-effect-of-the-federal-reserve-on-the-stock-market-magnitudes-channels-and-shocks.htm
- A survey of the announcement-window effect, the pre-FOMC drift and the FOMC cycle. A Brookings roundup (7 May 2026) repeats the original numbers: 49 bp in 1994–2011, and a 12 bp even-minus-odd gap. It also says a 20 bp surprise hike goes with about a 1% stock fall in the half-hour around the announcement, roughly three-quarters of it through Treasury yields.
- The abstract says communication *outside* announcement windows also matters. Neither the abstract nor the roundup gives recent-sample numbers.
- Read: abstract and the Brookings summary.

### E. Treasury market around the same releases (TLT, IEF, SHY)

**E1. Jones, C., O. Lamont and R. Lumsdaine (1998), "Macroeconomic news and bond market volatility."** *JFE* 47(3):315–337, peer-reviewed. NBER w5446 (Jan 1996): https://econpapers.repec.org/RePEc:nbr:nberwo:5446
- On scheduled release days (employment and PPI per search excerpts), **expected returns at the short end of the bond market are significantly higher**, and the release-day volatility shock does not persist. This is the bond-market counterpart of the announcement premium. The window is daily and includes the 8:30 release. No sample dates on the page. Read: abstract.

**E2. Faust, J. and J. H. Wright (2018), "Risk Premia in the 8:30 Economy."** *Quarterly Journal of Finance* 8(3), peer-reviewed, doi 10.1142/S2010139218500106. https://ideas.repec.org/a/wsi/qjfxxx/v08y2018i03ns2010139218500106.html
- Using intraday data, "some, but not all" of the time-varying expected excess bond returns accrue in short windows around the 8:30 releases. Six-month bond returns are more predictable in announcement windows. No window length or sample on the page. Read: abstract.

**E3. Pan, J. and Q. Peng, "The Pre-FOMC Drift and the Secular Decline in Long-Term Interest Rates"** (Dec 2025 draft; earlier title "The Pre-FOMC Drift in Long-Term Treasury Bonds"; June 2026 draft exists). Working paper, SJTU SAIF. https://en.saif.sjtu.edu.cn/junpan/FOMC_new.pdf
- **(excerpt; slides)** Long Treasuries earn positive, significant returns on **FOMC[−1]**. The 10-year yield moves −0.79 bp on that day, the 2-year −0.24 bp, and fed funds futures +0.33 bp (insignificant). The drift runs through the term premium. Unemployment uncertainty drives it, and **VIX does not predict it**. The Treasury drift comes *earlier* than the equity drift and predicts it. The authors claim it is a material part of the yield decline from June 1989 to December 2025.
- **This conflicts with Lucca-Moench (A1) and Indriawan et al. (E4).**
- Read: search excerpts and slide excerpts only. The PDFs (SAIF, AEA 2026, AFA) did not decode. **UNVERIFIED.**

**E4. Indriawan, I., F. Jiao and Y. Tse (2021), "The FOMC announcement returns on long-term US and German bond futures."** *Journal of Banking & Finance* 123:106027, peer-reviewed, doi 10.1016/j.jbankfin.2020.106027. https://ideas.repec.org/a/eee/jbfina/v123y2021ics0378426620302880.html
- In post-crisis transaction data, there is **no pre-FOMC drift**, but a sizable **post**-announcement drift lasting about **15 days**. Going long after expansionary surprises and short after contractionary ones earns up to 4 times buy-and-hold's Sharpe ratio. Order flow becomes more informative after announcements. Read: abstract.

**E5. Brooks, J., M. Katz and H. Lustig, "Post-FOMC Announcement Drift in U.S. Bond Markets."** NBER w25127 (Oct 2018, rev. April 2019), working paper. AQR partly funded it. https://www.nber.org/papers/w25127
- Long yields keep moving after fed funds target changes because bond-fund investors sell short and intermediate funds after hikes, and arbitrageurs absorb the supply slowly. No magnitudes on the page. Read: abstract.

**E6. Hillenbrand, S. (2025), "The Fed and the Secular Decline in Interest Rates."** *RFS* 38(4):981–1013, peer-reviewed, doi 10.1093/rfs/hhae089. https://ideas.repec.org/a/oup/rfinst/v38y2025i4p981-1013..html
- A narrow window around FOMC meetings, three days per search summaries, accounts for the **entire** long-run decline in Treasury yields since 1989. Moves outside those windows reverse. Read: abstract.
- A BIS working paper (No. 1393, file dated Nov 2026, "US monetary policy, macroeconomic news and the global secular decline of interest rates") reportedly extends this to ten economies. It finds the effect concentrated in FOMC windows **preceded by macro news, especially CPI** (search summary only; authors and numbers **UNVERIFIED**). https://www.bis.org/publications/working-paper-1393-us-monetary-policy-macroeconomic-news-and-global-secular-decline-interest-rates.pdf

**E7. Wang, C. and K. Zhao (2024), "Pre-Refunding Announcement Gains in U.S. Treasurys."** SocArXiv xucf8, working paper, doi 10.31235/osf.io/xucf8. https://ideas.repec.org/p/osf/socarx/xucf8.html
- Long Treasuries earn large positive returns on **the day before each quarterly Treasury refunding announcement**. The pattern has held since the 1990s and grew with deficits. It is distinct from month-end effects. A strategy trading only those 4 days a year has a **Sharpe ratio above 4**. A later version says the gains are larger right after an FOMC meeting and near the debt ceiling, and are not explained by leakage (excerpt).
- No bp figures on the page.
- Data need: TRA dates (Treasury website; download).
- Read: abstract.

**E8. Kurov et al. (A3)** includes 10-year T-note futures, so the 30-minute pre-release drift applies to Treasuries too. **Kroner (B7)** finds CPI's effect on yields was more than ten times larger in 2021–23.

---

## 3. Own sample, after the sample, after publication

| Effect | Paper's sample | Years after the sample | After publication | Fund launched |
|---|---|---|---|---|
| Pre-FOMC equity drift | 1994–2011 (LM) | 2011–18: only at press-conference meetings, about 40 bp (LM 2018) | Gone after 2015 (KWG, to Dec 2019); none in 2011–17 (Ben Dor-Rosa, UNVERIFIED); no 2020–26 test found | None found |
| Overnight drift before 8:30 releases (payrolls, GDP) and ISM | 1994–2018 (Hu et al.) | No test found | Published 2022; no test found | None found |
| 30-minute pre-release drift (futures) | 2008–14 | Weakened where pre-release access ended (UK 2017) | No US test after 2014 found | None |
| Announcement-day premium (close to close) | 1958–2009 (SW) | Larger in 2020–23 (ABG, secondary figure); ex-ante option premia rose 2022–23 (Knox et al.) | Option-implied premia for CPI, payrolls and FOMC still significant Sept 2023–July 2025 (Londono-Samadi); size disputed (Management Science) | None found |
| FOMC cycle, even weeks | 1994–2016 | Held 2014–16 (authors) | No independent post-2016 test found; mechanism re-attributed to the yield curve (Nagel-Xu 2024) | None found |
| Treasury pre-FOMC drift | 1989–2025 (Pan-Peng) | n/a | Unpublished; conflicts with LM and Indriawan | None |
| Post-FOMC bond drift | Post-2008 futures (Indriawan) | No later test found | — | None |
| Pre-refunding Treasury gain | 1990s–about 2023 | — | Unpublished | None |
| Implied-volatility build-up and fall | 1980s–90s (Ederington-Lee); 2017 VIX study | Practitioner 2022–25 accounts agree | Option-premium evidence 2023–25 agrees | n/a |

---

## 4. Conflicting findings

1. **Is there a pre-announcement return before non-FOMC releases?** Lucca-Moench (abstract): no. Hu et al.: yes, about 7–10 bp, overnight, before payrolls, ISM and GDP. The disagreement is about timing: the overnight futures session versus the regular session.
2. **Is there a pre-FOMC drift in Treasuries?** Lucca-Moench and Indriawan et al.: no. Pan-Peng: yes, on the day before, in 5- and 10-year notes.
3. **Is the announcement premium real and large?** Savor-Wilson, Ai-Bansal-Guo and Ernst-Gilbert-Hrdlicka: yes, large. Management Science (2025/26): small, mostly the policy surprise plus noise. Knox et al.: real ex-ante, but a smaller share of the premium than realized returns suggest.
4. **When did the pre-FOMC drift end?** Kurov-Wolfe-Gilbert: after 2015 at all meetings. Lucca-Moench (2018): it persisted to mid-2018 at press-conference meetings.
5. **CPI days versus FOMC days in 2022–23 (practitioners):** the tallies conflict, and none of them measures signed returns.

## 5. Verdicts (one line each)

- **Overnight pre-release drift before payrolls, ISM and GDP (Hu et al.): CONTESTED.** Lucca-Moench find nothing in the regular session, the sample ends in 2018, and CPI's status is unverified.
- **"Sell the news": the mean before the number, the variance after it, at 8:30 releases: CONTESTED.** One paper supports it, and for 8:30 releases its selling point (8:25 a.m.) lies outside regular ETF hours.
- **Announcement-day premium held through the release (close to close): ALIVE.** Option-implied premia for CPI, payrolls and FOMC were still significant through July 2025. Its realized size is disputed (Management Science).
- **Pre-FOMC equity drift: WEAKENED.** It was gone after 2015 in one study and confined to press-conference meetings to 2018 in another. No 2020–26 study found.
- **FOMC-cycle even weeks: CONTESTED.** There is no independent post-2016 test, and the leading recent paper says the cycle runs through yields rather than the equity premium.
- **Implied volatility rises before scheduled releases and falls after: ALIVE.** Bond-option, VIX and SPX-option studies agree from 1996 to 2025.
- **Inflation-focus regime (2021–23) raised CPI's impact: ALIVE** as a state variable (Kroner; Knox et al.). It is about reaction size, not signed drift.
- **Treasury pre-FOMC drift (day before): CONTESTED.** One unpublished paper says yes; two say no.
- **Post-FOMC bond drift (about 15 days, sign of the surprise): ALIVE in-sample.** It is peer-reviewed but not re-tested, and its direction needs a surprise measure.
- **Pre-refunding Treasury gains: ALIVE in-sample.** A single unpublished paper reports a high Sharpe ratio over four days a year.
- **Monetary momentum (25 days before to 15 after, in the surprise's direction): ALIVE in-sample.** It is not re-tested and needs a forecast of the surprise.
- **30-minute pre-release futures drift: WEAKENED.** It depends on early-access policy, and the US sample ends in 2014.

## 6. State variables named by the literature

- **Strengthen the pre-FOMC and pre-release returns:**
  - High VIX, a flat yield curve and high past pre-FOMC returns (Lucca-Moench).
  - Uncertainty building up, or a VIX spike in the preceding days (Hu et al.).
  - Press-conference or SEP meetings (Lucca-Moench 2018; Gu-Kurov-Wolfe).
  - Retail attention the day before (Monaco-Murgia).
  - High attention to the variable being released (Fisher-Martineau-Sheng; Kroner).
- **Weaken them:** lower uncertainty after 2015 (Kurov-Wolfe-Gilbert); earlier arbitrage (Lucca-Moench 2018); a poor information environment (Zhang-Zhao); the end of pre-release access (Kurov-Sancetta-Wolfe).
- **Inflation regime:** CPI reactions and option premia were much larger in 2021–23 (Kroner; Knox et al.). The CPI option premium was still significant in 2023–25 (Londono-Samadi). High-attention releases are overreacted to (Kroner), which bears on the lab's report-morning fade.
- **After the number:**
  - The size of the VIX fall explains the post-FOMC rally (Gu-Kurov-Wolfe).
  - VIX keeps falling for about 45 minutes after FOMC (Fernandez-Perez et al.).
  - Bond drift follows the sign of the surprise for about 15 days (Indriawan et al.; Brooks-Katz-Lustig).
- **Treasuries:**
  - The pre-FOMC Treasury drift rises with unemployment uncertainty, and VIX does not predict it (Pan-Peng).
  - Pre-refunding gains are larger after FOMC and near the debt ceiling (Wang-Zhao).
  - FOMC-window yield declines come from rate cuts and lower dot-plot projections (Hillenbrand), and in FOMC windows preceded by CPI news (BIS 1393, unverified).
- **Slow-moving:** a low average return on pre-FOMC days goes with higher returns over the next two years (Arif-Da-Lin, unverified).

## 7. Data each idea would need

- **Already in the lab:** FOMC, CPI and payroll dates; daily VIX; 13-week T-bill; daily ETF bars; minute bars since 2016 (the 9:30–16:00 session is assumed; check whether pre-market bars exist).
- **Would need a download:**
  - PPI, retail sales, GDP and ISM release dates and times (ALFRED/FRED release calendars, BLS, BEA, Census, ISM).
  - Treasury refunding announcement dates (Treasury).
  - Flags for SEP and press-conference meetings before 2019 (Fed calendars).
  - Fed funds futures or OIS, for monetary momentum and surprise signs.
  - SPX daily-expiry option data, for event premia (2022 onward).
  - Attention measures (Google Trends; Bloomberg is paid).
- **Pre-market measurement:** measuring the 8:30 pre-release window itself (4 p.m. → 8:25 a.m.) needs ES/ZN futures or pre-market ETF bars. With regular-session bars, close(t−1)→open(t) on release days mixes the pre-release drift with the release reaction.
- **What can be built from existing data:**
  - For 10:00 releases, the 9:30→9:55 pre-release segment, from minute bars plus a downloaded calendar.
  - VIX change over the 1–6 days before an event, from daily VIX.
  - FOMC-cycle weeks, from the FOMC calendar and daily bars, for SPY and for IEF/TLT.
- **Check for the lab's earlier OPEX test:** SPY usually goes ex-dividend on the third Friday of March, June, September and December (data-vendor pages; see the companion note 2026-11-29-scheduled-flows.md). If the lab uses price-only bars, quarter-month OPEX Fridays carry the dividend drop.
