# Options trading costs: spreads, fees and price improvement (SPY, QQQ, IWM against single-stock options)

_Compiled 2026-12-04 (Friday night, Pacific) by scout S3 for options batch 1 (`research/drafts/options-1/BRIEF.md`). Paper-only
research. Nothing here trades, and no backtest result was looked at._

**Ids checked before starting.**
- Graveyard (`STRATEGY_REGISTRY.md`): the entries that touch options are H010 (own SPY in expiration week), H021 (monthly
  expiration morning) and H033 (VIX settlement Wednesdays). All are REJECTED and none bought or sold an option.
- Memory (`research/memory/README.md`, `lessons.yaml`): D09, D06, D08, league-4, H004, H007, h004_month_end_rebalancing_flow_v1.
  The closest lesson is D06: about 20 trades a day cost 18.9% a year and turned +18.5% gross into -0.4%.
- Nothing in this note was rejected here: it documents costs, not an edge.
- It builds on `2026-11-28-who-profits-from-trading-often.md` (equity fees, Alpaca's fee rounding) and
  `2026-11-29-options-pinning-and-dealer-gamma.md` (0DTE background). Those facts are not repeated.
- I did not open `research/reports/` or `research/memory/regimes/`.

**How to read this file.**
- "Full text" means I read the whole paper. "Abstract" means only the abstract page. "HTML part" means parts of the
  publisher's full-text web page.
- **PRACTITIONER** marks a broker, exchange or clearing-house page describing its own service or fees.
- **UNVERIFIED** means no page I opened confirms it (search excerpt, press report, or a PDF that would not render).
- Quotation marks are used only for words I saw on the page. Everything else is my paraphrase.
- Evidence tier: published or documented numbers are T1. Numbers marked "arithmetic (mine)" are my calculations on
  sourced inputs. Nothing here comes from the lab's own data.

**Words used.**
- **Bid**: the highest price a buyer is offering right now. **Ask** (or offer): the lowest price a seller is asking.
- **Spread**: ask minus bid. **Midpoint** (mid): halfway between bid and ask.
- **NBBO**: national best bid and offer, the best bid and best ask across all US options exchanges at that moment.
- **OPRA**: the Options Price Reporting Authority, the consolidated feed of every US option trade and quote.
- **Quoted spread**: the NBBO spread, in cents or as a percent of the mid.
- **Half-spread**: half the quoted spread. It is the cost of one trade at the bid or ask, measured from the mid.
- **Effective spread**: 2 x |trade price - mid at the time of the trade|. It measures what a trade really paid. It is
  smaller than the quoted spread when trades happen inside the quotes.
- **Price improvement**: a fill better than the NBBO (buying below the ask, or selling above the bid).
- **Marketable order**: a market order, or a limit order priced at or through the opposite quote, so it fills at once.
- **Wholesaler / PFOF**: a market maker that pays a retail broker ("payment for order flow") to receive its customers' orders.
- **Price improvement auction**: an exchange auction in which the wholesaler brings the customer's order paired with its
  own opposite order, and others may bid a better price. Bryzgalova et al. call single-leg auction trades **SLIM** (OPRA
  code SLAN).
- **DMM**: designated market maker. On most options exchanges it may take the first five contracts of an order at the NBBO.
- **Execution timing**: trading at moments when the next short-term price move is predictable and in your favour.
- **Contract**: 100 shares. A quote of $1.00 costs $100 per contract.

---

## What matters for a cost model (facts, not recommendations)

1. **SPY, QQQ and IWM can quote one cent wide at every price.** Under the Penny Interval Program every series in QQQ, SPY
   and IWM quotes in $0.01 "regardless of price". Other classes in the program quote in $0.01 below $3.00 and $0.05 at or
   above $3.00 (SEC Release 34-87681, opened). So the smallest possible quoted spread on a single-stock option priced
   above $3 is five times SPY's.
2. **Measured spreads are large in percent of the option price, and largest for out-of-the-money options.**
   In Nov 2019 to Jun 2021 (all US stock and ETF options, index options excluded):
   - the average quoted spread was 13.7% of the mid for retail trades and 11.6% for other trades;
   - it was 8.4% to 8.9% for ETF options and 12.2% to 14.9% for single-stock options;
   - it was 21% to 29% for options 10% to 100% out of the money (Bryzgalova, Pavlova, Sikorskaya 2023, full text).
3. **Retail orders sent to wholesalers paid about half the quoted spread.** Their effective spread was 6.7% against a
   13.7% quoted spread. In ETF options it was 4.4% against 8.4%, and in options with under a week left 6.6% against 12.6%.
   Non-retail trades paid about three quarters of the quoted spread (8.6% against 11.6%). Same paper.
4. **So "sell at the bid, buy at the ask" charges about twice what the average retail auction trade paid in 2019-2021.**
   It is close to what an order with no price improvement pays. Many retail option orders get no improvement: auctions
   handle only 16% of single-leg trades (Ernst and Spatt 2026, HTML part). According to their abstract, most auctions do
   not draw several bidders offering meaningful improvement (Hendershott, Khan, Riordan 2026).
5. **In cents, 2003-2006 (before penny ticks):**
   - quoted option spreads averaged about 8 cents a share on a $1.70 average option, about 5% of the price;
   - conventional effective spreads were about 6.2-6.4 cents;
   - more than 80% of trades printed at the NBBO;
   - traders who did not time their executions paid the full conventional effective spread (Muravyev and Pearson,
     2015 working paper, full text).
6. **Fees at Alpaca are small next to the spread.** Retail equity and ETF options pay no commission. The pass-through
   fees on Alpaca's schedule (revised 17 Nov 2026, PRACTITIONER) are:
   - ORF $0.015 a contract on buys and sells;
   - OCC clearing $0.025 a contract on buys and sells;
   - CAT $0.0003 a contract on buys and sells;
   - SEC fee $0.0000206 times the sale value, on sells;
   - FINRA TAF $0 on sells.
   Each fee type is added up per account per day and rounded up to the next cent. The TAF is paused from 1 Oct to 31 Dec
   2026 ($0.00329 a contract from 1 Jan 2027). OCC's own fee is $0.00 for December 2026. Whether Alpaca passes the OCC
   holiday through is not stated.
   - Arithmetic (mine): one contract sold one day and bought back another day pays about $0.13 to $0.14 in fees after
     rounding.
   - Crossing a one-cent spread costs $1.00 a contract for the round trip (in at the ask or bid, out at the other side).
7. **Index options cost more in fees.** Alpaca charges $0.50 a contract on index options plus exchange fees:
   - SPXW: $0.50 (premium under $1) or $0.59 (premium of $1 or more);
   - SPX: $0.57 or $0.66 on the same split;
   - XSP: $0 for fewer than 10 contracts, $0.07 for 10 or more.
8. **No opened source gives SPY, QQQ or IWM spreads on the grid the brief asks for** (at the money, 5% and 10% out of
   the money, by same-day, one-week and one-month expiry). The closest published buckets are in Section 1i. A measured
   grid needs historical OPRA quotes, and Alpaca does not offer historical option quotes (see
   `2026-12-04-options-alpaca-market-data.md`).

---

## 1. Spread levels: what has been measured

### 1a. Bryzgalova, Pavlova, Sikorskaya (2023), "Retail Trading in Options and the Rise of the Big Three Wholesalers"

- *Journal of Finance* 78(6): 3465-3514. Peer-reviewed, open access. DOI 10.1111/jofi.13285.
- **Full text read** (LBS Research Online copy of the published article).
- **Question:** how large is retail options trading, how is it executed, and what does it cost?
- **Data and sample:**
  - OPRA transaction data from Cboe LiveVol, all 16 US exchanges, 4 Nov 2019 to 30 Jun 2021;
  - ETF and equity options (index options excluded); OptionMetrics for prices and open interest;
  - Rule 606 broker reports for payment for order flow.
- **How retail trades are identified:** single-leg price-improvement-auction trades (OPRA type SLAN, "SLIM"). Validation:
  - SLIM falls during broker outages and trading restrictions;
  - it moves with other retail measures.
  The authors estimate SLIM captures 58% to 84% of the volume implied by market and marketable limit orders in Rule 606
  data.
- **How costs are measured:**
  - quoted spread = NBBO spread / mid at the time of the trade;
  - effective spread = 2 x |trade - mid| / mid;
  - both are frequency-weighted averages, in percent of the mid.

**Table 1 (their Table I, selected rows). Percent of the option's mid; quoted / effective.**

| Group | Retail (SLIM) quoted | Retail effective | Other trades quoted | Other effective |
|---|---|---|---|---|
| All trades | 13.7 | 6.7 | 11.6 | 8.6 |
| ETF options | 8.4 | 4.4 | 8.9 | 6.7 |
| Single-stock options | 14.9 | 7.2 | 12.2 | 9.0 |
| Under 1 week to expiry | 12.6 | 6.6 | 13.3 | 10.1 |
| 1-2 weeks | 12.4 | 6.0 | 10.0 | 7.2 |
| 2-4 weeks | 15.2 | 7.1 | 11.2 | 7.5 |
| 1-3 months | 14.0 | 6.2 | 9.8 | 6.6 |
| 3-12 months | 18.5 | 7.8 | 10.2 | 7.9 |
| Over 1 year | 17.7 | 9.3 | 12.7 | 11.8 |
| "At the money" (within +/-10% of the strike) | 8.7 | 4.2 | 8.4 | 6.2 |
| Out of the money by 10% to 100% | 28.7 | 13.9 | 21.3 | 15.0 |
| In the money by 10% to 100% | 8.6 | 4.8 | 5.9 | 7.0 |
| Trade under $250 | 23.5 | 11.6 | 19.8 | 14.5 |
| Trade $1,000-2,500 | 6.2 | 2.6 | 5.9 | 3.7 |
| Trade $5,000-10,000 | 4.5 | 1.9 | 4.3 | 2.7 |
| Trade $20,000-50,000 | 3.5 | 6.7 | 3.3 | 13.9 |

- **Other results:**
  - Retail investors put 49.9% of their volume in options with under a week left. Calls are 69-72% of retail volume.
  - Trading costs (effective half-spread x size) on SLIM trades totalled about $6.4 billion over the sample. Commissions
    were about $0.9 billion.
  - At a 10-day holding horizon, retail trades lost $2.1 billion. The losses were concentrated in purchases of short-dated
    options.
  - The retail sell portfolio's net result was positive at horizons up to 10 days (significant only intraday) and
    negative when held to expiration (Table VI). Strategy performance is S1's and S2's topic.
  - The paper cites Muravyev and Pearson (2020) for an average quoted spread of 17.2% on options on S&P 500 stocks.
- **Limits:**
  - SPY, QQQ and IWM are not shown separately. The "ETF" row mixes all ETF options.
  - The "at the money" bucket is wide (+/-10%), so it cannot separate 5% from 10% out of the money.
  - Percent spreads are high partly because retail trades cheap options. A one-cent spread on a $0.20 option is 5%.
  - The sample ends in June 2021, before every-weekday SPY expirations (Nov 2022) and before the 0DTE boom.
  - Large SLIM trades are probably institutional: effective spreads above quoted spreads for trades over $20,000 show
    price impact.

### 1b. Muravyev and Pearson (2020), "Options Trading Costs Are Lower than You Think"

- *Review of Financial Studies* 33(11): 4973-5014. Peer-reviewed. DOI 10.1093/rfs/hhaa010.
- **Read:**
  - the published abstract on IDEAS (RePEc also lists Stijn Van Nieuwerburgh, probably the handling editor);
  - the **full text of the 15 March 2015 working paper** (a copy hosted on a forum site, c.mql5.com). The published
    version's tables were not opened.
- **Published abstract:**
  - many traders "time executions by buying (selling) when the option fair value is close to the ask (bid)";
  - such traders pay effective spreads less than 40% of conventional measures;
  - the overall average effective spread is about a quarter below conventional estimates.
- **2015 working paper (full text):**
  - **Data:** Nanex tick data, 39 heavily traded underlyings including 2 ETFs (QQQ/QQQQ and SMH), April 2003 to October
    2006 (882 days), 20.4 million option trades. Options with 5 to 700 days to expiry. First and last five minutes
    excluded. This was before penny ticks.
  - **Levels**, averaged across stocks, in cents per share:

    | Measure | Cents |
    |---|---|
    | Average quoted spread over the day | 8.4 (8.1 in the introduction) |
    | Quoted spread at the time of the trade | 6.6 |
    | Conventional effective spread | 6.4 (6.2 in the introduction) |
    | Timing-adjusted effective spread | 4.5 (4.2 with the Black-Scholes model) |

    - The average option price was $1.70, so the 8.4-cent quoted spread is about 5% of it.
    - "more than 80% of option trades are executed at the NBBO quotes" (84% in the data section).
  - **Timers against non-timers:**
    - traders who timed executions paid 1.3 cents (1.1 cents in the last month);
    - non-timers paid 6.2 cents (6.0), the same as the conventional effective spread;
    - timers' share of trades rose from 27.5% to 54%.
    - The authors: "Retail and other investors who are not able to time executions will on average trade when the
      option price is expected to stay the same and their costs will equal the conventionally measured effective
      spreads."
  - **By moneyness:** quoted spreads rise with delta, from under 7 cents (out of the money) to 11 cents (in the money).
    Timing-adjusted spreads rise from 4 to 6 cents.
  - **QQQ** (ticker QQQ, then QQQQ), in cents:

    | Measure | QQQ | QQQQ |
    |---|---|---|
    | Average quoted | 6.3 | 6.2 |
    | Quoted at the trade | 5.4 | 5.0 |
    | Effective | 5.2 | 4.7 |
    | Timing-adjusted | 3.9 | 2.6 |
- **Mechanism claimed:** option prices lag stock prices for seconds to minutes. Algorithms buy just before predictable
  rises and sell just before predictable falls, so the mid at the time of the trade overstates their cost.
- **Limits for this lab:**
  - A once-a-day rule does not time executions in this sense, so by the authors' own logic it pays about the
    conventional effective spread.
  - The working-paper sample predates penny ticks and weekly options.

### 1c. Ernst and Spatt (2026), "Payment for Order Flow and Option Internalization"

- *Review of Financial Studies*, published 20 February 2026. DOI 10.1093/rfs/hhaf108. Peer-reviewed.
- The earlier version is NBER Working Paper 29883 (March 2022), "Payment for Order Flow and Asset Choice" (NBER abstract
  page opened; my reading tool paraphrased it).
- **Read:** HTML parts of the Oxford Academic full-text page (characters 100,000-200,000 of about 321,000).
- **Data:**
  - all US equity-option trades reported to OPRA, 4 Nov 2019 to 31 Dec 2023, with local and national quotes (from
    SpiderRock);
  - Rule 606 reports, Jan 2020 to Dec 2023 (about $10 billion of PFOF).
- **Findings relevant here:**
  - DMMs can internalize the first five contracts of orders routed to exchanges where they hold DMM seats. The authors
    call this a barrier to entry that protects wholesaler profits and high option PFOF.
  - Auctions are 16% of single-leg trades and 18% of single-leg dollar volume.
  - Auction price improvement saves "$150 million to $650 million per month" against the NBBO. Effective spreads paid on
    auction trades were $100-400 million a month.
  - "many retail option trades do not receive improvement and do not execute in an auction."
  - Wider quoted spreads raise the chance an order goes to an auction, so auctions are selected on spread width.
  - NBER abstract (paraphrased): retail traders get less price improvement and worse prices from DMMs that pay PFOF.
  - Table 1, single-leg trades, 30 trading days from 1 Jul 2020, cents:

    | Exchange | Quoted half-spread | "Effective spread" |
    |---|---|---|
    | Cboe | 10.24 | 2.72 |
    | ISE | 11.80 | 3.35 |
    | EMLD | 12.85 | 4.96 |
    | AMEX | 8.18 | 2.90 |

    The table does not say whether its "effective spread" is a full spread or a half-spread.
- **Limits:**
  - Equity options generally; SPY, QQQ and IWM are not reported separately in the parts I read.
  - The appendix tables were not read.

### 1d. Christoffersen, Goyenko, Jacobs, Karoui (2018), "Illiquidity Premia in the Equity Options Market"

- *Review of Financial Studies* 31(3): 811-851. Peer-reviewed. Handle 10.1093/rfs/hhx113.
- **Abstract only** (IDEAS, paraphrased by my reading tool). Earlier versions are CREATES Research Papers 2011-43 and
  2013-48.
- **Result:**
  - illiquidity measures built from intraday effective spreads for a large panel of US equity options;
  - after risk adjustment, illiquid options earn more than liquid ones: 3.4% a day for at-the-money calls and 2.5% a day
    for at-the-money puts;
  - the authors read this as compensation to market makers holding large, risky net long option positions.
  - An earlier working-paper listing reported much smaller numbers (23 bp a day for calls, 13 bp for puts; search
    excerpt, UNVERIFIED).
- **Relevance:** the spread that a liquidity taker pays is what a liquidity provider earns. Wider-spread single-stock
  options carry both higher costs and a premium to whoever provides liquidity.
- **Limits:** sample period and spread levels are not in the abstract.

### 1e. Goyenko, Ornthanalai, Tang, "Trading Cost Dynamics of Market Making in Equity Options"

- **UNVERIFIED.** I found no page with this paper or its abstract.
- It is cited only in Muravyev and Pearson's 2015 reference list, as a 2014 working paper (McGill and Toronto). That paper
  says it "separately considers in-, at-, and out-of-the-money options."

### 1f. Related: Nimalendran, Rzayev, Sagade (2024), "High-frequency trading in the stock market and the costs of options market making"

- *Journal of Financial Economics* 159. DOI 10.1016/j.jfineco.2024.103900. Abstract only (LSE Research Online).
- More aggressive high-frequency trading in a stock goes with wider spreads on its options. The channels are sniping
  risk on market makers' quotes and informed trading. No magnitudes on the page.

### 1g. Same-day (0DTE) and weekly spreads

- **Beckmeyer, Branger, Gayda (2023), "Retail Traders Love 0DTE Options... But Should They?"** Working paper,
  SSRN 4404704 (returned 403). **UNVERIFIED.** Secondary sources disagree:
  - more than $70 million of retail losses over about two years, of which more than $50 million (71%) was transaction
    costs (a Medium summary and bonus.com);
  - about 60% of daily losses were transaction costs (Wealth Management; also the Bank of England blog cited in the
    2026-11-29 note);
  - $358,000 a day (Bloomberg headline via BNN).
- **Doshi and co-authors, SPX spread working papers** (University of Houston, drafts dated Oct 2024, Jan 2025, May 2025).
  The PDF did not render: **UNVERIFIED**. Search excerpts say:
  - the shorter the expiry, the more SPX spreads react to one-sided or volatile intraday order flow, strongly so for 0DTE
    and 1-6 day options;
  - spreads on short-maturity options can reach up to 10% of the option price.
- **Cboe (PRACTITIONER, exchange describing its own products):**
  - Cboe's undated 0DTE product page says 0DTE options tend to be highly liquid, with high volumes and very tight
    bid-ask spreads. It gives no spread numbers.
  - Same page: 59% of SPX volume and 48% of XSP volume trade 0DTE.
  - Mandy Xu (Cboe, 2 May 2025): "retail now makes up around 50-60% of SPX 0DTE trading." In early April 2025 the share
    fell from 57% to 47%, then returned to about 60%.
- **Bryzgalova et al. (above)** is the only opened source with a short-dated bucket: under one week, 12.6% quoted and
  6.6% effective for retail; 13.3% and 10.1% for others (2019-2021, stock and ETF options).
- **Verdict on 0DTE/weekly spread levels for SPY: CONTESTED.** Cboe says very tight without numbers. Academic sources
  find high percent spreads at short expiries. None of the opened sources measures SPY 0DTE.

### 1h. Tick sizes: the Penny Interval Program

- **Source:** SEC Release 34-87681 (9 Dec 2019; Federal Register 84 FR 68960, 17 Dec 2019), Amendment No. 5 to the
  options listing plan, adopting the Penny Interval Program. Opened.
- Classes in the program quote in $0.01 for series priced under $3.00 and in $0.05 at $3.00 and above.
- "All option series in QQQ ..., SPY ... and IWM" quote in $0.01 "regardless of price."
- **Annual review:** from December 2020, each December, a class is added if it is "among the 300 most actively traded"
  multiply listed classes on underlyings priced below $200. Added classes start quoting on the first trading day of
  January.
- Classes outside the program revert to $0.05 below $3.00 and $0.10 at or above (SEC filing search excerpt,
  **UNVERIFIED** wording).
- XSP's minimum increment is $0.01 because SPY's is (Cboe filing search excerpt, **UNVERIFIED**).
- Alpaca's contracts endpoint has a `ppind` field ("Penny Program Indicator") per contract (see the data note).
- An SEC DERA staff memo on the earlier Penny Pilot reportedly found that pilot inclusion cut effective spreads by 3.5
  cents and quoted spreads by 5.1 cents (search excerpt; PDF did not render, **UNVERIFIED**).

### 1i. The grid the brief asked for, and what fills it

| SPY / QQQ / IWM put or call | Same day (0DTE) | About one week | About one month |
|---|---|---|---|
| At the money | not found | not found | not found |
| 5% out of the money | not found | not found | not found |
| 10% out of the money | not found | not found | not found |

**Closest published proxies** (all stock and ETF options pooled, Nov 2019 to Jun 2021, Bryzgalova et al.), in percent of
the mid:

| Bucket | Retail quoted | Retail effective | Others quoted | Others effective |
|---|---|---|---|---|
| ETF options | 8.4 | 4.4 | 8.9 | 6.7 |
| Under 1 week to expiry | 12.6 | 6.6 | 13.3 | 10.1 |
| 2-4 weeks | 15.2 | 7.1 | 11.2 | 7.5 |
| 1-3 months | 14.0 | 6.2 | 9.8 | 6.6 |
| Within +/-10% of the strike | 8.7 | 4.2 | 8.4 | 6.2 |
| 10-100% out of the money | 28.7 | 13.9 | 21.3 | 15.0 |

**Single-stock comparison:**
- single-stock options, same paper: 14.9% quoted and 7.2% effective (retail); 12.2% and 9.0% (others);
- options on S&P 500 stocks: 17.2% average quoted (Muravyev and Pearson 2020, as cited by Bryzgalova et al.);
- 2003-2006, mostly single stocks: 6.4 cents effective on a $1.70 average option, about 4% (Muravyev and Pearson 2015
  working paper).

**What one cent means**, arithmetic (mine), for SPY, QQQ and IWM, where the minimum tick is one cent:

| Option mid | One-cent spread as % of mid | Round-trip cost of a one-cent spread, per contract |
|---|---|---|
| $0.20 | 5.0% | $1.00 |
| $0.50 | 2.0% | $1.00 |
| $1.00 | 1.0% | $1.00 |
| $2.00 | 0.5% | $1.00 |
| $5.00 | 0.2% | $1.00 |

A five-cent spread (the minimum for a penny-program single-stock option priced at $3 or more) costs $5.00 a contract
round trip. These rows describe the minimum possible spread, not a measured one.

---

## 2. What a retail account pays besides the spread (Alpaca, as of 4 Dec 2026)

**Commission.**
- "Alpaca Trading API users will not encounter any commissions for options trading." (Alpaca support, dated March 2025,
  PRACTITIONER.)
- The brokerage fee schedule, "Revised on November 17, 2026" (PDF read in full, PRACTITIONER), charges commission only
  on:
  - index options: "a $0.50 per contract fee in addition to the pass-through regulatory and exchange fees";
  - the Elite Smart Router;
  - non-retail flow. A customer averaging 390 or more options orders a day in a calendar month is "Professional" (Cboe's
    390 rule) and pays $0.40 down to $0.10 a contract by monthly volume.
- The schedule lists no exercise or assignment fee. Alpaca's index-options page says there is no exercise fee.

**Pass-through fees on options.**

Alpaca's own rates come from the Nov 2026 schedule. Which side pays each fee comes from Alpaca's regulatory-fees docs
page (updated 24 Nov 2026). Both are PRACTITIONER.

| Fee | Side | Alpaca rate | Rate at the source | Status in Dec 2026 |
|---|---|---|---|---|
| SEC Section 31 fee | Sells | $0.0000206 x trade value | $20.60 per $1 million of sales from 4 Apr 2026, until 60 days after the FY2027 appropriation is enacted (SEC advisory, 27 Feb 2026, opened) | In force. The SEC advisories page lists no FY2027 Section 31 advisory. |
| FINRA Trading Activity Fee (TAF) | Sells | "$0 per contract" | $0.00329 a contract in 2026-2028 (FINRA fee schedule, opened). SR-FINRA-2026-021 sets $0.00 for 1 Oct-31 Dec 2026, effective on filing (signed 15 Sep 2026; filing PDF read). | $0 until 31 Dec 2026, $0.00329 from 1 Jan 2027 |
| Consolidated Audit Trail (CAT) | Buys and sells | $0.000003 per executed equivalent share; 1 contract = 100 shares, so $0.0003 a contract | Not checked at FINRA CAT | In force |
| Options Regulatory Fee (ORF) | Buys and sells | $0.015 a contract | Exchange rates not checked. Alpaca: the ORF "is calculated based on the average fees Alpaca remits ... may differ from, or exceed, the actual fee paid" | In force |
| OCC clearing fee | Buys and sells ("up to 2750 contracts") | $0.025 a contract | $0.025 since Jan 2025 (up from $0.02). OCC fee holiday at $0.00 for 1-31 Dec 2026 (SR-OCC-2026-012, filed 4 Nov 2026, effective on filing; implementation waits for CFTC certification; reverts on the first trading day of 2027). SEC release 34-106912 read. | OCC charges $0 in December. Alpaca's pass-through in December is **not stated** |

- **Rounding (Alpaca schedule):** "Each fee type is aggregated separately at the daily, per-account level. After
  aggregation, each fee total is rounded up to the nearest cent ($0.01)." Fees post at the end of the day.

**Index option exchange fees** (Alpaca schedule, per contract, on top of the $0.50):

| Symbol | Condition | Fee |
|---|---|---|
| SPX | Premium under $1 / $1 or more | $0.57 / $0.66 |
| SPXW, SPXO | Premium under $1 / $1 or more | $0.50 / $0.59 |
| XSP | Fewer than 10 contracts / 10 or more | $0 / $0.07 |
| DJX | Fewer than 10 contracts / 10 or more | $0 / $0.07 |
| VIX, VIXW | Premium $0.10 or less / $0.11-0.99 / $1-1.99 / $2 or more | $0.10 / $0.25 / $0.40 / $0.45 |

**Worked example**, arithmetic (mine). One SPY put sold to open at $2.00 and bought back at $1.00 on a later day, one
contract, Alpaca's December 2026 schedule:

| Day | Fees, before rounding | Total after rounding each fee up |
|---|---|---|
| Sale day | ORF $0.015, OCC $0.025, CAT $0.0003, SEC $200 x 0.0000206 = $0.0041, TAF $0 | $0.02 + $0.03 + $0.01 + $0.01 = **$0.07** ($0.08 from 2027, when the TAF adds $0.01 after rounding) |
| Buy-back day | ORF $0.015, OCC $0.025, CAT $0.0003 | $0.02 + $0.03 + $0.01 = **$0.06** |

- Round trip: **$0.13 to $0.14 a contract** after rounding, about $0.09 before rounding.
- The same trade with 10 contracts on each day costs about $0.87 to $0.91 in total, or $0.09 a contract. Rounding
  matters mostly for one-lots.
- A put that expires worthless pays only the sale-day fees.
- Alpaca's schedule lists no fee for assignment itself. Shares delivered on assignment are a stock position with stock
  fees when sold (earlier note).

---

## 3. Price improvement, and how far "sell at the bid, buy at the ask" is from reality

- **Hendershott, Khan, Riordan (2026), "Option Auctions"**, *Review of Financial Studies* 39(3): 783-834. Handle
  10.1093/rfs/hhaf043. **Abstract only** (IDEAS).
  - Wholesalers pay for retail option orders that must execute on exchanges. "Payment for order flow (PFOF) wholesalers
    compete via price improvement in exchange auctions."
  - They run more auctions when their recent price improvement has been low, which attracts order flow.
  - They earn the money they pay for order flow mainly on non-auction trades, where DMM status gives them priority.
  - Some auctions give substantial improvement, but most do not draw several bidders offering meaningful improvement
    (paraphrase of the abstract).
  - "Overall, options market structure better promotes competition in auctions than in nonauctions."
  - **UNVERIFIED** (search excerpts of working versions, not opened):
    - auction orders get about 50% of the quoted half-spread as improvement;
    - auction improvement is 7.62 cents against 2.2 cents in continuous trading (another excerpt says 5.4 cents higher);
    - auctions give the minimum improvement more than 45% of the time;
    - fewer than 10% of auctions have more than one bidder at the winning price.
- **Bryzgalova et al. (2023):** retail effective spreads were about half of quoted spreads:

  | Bucket | Effective / quoted |
  |---|---|
  | All retail trades | 6.7 / 13.7 |
  | ETF options | 4.4 / 8.4 |
  | Under one week to expiry | 6.6 / 12.6 |
  | Within +/-10% of the strike | 4.2 / 8.7 |

  "indicating that these orders did indeed receive price improvement." Non-retail trades paid 8.6 / 11.6.
- **Ernst and Spatt (2026):**
  - many retail orders get no improvement and no auction;
  - auctions are chosen more often when spreads are wide;
  - DMMs that pay PFOF give less improvement.
- **Muravyev and Pearson (2015 working paper, 2003-2006):** more than 80% of trades printed at the NBBO. The conventional
  effective spread (6.4 cents) was 97% of the quoted spread at the trade (6.6 cents).
- **Alpaca's own routing:** this is **UNVERIFIED**.
  - Alpaca's quarterly Rule 606 report for 2026 Q3 exists on files.alpaca.markets, but its text is glyph-encoded and did
    not parse.
  - A search excerpt of the 2025 Q3 report describes one options arrangement with Jane Street as "0.06 per contract + 9%
    of spread dollars (capped at 0.60 per contract)." I did not confirm this.
  - Alpaca publishes no options price-improvement statistics that I found.

**How far the conservative assumption is from measured costs.** Arithmetic (mine), as ratios of the quoted spread.

| Group and period | Effective spread / quoted spread | "At the bid or ask" overstates the measured cost by |
|---|---|---|
| Retail auction trades, 2019-2021, all | 6.7 / 13.7 = 0.49 | about 2.0x |
| Retail, ETF options | 4.4 / 8.4 = 0.52 | about 1.9x |
| Retail, under one week to expiry | 6.6 / 12.6 = 0.52 | about 1.9x |
| Non-retail trades, 2019-2021 | 8.6 / 11.6 = 0.74 | about 1.35x |
| All trades, 2003-2006 | 6.4 / 6.6 = 0.97 | about 1.03x |

Read with care. The quoted spread is measured at the moment of each trade, and auctions are chosen more often when
spreads are wide. So the ratios mix price improvement with selection.

**Verdict on retail price improvement in options: ALIVE but partial.** On average retail auction orders paid about half
the quoted spread in 2019-2021. Most auctions give little, and many retail orders get none.

---

## 4. Spread against fees, per contract

Arithmetic (mine). Inputs are from Sections 1-2.

- Crossing the spread costs (spread / 2) x 100 per contract on each trade, measured from the mid. One cent wide is
  $0.50 a side. Five cents wide is $2.50 a side. Ten cents wide is $5.00 a side.
- Alpaca's pass-through fees are about $0.06 to $0.08 a contract a side after rounding for a one-lot. They are about
  $0.04 to $0.05 a side for 10 or more contracts.
- So for SPY, QQQ or IWM equity-style options:
  - fees are roughly 8% to 16% of the cost of crossing even a one-cent spread;
  - at five cents wide, fees are about 2% to 3% of the cost.
  The spread is the main cost unless quotes are one cent wide.
- In percent of premium, Bryzgalova et al.'s retail ETF figure (4.4% effective) means about 2.2% of the mid paid on each
  trade. At the quotes (8.4% quoted) it would be about 4.2% on each trade.
- Index options add $0.50 a contract in commission plus exchange fees:
  - SPXW costs $1.00 to $1.09 a contract a side before regulatory fees;
  - XSP under 10 contracts costs $0.50 a side.
  - The brief puts one SPY or one XSP contract at about $70,000 of exposure.

---

## 5. Verdicts and state variables

**Verdicts** (one line each):
- **Index-ETF options cost less (in percent) than single-stock options; out-of-the-money options cost more: ALIVE.**
  Bryzgalova et al. (2019-2021) and Muravyev and Pearson (2003-2006) agree. No opened source disagrees.
- **"Options trading costs are lower than you think" (execution timing): ALIVE for algorithmic timers, does not apply to
  a once-a-day rule.** The authors say non-timers pay the conventional effective spread.
- **Retail price improvement: ALIVE but partial** (Section 3).
- **SPY 0DTE spread levels: CONTESTED / UNVERIFIED.** Section 1g.
- **Fees:** documented facts, no verdict. They change by calendar, so they need re-checking.

**State variables the sources say widen or narrow spreads:**
- **Option price level:** cheap options have large percent spreads (trades under $250: 23.5% quoted).
- **Moneyness:** wider in percent when out of the money, wider in cents when in the money (Muravyev-Pearson; Bryzgalova
  et al.).
- **Time to expiry:** in Bryzgalova et al., non-retail trades in options with under a week left show the highest quoted
  spread (13.3%) and the second-highest effective spread (10.1%; options over a year: 11.8%). Retail quoted spreads are
  highest for 3-12 months (18.5%). Doshi and co-authors (UNVERIFIED) find short-dated spreads react most to one-sided or
  volatile flow.
- **Tick eligibility:** SPY, QQQ and IWM are always penny. Other classes depend on the December review and the $3.00
  price line.
- **Number of exchanges quoting at the NBBO:** price impact and the timing bias fall with each extra exchange
  (Muravyev-Pearson, 2003-2006).
- **Market stress:** an SEC staff memo reportedly found SPY option quoted spreads 12 times their following-days average
  on the morning of 24 Aug 2015 (search excerpt; PDF did not render, **UNVERIFIED**). In early April 2025 the retail
  share of SPX 0DTE fell from 57% to 47% (Cboe, PRACTITIONER).
- **Stock-market HFT intensity in the underlying:** more aggressive HFT, wider option spreads (Nimalendran et al. 2024).
- **Order routing:** auction or not, and a DMM that pays PFOF or not (Ernst and Spatt; Hendershott et al.).
- **Trade size:** small trades pay more in percent. Very large trades show price impact (effective above quoted over
  $20,000).
- **Fee calendar:** TAF pause to 31 Dec 2026; OCC December holiday; the SEC rate resets 60 days after the FY2027
  appropriation; Alpaca's ORF is an average and "may differ".

---

## 6. Conflicting findings

- **Muravyev and Pearson, two versions.** The 2015 working paper (2003-2006 sample) says timers pay about 21% of the
  conventional effective spread and the average trade about 67%. The 2020 published abstract says timers pay under 40%,
  and the average is about a quarter below conventional. The published sample was not seen. Bryzgalova et al. cite it
  for a 17.2% average quoted spread on S&P 500 stock options.
- **0DTE retail losses** (UNVERIFIED secondary sources): $358,000 a day against more than $70 million over two years.
  Transaction costs are said to be about 60% or 71% of the losses.
- **0DTE spreads:** Cboe's very tight (PRACTITIONER, no numbers) against academic findings of high percent spreads at
  short expiries.
- **Hendershott et al.:** two excerpted price-improvement numbers (7.62 cents in auctions; 5.4 cents above continuous
  trading) are not reconciled in what I saw.
- **Ernst and Spatt's Table 1:** an "effective spread" far below the quoted half-spread. Its definition, full or half,
  is not stated in the part I read.
- **Christoffersen et al.:** the published abstract gives 3.4% and 2.5% a day. A working-paper listing gives 23 and 13
  bp a day (UNVERIFIED excerpt).

## 7. Could not verify (open these before relying on them)

- Goyenko, Ornthanalai, Tang (no page found).
- Beckmeyer, Branger, Gayda (SSRN 403).
- The Doshi SPX spread papers (PDF not rendered). Saved at
  `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/6e5cf33d-43ab-49aa-a66e-259d5d004a71/tool-results/webfetch-1796446210772-2cmsmi.pdf`.
- The SEC DERA Penny Pilot memo and the 24 Aug 2015 memo (PDFs not rendered), saved at
  `.../tool-results/webfetch-1796446258565-xh4r0h.pdf` and `.../tool-results/webfetch-1796446259722-yh0vfq.pdf` in the
  same folder.
- Alpaca's 2026 Q3 Rule 606 report (glyph-encoded text), saved at `.../tool-results/webfetch-1796446357328-8hsktv.pdf`
  in the same folder.
- Exchange-level ORF rates and the FINRA CAT fee rate at their sources.
- Whether Alpaca passes the OCC December 2026 fee holiday through.
- Muravyev and Pearson's published tables and sample.

## Sources (opened unless marked)

- Bryzgalova, Pavlova, Sikorskaya (2023), JF, full text: https://lbsresearch.london.edu/id/eprint/2827/ (PDF:
  https://lbsresearch.london.edu/id/eprint/2827/1/The%20Journal%20of%20Finance%20-%202023%20-%20BRYZGALOVA%20-%20Retail%20Trading%20in%20Options%20and%20the%20Rise%20of%20the%20Big%20Three%20Wholesalers.pdf);
  CEPR DP abstract: https://ideas.repec.org/p/cpr/ceprdp/17688.html
- Muravyev and Pearson (2020), RFS abstract: https://ideas.repec.org/a/oup/rfinst/v33y2020i11p4973-5014..html ; 2015 working paper:
  https://c.mql5.com/forextsd/forum/209/Option%20Trading%20Costs%20Are%20Lower%20than%20You%20Think.pdf
- Ernst and Spatt (2026), RFS: https://academic.oup.com/rfs/advance-article/doi/10.1093/rfs/hhaf108/8493221 ; NBER w29883:
  https://www.nber.org/papers/w29883
- Hendershott, Khan, Riordan (2026), RFS abstract: https://ideas.repec.org/a/oup/rfinst/v39y2026i3p783-834..html ; faculty page:
  https://faculty.haas.berkeley.edu/hender
- Christoffersen, Goyenko, Jacobs, Karoui (2018), RFS abstract: https://ideas.repec.org/a/oup/rfinst/v31y2018i3p811-851..html
- Nimalendran, Rzayev, Sagade (2024), JFE: https://researchonline.lse.ac.uk/id/eprint/124228
- Penny Interval Program, SEC Release 34-87681: https://www.govinfo.gov/content/pkg/FR-2019-12-17/html/2019-26816.htm
- Cboe (PRACTITIONER): https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact ;
  https://www.cboe.com/en/tradable-products/0dte/ ; https://www.cboe.com/insights/posts/the-evolution-of-same-day-options-trading
- Alpaca fee schedule, revised 17 Nov 2026 (PRACTITIONER): https://files.alpaca.markets/disclosures/library/BrokFeeSched.pdf
- Alpaca regulatory fees (PRACTITIONER): https://docs.alpaca.markets/us/docs/regulatory-fees.md ; options commission:
  https://alpaca.markets/support/what-are-the-commission-fees-per-option-contract
- Alpaca index options (PRACTITIONER): https://docs.alpaca.markets/us/docs/index-options.md ;
  https://alpaca.markets/blog/alpaca-launches-index-options-via-trading-api/
- SEC Section 31 advisory FY2026: https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2 ; list:
  https://www.sec.gov/rules-regulations/fee-rate-advisories
- FINRA TAF schedule: https://www.finra.org/rules-guidance/rule-filings/sr-finra-2024-019/fee-adjustment-schedule ; TAF pause:
  https://www.finra.org/rules-guidance/rule-filings/sr-finra-2026-021 (filing PDF:
  https://www.finra.org/sites/default/files/2026-09/SR-FINRA-2026-021.pdf)
- OCC fee holiday, SEC Release 34-106912 (SR-OCC-2026-012): https://www.sec.gov/files/rules/sro/occ/2026/34-106912.pdf ; Exhibit 5:
  https://www.sec.gov/files/rules/sro/occ/2026/34-106912-ex5.pdf
- UNVERIFIED (not opened or not rendered): SSRN 4404704; https://bauer.uh.edu/hdoshi/docs/DPS_May_2025.pdf ;
  https://www.sec.gov/files/DERA_Memo_on_a_Cornerstone_Penny_Pilot_Analysis.pdf ;
  https://www.sec.gov/files/dera_memo_on_a_cornerstone_august_24_luld_analysis.pdf ;
  https://files.alpaca.markets/disclosures/library/SEC+606a1+-+2026Q3.pdf ; https://www.wealthmanagement.com/equities/retail-investors-are-in-love-with-same-day-options ;
  https://www.bnnbloomberg.ca/day-traders-lose-358-000-per-day-gambling-on-zero-day-options-1.1910634
