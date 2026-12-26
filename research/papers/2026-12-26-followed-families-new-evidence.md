# New evidence for the followed families (lead_lag, post_announcement_drift, bond_index_flows, carry, overnight_risk_transfer, calendar_behavioural) and for H004, H007 and D09

_Compiled 2026-12-26 by the literature scout. Paper research only: nothing here is a lab result or a recommendation. No backtest was run. I read `research/memory/families.yaml` and used `qlab.cli memory search` because the task asked for both; I did not open `research/reports/`. About 25 web searches._

## Answer first

**Nothing found clears the bar** (daily bars, long-only, funds, at least 60 trades over 10+ years, about 5% a year or more over random timing after publication and costs). No source gives an after-publication, after-cost, long-only size of that order.

| Candidate | Family | Best published size | After publication | Could it reach about 5% a year? | Status |
|---|---|---|---|---|---|
| 1. Rebalancing, **Threshold** half (all month, not only month-end) | rebalancing_flows (H004) | 10.2% a year, Sharpe 1.11, **long-short futures, both signals together** | No separate number. Authors say adding data through 2025 makes results "even stronger", no figures | **Nearest miss.** About 5% is the most a long-only version could show before any decay (my halving). After decay, probably not | ALIVE in sample |
| 2. Next-month reversal of the last week's S&P 500 return | month_payment_cycle or liquidity_provision | Long-only leg: alpha 2.8% a year, gross, 1975-2019 | None. Including 2020-2023 (and 1950-1974) lowers it to 2.1% | **No** | CONTESTED |
| 3. Smoothed overnight return as a quarterly market timer | night_day_clientele / overnight_risk_transfer | Sharpe 0.51-0.70 vs 0.39 buy-and-hold, 2000-2023 | None (2026 working paper) | Size perhaps, but **too few trades** (96 quarters, slow signal) | ALIVE in sample |
| 4. Overnight drift (S&P futures, 2-3 am) | overnight_risk_transfer | 3.7% a year, 1998-2020 | **About zero, 2021-2025** | **No** | DEAD in the latest sample |
| 5. Pre-holiday, large US stocks | calendar_behavioural | 0.36% vs 0.03% a day, 1963-1982 | 0.14% vs 0.04%, t 1.92, 1983-2019 | **No**: about 0.8% a year | DEAD for large caps |
| 6. Month-end bond index effect outside Treasuries | bond_index_flows | Avoidable index cost 3-8 bp a year, 2017-2024 | same | **No** | Too small |
| 7. Intraday-only weekly reversal | liquidity_provision (D09) | Direction only, no size opened | None found | **Not shown** | CONTESTED for large caps |

For lead_lag, post_announcement_drift and carry I found no new tradable size at all.

## Reading labels

- [text] = body text extracted and the relevant sections and tables read, not every page. [page] = web page read through the fetch tool's summary. [abstract] = abstract or listing. [excerpt] = search summary only, **UNVERIFIED**. PRACTITIONER = not peer-reviewed.
- **My arithmetic** is marked. It is not a published result.
- The PDFs that did not decode on 12-19 can be read: the fetch tool saves the raw file and the installed `pymupdf` extracts it. That is how items 1-3 and 5 were read.

## Graveyard check

H004 and H007 are SHADOW. Rejected and touching this note: H001, H002, H012 (overnight), H011 (pre-holiday), H016/H044 (November-April; H016 INSUFFICIENT_DATA), H034 (moon), H024 (post-FOMC TLT), H030 (EFA after SPY), H035 (credit and bill-rate vote), H039 (term spread), H003 (turn of month). D09 is FAILED_FINAL and R001 is REJECTED. The memory search for "lead lag" and "turn of month" returned nothing, although H030 and H003 exist; it seems to match exact words, so an empty search is not proof that an idea is new.

---

## 1. Month-end rebalancing (H004): the 12-19 gaps are now filled

**Harvey, Mazzoleni, Melone, "The Unintended Consequences of Rebalancing", Fisher WP 2025-03-001, version of 14 January 2026.** Working paper. https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf [text]. The version of 15 December 2025 (AFA copy) was checked for the same footnote.

- **Post-2023:** the 12-19 note said it was unknown whether newer drafts go past March 2023. Every table still ends 17 March 2023. Footnote 32, attached to the 1997-2023 regression check, says the authors extended the sample through 2025 and results become "even stronger". **No coefficient, no t-statistic, no separate 2023-2025 result.** It is an author statement, not an independent test.
- **Exact strategy (Table 6, 10 Sept 1997 to 17 Mar 2023):** S&P 500 future minus 10-year note future, weight = average of two signals.
  - Threshold: simulated 60/40 drift, averaged over rebalancing bands 0% to 2.5%; can trade **any day**.
  - Calendar: sign of month-to-date drift in the last five days, then reversed on the first business day of the next month.
- **Size:** 10.20% a year, volatility 9.17%, Sharpe 1.11 gross, "close to 1" after the authors' cost assumption. CAPM alpha 9.61% (standard error 1.77, so t about 5.4). Sharpe 0.90 without Sept 2008-Mar 2009 and March 2020.
- **Regime dependence:** 16.5% a year when VIX is above its median, **3.9%** when below. Liquidity risk: 18.0% vs 3.8%.
- **By month of quarter:** the calendar effect is not significant in the first month (-0.25, s.e. 0.16) and is in the second (-0.35, 0.11) and third (-0.34, 0.13).
- **History:** both signals are indistinguishable from zero in 1961-1997. The effect is a post-1997 one.
- **Small vs large caps:** Threshold also predicts Russell 1000 minus Russell 2000 (2006-2023; -0.21, s.e. 0.06). No trading size.
- **Graziani's signal** (section 2) is insignificant beside theirs.

**What is new for the lab.** H004's card uses the last five sessions only. The paper's stronger predictor in the joint regression, Threshold (-0.41, s.e. 0.11), works all month and is not in that card. The 11-21 note described the signal but no card tests it.

**Honest size.**
- The 10.2% is long-short and is not split between the two signals. A long-only switch between SPY and IEF earns about half the spread, so **about 5% a year is a ceiling for both signals together**, before costs and any decay (my arithmetic).
- In calm markets the same halving gives about 2%.
- Daily signal changes mean many switches, so fund costs would matter more than in H004.
- Any test would be a close relative of H004 and count against its family.

**Verdict: ALIVE in sample; still CONTESTED after 2023** (L&G's null result, 12-19 note). Independent post-2023 test: none found.

**State variables:** VIX, MOVE, liquidity stress, policy uncertainty, month of quarter, size of drift.

## 2. New rule: last-week reversal of the S&P 500 (closest new long-only fund idea)

**Graziani, "Time Series Reversal: An End-of-the-Month Perspective", job-market paper, 2 Nov 2024.** Working paper. https://csef.it/wp-content/uploads/JMP_GG_02Nov2024.pdf [text]. Listed as unread on 12-19.

- **Mechanism:** pension funds sell at month-end to pay benefits; the price dip reverses.
- **Rule:** measure the S&P 500 return from the fourth Friday's close to the month-end close. If negative, own the index for the next month. If positive, hold bills (long leg) or short (full version).
- **In sample, Jan 1975-Dec 2019, gross:**

| Version | Excess return a year | Sharpe | Alpha a year |
|---|---|---|---|
| Long leg only (invested 44% of months) | 4.69% | 0.45 | **2.76%** (5% level) |
| Long-short | 5.70% | 0.40 | 5.54% (5% level) |
| S&P 500 | 3.92% | 0.27 | - |

- Predictive coefficient -0.35, t -3.78. Out-of-sample R2 1.3% (from April 1986).
- **Dec 1950-Dec 2023:** long-leg alpha 2.10%, long-short alpha 3.78%, short leg near zero return.
- **Where it fails:** recessions (out-of-sample R2 -2.0%) and the Russell 2000 (alpha 0.9%, not significant). The Dow works (5.3%). The leveraged, timed version's alpha for 2009-2019 is 4.9% and **not significant**.
- **Costs:** not deducted. Break-even about 16 bp a trade against buy-and-hold.
- **Later versions, replications:** none found. A Feb 2025 newsletter only restates the paper. HMM find its daily signal insignificant.

**Honest size.** Against random timing with the same 44% exposure, the long leg's edge is about 3.0% a year in sample (my arithmetic: 4.69 minus 0.44 x 3.92). Implied information ratio about 0.38, so an expected t of about 2.2 over 33 years of SPY **if nothing decayed**. It meets the trade count but **not the size bar**.

**Verdict: CONTESTED** (one author, no replication, no separate post-2019 result).

## 3. overnight_risk_transfer

**3a. Boyarchenko, Larsen, Whelan, "The Disappearing Overnight Drift", Liberty Street Economics, July 2026.** Fed blog. https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ [page]. Already cited on 11-21; repeated because it settles the family.
- S&P futures, 2-3 am ET: 3.7% a year in 1998-2020, **about zero in 2021-2025** (1,245 days); flat in Nasdaq and Dow futures too. No t-statistics.
- Cause offered: closing order imbalances vary much less (rolling standard deviation 6.5% to 2.9%), while VIX and the overnight volume share barely changed. The authors expect a return only if imbalances widen again.
- Limit: this is one hour in futures, not the whole close-to-open return the lab's funds would earn.

**3b. Lou, Polk, Skouras, "The Day Destroys the Night, Night Extends the Day", May 2026.** Working paper. https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf [text]. Earlier notes have the finding; the sizes are new here.
- **Rule:** a very slow moving average (about 10 years) of SPY's overnight returns; high values forecast low returns next quarter.
- 1997Q1-2023Q4: one standard deviation = 3.36% a quarter, t -5.44. Second half (from Sept 2010): **t -2.09**.
- Out of sample 2000-2023: R2 16.5%; strategies 7.1% to 20.3% a year, Sharpe 0.51-0.70, against 6.6% and 0.39 for buy-and-hold. Positions can be short or leveraged, so these are not long-only numbers.
- **Against it here:** quarterly, 96 observations, slow signal, turnover 24-57% a quarter. A long-only version would switch too rarely to reach 60 trades. The best range starts from the dot-com peak.
- **Verdict: ALIVE in sample, not testable by the lab's rules.**

**3c.** Searched for an overnight premium in Treasury funds or futures (2025-2026): nothing found.

## 4. calendar_behavioural

**Ko and Yang (2024), "The Pre-Holiday Premium of Ariel (1990) Has Largely Become A Small-Firm Effect Out of Sample", Critical Finance Review 13(3-4):531-538.** Peer-reviewed. https://cfr.ivo-welch.org/published/papers/ko2021pre.pdf (2021 author version) [text].
- Value-weighted US market, day before eight holidays vs other days:
  - 1963-1982: 0.37% vs 0.03%, t 7.03 (Ariel's own figure 0.36%, t 6.87).
  - **1983-2019: 0.14% vs 0.04%, t 1.92** (296 pre-holidays).
- With weekend and turn-of-year controls, the value-weighted index, S&P 500 and Dow show no significant premium. Only small firms keep it (equal-weighted 0.37% vs 0.07%, t 6.76).
- **Size:** about 0.10% x 8 days = **0.8% a year** before costs (my arithmetic). IWM is not a way around this: the surviving effect is in the equal-weighted index, which leans on far smaller firms than a fund holds (my reading).
- Consistent with H011's rejection. **Verdict: DEAD for large caps.**

**CXO Advisory, New Year's Day (S&P 500, 1951-2026)**, PRACTITIONER, https://www.cxoadvisory.com/calendar-effects/stock-returns-around-new-years-day/ [page]: rated inconclusive; in 1990-2026 the last session before New Year averages negative.

**Others, [excerpt], UNVERIFIED:** Patel (2024, Journal of Wealth Management) reportedly finds no calendar anomaly consistent across decades and indexes. Dichtl and Drobetz (working paper, 2013) reportedly find no Halloween effect after January 2003, which conflicts with the 12-12 catalog's ALIVE label for XA15. A Vidal-Garcia and Vidal (2025) paper reportedly finds holiday effects in 1990-2024; not located.

## 5. bond_index_flows and H007

- **Garg and Wang (Dimensional), "The Hidden Costs of Index Reconstitution: Bond Edition", 28 October 2026.** PRACTITIONER and interested party. https://www.dimensional.com/au-en/insights/the-hidden-costs-of-index-reconstitution-bond-edition [page]. US corporate index, 2017-2024: rigid month-end rebalancing costs about **3-8 bp a year**, 9-49 bp in 2020. Bonds leaving after downgrades lose 2.17% in the 20 days before and regain 0.48% after. The flow is real, but at fund level (LQD) it is far too small. No Treasury extension test.
- **CXO Advisory, "Replicating and Updating Past Analyses with Claude AI", 2 December 2026.** PRACTITIONER. https://www.cxoadvisory.com/calendar-effects/replicating-and-updating-past-analyses-with-claude-ai/ [page, results paywalled]. TLT to mid-November 2026, the newest TLT month-end test found. A search excerpt (**UNVERIFIED**, and its link to this page is my inference) gives: last five sessions average about 42 bp vs 9 bp for all five-day windows, 22 of 25 calendar years positive, **weaker in the second half**.
  - If right, the excess is about 33 bp x 12 = **4% a year** gross over the full sample (my arithmetic), and less recently. This matches Beyond Passive's +0.33 points a trade (12-19 note).
  - It would soften CXO's earlier doubt about TLT.
- **Khanjar (2025), "Index rebalancing strategies in fixed income", Bloomberg white paper.** Cited by HMM as reaching similar conclusions for bond indexes. The landing page is a form asking for contact details; not submitted. **Contents unread.**
- **Verdict on H007: ALIVE, low confidence, probably weakening** (unchanged except for the weaker second half). No academic or Fed study of month-end Treasury **returns** after 2018 found.

## 6. lead_lag

- **Duong, Gorbenko, Kalev, Tian, "Short Interest in Bonds and Aggregate Stock Returns", SSRN 5099127 (Jan 2025, revised Dec 2025).** [excerpt; SSRN returned 403] UNVERIFIED. High short interest in corporate bonds reportedly forecasts lower stock returns, in and out of sample. No size seen. Needs bond short-interest data the lab does not hold.
- **Pitkajarvi, Suominen, Vaittinen (JFE 2020)**, bond returns leading stocks: already catalogued (XA07). Searched for any 2020-2026 replication: **none found**.
- Searches for daily or weekly ETF lead-lag (sector, country, HYG/LQD to SPY), 2024-2026: no fund-level, costed test found.
- **Verdict: no new candidate.** HMM's cross-asset effect (section 1) is the strongest stock-bond link found, and it belongs to rebalancing_flows.

## 7. post_announcement_drift

- **Knox and Vissing-Jorgensen, Fed Board FEDS 2026-023.** Review article, working paper series. https://www.federalreserve.gov/econres/feds/files/2026023pap.pdf [text, FOMC-return sections only].
  - It covers the drift **before** FOMC decisions: 49 bp per meeting in Sept 1994-March 2011, about **20 bp overnight in April 2011-December 2023**, which reverts by the end of the day and the night after.
  - 20 bp x 8 meetings = 1.6% a year (my arithmetic), below the bar. Family event_risk_premium; H005 and H006 are REJECTED.
  - Conflict: Kurov-Wolfe-Gilbert (2021, earlier note) say the drift disappeared after 2015.
- Searched for multi-day drift after CPI, payrolls or FOMC on post-2015 data: **none found**, as on 12-19.
- **Verdict: no new candidate.**

## 8. carry

- Two searches for tests of slope timing or Treasury carry on data after 2022: **none found**. Leombroni, Pflueger, Sunderam (BFI WP 2026-146, data 1988-March 2024) link expected Treasury returns to bond-stock betas [excerpt, UNVERIFIED]; that is an explanation of premia, not a trading rule.
- **Verdict: no new candidate; earlier verdict (WEAKENED for timing IEF by the slope) unchanged.**

## 9. Short-term reversal inside trading hours (D09)

- **Miwa (2019), "Short-Term Return Reversals and Intraday Transactions", Quarterly Journal of Finance 9(1), doi 10.1142/S2010139219500022.** Peer-reviewed. https://ideas.repec.org/a/wsi/qjfxxx/v09y2019i01ns2010139219500022.html [abstract]. **New to the lab's notes and the closest published match to D09's formation rule.**
  - Past intraday returns reverse over the following week; overnight returns do not. Stronger in illiquid stocks and volatile markets; not affected by fundamental news.
  - Quantpedia (https://quantpedia.com/short-term-return-reversals-and-intraday-transactions/ [page]) adds that it covers the US, Japan, UK and eurozone. **No size, t-statistic, dates or costs seen.**
  - Supports D09's mechanism. It also says the effect is weakest where the lab trades (large, liquid stocks), and it gives no support for a ten-session hold.
- **A University of Turku thesis (data 2011-2024)** [excerpt; page returned 403] UNVERIFIED: overnight-to-intraday reversal is strongest in small illiquid stocks and net alpha turns clearly negative after spreads and commissions. A different rule from D09.
- NBER w35840 (Asymmetric Reversals) and Baltussen-Da-Soebhag (end-of-day reversal) came up again; both are in earlier notes.
- **Verdict: mechanism ALIVE, tradable size in large caps CONTESTED.** No 2025-2026 costed large-cap test found.

---

## Conflicting findings

1. **Rebalancing after 2023:** HMM say stronger through 2025 (no numbers) vs L&G's null for equities, 2020-2025.
2. **Last-week reversal:** Graziani finds it significant monthly; HMM find it insignificant daily beside their signals.
3. **Pre-FOMC drift after 2011:** still about 20 bp overnight (Knox and Vissing-Jorgensen) vs gone after 2015 (Kurov et al.).
4. **Pre-holiday:** gone in large caps (Ko and Yang) vs present in 1990-2024 international data (Vidal-Garcia and Vidal, UNVERIFIED).
5. **Halloween:** gone after 2003 (Dichtl and Drobetz, UNVERIFIED) vs ALIVE in the 12-12 catalog.

## Could not verify

- HMM's 2025 extension: figures are not published. HMM's split between Threshold and Calendar returns is not reported.
- CXO's TLT update (paywalled); Khanjar (form); Duong et al., Miwa's SSRN page, NBER w35840 and the Turku thesis (403).
- Miwa: sample dates and sizes. Patel, Dichtl-Drobetz, Vidal-Garcia and Vidal: not opened.

## Sources opened

- https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf
- https://csef.it/wp-content/uploads/JMP_GG_02Nov2024.pdf
- https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf
- https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/
- https://cfr.ivo-welch.org/published/papers/ko2021pre.pdf
- https://www.federalreserve.gov/econres/feds/files/2026023pap.pdf
- https://www.dimensional.com/au-en/insights/the-hidden-costs-of-index-reconstitution-bond-edition
- https://ideas.repec.org/a/wsi/qjfxxx/v09y2019i01ns2010139219500022.html ; https://quantpedia.com/short-term-return-reversals-and-intraday-transactions/
- https://www.cxoadvisory.com/calendar-effects/stock-returns-around-new-years-day/ ; https://www.cxoadvisory.com/calendar-effects/replicating-and-updating-past-analyses-with-claude-ai/ ; https://www.cxoadvisory.com/?p=45276 (last two: results paywalled)
- https://harbourfrontquant.substack.com/p/how-end-of-month-returns-predict
- https://rpc.cfainstitute.org/blogs/enterprising-investor/2025/rebalancings-hidden-cost-how-predictable-trades-cost-pension-funds-billions (authors' own summary; no SPY/TLT test on the page, contrary to the search result quoted on 12-19)
- https://professional.content.cirrus.bloomberg.com/professional2023/insights/markets/index-rebalancing-strategies-in-fixed-income/ (landing page only)
