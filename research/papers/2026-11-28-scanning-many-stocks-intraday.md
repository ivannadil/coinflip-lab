# Literature map: intraday rules that scan many stocks and pick a few

_Compiled 2026-11-28 by a research agent for the lab. This file builds on `2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 3, 4, 5, 10a) and `2026-11-28-intraday-rules-that-trade-often.md` (topics 1, 2a, 2d, 2f) and does not repeat them. Where an earlier entry gets newer evidence here, I say so. I did not open anything in `research/reports/` and did not look at any backtest result of the lab._

**How to read this file**
- "Opened" means I loaded a page that confirms authors, year and title: an IDEAS/EconPapers record, an arXiv abstract or ar5iv HTML page, a journal-hosted record, a firm page or a GitHub page.
- **No PDF rendered in this session.** WebFetch returned PDFs as compressed binary, and the local reader failed because `pdftoppm` is not installed. Where an ar5iv HTML version existed (Heston-Korajczyk-Sadka; Zawadowski et al.; Krause et al.) I read the full text through a summarising fetch tool. Everything else is **abstract or index record only** unless stated.
- **(secondary)** means the number comes from a review site that quotes the paper's tables, not from the paper. **(snippet)** means a search-engine excerpt of a page I could not open. Treat both as UNVERIFIED until checked against the paper.
- **PRACTITIONER** means not peer-reviewed: the strategy authors' own working paper, a blog, a GitHub repository or a forum.
- "(my arithmetic)" marks numbers I computed from sourced inputs.

## What this means for a bot that scans many stocks

These are facts about evidence, costs and data. They are not recommendations.

1. **The best-known "stocks in play" result has one independent test that models fills, and it is net negative after the paper's sample.** The original (Zarattini, Barbon, Aziz 2024; PRACTITIONER working paper) charges commission only, and two reviews that quote its full text say slippage is never modelled (secondary). A pre-registered QuantConnect rebuild (Sun 2026; PRACTITIONER) charged spread plus an assumed adverse-selection cost. It measured a gross edge of +0.206R per trade in 2016–2019, falling to +0.078R in 2020–June 2026. The out-of-sample net was −0.0855R per trade (t = −2.16), and −0.30R (t = −3.94) for 2024–2026, the years after publication. Fill costs, not the commission, were the dominant cost.
2. **Without the "in play" filter the same breakout earned little.** The paper's own unfiltered 5-minute breakout made about 3.2% a year with Sharpe 0.48 over 2016–2023, against 41.6% and Sharpe 2.81 for the top-20 relative-volume version (secondary, two reviews agree). The selection step, not the breakout, carries the reported result.
3. **Cross-sectional patterns inside the day are real but smaller than the cost of trading them on their own.**
   - Same-half-hour continuation (Heston, Korajczyk, Sadka 2010) is about 1–3 bp per half-hour for the winner-minus-loser decile. In the authors' own Table VII it turns negative after spreads in every size group. A 2025 follow-up says the pattern persists out of sample.
   - The end-of-day reversal is about 3 bp a day gross in the authors' sample.
4. **The end-of-day reversal weakened in the largest stocks after 2019, per the first independent pre-registered test.** Vidovich and Zerjal (Nov 2026, preprint) report 3.13 bp a day (t = 7.5) for 2016–2019. Results after 2019:
   - 2020–2022: about zero.
   - 2023–Oct 2026: 3.05 bp (t = 3.0) in S&P 500 stocks excluding about 80 heavily traded names.
   - 2023–Oct 2026, full S&P 500: only 0.74 bp (t = 0.55).
   - All of this is gross and long-short. The long-only leg is not reported separately.
5. **After a large intraday move, reversal is the average outcome for moves without news, and continuation is more likely for moves with unscheduled news.**
   - Intraday reversal without news: Zawadowski et al. 2004 for stocks; Xiao et al. 2020 for ETFs.
   - Continuation with news: Xiao et al. 2020; Jiang, Li, Wang 2021 at a horizon of days.
   - Minute bars carry no news flag, so this split cannot be tested from bars alone.
6. **Costs spike exactly when these signals fire.**
   - On the NYSE in 2000–2002, spreads rose to about 6 times normal after extreme moves and wiped out most of the contrarian profit; on Nasdaq they did not (Zawadowski et al.).
   - Spreads are widest at the open. In Nasdaq-100 stocks in 2016, small-tick names needed from about 1 to 49 minutes for the spread to fall below 1.5 times its daily average (Krause et al.).
   - Retail buyers of high-attention stocks at the open pay implicit costs that often exceed the effective half-spread (Berkman et al. 2012).
7. **Documented cost levels span more than an order of magnitude.**
   - About 1.4–3 bp effective spread for S&P 500 stocks (Hagströmer; snippet-level numbers).
   - About 12 bp for S&P 1500 stocks in 2003–2017 (Jahan-Parvar and Zikes; snippet).
   - 7–46 bp per measured retail round trip across brokers (Schwarz et al. 2025; in the earlier file).
   - About $0.16–$0.24 a share per round trip for opening-range trades in volatile "in play" names (Sun 2026; PRACTITIONER).
   - At 10–15 round trips a day, the yearly cost is between about 8% and 470% of the money cycled through one position slot (table in section 6).
8. **Long-only matters for every family here.**
   - The papers' headline numbers are long-short.
   - Where the legs are described, the long side is the stronger one: losers carry the end-of-day reversal (Baltussen et al., abstract); drops reverse more than rises (Zawadowski et al.; Xiao et al.).
   - The opposite also holds: buying high-attention stocks at the open has a documented hidden cost (Berkman et al.).
   - No opened source reports the long-only leg of the stocks-in-play breakout.
9. **Data needs, from the papers:**
   - Survivorship-free universes (the paper and Sun include delisted stocks; one GitHub test used only currently active symbols).
   - Quotes, or at least a spread estimate. The Ardia-Guidotti-Kroencke estimator works on minute OHLC bars when bars average at least two trades, but low-frequency estimators are biased upward when costs are small relative to volatility.
   - A news or earnings calendar to separate news moves from no-news moves.
   - Opening and closing auction prices, as distinct from the first and last minute bar.
10. **Post-publication evidence is thin and mostly non-peer-reviewed.**
    - For every topic here, the newest tests are 2026 preprints or blogs.
    - I found no peer-reviewed, out-of-sample, net-of-cost test of any multi-stock intraday selection rule on 2016–2026 US data. That is UNVERIFIED as a negative.

---

## Per-topic entries

### 1. "Stocks in play": morning selection by unusual volume, news or gap, then breakout or fade

Follow-up to the 11-21 file, entry 3.

**Canonical paper**
- Zarattini, Barbon, Aziz (2024), "A Profitable Day Trading Strategy For The U.S. Equity Market", Swiss Finance Institute RP 24-98, [IDEAS](https://ideas.repec.org/p/chf/rpseri/rp2498.html), [Concretum page](https://concretumgroup.com/a-profitable-day-trading-strategy-for-the-u-s-equity-market/).
- **PRACTITIONER.** It is an unrefereed working paper. Two of the three authors run a strategy-research firm and a day-trading education business.
- Read: abstract page and firm page only. The PDF ([St. Gallen bitstream](https://alexandria.unisg.ch/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/download)) did not render. Table numbers below come from two reviews that quote the paper: [Tradoki, 19 Sept 2026](https://blog.tradoki.com/posts/opening-range-breakout-stocks-in-play-research) and [DanFin, 29 July 2026](https://danfin.net/opening-range-breakout-research). Both are PRACTITIONER, with affiliate or commercial interests disclosed on DanFin.

**What the paper did**
- **Sample:** 2016–2023, more than 7,000 US stocks. Delisted stocks are included per Tradoki (secondary). The data source is not visible to me.
- **Filters:** price above $5, 14-day average volume of at least 1M shares, 14-day ATR above $0.50.
- **"In play":** relative volume of the first 5 minutes against its 14-day average, at least 100%, top 20 per day.
- **Trade:** enter on a break of the first 5-minute bar's high or low, stop at 10% of ATR, exit at the close. Risk 1% per trade, leverage capped at 4x. Long and short.
- **Trades a day:** up to 20 names a day. A realised count was not visible.
- **Cost:** $0.0035 a share commission. That is about 0.7 bp a side on a $50 stock (my arithmetic). No spread or slippage (secondary; both reviews).

**Results (secondary)**

| Version | Annual return | Sharpe | Notes |
|---|---|---|---|
| Unfiltered 5-minute ORB | 3.2% | 0.48 | Alpha 3.3% |
| Top-20 in play, 5-minute range | 41.6% | 2.81 | Alpha 35.8%, max drawdown 12%, hit rate 48.4% |
| Top-20 in play, 15-minute range | 17.4% | 1.43 | |
| Top-20 in play, 30-minute range | 2.3% | 0.21 | |
| Top-20 in play, 60-minute range | 4.1% | 0.40 | |

- **Average trade by relative volume:** about −0.02R below 100%, +0.08R above 100%, +0.38R above 3,000% (secondary).
- **No t-statistic** was visible.

**Mechanism claimed:** News and unusually high volume mean an order-flow imbalance at the open that persists through the day.

**What would break it, per critics:**
- Spread, slippage and adverse selection at the open. A 0.08R average trade is erased by about 4 cents of slippage on a $0.50 R (Tradoki's arithmetic).
- Leverage.
- One 8-year window.
- No held-out period (DanFin).
- Stops filling worse live than on minute bars (QuantConnect forum).

**Independent tests**

| Test | Type | Sample | Universe (delisted?) | Bar | Trades a day | Cost assumed | Gross | Net | Read |
|---|---|---|---|---|---|---|---|---|---|
| QuantConnect, "Opening Range Breakout for Stocks in Play" ([page](https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/)) | PRACTITIONER | Calendar 2016 only | 1,000 most liquid US stocks above $5 (not stated) | 1-minute | not stated | **None specified** | Sharpe 2.40, beta −0.04 | — | Full page and thread |
| Sun (js3872), "Pricing the Fill" ([GitHub, Aug–Sept 2026](https://github.com/js3872/Pricing-the-Fill)) | PRACTITIONER, pre-registered | In sample 2016–2019; out of sample 2020 to June 2026 | 500 most liquid by dollar volume, point-in-time, **delisted included** | QuantConnect minute bars | about 1.9–3.4 (labels unclear) | $0.0035/share; half-spread 1.5 bp; adverse selection 0.025 × ATR (assumed, not measured); borrow 3%/yr. Round trip about $0.16/share in sample, $0.24/share out of sample | +0.206R in sample; +0.078R out of sample | In sample +0.0025R; **out of sample −0.0855R (t = −2.16)**; 2020–23 −0.0066R; **2024–26 −0.30R (t = −3.94)** | Full README |
| POB-CL-DT PR #12 ([GitHub, 30 Sept 2026](https://github.com/patrickobirmingham-eng/POB-CL-DT/pull/12)) | PRACTITIONER | not stated | Alpaca SIP, currently active symbols only (**survivorship bias**) | 1-minute | — | $0.01/share stop slippage; doubled in a robustness run | — | **No results posted** | Full PR page |

Notes on the Sun test:
- **It differs from the paper.** It uses the top 5 names, not 20, keeps only stocks with ATR of at least $3, exits at the close only, and adds one filter chosen in sample.
- **Its earlier build mislabelled costs.** Its "gross" was computed from fill prices that already included slippage, so measured friction looked about ten times smaller than it was.
- **Cheap fills still lost after 2023.** With 2¢-a-side fills and no adverse selection, the rule lost 89.5% in 2024 and 51.1% in 2025.
- **The author leaves one door open.** He notes that a filter cutting liquidity costs is untested.

**Own sample vs after vs after publication**
- **Own sample (2016–2023):** strong gross edge, with commission only.
- **After the sample:** the only fill-modelled test shows the gross edge shrinking, from +0.206R in 2016–19 to +0.078R in 2020–26.
- **After publication (SSRN Feb 2024):** net −0.30R a trade for 2024–June 2026 in that test.

**Fund launched:** none found (UNVERIFIED as a negative). The authors' firms sell research, tools and education.

**Verdict: CONTESTED, leaning DEAD after realistic fill costs.** There is no peer-reviewed test. The one independent pre-registered test that prices fills is significantly negative after publication, and its gross edge also shrank.

**State variables (from the paper and its tests):**
- Relative volume: higher means a larger average R (paper).
- Opening-range length: 5 minutes is best and 30–60 minutes is weak (paper).
- ATR relative to price, and R relative to price. In Sun's test, the filter that helped in sample reversed sign out of sample.
- Spread and adverse selection at the open.
- Calendar regime: it failed after 2023 even with cheap fills.

**Data and frictions:**
- 1-minute bars for the whole listed universe, including delisted names, plus a 14-day history of opening-5-minute volume for each stock.
- Quotes at 9:30–9:40 are needed to price fills honestly.
- The paper's results include shorts, so for this lab the long-only leg is unknown. Halts and borrow matter only for the short leg.

### 2. Which stocks to hold over the next half hour or hour, given the day so far

**2a. Same-time-of-day continuation (periodicity).** Follow-up to the 11-21 file, entry 4.
- **Paper:** Heston, Korajczyk, Sadka (2010), JF 65(4):1369–1407, peer-reviewed. [arXiv abstract](https://arxiv.org/abs/1005.3535); full text read via [ar5iv](https://ar5iv.labs.arxiv.org/html/1005.3535).
- **Sample:** Jan 2001 – Dec 2005, NYSE TAQ, 1,715 NYSE common stocks. Delisting treatment is not mentioned. 13 half-hour bars a day; the overnight return is excluded.
- **Magnitude:** winner-minus-loser decile on the same half-hour one day earlier earns **3.01 bp per half-hour**. Fama-MacBeth t ≥ 9.62 at daily lags in the first week. Significant for about 40 days.
  - Excluding low-priced stocks: 1.93 bp (t = 10.34).
  - Small stocks earn about 5 bp before costs; medium and large stocks about 1–3 bp.
  - Lags 1–12 (the rest of the same day) *reverse*: about −4.67 bp. The lag-1 reversal is a liquidity effect lasting 30–60 minutes.
- **Costs:** after spreads (four transactions), results are **negative in every size group**: medium about −20 bp, large about −14 bp. The implied one-way cost is 4–7 bp for small stocks. The authors say it is not a stand-alone profit opportunity, but that timing trades can save about the effective spread.
- **Long-only leg:** reported in the internet appendix, which I did not see. Significance comes mostly from the extreme deciles.
- **After the sample:** Haendler, Heston, Korajczyk, Sadka (2025), [Kellogg page](https://www.kellogg.northwestern.edu/academics-research/research/detail/2025/the-intra-day-stock-return-periodicity-puzzle/), abstract only, working paper.
  - The patterns "persist out-of-sample".
  - VWAP-like trading explains the open periodicity, and market-on-close trading the close.
  - Proxies explain all of the open and mid-day periodicity and up to 30% of the close.
- **Related:** Murphy and Thirumalai (2017), JFR 40(4):455–477, [IDEAS](https://ideas.repec.org/a/bla/jfnres/v40y2017i4p455-477.html), abstract only. Institutions that repeat the same half-hour across days drive the predictability, and liquidity providers compete to trade against that flow.
- **Related:** Bogousslavsky (2016), JF 71(6), [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:6:p:2967-3006), abstract only. This is the theory: infrequent rebalancing makes autocorrelations change sign at the rebalancing horizon.
- **Verdict: ALIVE as a pattern, not tradable alone after costs** (by the authors' own cost table). Its documented use is execution timing.

**2b. End-of-day reversal (last 30 minutes).** Follow-up to the 11-21 file, entry 10a, with newer independent evidence.
- **Paper:** Baltussen, Da, Soebhag, "End-of-Day Reversal", SSRN 5039009 (Nov 2024; later drafts). Working paper.
  - [OptionMetrics page](https://optionmetrics.com/research/a-soebhag-g-baltussen-and-z-da-end-of-day-reversal/) and [Erasmus news page, June 2025](https://www.eur.nl/en/news/end-day-reversal-pattern-second-place-quantpedia-awards-2025) opened. SSRN returned 403, and the [PDF](https://academicweb.nd.edu/~zda/EOD.pdf) did not render.
  - Abstract: the effect comes mainly from **price pressure on intraday losers**, through retail attention buying and short sellers' end-of-day risk management. Liquidity and gamma do not explain it. It appears only in the last 30 minutes.
  - [CXO, partial view](https://www.cxoadvisory.com/?p=46335): Jan 1993 – Dec 2019; stocks above the NYSE 10th size percentile and above $5. Value-weighted long-short quintiles earn **3.5 bp a day gross** (8.8% a year); equal-weighted 4.4 bp. Before costs.
  - The 11-21 file records 3.55–6.15 bp a day over 1993–2024 from a later draft.
- **Independent test:** Vidovich and Zerjal (6 Nov 2026), "The End-of-Day Reversal After 2019: A Pre-Registered Test on S&P 500 Stocks Excluding Heavily Traded Names", [arXiv 2611.09286](https://arxiv.org/abs/2611.09286). Preprint. Abstract page plus a [Retail Quant summary (15 Nov 2026)](https://theretailquant.cc/research-methods/sp500-end-of-day-reversal-after-2019-pre-registered-test) (secondary).
  - **Data:** Alpaca SIP bars, point-in-time S&P 500 membership, Jan 2016 – Oct 2026. Delisting treatment is not explicit. Signal: prior close to 15:00; return from 15:30 to the last trade before the auction. Dollar-volume-weighted. Long-short. **No costs.**

  | Universe | 2016–2019 | 2020–2022 | 2023–Oct 2026 |
  |---|---|---|---|
  | Primary (S&P 500 minus about 80 names) | 3.13 bp (t 7.52) | −0.05 bp (t −0.05) | 3.05 bp (t 2.98) |
  | 80 largest names | 3.88 bp (t 5.74) | 1.19 bp (t 0.76) | 0.33 bp (t 0.18) |
  | Full S&P 500 | 3.40 bp (t 6.65) | 0.46 bp (t 0.38) | 0.74 bp (t 0.55) |

  - 2023 alone is 6.62 bp (t = 6.05), about 56% of the late total. 2024–2026 pooled is 1.80 bp (t = 1.37).
  - None of the four pre-registered mechanism tests passes, including the 0DTE and leveraged-ETF tests.
  - The excluded-name list is unpublished.
  - The summary's own illustration charges 1.5 bp a side and leaves the extreme-quintile book at about −1.7 bp a day (secondary).
- **Own sample vs after:**
  - 1993–2019/2024: strong in the authors' sample.
  - 2020–2022: zero.
  - 2023–2026: positive only outside the largest names.
  - After SSRN posting (2025–Oct 2026): 2.10 and 2.58 bp a year in the primary sample.
- **Verdict: WEAKENED.** It is robust in the authors' long sample. The first independent test finds it absent in 2020–22 and not significant in the full S&P 500 since 2023. The gross size (about 3 bp a day) is the same as one round trip's cost in large caps.
- **Long-only leg:** described as the stronger leg (losers) in the abstract. No opened source gives its size separately.

**2c. Overnight versus intraday tug of war**
- **Paper:** Lou, Polk, Skouras (2019), JFE 134(1):192–213, [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:134:y:2019:i:1:p:192-213), abstract only. Peer-reviewed.
  - Across 14 strategies, profits accrue either overnight or intraday, often with opposite signs.
  - Firm-level continuation holds within each part of the day, with cross-period reversal that lasts years.
  - Momentum's profit is overnight. Its intraday alpha is about −3.02% a month, against an overnight alpha of 3.47% (snippet of an NBER draft, UNVERIFIED).
  - A search excerpt (snippet) says the authors note costs would make the profits "much less attractive".
- **Newer:** Glasserman, Krstovski, Laliberte, Mamaysky (July 2025), [arXiv 2507.04481](https://arxiv.org/abs/2507.04481), abstract only, preprint. News topics explain much of the overnight-minus-intraday gap, and out of sample they forecast which stocks do well overnight and poorly intraday.
- **Post-publication test of the stock-level tug of war:** none found (UNVERIFIED as a negative). The 11-21 file already lists the Akbas et al. replication failures abroad.
- **Verdict: CONTESTED** as a trading signal. The decomposition is well documented, but there is no net-of-cost intraday test.
- **Long-only reading:** this is my inference from the abstract, not a tested result. For a rule that only holds during the session, the documented intraday component of momentum-type sorts is the negative one.

**2d. Cross-sectional momentum or reversal over 30–60 minutes at other times of day**
- I found **no peer-reviewed US paper** that tests a 30–60 minute winner/loser sort earlier in the day net of costs (UNVERIFIED as a negative).
- What exists at the stock level:
  - The lag-1 to lag-12 reversal inside the day in Heston-Korajczyk-Sadka (−4.67 bp per half-hour, before costs).
  - The end-of-day reversal (2b).
  - The 15-minute reversal in Baule et al. (in the earlier 11-28 file).
- A Southampton PhD thesis (international, first half-hour predicting last half-hour cross-sectionally) is known only from a snippet; the page returned 403. UNVERIFIED.

### 3. After a large move in one stock within the day: reversal for liquidity, or continuation on news

| Item | Type | Sample | Universe | Bar | Event / horizon | Cost | Result | Read |
|---|---|---|---|---|---|---|---|---|
| Zawadowski, Andor, Kertész (2004), "Short-term market reaction after extreme price changes of liquid stocks", [arXiv cond-mat/0406696](https://arxiv.org/abs/cond-mat/0406696) | Preprint (journal version not confirmed) | 2000–2002, TAQ | 47–252 liquid NYSE and 101–144 Nasdaq stocks a day, priced above $10 | 1-minute (last trade plus last bid/ask) | Move of at least 4% and at least 8 times normal 60-minute volatility within 60 minutes; hold 0–60 minutes; first 5 and last 60 minutes excluded | Buy at ask, sell at bid | Abnormal reversal: NYSE +1.1% after drops, −0.6% after rises; Nasdaq +2.1% / −1.7%. **After spread:** Nasdaq +1.60% (t 3.87); NYSE +0.44% (t 1.53, not significant) | [ar5iv full text](https://ar5iv.labs.arxiv.org/html/cond-mat/0406696) |
| Rif, Utz (2021), QREF 81:123–133, [IDEAS](https://ideas.repec.org/a/eee/quaeco/v81y2021icp123-133.html) | Peer-reviewed | Jan 2014 – Jan 2019 | Nasdaq-100 members | 1-minute from nanosecond data | Worst 1-in-1,000 one-minute return; next minute | not in abstract | About 31% of the drop reverses within the next minute; larger in the most liquid and largest firms | Abstract |
| Xiao, Yin, Zhao (2020), "Jumps, News, and Subsequent Return Dynamics: An Intraday Study", JFR 43(3):705–731, [vLex excerpt](https://law-journals-books.vlex.com/vid/jumps-news-and-subsequent-855590156) | Peer-reviewed | 2002–2016 | 205 US broad-index ETFs (not single stocks); 212,439 jumps, 43% news-related (RavenPack, macro) | high-frequency (bar not stated) | 15-minute intervals; at least 60 minutes after | not addressed | No-news jumps reverse for at least 60 minutes. Scheduled-news jumps reverse. **Unscheduled-news jumps continue.** Negative jumps reverse more | Introduction only |
| Jiang, Li, Wang (2021), "Pervasive underreaction: Evidence from high-frequency data", JFE 141(2):573–599, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v141y2021i2p573-599.html) | Peer-reviewed | not in abstract | US stocks, TAQ plus RavenPack (per [RavenPack page](https://www.ravenpack.com/research/news-momentum)) | high-frequency split of daily returns | Days after news | "after transaction costs" (abstract) | News-driven returns drift for several days without reversal; non-news returns reverse. Stronger when investors are distracted, and for overnight/weekend news and small firms | Abstract and summary |
| Dyl, Yuksel, Zaynutdinova (2019), JBR 95:1–12, [IDEAS](https://ideas.repec.org/a/eee/jbrese/v95y2019icp1-12.html) | Peer-reviewed | 1986–2015 | US stocks | Daily | After extreme one-day moves | — | Overreaction to no-news moves; underreaction to firm news. Larger in small, low-institutional-ownership firms. **Decimalization shrank both reversals and continuations** | Abstract |
| Boudt, Petitjean (2014), JFM 17:121–149, [EconPapers](https://econpapers.repec.org/RePEc:eee:finmar:v:17:y:2014:i:c:p:121-149) | Peer-reviewed | not in abstract | 30 DJIA stocks | 2-minute (working-paper version) | Around jumps | — | Jumps come with a sharp rise in trading costs and immediacy demand, amplified by news; liquidity supply stays resilient. A working-paper snippet says only about 5% of jumps match firm news (UNVERIFIED) | Abstract |
| Lee (2012), RFS 25(2):439–479, [IDEAS](https://ideas.repec.org/a/oup/rfinst/v25y2012i2p439-479.html) | Peer-reviewed | not in abstract | US stocks | Intraday | What predicts jumps | — | Jumps follow macro releases (FOMC, payrolls, jobless claims) and index jumps. Firm-level predictors: earnings, analyst recommendations, past jumps, dividend dates | Abstract |
| von Beschwitz, Keim, Massa (2018/2020), "First to 'Read' the News", [Fed IFDP 1233](https://www.federalreserve.gov/econres/ifdp/first-to-quotreadquot-the-news-new-analytics-and-algorithmic-trading.htm); RAPS 10(1) | Peer-reviewed (RAPS) | not in abstract | US stocks | high-frequency | Minutes after articles | — | News analytics speed the price response and reduce liquidity. Analytics errors cause small, quickly corrected distortions. HFTs trade on the signals | Abstract |
| So, Wang (2014), JFE 114(1):20–35, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v114y2014i1p20-35.html) | Peer-reviewed | not in abstract | US stocks | Daily | Before earnings | — | Short-term reversals are about 6 times larger before earnings, as pay for market makers' inventory risk | Abstract |

- **Mechanism claimed:**
  - Without news: temporary order-flow pressure, overreaction or illiquidity. Liquidity providers are paid to absorb it, and the price comes back.
  - With news: underreaction and slow updating, so the price keeps moving.
  - Selling pressure reverses more than buying pressure: negative jumps reverse more (Xiao), and drops reverse more than rises (Zawadowski).
- **Own sample vs after:**
  - The one test that charges the spread directly is the 2000–2002 sample (Zawadowski).
  - 2014–2019 evidence (Rif and Utz) finds the reversal happens **within one minute**, too fast for a rule that decides once a minute and fills at the next bar.
  - Decimalization shrank both reversals and continuations (Dyl et al.).
  - I found no 2016–2026 net-of-cost test of a 5–30 minute post-jump rule in US single stocks (UNVERIFIED as a negative).
- **Verdict: CONTESTED for tradability.** The direction split (no news means reversal, unscheduled news means continuation) is well documented. But the only spread-paying test is 20+ years old, the modern evidence puts most of the reversal inside one minute, and spreads widen exactly at the event.
- **State variables:**
  - News present, and scheduled vs unscheduled.
  - Sign of the move: drops reverse more.
  - Firm size and liquidity: reversal is bigger in small, illiquid stocks (Dyl), but Rif and Utz find it relatively bigger in the most liquid Nasdaq-100 names at the 1-minute horizon.
  - Spread widening after the event: large on the NYSE in 2000–02.
  - Investor distraction (Jiang et al.).
  - Pre-earnings windows: larger reversals (So and Wang).
- **Data and frictions:**
  - A news feed or at least an earnings and macro calendar. Bars do not say whether a move had news.
  - Quotes at the event minute.
  - Halt flags: limit-up/limit-down pauses happen during exactly these moves. I did not research the halt rules here.

### 4. Overnight gaps in single stocks, including earnings gaps: continue or fade during the day?

- **Berkman, Koch, Tuttle, Zhang (2012), "Paying Attention: Overnight Returns and the Hidden Cost of Buying at the Open", JFQA 47(4):715–741**, [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v47y2012i04p715-741_00.html). Peer-reviewed; abstract only.
  - Sample: the 3,000 largest US stocks, 1996–2008 (snippet of a search summary).
  - Positive overnight returns reverse during the day, because the open is high relative to later prices.
  - The effect is concentrated in stocks that recently drew retail attention and in hard-to-value, costly-to-arbitrage stocks. It is stronger when retail sentiment is high.
  - Retail buyers at the open pay implicit costs that often exceed the effective half-spread.
- **Aboody, Lehavy, Trueman (2010), RAST 15(2):317–344.** Peer-reviewed; known from search results only (the Springer page redirected to a login and the PDF did not render).
  - For extreme past winners, the earnings-day close-to-open return is about +0.93% and the open-to-close about −1.21% (snippet, UNVERIFIED).
  - Sample: daily data from 1971 to Q3 2005 (working-paper snippet).
- **Christensen, Timmermann, Veliyev (2025), "Warp speed price moves: Jumps after earnings announcements", JFE 167**, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v167y2025ics0304405x25000182.html), abstract only.
  - Earnings announcements almost always cause jumps.
  - Post-announcement strategy returns are consistent with efficient price formation after 2016.
- **Grégoire, Martineau (2022), JAR 60(1):261–297** (known from search results; record not opened).
  - Earnings news is priced through quotes more than trades.
  - About 20% of after-hours announcements see no after-hours trade.
  - A bar series of trades can therefore misstate the "gap" before the open.
- **Bahcivan, Dam, Gonenc (2023), "New Avenues in Expected Returns: Investor Overreaction and Overnight Price Jumps in US Stock Markets".** Working paper; the [RUG PDF](https://www.rug.nl/feb/research/febri-research-reports/docs-2023/2023002-eef-def.pdf) did not render, so this is **UNVERIFIED** from snippets.
  - More than 9,700 US stocks.
  - Overnight jumps reverse over up to five days.
  - Larger reversal in stocks that are cheaper to arbitrage.
- **Bergsma, Fodor, Singal, Tayal (2020), Financial Management 49(3):769–804**, [vLex excerpt](https://law-journals-books.vlex.com/vid/option-trading-after-the-855622256).
  - Sample: 2012–2014, ISE options, more than 2,000 firms.
  - Signed option volume in the first 30 minutes predicts *lower* abnormal stock returns from 10:00 to 16:00.
  - Stronger after overnight earnings announcements, especially negative surprises, and in small, high-idiosyncratic-volatility stocks.
  - No cost figures.
- **Theses:** Turku 2011–2024 (overnight-to-intraday reversal "in every year", strongest after large gap-ups) is known only from snippets; the page returned 403. A thesis, not counted.
- **Gap rules on ETFs and futures:** see the earlier 11-28 file, 2d. Nothing found.
- **Verdict: CONTESTED.**
  - Fading attention-driven overnight gains intraday is documented in peer-reviewed work (Berkman et al.). It is a cost for long-only buyers at the open.
  - For earnings gaps, the newest peer-reviewed evidence (Christensen et al.) points to efficient pricing after 2016.
  - I found no peer-reviewed net-of-cost test of a single-stock gap-and-go or gap-fill rule (UNVERIFIED as a negative).
- **State variables:**
  - Retail attention and retail sentiment.
  - Valuation difficulty and arbitrage cost.
  - Whether the gap came from earnings or news (news leans to continuation; Jiang et al.).
  - Direction of the surprise.
  - Stock size.
- **Data:** prior close, the official opening auction price, minute bars from 9:30, and an earnings calendar with before-open or after-close timing. Quotes are needed because after-hours trades are sparse.

### 5. "Depending on the situation": conditions the papers say change the results

| Condition | Direction documented | Source (this file unless noted) |
|---|---|---|
| News present (unscheduled) | Continuation rather than reversal | Xiao et al. 2020 (ETFs); Jiang, Li, Wang 2021 |
| No news / scheduled macro release | Reversal | Xiao et al. 2020; Dyl et al. 2019 |
| Sign of the move | Drops reverse more than rises | Zawadowski 2004; Xiao 2020; Baldi-Lanfranchi et al. (11-21 file, entry 5) |
| Time of day | Periodicity strongest in the first and last half-hour; end-of-day reversal only in the last 30 minutes; spreads widest in the first minutes | Heston et al.; Baltussen et al.; Krause et al. |
| Stock liquidity and size | Reversal bigger in small, illiquid stocks (daily), but 1-minute reversal relatively larger in the largest Nasdaq-100 names. End-of-day reversal absent in the 80 largest S&P names since 2020 | Dyl; Rif and Utz; Vidovich and Zerjal |
| Relative volume / "in play" | Higher relative volume, larger average R (in the strategy authors' sample) | Zarattini et al. (secondary) |
| Retail attention and sentiment | Larger overnight-up, intraday-down pattern; larger hidden cost at the open | Berkman et al. 2012 |
| Investor distraction | Larger news drift | Jiang et al. 2021 |
| Market volatility / VIX | Reversal (liquidity provision) pays more when VIX is high; market intraday momentum stronger on volatile days | Nagel 2012 (11-21 file, entry 5); 11-28 file, topic 1 |
| Earnings window | Reversals about 6 times larger before earnings | So, Wang 2014 |
| Trend day vs range day (market-wide) | I found **no peer-reviewed paper** that conditions single-stock intraday rules on a trend/range classification (UNVERIFIED as a negative). The closest is the VWAP-cross rule losing on choppy days (11-28 file, 2c, PRACTITIONER) | — |
| Calendar regime | 2020–2022 was flat for the end-of-day reversal; 2024–2026 was negative for the stocks-in-play breakout even with cheap fills | Vidovich and Zerjal; Sun |
| Tick size, decimalization, HFT | Shrank reversals and continuations; shortened the predictive window | Dyl; 11-28 file, topic 1 |

### 6. Costs for scanning-and-picking rules

**Documented levels (opened sources; read depth in brackets):**
- **S&P 500 effective spread.** Hagströmer (2021), JFE 142(1):314–337, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v142y2021i1p314-337.html) [abstract].
  - The midpoint effective spread overstates the true cost by 13–18% for S&P 500 stocks, and by up to 97% for low-priced stocks.
  - Levels, from a working-paper snippet (UNVERIFIED): true about 1.37 bp, midpoint-based 1.61 bp. A later citation gives a 2.84 bp mean, period not stated.
- **S&P 1500 effective spread.** About 12 bp on average over 2003–2017 from TAQ (Jahan-Parvar and Zikes, FEDS 2019-051, [IDEAS](https://ideas.repec.org/p/fip/fedgfe/2019-51.html) [abstract; the number is from an introduction snippet, UNVERIFIED]).
  - Their abstract warns that daily-data cost proxies are biased upward when true costs are small relative to volatility.
- **Quoted spreads by size, NYSE, one day in July 2015** (SEC data highlight, [page](https://www.sec.gov/marketstructure/data-highlight/corporate-stock-trading-volume-spreads-and-depth-during-and-after-nyse-trading) [full]). Before a market disruption, quoted spreads were:
  - large caps 4.5 bp (NYSE) and 5.6 bp (Nasdaq);
  - mid caps 11–16 bp;
  - small caps 42 bp (NYSE).
  - One day only, quoted rather than effective.
- **Quoted half-spread for S&P 500 stocks.** About 1.7 bp in a 2008 benchmark period (cited inside Heston et al.).
- **At the open.**
  - Chung, Van Ness, Van Ness (1999), JFE 53(2), [IDEAS](https://ideas.repec.org/a/eee/jfinec/v53y1999i2p255-287.html) [record only; finding from search excerpts]: NYSE spreads fall sharply in the first minutes and rise in the last minutes (U-shape).
  - Krause, Fiegen, Guhr (2018), [arXiv 1812.07369](https://ar5iv.arxiv.org/html/1812.07369) [full text]. Data: Nasdaq-100, 7–11 Mar 2016 only.
    - Large-tick stocks reach a one-cent spread shortly after 9:30.
    - Small-tick stocks need about 1.3 minutes (CSCO) to 49 minutes (ORLY) for the spread to fall below 1.5 times its daily average. One stock's average fell by more than half after the opening period.
  - **I found no 2020s source giving a sourced multiple of open vs midday effective spreads for the top 100 or top 500 US stocks** (UNVERIFIED as a negative). One educational page claims 2–5 times; I treat that as UNVERIFIED.
- **After extreme moves.** On the NYSE (2000–02), the spread rose to about 6 times normal and decayed slowly. On Nasdaq it stayed flat (Zawadowski et al.).
- **Retail round trips.** 7–46 bp, excluding commissions, across six accounts at five brokers (Schwarz et al. 2025, JF; detailed in the 11-28 "who profits" file, item 13).
- **Opening-range trades in volatile "in play" names.** About $0.16 a share per round trip in 2016–19 and $0.24 in 2020–26, including assumed adverse selection (Sun 2026, PRACTITIONER).
  - On a $50 stock that is about 33–48 bp per round trip; on a $100 stock, about 16–24 bp (my arithmetic; the price is assumed).
- **Fees on small orders.** Alpaca's SEC and TAF fees on sells round up to the next cent, about 0.3 bp on a $1,000 sale (11-28 "who profits" file, items 11, 12, 14).
- **Institutional market impact.** About 9 bp for large-cap trades (Frazzini, Israel, Moskowitz 2018, via a secondary summary). Not relevant at $1,000–$2,500, where impact is negligible next to the spread. That second point is my inference.

**Yearly cost implied by 10 or 15 round trips a day** (my arithmetic: dollars = round trips a day × 252 × position size × c). c is the all-in round-trip cost in bp. The bands are drawn from the sources above: about 3 bp is a large-cap spread with no slippage; 10 bp is a mid-cap or open-hour range; 30–50 bp is measured retail round trips and the in-play open fills.

| c (round trip) | $1,000 position, 10/day | $1,000, 15/day | $2,500, 10/day | $2,500, 15/day | As % of one position slot's capital, 10/day / 15/day |
|---|---|---|---|---|---|
| 3 bp | $756 | $1,134 | $1,890 | $2,835 | 76% / 113% |
| 10 bp | $2,520 | $3,780 | $6,300 | $9,450 | 252% / 378% |
| 30 bp | $7,560 | $11,340 | $18,900 | $28,350 | 756% / 1,134% |
| 50 bp | $12,600 | $18,900 | $31,500 | $47,250 | 1,260% / 1,890% |

- **Reading the table:** if the rule spreads 10–15 round trips across, say, five position slots, each slot turns over 2–3 times a day. The required gross edge per round trip is simply c.
- **Per trade:** the end-of-day reversal (about 3 bp a day gross, long-short) and same-half-hour periodicity (1–3 bp per half-hour) are the same size as the bottom row of c or smaller.
- **Per year, as a percentage of total capital,** divide by the number of slots. For example, 10 round trips a day across five $2,000 slots in a $10,000 account at c = 10 bp costs about $5,040 a year, or 50% of the account (my arithmetic).

**Verdict:** cost levels are documented facts, not an effect. The spread of documented values (about 1.4 bp to about 50 bp per round trip, depending on stock, time of day and event) is wider than every gross effect in this file.

**State variables for cost:**
- Minutes since the open.
- Whether a large move or news just happened.
- Tick size relative to price.
- Market cap.
- Broker/wholesaler routing (Schwarz et al.; Dyhrberg, Shkilko, Werner 2025, JFE 168, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v168y2025ics0304405x25000595.html), abstract: wholesalers lower retail costs, most in small stocks).

**Data note:** Ardia, Guidotti, Kroencke (2024), JFE 161:103916, [repository](https://irf.fhnw.ch/entities/publication/f9b26d6d-1a1e-4767-af52-b5b253b5877f), [code](https://github.com/eguidotti/bidask).
- Their estimator gives the effective spread from OHLC bars and is documented as usable on minute bars, provided bars average at least two trades.
- Short windows give noisy estimates.
- It returns an average over the window, not the spread at a given minute.

---

## Conflicting findings

- **Stocks in play:** the authors report Sharpe 2.81 net of commission for 2016–2023. QuantConnect reports Sharpe 2.4 for 2016, with no costs. The fill-priced pre-registered rebuild is net negative for 2020–2026. These are different universes (7,000 vs 1,000 vs 500 names; top 20 vs top 5), so not a head-to-head test.
- **End-of-day reversal:** "present in almost every 5-year window" through 2024 (authors, 11-21 file) against "indistinguishable from zero in 2020–22, and 0.74 bp (t 0.55) in the full S&P 500 for 2023–26" (Vidovich and Zerjal). The universes differ: all stocks above the NYSE 10th percentile vs S&P 500.
- **Who reverses most at 1 minute:** the largest, most liquid Nasdaq-100 names (Rif and Utz 2014–19), against small, illiquid stocks at a daily horizon (Dyl et al.). Different horizons.
- **NYSE vs Nasdaq after extreme moves (2000–02):** profitable after spread on Nasdaq, not significant on the NYSE, because NYSE spreads widened about 6 times.
- **Earnings gaps:** older evidence shows an intraday reversal for past winners (Aboody et al., snippet). Newer evidence says post-announcement pricing is efficient after 2016 (Christensen et al.). Option-volume evidence says morning signals predict the rest of the day after overnight earnings (Bergsma et al., 2012–14).

## Funds launched to capture these effects

I found no ETF or public fund launched to trade stocks-in-play breakouts, end-of-day reversal, intraday post-jump reversal or gap rules (UNVERIFIED as a negative). Concretum Group (Zarattini) sells research and tools. Andrew Aziz's Bear Bull Traders and Peak Capital Trading are a day-trading education business and a prop firm. Those are commercial interests to note when reading their papers. The overnight-drift ETF that closed is in the 11-21 file, 10c.

## Sources I could not verify or read in full

- **PDFs that did not render:**
  - Zarattini-Barbon-Aziz (St. Gallen)
  - Baltussen-Da-Soebhag (nd.edu; saved as `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/webfetch-1795934763347-d5kvkc.pdf`)
  - Bahcivan-Dam-Gonenc (`.../webfetch-1795934810466-vv2m3y.pdf`)
  - Aboody et al. (`.../webfetch-1795935300846-bkom8z.pdf`)
  - Hagströmer working paper (`.../webfetch-1795935063461-m4rnp9.pdf`)
  - Jahan-Parvar-Zikes (`.../webfetch-1795935452450-w2ubui.pdf`)
  - Dyhrberg et al.
  - The CUNY HFT-liquidity paper (`.../webfetch-1795935492101-rffmzf.pdf`)
- **Numbers from secondary reviews only:** every Zarattini-Barbon-Aziz table figure except Sharpe 2.81 and 36% alpha, which are on the abstract page.
- **Snippet-only (UNVERIFIED):**
  - Hagströmer's 1.37/1.61 bp and the 2.84 bp citation.
  - Jahan-Parvar and Zikes's 12 bp.
  - Aboody's +0.93% / −1.21%.
  - The Lou-Polk-Skouras intraday momentum alpha.
  - Berkman's sample period.
  - Boudt's "5% of jumps have firm news".
  - Bahcivan et al. in full.
  - The Turku and Southampton theses.
  - The 2–5 times open-spread claim.
  - A Nifty-50 ORB replication and a "Ferrsir/semi-edge" test log that appeared in search results but were not opened.
- **Blocked:** SSRN (403), Alpha Architect (403), Taylor & Francis "Persistence or reversal? abnormal trading volume" (403), MDPI (403), nasdaq.com articles on spreads (timeouts), studylib copy of SSRN 4729284 (429).
