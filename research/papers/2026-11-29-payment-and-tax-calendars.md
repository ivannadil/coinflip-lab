# Payment and tax calendars as forced flows: Social Security Wednesdays, paydays and the 1st and 15th, 401(k) contributions, estimated-tax and April tax dates, corporate tax dates and the Treasury General Account, month-end institutional cash needs, Treasury coupon and principal dates

_Compiled 2026-11-29 by the literature scout for slate 3 of the lab. Sources were opened by the agent unless an item is marked UNVERIFIED or (excerpt). These are leads for the mechanism analyst, not recommendations. Re-open a source before relying on it, and add newer evidence below the original notes with a date. I did not open `research/reports/`, `research/audits/` or any backtest or price file._

**What I could read.** No PDF rendered in this session (the PDF reader is not installed here), so I read **no full texts**. "Opened" means I loaded an HTML abstract, landing page or official page. **(excerpt)** means a search-engine excerpt only, which is UNVERIFIED. **PRACTITIONER** marks firm, vendor or blog material.

**Already covered and not repeated** (see those files): the turn of the month, Etula et al. as its mechanism, and the T+1 shift in Nathan-Suominen-Tasa (2026-11-21 calendar note); Harvey-Mazzoleni-Melone month-end rebalancing and Hartley-Schwarz month-end Treasuries (same note; both tested and rejected by the lab); Carnes-Krupa-Green on extra-paycheck months, Choi-Hong-Lou-Mukherjee on retirement accounts, the "payday-effect" website, and Hartzmark-Solomon's dividend-payment price pressure (2026-11-29-scheduled-flows.md, sections E and F3). Below are only the additions.

---

## 1. Timing reference

| Flow | Date rule found | Lab funds a source links to it | Size per event | Source status |
|---|---|---|---|---|
| Social Security recurring benefits | Since June 1997: **2nd, 3rd or 4th Wednesday** of the month by the beneficiary's birth date (1st–10th, 11th–20th, 21st–31st). Beneficiaries from before May 1997, and those who also get SSI, are paid on the **3rd**. A payment date on a weekend or federal holiday moves to the **preceding business day**. | **None.** No source ties these dates to any security price | About **$139.7bn of benefits a month** to about 71.8m beneficiaries (October 2026). The split across the 3rd and the three Wednesdays was not found | SSA "Paying Monthly Benefits" and SSA blog (excerpt). The Fed's FEDS Note (Huther et al. 2019, opened) confirms payments "on most Wednesdays". The SSA snapshot page returned 403 (excerpt). SSI's own date (often said to be the 1st) is UNVERIFIED here |
| Semi-monthly paydays | 15th and last day of the month. Ma-Pratt assume pay on the 15th and retirement money invested on the **16th** | S&P 500 (SPY) | — | Quantpedia page (opened, secondary) |
| Biweekly and weekly paydays | Fridays. "Extra-paycheck" months have three biweekly or five weekly paydays | Retail mutual funds (fund flows, not index returns) | 55–68 bp annualized abnormal inflow (earlier note) | Earlier note E2 |
| 401(k) contributions | Follow payroll | Stocks heavily held by retirement funds (mid-month) | — | Earlier note E1 (excerpt) |
| Individual estimated tax | **15 Apr, 15 Jun, 15 Sep, 15 Jan**; a weekend or holiday date moves to the **next** business day | None linked by a peer-reviewed source | — | Treasury regulation and tax-firm pages (excerpt) |
| Individual filing deadline | **15 April** (same roll rule). Pandemic-era postponements in 2020 and 2021 are UNVERIFIED here and must be checked | S&P 500 (practitioner claims only) | The Treasury's cash balance rose about **$145bn** in one day around the 15 Apr 2026 deadline, its largest one-day rise since the September quarterly tax date | Bloomberg, 16 Apr 2026 (excerpt; paywalled) |
| Corporate estimated tax, calendar-year firms | **15 Apr, 15 Jun, 15 Sep, 15 Dec** (fiscal-year firms: the 15th of the 4th, 6th, 9th and 12th months); next business day if a weekend or holiday | Money markets (repo, fed funds), not the lab's funds | 16 Sep 2019 (tax date plus $54bn coupon settlement): reserves fell about **$120bn over two business days** | 26 CFR 1.6655-1 and PwC (excerpt); FEDS Note Feb 2020 (opened) |
| Month-end institutional payments ("dash for cash") | Selling into about **T−4** before the last business day (T−3 in the 2014 draft, when settlement was T+3), buying back in the first days of the month; the day is set by the settlement lag | Stocks and bonds | Institutions lose about **$30bn a year** by timing (slides, excerpt) | Already tested by the lab as the turn of the month |
| Treasury coupon and principal dates | Issue (settlement) dates: **2-, 5- and 7-year notes: end of month; 3-year: 15th; 10- and 30-year: 15th; TIPS: last business day; 2-year FRN: end of month**. Notes pay interest every six months, so coupon dates fall on the issue-date anniversaries (**my inference**; confirm on each security's terms). The 20-year row of the opened table was garbled; confirm it | TLT, IEF, SHY by maturity range | Not found | TreasuryDirect "Table of Treasury Securities" (opened) |
| Index reinvestment of coupons | Under the ICE Treasury index rules, coupon and principal cash **earns nothing intra-month and is reinvested pro rata at the month-end rebalance** (last calendar day of the month) | TLT, IEF and SHY track ICE indexes (switched from Barclays around 31 Mar–1 Apr 2016) | — | ICE Core and GATS methodology PDFs (excerpt); BlackRock and ETF.com via search (excerpt) |

---

## 2. Paper records

### A. Month-end institutional cash needs (context only; the turn of the month is already tested)

**A1. Etula, E., K. Rinne, M. Suominen and L. Vaittinen (2020), "Dash for Cash: Monthly Market Impact of Institutional Liquidity Needs."** *Review of Financial Studies* 33(1):75–111, peer-reviewed, doi 10.1093/rfs/hhz054. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v33y2020i1p75-111..html) (opened); open-access copy at [Aalto](https://acris.aalto.fi/ws/portalfiles/portal/40965155/hhz054.pdf) (did not render).
- **Question:** does the monthly payment cycle create systematic price patterns?
- **Finding (abstract):** it does, in liquid markets around the globe. The costs of debt and equity capital rise temporarily around month-end cash-need dates, and institutions help create the pattern. Many investors, including mutual funds, suffer from liquidity-related trading.
- **(excerpt, slides):** a strong market-level reversal at **T−4** in stocks and bonds. The shorter settlement in Treasuries lets the selling happen around T−4. Checkable deposits rise and savings deposits fall a few days before month-end. Institutions lose about $30bn a year to the timing.
- **2014 working paper** (Rinne, Suominen, Vaittinen, "Dash for Cash: Month-End Liquidity Needs and the Predictability of Stock Returns"; [summary page](https://hedgefundalpha.com/strategies/stock-returns-month-end-liquidity-needs/), opened, secondary). Since 1926, holding the S&P 500 only seven business days a month captured almost the whole market return with 40% lower volatility. Since 1987 all of the positive equity return accrued in those seven days. The reversals around T−3 (then the last settlement day) are stronger where mutual-fund ownership is large, and grew as fund ownership grew.
- **Costs:** not on the pages I opened. **t-statistics:** not on the pages.
- **Read:** abstract and a secondary summary.
- **Material for the lab:** nothing new beyond the tested turn-of-month idea. What matters for slate 3 is the mechanism: **payment dates plus the settlement lag set the selling day**.

**A2. Ogden, J. P. (1990), "Turn-of-Month Evaluations of Liquid Profits and Stock Returns: A Common Explanation for the Monthly and January Effects."** *Journal of Finance* 45(4):1259–1272, peer-reviewed. **UNVERIFIED**: I saw only the [IDEAS](https://ideas.repec.org/a/bla/jfinan/v45y1990i4p1259-72.html) listing in search results and did not open it.
- **(excerpt)** The standardized timing of US payments at each month's turn induces a surge in stock returns; index returns for 1969–86 support this.

**A3. Burnett, J. (2017), "Liquidity and investor confidence in the turn-of-the-month regularity."** *Applied Economics Letters* 24(4):273–278, peer-reviewed, doi 10.1080/13504851.2016.1184218. **UNVERIFIED** (search listing only).
- **(excerpt)** The turn-of-month return needs both the payment-date liquidity and investors' willingness to invest it. When confidence is low the regularity is absent, because investors park the cash.

### B. Social Security Wednesdays and other government payments

**B1. No study found** linking Social Security payment dates (the 3rd, or the 2nd, 3rd and 4th Wednesdays) to stock, bond or fund returns, volume or flows. I searched for Social Security payments with stock returns, retail trading and brokerage deposits. The closest work concerns consumption and payday-loan use by payment week (Boston College CRR, excerpt), not markets.

**B2. Greenwood, R., T. Laarits, J. Wurgler (and T. Ramadorai, per IDEAS) (2023), "Stock Market Stimulus."** *Review of Financial Studies* 36(10):4082–4112, peer-reviewed, doi 10.1093/rfs/hhad025. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v36y2023i10p4082-4112..html) (opened). **The author list conflicts:** IDEAS lists Ramadorai as a fourth author; the Harvard DASH record lists three.
- **Question:** did direct government payments on known dates move stock prices?
- **Data:** three rounds of US stimulus checks (2020–21) and one round of Hong Kong direct payments.
- **Finding (abstract):** the first two US rounds raised retail buying and the share prices of retail-dominated portfolios. The Hong Kong payments raised turnover and share prices on the whole exchange. The authors cannot rule out that the price effects were permanent.
- **Numbers (HBS summary, excerpt):** about $100bn of the $814bn disbursed reached the stock market; retail-driven portfolios earned 5–7% abnormal returns within a few days of the first and second rounds. Another excerpt cites aggregate retail volume up 2.05% on relief-check days.
- **Limits:** one-off payments in an unusual year; the effect is in retail-heavy stocks, not index funds.
- **Read:** abstract only.
- **Relevance:** the only peer-reviewed evidence I found that payments landing on known dates move prices. Social Security goes to retirees every month and is mostly spent, so carrying the result over is an inference, not a finding.

### C. Paydays and the 15th–16th

**C1. Ma, A. and W. R. Pratt, "Payday Anomaly: The Market Impact of Semi-Monthly Pay Periods."** SSRN 3257064 (2017 or 2018; sources differ), **working paper, not peer-reviewed**. SSRN returned 403. Read through the [Quantpedia page](https://quantpedia.com/strategies/payday-anomaly) (opened, secondary); Alpha Architect's January 2019 follow-up returned 403 (excerpt only).
- **Question:** do semi-monthly paychecks create a mid-month return?
- **Data:** S&P 500 daily returns by calendar day, from the 1950s (Panel A) and the 1980s (Panel B) to the 2010s.
- **Finding:** the **16th** beats every calendar day except the 1st and 2nd (also called "the 3rd best day"). **t = 2.62** (1950s–2010s) and **t = 3.07** (1980s–2010s) for the 16th against other days. Quantpedia shows 0.214% (units unclear, probably per month of 16th-days) and Sharpe 0.6. Alpha Architect (excerpt), 1950–2018: the 16th averaged **+0.14% a day**.
- **Costs:** not reported.
- **Mechanism claimed:** pay on the 15th, retirement contributions reach institutions at the end of that day, invested on the 16th.
- **Decay, stated by the authors:** the 16th rose in rank through the 2000s and was **less prominent in the 2010s**. They attribute this to employers moving to biweekly pay.
- **Read:** secondary pages only.

**C2. Choi, D., C. Y. Hong, D. Lou and A. Mukherjee, "Price Pressure and the Turn-of-the-month Effect: Evidence from Retirement Accounts."** ASSA 2022 working paper (December 2021 draft). The [AEA page](http://www.aeaweb.org/conference/2022/preliminary/paper/iQikdBKZ) served a PDF that did not render. Authors confirmed via the HKUST portal in the earlier note.
- **(excerpt)** Stocks heavily held by retirement funds with large month-end inflows show **no** stronger turn-of-month effect, but **higher mid-month returns**. Target-date fund evidence supports both results.
- **UNVERIFIED** beyond the excerpt.

### D. Tax dates

**D1. Cataldo, A. J. (1996), "Tax payment-based liquidity effects: using historical evidence of a tax-based January effect to investigate a new seasonal."** Doctoral dissertation, Virginia Tech, **not peer-reviewed**. [VTechWorks](https://vtechworks.lib.vt.edu/items/25b99f78-0db1-4d93-8438-bf1c249fcddd) (opened).
- **Data:** daily DJIA 1897–1928 around the introduction of withholding and of quarterly and estimated tax payments; DJIA and S&P 500 for 1918 and 1930–1994 around changes in estimated-tax dates.
- **Finding:** evidence for a tax payment-based liquidity effect in both 1897–1928 and 1930–1989, which appears to persist around the 15 April combined filing and estimated-payment date. No magnitudes on the page.
- **Read:** abstract.

**D2. PRACTITIONER claims on the April tax day (excerpts, UNVERIFIED).**
- From 2000 to 2016 the S&P 500 fell 0.2% on average in the two weeks before tax day (Investing.com/Benzinga). Bankrate, using the same window, calls the April effect small.
- One article calls 15 April the worst average day of the year for the S&P 500.
- A 2026 Yahoo Finance piece citing Barclays: the S&P 500 gained **0.83%** on average from 15 April to month-end since 2006.
- None gives a test statistic. The pre-deadline weakness and post-deadline strength claims are not from the same source.

**D3. Anbil, S., A. Anderson and Z. Senyuz (27 Feb 2020), "What Happened in Money Markets in September 2019?"** FEDS Notes, Federal Reserve Board, not peer-reviewed. [Page](https://www.federalreserve.gov/econres/notes/feds-notes/what-happened-in-money-markets-in-september-2019-20200227.html) (opened).
- On **16 Sep 2019** quarterly corporate tax payments were withdrawn from bank and money-fund accounts and **$54bn** of coupon securities settled. Reserves fell about **$120bn over two business days**, to $1.34tn.
- SOFR was 2.43% on 16 Sep (**+13 bp**) and above **5%** on 17 Sep; the effective fed funds rate broke the top of its range on 17 Sep.
- No dollar figure for the tax payments. The note is about money markets, not stock or bond-fund returns.

**D4. Huther, J., L. Pettit and M. Wilkinson (16 Dec 2019), "Fiscal Flow Volatility and Reserves."** FEDS Notes. [Page](https://www.federalreserve.gov/econres/notes/feds-notes/fiscal-flow-volatility-and-reserves-20191216.html) (opened).
- Corporate and non-withheld taxes are paid roughly quarterly; withheld taxes follow paycheck dates; Social Security payments go out on most Wednesdays.
- Average absolute **weekly** change in the Treasury General Account (TGA): **$1bn (2003–07), $24bn (2010–Feb 2018), $35bn (Mar 2018–Sep 2019)**. Weekly reserve changes: $5bn, $45bn, $40bn.
- A dollar of tax paid removes a dollar of reserves. The drains coincided with money-market rate volatility.
- **Read:** full HTML note.

**D5. Philadelphia Fed Working Paper 26-48 (2026), on the TGA and the Fed's balance sheet.** Not opened (excerpt): post-COVID TGA changes are mostly higher target balances once debt-ceiling measures are accounted for. **UNVERIFIED.**

**D6. TGA and stock returns: no peer-reviewed or central-bank study found.** The "net liquidity" link from TGA swings to equity prices appears only in market commentary in what I searched.

### E. Treasury coupon and principal payments and reinvestment

**E1. No study found** of price pressure in Treasuries or Treasury ETFs around coupon or principal payment dates (the 15th and month-end). Searches for coupon reinvestment and price pressure turned up only work on preferred habitats and STRIPS.

**E2. Index rules move the reinvestment to month-end** (ICE Core and GATS methodologies, excerpt): coupon and principal cash "earns no reinvestment return during the month" and is removed at month-end, "reinvested pro rata across the entire Index". So an index tracker following the rule reinvests coupons in the **month-end** rebalance, the window the lab has already tested through Hartley-Schwarz. The ETF itself receives the cash on the payment date. What the fund manager does with it in between is not in any source I found.

**E3. Analogue already in the files:** Hartzmark and Solomon (AER 2025) find market-wide price pressure on dividend **payment** days from reinvestment (scheduled-flows note, F3). No bond-coupon version was found.

---

## 3. Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication | Fund launched |
|---|---|---|---|---|
| Month-end dash for cash | 1926–2010s (A1) | Index-level turn of month gone since 2001 (2026-11-21 note) | T+1 moved stock-level selling from τ−4 to τ−3 after May 2024 (2026-11-21 note) | None found |
| Social Security Wednesdays | No study | — | — | None found |
| Government cash transfers (stimulus) | 2020–21 (B2) | One-off events | — | None |
| 16th-of-month payday | 1950s–2010s (C1) | Less prominent in the 2010s, by the authors' own account | Never peer-reviewed; no independent re-test | None found |
| Mid-month retirement flows | Not on page (C2) | — | Unpublished | None |
| April tax day and estimated-tax dates | 1897–1989 (D1) | Practitioner figures for 2000–2016 and 2006–2026 point in different directions | — | None found |
| Corporate tax dates and the TGA | Money markets, 1995–2019 (D3, D4) | Rate spikes since 2019 have been met by Fed operations (not checked in this run) | — | — |
| Coupon reinvestment on payment dates | No study | — | — | — |

## 4. Conflicting findings

- **Turn of month or mid-month:** the payment-cycle papers (A1, A2) put buying at the turn of the month; the retirement-account paper (C2) finds retirement-held stocks earn more mid-month instead; Ma-Pratt put a separate peak on the 16th.
- **April tax day:** one practitioner set reports weakness before the deadline, another strength after it. The only academic source is a 1996 dissertation.
- **Settlement-day selling:** T−3 in the 2014 draft, T−4 in the 2020 RFS version, τ−3 after T+1 in 2024 (2026-11-21 note). The day depends on the settlement lag in force.
- **"Stock Market Stimulus" author list:** four authors on IDEAS, three on Harvard DASH.

## 5. Verdicts (one line each)

- **Social Security payment Wednesdays and the 3rd: CONTESTED, because untested.** I found no study of any market effect. The only related evidence is one-off stimulus checks moving retail-heavy stocks.
- **Semi-monthly payday (16th): CONTESTED.** One unrefereed paper (t about 3) that reports its own fading in the 2010s, with no independent test.
- **Mid-month retirement (401(k)) flows: CONTESTED.** One unpublished paper, read only in an excerpt.
- **Extra-paycheck months: ALIVE in fund flows** (peer-reviewed, earlier note), untested in index returns.
- **April tax day and quarterly estimated-tax dates in stock returns: CONTESTED.** A 1996 dissertation plus practitioner numbers that disagree.
- **Corporate tax dates and TGA drains: ALIVE in money markets** (reserves and overnight rates, Fed notes), **untested in the lab's funds.**
- **Month-end dash for cash: WEAKENED at index level** (turn of month already tested and rejected; nothing new found).
- **Coupon and principal reinvestment on payment dates: CONTESTED, because untested.** The tracked index rule moves reinvestment to month-end, a window the lab has already tested.

## 6. State variables named by the literature

- **Settlement lag:** T+3, then T+2 (date UNVERIFIED here), then T+1 from May 2024. It sets the selling day before month-end (A1; 2026-11-21 note).
- **Investor confidence:** with low confidence the turn-of-month regularity disappears (A3).
- **Retail share and payment size:** retail-heavy stocks respond to cash transfers (B2). The number of paydays in a month matters for fund flows (earlier note).
- **Pay-schedule mix:** the move from semi-monthly to biweekly pay is said to weaken the 16th (C1).
- **Reserve scarcity and Treasury net issuance:** they amplify tax-date drains (D3, D4).
- **Size of tax receipts and debt-ceiling episodes:** they drive TGA swings (D4, D5; BNY note excerpt: high-receipt years drain more reserves).
- **Mutual-fund ownership:** stronger month-end reversals (A1, 2014 draft).

## 7. Data each idea would need

- **Calendars the lab can compute itself from its trading calendar:**
  - Social Security dates: the 2nd, 3rd and 4th Wednesdays and the 3rd of each month, each moved to the **preceding** business day if it falls on a weekend or holiday. These dates exist only from June 1997; before that, every payment was on the 3rd.
  - The 1st, 15th, 16th and last business day of each month; Fridays; counts of three-Friday biweekly months. The biweekly phase is unknowable, so count both phases.
  - Estimated-tax dates (individual 15 Apr/Jun/Sep/Jan; corporate 15 Apr/Jun/Sep/Dec) and 15 April, each moved to the **next** business day. Check by hand for postponed deadlines (2020, 2021; UNVERIFIED here).
  - Treasury issue-date anniversaries (the 15th and month-end) by the rules above. These are approximate until checked against TreasuryDirect.
- **Lab data that can show the money-market channel:** the daily T-bill rate on tax dates (the Fed notes document repo and fed funds; T-bills are not tested there).
- **Downloads needed:**
  - The daily TGA balance and Social Security and tax lines from the Daily Treasury Statement (fiscaldata.treasury.gov), which gives the size per event.
  - Reserves from the Fed's H.4.1 release.
  - Exact coupon and principal amounts by date from TreasuryDirect or the Monthly Statement of the Public Debt.
  - SSA monthly benefit totals (SSA statistical snapshots).
- **Minute bars (since 2016)** cover the intraday path on any of these dates for the 21 funds. No source names a time of day for any of these flows.
