# Settlement and roll calendars: VIX settlement Wednesdays (the SPX opening print), the quarterly equity-futures roll, Treasury-futures rolls, and documented flows at those times

_Compiled 2026-11-29 by the literature scout for slate 3 of the lab. Sources were opened by the agent unless an item is marked UNVERIFIED or (excerpt). These are leads, not recommendations. Re-open a source before relying on it, and add newer evidence below with a date. I did not open `research/reports/`, `research/audits/` or any backtest or price file._

**What I could read.** No PDF rendered in this session, so **no full texts**. "Opened" means an HTML abstract or landing page loaded. **(excerpt)** means a search-engine excerpt only, UNVERIFIED. **PRACTITIONER** marks exchange, vendor or blog material.

**Already covered and not repeated:** the third-Friday morning settlement of SPX monthly options (Baltussen-Terstegge-Whelan, "Derivative Payoff Bias"), pinning, dealer gamma and 0DTE (2026-11-29-options-pinning-and-dealer-gamma.md); OPEX week (2026-11-21 note); the February 2018 VIX-ETP feedback at the close (2026-11-28-index-reversal-and-price-bands.md). OPEX week and the expiration morning are already tested and rejected by the lab.

---

## 1. Timing reference

| Event | Date and time rule found | What is set at that time | Source status |
|---|---|---|---|
| VIX futures (VX) and VIX options final settlement | The **Wednesday 30 days before the third Friday of the following calendar month**, the standard SPX expiration that month. Example: VIX derivatives expiring **21 Nov 2018** settled on SPX options expiring **21 Dec 2018**. If that Wednesday, or the Friday 30 days later, is a Cboe Options holiday, the date is adjusted (rule text cut off in the excerpt) | A **Special Opening Quotation (SOQ)** of the VIX, computed from the **opening prices** of the SPX options that expire 30 days later, at the SPX options open that Wednesday morning | Cboe VIX fact sheet and Cboe circular RG18-015 (excerpt); CFTC rule filing (excerpt). The Cboe FAQ and specification pages loaded without the rule text |
| Last trade in expiring VX futures | **9:00 a.m.** on settlement day per the Cboe FAQ (excerpt). A 2020 CFTC filing says 8:00 a.m. That may be Central versus Eastern time (**my inference, UNVERIFIED**) | — | Excerpt |
| E-mini S&P 500 and other CME equity-index futures roll | Quarterly contracts expire on the third Friday of Mar/Jun/Sep/Dec. CME's published **roll date is the Monday before the third Friday** (e.g., Monday 15 Jun 2026 for the 19 Jun 2026 expiry). Volume moves to the next contract first and open interest follows over the days before expiry. Practitioners put the crossover about a week before expiry | Nothing is fixed at a single print. The roll trades as a calendar spread (deferred minus front) | CME roll-dates page (timed out; excerpt) and investinglive (excerpt); CME Quarterly Roll Analyzer guide (excerpt): data populate from the Monday three weeks before expiry |
| Treasury futures roll (relevant to IEF, TLT) | Delivery months Mar/Jun/Sep/Dec. For 5-year note futures the delivery window runs from the first business day of the delivery month to the third business day of the next month (excerpt). The roll trades in the days before the delivery month (exact days UNVERIFIED here) | Calendar spread | CME and Dallas Fed (excerpt) |

---

## 2. Paper records

### A. VIX settlement Wednesdays

**A1. Griffin, J. M. and A. Shams (2018), "Manipulation in the VIX?"** *Review of Financial Studies* 31(4):1377–1417, peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v31y2018i4p1377-1417..html) (opened). Received 28 Nov 2015, accepted 19 Jun 2017.
- **Question:** is trading at the VIX settlement consistent with hedging, liquidity, or manipulation?
- **Finding (abstract):** at settlement time, volume spikes in SPX options, but **only in the out-of-the-money options used to calculate the VIX**, and more in options with a higher, discontinuous influence on the index. Tests on puts against calls, on open interest around settlement, and on a European volatility contract settled differently are inconsistent with hedging or coordinated liquidity trading and consistent with manipulation. **Large, temporary price deviations** occur at settlement, so settlement design matters.
- **Size (excerpt, ScienceDaily quoting Shams):** the VIX settlement moved about **31 bp** on average under the most conservative measure.
- **Return measure and costs:** option prices and VIX settlement against the regular open; no trading strategy and no costs.
- **Sample:** not on the opened page.
- **Read:** abstract.
- **After the paper (excerpt):** Griffin's Bloomberg column (1 May 2018) says deviations between the settlement and the open price "calculated just seconds later" **increased** after the paper's public release. Cboe disputed the conclusions. Its stated position (excerpt) is that the volume spikes come from traders swapping expiring VIX futures exposure for options.

**A2. Saha, A., B. G. Malkiel and A. Rinaudo (2019), "Has the VIX index been manipulated?"** *Journal of Asset Management* 20(1):1–14, peer-reviewed, doi 10.1057/s41260-018-00102-4. [IDEAS](https://ideas.repec.org/a/pal/assmgt/v20y2019i1d10.1057_s41260-018-00102-4.html) (opened).
- **Method:** a regression of daily VIX moves on variables independent of the index, analysing the prediction errors; separate tests of closing VIX values and settlement prices on expiration days.
- **Finding:** daily VIX moves are explained by fundamentals. Closing values and settlement prices on expiration days reflect normal market forces. The authors **strongly reject** manipulation. An excerpt adds that the number of significant days is what chance alone would produce, and that the results are "not necessarily incongruent" with Griffin-Shams.
- **Read:** abstract.

**A3. Leininger, M. (2024), dissertation, University of Konstanz.** Seen only through a blog excerpt: settlement deviations caused distortions of **$4.7bn** from June 2011 to August 2018. **UNVERIFIED.**

**A4. What this literature does *not* cover:** the S&P 500 level, SPY or futures returns at or around the Wednesday open. Every opened source measures **SPX option prices or the VIX SOQ**, not the index. Cboe notes (excerpt) that traders can replicate expiring SPX option exposure by trading the component stocks at their opening prices. That is a channel to the index, but no source measures it. I found **no peer-reviewed or systematic study** of SPX, ES or SPY returns on VIX settlement mornings. Practitioner posts (a Substack, IBKR Campus, Schaeffer's on a November 2015 settlement) are anecdotes (excerpt).

**A5. Cross-reference: third-Friday SPX settlement** (options-pinning note). Baltussen, Terstegge and Whelan find an upward drift into the third-Friday SOQ that reverts after it, over 2003–2021. An excerpt in this run adds that the **pre-2003 sample shows no such effect**, which they attribute to the rise of an active but thin overnight futures market. That is a different settlement (the monthly SPX SOQ, already tested by the lab as "expiration morning"), not the VIX Wednesday.

### B. Quarterly equity-futures roll

**B1. Hazelkorn, T. M., T. J. Moskowitz and K. Vasudevan (2023), "Beyond Basis Basics: Liquidity Demand and Deviations from the Law of One Price."** *Journal of Finance* 78(1):301–345, peer-reviewed; NBER w26773 (Feb 2020, rev. Aug 2020). [NBER](https://www.nber.org/papers/w26773) (opened).
- **Question:** why do equity-index futures trade away from spot?
- **Data:** global equity-index futures (sample years not on the page).
- **Finding:** the futures-spot basis reflects **liquidity demand for equity exposure**. Bases co-move with dealer and investor futures positions, are positively correlated with contemporaneous spot and futures returns, and **negatively predict futures and spot returns**. The compensation for meeting that demand is about **5–6% a year**.
- **Horizon and t-statistics:** not on the page.
- **Read:** abstract.
- **Relevance:** the documented predictor is the *basis level*, not the roll calendar. It needs futures prices, which the lab does not have.

**B2. CME Group research on roll financing (PRACTITIONER).** The 2026 commentary "Funding the US equity market to new heights" timed out when fetched (excerpt only): the **June 2026 roll was the richest since at least 2007**, implying financing **81 bp over 3-month SOFR**, and financing typically richens into year-end, when balance-sheet capacity is tight. A 2025 CME piece (excerpt) splits roll cost into the SOFR forward curve, a convenience yield and an equity repo premium. Implied E-mini roll costs track the option box rate (89% correlation) more than SOFR forwards (57%).

**B3. No study found** of returns in the cash index, SPY, QQQ, IWM or DIA during the roll week or on the roll Monday. A Montréal Exchange guide (PRACTITIONER, Canadian index futures, excerpt) says positioning drives the roll's price action, meaning the calendar spread, not the index.

### C. Treasury-futures roll

**C1. CME / Quantitative Brokers, "A descriptive study of US Treasury rolls" (Aug 2018). PRACTITIONER.** PDF not rendered (excerpt): the **calendar spread falls during the ten days of the roll period**. It covers the futures spread, not cash Treasuries or ETFs.

**C2. No study found** of IEF or TLT returns around Treasury-futures roll or delivery dates.

---

## 3. Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication | Fund launched |
|---|---|---|---|---|
| Distortion of VIX settlement in SPX options | Not on page (A1) | Deviations rose after the 2017 release (Griffin, excerpt) | Rebutted with data from 2008 (A2); lawsuits followed (A2 abstract) | None found |
| Index return on VIX Wednesday mornings | No study | — | — | None |
| Futures basis predicts returns | Not on page (B1) | — | Published 2023; no re-test found | None found |
| Roll-week index returns | No study | — | — | None |
| Treasury-futures roll spread | Vendor sample, 2018 (C1) | — | — | — |

## 4. Conflicting findings

- **VIX settlement:** Griffin-Shams (RFS) find patterns consistent with manipulation and large temporary deviations. Saha-Malkiel-Rinaudo (JAM) find fundamentals explain the VIX and reject manipulation. Cboe attributes the volume to hedge replacement. Both sides study option prices and the VIX, not the S&P 500 level.
- **Roll date convention:** CME's published Monday before the third Friday against practitioners' "about a week before expiry" for the volume crossover. These describe different things (a convention against observed volume).

## 5. Verdicts (one line each)

- **Distortion of the VIX settlement print (SPX options and the VIX SOQ): CONTESTED.** One peer-reviewed paper for, one peer-reviewed rebuttal against, the exchange disputes it, and the deviations reportedly grew after publication.
- **Any SPY or S&P 500 price effect on VIX settlement Wednesday mornings: CONTESTED, because untested.** No study found. The documented distortions sit in OTM option prices, which the lab's funds do not hold.
- **Quarterly equity-futures roll as a price event in the cash index or ETFs: CONTESTED, because untested.** No study found. What is documented is roll *financing* (vendor) and the basis predicting returns (peer-reviewed), and both need futures data.
- **Treasury-futures roll and IEF/TLT: CONTESTED, because untested.** Only a vendor study of the calendar spread exists.

## 6. State variables named by the literature

- **VIX settlement:** the size of expiring VIX derivative positions; how far OTM the SPX options in the VIX strip sit and how discontinuous their weight is (A1); pre-open liquidity in SPX options; the settlement procedure itself (Griffin-Shams: "design matters").
- **Roll and basis:** balance-sheet constraints at quarter-end and year-end (CME); leverage demand by hedge funds and institutions against dealer positions (B1); the box rate and repo premium (CME).
- **Third-Friday analogue:** whether an active thin overnight futures market exists (pre-2003 no effect, excerpt).

## 7. Data each idea would need

- **Calendars the lab can compute itself:**
  - VIX settlement Wednesdays: take the third Friday of the following month from the lab's option-expiration calendar and subtract 30 days. Holiday exceptions (that Wednesday or that Friday a Cboe holiday) need Cboe's rule text or its expiration list. VIX futures and options did not exist in the early years of the lab's 1993 history, so take the first settlement date from Cboe's records (start year UNVERIFIED here).
  - Equity roll Mondays: the Monday before the third Friday of Mar/Jun/Sep/Dec (convention date only).
  - Treasury-futures roll window: approximate only; the exact first notice and delivery days need CME's calendar.
- **Lab data:** SPY, QQQ and IWM minute bars from 2016 cover the Wednesday open (the regular session open) and the roll weeks. Daily VIX covers the close, **not** the settlement print.
- **Downloads needed:**
  - Cboe VIX settlement values (the SOQ, published by Cboe as the VRO) and the expiration list.
  - E-mini S&P 500 front and deferred prices for the basis and calendar spread (CME or a vendor).
  - VIX futures open interest (Cboe).
  - CFTC Commitments of Traders for positioning (free download).
