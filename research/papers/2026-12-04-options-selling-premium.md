# Literature map: selling options for a fully cash-secured small trader (put-writing, buy-writing, spreads)

_Compiled 2026-12-04, night, by scout S1 for options batch 1 (`research/drafts/options-1/BRIEF.md`). Paper research
only: nothing here is a lab backtest, and nothing trades. I did not open `research/reports/` or
`research/memory/regimes/`, and I looked at no backtest result of the lab._

**Graveyard and memory checked (ids):** H010, H021, H033 (own SPY around option expiration or VIX settlement; all
REJECTED; none sells or buys an option), H015 (options_hedging family; AWAITING_DATA), L01, L11, L16 (intraday
options_hedging rules; REJECTED), H006 (FOMC day only when VIX is above its median; REJECTED), H029 (risk-control
fund flows; REJECTED). Lessons read: D09, D06, D08, league-4, H004, H007, h004_month_end_rebalancing_flow_v1.

- **Selling options is not in the graveyard.** No lab rule has ever sold or bought an option.
- Two lessons bear on design (not parameters): D06 (a rule that trades often must out-earn its spread) and D09 (most
  of its return was market beta). Both recur below: costs decide option selling, and most of a short put's return is
  beta.
- Earlier notes I build on and do not repeat: `2026-11-29-options-pinning-and-dealer-gamma.md` (pinning, dealer
  gamma, 0DTE market effects, the BIS box on low VIX) and item 7 of `2026-11-21-intraday-liquidity-trend-and-niches.md`
  (the variance risk premium as a predictor of stock returns).

## How to read this file

- **Opened** means I loaded a page that confirms authors, year and title. **No PDF rendered in this run** (every PDF
  came back as binary). So for the peer-reviewed papers I read **abstracts only** (IDEAS, EconPapers, NBER, Chicago
  Fed, publisher pages), plus summaries by CXO Advisory or Quantpedia where noted. **I read no paper's full text.**
- **(excerpt)** means a search-engine excerpt of a page I could not open: **UNVERIFIED**.
- **PRACTITIONER** marks exchange, index-vendor, fund-manager, broker or data-vendor research. Cboe earns from the
  products it studies. AQR, WisdomTree, JPMorgan, Volos and Neuberger Berman sell option strategies.
- **t-statistics.** Almost no opened abstract reports one. Where a t-statistic is missing, it was not on the page.
- **Evidence tier.** Every number here is **T1** (published evidence) unless marked **derived** (my arithmetic on
  published numbers) or UNVERIFIED. Index results are **gross**: no bid-ask spread, no commissions. Fund results are
  **net of fund fees** unless said otherwise.

## Words used

- **Option.** The right to buy (a **call**) or sell (a **put**) at a set price (the **strike**) until a date (the
  **expiry**). One US equity or ETF option covers 100 shares.
- **Put-write (cash-secured put).** Sell a put and hold cash equal to strike x 100, so you can always pay if the
  buyer exercises (**assignment**). You keep the premium. You lose when the price ends below the strike minus the
  premium.
- **Buy-write (covered call).** Own the shares or the index and sell a call on them.
- **At the money (ATM):** strike near the current price. **Out of the money (OTM):** a put whose strike is below the
  price, or a call whose strike is above it.
- **Delta.** How much the option's price moves for a $1 move in the underlying. It is also roughly the chance the
  option ends in the money. A 0.30-delta call is out of the money; an at-the-money option has a delta near 0.5.
- **Implied volatility (IV).** The volatility that makes an option-pricing formula match the option's market price.
  **VIX** is Cboe's 30-day implied volatility of the S&P 500, built from SPX options. **Realized volatility** is how
  much the price actually moved.
- **Variance (or volatility) risk premium (VRP).** Implied variance (or volatility) minus the variance (volatility)
  later realized. For index options it has been positive on average: buyers paid sellers more than the later moves
  were worth.
- **Delta-hedged.** An option position whose market exposure is offset with the underlying, leaving mostly
  volatility exposure.
- **Straddle / strangle.** A call and a put at the same strike (straddle) or at two OTM strikes (strangle).
- **Put spread (a credit spread).** Sell a put and buy a lower-strike put (the **wing**). Worst loss = (strike gap x
  100) minus the credit. **Iron condor:** an OTM put spread plus an OTM call spread. **Iron butterfly:** sell an ATM
  put and call, buy OTM wings.
- **Beta.** How much a strategy moves with the market (1 = like the index). **Alpha.** Return not explained by beta.
  **Sharpe ratio.** Return above cash divided by volatility. **Drawdown.** Fall from a previous peak.
- **Roll.** Replace an expiring option with a new one. **0DTE.** An option traded on its expiry day.
- **American / European.** American options can be exercised on any day; European options only at expiry. SPY
  options are American and settle in shares. SPX and XSP (Mini-SPX, one tenth of SPX) are European and settle in
  cash.

## What this means for a card (facts, not recommendations)

1. **A cash-secured put is mostly a half-sized index position.** PUT's beta to the S&P 500 was 0.56 and its monthly
   alpha 0.2% (1986-2018, gross; Bondarenko 2019 via Cboe). WPUT's beta was 0.54 (2006-2018). Asness and Villalon
   (2025) and Israelov's decompositions judge option strategies against a **beta-matched mix of the index and
   T-bills**, not against the index itself.
2. **The premium was large in the long history and is small or zero recently, by the strongest recent study.**
   - VIX averaged 19.3% against 15.1% realized over 1990-2018, a 4.2-point gap (Bondarenko 2019 via Cboe).
   - Dew-Becker and Giglio (NBER 2023; Chicago Fed 2025): over the last 15 years traded index option alphas became
     "indistinguishable from zero" and the variance risk premium has been "shrinking towards zero".
   - Practitioner gap measures stay positive: VIX minus realized 1.5 points in 2022 and 3.6 in 2023 (Cboe 2024);
     3.33 points on average since 2013 (Belmont 2023). A view reported by Risk.net (2025, attributed to Capstone) is
     that the short-term premium has been zero since Covid. A positive implied-minus-realized gap is not the same
     thing as a positive return after beta.
3. **Everything published on index put-writing is gross, and measured costs are large.**
   - Cboe's indexes include no commissions or fees (Cboe, CXO). Their sale prices are averages of traded prices over
     a window (VWAP or TWAP per methodology excerpts, UNVERIFIED), not the bid.
   - Bid-ask spreads "significantly reduced" put-writing profits on SPX options (Hong, Sung, Yang 2018).
   - Costs cut gross short-volatility returns by 47% on average across 34 markets (Fallon, Park, Yu 2015).
   - A short near-maturity OTM strangle's Sharpe of 1.83 fell to 0.16 after costs and margin calls (Santa-Clara and
     Saretto, via CXO).
   - Five covered-call ETFs earned less than their own buy-write benchmarks from inception to April 2026 (CXO 2026).
   - Counterpoint: an out-of-sample option optimizer kept a Sharpe of 0.82 after "realistic transaction costs"
     (Faias and Santa-Clara 2017), but by trading relative mispricing among options, not by plain put-writing.
4. **Worst drawdowns of the cash-secured indexes.** PUT -32.7% and WPUT -24.2% against -50.9% for the S&P 500 (the
   2006-2015 window, which holds the 2007-2009 crisis; the opened pages give sizes, not dates). Longest drawdowns 29
   and 22 months against 52 (2006-2018). PUT's skewness was -2.09 against -0.81 for the S&P 500 (1986-2018): rare,
   large losses. Excerpts only (UNVERIFIED): PUT fell about 25% to 29% in February-March 2020 (one data vendor's pages
   disagree with each other); PUT -7.7% in 2022 against -18.1% for the S&P 500 total return (Cboe factsheet).
5. **Strike: the answer depends on the risk measure.** Per unit of stress-test (crash) loss, the most-paid options to
   sell were front-month, near the money to moderately below the index; per unit of ordinary volatility, nearest-month
   deep OTM puts (Israelov and Tummala 2017, gross, 1996-2015). Among fully collateralised 30-day puts from 10% OTM
   to 2.5% in the money, 5% OTM had the best risk/return (Schwalbach and McClelland 2018, abstract). OTM put-writing
   returns are not statistically significant against standard option models (Broadie, Chernov, Johannes 2009).
   "Bearing small risks is often well rewarded, bearing large risks not" (Ilmanen 2012).
6. **Expiry: short-dated is richer per day; weekly sold more premium but earned less.**
   - Shorter maturities beat longer ones at the same moneyness (Israelov and Tummala). Only short-lived, unexpected
     variance carried a price over 1996-2014 (Dew-Becker et al. 2017).
   - WPUT collected 37.1% a year in gross premium against 22.1% for PUT (2006-2018), but returned 5.6% a year against
     6.6% (2006-2015), with lower volatility (9.8% against 11.5%) and a near-equal Sharpe (0.50 against 0.52).
   - Same-day (0DTE) S&P options: the variance premium was "positive but tiny", and simple rules "seldom paid off
     gross of costs" (Vilkov 2023, via CXO). S2 covers 0DTE in depth.
   - Within a day, option returns change sign: delta-hedged S&P 500 index options lost -0.7% a day on average for
     the buyer, -1% overnight and +0.3% during trading hours (Muravyev and Ni 2020). Option returns are also lower over
     weekends and holidays (Jones and Shemesh 2018). The seller's gains arrive mostly while the market is closed.
7. **Index options carry the premium; single-stock options carry much less on average.** Single-stock options embed
   a market volatility premium "much smaller" than the index's, and idiosyncratic volatility is not priced on average
   (Bakshi and Kapadia 2003b, via a summary). Sorting single stocks on implied-minus-historical volatility or on
   idiosyncratic volatility earns gross profits (Goyal and Saretto 2009; Cao and Han 2013), which frictions partly
   explain. The average investor in YieldMax single-stock option-income ETFs lost about 11% a year since late 2022
   (Morningstar via The Daily Upside).
8. **A covered call is nearly the same bet as a cash-secured put (put-call parity).** The 1.1%-a-year gap by which PUT
   beat BXM (1986-2015) came from a four-hour roll-timing quirk on expiration mornings, not from an edge (Israelov
   2017). Covered calls also carry an "equity reversal" exposure: about a quarter of an ATM covered call's risk, with
   little reward (Israelov and Nielsen 2015). SPY options are American: SPY calls "often" see early exercise before
   the quarterly ex-dividend date, leaving the writer owing shares and the dividend (Cboe, PRACTITIONER). XSP is
   European and cash-settled, so it cannot be assigned early (Cboe, PRACTITIONER).
9. **A protective wing buys the option with the worst expected return.** Expected put returns are below the
   risk-free rate and rise with the strike, so deep OTM puts are the worst buys per dollar of premium (Coval and
   Shumway 2001); OTM index puts carry "a substantial premium" (Chambers et al. 2014, 1987-2012). The only long record
   of defined-risk index selling is Cboe's (CNDR, BFLY; gross; sponsored). I found no peer-reviewed study of put
   credit spreads.
10. **The famous blow-ups combined short options with leverage, margin, size or misreported risk.** LJM (February
    2018, more than 80% lost in two days), OptionSellers.com (November 2018, naked natural-gas options, accounts
    liquidated, clients could owe the broker), Malachite (March 2020, about $600 million of capital behind bets of up
    to $1.5 billion), Allianz Structured Alpha (March 2020, misreported crash risk), XIV (February 2018, -84%).
    Margin calls "force investors out of a trade precisely when it is losing money" (Santa-Clara and Saretto). A fully
    cash-secured put cannot be margin-called; it still loses like the index below its strike, minus the premium
    (contract arithmetic).
11. **Contract size against $10,000 of pretend capital (contract arithmetic, from the brief's prices).** A
    cash-secured put needs strike x 100 in cash: about $70,000 for one SPY or XSP put, about $24,000 for IWM. With
    $10,000, only an underlying priced at or below $100 can carry even one cash-secured put. A put spread's cash need
    is (strike gap x 100) minus the credit. No opened study measures the premium on options of the lab's non-index
    funds (sector, bond, gold, emerging-market ETFs); Fallon, Park and Yu (2015) find short-volatility premia across
    equities, bonds, currencies and commodities as a composite, before costs that took 47% of them.
12. **Lab data.** The lab has the daily VIX close. It lacks the VIX term structure (VIX9D, VIX3M) and all options data
    (earlier note `2026-11-29-regime-variables-volatility-credit-dispersion.md`).

---

## Family 1. Index put-writing: PUT, WPUT and relatives

**The indexes (what exists).**
- **PUT** (Cboe S&P 500 PutWrite). Sells one-month ATM SPX puts and holds the collateral in one- and three-month
  T-bills. The number of puts is limited so the T-bills cover the largest possible loss at settlement. Introduced
  2007; daily history back-filled to 30 June 1986 ([Wikipedia](https://en.wikipedia.org/wiki/CBOE_S%26P_500_PutWrite_Index),
  opened). Rolls on the third Friday. Strike: "closest to but not greater than" the last S&P 500 value before 11:00
  ET (methodology PDF, excerpt, UNVERIFIED).
- **PWT** (PutWrite T-W). Same rules as PUT, but the sold put is priced at a time-weighted average price (excerpt,
  UNVERIFIED). It is not a Monday/Wednesday index.
- **WPUT** (One-Week PutWrite). Sells an ATM SPX put every Friday, 52 times a year, against one-month T-bills
  ([Cboe release, 29 Jul 2015](https://ir.cboe.com/news/news-details/2015/CBOE-Introduces-10-Options-Based-Strategy-Performance-Benchmark-Indexes-07-29-2015/default.aspx),
  opened; PRACTITIONER). History back-filled to 2006; launched 2015.
- **PUTR** (Russell 2000 PutWrite) exists; +1.4% in October 2026
  ([Cboe Index Insights, 3 Nov 2026](https://www.cboe.com/insights/posts/index-insights-october-2026/), opened).
- **Monday/Wednesday or other weekday put-write indexes: none found** on Cboe's roll-information list
  ([page](https://cboe.com/us/indices/benchmark_roll_information/), opened; the second half of the page was not
  read). S&P DJI publishes an "S&P 500 Weekly Put Write" methodology (search listing only).
- **OTM put-write index: none found at Cboe.** The nearest is the **Volos U.S. Large Cap Target 2.5% PutWrite Index**
  (SPY puts chosen to collect about 2.5% premium per roll; see Family 6).

**Studies.**

- **Bondarenko (2014; 2003 working paper), "Why Are Put Options So Expensive?"**, *Quarterly Journal of Finance*
  4(3):1-50, doi [10.1142/S2010139214500153](https://ideas.repec.org/a/wsi/qjfxxx/v04y2014i03ns2010139214500153.html).
  Peer-reviewed. Abstract only (opened).
  - Question: can any equilibrium model explain the high historical prices of S&P 500 puts?
  - Method: a model-free test that allows for peso problems (rare events missing from the sample) and wrong beliefs.
  - Result: "no model within a studied class of models can possibly explain the put anomaly."
  - The often-quoted size, average ATM put returns of about -40% **per month** to the buyer, is from Broadie, Chernov
    and Johannes citing the 2003 version (secondhand, UNVERIFIED). I found no separate 2014 put-write performance
    study; the 2014 item is this journal publication.
- **Bondarenko (2016), "An Analysis of Index Option Writing with Monthly and Weekly Rollover"**, Cboe-sponsored
  study, not peer-reviewed. **PRACTITIONER-funded.** Read: the
  [Cboe release, 27 Jan 2016](https://ir.cboe.com/news/news-details/2016/New-Study-On-Weekly-Monthly-SP-500-PutWrite-Indexes-Released-01-27-2016/default.aspx)
  and [CXO's summary, 6 Apr 2016](https://www.cxoadvisory.com/equity-options/performance-of-cboe-putwrite-indexes)
  (both opened). The full text (studylib copy) returned "too many requests".
  - Mid-1986 to 2015: PUT 10.13% a year compound against 9.85% for the S&P 500; volatility 10.16% against 15.26%.
    CXO: Sharpe 0.67 against 0.47.
  - February 2006 to December 2015 (CXO): PUT 6.6%, WPUT 5.6%, S&P 500 total return 7.1% a year; volatility 11.5%,
    9.8%, 15.1%; Sharpe 0.52, 0.50, 0.46; maximum drawdown -33%, -24%, -51%.
  - Gross premium collected 2006-2015: 24.1% a year (PUT) and 39.3% (WPUT).
  - Returns: index levels, gross. CXO's caveats: no trading costs; PUT's history before 2007 and WPUT's before 2015
    were built after the fact; funds that track BXM have lagged BXM itself.
- **Bondarenko (2019), "Historical Performance of Put-Writing Strategies"**, SSRN, Cboe-presented. **PRACTITIONER-
  funded.** Read: Cboe summaries of
  [29 May 2019](https://www.cboe.com/insights/posts/white-paper-shows-volatility-risk-premium-facilitated-higher-risk-adjusted-returns-for-put-index)
  and [13 May 2019](https://www.cboe.com/insights/posts/new-research-shows-options-based-strategies-can-generate-higher-gross-premiums-with-less-volatility-over-traditional-asset-classes)
  (opened). SSRN not opened.
  - 30 June 1986 to 31 December 2018: PUT cumulative +1,835% (derived: about 9.5% a year; an excerpt gives 9.54%)
    against +708% for PPUT (a put-buying index). PUT volatility 9.95% against 14.93% for the S&P 500. Monthly alpha
    0.2%, beta 0.56. Skewness -2.09 against -0.81.
  - 2006-2018: gross premium 22.1% a year (PUT) and 37.1% (WPUT); average weekly premium 0.71% (WPUT). Volatility
    10.69%, 9.48%, 14.32% (PUT, WPUT, S&P 500). Maximum drawdown -32.7%, -24.2%, -50.9%. Longest drawdown 29, 22 and
    52 months. WPUT beta 0.54.
  - Implied 19.3% against realized 15.1% (1990-2018): a premium of 4.2 volatility points.
  - The author notes that "transaction costs may be higher with more frequent trading" (weekly).
  - Mechanism claimed: the volatility risk premium.
- **Ungar and Moran (2009), "The Cash-secured PutWrite Strategy and Performance of Related Benchmark Indexes"**,
  *Journal of Alternative Investments* 11(4):43-56, doi 10.3905/jai.2009.11.4.043. Bibliographic record confirmed
  via Crossref (opened); the publisher page needs a login. **Content not read: UNVERIFIED.**
  - As cited by others: PUT "often outperforms the S&P 500 with less volatility, especially during bear markets".
  - A Matt Moran writes Cboe's 2021 index posts; if he is the co-author, this is exchange-affiliated (not confirmed).
- **Ennis Knupp + Associates (2009)**, consultant study released by Cboe. **PRACTITIONER.** Read only as reported on
  Wikipedia (UNVERIFIED at source). July 1986 to October 2008: PUT 10.32% a year (volatility 9.91%) against 8.77%
  (15.39%) for the S&P 500. Average monthly gross premium 1.65% (about 19.8% a year). In large down months the S&P
  500 averaged -5.38% and PUT -2.93%; in large up months 4.14% and 2.11%.
- **Israelov (2017), "PutWrite versus BuyWrite: Yes, Put-Call Parity Holds Here Too"**, SSRN 2894610 (doi
  10.2139/ssrn.2894610, Crossref confirmed). AQR author: **PRACTITIONER**, but not Cboe. Read:
  [Quantpedia summary](https://quantpedia.com/putwrite-vs-buywrite-index-differences/) (opened).
  - PUT beat BXM by about 1.1% a year over 1986-2015.
  - Cause: on expiration mornings both indexes' options settle at the opening price. PUT then holds only cash (zero
    beta) until it sells a new put; BXM holds the full index (beta one) until it sells a new call. That is about four
    hours a month.
  - 2004-2015: the S&P 500 fell 23 bp on average on those mornings, costing BXM about 2.7% a year relative to PUT. The
    combined effect, about 2.0% a year, matches the 2.1% actual gap.
  - My observation, not the paper's: this fits the post-settlement reversal on monthly expiration mornings in the
    earlier note (Baltussen, Terstegge, Whelan; UNVERIFIED there).
- **Patel, Raquel, Chadwick (2024), "The cash-secured put-write strategy and the variance risk premium"**, *Journal of
  Asset Management* 25(1):31-50, doi
  [10.1057/s41260-023-00333-0](https://ideas.repec.org/a/pal/assmgt/v25y2024i1d10.1057_s41260-023-00333-0.html).
  Peer-reviewed; independent of Cboe. Abstract only (opened).
  - ATM cash-secured put-write returns exceed what one-, three- and five-factor models predict. Adding a variance
    risk premium factor (from a model with market disasters) explains the excess.
  - Sample period and sizes: not on the page.
- **Black and Szado (2016), "Performance Analysis of CBOE S&P 500 Options-Selling Indices"**, Cboe-commissioned.
  **PRACTITIONER-funded.** Read: the
  [Cboe release, 23 Feb 2016](https://ir.cboe.com/news/news-details/2016/Study-Analyzes-Performance-of-CBOE-SP-500-SPX-Options-Selling-Indexes-02-23-2016/default.aspx)
  (opened). Mid-1986 to 2015: PUT 10.13% a year at 10.16% volatility; BXMD 10.66% a year. The option-selling indexes
  had "returns that were similar to those of the S&P 500 Index, but with lower volatility and lower maximum
  drawdowns".
- **Black and Szado (2022), "35-Year Performance Analysis of Cboe S&P 500 Option-Selling Indices"**, *Journal of Beta
  Investment Strategies* 13(3):48-65, doi 10.3905/jbis.2022.1.013 (Crossref confirmed). Content not read
  (**UNVERIFIED**). Cited by Wysocki (2025) as finding statistically significant positive abnormal returns for all the
  option-writing indexes, PUT included, with sensitivity to market timing.
- **Schwalbach and McClelland (2018), "An analysis of short put strategies and their role in asset allocation"**,
  *Investment Analysts Journal* 47(3):272-283, doi 10.1080/10293523.2018.1497436. Peer-reviewed. Abstract only
  ([NISC](https://nisc.com/products/abstracts/29980/an-analysis-of-short-put-strategies-and-their-role-in-asset-allocation),
  opened).
  - Fully collateralised short puts from 10% OTM to 2.5% in the money, several maturities.
  - Returns rise toward the in-the-money strikes, but risk and drawdown rise at every step. Longer maturities
    generally lowered returns and raised risk; 30-day strategies did best. **5% OTM gave the best risk/return.** OTM
    strategies had much lower correlation with equities.
  - Underlying not named in the abstract (Wysocki 2025 says SPY options). Sample period and costs: not in the
    abstract.
- **Hong, Sung, Yang (2018), "On profitability of volatility trading on S&P 500 equity index options: The role of
  trading frictions"**, *International Review of Economics & Finance* 55:295-307, doi
  [10.1016/j.iref.2017.07.012](https://ideas.repec.org/a/eee/reveco/v55y2018icp295-307.html). Peer-reviewed.
  Abstract only (opened).
  - Put-writing strategies show significant profits before frictions. "After bid-ask spreads are included, we find
    that the profitability is significantly reduced." Margin requirements tie up a large share of wealth, with a high
    chance of margin calls.
  - Numbers and sample: not on the page (an excerpt mentions Sharpe ratios near 2 before frictions; UNVERIFIED).
- **Wysocki (2025), "Sizing the Risk: Kelly, VIX, and Hybrid Approaches in Put-Writing on Index Options"**, arXiv
  [2508.16598](https://arxiv.org/html/2508.16598v1). Single author, not peer-reviewed. Opened (first 100,000
  characters).
  - SPXW puts, 0-5 days to expiry, 0-10% OTM, sized against margin (not cash-secured). Interactive Brokers
    commissions; half the spread paid on entry.
  - Its one-year out-of-sample benchmark table for 2024: PUT +17.93% (volatility 6.52%, maximum drawdown 4.96%)
    against +24.01% (12.63%, 8.49%) for buy-and-hold.
  - Limits: one test year; many parameter choices; margin-based sizing.
- **Wysocki and Ślepaczuk (2024), "Construction and Hedging of Equity Index Options Portfolios"**, arXiv
  [2407.13908](https://arxiv.org/html/2407.13908v1). Not peer-reviewed. Opened.
  - Weekly SPXW short puts 0-10% OTM, 2018-2023, many sizing and hedging variants, commissions and half-spread
    included. Buy-and-hold S&P 500: 9.89% a year, volatility 20.6%, maximum drawdown 34.0%. Naked VIX-sized ATM puts:
    6.57%, 7.1%, 13.0%. Naked delta-sized ATM puts: 3.99%, 27.9%, 45.6%.
  - Limits: dozens of variants on one sample (a multiple-testing risk); no margin model.
- **Belmont Capital (2023)**, guest post on Cboe's site, 6 Oct 2023
  ([page](https://www.cboe.com/insights/posts/generating-income-and-managing-risk-cash-secured-put-writing-in-a-low-equity-return-environment),
  opened). **PRACTITIONER.** July 1986 to August 2023: PUT 9.40% a year against 9.91% for the S&P 500; volatility
  10.26% against 15.38%; maximum drawdown -32.66% against -50.96%; longest drawdown and recovery 30 months against
  66. VIX minus 30-day realized volatility averaged 3.33 points since 2013. In rolling one-year windows PUT beat the
  S&P 500 95% of the time when the S&P 500 fell.

**Verdict: WEAKENED.** A large gross premium over 1986-2015 is well documented, but after 2015 PUT lagged the index,
the newest academic work puts index option alphas near zero for 15 years, and no published result is net of costs.

---

## Family 2. Buy-writing and covered calls

**The indexes.** BXM sells a one-month S&P 500 call at or just above the index level (Cboe 2021 calls it at the
money; a search excerpt says the closest OTM call). **BXY** sells 2% OTM calls; **BXMD** sells the monthly call
nearest 30 delta at 10:00 CT on the roll date; **BXMC** sells ½ or 1 unit of ATM calls depending on the VIX level;
**CMBO** sells an ATM put plus a 2% OTM call (Cboe release 2015, opened). Gross premium averaged 1.7% a month for BXM
and 0.9% for BXY since May 2006; the betas of BXM, BXMD, PUT and CMBO ranged from 0.57 to 0.82
([Cboe, Moran, 20 Jul 2021](https://www.cboe.com/insights/posts/benchmark-indices-series-income-generation-and-smoother-returns-with-cboes-bxm-bxmd-put-and-cmbo-indices),
opened; PRACTITIONER).

- **Whaley (2002), "Return and Risk of CBOE Buy Write Monthly Index"**, *Journal of Derivatives* 10(2):35-42, doi
  10.3905/jod.2002.319194 (Crossref confirmed). Cboe commissioned the index (Wikipedia, opened). Content not read.
  As reported by a later study (excerpt, **UNVERIFIED**): June 1988 to December 2001, BXM 1.12% a month against 1.19%
  for the S&P 500, with volatility 2.66% against 4.10% a month.
- **Feldman and Roy (2005)**, *Journal of Investing* 14(2):66-83, doi 10.3905/joi.2005.517177; **Kapadia and Szado
  (2007)**, "The Risk and Return Characteristics of the Buy-Write Strategy on the Russell 2000 Index", *Journal of
  Alternative Investments* 9(4):39-56, doi 10.3905/jai.2007.682735 (both Crossref confirmed; content not read).
  Excerpts only (**UNVERIFIED**): Russell 2000 buy-write, January 1996 to November 2006, beat the index risk-adjusted,
  about two-thirds of the return at half the volatility; one-month calls beat two-month calls; a 2011 update says the
  cumulative advantage holds "if we disregard transaction costs".
- **Israelov (2014), "Covered Call Strategies: One Fact and Eight Myths"**, *Financial Analysts Journal* 70(6):23-31
  (RePEc listing in search results; the
  [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Covered-Call-Strategies-One-Fact-and-Eight-Myths),
  opened, lists Israelov). **PRACTITIONER (AQR).** Abstract only.
  - Covered calls express a view on a security and on its volatility. They earn "income" only the way any strategy
    does, by holding a risk premium or a mispriced asset. Claims of a downside buffer or free income are myths.
  - Covered calls can stand alone when implied volatility is high relative to expectations.
- **Israelov and Nielsen (2015), "Covered Calls Uncovered"**, *Financial Analysts Journal* 71(6):44-57. Authors at
  AQR (editor's note, per search). **PRACTITIONER.** Read: the
  [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Covered-Calls-Uncovered) (opened; it lists only
  Israelov) and [Quantpedia's summary](https://quantpedia.com/covered-calls-uncovered/) (opened).
  - Data: strategies that mimic BXM and BXY; sample period not on the pages.
  - A covered call = passive equity + short volatility + **equity reversal** (it sells after rises and buys after
    falls, through the option's convexity).
  - Short volatility: under 10% of the risk, about 2% a year of return, Sharpe near 1.0. Equity reversal: about a
    quarter of an ATM covered call's risk, little reward, largest just before expiry.
  - Their fix (daily delta-hedging of the reversal) raised the Sharpe and cut the downside beta (no figures on the
    pages).
- **Covered calls against cash-secured puts.** By put-call parity, owning the index and selling a call is nearly the
  same position as selling a put at the same strike and expiry and holding cash. The published differences come from
  construction: the expiration-morning timing (Israelov 2017, Family 1), strike choice (BXM's call against PUT's put)
  and the ETF mechanics below. "Theory says a covered call and a cash-secured put at the same strike and expiration
  should pay out nearly the same" (dividend.com, excerpt).
  - **Early exercise and dividends (Cboe, 15 Apr 2024,
    [page](https://www.cboe.com/insights/posts/dont-get-stuck-paying-the-dividend-on-your-short-trade), opened;
    PRACTITIONER).** All equity and ETF options are American. SPY options "often" see early exercise before the
    quarterly ex-dividend date when an in-the-money call's dividend exceeds its remaining time value; the call writer
    then owes the shares and the dividend. XSP is European: assignment only at expiry.
  - **Settlement and tax (Cboe, 1 Jun 2023,
    [page](https://www.cboe.com/insights/posts/why-trade-xsp-vs-spy-a-breakdown-of-the-benefits), opened;
    PRACTITIONER).** SPY options settle in shares; XSP in cash. Both have weekly expiries and settle at the close. XSP
    "may qualify" for 60/40 tax treatment (Cboe's claim).
- **Single-stock covered calls and puts.**
  - **Hemler and Miller (2015)**, Options Industry Council study (**PRACTITIONER-funded**), excerpts only
    (**UNVERIFIED**): ten stocks common in 401(k) plans, 2003-2013; a covered combination (covered call plus
    cash-secured put) ranked first on four risk-adjusted measures; the authors warn that CAPM-style measures mislead
    for options (Leland 1999).
  - **Doran and Fodor (2007)**, working paper, via
    [CXO, 2 Oct 2007](https://www.cxoadvisory.com/equity-options/strategies-for-investing-in-options-of-individual-stocks/)
    (opened): 213 mostly large growth firms, January 1996 to July 2006. Selling single-stock puts (with leverage) paid;
    buying puts and calls generally lost; gains related to idiosyncratic volatility; wider percentage spreads limited
    profits further out of the money.

**Verdict: WEAKENED** (index covered calls). The same premium as put-writing plus an unpaid timing bet, and the ETFs
that run it have lagged both their own benchmarks and beta-matched mixes (Family 6).

---

## Family 3. The academic premium: size, strike, expiry, index against single stock

### 3a. Is there a premium in index options at all?

- **Coval and Shumway (2001), "Expected Option Returns"**, *Journal of Finance* 56(3):983-1009, doi
  [10.1111/0022-1082.00352](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:983-1009). Peer-reviewed.
  Abstract only (opened).
  - Under mild assumptions, expected put returns are below the risk-free rate and **rise with the strike** (so deep
    OTM puts are the worst buys). S&P index options show this.
  - Zero-beta ATM straddles lose about **3% a week** on average, pointing to a priced factor such as stochastic
    volatility. Robust to nonsynchronous trading, beta errors, sample period and frequency (per the abstract).
- **Bakshi and Kapadia (2003a), "Delta-Hedged Gains and the Negative Market Volatility Risk Premium"**, *Review of
  Financial Studies* 16(2):527-566, doi
  [10.1093/rfs/hhg002](https://ideas.repec.org/a/oup/rfinst/v16y2003i2p527-566.html). Peer-reviewed. Abstract only
  (opened). Delta-hedged long S&P 500 options "underperform zero"; the shortfall is smaller for OTM options and larger
  when volatility is higher. Evidence for a negative market volatility risk premium, after allowing for jump fears.
- **Carr and Wu (2009), "Variance Risk Premiums"**, *RFS* 22(3):1311-1341, doi
  [10.1093/rfs/hhn038](https://ideas.repec.org/a/oup/rfinst/v22y2009i3p1311-1341..html). Peer-reviewed. Abstract only
  (opened). Builds synthetic variance swap rates from option portfolios for five stock indexes and 35 stocks and
  measures the premium as realized minus swap rate. Sizes not on the page. Wikipedia (opened) reports that CAPM and
  Fama-French factors do not explain variance swap excess returns.
- **Bollerslev, Tauchen, Zhou (2009), "Expected Stock Returns and Variance Risk Premia"**, *RFS* 22(11):4463-4492, doi
  10.1093/rfs/hhp008. Read: the
  [Federal Reserve FEDS 2007-11 page](https://www.federalreserve.gov/econres/feds/expected-stock-returns-and-variance-risk-premia.htm)
  (opened; that version lists Bollerslev and Zhou). Quarterly 1990-2005: the premium explains over 15% of quarterly
  market excess returns; a high premium predicts high returns. Covered in the earlier note; here it matters as a state
  variable.
- **Broadie, Chernov, Johannes (2009), "Understanding Index Option Returns"**, *RFS* 22(11):4493-4529, doi
  [10.1093/rfs/hhp032](https://econpapers.repec.org/RePEc:oup:rfinst:v:22:y:2009:i:11:p:4493-4529). Peer-reviewed.
  Abstract (opened) and
  [CXO 2007 summary](https://www.cxoadvisory.com/equity-options/abnormal-returns-from-selling-index-put-options/)
  (opened).
  - The large returns to writing OTM puts are **statistically insignificant** against Black-Scholes or Heston models,
    because put returns are so noisy. Straddle and delta-hedged returns fit jump risk premia and estimation risk.
  - CXO: monthly S&P futures options held to expiry, August 1987 to June 2005 (215 months); ATM puts about -30% a
    month to the buyer.
- **Driessen and Maenhout (2004 working paper), "A Portfolio Perspective on Option Pricing Anomalies"**, via the same
  CXO page (opened; paper not opened). January 1987 to June 2001: OTM puts (96% strike) -41% a month, ATM straddles
  -13% a month, S&P futures +1.3% a month; significant after transaction costs and margin, per the authors.
- **Santa-Clara and Saretto (2009), "Option strategies: Good deals and margin calls"**, *Journal of Financial Markets*
  12(3):391-417 ([IDEAS](https://ideas.repec.org/a/eee/finmar/v12y2009i3p391-417.html), opened). Peer-reviewed. Read:
  the published abstract, the [2004 working-paper abstract](https://ideas.repec.org/p/cdl/anderf/qt0499w44p.html)
  (opened) and [CXO, 11 Oct 2006](https://www.cxoadvisory.com/equity-options/good-deals-in-broad-market-index-options/)
  (opened).
  - Data: CME S&P 500 options January 1985 to May 2001; CBOE January 1996 to May 2004.
  - Short straddles and strangles: annual Sharpe about 2 before costs and margin. A short near-maturity OTM strangle:
    1.83, falling to **0.16** after costs and margin calls.
  - "Margin calls force investors out of a trade precisely when it is losing money." With margin calls, "the Sharpe
    ratio of some of the best strategies" turns negative. The effect is stronger for more aggressive writing.
  - Jump risk explains the returns only with implausibly frequent crashes.
- **Constantinides, Jackwerth, Savov (2013), "The Puzzle of Index Option Returns"**, *Review of Asset Pricing Studies*
  3(2):229-257, doi [10.1093/rapstu/rat004](https://econpapers.repec.org/RePEc:oup:rasset:v:3:y:2013:i:2:p:229-257.).
  Peer-reviewed. Abstract only (opened).
  - Portfolios rebalanced daily to fixed maturity, moneyness and **unit beta** ("leverage-adjusted"). A working-paper
    excerpt: over 1986-2007, leverage-adjusted returns fall as the strike rises (UNVERIFIED).
  - Crisis factors (price jumps, volatility jumps, liquidity) explain the cross-section; "the alphas of short-maturity
    out-of-the-money puts become economically and statistically insignificant."
- **Chambers, Foy, Liebner, Lu (2014), "Index Option Returns: Still Puzzling"**, *RFS* 27(6):1915-1928, doi
  [10.1093/rfs/hhu020](https://ideas.repec.org/a/oup/rfinst/v27y2014i6p1915-1928..html). Peer-reviewed. Abstract only
  (opened). 1987-2012, including high-volatility periods: put returns are "generally" inconsistent with option
  pricing models, so buying OTM puts for tail protection carries "a substantial premium".
- **Dew-Becker, Giglio, Le, Rodriguez (2017), "The price of variance risk"**, *Journal of Financial Economics*
  123(2):225-250, doi
  [10.1016/j.jfineco.2016.04.003](https://econpapers.repec.org/RePEc:eee:jfinec:v:123:y:2017:i:2:p:225-250).
  Peer-reviewed. Abstract only (opened). 1996-2014: hedging news about **future** variance was costless on average at
  horizons from one quarter to 14 years; only unexpected, **transitory** realized variance was priced.
- **Dew-Becker and Giglio (2023), "Risk Preferences Implied by Synthetic Options"**, NBER w31833
  ([page](https://nber.org/papers/w31833), opened). Working paper. Synthetic (dynamically replicated) options had CAPM
  alphas near zero over 1926-2022, unlike traded options. "Over the last 15 years, returns on traded options have
  converged to those on synthetic options, with the variance risk premium shrinking towards zero, while various
  drivers of the cost and risk of hedging options exposures have declined."
- **Dew-Becker and Giglio (2025), "The Decline of the Variance Risk Premium: Evidence from Traded and Synthetic
  Options"**, Federal Reserve Bank of Chicago WP 2025-17, doi 10.21033/wp-2025-17
  ([page](https://www.chicagofed.org/publications/working-papers/2025/2025-17), opened). Working paper. Abstract
  only; the PDF did not render.
  - "Over the past 15 years, option alphas have become indistinguishable from zero."
  - An intermediary-based model explains both the old premium and its decline. No numbers on the page.
- **Faias and Santa-Clara (2017), "Optimal Option Portfolio Strategies: Deepening the Puzzle of Index Option
  Mispricing"**, *Journal of Financial and Quantitative Analysis* 52(1):277-303
  ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i01p277-303_00.html), opened). Peer-reviewed. Abstract only.
  Out of sample, with "realistic transaction costs", an optimized portfolio of European options held to expiry had a
  Sharpe of 0.82 and positive skew, mostly from mispricing **between** options, not from jump or volatility premia.
- **Ilmanen (2012), "Do Financial Markets Reward Buying or Selling Insurance and Lottery Tickets?"**, *Financial
  Analysts Journal* 68(5):26-36, doi
  [10.2469/faj.v68.n5.7](https://ideas.repec.org/a/taf/ufajxx/v68y2012i5p26-36.html). AQR author (**PRACTITIONER**).
  Abstract only (opened). Selling insurance and lottery-like payoffs has earned long-run gains across many markets;
  "Bearing small risks is often well rewarded, bearing large risks not." In a 2013 reply (excerpt, UNVERIFIED) he says
  such selling suffers sharp losses in bad times and that he did not recommend it.
- **Israelov (2019), "Pathetic Protection: The Elusive Benefits of Protective Puts"**, *Journal of Alternative
  Investments* (Winter 2019; AQR page dated 31 Dec 2018,
  [page](https://www.aqr.com/Insights/Research/White-Papers/Pathetic-Protection-The-Elusive-Benefits-of-Protective-Puts),
  opened). **PRACTITIONER.** Summary only. Puts cut drawdowns less than simply holding less equity; with a volatility
  premium they can raise drawdowns and volatility per unit of return; they help only when drawdowns line up with the
  option's life. (Alpha Architect, excerpt: cutting equity beat puts 97-100% of the time; UNVERIFIED.)
- **Gârleanu, Pedersen, Poteshman (2009), "Demand-Based Option Pricing"**, *RFS* 22(10):4259-4299, doi
  [10.1093/rfs/hhp005](https://econpapers.repec.org/RePEc:oup:rfinst:v:22:y:2009:i:10:p:4259-4299). Peer-reviewed.
  Abstract only (opened). End-user demand raises an option's price in proportion to the variance of its unhedgeable
  part. Demand helps explain the expensiveness and skew of index options and the expensiveness of single-stock options.
  That end users are net long index puts is in a working-paper excerpt only (UNVERIFIED).
- **Chen, Joslin, Ni (2019), "Demand for Crash Insurance, Intermediary Constraints, and Risk Premia in Financial
  Markets"**, *RFS* 32(1):228-265 ([IDEAS](https://ideas.repec.org/a/oup/rfinst/v32y2019i1p228-265..html), opened).
  Peer-reviewed. Abstract only. Measures dealer constraints from trading in deep OTM index puts. Tighter constraints go
  with more expensive options, higher risk premia across assets, worse funding liquidity and dealer deleveraging.
- **Mechanism, as the literature states it.** Investors want crash insurance and pay for it (Gârleanu et al.;
  Ilmanen). Dealers who sell it need compensation for unhedgeable jump risk and for their own capital limits (Chen et
  al.; Cao and Han). The premium persists because frictions and margin keep outsiders from competing it away
  (Santa-Clara and Saretto; Driessen, Maenhout, Vilkov). Dew-Becker and Giglio tie its recent decline to cheaper and
  less risky hedging for intermediaries.

**Verdict on the index premium: WEAKENED.** Measured in every sample from the late 1980s to 2012, statistically fragile
for OTM puts, and shrinking toward zero over the last 15 years in the newest academic work.

### 3b. Which strike pays most per unit of risk

- **Israelov and Tummala (2017), "Which Index Options Should You Sell?"**, AQR working paper. **PRACTITIONER.** Read:
  the [AQR page](https://www.aqr.com/Insights/Research/Working-Paper/Which-Index-Options-Should-You-Sell) (opened; it
  lists only Israelov, dated 7 Jul 2017) and
  [CXO, 18 Jul 2017](https://www.cxoadvisory.com/equity-options/best-index-options-to-sell) (opened; it lists Israelov
  and Tummala).
  - Data: S&P 500 options with standard monthly expiries, late March 1996 to December 2015. Short **delta-hedged**
    puts and calls from -2.5 to +1.0 standard deviations of moneyness; maturities 1-12 months; hedged daily with
    futures. **Gross of costs.**
  - Returns: shorter maturities mostly beat longer ones; near-the-money beat deep OTM; puts mostly beat calls; highest
    for short-maturity, moderately OTM options.
  - Risk: OTM and longer maturities have lower volatility, but near-the-money options have **smaller stress-test
    losses** (a 20% one-day fall) than OTM ones.
  - Per unit of stress loss: front-month, near to moderately below the money. Per unit of volatility: nearest-month,
    deep OTM puts. Similar in two equal subperiods.
- **Schwalbach and McClelland (2018)** (Family 1): 5% OTM best risk/return among fully collateralised 30-day puts.
- **Coval and Shumway (2001)**, **Bondarenko** (secondhand) and **Driessen and Maenhout**: per dollar of premium, OTM
  puts lose the most for buyers (sellers gain the most per premium dollar). **Broadie et al.** and **Constantinides et
  al.**: those OTM gains are statistically weak or explained by crisis factors.
- **Bakshi and Kapadia (2003a)**: the delta-hedged shortfall is smaller for OTM options.
- **Cboe**: 2% OTM calls (BXY) collected about half the premium of ATM calls (0.9% against 1.7% a month, since May
  2006). BXMD (30-delta calls) returned 10.66% a year over mid-1986 to 2015 against 10.13% for PUT (Black and Szado
  2016). An excerpt says BXMD "roughly doubled" BXM's performance since September 2002 (Nasdaq Dorsey Wright;
  UNVERIFIED).
- **Santa-Clara and Saretto**: frictions bite harder the more aggressively one writes.

**Verdict: CONTESTED.** Near-the-money wins per unit of crash loss, deep OTM per unit of ordinary volatility and per
premium dollar, and the deep-OTM gains are statistically fragile.

### 3c. Which expiry: monthly, weekly or daily

- **Monthly against longer:** shorter maturities beat longer at the same moneyness (Israelov and Tummala, gross);
  one-month Russell 2000 calls beat two-month (Kapadia and Szado, excerpt); 30-day puts did best (Schwalbach and
  McClelland); only transitory variance is priced (Dew-Becker et al. 2017).
- **Weekly against monthly:** WPUT collected 37.1% a year against 22.1% (2006-2018) but returned less (5.6% against
  6.6%, 2006-2015), with lower volatility, beta and drawdown and a similar Sharpe (Bondarenko 2016, 2019). It trades
  52 times a year instead of 12.
- **Andersen, Fusari, Todorov (2017), "Short-Term Market Risks Implied by Weekly Options"**, *Journal of Finance*
  72(3):1335-1385
  ([Kellogg page](https://www.kellogg.northwestern.edu/academics-research/research/detail/2017/short-term-market-risks-implied-by-weekly-options/),
  opened). Peer-reviewed. Abstract only. Weekly options isolate short-term crash risk; the shape of the left tail
  moves in ways the volatility level does not show, and it predicts equity returns.
- **Jones and Shemesh (2018), "Option Mispricing around Nontrading Periods"**, *JF* 73(2):861-900, doi
  [10.1111/jofi.12603](https://ideas.repec.org/a/bla/jfinan/v73y2018i2p861-900.html). Peer-reviewed. Abstract only
  (opened). Option returns are significantly lower over nontrading periods, mostly weekends; risk does not explain it;
  it is persistent mispricing of variance during market closures.
- **Muravyev and Ni (2020), "Why do option returns change sign from day to night?"**, *JFE* 136(1):219-238, doi
  [10.1016/j.jfineco.2018.12.006](https://ideas.repec.org/a/eee/jfinec/v136y2020i1p219-238.html). Peer-reviewed.
  Abstract only (opened). Delta-hedged S&P 500 index options: -0.7% a day on average; close to open -1%, open to close
  +0.3%. The same pattern holds across maturities, moneyness and equity options. Option prices do not reflect that
  volatility is much higher during the day than overnight.
- **Daily (0DTE):** Vilkov (2023), "0DTE Trading Rules", SSRN 4641356, read via
  [CXO, 20 Dec 2023](https://www.cxoadvisory.com/?p=45017) (opened): S&P 500 0DTE options, September 2016 to May
  2023, positions opened at 10:00 and held to 16:00. "Simple unhedged 0DTE S&P 500 Index option strategies seldom paid
  off gross of costs"; the variance premium was positive "but tiny". Secondary readings of the paper conflict (one
  says compensation exists for selling same-day variance). Bandi, Fusari and Renò, "0DTE Option Pricing" (2023; JHU
  [page](https://carey.jhu.edu/news/risk-reward-insights-0dte-option-trading), opened) estimate 0DTE risk premia
  for 2014-2023; no sizes on the page. S2 covers 0DTE.

**Verdict: CONTESTED.** One month or shorter beats longer in every study read, but weekly trades more premium for less
return at a similar Sharpe, and daily shows only a tiny premium.

### 3d. Index against single-stock options

- **Bakshi and Kapadia (2003b), "Volatility Risk Premiums Embedded in Individual Equity Options: Some New Insights"**,
  *Journal of Derivatives* 11(1):45-54, doi 10.3905/jod.2003.319210. Read: a
  [RealVol summary](https://www.realvol.com/volatilityblog/?p=389) (opened). 25 stocks. Single-stock options embed a
  negative market volatility premium "much smaller" than the index's; idiosyncratic volatility is not priced; implied
  exceeds historical volatility for both, by much less for single stocks.
- **Driessen, Maenhout, Vilkov (2009), "The Price of Correlation Risk: Evidence from Equity Options"**, *JF*
  64(3):1377-1406, doi
  [10.1111/j.1540-6261.2009.01467.x](https://ideas.repec.org/a/bla/jfinan/v64y2009i3p1377-1406.html). Peer-reviewed.
  Abstract only (opened). S&P 100 index options and options on all members: correlation risk is priced (index options
  are dear because correlations jump in crashes). "The correlation risk premium cannot be exploited with realistic
  trading frictions." A companion paper says individual variance risk "is not priced on average" (excerpt,
  UNVERIFIED).
- **Goyal and Saretto (2009), "Cross-section of option returns and volatility"**, *JFE* 94(2):310-326
  ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v94y2009i2p310-326.html), opened). Peer-reviewed. Abstract only. Long
  options on stocks whose historical volatility is far above implied, short those far below: a significant average
  monthly return (gross), robust across conditions and liquidity groups. Sizes and sample not on the page.
- **Cao and Han (2013), "Cross section of option returns and idiosyncratic stock volatility"**, *JFE* 108(1):231-249,
  doi [10.1016/j.jfineco.2012.11.010](https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:1:p:231-249).
  Peer-reviewed. Abstract only (opened). Delta-hedged equity option returns fall steadily as idiosyncratic volatility
  rises (dealers charge more for options they find costly to hedge); limits-to-arbitrage controls cut the effect by
  about 40%.
- Fund outcomes for single-stock option selling are in Family 6 (YieldMax).

**Verdict: CONTESTED.** The average single-stock premium is small (Bakshi and Kapadia 2003b; Driessen et al.), while
sorted single-stock strategies earn gross profits (Goyal and Saretto; Cao and Han).

---

## Family 4. Defined-risk structures: put spreads, iron condors, butterflies

- **The indexes (Cboe, PRACTITIONER).**
  - **CNDR** (S&P 500 Iron Condor): sells a monthly OTM put and call and buys further-OTM wings, with one-month
    T-bills. Deltas: sold about 0.15 and bought about 0.05 in the 2015 launch release; sold about 0.20 and bought about
    0.05 in the 2021 description
    ([Cboe, Moran, 26 Jul 2021](https://www.cboe.com/insights/posts/benchmark-indices-series-volatility-management-with-cboes-bfly-and-cndr-indices/),
    opened). **The two Cboe pages conflict.**
  - **BFLY** (S&P 500 Iron Butterfly): sells a monthly ATM put and call, buys 5% OTM wings, one-month T-bills.
  - **CLLZ** (zero-cost put-spread collar): long index, long a put spread between 2.5% and 5% OTM, paid for by a
    short OTM call. No standalone put credit-spread index was found.
- **Performance.**
  - Black and Szado (2016, Cboe release, opened): mid-1986 to 2015, CNDR volatility 7.23% (PUT 10.16%). Months with
    losses worse than 6%: S&P 500 15, CNDR 10, BFLY 2. Annual returns for CNDR and BFLY are not in the opened text.
  - Cboe 2021: largest monthly peak-to-trough drawdown over 35 years: CNDR 19%, BFLY 47.1%, S&P 500 51%. 59% of CNDR's
    months returned between 0% and 2%. Dates not given.
- **What the wing costs.** No opened study measures the net effect for put spreads. What the literature says about
  the bought leg:
  - Expected put returns rise with the strike, so the lower-strike wing has the worst expected return per dollar
    (Coval and Shumway 2001).
  - OTM tail protection carries "a substantial premium" (Chambers et al. 2014); puts are weak protection once a
    volatility premium is charged (Israelov 2019).
  - Against that, the OTM-put overpricing is statistically fragile (Broadie et al.; Constantinides et al.).
- **McKeon (2016), "Option spread trades: Returns on directional and volatility trades"**, *Journal of Asset
  Management* 17(6):422-433, doi 10.1057/jam.2016.6 (Crossref confirmed). Content not read (**UNVERIFIED**). An excerpt
  mentions high average returns, strong negative skew for short-volatility spreads and positive skew for long ones.

**Verdict: CONTESTED.** The only long records are Cboe's own (gross, back-filled, lower volatility), the bought wing
is the dearest option on the surface, and no peer-reviewed put-spread study was found.

---

## Family 5. Out of sample and after publication

**PUT against the S&P 500 at successive publication dates (annual compound returns since mid-1986; gross index).**

| Through | PUT | S&P 500 | Source |
|---|---|---|---|
| Oct 2008 | 10.32% | 8.77% | Ennis Knupp via Wikipedia (UNVERIFIED at source; ends near a market low, which flatters PUT) |
| Dec 2015 | 10.13% | 9.85% | Bondarenko 2016 (Cboe release) |
| Dec 2018 | about 9.5% (derived from +1,835% cumulative) | not given | Bondarenko 2019 (Cboe summary) |
| Aug 2023 | 9.40% | 9.91% | Belmont 2023 (Cboe guest post) |

- **Derived** from the 2015 and August 2023 rows: January 2016 to August 2023, PUT about **6.6% a year** against
  about **10.1%** for the S&P 500. This is my arithmetic; the two sources may use different S&P 500 series. A raw
  comparison ignores PUT's beta of about 0.56.
- **Calendar years, excerpts only (UNVERIFIED; Cboe factsheet):** PUT -7.7% (2022), +14.3% (2023), +17.8% (2024);
  S&P 500 total return -18.1%, +26.3%, +25.0%. PUT 1-, 3-, 5- and 10-year annualized returns to 30 September 2025:
  8.3%, 14.5%, 11.2%, 8.0%. The 2024 figure agrees with Wysocki (2025), who reports +17.93%.
- **October 2026:** PUT +0.4%, BXM -0.2%, S&P 500 -0.9% (Cboe Index Insights, opened).

**The academic premium after its samples.**
- Coval-Shumway, Bakshi-Kapadia, Broadie et al. (to 2005), Constantinides et al. (to 2007 in the working paper),
  Chambers et al. (to 2012): a premium in every sample.
- Dew-Becker and Giglio (2023, 2025): over the last 15 years, traded index option alphas near zero and the variance
  premium shrinking toward zero.
- Israelov and Tummala: similar results in the two halves of 1996-2015.

**February 2018 ("Volmageddon").**
- **BIS Quarterly Review, March 2018**, "The equity market turbulence of 5 February: the role of exchange-traded
  volatility products" ([page](https://www.bis.org/publ/qtrpdf/r_qt1803t.htm), opened). S&P 500 about -4% (-4.2% on
  the day). VIX +20 points, its largest one-day rise since 1987, driven mainly by the mechanics of options and VIX
  futures. Leveraged and inverse VIX products all had to buy VIX futures before 16:15; about 115,862 contracts traded
  in one minute around 16:08, roughly a quarter of the market. XIV lost 84% and was terminated (its prospectus allowed
  it after an 80% loss). Lesson stated: "collecting pennies in front of a steamroller".
- **Augustin, Cheng, Van den Bergen (2021), "Volmageddon and the Failure of Short Volatility Products"**, *Financial
  Analysts Journal* 77(3):35-51, doi
  [10.1080/0015198X.2021.1913040](https://ideas.repec.org/a/taf/ufajxx/v77y2021i3p35-51.html). Abstract only
  (opened). Hedge and leverage rebalancing create risk when markets are concentrated and volatile; the episode
  resembles portfolio insurance.
- For the cash-secured index products, I found no February 2018 return in an opened source. Cboe reports aggregate 2018
  premiums of 16.6% (PUT) and 35.6% (WPUT)
  ([Cboe, 17 Jan 2019](https://www.cboe.com/insights/posts/key-cboe-benchmark-indexes-using-spx-options-offer-strong-risk-adjusted-returns/),
  opened).

**2020.** Excerpts only (UNVERIFIED): PortfoliosLab pages give a PUT drawdown of 24.9% (February to March 2020) and,
elsewhere, 28.9% with the trough on 23 March 2020; the two pages disagree. In February 2020 PUT sold a 3,340 put with
a 1.5% premium buffer (WisdomTree blog, opened).

**2022 and 2023-2026.**
- Cboe (Mandy Xu, 13 Mar 2024,
  [page](https://www.cboe.com/insights/posts/are-option-income-funds-suppressing-volatility), opened; PRACTITIONER):
  VIX averaged 26 (2022), 17 (2023), 13.5 (2024 to date); realized 24% and 13%; so VIX minus realized was 1.5 points
  in 2022 and 3.6 in 2023.
- Risk.net (Tom Adlard, 30 Oct 2025,
  [page](https://risk.net/comment/7962398/the-curious-case-of-the-missing-volatility-risk-premium), opened teaser,
  paywalled): "since the market turmoil of the Covid pandemic, the average short-term risk premium embedded in S&P 500
  volatility has fallen to zero" (view attributed to Capstone; measure not shown).

**Have more sellers shrunk it?**
- Derivative-income fund assets grew from $20 billion (2019) to over $120 billion; the Cboe author finds "no
  compelling evidence" that they suppress volatility, because the premium widened in 2023 and call skew was near
  record highs (Cboe 2024, PRACTITIONER).
- The BIS (March 2024, in the earlier note) calls dealer hedging of yield-enhancing products "presumably more likely"
  than 0DTE to explain low VIX ("suggestive").
- Wang (March 2025), "Flow-Induced Demand Pressure from Option-Trading ETFs" (AFA page; PDF did not render;
  **UNVERIFIED**): option-trading ETF assets grew more than 120-fold since 2018; demand pressure moves implied
  volatility, differently by moneyness and option type.
- Dew-Becker and Giglio attribute the decline to cheaper, less risky hedging for intermediaries, not to seller
  supply as such.

**Verdict for the post-publication record: WEAKENED.** PUT went from leading the S&P 500 (to 2015) to lagging it (to
2023), and the strongest academic evidence puts the recent alpha near zero, while practitioner gap measures disagree.

---

## Family 6. Funds launched to capture the premium, and the blow-ups

**Funds (net of fund fees unless noted).**
- **WisdomTree CBOE S&P 500 PutWrite Strategy Fund (PUTW).** Launched 24 Feb 2016 to track PUT (excerpts). On 24 Oct
  2022 it switched to the Volos U.S. Large Cap Target 2.5% PutWrite Index
  ([WisdomTree, Saltiel, 23 Dec 2022](https://www.wisdomtree.com/us/insights/blog/the-new-strategy-behind-putw),
  opened; PRACTITIONER).
  - New rules: SPY puts, two expiries of about 50% each, sold on the first or third Friday for about five to six
    weeks, closed a week before expiry. The ATM strike is used if its premium exceeds 2.5%, otherwise the strike whose
    premium is closest to 2.5%.
  - Stated reasons: spread out path dependence, improve up- and down-capture, give a steadier distribution. PUT
    collected 11.07% aggregate premium in 2017 and under 1% per roll in 2019.
  - Renamed WisdomTree Equity Premium Income Fund (WTPI) in April 2025; expense ratio 0.44% (excerpts, UNVERIFIED). An
    excerpt gives a median tracking difference of 2.50 (period and units unclear; UNVERIFIED).
- **Covered-call ETFs: PBP, XYLD, QYLD, FTHI, RYLD.** All five had lower average monthly returns and lower compound
  growth than their own buy-write benchmarks (BXM, BXN, BXRC) from inception to April 2026
  ([CXO, 22 May 2026](https://www.cxoadvisory.com/equity-options/are-equity-index-covered-call-etfs-working/), opened;
  numbers behind a paywall; "descriptive, not a trading test").
- **JPMorgan Equity Premium Income ETF (JEPI).** Launched 20 May 2020. A defensive stock portfolio plus written OTM S&P
  500 calls; $46.14 billion; expense ratio 0.35%
  ([JPMorgan page](https://am.jpmorgan.com/us/en/asset-management/adv/products/jpmorgan-equity-premium-income-etf-etf-shares-46641q332.md),
  opened; PRACTITIONER). NAV return since inception 10.93% a year to 30 Nov 2026 (consistent with the page's 96.86%
  cumulative), against 17.72% a year for the S&P 500 to 30 Sep 2026 (the page's two tables have different dates).
- **Options-based funds as a group: Asness and Villalon (2025), "Rebuffed: A Closer Look at Options-Based
  Strategies"**, AQR
  ([page](https://www.aqr.com/Insights/Research/Perspectives/Rebuffed-A-Closer-Look-at-Options-Based-Strategies),
  opened; PRACTITIONER).
  - 99 funds in three Morningstar categories (options trading, derivative income, defined outcome), January 2020 to
    January 2025, net of fees.
  - Against a mix of the S&P 500 at each fund's own beta plus T-bills: only 14% beat it; more than two-thirds had lower
    return with more risk; 81% had worse drawdowns. None beat the S&P 500's cumulative return; 86% had smaller
    drawdowns than the S&P 500.
  - Their reading: most of the lower risk came from holding less equity, not from the options.
- **Single-stock option-income ETFs (YieldMax, from 2022).** Morningstar (Jeffrey Ptak), as reported by
  [The Daily Upside, 24 Sep 2025](https://www.thedailyupside.com/etf/investing-strategies-etf/morningstar-analysis-points-to-misleading-data-on-yieldmax-etfs/)
  (opened): the average YieldMax investor lost about 11% a year since late 2022 (assuming 80% of distributions
  reinvested). CONY returned 42% a year from August 2023 to April 2025, yet its investors lost $35.5 million; about 83
  cents of each distributed dollar was return of capital; investors' poor timing explains part of it. An excerpt says
  22 of 29 funds' investor returns trailed fund returns by at least 5 points a year (UNVERIFIED).
- **Daily put-selling ETFs (Defiance QQQY, JEPY, IWMY; September 2023).** Excerpts only (UNVERIFIED): severe NAV
  erosion, a reverse split within the first year, later renamed and restructured.

**Blow-ups and what leverage or margin had to do with them.**

| Case | When | What was sold | Loss | Leverage, margin or misreporting in the opened sources |
|---|---|---|---|---|
| LJM Partners / LJM Funds Management (pools, a mutual fund, client accounts) | 5-6 Feb 2018 | "short options trading strategies" (CFTC); a "short volatility trading strategy" (SEC) | over 80% in two days, over $1 billion | From late 2017 delta turned positive and loss vulnerability "more than doubled"; claimed worst daily losses of 20-40% that its own scenarios exceeded ([SEC 2021-89](https://www.sec.gov/news/press-release/2021-89), [CFTC 8392-21](https://www.cftc.gov/PressRoom/PressReleases/8392-21), both opened). Neither release mentions margin. Consent judgments in 2025 (excerpt). |
| OptionSellers.com (James Cordier) | Nov 2018 | naked options on natural-gas futures | client accounts wiped out; clients could owe the broker more | Natural gas rose about 50% in two weeks and about 20% on 14 Nov; accounts at INTL FCStone were liquidated; prices later fell 28% from the peak ([Wolf Street, 17 Dec 2018](https://wolfstreet.com/2018/12/17/us-natural-gas-plunges-unwinds-spike-that-blew-up-hedge-fund/), opened). The broker sought $35.3 million from clients (Bloomberg excerpt, UNVERIFIED). |
| Malachite Capital | Mar 2020 | crash insurance ("small puts") sold to banks | a hole "twice as large as the fund itself" | About $600 million of capital behind bets "upward of $1.5 billion"; borrowed from banks ([Institutional Investor, Orr, 24 Jun 2020](https://www.institutionalinvestor.com/article/2bsx55uaovbhxkwutx2io/portfolio/how-to-lose-a-billion-dollars-without-really-trying), opened). Margin calls from counterparties including BNP Paribas (Bloomberg via [Financial Planning, 18 Mar 2020](https://www.financial-planning.com/articles/former-goldman-sachs-traders-hedge-fund-to-shut-after-volatility-bets-go-awry), opened). |
| Allianz GI Structured Alpha | Mar 2020 | "a complex options trading strategy" | investors lost over $5 billion (SEC); an excerpt says $3.2 billion of principal | A crash-loss figure in a risk report changed from -42.15% to -4.15%; a day's loss smoothed from -18.26% to -9.26%; over $1 billion to the SEC and over $5 billion restitution with Allianz SE ([SEC 2022-84](https://www.sec.gov/news/press-release/2022-84), opened). Hedging claims per the complaint (excerpt). |
| XIV (Credit Suisse inverse VIX ETN) | 5 Feb 2018 | daily-rebalanced short VIX futures | -84%, terminated | Daily leverage rebalancing in a crowded market (BIS 2018, opened). |

- Santa-Clara and Saretto's mechanism (margin calls force exits when losing) appears in OptionSellers and Malachite.
  LJM and Allianz are, per the regulators, cases of risk raised or misreported. XIV is a structure that had to buy
  into the spike.
- A fully cash-secured short put has none of these channels: its worst loss is strike x 100 minus the premium, known
  at entry, and it cannot be margin-called (contract arithmetic). PUT, which is cash-secured, fell 32.7% in the
  2007-2009 window against 50.9% for the S&P 500.

**Verdict on funds as a way to earn it: WEAKENED.** Real funds lagged their own benchmarks and, over 2020-2025, mostly
lagged a beta-matched mix; the flagship put-write fund changed index; the blow-ups came from leverage, size or
misreporting that the lab's rules exclude.

---

## Family 7. State variables the literature names

| Variable | Direction found | Source (tier T1 unless marked) |
|---|---|---|
| VIX level / volatility level | Delta-hedged buyers lose more when volatility is higher (sellers earn more) | Bakshi and Kapadia 2003a (abstract) |
| A rise in risk | The VIX-futures premium falls or stays flat when ex ante risk rises, then rises later; falling premiums predict higher later risk | Cheng 2019, *RFS* 32(1):180-227, doi [10.1093/rfs/hhy062](https://ideas.repec.org/a/oup/rfinst/v32y2019i1p180-227..html) (abstract) |
| Implied minus realized (the premium itself) | A high premium predicts higher stock returns over the next quarter | Bollerslev-Tauchen-Zhou 2009; earlier note |
| VIX term structure slope | SLOPE predicts excess returns of variance swaps, VIX futures and S&P 500 straddles at all maturities, beyond other premium proxies; **sign not on the opened page** | Johnson 2017, *JFQA* 52(6):2461-2490 ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i06p2461-2490_00.html), abstract) |
| Dealer constraints | Tighter constraints: dearer options, higher premia | Chen, Joslin, Ni 2019 |
| End-user demand for puts | More demand: dearer index options, steeper skew | Gârleanu, Pedersen, Poteshman 2009 |
| Short-term tail shape | Varies apart from the volatility level; predicts equity returns | Andersen, Fusari, Todorov 2017 |
| Time of day and weekends | Option buyers lose overnight and over weekends, gain intraday | Muravyev and Ni 2020; Jones and Shemesh 2018 |
| Idiosyncratic volatility (single stocks) | Higher idiosyncratic volatility: lower delta-hedged returns to buyers | Cao and Han 2013 |
| VIX as a timing tool | VIX used to improve buy-write and put-write returns | Malkiel, Rinaudo, Saha 2018, *Journal of Derivatives* 26(2):38-49, doi 10.3905/jod.2018.26.2.038 (Crossref; content **UNVERIFIED**) |
| Hedging cost for intermediaries | Lower costs and risks of hedging go with the premium's decline | Dew-Becker and Giglio 2023 (abstract) |
| Market direction (raw returns) | PUT beat the S&P 500 in 95% of rolling years when the S&P 500 fell, less often when it rose | Belmont 2023 (PRACTITIONER) |

---

## Conflicting findings

- **Is the index premium still there?** Dew-Becker and Giglio (alphas near zero for 15 years; premium shrinking to
  zero) and Risk.net/Capstone (zero since Covid) against Cboe (gap 3.6 points in 2023), Belmont (3.33 points since
  2013), Patel et al. 2024 and Black and Szado 2022 (abnormal returns; samples not seen). The measures differ: return
  after beta against implied-minus-realized volatility.
- **Are OTM index puts overpriced?** Yes per Coval-Shumway, Bondarenko, Chambers et al. (to 2012); not significantly per
  Broadie et al.; explained by crisis factors per Constantinides et al.
- **Best strike.** Near the money (per unit of crash loss; Israelov and Tummala) against deep OTM (per unit of
  volatility; same paper) against 5% OTM (Schwalbach and McClelland).
- **Weekly against monthly.** More premium and smaller drawdown for weekly; more return for monthly (Bondarenko).
- **Do costs kill it?** Santa-Clara and Saretto (Sharpe 1.83 to 0.16), Hong et al. ("significantly reduced"), Fallon et
  al. (47% of gross) against Driessen and Maenhout (significant after costs and margin) and Faias and Santa-Clara
  (0.82 out of sample after costs, from relative mispricing).
- **Do option-income funds suppress volatility?** BIS 2024 ("presumably more likely" than 0DTE) and Wang 2025 (flow
  pressure moves implied volatility; UNVERIFIED) against Cboe 2024 ("no compelling evidence").
- **0DTE premium.** "Positive but tiny" and rules that "seldom paid" (Vilkov via CXO) against a secondary reading that
  same-day variance selling is compensated.
- **CNDR's deltas.** 0.15 sold (Cboe 2015) against 0.20 sold (Cboe 2021).
- **BXM's strike.** At the money (Cboe 2021) against the closest OTM call (search excerpt).
- **PUT's 2020 drawdown.** 24.9% against 28.9% (two PortfoliosLab pages, both excerpts).
- **Authors.** "Which Index Options Should You Sell?": Israelov alone (AQR page) or Israelov and Tummala (CXO).
  "Covered Calls Uncovered": Israelov alone (AQR page) or Israelov and Nielsen (RePEc listing, journal).
- **Allianz losses.** Over $5 billion (SEC press release) against $3.2 billion of principal (excerpt).

## Could not verify (open these before relying on them)

- Full texts of every peer-reviewed paper above (no PDF rendered). In particular: Carr and Wu's premium sizes;
  Constantinides et al.'s sample; Goyal and Saretto's and Cao and Han's sizes and samples; Johnson's sign;
  Dew-Becker and Giglio's numbers.
- Ungar and Moran (2009) content; Whaley (2002) numbers; Kapadia and Szado (2007) content; Black and Szado (2022)
  content; Malkiel, Rinaudo and Saha (2018) content; McKeon (2016) content; Hemler and Miller (2015).
- Cboe PUT methodology (strike rule, VWAP or TWAP window) and the PUT factsheet's calendar-year returns: both PDFs
  returned binary; the facts above come from search excerpts.
- Bondarenko (2016) full text (studylib copy rate-limited).
- PUT and WPUT returns in February 2018, March 2020 and 2022 from an opened source.
- PUTW's rename to WTPI and its tracking record; Defiance 0DTE fund records; the Morningstar YieldMax original.
- Unrendered PDFs saved by this run under
  `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/6e5cf33d-43ab-49aa-a66e-259d5d004a71/tool-results/`:
  `webfetch-1796445663083-8bjbzp.pdf` (Cboe PutWrite methodology), `webfetch-1796445770307-e76hjk.pdf`
  (Santa-Clara and Saretto, working paper), `webfetch-1796445776611-zl1n90.pdf` (Constantinides et al., KOPS copy),
  `webfetch-1796446124707-bryucd.pdf` (Dew-Becker and Giglio 2025), `webfetch-1796446226738-lmadq9.pdf` (Cboe PUT
  factsheet), `webfetch-1796446072726-35819z.pdf` (Wang 2025, AFA copy), `webfetch-1796445748973-c9hplu.pdf`
  (a Todorov paper, not used).
