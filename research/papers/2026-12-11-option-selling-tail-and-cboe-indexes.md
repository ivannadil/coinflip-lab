# Option selling with the tail modelled: Cboe benchmark files, put spreads, VIX timing, model inputs

Date: 2026-12-11. Author: literature scout (sprint 2026-12-11).

Topic: what published sources say that would let the lab model the left tail of selling SPY puts. Four parts:
Cboe's strategy-index files and their exact rules; whether a put spread can be built from published series;
evidence on VIX-conditioned and tail-hedged put-writing; and numbers to label the assumptions of a model built
from SPY prices and VIX (VIX vs at-the-money volatility, put skew, bid-ask spreads, the premium in high-VIX states).

## 0. Graveyard check and scope

- `STRATEGY_REGISTRY.md` read. The only option rules are O01 (sell a one-week ATM SPY put at 15:45 on the last
  session of the week, fully cash-secured, buy it back at 15:45 on expiry day) and O02 (each session at 15:45 sell
  an ATM SPY put that expires the next session, buy it back at 15:45 next session). Both are
  `volatility_risk_premium`, FORWARD_TEST, shadow since 2026-12-07, UNPROVEN, judged only forward, no backtest.
  **No option-selling rule has been rejected.** Nearby rejected rules (H006 FOMC when VIX above median; H010,
  H021, H033 expiry or VIX-settlement SPY holds) are not option selling. This is not a re-run of a dead mechanism.
- This note builds on `2026-12-04-options-selling-premium.md` and `2026-12-04-options-trading-costs.md`. It does
  not repeat them. It only adds, verifies or corrects. Section 8 lists what changed.
- Not opened: `research/memory/`, `research/reports/`, any backtest result, any data file (CSV, XLS, XLSX), and the
  progress notes of other agent sessions (they may hold results).

## How to read this note

- **[full text]** = I read the whole document. **[abstract]** = abstract or summary page only. **[page]** = a web
  page read in full. **[excerpt]** = search-result snippet only, so UNVERIFIED.
- **PRACTITIONER** = written by an exchange, fund firm or vendor; not peer reviewed. Cboe lists the options these
  indexes use and licenses the indexes, so it is an interested party.
- **Derived** = my arithmetic on the source's numbers. **Approx., from chart** = read off a bar chart.
- Every Cboe index value before its launch date is a back-test. Cboe's own disclaimer: back-testing "applies the
  methodology in hindsight, does not reflect actual trading". No Cboe index includes trading costs or taxes.

## Words used

- **ATM / OTM**: at the money (strike near the index) / out of the money (for a put, strike below the index).
  "95%" means a strike at 95% of the index, that is 5% OTM.
- **Cash-secured put-write**: sell a put and hold T-bills equal to the strike, so the worst case is fully paid.
- **Put spread** (bull put spread): sell a put at a higher strike and buy a put at a lower strike, same expiry. The
  worst loss is the strike gap minus the premium received. The bought put is the **wing**.
- **Roll**: settle or close the old options and open new ones.
- **SOQ** (Special Opening Quotation): an S&P 500 value built from each stock's first trade on expiration morning.
  It settles AM-settled SPX options. Cboe says it is usually set before 11:00 ET.
- **VWAP / TWAP**: volume-weighted / time-weighted average price over a time window. **Mid**: average of bid and ask.
- **Delta**: how much an option's price moves per point of the index. For a put it is roughly the market's chance
  the put ends in the money. A 25-delta put is OTM; a 50-delta option is about ATM.
- **VIX**: Cboe's 30-day S&P 500 volatility index. It is built from mid prices of a strip of OTM puts and calls,
  each weighted by 1/strike². VIX² is a 30-day variance-swap rate. It is not the ATM implied volatility.
- **IV / RV**: implied volatility (from option prices) / realized volatility (from index moves).
- **VRP** (variance risk premium): implied variance (VIX²) minus expected realized variance. "In dollars" means in
  variance points or premium dollars. "Per unit of risk" means scaled by the size of the risk (for example divided
  by VIX², or as a Sharpe ratio).
- **Skew**: how much higher OTM put IV is than ATM IV. Measures: **90-110 skew** (IV at the 90% strike minus IV at
  110%); **25-delta risk reversal** (IV of the 25-delta put minus the 25-delta call); either one divided by ATM IV
  is "normalized".
- **Spread % of mid**: (ask minus bid) divided by mid.

## Facts for a card (not recommendations)

1. Cboe PUT sells its put at the VWAP of trades from 11:30 to 12:00 ET on the third Friday (no trade: last bid) and
   values it daily at the 4:00 pm mid. O01 and O02 trade at 15:45, with weekly and one-day expiries. PUT is a
   different trade (time of day, expiry, fill rule).
2. WPUT is the only put-write index found that fills at quotes. On AM-settled Fridays it sells at the first bid
   after 9:30. On PM-settled Fridays it buys back at the last ask and sells at the last bid before 4:00 pm.
3. No Cboe "put spread" or "tail-hedged put-write" index was found. Nearest published series: **CLL1M** (by
   put-call parity, close to a cash-secured monthly ATM/95% put spread; derived, section 2.2), BFLY and CNDR (iron
   butterfly and iron condor; call side mixed in; about 10% of the account at risk per month), PPUT and PPUT3M
   (S&P 500 plus a bought 5% or 10% OTM put).
4. History starts (base dates): PUT June 1, 1988 by its methodology (June 30, 1986 in Bondarenko's chart); PPUT,
   CLL and PUTY 1986; BFLY and CNDR June 20, 1986; WPUT January 31, 2006; CLL1M, CLL3M and PPUT3M March 19, 2004.
5. Only VIX-family history files have public CSV URLs on an opened Cboe page. For the strategy indexes the opened
   Cboe page points to paid DataShop. No page states any file size.
6. **Terms flag.** Cboe's methodology PDFs end with a notice: data, values and content "contained herein" may not
   be "stored in a database or retrieval system ... by any automated means" or used "to serve as an input to, any
   artificial intelligence, machine learning, or similar model" without Cboe Global Indices' prior written consent.
   What I read does not say whether the same terms govern the history files. The lab is run by AI agents, so the
   data terms need reading before any download. This is a fact to weigh, not legal advice.
7. PUT plus (PPUT minus S&P 500 total return) is not a clean put spread: different weights, strike rules, cash and
   roll-day exposure (section 2.1).
8. VIX vs ATM IV: practitioner rule "VIX is around 1.1-1.2 times ATM vol"; two Cboe-reported days in August 2024
   give 1.23 and 1.34 (derived). Using VIX as the ATM put's volatility overstates its premium by about that ratio.
9. Skew: 1985-2001 average for about 45-day S&P futures options: 5% OTM put IV about 3.1 vol points above ATM, 10%
   OTM about 6.7 (derived). August 2024 single days were much steeper. Skew in vol points rises with the level of
   volatility; skew divided by ATM vol is roughly flat or falls in crises.
10. Spreads: SPX 1996-2002 median quoted spread for about 45-day puts: ATM 7.2%, 5% OTM 13.9%, 10% OTM 28.6% of mid.
    No opened source gives current one-month SPY or SPX spreads by moneyness.
11. Short-dated IV is usually below one-month IV (Bondarenko). Weekly put-writing collected 1.68 times the monthly
    premium per year in 2006-2018, not the 2.08 that square-root-of-time scaling gives (derived). Scaling VIX down
    to one week or one day by square root of time overstates the premium when the curve slopes up.
12. VIX timing: PUT's raw monthly return rises with VIX at the start of the month (about 0.6% in the lowest fifth
    to 1.1% in the highest, 1990-2018, approx., from chart), but the highest fifth holds the worst months and no
    test statistic is given. **CONTESTED.**
13. VRP when VIX is high: bigger in dollars; not shown to be bigger per unit of risk; after crises, premia stay high
    while volatility falls back. **CONTESTED.**
14. The premium in traded SPX puts fell after about 2012 (Dew-Becker & Giglio 2025, now read in full). **WEAKENED.**

## 1. Cboe benchmark index files

All methodology PDFs below were opened and read in full unless marked. All are PRACTITIONER documents.
Common rules: daily value uses the mid of the last bid and ask before 4:00 pm ET; options are SPX (European,
cash-settled); expiring monthly options settle at the SOQ; "third Friday" means the preceding business day if that
Friday is a holiday.

### 1a. Put-write family

| Index | Position | Strike rule | Roll | Price of new option | Cash | Base date | Launch |
|---|---|---|---|---|---|---|---|
| PUT | short one 1-month SPX put, cash-secured | listed strike "closest to but not greater than" the last S&P 500 value before 11:00 ET | third Friday; old put settles at SOQ | VWAP 11:30-12:00 ET of OPRA trades, excluding late, cancelled and spread trades (OPRA codes A-H and f-t); no trade: last bid before 12:00 | 1- and 3-month T-bills; the number of puts is reset at each roll so the bills cover the strike; 3-month bills bought on March, June, September, December rolls | June 1, 1988 (base 100) | June 20, 2007 |
| PWT | as PUT | as PUT | as PUT | TWAP 11:30-12:00. Text conflicts: section 1.1 says average of "reported bid prices", section 2.2 says "transaction prices"; fallback last bid | as PUT | Jan 3, 2007 (base 1000) | June 15, 2007 |
| PUTCAD | in the PUT document | not recorded | | | | | Aug 15, 2025 |
| WPUT | short one 1-week SPX put | AM-settled roll: first strike at or below the SOQ. PM-settled roll: first strike below the last S&P value before 4:00 | every Friday | AM roll: first bid after 9:30. PM roll: old put bought back at last ask before 4:00, new put sold at last bid before 4:00 | strike in 4-week T-bills | Jan 31, 2006 | Aug 3, 2015 |
| PUTY | short 1-month 2% OTM put | at or below 98% of S&P before 11:00 | third Friday | VWAP 11:30-12:00 | strike in 4-week T-bills | June 30, 1986 | Feb 15, 2019 |
| PUTR / WPTR | Russell 2000 monthly / weekly put-write | not recorded | | | | Jan 31, 2001 / Feb 28, 2011 | Nov 23, 2015 / not recorded |
| PTLT | puts on the TLT bond ETF | not recorded | | last NBBO bid of the day | | Jan 21, 2005 | Mar 31, 2021 |

Methodology sources:
- PUT, PWT, PUTCAD: "Cboe S&P 500 PutWrite Indices Methodology", v3.1, last revised Sept 21, 2026,
  https://cdn.cboe.com/resources/indices/governance/Cboe_SP_500_PutWrite_Indices_Methodology.pdf [full text].
  The PUT index does not update on a roll day until the VWAP window ends. Values before launch follow "the
  methodology in place on the launch date (unless otherwise stated)". The document does not say when the VWAP rule
  began for PUT. Before Aug 9, 2024 the rules were kept in a "legacy format".
- WPUT, PUTY, PUTR, WPTR, PTLT: "Cboe PutWrite Indices Methodology", v3.0, Nov 13, 2026,
  https://cdn.cboe.com/resources/indices/governance/WPUT_Methodology.pdf [full text].

### 1b. Protection, collar and capped structures

| Index | Position | Strike rule | Roll | Price rule | Sizing | Base date | Launch |
|---|---|---|---|---|---|---|---|
| PPUT | long S&P 500 (dividends reinvested) plus one monthly SPX put per index unit | "first available strike below 95%" of S&P before 11:00 | third Friday; old put settles at SOQ | VWAP 11:30-12:00; no trade: last **ask** | no cash; the put's weight is put/(S&P + put) and drifts | June 30, 1986 | Aug 3, 2015 |
| PPUT3M ("Tail Risk Index") | long S&P plus quarterly 10% OTM put | 90% of S&P before 11:00 (closest listed strike above if 90% is not listed) | quarterly third Friday | VWAP 11:30-13:30 | no cash | Mar 19, 2004 | Aug 2, 2021 |
| CLL | long S&P plus long quarterly 95% put plus short monthly 110% call | put 95% or closest below; call 110% or closest above. "Cross-roll": if a new call strike is below the standing put strike, the put is sold and a new 95% put of the same quarter bought | monthly third Friday | VWAP 11:30-12:00; no trade: put at last ask, call at last bid | no cash | June 30, 1986 (assembled June 20, 1986; S&P daily dividends estimated until June 1, 1988) | Sept 4, 2008 |
| CLL1M ("Risk Managed Income") | long S&P plus long monthly 95% put plus short monthly ATM call | put 95% or closest below; call 100% or closest above | monthly third Friday | VWAP 11:30-13:30; same fallbacks | no cash | Mar 19, 2004 | Aug 9, 2021 |
| CLL3M | long S&P plus quarterly 95% put plus quarterly 110% call | as CLL | quarterly | VWAP 11:30-13:30 | no cash | Mar 19, 2004 | Aug 9, 2021 |
| CLLZ | long S&P, buys a monthly 2.5%-5% OTM put spread, sells an OTM call (Cboe 2021 post) | methodology not found: UNVERIFIED | | | | | |
| BFLY | short ATM put and ATM call; long 95% put and 105% call; one unit each | ATM: "first listed strike above" S&P before 11:00; wings: first strike below 95% / above 105% | monthly third Friday; settle at SOQ | **mid of the last quote before 11:00** (not VWAP) | 4-week T-bills equal to 10 times the worst payoff, so the worst monthly loss is about 10% of the account; no interest accrued on roll day | June 20, 1986 | Aug 3, 2015 |
| CNDR | short about 0.20-delta put and call; long about 0.05-delta put and call | deltas by the Black formula, inputs before 11:00 | monthly | mid before 11:00 | as BFLY | June 20, 1986 | Aug 3, 2015 |
| VXTH | long S&P plus VIX calls | methodology URL found, not opened | | | | | |

Methodology sources:
- PPUT, PPUT3M: "Cboe S&P 500 Put Protection Indices Methodology", v1.2, Dec 6, 2026,
  https://cdn.cboe.com/api/global/us_indices/governance/PPUT_Methodology.pdf [full text]. Daily return
  (1+R) = (S + Div + Put) / (S_prev + Put_prev). On a roll day it is the product of three parts: close to SOQ,
  SOQ to the S&P VWAP, VWAP to close.
- CLL, CLL1M, CLL3M: "Cboe Collar Indices Methodology", v1.2, Dec 6, 2026,
  https://cdn.cboe.com/resources/indices/governance/Cboe_Collar_Indices_Methodology.pdf [full text]. CLLZ is
  not in this document. CLL is not published intraday on roll days. Before Oct 14, 2024 the rules were kept in a
  legacy format.
- BFLY: v4.2, Nov 13, 2026, https://cdn.cboe.com/resources/indices/governance/BFLY_Methodology.pdf [full text].
  The worst-payoff formula differs between section 2.1 (ATM-to-5% strike gaps) and section 3.2 (written with
  "10" and "5" strike labels).
- CNDR: v4.2, Nov 13, 2026, https://cdn.cboe.com/resources/indices/governance/CNDR_Methodology.pdf [full text].
- VXTH: https://cdn.cboe.com/resources/indices/governance/Cboe_VIX_Tail_Hedge_Index_Methodology.pdf (not opened).
- Index policies: https://cdn.cboe.com/resources/indices/governance/Cboe_Index_Policies_Practices.pdf (listed as
  the companion document; not read in full).

### 1c. Buy-write, for comparison

"Cboe BuyWrite Indices Methodology", v1.0, Feb 1, 2024,
https://cdn.cboe.com/api/global/us_indices/governance/BXM_Methodology.pdf [full text].
- BXM: long S&P plus a short monthly call at the strike "closest strike price at or above" the S&P before 11:00.
  Footnote 5: "as of May 21, 2004" the call was sold at a VWAP from 11:30 to 12:00; "as of November 19, 2010" the
  window became 11:30 to 13:30. Footnote 6 dates the change "June 18, 2004" (conflict). The rule before 2004 is not
  described. Fallback: last bid. Base June 30, 1986; launch Mar 22, 2002.
- BXMD (0.30-delta call, VWAP 11:30-12:00): base June 20, 1986, launch Aug 3, 2015. BXY (2% OTM call): base June 1,
  1988, launch Sept 18, 2009. BXDE's VWAP window became 11:30-13:30 on Feb 18, 2022.
- Point for the lab: the VWAP rule, and its window, changed over time for BXM. For PUT no change history is given.
  Pre-2004 back-test fills cannot be checked from the documents.

### 1d. Where the daily history files are

| Series | Page that states it | File URL as stated | History stated | Size |
|---|---|---|---|---|
| VIX | VIX historical data page, https://www.cboe.com/tradable-products/vix/vix-historical-data/ [page] | https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv | "1990 to present" | not stated |
| VIX9D, VVIX, OVX, GVZ, VXAPL, VXAZN, VXEEM | same page | same path pattern (for example `.../daily_prices/VIX9D_History.csv`, `.../VVIX_History.csv`) | not recorded | not stated |
| VIX archive, VXO | same page | `vixarchive.xls` (1990-2003), `vxocurrent.csv` (2004 to Jan 2021), `vxoarchive.xls` (1986-2003); full URLs not recorded | as named | not stated |
| PUT, PWT, WPUT, PUTY, PPUT, PPUT3M, CLL family, BFLY, CNDR, BXM | none found | none stated | | |

- "Accessing Index Data", https://www.cboe.com/us/indices/accessing-index-data/ [page]: historical index data
  goes through Cboe DataShop, priced by "custom pricing plan".
- Strategy Benchmarks list, https://www.cboe.com/us/indices/benchmark_indices/ [page]: 63 indexes, no data links,
  no put-spread or tail-hedged put-write index.
- Index dashboard (for example https://www.cboe.com/us/indices/dashboard/PUT/) and FAQ
  (https://cboe.com/us/indices/faq/): script shells; the FAQ question "Where can I get historical data?" had no
  visible answer.
- A path like `.../daily_prices/PUT_History.csv` is only my guess from the VIX pattern: UNVERIFIED, not fetched.
- Roll details for 2026 only: https://cboe.com/us/indices/benchmark_roll_information/ [page] lists each 2026 roll
  (Jan 14 to Nov 20, 2026) for PUT, PWT, PUTR, PPUT3M, CLL1M, CLL3M, BXM and others: reference S&P value, strike,
  VWAP, number of options, T-bill rates. Not listed: WPUT, PPUT, CNDR, BFLY, CLLZ, PUTY. No archive. Example, PUT
  roll Nov 20, 2026: reference 7,091.84; strike 7,090; put VWAP 201.7; 0.5098 puts per index unit; 1-month bill
  4.05%, 3-month 4.16%. Derived: premium 2.84% of strike for a 4-week ATM put. Example, PPUT3M roll Mar 20, 2026:
  reference 6,547.62; strike 5,900; VWAP 98.325. Derived: 1.50% of the index for a 3-month 10% OTM put.
- Terms flag: see "Facts for a card", item 6. The notice sits at the end of the methodology PDFs (seen in the
  collar document, template v20260918).

## 2. Can a put spread be built from published series?

### 2.1 PUT plus (PPUT minus S&P 500 total return) as the bought wing

What lines up (from the two methodologies):
- Both roll on the third Friday, settle the old put at the SOQ, trade the new put by VWAP 11:30-12:00 ET, pick the
  strike from the S&P value before 11:00, and value daily at the 4:00 pm mid. Same expiry series.

What does not:
1. **Strikes.** PUT sells at or just below spot ("closest to but not greater than"). PPUT buys the first strike
   below 95%. The gap is at least 5% and moves with the strike grid.
2. **Fallback fills.** PUT: last bid. PPUT: last ask. Both use trade VWAP when there are trades.
3. **Weights.** PUT holds N puts so the T-bills cover the strike; N is fixed between rolls. PPUT holds one put per
   unit of S&P; the put's weight is put/(S&P + put), small and drifting. So PPUT minus S&P total return is roughly
   that small weight times (put return minus S&P return). It is not the put's return and needs rescaling.
4. **Backing out the put price (derived).** In principle the wing's daily price can be solved from PPUT's return
   formula, given the S&P price, S&P's daily dividend points, and the put's price at each roll. The lab has none of
   the last two for past years (dividend points come from S&P; roll VWAPs are posted for 2026 only). Errors carry
   forward until the next roll. Roll days also need the SOQ and the S&P VWAP.
5. **Roll-day exposure.** On a roll day PPUT holds the S&P from the SOQ to the VWAP window; PUT holds only cash
   then. Subtracting a close-to-close total-return series leaves roll-day noise.
6. **Cash.** PUT earns T-bill interest on the full strike. A spread spliced this way is funded at the higher strike,
   far above its worst loss (the 5% strike gap).
7. **Total-return series.** The S&P 500 total return index comes from S&P Dow Jones Indices, not Cboe. SPY's total
   return differs (fund fee, quarterly dividend timing).
8. **History start.** PUT's methodology base date is June 1, 1988; PPUT's is June 30, 1986.
9. Both are back-tests before launch (PUT 2007, PPUT 2015) and both exclude costs.

### 2.2 CLL1M is close to a cash-secured put spread (derived by put-call parity)

Cboe does not describe CLL1M this way; this is my derivation. For European options such as SPX, put-call parity
gives: S minus C(K) = PV(K) + PV(dividends) minus P(K). CLL1M holds S plus P(95%) minus C(K), with K at or just
above spot. So CLL1M = PV(K) + PV(dividends) minus P(K) + P(95%): cash equal to the call strike, minus a monthly ATM
put, plus a monthly 95% put. That is a fully funded monthly ATM/95% put spread.

Differences from a T-bill-funded put spread:
1. The implied "cash" earns the rate embedded in SPX option prices, not the 4-week T-bill rate.
2. The call strike is at or above spot, so the equivalent short put is at or slightly in the money.
3. Fills are two-hour VWAPs (11:30-13:30), and of the call, not of an ATM put.
4. On a roll day the index holds the S&P alone from the SOQ to the VWAP window (return S_VWAP/SOQ).
5. Daily values carry the quote noise of both the call and the put mids.

So CLL1M gives a published history (from March 2004, a back-test before August 2021) of a monthly ATM put spread
with a 5% wing. It is still a third-Friday, midday, monthly trade, not the lab's 15:45 weekly or one-day trade.
By the same identity, CLL is cash minus a monthly 110% put plus a quarterly 95% put, and CLL3M a quarterly 110/95
pair: neither is a near-the-money spread. BFLY's put half is an ATM/95% put spread and CNDR's put half a 0.20/0.05
delta spread, but each is mixed with a call spread and cannot be separated from the published series.

Fund on CLL1M: **Global X S&P 500 Risk Managed Income ETF (XRMI)**, summary prospectus (SEC Form 497K, 2025),
https://www.sec.gov/Archives/edgar/data/1432353/000143235325000125/a497ksp500riskmanagedincome.htm [page],
PRACTITIONER. Tracks the Cboe S&P 500 Risk Managed Income Index. Inception Aug 25, 2021. Expense ratio 0.60%.
Turnover 3.08%. Buys monthly puts "generally at 5% below" the index and sells ATM calls; options held to expiry;
no VWAP mentioned. Average annual total return to Dec 31, 2024: fund 1.64% since inception, index 2.25%, S&P 500
10.01%. Year 2024: 14.70%, 15.57%, 25.02%. Best quarter +4.83% (Q1 2024); worst quarter -8.00% (Q2 2022). The
fund still trades (a search result shows its page with data as of Dec 2, 2026). Live record is short and covers
one bear year (2022).

**Answer to item 2:** no published series is a pure put spread. CLL1M is the closest (derived). Splicing PUT and
PPUT gives a mismatched, over-funded spread with roll-day noise.

## 3. Evidence on VIX-conditioned and tail-hedged put-writing

### 3.1 Bondarenko, O. (2019). "Historical Performance of Put-Writing Strategies." [full text]
Cboe-funded report; the author sits on a Cboe product committee. Not peer reviewed (PRACTITIONER-funded).
https://cdn.cboe.com/resources/education/research_publications/PutWriteCBOE19_v14_by_Prof_Oleg_Bondarenko_as_of_June_14.pdf
Items not in the 2026-12-04 note:
- **By VIX at the start of the month** (Exhibit 31, Jan 1990 to Dec 2018, approx., from chart; each fifth about 70
  months). PUT mean monthly return: lowest fifth about 0.61%, then 0.67%, 0.79%, 0.78%, highest about 1.11%. PPUT:
  0.79%, 0.30%, 0.76%, 0.51%, 0.48%. Text: "Generally, average PUT returns increase with VIX", and the highest
  fifth "also includes some months with very negative returns"; the PPUT relation is "statistically weaker". No
  t-statistics, no volatility per fifth, no risk adjustment.
- **Up and down markets** (Jul 1986 to Dec 2018): PUT alpha 0.89% a month, beta in down months 0.75, in up months
  0.34 (R² 74.2%). PPUT alpha -0.71% a month, down beta 0.58, up beta 0.93 (R² 86.3%).
- **Volatility exposure** (1990-2018, return on market return and VIX change): PUT market beta 0.44, VIX-change
  beta -0.18 (x100); PPUT 0.83 and +0.12. PUT's 0.56% monthly excess return splits about 0.27 market, 0.29
  volatility; PPUT's 0.34% splits 0.51 market, -0.17 volatility.
- **The wing's cost, 1986-2018**: PUT 9.54% a year compound, PPUT 6.64%, S&P 500 9.80%. Standard deviation 9.95 /
  12.08 / 14.93. Sharpe 0.65 / 0.33 / 0.49. Worst month -17.65% / -10.60% / -21.54%. Skewness -2.09 / -0.28 /
  -0.81. Kurtosis 12.58 / 3.52 / 5.48. Max drawdown -32.7% / -38.9% / -50.9%. Longest drawdown 40 / 80 / 73 months.
  Annual alpha: PUT 2.39%, PPUT -1.46%. Derived: the monthly 5% OTM put cost PPUT 3.2 points a year against the S&P
  and cut the worst month by half.
- **2006-2018**: PUT 5.97%, WPUT 4.51%, S&P 7.59% a year; Sharpe 0.50 / 0.40 / 0.51; worst month -17.65% /
  -14.14% / -16.79%; skewness -1.84 / -1.43 / -0.82.
- **Term structure**: "Because ATM implied volatilities are typically in contango, the factor between 1-month and
  1-week option premiums is less than 2." With the 2006-2018 annual premiums (22.1% PUT, 37.1% WPUT, in the
  2026-12-04 note) the factor is 1.68 (derived), against about 2.08 if volatility were flat across maturities.
- **Annual VIX vs realized volatility, 1990-2018** (table). Derived crude averages: years with VIX at 22 or above
  (12 years, mean VIX 25.4) had a gap of 4.7 points, about 18% of VIX. Years with VIX below 16 (11 years, mean 13.7)
  had a gap of 4.1 points, about 30% of VIX.
- Limits: Cboe-funded; back-tested index; no costs; the VIX chart has no statistics; one sample.

### 3.2 Santa-Clara, P., & Saretto, A. (2004). "Option Strategies: Good Deals and Margin Calls." [full text]
Working paper (Nov 2004), https://escholarship.org/content/qt0499w44p/qt0499w44p_noSplash_a53c67820225e4ebff79454eb60c5447.pdf.
The published version (Journal of Financial Markets, 2009, peer reviewed) may differ; numbers below are from the
working paper.
- Data: SPX options from OptionMetrics, closing quotes, Jan 1996 to Dec 2002; CME S&P futures options 1985-2001
  for implied volatilities.
- **Costs** (Table 10, short puts of about 45 days, monthly, returns as the paper defines them): ATM put mean 18.4%
  at mid vs 14.0% selling at bid and buying at ask; Sharpe 0.172 vs 0.125. 5% OTM: 42.6% vs 37.4%; Sharpe 0.352 vs
  0.289. 10% OTM: 57.1% vs 50.2%; Sharpe 0.555 vs 0.425. ATM straddle (about 45 days) Sharpe 0.533 vs 0.351.
- **Margin** (Table 12): with Cboe margin rules (15% and 10% parameters) and broker rules (E-Trade 40% and 35%),
  margin calls force sales at bad times. Example: a short ATM put portfolio's Sharpe falls from 0.355 to -0.027.
  This applies to levered selling; O01 and O02 are fully cash-secured.
- **Crash pricing**: put prices imply a crash probability of about 2.5% a month (about 5 crashes in 17 years) vs
  about 0.3% a month in the long history the paper cites. The paper reports an investor would still sell puts even
  if October-1987-size crashes came three times as often.
- Limits: 1996-2002 sample; pre-penny, mostly floor-era quotes; monthly holding only.

### 3.3 Dew-Becker, I., & Giglio, S. (2025). "The Decline of the Variance Risk Premium." [full text]
Federal Reserve Bank of Chicago WP 2025-17, doi 10.21033/wp-2025-17,
https://www.chicagofed.org/publications/working-papers/2025/2025-17. Working paper. (The 2026-12-04 note had the
abstract only.)
- Data: CME S&P futures options 1987-1995 and SPX options (OptionMetrics) 1996-2022; third-Friday to third-Friday
  holds; returns scaled by the underlying.
- Break date tested: May 2012, when dealers' net gamma turned from negative to zero or positive. The information
  ratio of holding traded options moved from about -0.6 to about 0.09 (a significant change). Synthetic options
  (built from the index) show no such change.
- Cumulative return on traded puts is close to zero from March 2009 to December 2022. Delta-hedged put and straddle
  alphas are close to zero since 2010. The gap between realized variance and VIX² also closed, mostly before 2020.
- The premium is not zero: it is no bigger than the options' market beta implies.
- Trading costs and basis risk fell. **Tail risk did not fall**: jump variation and realized skewness did not
  shrink (realized skewness grew more negative), and the SKEW index did not fall. The pay for tail risk shrank, the
  tail did not.
- Limits: sample ends 2022; costs of their option returns not stated in the parts read; one break date tested.

### 3.4 Wysocki, M., & Ślepaczuk, R. (2024). arXiv 2407.13908 [full text, re-opened]
https://arxiv.org/abs/2407.13908. Not peer reviewed. Adds to the 2026-12-04 note only these limits: no put-spread
or tail-hedge test (hedging is a delta hedge with an ETF); VIX-rank sizing with one exponent (1.4); the hedged
VIX-sized versions mostly lost money; dozens of variants on one 2018-2023 sample, so heavy multiple testing; a
table has duplicated rows.

### 3.5 Malkiel, B. G., Rinaudo, A., & Saha, A. (2018). "Option Writing: Using VIX to Improve Returns." UNVERIFIED
Listed on Cboe's research page (https://www.cboe.com/about/research/) with year and authors. Journal page
(https://www.pm-research.com/content/iijderiv/26/2/38, Journal of Derivatives per the URL) redirected to a login;
abstract not obtained. Wysocki (2025, arXiv 2508.16598) cites it for conditioning option-selling exposure on VIX.
No numbers can be reported.

### 3.6 Neuberger Berman, "Putting Put-Writing Into Perspective." UNVERIFIED [excerpt]
https://www.nb.com/en/us/insights/putting-put-writing-into-perspective returned HTTP 429 twice. Search excerpt only:
when the S&P 500's trailing 12-month return was below 10%, PUT tended to beat the S&P whatever the VIX; when the
S&P had lost money and VIX was above its average, PUT's win was "virtually a slam dunk". PRACTITIONER. Not usable
until opened.

### 3.7 Israelov, R., & Nielsen, L. N. (2015). "Still Not Cheap: Portfolio Protection in Calm Markets." [page]
AQR, https://www.aqr.com/Insights/Research/Journal-Article/Still-Not-Cheap-Portfolio-Protection-in-Calm-Markets.
PRACTITIONER authors; the page labels it a journal article (venue not recorded). Claim: low put prices in calm
markets "give the illusion of value"; 10 global equity indexes. No numbers on the page.

### 3.8 Cboe blog (Markuszewski, P., July 15, 2021). Hedging downside with PPUT, CLL and CLLZ. [page]
https://www.cboe.com/insights/posts/benchmark-indices-series-hedging-downside-exposure-with-pput-cll-and-cllz-indices.
PRACTITIONER. In the 35 years to June 30, 2021 the S&P 500 had 35 monthly declines of 6% or more; PPUT had 18.
PPUT, CLL and CLLZ betas were below 0.75. Other numbers are in charts only.

### 3.9 Other funds
- **PUTD** (Cboe Validus S&P 500 Dynamic PutWrite Index ETF): listed August 2023 (sources give Aug 9 or 10). Search
  excerpts say strikes depend on implied volatility and the index can hold up to five put series, with the maximum
  loss held in 1- and 3-month T-bills; one excerpt says assets fell about 95% in a month. Cboe's product page
  returned 404; methodology not found. UNVERIFIED.
- XRMI: section 2.2. PUTW, covered-call ETFs and blow-ups: 2026-12-04 note.

### 3.10 After the samples
Bondarenko's sample ends 2018. Later evidence opened here: Dew-Becker & Giglio (traded put returns near zero
2009-2022), XRMI's live record (2021-2024), and the 2024 table in Wysocki 2025 (2026-12-04 note). None of these
tests VIX timing.

### Verdicts for section 3
- **Timing or sizing put-writing by VIX level: CONTESTED.** One Cboe-funded chart shows raw returns rising with VIX,
  without statistics, with the worst months in the top bucket; VIX-futures premia fall as risk rises (Cheng,
  section 5); the one sizing test found is a single sample with many variants.
- **Tail-hedged (put spread) vs naked put-writing after costs: no verdict.** No opened study tests it. Published
  facts only: a monthly 5% OTM wing cost about 3.2 points a year in PPUT vs the S&P (1986-2018, gross) and halved
  the worst month; XRMI (a CLL1M tracker) returned 1.64% a year from Aug 2021 to Dec 2024.

## 4. Inputs for a model built from SPY prices and VIX

Each item is an assumption the model must make, with what opened sources say.

### 4a. VIX vs ATM 30-day implied volatility
- **Cboe guest post (Carmika Partners: Cameron, M., Vestergaard, M., Mudan, M.; Oct 28, 2022)** [page],
  https://www.cboe.com/insights/posts/how-can-long-volatility-go-down-when-the-vix-index-goes-up. PRACTITIONER.
  "Typically, the VIX Index is around 1.1-1.2 times ATMV". The gap comes from skew; with no skew VIX equals ATM vol.
  Example: ATM vol 25% with their skew parameter 1.5 gives VIX 27.9%. No sample or period given.
- **Tom, E. K. (Cboe, Aug 1, 2025). "The VIX Index Decomposition."** [full text]
  https://cdn.cboe.com/resources/vix/VIX-Decomposition-2025-08-01.pdf. PRACTITIONER.
  - VIX formula shown uses the **mid** of each option's bid and ask, so VIX contains no spread cost. VIX blends two
    SPX expiries around 30 days (the worked example uses weekly SPX expiries 29 and 36 days out).
  - Two dated days: Aug 2, 2024: ATM IV 18.99, VIX 23.39 (derived ratio 1.23). Aug 5, 2024: ATM IV 28.85, VIX close
    38.57 (derived ratio 1.34). Cboe writes that before the open on Aug 5 the S&P 500 "had fallen nearly 5%" and
    VIX printed an intraday pre-open high of 65. This is the overnight gap risk that a one-session put (O02) holds.
  - Text and two exhibit titles disagree on the year of the August event (2024 vs 2025); the data shown are 2024.
- Label for a model: "ATM IV = VIX / r, with r about 1.1 to 1.2 (practitioner rule, no sample); r higher on stress
  days (two examples, 1.23 and 1.34)."

### 4b. Skew for 5% and 10% OTM one-month puts, and how it varies with VIX
- **Santa-Clara & Saretto (2004 WP), Table 2** [full text]: average Black-Scholes IV, CME S&P futures options,
  Jan 1985 to May 2001, about 45 days: 10% OTM put 23.9%, 5% OTM put 20.3%, ATM put 17.2%, ATM call 16.4%, 5% OTM
  call 15.4%, 10% OTM call 15.3%. Derived skew: 5% OTM put +3.1 points, 10% OTM +6.7 points over ATM. About 180
  days: 19.7%, 18.4%, 17.5% (flatter). Price as a share of the underlying, about 45 days: 10% OTM put 0.5%, 5% OTM
  1.0%, ATM 2.3%. Limits: American options on futures; old sample.
- **Tom (2025)**, single days, 30-day interpolated surface (derived moneyness):
  - Aug 2, 2024 (spot 5,346; ATM 18.99): 4,960 strike (7.2% below spot) 27.27, so +8.3 points; 4,365 strike (18.3%
    below) 39.71, so +20.7.
  - Aug 5, 2024 (spot 5,186; ATM 28.85): 4,960 strike (4.4% below) 36.22, so +7.4; 4,365 strike (15.8% below)
    50.43, so +21.6.
  - Much steeper per percent of moneyness than the 1985-2001 averages (different maturity and era).
- **Tom (2025), Exhibit 8**: median distance below spot (%) of 30-day SPX puts by delta bucket and VIX level,
  1998 to 2025:

| VIX | 0-10 delta | 10-20 delta | 20-30 delta | 30-40 delta | 40-50 delta |
|---|---|---|---|---|---|
| 0-10 | 17.0% | 3.4% | 1.8% | 0.9% | 0.2% |
| 10-20 | 22.9% | 5.4% | 3.1% | 1.6% | 0.4% |
| 20-30 | 28.1% | 8.5% | 4.9% | 2.5% | 0.6% |
| 30-40 | 32.4% | 11.4% | 6.6% | 3.3% | 0.8% |
| 40-50 | 34.9% | 14.8% | 8.6% | 4.4% | 0.8% |

  (Rows continue to VIX 80-90: 43.6%, 22.7%, 13.9%, 6.8%, 1.0%.) Derived reading: a fixed 5% OTM wing is about a
  10-20 delta put when VIX is 10-20 and about a 20-30 delta put when VIX is 20-30. Its cost and protection change
  with VIX.
- **Mixon, S. (2011). "What Does Implied Volatility Skew Measure?" Journal of Derivatives 18(4)** [full text, author
  draft], https://businessweek.ivolatility.com/doc/JOD-MIXON_(2011)_+_Appendix.pdf. Peer-reviewed journal;
  practitioner author (Lyxor). Data: S&P 500 3-month options, weekly, 2005-2009.
  - Theory with a fixed shape: the 25-delta risk reversal rises about 5 times (517%) as ATM vol goes from 10% to
    50%; 90-110 skew rises 75%; 90-110 skew divided by ATM vol falls to 36% of its start; risk reversal divided by
    ATM vol stays about constant (107%). Example at 20% ATM, 3 months, risk-neutral skewness -1: 90-110 skew 9.1
    points, 25-delta risk reversal 6.4 points.
  - Data: 3-month 25-delta risk reversal about 3-5 points in 2005-06, about 5-10 in 2008, above 20 at the late-2008
    peak. The normalized measure was about 0.25-0.45 and fell in the crisis. Risk-neutral skewness about -2.0 when
    ATM vol was near 10% and about -1.5 near 20%.
  - Option-implied chance of a fall beyond 2.33 standard deviations: 5.5-6.5%, against 1% for a normal curve.
- Label for a model: "put skew in vol points assumed to scale with the vol level; source averages are old (1985-2001)
  or single days (2024)."

### 4c. Bid-ask spreads of one-month SPX and SPY puts
- **Santa-Clara & Saretto (2004 WP), Table 9** [full text]: SPX closing quotes, Jan 1996 to Dec 2002, median
  spread as % of mid for puts. About 45 days: ATM 7.2%, 5% OTM 13.9%, 10% OTM 28.6%. About 90 days: 4.8%, 7.6%,
  12.3%. About 180 days: 2.9%, 3.7%, 7.3%. Calls, about 45 days: ATM 6.9%, 5% OTM 17.4%, 10% OTM 50.0%.
  Volume-weighted average 10.7% (puts) and 10.3% (calls). The shortest OTM options had spreads of about 35 cents.
- **Retail and ETF option spreads**: in `2026-12-04-options-trading-costs.md` (Bryzgalova et al. buckets; SPY
  quoted in $0.01 steps). Not repeated.
- **SPY in stress**: one search excerpt (Tastylive segment, June 10, 2016) says the ATM SPY spread rose to $0.60
  from about $0.05 when VIX was very high. UNVERIFIED.
- No opened source gives current one-month SPY or SPX spreads at ATM, 5% and 10% OTM, or by VIX level.
- Label for a model: "spreads assumed; 1996-2002 SPX medians are the only opened grid; they widen with moneyness and
  shorter maturity."

### 4d. How the surface moves (relevant to marking short puts through a shock)
From Tom (2025) [full text]:
- VIX and the S&P moved the same way on about 20% of days from 1990 to 2025 (both up 10.5%, both down 10.3%).
- "Sticky strike" (sliding along yesterday's skew) explains about 85-87% of daily VIX moves smaller than 1 point,
  at every VIX level, but only about 17-37% of moves larger than 5 points. Large moves come mostly from a parallel
  lift of the whole surface.
- Aug 5, 2024: ATM IV rose 9.86 points (18.99 to 28.85) on a 3% S&P fall; sticky strike alone predicted 2.57.
  VIX rose 15.18: sticky strike 2.57, parallel shift 7.29, put skew 4.77, deep-put demand 6.22, call side -5.67.
- Label for a model: "a model that reprices puts on a fixed surface understates marks on shock days."

## 5. The premium when VIX is high: bigger in dollars, in units of risk, or neither?

- **Bekaert, G., & Hoerova, M. (2014). "The VIX, the variance premium and stock market volatility." Journal of
  Econometrics 183(2), 181-192, doi 10.1016/j.jeconom.2014.05.008; NBER w18995,
  https://www.nber.org/papers/w18995** [full text, working paper]. Peer reviewed. VP = VIX² minus a forecast of
  22-day realized variance from 5-minute returns; Jan 2, 1990 to Oct 1, 2010. VP peaks in crises (1998 Russia and
  LTCM, 9/11, 2002 scandals, after Lehman, the euro crisis). VP can turn negative when realized variance spikes. The
  crisis from Sept 14, 2008 to June 2009 is under 4% of the sample but 81% of the variance of realized variance.
  VP predicts quarterly stock returns (R² about 3-5% in their best models); VIX² alone does not. In their simple
  model VP rises with risk aversion and with more negative skewness.
- **Cheng, I.-H. (2019). "The VIX Premium." Review of Financial Studies 32(1), 180-227, doi 10.1093/rfs/hhy062**
  [abstract], https://ideas.repec.org/a/oup/rfinst/v32y2019i1p180-227..html. Peer reviewed. The expected premium
  on VIX futures falls or stays flat when risk rises; the expected premium predicts VIX-futures returns with a
  slope near one; falling premiums predict higher later risk. Explanation offered: hedging demand falls. Tuck news
  piece (Kardashian, K., Nov 8, 2016) [page],
  https://www.tuck.dartmouth.edu/news/articles/the-puzzling-market-for-stock-market-volatility-insurance: in 2008
  and 2011 "the VIX premium declined before rising"; "VIX futures were cheap on the eve of these episodes". An
  excerpt says cutting short VIX-futures exposure when the estimated premium was negative improved Sharpe:
  UNVERIFIED.
- **Andersen, T. G., Fusari, N., & Todorov, V. (2015). "The Risk Premia Embedded in Index Options." Journal of
  Financial Economics 117(3), 558-584, doi 10.1016/j.jfineco.2015.06.005** [abstract],
  https://www.kellogg.northwestern.edu/academics-research/research/detail/2015/the-risk-premia-embedded-in-index-options/.
  Peer reviewed. The price of left-tail risk in S&P options is not explained by volatility; they add a separate
  tail factor. It does not help forecast volatility or jumps, but it does help forecast equity and variance risk
  premia. After crises, risk premia stay high far longer than the risk itself.
- **Bondarenko (2019)**, derived (section 3.1): the VIX-minus-realized gap in vol points was similar in high-VIX and
  low-VIX years (4.7 vs 4.1) but smaller as a share of VIX (18% vs 30%); in variance points it was roughly twice as
  large in high-VIX years (crude, from yearly means). PUT's raw return was higher in the top VIX fifth, with the
  worst months there too.
- **Mixon (2011)**: normalized skew is flat or falls in crises (section 4b).
- **Dew-Becker & Giglio (2025)**: tail risk did not shrink after 2012, its pay did (section 3.3).
- BTZ (2009) and related return-predictability work: 2026-12-04 note, not repeated.

**Answer:** bigger in dollars (variance points and premium) when VIX is high. Not shown to be bigger per unit of
risk. Sources pull different ways: the premium lags rising risk (Cheng); premia persist after crises when risk has
faded (Andersen, Fusari, Todorov); raw put-write returns rise with VIX but so does the worst outcome (Bondarenko).
**Verdict: CONTESTED.**

## 6. State variables named by the literature

| Variable | What the source says | Source | Strength |
|---|---|---|---|
| VIX level at sale | raw PUT return higher in the top VIX fifth; worst months also there | Bondarenko 2019 | chart, no statistics |
| Risk just rose (VIX jump) | VIX-futures premium falls or stays flat as risk rises | Cheng 2019 | abstract only |
| Calm after a crisis | premia stay high after risk fades; tail factor forecasts premia | Andersen, Fusari, Todorov 2015 | abstract only |
| Calm markets generally | cheap puts in calm markets "give the illusion of value" | Israelov & Nielsen 2015 | page, no numbers |
| VIX² minus expected RV | spikes in crises; can turn negative; predicts stock returns | Bekaert & Hoerova 2014 | full text |
| Post-2012 regime, dealer gamma | traded put premium near zero since about 2009-2012 | Dew-Becker & Giglio 2025 | full text |
| VIX term structure | short-dated IV usually below 1-month; lowers weekly and daily premium | Bondarenko 2019 | one sentence plus derived ratio |
| Skew level | rises in vol points with vol; normalized flat or falling in crises | Mixon 2011 | full text |
| Wing moneyness vs VIX | a fixed 5% wing is a different delta at each VIX level | Tom 2025 | full text |
| Trading costs | costs cut short-put Sharpe by about a quarter (1996-2002) | Santa-Clara & Saretto 2004 | full text |
| Leverage and margin | margin calls can wipe out a levered seller's Sharpe | Santa-Clara & Saretto 2004 | full text |
| Spot-vol same-direction days | about 20% of days (1990-2025) | Tom 2025 | full text |
| Trailing S&P return plus VIX | PUT beats S&P after weak 12 months | Neuberger Berman | excerpt, UNVERIFIED |

## 7. Conflicting findings

1. **PUT history start**: methodology base date June 1, 1988; Bondarenko's chart says "Price History Begins June 30,
   1986". The collar document says S&P daily dividends begin June 1, 1988, which may explain other 1988 starts, but
   PUT holds no stock.
2. **PWT fill rule**: "reported bid prices" (section 1.1) vs "transaction prices" (section 2.2).
3. **BFLY worst payoff**: two different formulas in one document.
4. **BXM VWAP start**: May 21, 2004 vs June 18, 2004 (two footnotes).
5. **CNDR deltas**: 2015 Cboe material said 0.15; the current methodology says 0.20. Which rule the history uses
   before the change is not stated.
6. **Bondarenko 2015 VIX gap**: 1.9 in the chart vs 2.4 from the table.
7. **VIX to ATM ratio**: "1.1-1.2" (practitioner, no sample) vs 1.23 and 1.34 on two 2024 stress days.
8. **Tom (2025)**: event year 2024 in the text, 2025 in two exhibit titles. The text gives 88.1% for the
   sticky-strike share of small moves at VIX below 15; the exhibit shows 86.9%.
9. **VIX timing**: raw put-write returns rise with VIX (Bondarenko) vs premium falls as risk rises (Cheng) vs premia
   persist after crises (Andersen, Fusari, Todorov).
10. **Premium level**: Bondarenko's 1986-2018 alpha (PUT 2.39% a year) vs near-zero traded put returns after 2009
    (Dew-Becker & Giglio).

## 8. Changes to the 2026-12-04 notes

- PUT strike rule ("closest to but not greater than" before 11:00) and VWAP 11:30-12:00: now **verified** (were
  UNVERIFIED).
- CNDR: current rule is 0.20 / 0.05 delta (conflict partly resolved; history unknown).
- BXM VWAP history (2004 half hour, 2010 two hours): verified.
- Dew-Becker & Giglio (2025): now read in full (was abstract only).
- Santa-Clara & Saretto: working-paper tables now read (cost, margin, skew, spread numbers above).
- Malkiel, Rinaudo & Saha (2018): still UNVERIFIED.

## 9. Could not verify

- Malkiel, Rinaudo & Saha (2018): abstract and numbers (journal page behind a login).
- Neuberger Berman put-writing piece (HTTP 429).
- Any free daily history file URL for PUT, PWT, WPUT, PUTY, PPUT, PPUT3M, CLL family, BFLY, CNDR or BXM.
- File sizes of any Cboe history file (no page states them).
- CLLZ methodology; BXMC rule; PUTCAD details; VXTH methodology (URL found, not opened).
- Cheng (2019) and Andersen, Fusari, Todorov (2015) full texts (abstracts only).
- Carr & Wu, "A tale of two indices" (NYU PDF returned 404).
- The published (2009) version of Santa-Clara & Saretto.
- PUTD fund rules and status.
- Cboe "Macro Volatility Digest" skew percentiles (excerpts only).
- WisdomTree rule "monthly ATM put premium is about VIX/10" (excerpt only).
- Tastylive SPY spread widening (excerpt only).
- S&P Dow Jones daily covered call methodology (search result only).

## 10. Sources opened (status)

- Cboe methodologies: PUT family v3.1 [full text]; WPUT family v3.0 [full text]; PPUT v1.2 [full text]; Collar
  v1.2 [full text]; BFLY v4.2 [full text]; CNDR v4.2 [full text]; BuyWrite v1.0 [full text]. URLs in section 1.
- Cboe pages: benchmark list, accessing index data, PUT dashboard, FAQ, VIX historical data, benchmark roll
  information, Cboe research listing (https://www.cboe.com/about/research/), Markuszewski 2021 post, Carmika 2022
  post [pages]. URLs in sections 1, 3 and 4.
- Tom (2025) Cboe Volatility Insights [full text].
- Bondarenko (2019) [full text]. Santa-Clara & Saretto (2004 WP) [full text]. Dew-Becker & Giglio (2025) [full
  text]. Mixon (2011) [full text, author draft]. Bekaert & Hoerova (2013 NBER, 2014 journal) [full text].
  Wysocki & Ślepaczuk (2024) [full text].
- Cheng (2019) [abstract]; Tuck news (2016) [page]; Andersen, Fusari, Todorov (2015) [abstract].
- AQR pages: Israelov & Nielsen (2015) [page]; Ang, Israelov, Sullivan, Tummala (2018) "Understanding the
  Volatility Risk Premium", https://www.aqr.com/Insights/Research/White-Papers/Understanding-the-Volatility-Risk-Premium
  [page; no VIX-regime content on the page].
- XRMI summary prospectus (SEC 497K, 2025) [page].
- PDF copies were saved in this agent session's tool-results folder; re-fetch from the URLs above if needed.
