# Literature map: reversal after news, earnings and SEC 8-K filings (news against no-news reversal, earnings drift after 2010, restatements, executive departures, 8-K timing)

_Compiled 2026-11-30 by the literature scout, before any test of the proposed change. The mechanism as written by the lab: a short-term reversal rule buys S&P 500 members that fell most against their sector over five sessions, counting open-to-close returns only, and holds them ten sessions. The change leaves out any stock that filed a Form 8-K under Item 2.02 (earnings), 4.02 (non-reliance, a restatement) or 5.02 (directors or officers leaving or joining) during those five sessions. The claim: a fall that comes with news is information and keeps going (drift); a fall without news is more often hurried selling, which reversal is paid to absorb._

_**Graveyard check** (`STRATEGY_REGISTRY.md`). This mechanism is not in the registry. The nearest entries are H014 (the day's single-stock losers, 15:30 to the close; AWAITING_DATA) and the fund-level liquidity rules H008 and H017-H020 (SPY or sector funds; all REJECTED). None is a cross-sectional stock reversal over days or a news filter, so this is not a retest of a rejected idea._

_**Builds on, without repeating:** `2026-11-29-stocks-against-their-peers.md` (residual reversal; Jegadeesh et al. 2025 and Dai et al. 2024 at abstract level; the UTRN fund); `2026-11-28-conditional-and-relative-value-reversal.md`; `2026-11-28-scanning-many-stocks-intraday.md` (Jiang, Li, Wang 2021; Dyl et al. 2019; the Christensen et al. abstract); `2026-11-29-practitioner-rules-on-large-stocks.md` (the Savor 2012 abstract); `2026-11-21-intraday-liquidity-trend-and-niches.md` entry 8 and `2026-11-29-what-lasts-in-single-stocks.md` Part 5 (Martineau 2022; Subrahmanyam's t-statistics); `2026-11-29-night-and-day-in-single-stocks.md` (Barardehi et al.: reversal comes from past day returns, news from night returns); `2026-11-29-dated-demand-in-single-stocks.md` (Item 2.02 as a date source). I did not open `research/memory/`, `research/reports/` or any backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title (IDEAS, EconPapers, NBER, a journal, a repository, an author page or the SEC).
- **No PDF could be read.** WebFetch returns PDFs as compressed binary, and the local reader needs `pdftoppm`, which is not installed. So most papers are **abstract only**. Full text was read for one paper: Christensen, Timmermann and Veliyev, through arXiv HTML (about 200,000 of 251,000 characters; its Appendix F.3 was not reached).
- **Evidence tiers.** Every number from a paper is **T1** (published evidence, not the lab's). **PRACTITIONER** marks firm pages, blogs and commissioned reports. **(secondary)** marks a summary site: CXO Advisory, Quantpedia, UCLA Anderson Review, phys.org, the CFA digest. **(search summary)** means a search-engine summary of a page I did not open: **UNVERIFIED**. "My arithmetic" and "my inference" are **T0** (an idea, not evidence).
- Words used:
  - **Formation window**: the five sessions over which the fall is measured. **Hold**: the ten sessions after.
  - **Item 2.02**: results of operations (earnings). **Item 4.02**: the company says past financial statements can no longer be relied on. **Item 5.02**: directors or officers leave or are appointed, directors are elected, and certain pay arrangements (topic 3b).
  - **Event date**: when the thing happened or was first announced. **Filing date**: the date EDGAR gives the 8-K. **Acceptance time**: the clock time EDGAR accepted it. These can differ (topic 4).
  - **Furnished**: an 8-K item that does not carry the legal liability of a "filed" document. Item 2.02 is furnished.
  - **PEAD**: post-earnings-announcement drift, prices moving on in the direction of an earnings surprise for weeks after it. **SUE**: standardized unexpected earnings, the usual surprise measure.
  - **bp** = basis point = 0.01%. **Long-short**: buy one group, sell another short.

## What this means for the proposed change (facts about the evidence and the data, not recommendations)

1. **The direction of the premise has wide support up to about 2020: reversal is weaker after news. Verdict: ALIVE as a direction.**
   - Extreme moves without news reverse; moves with news continue. This holds in Chan (2003, monthly; from search summaries), Savor (2012, 1995-2009, holds of 5 to 40 days), Boudoukh et al. (S&P 500 members, 2000-2009) and Jiang, Li, Wang (2021, after costs).
   - Reversals are "notably weaker (by nearly 70%)" in months after earnings announcements, in US data for 1931-2020 (Jegadeesh et al. 2025, per a secondary summary). Reversal signals cleaned of earnings effects and industry momentum "perform much better" (Dai et al. 2024, per the authors' Q&A, no numbers).
   - Limits: most of these effects are strongest in small, illiquid stocks (Chan; Tetlock; Jiang-Li-Wang). **No opened source tests the news split on large US stocks after 2010, at a five-session horizon, or on open-to-close returns.**
2. **The "keeps going" half of the premise is largely gone for earnings in large US stocks. Verdict for classic PEAD in large caps after about 2006-2010: DEAD.**
   - Martineau (2022): no PEAD in large stocks since 2006. Subrahmanyam (2025): t = 1.43 outside microcaps for 2001-2024. PEAD.txt (2023): classic PEAD "close to 0" in recent years.
   - Christensen et al. (2025, full text): for the 50 S&P 500 members with the most after-hours trading, 2008-2020, earnings news is priced within seconds of the release. There is "little evidence of elevated returns" overnight or at the next open. After 2016, the post-release trade is flat once the spread is paid.
   - So for large caps after 2010, the opened evidence does not show earnings losers drifting on. It also does not test whether they reverse less. Both "less reversal" and "no drift" fit what was found (my inference).
3. **The timing of the news works against a clean news flag in this particular rule.**
   - The rule counts open-to-close returns only. Most earnings releases come outside trading hours (Christensen et al.), and public firm-specific news explains 49.6% of overnight idiosyncratic volatility against 12.4% during trading hours (Boudoukh et al. 2019). The 11-29 night-and-day note has reversal coming from past day returns. Much of the news is therefore already outside the rule's signal before any 8-K filter (my inference).
   - For Items 4.02 and 5.02 the 8-K can come up to four business days after the decision, and price discovery happens at the event and in the days before the filing (Lerman-Livnat; Ben-Rephael et al., search summaries).
   - An 8-K that EDGAR accepts after 5:30 p.m. Eastern is dated the next business day, and one accepted between 4:00 and 5:30 p.m. carries that day's date although it arrived after the close (Rule 232.13).
   - Managers file bad non-earnings news after trading hours (Segal-Segal 2016).
   - **An earnings release inside the hold is the case where reversal was largest historically**, not smallest. Reversals were about six times larger during announcements than in other periods (So-Wang 2014). After an extreme week, the reversal across the announcement was about 60% larger than the reversal after an extreme week before an ordinary day (Jansen-Nikiforov 2016, secondary). The proposed change concerns filings inside the formation window only.
4. **Restatements (4.02) and departures (5.02) show no reliable continuing fall after the filing. Verdict for both: CONTESTED, on weak evidence.**
   - 4.02: the announcement reaction was about -9% over two days for 403 restatements in 1995-1999 (search summary), and -2.3% for Item 4.02 restatements in 2003-2012 (10,479 restatements of all kinds, commissioned report). The samples and windows differ. After the restated statements are filed, practitioner data for 2005-2016 show no significant abnormal return in the first 30 days, then gains. No peer-reviewed test of drift after 4.02 filings was opened.
   - 5.02: worse later stock performance after surprise director departures (peer-reviewed, no sizes seen), against positive drift after CEO departures with no successor (working paper) and mixed or positive returns after S&P 500 CEO changes since 2010 (practitioner, 83 events).
   - Item 5.02 also covers appointments, director elections and pay plans (SEC interpretations), so it mixes routine filings with departures.
5. **Base rate of the earnings exclusion (my arithmetic, T0).** If each S&P 500 company furnishes about four Item 2.02 8-Ks a year, a five-session window contains one on about 4 × 5 / 252 ≈ 8% of stock-days on average, more in reporting season. Among the period's biggest losers the share would be higher, unless the overnight exclusion has already removed the announcement gap (my inference).

---

## Per-topic entries

### 1. Do short-term reversals differ with and without news or earnings?

- **Papers opened:**
  - Chan (2003), "Stock price reaction to news and no-news: drift and reversal after headlines", *Journal of Financial Economics* 70(2):223-260. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:70:y:2003:i:2:p:223-260) and [IDEAS](https://ideas.repec.org/a/eee/jfinec/v70y2003i2p223-260.html) confirm the citation. Neither shows the abstract, so its content below is from search summaries (**UNVERIFIED** on a primary page).
  - Savor (2012), "Stock returns after major price shocks: The impact of information", *JFE* 106(3):635-659. Peer-reviewed. IDEAS was opened by the 11-29 note. I re-opened the [CFA Institute digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/02/stock-returns-after-major-price-shocks-the-impact-of-information-digest-summary) (secondary) for design details.
  - Tetlock (2010), "Does Public Financial News Resolve Asymmetric Information?", *Review of Financial Studies* 23(9):3520-3557. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v23y2010i9p3520-3557.html), condensed abstract only.
  - Boudoukh, Feldman, Kogan, Richardson (2013), "Which News Moves Stock Prices? A Textual Analysis", [NBER w18725](https://www.nber.org/papers/w18725), working paper, abstract. Sample from the [NBER Digest, June 2013](https://www.nber.org/digest/jun13/which-news-moves-stock-prices). Revised and published as "Information, Trading, and Volatility: Evidence from Firm-Specific News", *RFS* 32(3):992-1033 (2019), [IDEAS](https://ideas.repec.org/a/oup/rfinst/v32y2019i3p992-1033..html), abstract.
  - Jegadeesh, Luo, Subrahmanyam, Titman (2025), "Short-Term Reversals and Longer-Term Momentum around the World: Theory and Evidence", *RFS* 38(12):3673-3728, doi 10.1093/rfs/hhaf057. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v38y2025i12p3673-3728..html), abstract. Numbers from the [UCLA Anderson Review](https://anderson-review.ucla.edu/why-rising-stocks-sometimes-reverse-then-rally/) (secondary).
  - Dai, Medhat, Novy-Marx, Rizova (2024), "Reversals and the Returns to Liquidity Provision", *Financial Analysts Journal* 80(2):122-151, doi 10.1080/0015198X.2023.2292534. [NBER w30917](https://www.nber.org/papers/w30917) and the [CFA page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2024/reversals-and-the-returns-to-liquidity-provision), abstracts. The [Dimensional Q&A of 28 Feb 2023](https://www.dimensional.com/dk-en/insights/q-and-a-on-short-run-reversals-with-mamdouh-medhat-and-robert-novy-marx) (PRACTITIONER, the authors' firm) re-opened for its wording on earnings.
  - So, Wang (2014), "News-driven return reversals: Liquidity provision ahead of earnings announcements", *JFE* 114(1):20-35, doi 10.1016/j.jfineco.2014.06.009. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v114y2014i1p20-35.html) and [MIT DSpace](https://dspace.mit.edu/handle/1721.1/119665), abstract. Design and numbers from [Quantpedia](https://quantpedia.com/strategies/reversal-during-earnings-announcements) (secondary).
  - Jansen, Nikiforov (2016), "Fear and Greed: a Returns-Based Trading Strategy around Earnings Announcements". Read through [CXO Advisory, 7 Oct 2016](https://cxoadvisory.com/animal-spirits/stock-return-reversals-triggered-by-earnings-announcements) (secondary). The journal, *Journal of Portfolio Management* 42(4):88-95, is from a search summary (**UNVERIFIED**).
  - Lu, Wang, Wang (2014), "Price Shocks, News Disclosures, and Asymmetric Drifts", *The Accounting Review*. Read through [phys.org, 13 Oct 2014](https://phys.org/news/2014-10-unexplained-stock-price-bode-ill.html), a University of Toronto release (secondary). Volume 89(5) and doi 10.2308/accr-50774 are from search summaries.
  - Kwon, Tang (2025), "Extreme Categories and Overreaction to News", *Review of Economic Studies*, doi 10.1093/restud/rdaf037. [Journal page](https://www.restud.com/extreme-categories-and-overreaction-to-news/), abstract.
  - Not re-opened: Jiang, Li, Wang (2021), *JFE* 141(2):573-599, and Dyl, Yuksel, Zaynutdinova (2019), *JBR* 95:1-12 (both in the 11-28 scanning note). The [RavenPack "News Momentum" page](https://www.ravenpack.com/research/news-momentum) on the Jiang-Li-Wang paper gives no sample dates or numbers.
- **Mechanism (as the papers claim it):**
  - A move with public news is new information. Investors underreact to it, especially to bad news, so it continues (Chan; Savor; Jiang-Li-Wang).
  - A move without news is more often a liquidity or noise trade. Liquidity providers absorb it and are paid by the rebound (Chan; Savor; Boudoukh et al.).
  - Tetlock: public news "levels the playing field", which makes other investors more willing to absorb "a persistent liquidity shock".
  - Jegadeesh et al.: earnings announcements "provide clear fundamental information and reduce uncertainty", which weakens the effect of noise trading (UCLA summary).
  - Dai et al.: the usual reversal signal is "polluted" by post-earnings drift and short-run industry momentum. "News-related effects are associated with momentum, not reversal" (Q&A).
- **Sample and size:**
  - Chan (search summary): monthly returns after news headlines, against stocks with similar returns and no identifiable news. Drift after bad news for up to 12 months; less drift after good news; reversal after extreme moves with no public news. The patterns survive risk adjustment but are "mainly seen in smaller, more illiquid stocks". Sample period and magnitudes **UNVERIFIED**.
  - Savor (digest):
    - 1995-2009. Stocks with at least five analyst reports carrying recommendations in the prior 12 months.
    - Event: a daily abnormal return beyond ±10% (Fama-French three factors plus momentum, estimated over 255 days).
    - "Information" means an analyst report on the event. Holds of 5 to 40 trading days.
    - No-information shocks reverse; information shocks continue. A long-short strategy earned 35% abnormal (the digest is unclear whether that is annual).
    - No t-statistics, no size split and no costs in the digest.
  - Boudoukh et al.:
    - S&P 500 companies, 2000-2009, Dow Jones Newswire: 1.9 million stories, about half matched to identified event types (Digest).
    - Abstract: conditional on extreme moves, "stock price reversals occur on no news days", while "identified news days show an opposite effect, namely a strong degree of continuation".
    - Size: about 80 bp of reversal on no-news and unidentified-news days in an earlier draft (search summary, **UNVERIFIED**). Horizon **UNVERIFIED**.
    - The 2019 RFS abstract does not restate the reversal result. It reports that public news accounts for **49.6% of overnight idiosyncratic volatility against 12.4% during trading hours**.
  - Tetlock (search summaries of the 2009 and 2010 drafts, **UNVERIFIED**): the price impact of order flow is temporarily lower on news days; reversal tied to volume occurs on other days; news resolves more asymmetric information for small and illiquid stocks.
  - Jegadeesh et al. (UCLA summary):
    - US: CRSP 1931-2020. International: 49 countries, 1991-2020. Earnings dates from Compustat and Worldscope.
    - Reversal at one to two months; momentum at three to twelve.
    - "Short-term reversals [were] notably weaker (by nearly 70%) in months following earnings announcements."
    - Reversals are larger with more noise trading and in less liquid markets. No costs stated. No size split for the earnings result on the pages I opened.
  - Dai et al.: adjusted strategies "perform much better" (Q&A). No numbers on any page I opened. The exact earnings adjustment (which days are removed from the signal) is **UNVERIFIED**. A search summary says the working paper's introduction reports that a short position in PEAD strongly weakens standard reversal (**UNVERIFIED**).
- **Large stocks:**
  - Tested: Boudoukh et al. (S&P 500 members, 2000-2009). Savor's analyst-coverage filter leans toward larger firms (my inference).
  - Against: Chan, Tetlock and Jiang-Li-Wang find the effects strongest in small or illiquid stocks.
- **Costs:** only Jiang-Li-Wang report results "after transaction costs" (abstract, 11-28 note). Chan, Savor and Boudoukh et al. are gross. Jegadeesh et al.: not stated.
- **After the sample and after publication:**
  - Jegadeesh et al. carry the earnings result to 2020, pooled with data from 1931. I saw no split after 2010.
  - Dyl et al. (11-28 note): decimalization shrank both the reversal after no-news moves and the continuation after news, 1986-2015.
  - Kwon and Tang (abstract): across 24 corporate-news categories, categories with more extreme outliers show more overreaction, "greater post-announcement return reversals and trading volume". A 2021 draft reportedly used US data for 2011-2018 and found drift after earnings but reversals after many other event types, such as business expansions and mergers (search summary, **UNVERIFIED**).
  - No opened source tests the news split on S&P 500 stocks at one to two weeks after 2010.
- **Conflicting evidence:**
  - **An earnings release inside the hold: larger reversal, not smaller.**
    - So and Wang (abstract): "a six-fold increase in short-term return reversals during earnings announcements" relative to other periods. Market makers want higher expected returns before an announcement because they carry inventory through it.
    - Quantpedia's account of the design (secondary): 1996-2011; rank on the average return over days t-4 to t-2 before the announcement; hold t-1 to t+1. Low-minus-high: 1.45% over three days, against 0.22% in pseudo-announcement windows. In the largest size fifth: **158.8 bp over three days**. Gross of costs. Quantpedia's own out-of-sample test was "slightly negative", and it says the "alpha is deteriorating".
    - Jansen and Nikiforov (CXO, secondary): US stocks priced at $2 or more, 1971-2012. Rank on the week before the announcement; trade the announcement day and the next. At ±10% thresholds: long 1.49%, short 1.20% gross; profitable in 40 of 42 years; **since 2000, 0.76% per trade after 0.70% round-trip costs**. These reversals are about 60% larger than reversals after extreme weeks before ordinary days. Small stocks earn most; medium and big stocks are also significant (no separate figure).
    - These do not contradict Jegadeesh et al. in logic. They put the announcement inside the holding period, while Jegadeesh et al. put it inside the formation period (my reading).
  - **At one year, unexplained drops keep falling.** Lu, Wang, Wang (phys.org): NYSE, AMEX and Nasdaq, 1980-2006, three-day extreme shocks. About half the shocks came with no earnings surprise or other news.
    - After unexplained drops, returns were about 6% below controls over the next year; after unexplained jumps, about 13% below.
    - With news: about 4% below after drops and 7.5% after jumps. So unexplained drops fell further than drops with news. That is the reverse of the premise's ordering, at a much longer horizon.
  - **News that reverses.** Kwon and Tang: overreaction and reversal after news in extreme categories.
  - **Bad news against good news.** Chan finds drift mainly after bad news (search summary).
- **Verdict: ALIVE as a direction.** In every opened sample, reversal is weaker, or turns into continuation, when the formation-period move came with news or an earnings announcement. That includes S&P 500 members in 2000-2009 and US earnings months to 2020. It is untested in any opened source on large caps after 2010, at five sessions, net of costs, or on open-to-close returns. "Non-earnings news keeps going" is **CONTESTED** (Kwon-Tang; Lu-Wang-Wang; topic 3).
- **State variables:**
  - News in the formation window: weaker reversal.
  - An earnings announcement in the formation window: weaker reversal (about 70%, secondary).
  - An earnings announcement inside the hold: stronger reversal (So-Wang; Jansen-Nikiforov).
  - Sign of the news: bad news drifts more (Chan).
  - How extreme the news category is: more overreaction (Kwon-Tang).
  - Firm size and liquidity: the effects are larger in small, illiquid stocks.
  - Noise trading and market liquidity (Jegadeesh et al.).
  - Tick size: decimalization shrank both sides (Dyl et al.).
  - Overnight and weekend news: stronger continuation (Jiang-Li-Wang).
- **Lab data:** the lab has no news or earnings dates. SEC EDGAR 8-K filings are a free source, and a new source needs the owner's yes (earlier notes). Analyst reports (Savor) and newswires (Boudoukh et al.; Jiang-Li-Wang) are not available to it.

### 2. Is post-earnings-announcement drift still alive in large US stocks after about 2010?

- **Papers opened:**
  - Christensen, Timmermann, Veliyev (2025), "Warp speed price moves: Jumps after earnings announcements", *JFE* 167, doi 10.1016/j.jfineco.2025.104010. Peer-reviewed. The lab's earlier notes had the IDEAS abstract. I read [arXiv 2601.08962](https://arxiv.org/abs/2601.08962) v2 (15 Jan 2026), econ.EM, **full text in part** through the [HTML version](https://arxiv.org/html/2601.08962v2).
  - Meursault, Liang, Routledge, Scanlon (2023), "PEAD.txt: Post-Earnings-Announcement Drift Using Text", *JFQA* 58(6):2299-2326, doi 10.1017/S0022109022001181. Peer-reviewed. [Cambridge page](https://cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/peadtxt-postearningsannouncement-drift-using-text/5EB217BB68B5FB054FE38541BAAC4679), abstract.
  - [UCLA Anderson Review, 21 Jan 2026](https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again) by Monika Brown (secondary), on Subrahmanyam (2025), "Keeping it Simple: How Can Post-Earnings Return Drift Exist and Not Exist Simultaneously?", SSRN 5930255, working paper. Re-opened only for the papers it names.
  - Martineau (2022), *Critical Finance Review* 11(3-4):613-646: opened by the 11-21 and 11-29 notes, not re-opened.
- **Mechanism:** investors with limited attention underreact to earnings surprises. The drift fades when attention, speed and arbitrage capital rise.
- **Sample and size:**
  - Christensen et al.:
    - The 50 S&P 500 members (as of 31 Dec 2020) with the most after-hours trading on announcement days. Each released at least 75% of its earnings after the close. 2 June 2008 to 31 Dec 2020; 2,193 announcements in the strategy sample.
    - Release times cluster at 4:00-4:30 p.m., many at 4:05. The paper says the vast majority of US announcements come after hours and cites more than 95% of US firms from earlier studies.
    - The trade: take the sign of the earnings surprise at the first trade after the release, exit around 6:30 p.m. Per trade, full sample: **1.80% (t 8.88)** at the first trade price; 1.50% (t 7.67) at the midquote; **0.72% (t 3.68) paying the spread**; 0.41% (t 2.18) with a 5-second delay; 0.28% (t 1.51) with 10 seconds.
    - 2008-2015 against 2016-2020: 2.30% (t 8.77) against 1.11% (t 3.49) at the trade price; midquote 2.00% against 0.80% (t 2.65). Paying the spread with a delay, the second period is "slightly negative, though not significant". The authors link the change to the last ECN closing in 2015 and FINRA weekly volume reporting from April 2016.
    - By holding time: the return rises from 0.74% (t 8.28) at 30 seconds to 1.58% (t 10.82) at five minutes, then falls. Holding 60 minutes instead of one lowers the average by 48 bp (footnote 59).
    - "Little evidence of elevated returns during the overnight period following the release or at the opening of trading on the next day" (Appendix F.3, not read). No pre-announcement drift found (footnote 52). The text has an inconsistent entry threshold (0.75% in the text, 0.5% in two figure notes).
  - PEAD.txt (abstract): a text-based surprise gives a drift "larger than the classic PEAD". It is "considerable even in recent years when the classic PEAD is close to 0". Sample years, size splits and costs are not on the page.
  - Subrahmanyam (UCLA summary): February 2001 to December 2024. Drift factor t = 2.18 with all stocks and **1.43 without microcaps** (the bottom 20% of NYSE size, about 3% of market value). The papers that call PEAD alive:
    - Dickerson, Julliard, Mueller, "The Co-Pricing Factor Zoo" (*JFE*, in press). Its earnings factor uses announcement-window abnormal returns, which Subrahmanyam calls nonstandard, and it keeps microcaps.
    - Hirshleifer, Peng, Wang (2025), "News Diffusion in Social Networks and Stock Market Reactions", *RFS* 38(3):883-937. Drift t about 14, weaker with more social connectedness. Subrahmanyam says the result becomes a size effect with proper controls.
  - Cited inside Christensen et al., not opened (**UNVERIFIED**): Chan and Marsh (2024), with scant daily PEAD but a significant overnight effect for extreme earnings misses; Fink (2021), who finds PEAD "has not vanished".
- **Large stocks:** Martineau, Subrahmanyam (outside microcaps) and Christensen et al. (top S&P 500 names) all point to no drift.
- **Costs:** Christensen et al. charge the actual spread and delays; the others in this topic are gross.
- **Fund:** one search found no fund launched to capture PEAD (**UNVERIFIED** as a negative).
- **Verdict: DEAD** for the classic accounting-surprise drift in large US stocks after about 2006-2010. **CONTESTED** for text-based surprises, for microcaps, and for overnight moves after extreme misses.
- **State variables:** including microcaps; the surprise measure (accounting, text or announcement return); market structure after 2016; extreme misses (overnight, UNVERIFIED); social connectedness (disputed); the presidential cycle (Da, Wang, Zeng 2026, in the 11-21 note).
- **Bearing on the proposed change (facts):** the drift evidence in topic 1 comes from samples ending in 2009 (Savor; Boudoukh et al.) or pooled to 2020 (Jegadeesh et al.). For large caps after 2010, the opened evidence shows earnings news priced at once, with no drift. It does not test whether earnings-week losers reverse less.

### 3a. Price behaviour after Item 4.02 restatements

- **Sources opened:**
  - Palmrose, Richardson, Scholz (2004), "Determinants of market reactions to restatement announcements", *Journal of Accounting and Economics* 37(1):59-89. Peer-reviewed. The [IDEAS record](https://ideas.repec.org/a/eee/jaecon/v37y2004i1p59-89.html) confirms the citation but shows no abstract. Numbers from a search summary of the abstract (**UNVERIFIED**): 403 restatements announced 1995-1999; about **-9% over a two-day window**; more negative for fraud, for more accounts affected and for lower reported income. This predates Item 4.02.
  - Scholz (2014), "Financial Restatement Trends in the United States: 2003-2012", commissioned by the Center for Audit Quality. Read through the [Journal of Accountancy, 24 July 2014](https://www.journalofaccountancy.com/news/2014/jul/201410628/). PRACTITIONER (commissioned report).
    - 10,479 restatements of all kinds. Average reaction -1.5%. **Item 4.02 restatements -2.3%**, against -0.6% for the others.
    - Market-adjusted price change at the announcement; the window is not stated. No returns after the announcement.
  - Coleman, Skurka (13 Feb 2019), "Long-Term Capital Market Consequences of Financial Restatements", [Audit Analytics blog](https://blog.auditanalytics.com/long-term-capital-market-consequences-of-financial-restatements/). PRACTITIONER, not peer-reviewed; the authors call it "a starting point".
    - Item 4.02 filings, January 2005 to December 2016: 5,111 events, 966 after filters (dropped: no restated-statement date, no returns, restated on the same day, price below $1).
    - Windows start when the restated statements are filed, not at the 4.02 filing.
    - Market-adjusted against the Russell 3000, daily returns summed over 30-day windows out to 750 days.
    - Days 1-30: not significant. Days 31-60: **+1.07%** (significant). Days 271-300: +1.55%. Days 331-360: +1.52%.
    - Restatements that took more than 30 days (431 events): days 61-90 **-2.67%**, "short-lived".
    - No costs.
  - Segal, Feldman, Livnat (2008), "Shorting Companies That Restate Previously Issued Financial Statements", *Journal of Investing* 17(3):6-15, doi 10.3905/joi.2008.710915. The [INSEAD page](https://www.insead.edu/faculty-research/publications/journal-articles/shorting-companies-restate-previously-issued) says it tests whether the fall after a non-reliance 8-K stays inside the announcement window or persists. The findings are not on the page (**UNVERIFIED**).
  - Frieder, Shanthikumar, "After a Restatement: Long-Run Market and Investor Response", EFMA 2009 working paper (search summary; PDF not readable; **UNVERIFIED**): positive returns in months one to six after the announcement, negative in the month before.
- **Mechanism:** a restatement shows past earnings were wrong and raises doubts about management. A drift needs investors to underreact. The overreaction reading (Audit Analytics; Frieder-Shanthikumar) says the first drop overshoots.
- **Large stocks:** none of the opened sources splits by size.
- **Base rate:** 5,111 Item 4.02 filings across all SEC registrants in 12 years, about 425 a year (my arithmetic). The S&P 500 share was not found.
- **Verdict: CONTESTED, on weak evidence.** The announcement reaction in the 4.02 era (-2.3%) is far below the 1995-1999 figure (-9%), though the samples and windows differ. After 2004, the only post-filing evidence opened is practitioner work and a working paper. It points to no further fall and to later gains, with one short negative window for long restatements. No peer-reviewed test of drift after Item 4.02 filings was opened.
- **State variables:** fraud against error; income-decreasing; number of accounts; length of the restatement process; disclosure on an 8-K against in a periodic report (a search summary says restatements in 10-K or 10-Q filings drew no reaction for up to 22 trading days, **UNVERIFIED**); era (smaller reactions after 2001, per a search summary of a Treasury-hosted study, **UNVERIFIED**).

### 3b. Price behaviour after Item 5.02 departures

- **Sources opened:**
  - Fahlenbrach, Low, Stulz (2017), "Do Independent Director Departures Predict Future Bad Events?", *RFS* 30(7):2313-2358. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v30y2017i7p2313-2358..html), abstract.
    - After surprise departures of independent directors, "affected firms have worse stock and operating performance", with more restatements, shareholder litigation and extreme negative return events, and worse acquisitions.
    - "The announcement returns to surprise director departures are negative."
    - Departures caused by director deaths serve as a comparison. The evidence fits departures that anticipate bad outcomes rather than cause them.
    - Sizes, horizons and whether 8-Ks were used are not on the page.
  - Gabarro, Gryglewicz, Xia, "Lame-Duck CEOs", SSRN 3193048, working paper (a draft dated 29 Aug 2023, per a search summary). Read through the authors' [CLS Blue Sky Blog post of 17 Oct 2018](https://clsbluesky.law.columbia.edu/2018/10/17/lame-duck-ceos/). No journal publication found.
    - S&P 1500, 2005-2014: 1,739 CEO turnovers, up to 31% of them protracted.
    - When a departure is announced with no successor, firms earn a **four-factor alpha of 11% a year** during the lame-duck period, and about 1% more around earnings announcements. No t-statistics on the page.
    - Mechanism claimed: underreaction to "foreseeable news", and competition among internal candidates.
  - Royal (27 Apr 2026), "The CEO Handoff Effect: How Stock Prices React When S&P 500 CEOs Step Down", [MarketWise](https://marketwise.com/?p=558472). PRACTITIONER, not peer-reviewed.
    - 91 CEO transitions at firms that were in the S&P 500 at any time, announced January 2010 to March 2026, found by screening 27,334 8-K filings. Eight lack prices. Returns are measured against SPY.
    - Announcement day: the old CEO leaves completely +2.9%; the old CEO keeps a role -0.2%; forced exit +2.6%; planned retirement +0.1%.
    - Three months: leaves completely +6.7%; keeps a role +3.2%; forced exit +7.6% (13 events, "directional only").
    - By size, one month: large caps -1.5%, mid caps -2.9%, small caps +5%. Large caps over three months: about -1% to -1.4%. No t-statistics for these.
  - SEC staff interpretations (topic 4): Item 5.02 covers (a) a director resigning over a disagreement, (b) departures of directors and certain officers, (c) appointments of certain officers, (d) elections of new directors, and (e) pay arrangements, such as a board adopting a material equity compensation plan (Question 117.08).
- **Mechanism (claimed):** an unexpected departure can signal bad news insiders already know (Fahlenbrach et al.). A planned succession can be good news that the market prices slowly (lame duck).
- **Verdict: CONTESTED.** Worse later performance after surprise director departures (peer-reviewed, sizes not seen) stands against positive drift after CEO departures with no successor (working paper) and positive or mixed returns after S&P 500 CEO changes since 2010 (practitioner, small sample). Item 5.02 mixes departures with routine appointments, elections and pay plans.
- **State variables:** surprise against expected departure (director age and tenure); whether a successor is named; a clean break against a continuing role; forced against planned; firm size (practitioner split).

### 4. Form 8-K filings as a dated news proxy

- **Sources opened:**
  - SEC Release 33-8400, "Additional Form 8-K Disclosure Requirements and Acceleration of Filing Date": issued 16 Mar 2004, **effective 23 Aug 2004**, 69 FR 15593 ([SEC page](http://www.sec.gov/rule-release/33-8400), metadata only; the Federal Register text was behind a bot check). Primary source.
  - SEC staff, [Compliance and Disclosure Interpretations: Exchange Act Form 8-K](https://www.sec.gov/rules-regulations/staff-guidance/compliance-disclosure-interpretations/exchange-act-form-8-k), last updated 21 Oct 2026. Primary source, read with targeted questions.
  - 17 CFR 232.13 (Regulation S-T Rule 13, date of filing), [Cornell LII copy](https://www.law.cornell.edu/cfr/text/17/232.13); the eCFR page was behind a bot check. Primary source.
  - Lerman, Livnat (2010), "The new Form 8-K disclosures", *Review of Accounting Studies* 15(4):752-778, doi 10.1007/s11142-009-9114-7. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v15y2010i4d10.1007_s11142-009-9114-7.html) and the [NYU working-paper record](https://archive.nyu.edu/handle/2451/27579) (March 2008), abstract.
  - Ben-Rephael, Da, Easton, Israelsen (2022), "Who Pays Attention to SEC Form 8-K?", *The Accounting Review* 97:59-88, confirmed on [Zhi Da's page](https://academicweb.nd.edu/~zda/). Content from search summaries of the 2018 and 2021 drafts (**UNVERIFIED**); the PDFs could not be read.
  - Segal, Segal (2016), "Are managers strategic in reporting non-earnings news? Evidence on timing and news bundling", *RAST* 21(4):1203-1244, doi 10.1007/s11142-016-9366-y. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v21y2016i4d10.1007_s11142-016-9366-y.html), abstract.
  - He, Plumlee (2020), "Measuring disclosure using 8-K filings", *RAST* 25(3):903-962, doi 10.1007/s11142-020-09551-y. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v25y2020i3d10.1007_s11142-020-09551-y.html), abstract.
- **What they say about timing:**
  - **Deadline.** Four business days after the triggering event for most items. Lerman-Livnat: "most firms disclose the required items within the new shortened period (four business days)", and the newly required items make up over half of all 8-K filings. An SEC investor bulletin gives the same four days (search summary).
  - **Triggers.**
    - Item 4.02 applies "only when the filer determines that previously issued financial statements should no longer be relied upon" (Question 115.03). It must go on an 8-K, not wait for a periodic report.
    - Item 5.02 is triggered by notice of a decision to resign, retire or not stand again, and the notice can be oral (Question 117.01). A termination is triggered when notice is given, not when employment ends (217.05). Disclosure of some officer appointments can wait until the appointment is announced publicly (117.05, 117.06, 217.06).
    - So the 8-K can trail the decision or a press release by up to four business days.
  - **Item 2.02 is furnished, not filed** (Question 106.05). A release after the close with a call two hours later still needs the 8-K (106.02). How often the 8-K comes the same day as the press release was not found (**UNVERIFIED**).
  - **Filing date against acceptance time.** An EDGAR submission that begins after 5:30 p.m. Eastern is "deemed filed" the next business day. Form 8-K is not among the 10 p.m. exceptions, which cover Forms 3, 4 and 5, Schedules 13D, 13G and 14N, Form 144 and Rule 462(b) filings (Rule 232.13). So an 8-K accepted between 4:00 and 5:30 p.m. carries that day's date although it arrived after the close (my reading of the rule).
  - **Reaction around the event and the filing.** "All disclosed items (old and new) are associated with abnormal volume and return volatility" around both the event date and the filing date, and "some items have significant return drifts after the SEC filings" (Lerman-Livnat abstract). Which items, and the horizon, are not on the page; "up to 90 days" is from a search summary (**UNVERIFIED**).
  - **Who reacts and when** (Ben-Rephael et al., search summaries, **UNVERIFIED**):
    - Abnormal attention on Bloomberg terminals on the event and filing dates.
    - Significant price discovery on the event date and on the days between the event and the filing.
    - Media coverage on the filing day draws retail attention. The 2021 draft says further price change follows in the direction of the pre-filing move. The 2018 draft describes filing-day price pressure that reverts within a few days. The drafts differ.
  - **Strategic timing.** Managers "strategically report negative news after trading hours" and bundle news; the authors find "no evidence of investor inattention, consistent with market efficiency" (Segal-Segal). The IDEAS page gives non-earnings 8-Ks for 2005-2013; a search summary of the working paper gives 1996-2011.
  - **Classification.** He and Plumlee treat Items 2.02, 7.01 and 8.01 as voluntary disclosure. 260,880 firm-quarters, 2005-2016. A word count of those items beats a simple count of 8-Ks as a proxy.
  - **Where the news lands in the day.**
    - Public news explains 49.6% of overnight idiosyncratic volatility against 12.4% during trading hours (Boudoukh et al. 2019).
    - Most earnings releases come after hours (Christensen et al.).
    - Search summaries, **UNVERIFIED**: for the S&P 500 in Q3 2022 to Q3 2023, about 56% of releases before the open, 44% after the close and "hardly any" during trading (Nasdaq; the page timed out). For all US firms, 48% before the open and 52% after the close (Lyle et al. 2018).
- **Verdict: ALIVE as a method.** Peer-reviewed work has used 8-K items as dated news since 2005. **As a date for the price move it lags**: for Items 4.02 and 5.02 the event and much of the price discovery can come before the filing, and EDGAR's filing date can differ from the session in which the 8-K arrived.
- **State variables:** item type; acceptance time (during trading, 4:00-5:30 p.m., after 5:30 p.m.); lag from event to filing; whether a press release came first; bundling with earnings; good against bad news (bad news after hours).

---

## Own sample, after the sample, after publication, funds

| Effect | Paper's own sample | After the sample | After publication or since 2010 | Fund launched and what became of it |
|---|---|---|---|---|
| No-news moves reverse, news moves continue | Monthly, years UNVERIFIED (Chan 2003); 1995-2009 (Savor); S&P 500 2000-2009 (Boudoukh et al.) | Decimalization shrank both sides, to 2015 (Dyl et al.) | After costs, years not in the abstract (Jiang-Li-Wang 2021); non-earnings news categories reverse, 2011-2018 (Kwon-Tang draft, UNVERIFIED) | None found (UNVERIFIED as a negative). The plain large-cap reversal ETF UTRN (2018-2025) closed (11-29 note) |
| Weaker reversal after earnings in the formation window | US 1931-2020, 49 countries 1991-2020 (Jegadeesh et al., secondary) | — | No post-2010 split found | None found |
| Larger reversal with an earnings release in the hold | 1996-2011 (So-Wang); 1971-2012 (Jansen-Nikiforov) | Since 2000, 0.76% per trade after 0.70% costs (Jansen-Nikiforov, secondary) | Quantpedia's own out-of-sample test slightly negative (secondary) | None found |
| Classic PEAD in large stocks | Gone since 2006 (Martineau) | Ex-microcap t 1.43, 2001-2024 (Subrahmanyam) | Seconds-fast pricing; post-2016 trade flat after the spread (Christensen et al. 2008-2020); "close to 0" recently (PEAD.txt) | None found in one search |
| Drift after Item 4.02 | -9% announcement, 1995-1999 (Palmrose et al., search summary) | -2.3% announcement, 2003-2012 (Scholz, commissioned; different sample) | 2005-2016: no fall in 30 days after the restated filing, then gains (Audit Analytics, PRACTITIONER) | None found |
| Drift after Item 5.02 | Surprise director departures: worse later performance (Fahlenbrach et al., years not on the page); lame duck +11% a year, 2005-2014 (working paper) | — | S&P 500 CEO changes 2010-2026: mixed to positive (PRACTITIONER, 83 events) | None found |

## State variables across topics

| Variable | Direction | Sources | Can the lab measure it? |
|---|---|---|---|
| News in the formation window | Weaker reversal, or continuation | Chan; Savor; Boudoukh et al.; Tetlock; Jiang-Li-Wang | Only with a news source (EDGAR 8-Ks need the owner's yes) |
| Earnings announcement in the formation window | Weaker reversal (about 70%, secondary) | Jegadeesh et al.; Dai et al. | With EDGAR Item 2.02 |
| Earnings announcement inside the hold | Stronger reversal | So-Wang; Jansen-Nikiforov | With EDGAR Item 2.02 |
| Overnight against intraday timing of the news | News sits mostly overnight; day returns carry the reversal | Boudoukh et al. 2019; Barardehi et al. (11-29 note); Christensen et al. | Yes: the lab can split open-to-close from close-to-open |
| Bad against good news | Bad news drifts more | Chan | Partly (the sign of the move) |
| How extreme the news category is | More overreaction and reversal | Kwon-Tang | No (needs news categories) |
| Firm size and liquidity | Effects larger in small, illiquid stocks | Chan; Tetlock; Jiang-Li-Wang; Jansen-Nikiforov | Partly (dollar-volume rank) |
| Noise trading and market liquidity | Larger reversal | Jegadeesh et al. | Partly |
| Tick size and market structure | Shrinking effects; post-2016 earnings pricing faster | Dyl et al.; Christensen et al. | Fixed for the lab's period |
| Microcap inclusion and surprise measure | PEAD alive only with microcaps or text measures | Subrahmanyam; PEAD.txt | Not relevant to the S&P 500 |
| Restatement type and process length | Fraud and income cuts fall more; long processes dip later | Palmrose et al.; Audit Analytics | Partly (4.02 dates and later filings on EDGAR) |
| Surprise departure; successor named | Surprise is worse; no successor is followed by gains | Fahlenbrach et al.; Gabarro et al. | Partly (5.02 dates; the type needs reading the filing) |
| 8-K acceptance time and the event-to-filing lag | The filing date can trail the event and the session | Rule 232.13; Lerman-Livnat; Ben-Rephael et al. | Yes with EDGAR acceptance timestamps |

## Conflicting findings

- **Where the earnings date sits.** Reversal is about 70% weaker in the month after an announcement (Jegadeesh et al., formation window). It is about six times larger across the announcement itself (So-Wang, hold window), and about 60% larger than after extreme weeks before ordinary days (Jansen-Nikiforov). The windows differ, so both can hold.
- **Horizon.** No-news extreme moves reverse over days to months (Chan; Savor; Boudoukh et al.) against no-news drops falling about 6% further over a year, more than drops with news at about 4% (Lu-Wang-Wang).
- **Does news mean drift?** Yes for earnings in older samples and for news in general (Chan; Jiang-Li-Wang), against reversal after many non-earnings news categories (Kwon-Tang) and no underreaction to strategically timed non-earnings 8-Ks (Segal-Segal).
- **Is PEAD alive?** Dead in large stocks (Martineau; Subrahmanyam outside microcaps; Christensen et al. after 2016; PEAD.txt for the classic measure) against alive (Dickerson et al.; Hirshleifer et al.; text-based PEAD), with the disagreement traced to microcaps and the surprise measure.
- **Restatements.** A large fall at the announcement (Palmrose et al.) against no further fall and later gains after the restated filing (Audit Analytics; Frieder-Shanthikumar), with a short negative window for long restatements.
- **Departures.** Worse later performance after surprise director departures (Fahlenbrach et al.) against gains after CEO departures with no successor (Gabarro et al.) and mixed-to-positive returns after S&P 500 CEO changes (MarketWise).
- **The filing day.** Price pressure that reverts within days (Ben-Rephael et al., 2018 draft) against further moves in the direction of the pre-filing change (2021 draft). Both UNVERIFIED.

## Could not verify (open these before relying on them)

- Chan (2003): the abstract on a primary page, the sample period and the magnitudes (ScienceDirect returned 403; a Scribd copy exists).
- Boudoukh et al.: the size (about 80 bp) and horizon of the no-news reversal, and whether the 2019 RFS version keeps the result.
- Tetlock (2010): the reversal results (only working-paper search summaries).
- Jegadeesh et al.: the "nearly 70%" figure on the paper itself, a large-stock split and a post-2010 split.
- Dai et al.: how earnings days are removed from the signal and the size of the gain (the working-paper PDF at the Rochester site would not render).
- So-Wang and Jansen-Nikiforov: large-cap figures from the papers themselves; the journal of Jansen-Nikiforov.
- Lu-Wang-Wang: volume, issue and the size of shocks.
- Kwon-Tang: the sample years and the earnings-against-other-categories split.
- Christensen et al.: Appendix F.3 (overnight and next-open returns) and the exact count of announcements outside trading hours.
- Palmrose et al.: the abstract numbers. Segal-Feldman-Livnat (2008): its findings. Frieder-Shanthikumar (2009): its findings.
- Fahlenbrach et al.: sizes and horizons, and whether departures were identified from 8-Ks.
- Lerman-Livnat: which items drift, and the horizon.
- Ben-Rephael et al.: the published abstract and which draft's filing-day result survived.
- The share of Item 2.02 8-Ks furnished on the day of the earnings release; the share of S&P 500 releases outside trading hours (Nasdaq page timed out).
- Downloaded but unrendered PDFs:
  - `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/03e7e9ab-9976-4712-9a47-89d87df667da/tool-results/webfetch-1796108334117-i6hmyg.pdf`: the 2009 NBER conference draft of Tetlock.
  - `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/03e7e9ab-9976-4712-9a47-89d87df667da/tool-results/webfetch-1796108602019-e9zdd5.pdf`: the AEA 2018 conference file listed in search results with the Ben-Rephael et al. paper; its title could not be confirmed.
