# Effect sizes after publication (or after the paper's own sample) for three fund-level candidates: Treasury-maturity rotation, cross-asset lead-lag, and drift after macro releases and FOMC

_Compiled 2026-12-19 (weekly sprint) by the literature scout. I did not open `research/memory/` or `research/reports/` and looked at no backtest result. I read `STRATEGY_REGISTRY.md`, `2026-12-11-strongest-untested-long-only-effects.md`, `2026-12-11-trend-following-century-and-long-only.md` and the first half of `2026-11-29-macro-release-drift.md`. What those notes already hold is not repeated. 14 web searches were used._

## Graveyard check

| Item | Registry cards that touch it | Status |
|---|---|---|
| A. Maturity rotation in SHY/IEF/TLT | None directly. H039 (IEF by the term spread) and H022 (trend, incl. IEF) are different rules | H039, H022 REJECTED |
| B. Cross-asset lead-lag | **H030** (EFA overnight after a large SPY fall, family lead_lag); **H035** (SPY/IEF by a credit signal and the T-bill rate); **H042** (stack of 11 cross-asset fund signals) | All REJECTED |
| C. Drift after releases / FOMC | **H024** (TLT for 15 sessions after an FOMC day on which TLT rose, family post_announcement_drift); H005, H006, H023, H027 (FOMC); H013, H025, H028 (CPI/payrolls, before or on the day); L15 (intraday after a fall on release days) | All REJECTED |

So B's credit and US-to-EFA versions and C's post-FOMC Treasury version have each already been tried once here. Below I look only for the out-of-sample number that would say whether a different design could ever show up in the lab's data.

## How to read this file

- **Opened** = I loaded a page confirming authors, year and title (journal record, IDEAS/EconPapers, the journal's HTML). **No PDF was read.** Every peer-reviewed paper below is **abstract only** unless stated.
- **(search summary)** = content seen only in a search-engine summary of a page I did not open. **UNVERIFIED.**
- **PRACTITIONER** = blog or vendor page, not peer-reviewed.
- **Expected t at published size** = my arithmetic only: IR (or Sharpe of the excess) × √(years of lab data). It is not a result. The lab's bar for a new idea is t ≥ 3.
- Lab data spans used: SHY/IEF/TLT/LQD from 2002-07-30 (about 19 years to 2021); HYG from 2007-04-11; SPY from 1993; EFA from 2001.

---

## Bottom line per item (facts about the evidence, not recommendations)

| Item | Best out-of-sample size found | Type of out-of-sample | Costs | Expected t on lab data at that size | Verdict |
|---|---|---|---|---|---|
| A. Maturity rotation | **+0.94% a year over a Treasury benchmark, Sharpe 0.48 vs 0.27**, June 2012-June 2025, walk-forward, six iShares Treasury ETFs, "Median" pair (neither momentum nor reversal). Malhotra-Puppala-Pinsky 2026 | Walk-forward after a 2007-2011 training window; **no test after publication** (published 2026) | 3.5 bp round trip | About 1.7 (my arithmetic, see A1). **With only SHY/IEF/TLT the "Median" rule degenerates to holding IEF** | CONTESTED |
| A'. Durham momentum, Martellini reversal | **None found** after 2013 (Durham) or after the JFI 2022 paper (Martellini). Durham's own in-sample: IR 0.46 (up to 0.66, search summary) | — | "low" | About 2.0 (12-11 note) | CONTESTED (unchanged) |
| B. Lead-lag (credit to stocks, large to small, oil to stocks, US to foreign, industries to market) | **None found that is out of sample after 2010 at daily or weekly horizon.** The only post-2007 ETF number is in-sample: SPY held only when last month's LQD return > −1% gave 11.1% vs 7.3% CAGR, 2007-2018, monthly (CXO, PRACTITIONER) | In-sample threshold; monthly | 0.1% per switch, 32 trades | Not computable (no volatility given) | Credit→stocks: CONTESTED. Industries→market: WEAKENED. Large→small daily: ALIVE in sample, no post-2015 size. US→foreign monthly: CONTESTED (time-varying). Oil→stocks: no post-2008 size found |
| C. Post-announcement drift | **Post-FOMC bond-futures drift, post-crisis sample: lasts about 15 days; sign-dependent long-short strategy Sharpe "up to four times" buy-and-hold** (Indriawan-Jiao-Tse 2021). Stocks after "bad-news" FOMC: **2.5% a year, Sharpe 0.43** (Ma-Zhang 2023; sample not seen). CPI and payrolls: **none found after 2015** | Post-2009 sample (Indriawan), but **no test after either paper's publication** | Not seen | Not computable from abstracts | Post-FOMC bonds: ALIVE in sample, long-only half only, close to H024. Post-FOMC stocks: ALIVE in one paper. Post-CPI/payroll daily drift: no evidence of existence (DEAD as a prior) |

**What this means for the lab's power question.**
1. No item has a number measured **after its own publication**. The best available are walk-forward (A) or post-crisis samples written up later (C).
2. At the only out-of-sample size found for A (IR about 0.4), 19 years of SHY/IEF/TLT give an expected t well under 3. The lab's data could not confirm it even if the published size held.
3. For B and C, the papers do not give enough to compute an expected t. The lab would be the first post-2010 daily test of any of them that I found.

---

## A. Cross-sectional momentum or reversal across Treasury maturities

**A1. Malhotra, A., S. Puppala and E. Pinsky (2026), "Duration Rotation in U.S. Treasury Fixed-Income ETFs: Evidence for a 'Median' Strategy."** *FinTech* (MDPI) 5(2):29, doi 10.3390/fintech5020029. Peer-reviewed (MDPI; a review report page exists). **Opened the full HTML (first 100,000 of 141,000 characters).** [Link](https://www.mdpi.com/2674-1032/5/2/29)
- **Funds:** SHV, SHY, IEI, IEF, TLH, TLT. Data 2007-2025.
- **Rule:** rank the six by last-period total return; hold the top two (momentum), middle two ("Median") or bottom two (reversal), equal weight, until the next rebalance. Seven frequencies tried; semi-annual chosen as best.
- **Costs:** 3.5 bp round trip; break-even 145 bp.
- **In-sample (2007-2025):** Median excess +1.22% a year, Newey-West t 2.16, p 0.031. The authors say it **does not survive Bonferroni over nine configurations**; block-bootstrap 95% interval for the Sharpe gap includes zero. IR peaks at 0.44 (semi-annual).
- **Walk-forward out-of-sample, June 2012 to June 2025 (27 semi-annual periods, expanding window from 2007-2011):** always-Median CAGR 2.15% vs 1.20% for the benchmark (Bloomberg US Treasury index per the paper's stated primary benchmark; the walk-forward section labels it "Buy & Hold"); **excess +0.94% a year; Sharpe 0.481 vs 0.272; HAC p 0.0005**; IR and t not reported. The adaptive selector chose Median in 26 of 27 periods.
- **2022:** Median max drawdown −11.6% against −22.4% (winners) and −20.9% (losers).
- **IEF was the most frequent Median holding (86% of semi-annual periods).**
- **Limits:**
  - The frequency was chosen on the full sample before the walk-forward was added (a reviewer's objection, per the search summary and the paper's own text).
  - Median beats both momentum and reversal, so this paper supports **neither** Durham's momentum nor Martellini's reversal.
  - **With only three maturities (SHY, IEF, TLT), "the middle one" is a single fund.** It is IEF unless IEF has the highest or lowest return. That makes the lab's version close to buy-and-hold IEF with occasional switches. The result therefore may not transfer to the lab's fund set.
- **Expected t (my arithmetic):** in-sample TE ≈ 1.22% / (2.16 / √18.5) ≈ 2.4%. Out-of-sample IR ≈ 0.94 / 2.4 ≈ 0.39. Over about 19 years of lab data: t ≈ 0.39 × √19 ≈ 1.7.

**A2. Durham (2015, FAJ).** Already in both 12-11 notes. New from a search summary (UNVERIFIED): long-only excess up to 57 bp a year, **IR up to 0.66** with the index-duration-neutral constraint; the paper says the results "do not constitute confirmation" of earlier duration-momentum findings, and finds **no positive relation between signal size and later returns**. **No test after 2013 found.**

**A3. Martellini, Rebonato and Maeso (2022, JFI).** Already in the 12-11 note. This run's search found no numbers for the long-only reversal (search summary: duration-adjusted reversal profitable over a wider range of lookbacks; long-only feasible). **No size, no post-publication test.**

**Verdict A: CONTESTED.** Three studies give three different winners (momentum, reversal, middle). The only walk-forward number is about +0.9% a year at IR about 0.4, on six funds rather than three.

**State variables:** curve slope mean reversion (Martellini); term premium (Durham); large rate shocks such as 2022 (A1's drawdown gap).

---

## B. Lead-lag between asset classes at daily or weekly horizon

**B1. PRACTITIONER. CXO Advisory (26 Apr 2018), "Bond and Stock ETFs Lead-lag."** [Opened](https://www.cxoadvisory.com/equity-premium/bond-and-stock-etfs-lead-lag/) (visible part; the rest is paywalled).
- LQD, HYG and SPY, daily, weekly and monthly, mid-April 2007 to March 2018.
- Visible result: **LQD leads SPY by one month**, concentrated in negative LQD months. Holding SPY only when the prior month's LQD return exceeded −1% gave **11.1% vs 7.3% CAGR**, with 0.1% switching costs and 32 trades.
- **Daily and weekly results and all HYG results are behind the paywall.** The threshold was picked on the same data, so this is **in-sample**.
- Close in kind to H035 (credit signal, REJECTED).

**B2. Zhang & Wu (2014), "The asymmetric predictability of high-yield bonds,"** *North American Journal of Economics and Finance*; **Tolikas, K. (2018), "The lead-lag relation between the stock and the bond markets,"** *European Journal of Finance* 24(10):849-866 ([IDEAS record](https://ideas.repec.org/a/taf/eurjfi/v24y2018i10p849-866.html), not opened). **Both UNVERIFIED (search summary).**
- Both reportedly find **stock returns lead high-yield bond returns**, not the reverse; Tolikas (daily, transaction-based indexes) finds no lead into investment-grade bonds.
- Direction matters: a lead from SPY into HYG would be a signal to buy HYG, not SPY.

**B3. Tse, Y. (2015), "Do industries lead stock markets? A reexamination."** *Journal of Empirical Finance* 34:195-203, doi 10.1016/j.jempfin.2015.10.003. Peer-reviewed. [Opened IDEAS abstract](https://ideas.repec.org/a/eee/empfin/v34y2015icp195-203.html).
- Re-tests Hong-Torous-Valkanov (JFE 2007; industries such as retail, metal and petroleum lead the market by up to two months, monthly, to 2002).
- 48 industries, 1946-2013: **only 1 to 7 industries** predict the market, depending on the significance level and specification. Some reverse predictability (market to industries).
- On HTV's own data and period, results are **less significant after data revisions**. Concludes the evidence fits efficient markets.
- **Verdict: WEAKENED** (monthly; no daily or weekly sector-to-market size).

**B4. Kinnunen, J. (2017), "Dynamic cross-autocorrelation in stock returns."** *Journal of Empirical Finance* 40:162-173, doi 10.1016/j.jempfin.2016.08.005. Peer-reviewed. [Opened EconPapers abstract](https://econpapers.repec.org/RePEc:eee:empfin:v:40:y:2017:i:c:p:162-173).
- US daily and weekly size portfolios, 1965-2015. **Large-firm returns lead small-firm returns**, but the relation varies with the variance of large-firm returns; a constant lead-lag is rejected.
- No sizes on the page, no trading test, no costs. Lewellen's Dartmouth paper reportedly finds cross-serial correlations have fallen in recent years (search summary, UNVERIFIED).
- **For the lab:** SPY→IWM next-day is the fund-level version. No post-2015 size found. Portfolio-level cross-autocorrelation partly reflects stale prices of small stocks; IWM is itself a traded price, so the portfolio number is an upper bound for the fund (my reading, not the paper's).

**B5. Rapach, D. E., J. K. Strauss and G. Zhou (2013), "International Stock Return Predictability: What Is the Role of the United States?"** *Journal of Finance* 68(4):1633-1662. Peer-reviewed. Record seen in search ([EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:68:y:2013:i:4:p:1633-1662)); details from the CFA Institute digest via search summary (UNVERIFIED).
- **Monthly**, 11 industrialized countries, 1980-2010. Lagged US returns predict many non-US markets, in and out of sample (within the paper's sample); the reverse is weak.
- After the sample: Aye, Balcilar and Gupta (*Empirica* 2017) find the US role is **time-varying**, significant only in some sub-periods (search summary, UNVERIFIED). An Erasmus thesis to 2015 agrees non-US returns do not predict the US (search summary).
- **For the lab:** EFA and EEM trade in US hours, so the daily US close is already in their prices the same day. Only a monthly or longer diffusion would be usable. H030 (overnight EFA after a SPY fall) is REJECTED.
- **No post-2010 size found.**

**B6. Oil to stocks. Driesprong, G., B. Jacobsen and B. Maat (2008), "Striking oil: Another puzzle?"** *JFE* 89(2):307-327 ([EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:89:y:2008:i:2:p:307-327), seen in search; not opened). Monthly oil changes predict stock returns in developed and emerging markets (underreaction); an ECU working paper reports about a two-week reaction delay (search summary). **No post-2008 out-of-sample size found** in this run. The dollar or commodities leading sector funds: no paper found.

**B7. Machine-learning lead-lag preprints.** A 2023 arXiv paper on lagged multi-factor models reports **no consistently profitable lead-lag detection** outside equities (search summary, [arXiv 2305.06704](https://arxiv.org/pdf/2305.06704), not opened; UNVERIFIED).

**Verdict B (per sub-item):**
- Credit (LQD/HYG) leading SPY: **CONTESTED.** The ETF evidence after 2007 is in-sample and monthly; two academic papers (unopened) report the opposite direction for high yield.
- Industries leading the market: **WEAKENED** (Tse 2015).
- Large leading small, daily: **ALIVE in sample to 2015**, time-varying, no size.
- US leading foreign markets: **CONTESTED**, monthly and time-varying; not usable daily with US-listed funds.
- Oil or the dollar leading sectors: **no post-publication evidence found.**

**State variables:** volatility of large-firm returns (B4); left-tail bond months (B1); sub-period (B5); data revisions (B3).

---

## C. Drift after scheduled macro releases and FOMC, daily horizon, after 2015

**C1. Indriawan, I., F. Jiao and Y. Tse (2021), "The FOMC announcement returns on long-term US and German bond futures."** *Journal of Banking & Finance* 123:106027, doi 10.1016/j.jbankfin.2020.106027. Peer-reviewed. [Opened IDEAS abstract](https://ideas.repec.org/a/eee/jbfina/v123y2021ics0378426620302880.html).
- Transaction-level US and German long-bond futures, **post-financial-crisis period** (exact dates not on the page).
- A "sizable" **post-announcement drift lasting about 15 days**, with more informative order flow after the announcement. **No pre-FOMC drift.**
- **Sign-dependent:** buy after expansionary surprises, sell after contractionary ones → Sharpe **up to four times** buy-and-hold. No basis points, t-statistics or costs on the page.
- **For a long-only lab:** only the "buy after expansionary" half is usable. That requires a surprise measure (fed funds futures; not held). H024 (TLT for 15 sessions after an FOMC day on which TLT rose) used the day's TLT move as the surprise proxy and was REJECTED ("no edge at all").

**C2. Brooks, J., M. Katz and H. Lustig (2018), "Post-FOMC Announcement Drift in U.S. Bond Markets."** NBER w25127, working paper. [Opened EconPapers abstract](https://econpapers.repec.org/RePEc:nbr:nberwo:25127).
- Treasury yields keep drifting after **fed funds target changes**; mechanism: mutual-fund investors sell short and intermediate bond funds after salient hikes, and arbitrageurs absorb the supply slowly. Linked to bond time-series momentum.
- Size (search summary, UNVERIFIED): **10-year yield up 14 bp over 50 days after a 10 bp fed funds surprise.** Sample not on the page.
- **Events after 2015** are few: target changes in 2015-2018 (hikes), 2019-2020 (cuts), 2022-2024. A rule keyed to target changes would have a few dozen events in the lab's data at most (my count is not done; the lab's FOMC file can give it).

**C3. Ma, L. and X. Zhang (2023), "Post-FOMC Drift."** *Quarterly Journal of Finance* 13(3), doi on [IDEAS](https://ideas.repec.org/a/wsi/qjfxxx/v13y2023i03ns2010139223500106.html). Peer-reviewed. Opened the abstract.
- Classifies FOMC announcements as good or bad news using sign restrictions on high-frequency data (the "Fed information effect").
- **After bad-news announcements, stocks earn significantly positive returns over 20 days**, market-wide, tied to asymmetric uncertainty effects.
- Strategy: **about 2.5% excess a year, Sharpe 0.43.** Sample period not on the page; costs not stated.
- **For the lab:** needs a high-frequency sign classification the lab does not have. Close in timing to H024 but in SPY; not a registry card.

**C4. Neuhierl and Weber (2020), "Monetary Momentum."** Already in the 11-29 macro note (D3): about 4.5% cumulative gap 15 days after the decision. No post-publication test found in this run.

**C5. CPI and payrolls.** **No study found of daily drift in stocks or Treasuries after CPI or payroll releases on post-2015 data.**
- Hu-Pan-Wang-Zhu (JFE 2022; sample to May 2018) report post-announcement returns for payrolls, ISM and GDP as **small and insignificant with large variance** (search summary; also in the 11-29 note).
- Balduzzi-Elton-Green (2001; 1992-2002) find Treasury price responses to surprises are nearly instantaneous (search summary, UNVERIFIED).
- Kroner (FEDS 2025-022; 11-29 note B7): markets **overreact** to high-attention releases (CPI in 2021-2023). That points to reversal, not drift, and is about intraday reaction size.

**C6. Kurov, Wolfe and Gilbert (2021)**: the pre-FOMC drift disappeared after 2015 (11-29 note D1). Listed only as the nearest after-2015 FOMC evidence; it is the pre-announcement leg.

**Verdict C:**
- Post-FOMC drift in long Treasuries: **ALIVE in sample** (post-crisis futures; NBER WP). Sign-dependent; long-only gets half. Close to H024 (REJECTED). No post-publication test.
- Post-FOMC drift in stocks after bad news: **ALIVE in one paper**; needs a surprise classifier.
- Post-CPI or post-payroll daily drift: **no evidence it exists** in what I found (insignificant to 2018; overreaction in 2021-23).

**State variables:** sign and size of the policy surprise (C1-C3); salience of rate hikes and bond-fund outflows (C2); uncertainty after bad news (C3); investor attention, inflation regime (C5).

---

## Conflicting findings

1. **Treasury curve:** momentum (Durham), duration-adjusted reversal (Martellini et al.), and "middle" (Malhotra et al.) each win in their own design.
2. **Credit and stocks:** CXO finds LQD leading SPY monthly (2007-2018, in-sample); Zhang-Wu and Tolikas reportedly find stocks leading high-yield bonds (UNVERIFIED).
3. **Industries and the market:** Hong-Torous-Valkanov (lead up to two months) vs Tse (1 to 7 of 48 industries; weaker after data revisions).
4. **FOMC in Treasuries:** Indriawan et al. find post-announcement drift and **no** pre-announcement drift; Pan-Peng (11-29 note) and Wang-Zhao (12-11 note) report pre-event Treasury gains.
5. **Macro releases:** no post-release drift (Hu et al. to 2018) vs overreaction to high-attention CPI (Kroner) — neither supports a long-only drift trade.

## Could not verify (open before relying on them)

- Malhotra et al.: the last 41,000 characters of the HTML (limitations, appendix tables) were not read; the walk-forward IR and t-statistic are not reported.
- Durham: the "IR up to 0.66" and "no relation between signal size and returns" lines (search summary).
- Martellini et al.: any number.
- CXO 2018: daily and weekly results, HYG results (paywalled).
- Zhang-Wu 2014 and Tolikas 2018: findings, direction, samples (not opened).
- Lewellen: the decline of cross-serial correlations (not opened).
- Rapach-Strauss-Zhou details; Aye-Balcilar-Gupta 2017 (search summaries).
- Driesprong et al. after 2008: no out-of-sample source opened.
- Indriawan et al.: exact sample dates, drift in basis points, costs.
- Brooks-Katz-Lustig: the 14 bp / 50 days figure and the sample.
- Ma-Zhang: sample period; whether it extends past 2015.
- Funds launched to capture any of these effects: not searched (budget).
