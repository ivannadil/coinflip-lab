# New evidence (2024-2026) on three effects the lab runs in paper or shadow: month-end stock-bond rebalancing (H004), month-end Treasuries (H007), short-dated SPY put selling (O01, O02)

_Compiled 2026-12-19 by the literature scout (weekly sprint). Paper research only: nothing here is a lab result or a recommendation. I did not open `research/memory/`, `research/reports/` or any backtest or data file. 14 web searches._

**Graveyard check.** `STRATEGY_REGISTRY.md` read. H004 (lean against month-end rebalancing, SPY vs IEF) and H007 (TLT, last three sessions) are SHADOW; O01 (one-week ATM SPY put) and O02 (one-session ATM SPY put) are FORWARD_TEST; O03 (put spread) is a CARD. H040 (monthly ATM SPY put, modelled from VIX, only above the 10-month average) is REJECTED. None of the three mechanisms below is in the graveyard.

**Already in earlier notes, not repeated here:** Harvey-Mazzoleni-Melone (HMM) signals and in-sample sizes, Hartley-Schwarz, Dyer-Fleming-Shachar (Sept 2026), CXO's TLT doubt (`2026-11-21-calendar-overnight-and-flow-effects.md`); OHLCV 2010-2026 auction/month-end test, Lou-Yan-Zhang (`2026-12-04-treasury-auction-cycle.md`); Vilkov 2023/24, Chong, Almeida et al., Bandi et al., O'Donovan, Muravyev-Ni abstract, ERN 2024, Wysocki, Wang et al. (`2026-12-04-options-short-dated-buying-and-exits.md`); Dew-Becker-Giglio 2025 full text, Cboe index rules, Bondarenko 2019 (`2026-12-11-option-selling-tail-and-cboe-indexes.md`, `2026-12-04-options-selling-premium.md`).

**Reading labels.** [full page] = whole web page read. [abstract] = abstract or listing. [teaser] = paywalled page, free part only. [excerpt] = search-engine snippet only, so UNVERIFIED. PRACTITIONER = blog, vendor, asset manager or broker, not peer-reviewed. **No PDF decoded this session** (EDHEC/AFA copy of HMM, Graziani 2024, Dim et al. WFA, Khalil CBS, Whelan AEA 2025, Terstegge all came back binary), so every academic item here is abstract-level or a summary.

---

## 1. Month-end stock-bond rebalancing flows (HMM, NBER w33554)

### What is new

**1a. HMM itself: no later published version found.**
- IDEAS record (https://ideas.repec.org/p/nbr/nberwo/33554.html) [abstract]: still NBER WP 33554, no revision note, no journal listed. NBER page returned 403.
- Newer drafts exist: an AFA-hosted PDF (https://afajof.org/management/viewp.php?n=144452) whose bookmarks title it "Rebalancing: Motivation, Measurement, and Interpretation", with new sections "external validity", "seasonal patterns", "long-term evidence", "spillovers in international equity" and "front-running rebalancers" (bookmarks only; body did not decode; UNVERIFIED in content). An EDHEC copy dated March 2026 (SSRN 5122748) and EDHEC slides also exist; neither decoded. Whether these extend the sample past March 2023 is **unknown**.
- Duke Fuqua Insights (4 Feb 2025, https://www.fuqua.duke.edu/duke-fuqua-insights/what-do-pensions-lose-from-rebalancing) [full page]: confirms sample 1997-2023, cost about $16 billion a year, about $20 trillion of assets on fixed-target rebalancing. A pension at the authors' roundtable said its own "alpha desks" trade on the predictability. No post-publication test.
- Inquire Europe recap (13 Nov 2025, https://www.inquire-europe.org/news/in-case-you-missed-it-the-unintended-consequences-of-rebalancing/) [full page]: equity impact about 17 bp, bond impact about 3 bp, gone in about two weeks; robust to momentum, VIX, MOVE, uncertainty, sentiment; strategy has positive skew, best in illiquid periods. No new sample.
- Bloomberg (Feb 2025), as relayed by a search summary: a portfolio built to anticipate the rebalancing "returned 9.9% annually". [excerpt] UNVERIFIED; the Fuqua page does not contain the figure.

**1b. A reply: L&G Asset Management America, "A rebuttal of rebalancing downsides" (7 Oct 2025).** PRACTITIONER, and an interested party (a pension and index manager). https://am.landg.us.com/insights/insights-blog/a-rebuttal-of-rebalancing-downsides [full page]
- Test: Goldman Sachs estimates of month-end institutional equity rebalancing, scaled by market turnover, against S&P 500 returns in the 3 days before and the 3 days after each month-end, **31 Jan 2020 to 30 Jun 2025**.
- Result: "no such relationships" before or after. No coefficients in the text (figures only), no t-statistics.
- Limits: equities only, not the stock-minus-bond spread HMM predict; uses a sell-side flow estimate, not HMM's simulated 60/40 weight; ±3-day windows, while HMM say the calendar effect sits in the last 4-5 sessions and is weak on the last day. It also names T+1 settlement (May 2024), CTAs and private assets as reasons the model may be off.
- Also: a second L&G calculation (60/40 S&P/US Aggregate, Dec 1996 to Jun 2025) says rebalancing's compounding benefit can offset front-running costs (example −12 bp for weekly rebalancing measured monthly).

**1c. Practitioner replications with data after 2023.**
- **Beyond Passive Investing, "Two Calendar Effects at the Month Boundary" (5 Apr 2026)**, PRACTITIONER, no named author. https://beyondpassive.substack.com/p/two-calendar-effects-at-the-month [full page]
  - Data: VTI and TLT, real ETF prices only, Aug 2002 to **Jun 2025**, 273 signal months, close-to-close, market-on-close assumed.
  - Signal: VTI minus TLT over the first 15 trading days. When bonds led (B>S), long VTI in the last 5 days: +0.68 pp per trade above its normal 5-day return, permutation percentile 99.9. When stocks led, long VTI at the start of next month failed (93.2nd percentile, p = 0.068) and was dropped.
  - Combined overlay (with the TLT sleeves of section 2): about 2.2-2.8% a year, volatility under 2%, drawdown under 2.3%. **No slippage or short-borrow cost modelled.** No subperiod split, so no separate post-2023 number.
- **Concretum Group, "How to generate alpha from rebalancing flows" (2026, undated)**, PRACTITIONER. https://concretumgroup.com/how-to-generate-alpha-from-rebalancing-flows/ [teaser]
  - SPY vs TLT; regression of the rest-of-month SPY−TLT spread on the spread to day T−N; reversal strongest near month-end (numbers in images).
  - Headline: **CAGR 7.3%, Sharpe about 1 "after conservative transaction costs"**, under 30% average capital use. Period and rules behind the paywall. UNVERIFIED in detail.
- A CFA Institute blog (Apr 2025) with an SPY/TLT check is cited in search results; the page returned 404. UNVERIFIED.

**1d. Related academic work (new to the lab's notes).**
- Graziani, "Time Series Reversal: An End-of-the-Month Perspective" (job-market paper, 2 Nov 2024), https://csef.it/wp-content/uploads/JMP_GG_02Nov2024.pdf. PDF did not decode. [excerpt] The S&P 500 end-of-month return is negatively correlated with the next month's return, attributed to pension payment liquidity trading. UNVERIFIED.
- Andonov, Jansen, Rauh (2026), "When Cash Flows Turn Negative: Liquidity-Driven Selling by Pension Funds", NBER w35896. Page returned 403. [excerpt] Pension benefit payments increasingly exceed contributions. UNVERIFIED. If right, the month-end selling motive is growing, not shrinking.
- Sell-side flow estimates around month-ends (Goldman about $14bn equities out and $14bn bonds in for one month; $33bn in Sept 2026; JPMorgan up to $150bn in a December scenario), all via secondary sites [excerpt]. These show the trade is openly forecast each month by dealers.

**1e. Crowding and funds.** No ETF or fund launched to trade month-end stock-bond rebalancing was found in two searches. Evidence of crowding is only qualitative: dealer desks publish the expected flow every month (1d), pensions' own alpha desks trade it (1a), and HMM have a section on "front-running rebalancers" (content unread).

### Size after costs (reported)
- Concretum: CAGR 7.3%, Sharpe about 1 after costs, SPY/TLT, period not stated [teaser, PRACTITIONER].
- HMM: Sharpe above 1 for the long-short futures strategy, 1997-2023 (earlier note); no post-2023 figure.
- Beyond Passive: 2.2-2.8% a year as an overlay, **before** slippage.

### Verdict: CONTESTED (was "ALIVE in sample, untested after publication")
One line: the only post-2023 tests are practitioner work pulling opposite ways (L&G finds no equity-only relation in 2020-2025; Beyond Passive and Concretum find the stock-bond reversal through 2025), and no independent academic test after March 2023 exists.

**State variables named:** quarter-end months stronger (HMM); larger month-to-date stock-vs-bond gap (HMM, Beyond Passive's B>S split); illiquid periods (HMM recap); T+1 settlement since May 2024 may shift timing (L&G; cf. Nathan-Suominen-Tasa in the 11-21 note); pensions' net cash outflows (Andonov et al., excerpt); asymmetry: the bonds-led (buy stocks) side worked, the stocks-led start-of-month side did not (Beyond Passive).

---

## 2. Month-end Treasury index extension (long Treasuries into the month-end close)

### What is new

**2a. Fleming, Palash-Mizner, Shachar, "End-of-Month Activity Across the Treasury Market", Liberty Street Economics, 9 Oct 2025.** NY Fed blog, not peer-reviewed. https://libertystreeteconomics.newyorkfed.org/2025/10/end-of-month-activity-across-the-treasury-market ; IDEAS https://ideas.repec.org/p/fip/fednls/101927.html ; doi 10.59576/lse.20251009 [full page]
- FINRA TRACE aggregates, **13 Feb 2023 to 13 Jun 2025**. Volume on the last trading day vs the same weekday: all Treasuries +58%; dealer-to-customer +73%; notes and bonds +63%; **off-the-run +108%**, on-the-run +52%; TIPS +167%; FRNs +220%.
- Attributed to passive funds rebalancing at the turn of the month. **Volume only: no prices, yields or returns.**
- Read with the Sept 2026 post (11-21 note): the flow is larger and more concentrated at the 4 p.m. close than earlier measured, through mid-2025.

**2b. Valuelytica, "The Hidden Calendar Pattern in Bonds" (15 Mar 2026).** PRACTITIONER Substack. https://valuelytica.substack.com/p/the-hidden-calendar-pattern-in-bonds [full page]
- TLT. Original study 2003-2022; return-shape update **2016-2025**: mid-month returns turned negative and the positive returns are "concentrated in the final trading days".
- Long-only (buy about the 15th trading day, hold to month-end): CAGR 6.04%, volatility 5.04%, **Sharpe 1.20, before costs**, labelled "index results". Long-short (short TLT to the 15th, long after): CAGR 13.05%, Sharpe 0.87 gross; **10.74%, Sharpe 0.72 after the author's costs** (commissions, spread, borrow; breakdown not given).
- Limits: backtest period for the strategies not stated exactly; no t-statistics; per-year figures only in images.

**2c. Valuelytica, "EOM Effect in Zero Coupon Bonds" (1 Aug 2026).** PRACTITIONER. https://valuelytica.substack.com/p/eom-effect-in-zero-coupon-bonds [full page]
- ZROZ (25+ yr zeros), 2010-2025. EOM long-only: CAGR 9.46%, Sharpe 0.81 vs buy-and-hold 2.72%, 0.12. Positive in 13 of 16 years; **losing years 2015, 2017, 2022**. No costs, no t-statistics, entry/exit days not stated.
- Mechanism asserted: indexes add new issues only at month-end; predicts the effect would fade if providers moved to continuous inclusion.

**2d. Beyond Passive (5 Apr 2026)**, same source as 1c. EOM long TLT, unconditional, 5-day hold: +0.33 pp per trade above TLT's normal 5-day return, permutation percentile 99.9, Aug 2002 to Jun 2025. Holding-period Sharpe peaks near **1.0 at 2-3 days**, above 0.8 through 7 days. TLT's third trading day of the month: t = −2.9. No costs. It reports (secondhand) that a practitioner, Longmore, stopped trading the bond seasonality during a **2023-2024 flat stretch**; no numbers given.

**2e. Searched, not found:** no peer-reviewed or Fed study of month-end Treasury **returns** after Hartley-Schwarz (sample to 2018). No fund launched for it.

### Size after costs (reported)
- Valuelytica long-short TLT: CAGR 10.74%, Sharpe 0.72 after costs (PRACTITIONER, unspecified period, costs not itemised).
- Long-only TLT month-end: Sharpe 1.20 (Valuelytica) and about 1.0 at 2-3 days (Beyond Passive), both **before** costs.
- Hartley-Schwarz: Sharpe about 1 after costs, 1990-2018 (earlier note).

### Verdict: ALIVE (low confidence; practitioner evidence only after 2018)
One line: the flow behind it grew through mid-2025 (NY Fed), and three independent practitioner tests on ETF prices through 2025 (plus OHLCV's futures test to 2026 in the 12-04 note) find the last days of the month still carry most of the long-bond return; against this, CXO's earlier TLT doubt, a reported 2023-2024 flat stretch, a losing 2022, and no academic return test after 2018.

**State variables named:** index rule of adding new issues only at month-end (Valuelytica); passive-fund share and the 4 p.m. strike (NY Fed 2024-2026); off-the-run and TIPS concentration (NY Fed 2025); overlap with late-month 2/5/7/20-year auction settlement (12-04 note); rate regime (2022 losses).

---

## 3. Short-dated (0DTE, 1-day, 1-week) SPY/SPX put selling and the short-dated variance premium

### What is new

**3a. Vilkov (repo `vilkovgr`), "0DTE Trading Rules: Tail Risk, Implementation, and Tactical Timing", updated draft with sample 09/2016 to 01/2026.** Working paper text on GitHub, not peer-reviewed. https://github.com/vilkovgr/0dte-strategies/blob/main/docs/paper/paper-annotated.md [full page; the author name is not in the text, the repository owner is vilkovgr, the earlier SSRN 4641356 author]. This replaces the summaries-only reading of the 2023/24 version.
- Data: Cboe 30-minute SPXW NBBO bars; ThetaData 1-minute index bars. Main entry 10:00 ET held to 16:00; appendix entries at **16:00 the prior day** (a 1DTE-like overnight hold), 13:00 and 15:00.
- **Costs now included:** half the quoted spread per leg at entry plus 0.5 bp slippage and fees. A footnote corrects an earlier version that applied costs with the wrong sign on short positions.
- 0DTE variance premium: positive and significant, but the **median realized premium from 10:00 to expiry is about 0.0011% of the index**; "difficult to monetize after realistic trading frictions".
- Tails: implementable 1% expected shortfall about **0.58% to 1.58% of the index per day**, large against average daily P&L.
- Conditional out-of-sample (expanding window), Sharpe gross → net: put ratio spread 1.18 → 0.93; straddle/strangle sleeve 0.56 → **0.39**; iron butterfly/condor 0.77 → −0.20; top-3 basket 1.12 → 0.82; all strategies 0.81 → 0.25. These are signal-timed sleeves, not a fixed daily short ATM put.
- Short slightly OTM puts and calls are profitable in "up to 75%" of days; ATM-long spreads have negative medians.
- **Per-strategy numbers for a plain short ATM put, and the 2022-2023 and 2024-02/2026 subperiod tables, are not in the text** (tables referenced only). The text calls the post-2022 sign changes "economically notable but statistically weak" and warns favourable full-sample results may partly reflect index drift.
- Conditions: realized skewness of the day is the dominant driver; bear-put and put-ratio spreads earn more in the high-VIX tercile (weak statistics).

**3b. Terstegge, "Intermediary Option Pricing"** (working paper; versions hosted at hhs.se with a Copenhagen Business School affiliation, a later one with University of Michigan; presented at an FMA 2025 derivatives conference per the URL). https://hhs.se/contentassets/1be76d4059124f04ab53adac01acb70b/intermediary_option_pricing.pdf ; https://fmai.memberclicks.net/assets/docs/Derivatives2025/Terstegge.pdf. **[excerpt] only, UNVERIFIED** (PDFs not decoded).
- S&P 500 **put** risk premia are significantly negative **overnight** and not different from the risk-free rate intraday; calls insignificant in both. Average delta-hedged S&P 500 option return about −0.5% a day. Mechanism: dealers' unhedgeable gap risk while equity markets are closed.
- Disagrees with Muravyev-Ni's positive intraday component; agrees that the seller's premium is earned overnight. Sample period unknown; whether it covers post-2022 daily expiries unknown.

**3c. Muravyev-Ni sample now confirmed:** S&P 500 options, **Jan 2004 to Apr 2013**, intraday bid/ask, midpoint returns, **no costs** (CXO, 31 Aug 2016, https://www.cxoadvisory.com/equity-options/intraday-versus-overnight-option-returns/ [full page]). So the day-night split predates daily expiries by nine years; no opened test reruns it after 2022.

**3d. Live record, n = 1: Early Retirement Now, "Options Trading Series Part 14: Year 2025 Review" (30 Jan 2026).** PRACTITIONER, real money, net of costs. https://earlyretirementnow.com/2026/01/30/options-trading-series-part-14-year-2025-review/ [first 100k of 133k characters read]
- 0DTE + 1DTE book: about $121k premium sold, about $90k kept (74.2%). **1DTE overnight puts: over $55k profit, 94% of premium kept**; 0DTE puts 62.2%; 0DTE calls 53.1%. Total options income about $103.7k (2024: about $95.9k).
- Strikes far from ATM: overnight puts about **7.2% OTM**, 0DTE puts about 3.9% OTM. So this says nothing directly about ATM puts.
- Worst stretch: early April 2025 (tariff crash); the 0DTE book was hit on 9 April when the index rose 10.4% intraday; a stop-loss false alarm cost money; no calendar month lost.

**3e. Other leads, not opened (UNVERIFIED):** Dim, Eraker, Vilkov (WFA version; excerpt says 0DTEs pay an "exceptionally high" variance premium **before** costs); Khalil (CBS, about 2024; excerpt: higher 0DTE volume share goes with a lower variance premium); a Whelan (CUHK) AEA 2025 paper on settlement and overnight trading (excerpt: SPX puts paid buyers about $1 billion a year too little relative to overnight returns).

**3f. Searched, not found:** any 2024-2026 study that reports the net return of **at-the-money** 1-day or 1-week SPY/SPX puts; any WPUT return series for 2024-2026 in an opened source; any academic study on SPY (rather than SPX) short-dated option premia.

### Size after costs (reported)
- Vilkov (2026 draft): signal-timed straddle/strangle sleeve net Sharpe 0.39; all-strategy basket 0.25; iron fly/condor −0.20 (2016-01/2026, conditional OOS). **No fixed short ATM put figure in the text.**
- ERN 2025: about $55k net on 1DTE overnight puts at about 7.2% OTM; one account, no capital base stated in the part read.
- Earlier notes: Chong (Sharpe "economically insignificant" after costs); Wysocki-Ślepaczuk weekly ATM put 3.99% a year with a 45.6% drawdown, 2018-2023.

### Verdict: CONTESTED (unchanged for the intraday 0DTE part; the overnight part stays supported)
One line: the newest costed test (Vilkov, to Jan 2026) finds the same-day premium tiny and regime-sensitive with net Sharpes near zero to 0.4 for straddle-type sleeves, while new excerpted work (Terstegge) and one live 2025 record put the put seller's premium overnight; no source after 2023 shows ATM short-dated puts earning a premium after costs.

**State variables named:** overnight vs intraday hold (Terstegge, Muravyev-Ni, ERN); realized skewness of the day (Vilkov); VIX tercile (Vilkov, weak); 0DTE volume share, lower premium as it rises (Khalil, excerpt); post-2022 regime shifts (Vilkov, weak); gap events such as 5 Aug 2024 and 9 Apr 2025 (ERN).

---

## Conflicting findings

1. **Month-end rebalancing after 2020:** L&G (equity-only, Goldman flow estimates, ±3 days, 2020-2025): nothing. Beyond Passive (VTI/TLT spread signal, last 5 days, 2002-2025) and Concretum (SPY/TLT, period unstated): effect present. The tests measure different things.
2. **Which side of the rebalancing trade works:** Beyond Passive finds the bonds-led "buy stocks into month-end" side significant and the stocks-led "buy stocks after month-end" side not; HMM report both the week-4 push and the start-of-month reversal.
3. **TLT month-end:** Valuelytica, Beyond Passive (and OHLCV, 12-04 note) positive through 2025 vs CXO (earlier note) "does not corroborate" for TLT since 2002; ZROZ lost in 2015, 2017 and 2022; a practitioner reportedly quit in 2023-2024.
4. **Where the option seller's premium sits in the day:** intraday positive for buyers (Muravyev-Ni, 2004-2013) vs intraday insignificant (Terstegge, excerpt); both put the seller's premium overnight. Inside the 0DTE day: tiny (Vilkov 2026) vs "exceptionally high" before costs (Dim et al., excerpt) vs high and mostly upside (Almeida et al., earlier note).

## Could not verify

- Every PDF this session: HMM later drafts (AFA, EDHEC paper and slides), Graziani 2024, Dim-Eraker-Vilkov WFA, Khalil, Whelan AEA 2025, Terstegge (two copies), AFA 181272. Raw files were saved by the fetch tool under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/aeef8241-0c2c-4ac9-8d63-1462ee6e6d9a/tool-results/` (webfetch-1797703732930, -703744408, -703749162, -703828496, -703829572, -703846424, -703848047).
- Whether HMM's newer drafts extend the sample past March 2023 and what their "front-running rebalancers" section finds.
- Bloomberg's 9.9% a year figure; the CFA Institute SPY/TLT test (404); Concretum's period and rules (paywall); Andonov-Jansen-Rauh (403).
- Vilkov's per-strategy tables (short ATM put, subperiods 2022-2023 and 2024-2026).
- The last 32k characters of the ERN 2025 review.

## Sources opened

- https://ideas.repec.org/p/nbr/nberwo/33554.html
- https://www.fuqua.duke.edu/duke-fuqua-insights/what-do-pensions-lose-from-rebalancing
- https://www.inquire-europe.org/news/in-case-you-missed-it-the-unintended-consequences-of-rebalancing/
- https://am.landg.us.com/insights/insights-blog/a-rebuttal-of-rebalancing-downsides
- https://beyondpassive.substack.com/p/two-calendar-effects-at-the-month
- https://concretumgroup.com/how-to-generate-alpha-from-rebalancing-flows/ (teaser)
- https://libertystreeteconomics.newyorkfed.org/2025/10/end-of-month-activity-across-the-treasury-market ; https://ideas.repec.org/p/fip/fednls/101927.html
- https://valuelytica.substack.com/p/the-hidden-calendar-pattern-in-bonds
- https://valuelytica.substack.com/p/eom-effect-in-zero-coupon-bonds
- https://github.com/vilkovgr/0dte-strategies/blob/main/docs/paper/paper-annotated.md
- https://www.cxoadvisory.com/equity-options/intraday-versus-overnight-option-returns/
- https://earlyretirementnow.com/2026/01/30/options-trading-series-part-14-year-2025-review/
- Failed or binary: NBER w33554 and w35896 (403), blogs.cfainstitute.org/?p=26375 (404), the PDFs listed above.
