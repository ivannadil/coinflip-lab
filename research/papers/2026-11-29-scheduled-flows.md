# Other scheduled, predictable flows in the lab's funds: Treasury auctions, index rebalances and the Russell reconstitution, quarter-end window dressing, tax-loss selling and January, mid-month and payday flows, dividends, earnings seasons

_Compiled 2026-11-29 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; many numbers come from abstracts, landing pages or search-engine excerpts of PDFs, not full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

**What I could read.** No PDF decoded in this session, so I read no full texts. Entries rest on HTML abstract and landing pages, index-provider pages and practitioner pages, or on search-engine excerpts, as marked. Numbers marked **(excerpt)** were seen only in a search-engine excerpt. Practitioner material is labelled **PRACTITIONER**.

**Already covered elsewhere:** month-end pension rebalancing in stocks and Treasuries (Harvey-Mazzoleni-Melone), end-of-month Treasury richening (Hartley-Schwarz), turn of the month, OPEX week, pre-holiday and Halloween, all in 2026-11-21-calendar-overnight-and-flow-effects.md. Treasury refunding and FOMC-related Treasury drifts are in the companion note 2026-11-29-macro-release-drift.md.

---

## 1. Timing reference

| Flow | Date rule or schedule found | Source status |
|---|---|---|
| Russell US reconstitution, June 2026 | Rank day Thu 30 Apr; preliminary lists from Fri 22 May; lock-down Mon 8 Jun; **effective after the close Fri 26 Jun** (markets open reconstituted Mon 29 Jun) | LSEG press release, opened |
| Russell US reconstitution, **December 2026 (new; semi-annual from 2026)** | Rank day Fri 30 Oct (last business day of October); preliminary lists Fri 13 Nov; query period 16–27 Nov; lock-down Mon 30 Nov; **effective after the close Fri 11 Dec** (second Friday of December). It is the first December reconstitution "in more than three decades". Style indexes are not fully reconstituted in December | LSEG press release (1 Sept 2026), opened |
| Earlier Russell June dates | Not verified here; take them from FTSE Russell's yearly schedules | — |
| S&P and Russell quarterly rebalances | Most S&P and Russell rebalancing days, other than the Russell annual reconstitution, fall on triple-witching days (the third Friday of Mar/Jun/Sep/Dec) **(excerpt, Dimensional, PRACTITIONER)** | Excerpt |
| Select Sector SPDR capping rule | Consultation 5 Aug 2024; results 3 Sept 2024; new rules effective 23 Sept 2024 | S&P DJI documents via search, not opened |
| SPY ex-dividend | Usually the third Friday of March, June, September and December, the same day as quarterly options expiration and the S&P rebalance. When that Friday is a holiday it moves to the Thursday (e.g., 18 Jun 2026). Next: 18 Dec 2026. Paid at the end of the following month (Jan/Apr/Jul/Oct) | Data-vendor pages via search, PRACTITIONER; confirm with State Street's calendar |
| Treasury coupon auctions | Results come at about 1:00 p.m. ET (per the 2026-11-28 half-hour note, PRACTITIONER source). Exact dates come from TreasuryDirect auction data (**download**) | Not verified here |
| Fund maturities | TLT holds 20+ year bonds (20- and 30-year auctions), IEF 7–10 year notes (7- and 10-year), SHY 1–3 year notes (2- and 3-year). This mapping uses the funds' stated index ranges, not checked in this session | — |

---

## 2. Paper records

### A. Treasury auction cycle (TLT, IEF, SHY)

**A1. Lou, D., H. Yan and J. Zhang (2013), "Anticipated and Repeated Shocks in Liquid Markets."** *RFS* 26(8):1891–1912, peer-reviewed, doi 10.1093/rfs/hht034. https://econpapers.repec.org/RePEc:oup:rfinst:v:26:y:2013:i:8:p:1891-1912 ; working paper FMG DP684 (2011).
- **Question:** Do known, repeated auctions move secondary-market Treasury prices?
- **Data/sample:** 2-, 5- and 10-year notes, 1980–2008 (discussion excerpt).
- **Finding:** prices "decrease significantly in the few days before Treasury auctions" and recover shortly after. The effect is significant over the **5–10 days before** and dissipates over the **5–10 days after** **(excerpt)**. For the on-the-run 2-year note, the 5-day return before the auction is **8.89 bp lower (t = 2.93)** than the 5-day return after **(excerpt, 2011 draft)**. The pattern also holds for off-the-run notes, other maturities, repo and equities **(excerpt)**.
- **Strategy and costs:** Sharpe 1.44 in 1998–2008 before bid-ask costs, "close to 1" after **(excerpt)**. The implied hidden issuance cost is 9–18 bp of auction size.
- **Mechanism:** dealers' limited risk-bearing capacity and end-investors' slow capital.
- **Limits:** the sample ends in 2008. The strategy is long-short in notes, not ETFs.
- **Read:** abstract; the numbers come from excerpts of the draft.

**A2. Fleming, M. J., W. Liu and G. Nguyen (2026), "Intraday Price Pressure and Order Flow Around U.S. Treasury Auctions."** NY Fed Staff Report 1188 (March 2026, rev. Oct 2026), not peer-reviewed. https://www.newyorkfed.org/research/staff_reports/sr1188.html
- **Data:** 33 years of intraday Treasury data.
- **Finding:** yields rise **in the hours before an auction and reverse afterward**. The pressure is stronger when dealers' risk-bearing constraints are tighter and weaker when investor demand is stronger or more elastic. Net order flow is the main channel.
- **Over time:** "price pressure has not increased in recent years" despite rapid debt growth, partly because non-dealers absorb more supply.
- **Limits:** no bp figures, window length or maturity split on the abstract page.
- **Read:** abstract page.

**A3. Somogyi, F., J. Wallen and W. Xu (Dec 2025), "What Treasury Auctions Reveal About Investor Demand."** Working paper (Darden; FRBSF-hosted version). https://finance.darden.virginia.edu/wp-content/uploads/2025/12/Somogyi_Wallen_Xu_2025_What_Treasury_Auctions_Reveal_About_Investor_Demand.pdf
- **(excerpt)** Long-term yields fall over US auction windows, and the authors attribute this to demand surprises, since supply is known in advance. From 1992 to 2010, G10 yields **permanently declined by 1.5 bp** across Treasury auctions. **From 2010 to 2025 there was on average no change.** The declines are unique to US auctions.
- **Read:** search excerpt only. **UNVERIFIED** in detail.

**A4. Robeco (Houweling, Penninga, Martinetti), "Quant chart: US Treasuries up for auction," 27 Mar 2025. PRACTITIONER (asset-manager marketing).** https://robeco.com/en-sg/insights/2025/03/quant-chart-us-treasuries-up-for-auction
- Intraday 10-year note futures, January 1983–August 2024 (382 million transactions). On 10-year auction days futures fall **about 6 bp** ahead of the auction, relative to a normal day, and recover in the following hours.
- No t-statistics and no test of recent decay. The piece promotes the firm's own duration product.
- **Read:** full page.

**A5. PRACTITIONER, unverified:** a Substack post ("Anomalies in US Treasury Bond Prices During Auction Weeks") claims a long-only TLT auction-week pattern. Its details are paywalled. https://trademachine.substack.com/p/anomalies-in-us-treasury-bond-prices

**Raw material for a rule.**
- The literature has the move inside the auction day (A2, A4) and across a 5–10-day window either side (A1).
- The multi-day version appears to have faded after 2010 (A3), while the intraday version persists (A2).
- The lab's minute bars, from 2016, can cover IEF/TLT/SHY on auction days once auction dates are downloaded.

### B. Index rebalances and the Russell reconstitution (IWM; also SPY and the sector SPDRs)

**B1. FTSE Russell / LSEG schedule pages (2026), index provider.**
- December schedule (1 Sept 2026): https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/ftse-russell-announces-december-2026-russell-us-indexes-reconstitution-schedule
- June schedule (2 Mar 2026): https://lseg.com/en/media-centre/press-releases/ftse-russell/2026/russell-reconstitution-2026-schedule
- **New and material:** from 2026 the Russell US indexes are reconstituted twice a year, in June and December. The first December reconstitution took effect after the close on **11 Dec 2026**. Before 2026 the reconstitution was annual (June). Any December IWM pattern in the lab's history (tax-loss season, January) now has a reconstitution event inside it from 2026 on.
- **Read:** both press releases.

**B2. Roberts, T. and W. Dai (Dimensional, 15 May 2025), "Even Migrating Stocks Face Index Reconstitution Costs." PRACTITIONER (index-fund manager research).** https://www.dimensional.com/us-en/insights/even-migrating-stocks-face-index-reconstitution-costs
- Russell 2000, 2014–2023, stock level, excess returns against the Russell 2000:
  - Migrating deletions: about **−1.1% in the 20 days before**, then about **+2% in the 20 days after**.
  - Migrating additions: about **+1.2% before** and **−0.95% after**.
  - Volume on the day is about 12× (deletions) and 10× (additions).
  - Large and small stayers show no clear pattern.
- **The page reports no return for the Russell 2000 index itself or for IWM around the reconstitution.**
- **Read:** full page.

**B3. Greenwood, R. and M. Sammon (2025), "The Disappearing Index Effect."** *JF* 80(2):657–698, peer-reviewed. NBER w30748 (Dec 2022): https://www.nber.org/papers/w30748
- The average S&P 500 addition return fell from 3.4% (1980s) and 7.6% (1990s) to **0.8% in 2010–2020**. Deletions fell to **−0.6% in 2010–2020**, even as passive ownership grew.
- **Read:** NBER abstract page.

**B4. S&P DJI Select Sector capping change (2024), index provider plus press.**
- Consultation: https://spglobal.com/spdji/en/documents/indexnews/announcements/20240805-1473751/1473751_sp-select-sector-indices-consult-20240805.pdf
- Results (3 Sept 2024): https://spglobal.com/spdji/en/documents/indexnews/announcements/20240903-1474128/1474128_sp-select-sector-indices-results-20240903.pdf
- Morningstar: https://www.morningstar.com/funds/what-know-about-sps-september-shakeup
- **(excerpt)** The legacy capping rule could make index weights "flip flop". When Nvidia passed Apple in June 2024, the quarterly rebalance had XLK buy an estimated **$11 billion** of Nvidia (Bloomberg-syndicated report). New rules took effect 23 Sept 2024.
- **Relevance:** sector-fund rebalances are scheduled flows *inside* the funds. They move constituents against one another, and nothing found shows a predictable move in the fund price itself.
- **Read:** search excerpts only (the PDFs did not decode).

### C. Quarter-end window dressing

**C1. Carhart, M., R. Kaniel, D. Musto and A. Reed (2002), "Leaning for the Tape: Evidence of Gaming Behavior in Equity Mutual Funds."** *JF* 57(2):661–693, peer-reviewed, doi 10.1111/1540-6261.00438. https://ideas.repec.org/a/bla/jfinan/v57y2002i2p661-693.html
- **Finding:** fund managers inflate quarter-end prices by buying stocks they already hold in the **last minutes of the quarter**. The inflation is about 0.5% a year for large-cap funds and over 2% for small-cap funds. Last-minute trading surges coincide with rising prices, and inflation is largest where the flow-performance incentives are strongest.
- **Limits:** the abstract does not give the next-day reversal size or the sample.
- **Read:** abstract.

**C2. Duong, T. X. and F. Meschke, "The Rise and Fall of Portfolio Pumping Among U.S. Mutual Funds."** Conference paper, and a chapter of Duong's 2008 Minnesota dissertation. A later citation says *Journal of Corporate Finance* 2015, which I did **not** verify.
- **(excerpt)** Pumping rose sharply in 1997–2001 and dropped after 2001, most likely because academic and media attention led to investor activism and SEC enforcement.
- Pingle Wang (AEA 2018 paper) reports that pumping moved to the fund-family level after 2002 **(excerpt)**.
- **Read:** search excerpts only.

### D. Tax-loss selling and January in small caps (IWM)

**D1. Zhang, C. Y. and B. Jacobsen (2013), "Are Monthly Seasonals Real? A Three Century Perspective."** *Review of Finance* 17(5):1743–1785, peer-reviewed. https://ideas.repec.org/a/oup/revfin/v17y2013i5p1743-1785.html
- In more than 300 years of UK returns, monthly seasonals are sample-specific. The January effect only emerges around 1830, and "most months have had their 50 years of fame". The early UK index held very few stocks. This is a UK, not US-small-cap, study.
- **Read:** abstract via search.

**D2. PRACTITIONER and teaching sources on the US January effect after 2000** (search excerpts only):
- NC State Poole College (17 Dec 2024): small or non-existent in 2000–2023, which it attributes to publication.
- Seeking Alpha: November and December, not January, were the best months for both small and large caps in 1979–2024.
- Nasdaq: the effect "disappears from the small-cap Russell 2000 entirely" (no data shown).
- I found **no peer-reviewed US small-cap or Russell 2000 study after 2010**. Treat these as weak evidence.

### E. Mid-month and payday flows

**E1. Choi, D., D. Lou, C. Y. Hong and A. Mukherjee, "Price Pressure and the Turn-of-the-month Effect: Evidence from Retirement Accounts"** (earlier title "Turn-of-the-month Effect and Retirement Account Flows: Evidence from 401K data"). ASSA 2022 working paper. https://researchportal.hkust.edu.hk/en/publications/price-pressure-and-the-turn-of-the-month-effect-evidence-from-ret-2/
- **(excerpt)** Stocks held by retirement funds that receive large end-of-month inflows do **not** show a stronger turn-of-month effect. Stocks heavily held by retirement-account funds have **significantly higher returns in the middle of the month**. Another excerpt puts the stock-level magnitude at about 15–20 bp, mainly equal-weighted.
- **Read:** portal listing (no abstract there); content from excerpts, **UNVERIFIED**.

**E2. Carnes, B., N. Krupa and J. Green, on months with extra paychecks.** *Journal of Accounting, Auditing & Finance*, peer-reviewed; the article date was not shown. Summary in USC Marshall news, 29 May 2025: https://www.marshall.usc.edu/posts/when-extra-paychecks-hit-the-market
- **Data:** about 260,000 retail mutual fund-months, 1999–2019. The number of weekly or biweekly paydays in a month proxies for household discretionary wealth.
- **Finding:** in extra-paycheck months (three biweekly or five weekly paydays), abnormal inflows are **55–68 bp higher (annualized)** and fund market-adjusted returns are **57–62 bp lower**. Robinhood purchases of individual stocks rise.
- **Limits:** it measures fund flows and fund returns, not index returns.
- **Read:** university news summary, not the article.

**E3. PRACTITIONER / UNVERIFIED:** the "payday-effect" website claims a semi-monthly (15th and month-end) pattern that appears after a 7–8 trading-day settlement lag, at about +0.115% a day in 2000–2019. https://payday-effect.pages.dev/payday-effect/ . I found no author or paper behind it.

### F. Dividends: the dividend-month premium, market-wide payment-day pressure, ETF ex-dates

**F1. Hartzmark, S. and D. Solomon (2013), "The dividend month premium."** *JFE* 109(3):640–660, peer-reviewed, doi 10.1016/j.jfineco.2013.02.015. https://econpapers.repec.org/RePEc:eee:jfinec:v:109:y:2013:i:3:p:640-660
- **Finding:** stocks earn abnormal returns in months when they are predicted to pay a dividend, predicted from a payment 3, 6, 9 or 12 months earlier. The authors say the anomaly is about as large as the value premium but less volatile, and attribute it to price pressure from dividend-seeking investors.
- **Numbers (CXO Advisory summary of the Sept 2011 draft, PRACTITIONER, 1927–2009):** 1.38% a month for expected payers against 1.01% for others. Gross four-factor alpha is **0.41% (equal-weighted) and 0.24% (value-weighted)** a month. The premium is larger in less liquid, higher-dividend stocks and in recessions. https://www.cxoadvisory.com/fundamental-valuation/dividend-month-premium
- **Costs:** none. CXO warns that turnover and frictions could erase it.
- **Read:** abstract via search, and the CXO page in full.

**F2. Kreidl, F. and H. Scholz (2021), "Exploiting the dividend month premium: evidence from Germany."** *Journal of Asset Management* 22(4):253–266, peer-reviewed. https://ideas.repec.org/a/pal/assmgt/v22y2021i4d10.1057_s41260-021-00215-3.html
- Most of the premium accrues **between the dividend announcement and the ex-date**. It is larger after positive dividend surprises and survives tracking error and transaction costs in portfolio tilts. No numbers on the page.
- **Read:** abstract.

**F3. Hartzmark, S. and D. Solomon (2025), "Market-Wide Predictable Price Pressure."** *American Economic Review* 115(9):3171–3213, peer-reviewed, doi 10.1257/aer.20231725. Earlier NBER w30688 "Predictable Price Pressure" (Nov 2022). https://econpapers.repec.org/RePEc:aea:aecrev:v:115:y:2025:i:9:p:3171-3213
- **Finding:** dividend **payments**, announced weeks ahead, create buying pressure from reinvestment that predicts higher **value-weighted market** returns. Top-quintile payment days earn about **4 times** the bottom quintile. The effect holds internationally and is stronger when reinvestment is high and market liquidity is low. The market price multiplier is about 1.9.
- **Numbers (Chicago Booth Review summary, 30 Aug 2021, of the June 2021 draft; sample 1926–2020 plus 58 markets):** low-dividend days average **2 bp**, high-dividend days **8 bp**, and the highest-dividend weeks over **17 bp a day**, against about 4 bp on a typical day. https://www.chicagobooth.edu/review/dividend-payouts-lead-stock-price-bumps
- **Relevance:** this is the one published, index-level, calendar-predictable flow effect found in this pass that applies directly to SPY.
- **Data need:** aggregate dividend **payment-date** totals for US stocks (CRSP or constituent dividend histories with pay dates; **download**).
- **Read:** EconPapers abstract and the Booth summary.

**F4. Ruan, J. and T. Ma (2012), "Ex-Dividend Day Price Behavior of Exchange-Traded Funds."** *Journal of Financial Research* 35(1):29–53, peer-reviewed. https://ideas.repec.org/a/bla/jfnres/v35y2012i1p29-53.html
- No abstract available, so the findings are **UNVERIFIED**. It is the only ETF ex-day study found.

**Does the dividend-month premium carry over to quarterly-paying funds?** I found **no study** of the dividend-month premium in ETFs or mutual funds. Two things are verified: the stock-level premium accrues between announcement and ex-date (F2), and the market-level reinvestment effect is tied to payment dates (F3). Whether SPY or the sector SPDRs show demand before their own ex-dates is untested. That they would is my inference, not a finding.

### G. Earnings seasons at the index level (SPY, QQQ, XLK)

**G1. Lombardi, B. J. (2017), "Financial Reporting and the Market Risk Premium."** PhD dissertation, Chicago Booth (advisor D. Skinner), not peer-reviewed. https://knowledge.uchicago.edu/record/163
- **1926–2015:** the four periods when most firms report hold about 50% of trading days but about **70% of realized value-weighted excess returns**. Earnings seasons average 5.3% (Sharpe 0.61) against 2.4% (Sharpe 0.25) in the rest of the year. The market risk premium is "up to 17 basis points higher" on days when large firms are scheduled to report. The record's wording says "forecast", which is ambiguous.
- **Read:** dissertation record and abstract.

**G2. Savor, P. and M. Wilson (2016), "Earnings Announcements and Systematic Risk."** *JF* 71(1):83–138, peer-reviewed.
- **(excerpt)** Firms with scheduled earnings announcements earn about 9.9% a year in abnormal returns. Announcers' returns forecast aggregate earnings, and announcement risk is priced.
- **Read:** excerpts only.

**G3. Frazzini, A. and O. Lamont (2007), "The Earnings Announcement Premium and Trading Volume."** NBER w13090, working paper. https://nber.org/papers/w13090
- The premium is large and tied to announcement-period volume, and the highest-premium stocks see the most imputed small-investor buying. That makes it an attention-driven demand story.
- **Read:** abstract.

**G4. Barber, B., E. De George, R. Lehavy and B. Trueman (2013), "The earnings announcement premium around the globe."** *JFE* 108(1):118–138, peer-reviewed, doi 10.1016/j.jfineco.2012.10.006.
- **(excerpt)** Across 46 countries, announcement-month returns exceed non-announcement-month returns by over 11% a year. Nine of 20 countries are individually significant. The premium is linked to rises in idiosyncratic volatility, and a country's premium has **no** significant relation to its average market return.
- **Read:** excerpts.

**G5. QQQ/XLK before mega-cap results: no systematic study found.**
- Concentration makes a few reports matter: Microsoft is over 11% of XLK in one snapshot (search summary).
- Schwab's "Less magnificent: why mega-caps limp post-results" was blocked when fetched. A search excerpt says the last six rounds of Magnificent Seven reports mostly sparked sell-offs (**UNVERIFIED, PRACTITIONER**).

---

## 3. Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication | Fund launched |
|---|---|---|---|---|
| Multi-day auction cycle | 1980–2008 (A1) | No change in yields across auction windows in 2010–2025 (A3, excerpt) | Intraday pressure still present, not growing (A2, to about 2025) | None found |
| Auction-day intraday dip | 33 years to about 2025 (A2); 1983–2024 (A4) | — | Working paper and practitioner | Robeco says it uses this in a duration strategy (PRACTITIONER; no live record seen) |
| S&P index-inclusion effect | 1980s–2020 | 0.8% (adds), −0.6% (deletes) in 2010–20 | Published 2025 | — |
| Russell reconstitution, stock level | 2014–2023 (B2) | — | Now twice a year from 2026 | — |
| Window dressing | Pre-2001 (C1) | Sharp drop after 2001 (C2) | — | — |
| January effect | Classic studies before 2000 | Small or non-existent 2000–2023 (PRACTITIONER) | — | — |
| Dividend-month premium | 1927–2011 (F1) | Germany (2021) supports it | No US post-publication test found | None found |
| Market-wide payment-day pressure | 1926–2020 (F3) | — | Published 2025; untested since | None found |
| Earnings-season market premium | 1926–2015 (G1) | — | Unpublished dissertation | — |

## 4. Conflicting findings

- **Auctions:** Lou-Yan-Zhang (to 2008) find a multi-day pre-auction price dip. Somogyi-Wallen-Xu find yields no longer move across US auction windows after 2010. The NY Fed (2026) finds the intraday pressure persists but has not grown. The differences fit a move from a days-long to an hours-long window, but no source tests that directly.
- **Turn of month versus mid-month:** retirement flows do not strengthen the turn-of-month effect but go with higher mid-month returns (E1). The payday-effect website claims a settlement-lagged semi-monthly pattern (E3, unverified).
- **Earnings premium:** in Barber et al. a country's earnings premium does not relate to its market return, which works against Lombardi's market-level earnings-season premium.

## 5. Verdicts (one line each)

- **Treasury auction cycle over days (Lou-Yan-Zhang): WEAKENED.** Yields show no average change across US auction windows after 2010 (excerpt), and intraday pressure has not grown.
- **Auction-day intraday pressure (hours before the 1 p.m. result): ALIVE.** The NY Fed's 33-year intraday study (rev. Oct 2026) and Robeco's data to 2024 both show it.
- **Russell reconstitution and S&P index effects at stock level: WEAKENED.** Index effects shrank to about 1% or less in 2010–20. At the IWM level I found no study.
- **Quarter-end window dressing (leaning for the tape): WEAKENED.** It dropped sharply after 2001 under scrutiny and moved to the fund-family level.
- **Tax-loss selling and the January effect in small caps: WEAKENED.** This is low confidence: only practitioner and teaching sources cover 2000–2023.
- **Mid-month and payday flows: CONTESTED.** The evidence is one unpublished paper, a fund-flow study and an unverified website.
- **Dividend-month premium in stocks: ALIVE in-sample.** It is peer-reviewed with a German replication. Whether it carries over to ETFs is untested.
- **Market-wide dividend-payment price pressure: ALIVE.** It is published in the AER (2025) with data to 2020, but not yet tested after publication.
- **Earnings-season market premium: CONTESTED.** The only evidence is a dissertation, and cross-country evidence does not tie earnings premia to market returns.
- **QQQ/XLK before mega-cap results: CONTESTED.** There is no systematic study, only practitioner anecdotes.

## 6. State variables named by the literature

- **Auction pressure:**
  - Stronger when dealers' risk-bearing constraints are tight.
  - Weaker when investor demand is strong or elastic, and when non-dealers take more of the supply (NY Fed).
  - Demand surprises drive the window move (Somogyi-Wallen-Xu).
- **Index events:**
  - Migrating versus non-migrating stocks; migrations dampen the pressure (Dimensional).
  - The share of index changes that are migrations (Greenwood-Sammon, excerpt).
- **Window dressing:** fund flow-performance incentives, small-cap funds, regulatory scrutiny.
- **Dividends:**
  - Market-level pressure is stronger when reinvestment is high and market liquidity is low (F3).
  - The stock-level premium is larger in less liquid and higher-yield stocks and in recessions (F1), and after positive dividend surprises (F2).
- **Paychecks:** the number of paydays in a month, and the retail share of flows (E2).
- **Earnings season:** the share of market cap scheduled to report (G1), the rise in idiosyncratic volatility (G4), and attention or expected volume (G3).

## 7. Data each idea would need

- **From existing lab data:**
  - Rule-based dates: third Fridays; Russell effective dates (encode from FTSE Russell schedules; 26 Jun and 11 Dec 2026 verified); quarter-ends; the 15th and last business day; biweekly-Friday counts per month.
  - Last-minute quarter-end moves and next-morning reversals in IWM, from minute bars since 2016.
- **Would need a download:**
  - Treasury auction dates, terms and results (TreasuryDirect).
  - Refunding announcement dates (Treasury).
  - Aggregate dividend payment-date totals (CRSP or constituent histories).
  - SPY and sector-fund ex-dates and pay dates (State Street, if the lab's bars carry no dividends).
  - Earnings dates for the largest S&P 500 and Nasdaq-100 members (SEC 8-K timestamps or a vendor).
  - Point-in-time index membership for the reconstitution and rebalance studies (the 2026-11-28 universe note found none free for the Russell 1000).
  - Pre-2026 Russell schedules.
- **Price-only check:** if the lab uses price-only bars, SPY's quarter-month third Fridays carry the ex-dividend drop. That affects any test of OPEX, S&P rebalance or quad-witching days in March, June, September and December.
