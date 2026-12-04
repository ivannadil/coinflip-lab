# Treasury auction supply cycle: prices fall before scheduled coupon auctions and recover after (IEF, TLT)

_Compiled 2026-12-04 by the literature scout. Sources were opened by the agent unless marked UNVERIFIED or (excerpt). These are leads, not recommendations. Re-open a source before relying on it, and add newer evidence below with a date. I did not open `research/memory/`, `research/reports/` or any backtest or price file._

**What I could read.** One full text: Lou-Yan-Zhang (2013) on the Oxford Academic HTML page, read in two passes. No PDF decoded in this session (NY Fed SR 1188, FMG DP684, the Beetsma and Ferrara ECB papers, Somogyi-Wallen-Xu all came back as binary), so those rest on abstract pages or excerpts. **(excerpt)** = search-engine excerpt only. **PRACTITIONER** = blog, vendor or asset-manager material.

**Graveyard check.** The auction family is new to the lab. Related month-end bond tests: **H007** (TLT, last three sessions of the month) is in SHADOW; **H024** (TLT for 15 sessions after an FOMC day when TLT rose) and **H027** (TLT the session before FOMC) are REJECTED. The 2026-11-29 scheduled-flows note (section A) already logged Lou-Yan-Zhang from excerpts, the NY Fed SR 1188 abstract, Somogyi-Wallen-Xu (excerpt) and Robeco; this note replaces those excerpt numbers with full-text numbers and adds the euro-area, dealer-inventory, post-2010 and data-source material.

---

## 1. Auction calendar (what drives which fund)

Source: TreasuryDirect, "When Auctions Happen" (opened), https://www.treasurydirect.gov/auctions/when-auctions-happen

| Security | Frequency | Announced | Auctioned | Issued | Lab fund |
|---|---|---|---|---|---|
| 2-, 5-, 7-year notes | Monthly | Second half of the month | A few business days later (in practice the last full week) | **Last calendar day of the month** | 7-yr: IEF (7–10 yr) |
| 3-year note | Monthly | First half of the month | A few business days later | 15th | neither |
| 10-year note | New issue Feb/May/Aug/Nov; reopenings the other 8 months | First half of the month | **Second week of the month** | 15th | IEF |
| 20-year bond | New issue Feb/May/Aug/Nov; reopenings otherwise | First half of the month | **Next-to-last Wednesday of the month** | Last calendar day of the month | TLT (20+ yr) |
| 30-year bond | New issue Feb/May/Aug/Nov; reopenings otherwise | First half of the month | **Second week of the month** | 15th | TLT |

- Feb/May/Aug/Nov are the quarterly refunding months (new 10- and 30-year issues, larger sizes). The page itself does not use the word "refunding".
- Issue dates on a weekend or holiday move to the next business day. Treasury says it can change patterns for financing needs and debt-limit actions.
- The page gives no auction close time. Coupon results come at about 1:00 p.m. ET (per the 2026-11-28 half-hour note, PRACTITIONER, not re-checked here). So a close-to-close day on auction day contains the result, and an open-to-close day contains it too.
- Fund mapping (IEF 7–10 yr, TLT 20+ yr) is from the funds' stated index ranges, not re-checked here.

## 2. Overlap with H007 (TLT, last three sessions of the month)

- **20-year auction** sits on the next-to-last Wednesday, usually 3–7 sessions before month-end. Lou-Yan-Zhang's recovery window is days +1 to +5 after the auction. So H007's last three sessions often fall inside the **post-auction recovery of the 20-year**, which is TLT's own maturity bucket.
- **2-, 5-, 7-year auctions** run in the last full week and settle on the last calendar day. In months where they fall Mon–Wed of the final week, H007's window is their days +1 to +3 (recovery). In months where the month ends early in a week, the last auction can sit inside H007's window or just before it.
- **Settlement:** new 2/5/7/20-year supply is issued on the last calendar day, i.e., inside H007's window. Fleming-Nguyen-Rosenberg and the 2026 FEDS note (below) find dealers sell nearly all auction inventory within 3–5 days, which is the same span.
- **Conflict on which effect is which:**
  - Lou-Yan-Zhang (full text): excluding auctions in the first or last 1–5 days of each month leaves coefficients "similar", with lower significance. They say month-end does not drive their result (1980–2008).
  - OHLCV blog (PRACTITIONER, 2010–2026, futures): the daily auction gaps for 2-, 5- and 7-year notes **vanish when the last three trade dates of the month are removed** (5-yr +8.7 bp, t 1.9, becomes −1.0; 7-yr +9.2 becomes −2.4), while the month-end days alone return +3.8 to +11.3 bp a day (t 3.5–4.7). After 2010 the late-month "auction cycle" and the month-end bond rally are hard to tell apart, and the month-end part is the stronger one.
- **Consequence for any test:** an auction rule for the 2/5/7/20-year auctions would load heavily on H007's days. Only the **second-week auctions (3/10/30-year)** are cleanly separated from the month-end window.

---

## 3. Paper records

### P1. Lou, D., H. Yan and J. Zhang (2013), "Anticipated and Repeated Shocks in Liquid Markets."
- *Review of Financial Studies* 26(8):1891–1912, peer-reviewed, doi 10.1093/rfs/hht034. https://academic.oup.com/rfs/article/26/8/1891/1585620 ; LSE record https://researchonline.lse.ac.uk/id/eprint/46329/ ; working paper FMG DP684 (2011).
- **Read: full text** (Oxford Academic HTML; the reference list was cut off).
- **Question:** do known, scheduled Treasury auctions move secondary-market prices?
- **Data:** CRSP daily Treasury file (bid-ask midpoints), auction details from the Treasury website, repo from Datastream/GovPX. **Jan 1980 – Jun 2008.** On-the-run **2-, 5- and 10-year notes** only. **The 30-year bond is not studied** as an auction.
- **Yield pattern (Table 2, yield at day t minus auction day, bp):**
  - 2-yr: −2.53 at t = −5 (t-stat −1.50); −2.32 at t = +5 (t −2.18)
  - 5-yr: −2.67 at t = −5 (t −2.50); −2.74 at t = +5 (t −2.63)
  - 10-yr: −1.57 at t = −5 (t −1.11); −2.00 at t = +5 (t −1.51)
  - Read: yields rise about 1.5–2.7 bp into the auction and fall about 2–2.7 bp after it.
- **Return pattern (Table 3, cumulative post-auction return minus pre-auction return, bp of price):**
  - 2-yr: 1-day 3.68 (t 3.90); 5-day 8.89 (t 2.69; the introduction says 2.93); 10-day 9.20 (t 2.02)
  - **5-yr: 5-day 22.54 (t 3.67)**; 10-day 22.77 (t 2.53)
  - **10-yr: 5-day 23.84 (t 1.78)**; 10-day 32.45 (t 1.39)
  - Repo-adjusted, 1998–2008: 2-yr 9.53 (t 4.70); 5-yr 15.99 (t 2.31); **10-yr 12.44 (t 0.87, not significant)**.
  - My arithmetic, not the paper's: a post-minus-pre gap of about 24 bp on the 10-year means roughly 12 bp below normal in the five days before and 12 bp above normal in the five days after, per auction.
- **Strategy and costs (Table 5, 10-day window, long-short across auctions):** gross 8.62 bp/month (t 3.65, Sharpe 1.08) for 1980–2008; 8.52 bp/month (t 4.95, Sharpe 1.44) for 1998–2008; **net of repo funding and bid-ask, 4.66 bp/month (t 2.62, Sharpe 0.84)**, 1998–2008. Bid-ask costs estimated at 2.92 bp/month; shorter windows (≤ 6 days) are unprofitable after costs.
- **State variables (Table 6):** larger offering size (OSI(10) coefficient 0.046, t 3.83; a $20bn auction ≈ +0.69 bp on the 2-yr); higher Treasury implied volatility (1.08, t 2.29 multivariate; one s.d. ≈ 2.2 bp); lower broker-dealer leverage growth (−0.10, t −1.77; one s.d. ≈ 3.8 bp); VIX significant alone (t 1.85), not with the others.
- **Robustness:** excluding auction-day returns, month-end auctions, weekends/holidays: "largely unchanged" (month-end exclusion: similar coefficients, lower significance). Off-the-run notes "very similar" (no numbers). Spillover to 10-yr yields around 5-yr auctions about −3 bp (t −4.18 at day 3).
- **Mechanism:** dealers' limited risk-bearing capacity and slow end-investor capital. Hidden issuance cost 9–18 bp of auction size.
- **Limits:** ends 2008; cash notes, not ETFs; no 20/30-year bonds; the 10-year result is weakest and insignificant after repo.

### P2. Fleming, M. J., G. Nguyen and J. Rosenberg (2024), "How Do Treasury Dealers Manage Their Positions?"
- *Journal of Financial Economics* 158, 103885, peer-reviewed, doi 10.1016/j.jfineco.2024.103885. https://ideas.repec.org/a/eee/jfinec/v158y2024ics0304405x24001089.html ; NY Fed Staff Report 299 (2007, rev. 2024) https://www.newyorkfed.org/research/staff_reports/sr299.html
- **Read: abstract.**
- **Data:** weekly primary-dealer net positions, July 1990 – Dec 2020.
- **Finding:** issuance is the main driver of weekly dealer inventory changes; positions rise in auction weeks and are only partly offset in adjacent weeks, mostly unhedged with futures. Dealers are paid through later price appreciation. **After post-crisis regulation, dealers took smaller positions and shed inventory faster; more non-dealer participation at auctions has reduced dealers' compensation for auction inventory risk.**
- **Limits:** no bp price numbers on the abstract page. This is the "Fleming & Rosenberg" inventory paper in published form.

### P3. Fleming, M. J. and C. Jones (14 Oct 2015), "Dealers' Positions and the Auction Cycle." Liberty Street Economics (NY Fed blog), not peer-reviewed.
- https://libertystreeteconomics.newyorkfed.org/2015/10/dealers-positions-and-the-auction-cycle — **Read: full page.**
- Since April 2013 (weekly published positions): in the first week after issuance, dealer net positions in the new benchmark rise $3.1bn (7-yr) to $5.9bn (3-yr), significant, and decline by about as much over the next three weeks. Dealers were on average net short in five of six benchmarks. **No price or yield results.**

### P4. Glicoes, J., L. Petrasek, Z. Saravay and M. Tian (30 Oct 2026), "Treasury Issuance and Dealer Balance Sheets." FEDS Notes, not peer-reviewed.
- https://www.federalreserve.gov/econres/notes/feds-notes/treasury-issuance-and-dealer-balance-sheets-20261030.html — **Read: full page.**
- 2016–mid 2025: per dollar of coupon issuance dealer positions rise 0.08 and the balance sheet about 0.21. Primary dealers take about one-fifth of coupon issuance. Dealers short-sell before the auction, pre-sell most of their take-up by issue date and sell nearly all remaining inventory within **3–5 days**. Coupon inventory effects dissipate in about 3 days. SLR headroom is large (> $5 trillion). **No price or yield results.**

### P5. Fleming, M. J., W. Liu and G. Nguyen (2026), "Intraday Price Pressure and Order Flow Around U.S. Treasury Auctions."
- NY Fed Staff Report 1188, March 2026, rev. Oct 2026, not peer-reviewed. https://www.newyorkfed.org/research/staff_reports/sr1188.html
- **Read: abstract page** (the PDF did not decode).
- 33 years of intraday data (1991–2024 per a search excerpt). Yields rise **in the hours before an auction** and reverse after. Stronger when dealer constraints are tighter, weaker when investor demand is stronger or more elastic. Net order flow carries much of it. **"Price pressure has not increased in recent years"** despite debt growth, partly because non-dealers absorb more supply. An excerpt says the paper notes daily data confound auction effects with macro releases.
- **Limits:** no bp sizes, windows or maturity split on the page.

### P6. Somogyi, F., J. Wallen and L. Xu (Dec 2025), "What Treasury Auctions Reveal About Investor Demand."
- Working paper (Darden-hosted PDF; HBS WP 26-033; earlier FRBSF draft "Treasury Auctions and Long-Term Bond Yields", May 2025). https://finance.darden.virginia.edu/wp-content/uploads/2025/12/Somogyi_Wallen_Xu_2025_What_Treasury_Auctions_Reveal_About_Investor_Demand.pdf (404 when fetched today); FRBSF PDF did not decode; HBS PDF returned 403.
- **Read: search excerpts only — UNVERIFIED in detail.**
- **(excerpt)** 1992–2010: US yields rose before auctions and fell after (inverse V); USD yields rise about **1.3 bp in the three days before** auctions. **Since 2010 the pattern has reversed** (or, in another excerpt, no average change across windows 2010–2025). They tie weaker demand to less foreign demand and reduced secondary-market liquidity.

### P7. Beetsma, R., M. Giuliodori, F. de Jong and D. Widijanto (2016), "Price Effects of Sovereign Debt Auctions in the Euro-zone: The Role of the Crisis."
- *Journal of Financial Intermediation* 25:30–53, peer-reviewed, doi 10.1016/j.jfi.2014.11.004. https://econpapers.repec.org/RePEc:eee:jfinin:v:25:y:2016:i:c:p:30-53 ; ECB WP 1595 / CEPR DP 9659 / Tinbergen 13-150 (2013).
- **Read: abstract.**
- An auction cycle exists in **Italian** secondary-market debt but **not German**. It appears mainly from mid-2007 and grows with the crisis (yield volatility, primary-dealer CDS); volatility is the main driver. Weak spillovers from foreign auctions. No bp sizes on the page.

### P8. Sigaux, J.-D. (2024), "Trading Ahead of Treasury Auctions."
- *Journal of Banking & Finance* 158, 107032, peer-reviewed, doi 10.1016/j.jbankfin.2023.107032. https://ideas.repec.org/a/eee/jbfina/v158y2024ics0378426623002236.html ; ECB WP 2208 (2018).
- **Read: abstract.**
- Model: as uncertainty about the size of new supply resolves, investors hedge less and speculate (short) more, so the price falls gradually. **Italy:** Treasury–dealer meetings and auction announcements explain a **2.4 bp** rise in Italian yields. Implication: the **announcement date** matters, not only the auction date.

### P9. Ferrara, F. M. (April 2024), "Central Bank Asset Purchases and Auction Cycles Revisited: New Evidence from the Euro Area."
- ECB Working Paper 2927, not peer-reviewed. https://econpapers.repec.org/RePEc:ecb:ecbwps:20242927
- **Read: search excerpt only (PDF did not decode) — UNVERIFIED in detail.** Eurosystem purchase flows dampen 10-year auction cycles and offset the amplifying effect of volatility.

### P10. Robeco (Houweling, Penninga, Martinetti), "Quant chart: US Treasuries up for auction" (27 Mar 2025). PRACTITIONER.
- https://robeco.com/en-sg/insights/2025/03/quant-chart-us-treasuries-up-for-auction — logged as full page in the 2026-11-29 note; not re-opened today.
- 10-year note futures, 1983–Aug 2024: on 10-year auction days futures fall about **6 bp** before the auction relative to a normal day and recover in the following hours. No t-stats, no decay test.

### P11. Glennan, K. (22 Oct 2026), "The Treasury auction cycle, out of sample." The OHLCV Blog. PRACTITIONER, not peer-reviewed.
- https://ohlcv.io/posts/treasury-auction-cycle/ — **Read: full page.** The only post-2010 out-of-sample test of the daily cycle found.
- 1,250 note and bond auctions, Jun 2010 – Sep 2026 (dates from Treasury Fiscal Data), front-month futures, one auction = one observation, Newey-West and block-bootstrap.
- **Daily gap (after window minus before window, bp of futures price):** 2-yr +4.0 (t 2.8); 3-yr −0.8; 5-yr +8.7 (t 1.9); 7-yr +9.2 (t 1.3); 10-yr (ZN) +4.3 (t 0.6), (TN) +2.3 (t 0.2); 20-yr (ZB) +11.7 (t 0.5); 30-yr (ZB) +7.0 (t 0.5), (UB) +24.3 (t 1.3). **Excluding the last three trade dates of the month, the 2/5/7-year gaps fall to about zero**; 10/30-year are unchanged and insignificant.
- **Intraday swing around bid close vs matched control days:** 0.5–0.8 bp of yield in the notes, significant for 2/5/7/10-yr; 20- and 30-yr not reliably significant.
- **Costs (one tick per round trip):** no intraday trade reliably profitable; daily auction trades are not distinguishable from month-end exposure (ZF net −2.2 beyond month-end). One exploratory lead: **20-year auction, ZB hedged with ZN, +17.7 bp gap (t 2.6)**, about +8.2 bp per auction after 9.5 bp costs (t 1.2), one of 18 comparisons.
- **No TLT or IEF results.**

### P12. TradeMachine (14 Mar 2024), "Anomalies in US Treasury Bond Prices During Auction Weeks." PRACTITIONER, paywalled strategy.
- https://trademachine.substack.com/p/anomalies-in-us-treasury-bond-prices — **Read: free part of the page.**
- Long TLT X days before / Y days after auctions, X and Y **optimized** and not disclosed; 0.06% average daily gain in holding days vs 0.02% on random days. No sample period, no costs stated. The only ETF-level claim found; treat as data-mined.

---

## 4. Effect size per auction cycle (summary)

| Maturity | Source, sample | Size | Status |
|---|---|---|---|
| 10-yr note (IEF bucket) | LYZ 1980–2008 | Yield +1.6 bp into, −2.0 bp after; 5-day post-minus-pre return **23.8 bp (t 1.78)**; 12.4 bp after repo (t 0.87) | full text |
| 5-yr note | LYZ 1980–2008 | 22.5 bp (t 3.67); 16.0 after repo | full text |
| 2-yr note | LYZ 1980–2008 | 8.9 bp (t 2.69) | full text |
| 7-yr note | none academic; OHLCV 2010–26 | +9.2 bp (t 1.3), ≈ −2.4 bp ex month-end | practitioner |
| 20/30-yr bond (TLT bucket) | none academic; OHLCV 2010–26 | 30-yr +7.0 (ZB) / +24.3 (UB), t ≤ 1.3; 20-yr +11.7 (t 0.5), hedged +17.7 (t 2.6) | practitioner |
| 10-yr, intraday | Robeco 1983–2024 | ~6 bp of futures price on auction day | practitioner |
| All, intraday | NY Fed SR 1188, ~1991–2024 | present, not growing | abstract |
| US yields, 3 days before | SWX 1992–2010 | +1.3 bp; gone or reversed after 2010 | excerpt |

## 5. Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication (2011 WP / 2013 RFS) | Fund launched |
|---|---|---|---|---|
| Multi-day cycle, US notes | 1980–2008 (LYZ) | SWX: reversed / no average change 2010–2025 (excerpt) | OHLCV 2010–26: 2/5/7-yr gaps only via month-end days; 10/30-yr not significant | None found (Robeco says it uses auction timing in a duration product, no record seen) |
| Intraday auction-day pressure | ~1991–2024 (SR 1188); 1983–2024 (Robeco) | — | Present, not increasing; OHLCV: 0.5–0.8 bp yield, not profitable after a tick | — |
| Dealer inventory channel | 1990–2020 (FNR) | 2016–2025: dealers unwind in 3–5 days (FEDS) | Dealer compensation down; non-dealers take more supply | — |
| Euro-area cycle | crisis years (Beetsma) | Damped by ECB purchases (Ferrara, excerpt) | — | — |

## 6. Conflicting findings

- **Is it month-end?** LYZ (1980–2008) say excluding month-end auctions leaves coefficients similar. OHLCV (2010–2026) finds the 2/5/7-year daily gaps disappear once the last three trading days are removed. Both can be true if the cycle was real pre-2008 and has since faded, leaving the month-end bond rally.
- **Direction after 2010:** SWX (excerpt) say the pre-auction rise reversed after 2010; NY Fed SR 1188 says intraday pressure persists but did not grow. Consistent with a shift from a days-long to an hours-long window, which no source tests directly at daily frequency on ETFs.
- **Heavy issuance (2022–2026):** the mechanism predicts larger effects with more supply; SR 1188 and FNR say pressure did not grow because non-dealers absorb more. No source finds a larger daily cycle in the 2020s.

## 7. Verdict

- **Multi-day auction cycle at the daily close (what IEF/TLT at the open and close could capture): WEAKENED.** Strong in 1980–2008 (full text), but post-2010 evidence (one excerpted academic paper, one careful practitioner test) shows no reliable gap outside month-end days, and the 10-year — the IEF maturity — was the weakest leg even in-sample.
- **Intraday auction-day pressure: ALIVE but small** (about 0.5–0.8 bp of yield) and not reachable with open/close trades; one practitioner finds no profit after a tick of cost.
- **20/30-year bonds (TLT): CONTESTED, because barely studied.** No peer-reviewed paper covers them; one exploratory practitioner hedged result.

**State variables named by the literature**
- Larger auction size (LYZ; refunding months Feb/May/Aug/Nov have the largest new 10/30-yr issues).
- Higher interest-rate implied volatility (LYZ; Beetsma: volatility is the main driver in Italy; Ferrara: volatility amplifies).
- Lower dealer leverage growth / tighter dealer constraints (LYZ, SR 1188).
- Weaker or less elastic end-investor demand; lower foreign demand; lower secondary-market liquidity (SR 1188, SWX).
- Higher non-dealer share of auction take-up weakens it (FNR, SR 1188).
- Central-bank purchases weaken it (Ferrara; by analogy Fed QE vs QT, untested here).
- Announcement-date news on size (Sigaux).

---

## 8. Data source: official historic list of Treasury auction dates

**A. Fiscal Data, "Treasury Securities Auctions Data"** (Bureau of the Fiscal Service). Pages opened:
- https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/
- https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/auctions
- https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/treasury-securities-auctions-data
- https://fiscaldata.treasury.gov/featured-content/treasury-auctions-data-updates-enhancements/
- **Free, no key:** the API page says the API is open with no account or token. Base URL `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/`. CSV/JSON/XML downloads on the dataset page.
- **Date range shown: 11/15/1979 to 12/15/2026.** Last updated 12/03/2026; "released as needed".
- **Fields visible on the rendered page (5 of 295 dictionary rows):** `record_date` ("the date that data was published" — not the auction date), `cusip`, `security_type` (Bill/Note/Bond), `security_desc` (term and type), `comp_auction_close_date` ("the auction date of the security being announced"). The other 290 rows did not render.
- **Announcement date: NOT CONFIRMED.** I could not see an announcement-date field in the rendered dictionary. Third-party docs (OpenBB, a jsDelivr skill file; not authoritative) name the older endpoint `/v1/accounting/od/auctions_query` and fields `security_term`, `announcement_date`, `auction_date`; one of them contradicts the official page on what `record_date` means. **UNVERIFIED** — confirm in the dataset's Data Dictionary (Dataset Properties) before building on it.
- **Changes in progress:** the table gained 70+ fields and field-name changes ("Updated" tables). The new APIs hold data from **1 Oct 2026** only, history "to be added later"; **old APIs stay available until spring 2027**. A pipeline built now on the old endpoint will need moving.
- Companion "Upcoming Auctions" dataset (https://fiscaldata.treasury.gov/datasets/upcoming-auctions/treasury-securities-upcoming-auctions): described as giving "the announcement date, the auction date and issue date" per announcement, fields include `security_term` and `reopening`; **range only 03/08/2024 – 11/27/2026**, so it cannot supply historic announcement dates before 2024.

**B. TreasuryDirect Auction Query** — https://treasurydirect.gov/auctions/auction-query (opened; help page https://treasurydirect.gov/auctions/auction-query/auction-query-help/ opened)
- "Announcement and results data", TIPS from 1997, other securities from **27 July 1998**; filter by security type, date range, CUSIP, term; export CSV/JSON/TSV/XML; extra fields added April 2008 and October 2026. Column list not shown on the page. Legacy web service (data.gov catalog, https://catalog.data.gov/dataset/auction-query-page): `http://www.treasurydirect.gov/TA_WS/securities/search?startdate=...&enddate=...&format=json`.
- Announcement and results press releases from 27 July 1998 are on TreasuryDirect's press-release pages (excerpt).

**C. Schedules for checking:** quarterly "Tentative Auction Schedule" PDFs on home.treasury.gov (e.g., …/221/TentativeAuctionScheduleQ12026.pdf), seen in search results only, not opened.

**Practical note:** the lab's 1993+ IEF/TLT history predates TreasuryDirect's 1998 query start, but Fiscal Data reaches back to 1979. Reopenings (10/20/30-yr in non-refunding months) must be kept, since they are the monthly second-week and late-month auctions.

---

Sources not opened or failed today: SR 1188 PDF, FMG DP684 PDF, Collin-Dufresne's 2011 discussion (treasury.gov PDF), Beetsma Tinbergen PDF, Ferrara ECB PDF, Beetsma et al. 2020 JEF (bid-to-cover) PDF, Somogyi-Wallen-Xu PDFs (404/403/binary).
