# Literature map: mechanism-based oddities that fit the lab's funds (the Treasury "close" at 3 and 4 p.m., the gold price auction and GLD, the month-end currency fix and EFA/EEM, funds that hold nearly the same thing)

_Compiled 2026-11-29 by the literature scout for slate 3. Already covered elsewhere and not repeated: month-end Treasury richening and the 4 p.m. month-end volume share (`2026-11-21-calendar-overnight-and-flow-effects.md`, item 8); gold overnight against day returns (same file, item 9); Treasury auctions (`2026-11-29-scheduled-flows.md`); SPY/IVV/VOO twins and ES-SPY arbitrage (`2026-11-28-intraday-rules-that-trade-often.md`: DEAD for a trader who is not co-located); bond-ETF discounts (`2026-11-28-conditional-and-relative-value-reversal.md`). I did not open `research/reports/` or `research/audits/` and looked at no backtest result or price file._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. **No PDF rendered**; peer-reviewed papers are **abstract only**. The NY Fed blog post was read in full.
- "(search summary)" means content from a search-engine summary of a page I did not open: **UNVERIFIED**. **PRACTITIONER** marks fund-company or trade-press material.
- Times are New York time unless stated. Conversions from London time are **my arithmetic**, not a source: London and New York are normally 5 hours apart, and 4 hours apart in the few weeks each spring and autumn when only one of them is on daylight saving time.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **The Treasury market's "close" is an index-pricing convention, and it moved on 14 January 2021.** Bloomberg moved its US dollar bond index strike from 3 p.m. to 4 p.m.; volume around 3 p.m. then "plunged" and volume around 4 p.m. rose (NY Fed, September 2026). The lab's minute bars from 2016 straddle the change: about 5 years with a 3 p.m. strike and about 5 with 4 p.m. **No opened source studies prices or returns of Treasury funds after 3 p.m.** (UNVERIFIED as a negative).
2. **The London gold price-setting leaked before reform, measured on GLD itself.** In the old PM fixing, volume and volatility jumped right after the fixing started; trades in its first minutes predicted the fix direction, sometimes with over 90% accuracy; informed traders earned significant returns in the first 4 minutes; nothing happened after publication (Caminschi and Heaney 2014). The fixing was replaced by an electronic auction in March 2015 (search summary), so **all of the lab's GLD minute data (from 2016) come after the reform**, and I found no post-reform test.
3. **Month-end currency hedging moves exchange rates before the 4 p.m. London fix (11 a.m. New York, usually), with a sign set by the month's equity returns** (Melvin and Prins 2015). EFA and EEM are unhedged, so their dollar prices carry these currency moves. No study tests the ETFs; that they would show it is my inference.
4. **Funds that hold nearly the same thing:** for same-index twins the earlier note's verdict stands (DEAD without co-location). Among the lab's 21, the overlapping pairs (QQQ with XLK; SPY with a basket of the nine sector SPDRs; LQD with IEF) have **no published relative-value test** that I found, and a long-only account can hold only one leg.

---

## Per-topic entries

### 1. The 3 p.m. and 4 p.m. Treasury "close" and Treasury funds after it

- **Dyer, Fleming, Shachar (22 Sept 2026), "Treasury Trading at the Close"**, Federal Reserve Bank of New York, *Liberty Street Economics* (Fed staff blog, not peer-reviewed). Opened the [post](https://libertystreeteconomics.newyorkfed.org/?p=45552), read in full.
  - "Unlike the equity market, the Treasury market is over-the-counter and has no exchange-mandated closing time." Index providers choose their own closing-price times.
  - **3 p.m. was the historical standard**, partly because open-outcry Treasury futures trading ended at 3 p.m. and to give lead time before mutual funds' 4 p.m. NAVs.
  - **On 14 January 2021 Bloomberg moved the strike time of its US dollar indexes from 3 p.m. to 4 p.m.**
  - Share of daily interdealer volume (on-the-run notes and bonds, BrokerTec), 10-minute windows: around 3 p.m., 2.3% (2016) to 3.4% (2020), then plunged after the change; around 4 p.m., 2.5% (2021) to 3.5% (2025). Month-end days: around 3 p.m., 8.1% (2016) to 12.1% (2020); around 4 p.m., 11.6% (2021) to 20.4% (2025). On 2025 month-end days the 3:45-4:15 p.m. half-hour carried more than a quarter of the day's volume, about half of it between 3:55 and 4:00.
  - **No price or return analysis.** Conclusion: "index pricing conventions materially shape when Treasury trading occurs."
- **Fund NAV times (PRACTITIONER, search summary, UNVERIFIED):** several ProShares bond ETFs list a 3:00 p.m. NAV calculation time. I did not confirm the NAV strike times of TLT, IEF, SHY, LQD or HYG.
- **Mechanism a draft could state:** index-tracking managers concentrate trades at the index strike time, so any price pressure from that concentration would sit at 3 p.m. before 14 January 2021 and at 4 p.m. after. The literature documents the volume shift only.
- **Verdict:** volume concentration at the strike time: **ALIVE** and growing on month-ends. A price effect in Treasury funds after 3 p.m.: **no evidence found**.
- **State variables:** month-end days (much larger concentration); the 2021 strike change (a dated break); growth of index-tracked fixed-income assets (the authors' conjecture).
- **Data:** TLT, IEF, SHY (and LQD, HYG) minute bars since 2016 (have); the early-close calendar (have), since bond-market early closes differ from equity ones. Treasury futures prices would be a download.

### 2. The London gold price-setting and GLD

- **Caminschi, Heaney (2014), "Fixing a Leaky Fixing: Short-Term Market Reactions to the London PM Gold Price Fixing"**, *Journal of Futures Markets* 34(11):1003-1039, doi 10.1002/fut.21636. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/wly/jfutmk/v34y2014i11p1003-1039.html). Abstract only.
  - Instruments: **COMEX GC gold futures and the GLD ETF**. Sample not on the page.
  - Volume and price volatility rise significantly **right after the fixing starts**, well before the result is published. Informed traders earn significant return advantages **in the 4 minutes after the start**. Trades in the opening minutes predict the direction of the fixing price, in some cases with **over 90% accuracy**. **No significant price impact or return after the result is published.**
  - **Mechanism:** information from the private fixing call leaked into public markets.
  - **Critique (search summary, UNVERIFIED):** an LBMA *Alchemist* article (Fertig) argues the findings are not proof of manipulation and that the pattern was absent at the morning fixing.
- **Reform (search summary, UNVERIFIED):** the ICE Benchmark Administration's LBMA Gold Price replaced the London fixing in March 2015. GLD's sponsor says the trust has valued its gold at the **LBMA Gold Price PM** since 20 March 2015 and that the NAV is set between 10:30 a.m. and 12:00 p.m. New York time (sponsor pages via search; not opened).
- **Timing (my arithmetic):** the PM price is set at 3 p.m. London, which is 10 a.m. New York most of the year and 11 a.m. in the spring and autumn weeks when the clocks are out of step.
- **Verdict: WEAKENED.** The leak was documented under the old telephone fixing; the 2015 auction changed the process, and no post-reform test was found. The lab's GLD minute data are all post-reform.
- **State variables:** the fixing format (pre- or post-2015); the daylight-saving mismatch weeks (shift the window by an hour).
- **Data:** GLD minute bars since 2016 (have); LBMA Gold Price PM history (download, licensing may apply) to check the auction time and result.

### 3. The month-end 4 p.m. London currency fix and EFA/EEM

- **Melvin, Prins (2015), "Equity hedging and exchange rates at the London 4 p.m. fix"**, *Journal of Financial Markets* 22:50-72, doi 10.1016/j.finmar.2014.11.001. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/finmar/v22y2015icp50-72.html). Abstract only.
  - International equity managers rebalance currency hedges, mostly at the **last fix of the month**. **Equity-market appreciation over the month predicts currency depreciation before the end-of-month fix** (a "hedging channel"). Sample, currencies and sizes are not on the page.
  - **Mechanism:** a foreign equity rally raises the foreign-currency exposure of hedged US investors, who sell more foreign currency at month-end to restore the hedge.
- **Relevance (my inference, untested):** EFA and EEM are priced in dollars and unhedged, so a month-end dollar rise at the fix (about 11 a.m. New York, 12 p.m. in the mismatch weeks) would lower their prices during US hours on the last trading day, and more so after a month of foreign-equity gains.
- **Related (search summary, UNVERIFIED):** a 2015 NYU Stern microstructure paper reports frequent large moves between 3:45 and 4:00 p.m. London at month-ends; an MPRA paper reports larger reversals at month-end fixes than intra-month.
- **Verdict: ALIVE in currencies** (one peer-reviewed paper; no post-publication test opened); **untested on equity ETFs.**
- **State variables:** the month's foreign-equity return (sign and size of the hedge flow); month-end.
- **Data:** EFA and EEM minute bars (have); exchange rates around the fix (download) to confirm the currency leg; the month's foreign return can be taken from EFA/EEM closes.

### 4. Funds that hold nearly the same thing

- **Same-index twins (SPY, IVV, VOO; SPY and ES):** the earlier intraday note found the gaps rare and lasting milliseconds to seconds (Marshall et al. 2013; Budish et al. 2015). Not repeated here; verdict there: **DEAD** for this lab.
- **Pairs among the lab's 21 with heavy overlap, and what I found:**
  - **QQQ and XLK:** large overlap in the biggest technology holdings. No relative-value or lead-lag study found (UNVERIFIED as a negative). The 2024 change to the Select Sector capping rule (scheduled-flows note, B4) altered XLK's weights, so any history before 23 Sept 2024 has a different XLK construction.
  - **SPY and a cap-weighted basket of the nine SPDRs:** the basket misses the sectors that have no fund among the 21 (real estate and communication services, which became separate sectors in later GICS revisions; dates UNVERIFIED here), so the two do not hold the same thing after those revisions. No study found.
  - **LQD and IEF:** LQD is roughly an intermediate-duration Treasury position plus investment-grade credit, so LQD minus IEF behaves like a credit-spread return. The ETF-level evidence is the CXO HYG/LQD-SPY test (lead-lag note), not a twin test.
- **The peer-group idea:** Petajisto (2017, earlier file) measures a fund's mispricing against similar funds' prices rather than its NAV, which works with price data only. It is the one published method that fits these pairs; it is long-short in the paper.
- **Verdict:** overlap pairs among the 21 funds: **no evidence either way** (untested). Long-only means only the cheaper leg can be held, which is not the strategy any paper tested.
- **Data:** daily and minute closes of the pairs (have); holdings histories (download) to measure overlap over time.

### 5. Also relevant, covered in the lead-lag note

- **Overnight returns of industry ETFs as a sentiment signal** for next-day index futures and VIX futures (Lee, Liao and Lee 2022, *Journal of Futures Markets*): computable from the nine SPDRs' daily opens and closes. Verdict there: CONTESTED.

---

## Conflicting findings

- Gold fixing: Caminschi-Heaney (information leaks, profitable trading) against the LBMA critique (not proof of manipulation; absent at the morning fixing).

## Could not verify

- NAV strike times for TLT, IEF, SHY, LQD, HYG and GLD (sponsor pages not opened).
- The 2015 gold-price reform date and GLD's use of the LBMA Gold Price PM (search summaries of sponsor and press pages).
- Caminschi-Heaney sample period; Melvin-Prins sample and sizes.
- GICS revision dates for real estate and communication services.
