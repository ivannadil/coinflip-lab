# Building a many-stock universe from free data, and what trading it costs: what is true on 2026-11-28

Scope: a factual check before the lab downloads minute bars for hundreds of stocks. It covers (1) what Alpaca's free plan offers for a universe without survivorship bias, (2) free point-in-time index membership lists, (3) how researchers avoid survivorship and look-ahead bias, (4) what trading the largest US stocks costs and how to estimate it from bars, and (5) what the lab can build today. It does not repeat `2026-11-28-minute-data-sources.md`. Each fact comes from a page I opened on 2026-11-28 unless it is marked **UNVERIFIED** or **search snippet only**. Nothing was signed up for or downloaded. PDFs could not be read in this session (no PDF text tool), so several papers were read only through their abstract pages. Each item says so.

## Summary

- **Alpaca's assets list is not a point-in-time list.** `GET /v2/assets` includes `inactive` assets by default, but it has no listing or delisting dates. Alpaca staff said in Dec 2025: "at the moment we do not have an endpoint for historical assets." Delisted symbols may be renamed with a suffix or replaced by a number.
- **Bars for renamed symbols are supported, with gaps.** Historical bars, trades and quotes take `asof` (default: today), which maps a symbol to its company across renames. The mapping is "only available ... the day after the rename". It has had gaps: in Nov 2025, "Q" mixed two companies until staff fixed it. Delisted names that moved to OTC need `feed=otc`, which needs a broker-partner subscription.
- **Corporate actions are partly available.** `/v1/corporate-actions` covers splits, dividends, spin-offs, mergers, `name_change` and `worthless_removal`. No page states how far back it goes or which plan it needs. A forum thread shows split and spin-off errors that staff fixed in 2025.
- **Free historical NBBO quotes and trades.** The bars, quotes and trades endpoints default to `feed=sip`. Free users can query SIP history if the window ends at least 15 minutes ago. Latest-quote and snapshot endpoints default to IEX on the free plan, and `delayed_sip` is offered.
- **No free source covers all four indexes.** Free S&P 500 membership since 1996 exists on GitHub (MIT licence), built partly from Wikipedia, and its maintainer warns that Wikipedia's change list is incomplete. Wikipedia has Nasdaq-100 changes with exact dates since 2007. I found no free point-in-time S&P 100 or Russell 1000 list. iShares and SPDR pages give only the latest holdings. SEC N-PORT data starts 2019 Q4.
- **Survivorship bias is large.** Using end-of-period S&P 500 members inflated returns by "up to 8% per year" (Daniel, Sornette, Wohrmann 2009). Missing delisting returns are large and negative: Shumway and Warther (1999) suggest -55% for Nasdaq performance delistings.
- **Spreads in large stocks are small and often one tick.** The SEC's half-penny tick is postponed to November 2027, so a $200 stock's minimum spread is 1 cent, or 0.5 bps. I could not open a recent source that gives spreads in bps for the top 100 or 500 stocks (**UNVERIFIED**).
- **OHLC spread estimators are weakest for liquid stocks.** Their upward bias appears "when the effective spread is small relative to volatility", and it "has become more acute over time" (Jahan-Parvar and Zikes 2023). The EDGE authors say "the higher the frequency, the better", with at least two trades per bar. No source I opened tests them on one-minute bars of one-cent-spread stocks. Alpaca's free historical SIP quotes let the lab measure spreads directly.

---

## 1. Alpaca: what the free plan offers for a survivorship-free universe

### 1a. Assets endpoint (Trading API)
Source: https://docs.alpaca.markets/reference/get-v2-assets-1 (reference page, read in full)
- `status`: "By default, all statuses are included." The asset `status` field is an enum: `active` or `inactive`.
- Required fields per asset: `id` (UUID), `class`, `exchange`, `symbol`, `name`, `status`, `tradable`, `marginable`, `shortable`, `fractionable`. Optional fields include `cusip` (US equities), `attributes`, `borrow_status`.
- `exchange` filter values: `AMEX, ARCA, BATS, NYSE, NASDAQ, NYSEARCA, OTC, TXSE, INDEX`.
- There are **no** fields for listing date, delisting date, or former symbols. The page never uses the word "delisted".
- The guide page https://docs.alpaca.markets/us/docs/working-with-assets.md shows only `status: "active"` examples and says nothing about inactive or delisted assets.

What Alpaca staff say on the forum (staff-style accounts, not documentation):
- https://forum.alpaca.markets/t/delisted-tickers/18227 (Dec 2025):
  - Gergely_Alpaca: "Unfortunately at the moment we do not have an endpoint for historical assets." Alpaca is "planning to introduce one possibly with an `asof` parameter in the future."
  - Dan_Whitnable_Alpaca: for delisted stocks Alpaca "will replace the symbol with a number, or more typically, append a suffix to the symbol". The asset table lists assets that can appear in client accounts, not only tradable ones.
- https://forum.alpaca.markets/t/get-historical-data-for-inactive-stocks/10097 (Jul 2022): a user got no bars for an inactive symbol (WRCDF). Staff said it is an OTC name and needs `feed=otc`.
- https://forum.alpaca.markets/t/is-there-a-way-to-get-a-list-of-supported-symbols-by-the-historical-api-also-how-are-mergers-handled-in-the-historical-data/8082 (Jan 2022): a user reported that the assets endpoint "does not contain WFM" (Whole Foods, acquired 2017), but bars for WFM returned data up to 2017-08-25. No answer is shown. So bars can exist for a symbol the assets list lacks.
- https://forum.alpaca.markets/t/are-alpaca-historical-tick-data-point-in-time/8493 (Mar 2022), Gergely_Alpaca: "Trades & quotes are not adjusted, symbol renames are not followed and the delisted symbols remain in the database." Another user: "I have seen a few cases where data for delisted stocks were not fetched." This predates the `asof` mapping now documented, so the rename part may be outdated.

The market-data FAQ (https://docs.alpaca.markets/us/docs/market-data-faq.md, read in full) says:
- For a symbol with no data: "Make sure the symbol is not traded in OTC using the assets endpoint." Also: "Market data for OTC symbols can only be queried with a special subscription currently available only for broker partners." It also says to check that the asset is active.

**Conclusion for 1a:** Alpaca cannot tell the lab which symbols existed on a past date. A list of inactive assets exists, but without dates. Whether it covers every stock delisted since 2016 is **UNVERIFIED**.

### 1b. Bars for delisted or renamed symbols: `asof`
Source: https://docs.alpaca.markets/reference/stockbars (read in full)
- `asof`: "The as-of date of the queried stock symbol(s). Format: YYYY-MM-DD. Default: current day." "The special value of "-" means symbol mapping is skipped."
- `symbols`: "A comma-separated list of stock symbols."
- `limit`: default 1000, maximum 10000. "The limit applies to the total number of data points, not per symbol!"
- Results are sorted by symbol and then by time, so a page may hold only one symbol. Use `next_page_token` to get the rest.
- **No maximum number of symbols per request is stated** on the bars, quotes, latest-quote or snapshot pages. The real limit is **UNVERIFIED**, since URL length is a practical cap.

FAQ, "What happens when a ticker symbol of a company changes?" (https://docs.alpaca.markets/us/docs/market-data-faq.md):
- Historical: `asof` "is "enabled"" by default, so querying META over the 2022 rename also returns FB bars.
- "the asof mapping is only available on our historical endpoints the day after the rename."
- Latest endpoints: "the data is never manipulated in any way." A stream client "must resubscribe to the new symbol after a name change".

Known mapping failure: https://forum.alpaca.markets/t/fixing-data-historical-bars-of-symbol-q-are-comprised-of-two-different-stocks/18184 (Nov to Dec 2025).
- Bars for "Q" combined Quintiles IMS (2016-17) and Qnity Electronics (2025).
- Staff: "Alpaca does indeed uses the stock symbol as the identifier for market data". Also: "we were missing the new “Q” ... entry". Staff said the issue "has been fixed".
- With `asof` before 2017-11-15 you get the old company. A similar thread exists for "AKTS" (May 2026).
- **Implication (mine):** a symbol plus a date is not a safe identifier. Check for large price gaps when one ticker's history spans two companies.

### 1c. Corporate actions
Source: https://docs.alpaca.markets/reference/corporateactions-1 (`GET /v1/corporate-actions`, read in full)
- `types`: `reverse_split, forward_split, unit_split, cash_dividend, stock_dividend, spin_off, cash_merger, stock_merger, stock_and_cash_merger, redemption, name_change, worthless_removal, rights_distribution, partial_call, reorganization, capital_gains_distribution`. There is no separate "symbol change" type. Ticker changes are in `name_change`.
- Filters: `symbols`, `cusips`, `types`, `start`/`end` ("Default is the current day"), `ids`, `limit` (default 100, max 1000), `data_quality` (`complete` default, or `all`).
- **How far back: not stated. Which plan: not stated.** A 403 means "the subscription does not cover the requested data."
- The page warns of delays: corporate actions "may not be available immediately after they are announced."
- The older Trading API endpoint `GET /v2/corporate_actions/announcements` (https://docs.alpaca.markets/reference/get-v2-corporate_actions-announcements-1) says: "This endpoint is deprecated". "The date range is limited to 90 days."
- The 2022 launch blog for announcements (https://alpaca.markets/blog/introducing-corporate-actions-api-announcements/, Feb 22 2022) says data goes back "dating back to April 2020". At that time symbol changes and delistings were not included. This is about the old endpoint, so the depth of the new `/v1/corporate-actions` is **UNVERIFIED**.
- Data quality: https://forum.alpaca.markets/t/incorrect-historical-data-of-stock-split-ratios/17839 (Sep to Nov 2025). A user found about 20 symbols with split or spin-off errors: wrong ratios (APD), missing splits (HSIC), and a false split (VAR, removed). Staff fixed them and added the `spin-off` bar adjustment on 2025-10-28. A staff reply mentions GE's "only split since 2016", which suggests coverage from 2016, but that is not stated as policy (**UNVERIFIED**). DELL: "we have no data for this symbol before that."

### 1d. Historical quotes (NBBO) and trades on the free plan
- https://docs.alpaca.markets/reference/stockquotes-1 (`GET /v2/stocks/quotes`): `feed` default `sip`. `start` and `end` default to 15 minutes ago "if the user lacks real-time feed access". `asof` works the same as for bars. `limit` max 10000, total across symbols.
- FAQ: "For historical queries, the `end` parameter must be at least 15 minutes old to query SIP data without a subscription." So historical SIP quotes (NBBO) and trades are free if the window ends at least 15 minutes ago. This reads as applying to all historical stock endpoints. No page singles out quotes.
- Depth: the plan table (https://docs.alpaca.markets/docs/about-market-data-api) gives one "Historical data timeframe: Since 2016" for both plans. No separate depth is stated for quotes or trades (**UNVERIFIED** per data type).
- Bars are built from trades: "Minute and daily bars are aggregated from trades." "the bar is only emitted if none of its fields (open, high, low, close, volume) are 0". So minutes with no qualifying trade have no bar (FAQ).
- Volume warning (my arithmetic, not Alpaca's): quotes for a liquid stock run to millions of rows per day. At 10,000 rows per call and 200 calls/min, a year of quotes for hundreds of stocks is not practical. Sampling (a few days, or short windows) is practical.

### 1e. Latest quote and snapshot on the free plan
- https://docs.alpaca.markets/reference/stocklatestquotes-1 (`/v2/stocks/quotes/latest`): `feed` default is "`sip` if the user has the unlimited subscription, otherwise `iex`". Allowed values include `delayed_sip`, "SIP with a 15 minute delay".
- https://docs.alpaca.markets/reference/stocksnapshots-1 (`/v2/stocks/snapshots`): returns "the latest trade, latest quote, latest minute bar, current daily bar and previous daily bar". Same default rule, and `delayed_sip` is allowed.
- FAQ: "All the latest endpoints (including the snapshot endpoint), require a subscription to be used with the SIP feed."
- Whether `delayed_sip` works on the free plan is implied by its existence but not stated outright (**UNVERIFIED**).

---

## 2. Free point-in-time index membership lists

| Source | Index | Coverage | Format | Licence/terms | Known problems |
|---|---|---|---|---|---|
| fja05680/sp500 (GitHub) | S&P 500 | 1996 to present (changes since 2019 in a separate file) | CSV: date rows with ticker lists; `sp500_ticker_start_end.csv` | MIT | Base file from Clenow's *Trading Evolved*. Later changes are cross-checked against Wikipedia, which shows "Selected Changes". "some missing symbols for those first 5 years". Some tickers "come and go multiple times". Count 487-507 (stats "as of 05-05-2021") |
| hanshof/sp500_constituents (GitHub) | S&P 500 | "1996/01/02 to present" | CSV, "each date contains a list of the constituents" | MIT | Method for the history not explained. Current list from Wikipedia. Last-update date not visible |
| index-constitution (PyPI 1.0.1, Oct 23 2026) | S&P 500, Nasdaq-100, Dow 30, CSI 300/500 | Not stated | Python + CSV | MIT | US data from Wikipedia. "lists Meta Platforms only as `META`, even for the period when it traded as `FB`". Lookups "do not resolve old tickers automatically" |
| Wikipedia "Historical components of the S&P 500" | S&P 500 | Intro says from 1963. Rows dense from 2000, sparse before (2 in 1976, none 1977-1993). Latest row Oct 30 2026 | Wiki table: date, added, removed, reason, refs | CC BY-SA (Wikipedia standard, not checked on page) | User-edited. No completeness claim. Some rows lack a reason or replacement. Many refs look like S&P announcements |
| Wikipedia "Historical components of the Nasdaq-100" | Nasdaq-100 | Visible rows back to Feb 1 2007 (part of the page not read) | Wiki table with exact dates | as above | Intro says "As of July 2026, 540 companies have been components", but the table has later rows. Cites Nasdaq releases and news |
| Wikipedia S&P 100 | S&P 100 | **Current list only** ("as of September 21, 2026") | | | **No free history found** |
| Wikipedia Russell 1000 | Russell 1000 | No members, no history. "1,004 (April 30, 2026)" members | | | **No free history found** |
| FTSE Russell recon page (lseg.com) | Russell 3000/Microcap | Only the current preliminary add/delete PDFs (Dec 2026 recon, effective Dec 11 2026) and historical **breakpoints** 2009 to June 2026 | PDF | Site terms not reviewed | No archive of past member lists linked. Semi-annual recon since 2026 |
| iShares product pages (e.g. IWB) | Russell 1000 via ETF | "Download latest fund holdings CSV data" only | CSV | "Holdings are subject to change" | No past-date selector on the page. A rumoured past-date URL parameter could not be confirmed (**UNVERIFIED**) |
| State Street SPY page | S&P 500 via ETF | "Download All Holdings: Daily", latest only (as of Nov 25 2026) | xlsx | Third-party data "no warranties" | No history offered on the page |
| SEC Form N-PORT data sets | Any fund (IVV, SPY*, IWB, QQQ*) | "October 2019 - September 2026", quarterly ZIPs | ZIP of tables | Public SEC data | Starts 2019 Q4, so 2016-2019 is not covered. Which months are public is not stated on the page (**UNVERIFIED**). *SPY and QQQ are unit investment trusts, so whether they file N-PORT is **UNVERIFIED** |

Pages opened: https://github.com/fja05680/sp500, https://github.com/hanshof/sp500_constituents, https://pypi.org/project/index-constitution/, https://en.wikipedia.org/wiki/Historical_components_of_the_S%26P_500, https://en.wikipedia.org/wiki/List_of_S%26P_500_companies ("503 common stocks which are issued by 500 companies"), https://en.wikipedia.org/wiki/Historical_components_of_the_Nasdaq-100, https://en.wikipedia.org/wiki/Nasdaq-100 (reconstitution "annually after the close of trading on the third Friday in December"), https://en.wikipedia.org/wiki/S%26P_100, https://en.wikipedia.org/wiki/Russell_1000_Index, https://www.lseg.com/content/lseg/en_us/ftse-russell/russell-reconstitution, https://www.ishares.com/us/products/239707/ishares-russell-1000-etf, https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy, https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets.

Two problems apply to all the free lists:
- **Ticker identity.** These lists use tickers, not permanent IDs. Joining them to Alpaca bars needs `asof` set to each membership date, or a manual mapping. Renames (FB to META) and reused tickers ("Q") are where joins break.
- **Index membership is not the same as liquidity rank.** Membership needs S&P committee or Nasdaq rules. A dollar-volume ranking does not.

---

## 3. Survivorship and look-ahead bias with a "most liquid N" universe

Size of the bias (abstract pages read, full texts not read):
- **Daniel, Sornette, Wohrmann (2009)**, "Look-Ahead Benchmark Bias in Portfolio Performance Evaluation", *Journal of Portfolio Management* 36(1), peer-reviewed. https://arxiv.org/abs/0810.1922. Data: CRSP 1926-2006, top 500 US stocks by capitalization. Using index members from the end of the test rather than the start inflates Sharpe ratios and understates drawdowns, by "up to 8% per year" with the S&P 500 as benchmark (abstract wording, summarized). A search snippet of the full text gives about 6.4% versus 2.3% a year for 2001-2006, equal-weighted current versus point-in-time members (**search snippet only**).
- **Shumway (1997)**, "The Delisting Bias in CRSP Data", *Journal of Finance* 52(1), peer-reviewed. https://scholarsarchive.byu.edu/facpub/9278. "delists for bankruptcy and other negative reasons are generally surprises". "Using over-the-counter price data, I show that the omitted delisting returns are large." The often-quoted -30% NYSE/AMEX figure was not on the page (**UNVERIFIED**).
- **Shumway and Warther (1999)**, *Journal of Finance* 54(6), DOI 10.1111/0022-1082.00192. https://ideas.repec.org/a/bla/jfinan/v54y1999i6p2361-2379.html. They suggest a corrected return of "−55 percent for missing performance‐related delisting returns" on Nasdaq. After correction, the Nasdaq size effect disappears.
- **Ranse (2026)**, arXiv 2603.19380, not peer-reviewed, India small caps 2016-2025 (https://arxiv.org/abs/2603.19380). Survivor-only backtests overstate returns by 4.94 points a year. Annual turnover is 82.5%, of which 16.1% is delisted names. This is a different market and size range, so it only shows how big the effect can be.

The standard remedy:
- On each rebalance date, rank by trailing dollar volume (or market cap) among all symbols that traded then, including later-delisted ones. Use only data up to that date. Hold until the next rebalance. Include the delisting return, or a stand-in such as Shumway's.
- QuantConnect's US Equity Coarse Universe (https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/us-equity-coarse-universe.md) is "a daily universe of all trading stocks in the US". It starts "January 1998" and covers "30,000 US Equities in total, with approximately 8,000 Equities per day". It shows delisted companies in examples and excludes OTC. Its examples sort by `dollar_volume` and take the top N. This is a vendor's version of the same remedy.
- Kakushadze and Yu, "Statistical Risk Models" (*J. Investment Strategies* 2017, https://arxiv.org/abs/1602.08070; abstract read). A search snippet says the universe is the top stocks by average daily dollar volume, rebalanced monthly. It also says tickers came from a single date, so the authors accept some survivorship bias (**search snippet only**, PDF could not be read).
- **What this needs from Alpaca (my inference):** a list of every symbol that traded on each past date. Alpaca's inactive assets plus the Q/WFM cases suggest that list is incomplete and has no dates. A workable proxy is to treat a symbol as existing on a date if Alpaca returns SIP daily bars for it then. Whether delisted names that went OTC keep pre-delisting SIP bars is **UNVERIFIED**, since the WFM case suggests yes.

---

## 4. What trading the largest US stocks costs

### 4a. Documented spreads
- **Tick size.** The SEC's 2024 half-penny tick for stocks with a time-weighted average quoted spread of $0.015 or less (https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/tick-sizes) has been postponed twice:
  - Release 34-104172, Oct 31 2025, moved it "Until the first business day of November 2026" (https://www.govinfo.gov/content/pkg/FR-2025-11-17/html/2025-19926.htm).
  - Release 34-105656, June 11 2026, moved it "Until the first business day of November 2027" (https://www.govinfo.gov/content/pkg/FR-2026-06-15/html/2026-11997.htm).
  - So from 2016 to today, the minimum quoted spread for stocks priced at $1 or more is 1 cent.
- **How many stocks are at that floor.** The adopting release says "up to 74.3% of the share volume transacted in NMS stocks in 2023 may have bid-ask spreads" constrained by the penny tick (https://www.govinfo.gov/content/pkg/FR-2024-10-08/html/2024-21867.htm, first 100k characters read).
- **What one cent means in bps (my arithmetic).** 1 cent is 2 bps on a $50 stock, 0.5 bps on $200, and 0.2 bps on $500. A round trip that crosses a one-cent spread costs one full spread.
- **Older level for large stocks.** Heston, Korajczyk, Sadka (*Journal of Finance* 2010; https://ar5iv.labs.arxiv.org/html/1005.3535, full text read) cite Gurliacci, Jeria and Sofianos (2009): "the typical quoted half-spread of S&P 500 stocks" in May 2008 "is 1.7 basis points". That is about 3.4 bps for the full spread, from a 2008 secondary citation.
- **Bias in measured spreads.** Hagströmer (2021), "Bias in the effective bid-ask spread", *Journal of Financial Economics* 142(1), DOI 10.1016/j.jfineco.2021.04.018 (https://econpapers.repec.org/RePEc:eee:jfinec:v:142:y:2021:i:1:p:314-337, abstract only). The midpoint effective spread overstates the true cost by 13-18% on average for S&P 500 stocks, and up to 97% for low-priced stocks. Search snippets give S&P 500 effective spreads of about 2.7-2.8 bps in a December 2015 week (**search snippet only, UNVERIFIED**).
- **Institutional trade costs.** Frazzini, Israel, Moskowitz (2018), "Trading Costs", AQR working paper (https://www.aqr.com/Insights/Research/Working-Paper/Trading-Costs, abstract page). Sample: $1.7 trillion of live trades, 21 markets, 19 years. "We find actual trading costs to be an order of magnitude smaller than previous studies suggest." Their bps figures (about 9 bps mean market impact) come from secondary summaries (**UNVERIFIED**).
- **Recent bps by size group (top 100 and top 500, 2020s):** I could not open a source that gives them. Nasdaq's economic research articles timed out every time (**UNVERIFIED**). The NBER, Fed and HEC PDFs could not be parsed.
- **Time of day.** Krause, Fiegen, Guhr (2018), arXiv 1812.07369, not peer-reviewed, Nasdaq stocks (abstract read): spreads show "a slow power law decline ... during the whole trading day" after a volatile opening period. Large-tick stocks narrow to one tick "shortly after opening", and the length of the opening period varies a lot between stocks. A 1999 NYSE/AMEX study says spreads fall "sharply in the first few minutes" (**search snippet only**). I found no recent bps figures for the first minutes after the open for large caps (**UNVERIFIED**).

### 4b. Estimating the spread from OHLC bars
| Estimator | Paper (venue, peer-reviewed) | Inputs and frequency | Documented accuracy | Read |
|---|---|---|---|---|
| Corwin and Schultz (CS) | "A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices", *J. Finance* 67(2) 2012, 719-760, DOI 10.1111/j.1540-6261.2012.01729.x | Daily high and low over 1-day and 2-day windows. Daily highs are mostly buys and lows mostly sells | Secondary papers cite a cross-sectional correlation with TAQ of 0.447, against 0.224 for Roll (**search snippet only**). Needs ad hoc fixes for overnight gaps and negative values | Metadata only. Wiley page 403 |
| Abdi and Ranaldo (AR) | "A Simple Estimation of Bid-Ask Spreads from Daily Close, High, and Low Prices", *RFS* 30(12) 2017, 4437-4480, DOI 10.1093/rfs/hhx084 | Daily close, high and low. The mid-range is a proxy for the efficient price | Abstract: "generally provides the highest cross-sectional and average time-series correlations with the TAQ effective spread benchmark", and is most accurate "for less liquid stocks" | Abstract |
| Ardia, Guidotti, Kroencke (EDGE) | "Efficient estimation of bid–ask spreads from open, high, low, and close prices", *JFE* 161 (2024) 103916, DOI 10.1016/j.jfineco.2024.103916, CC BY 4.0 | Open, high, low and close, at any frequency. GitHub: "Generally, the higher the frequency, the better". Choose a frequency "so that the average number of trades per period is at least two". At least 3 observations | Abstract: "Popular bid–ask spread estimators are downward biased when trading is infrequent". EDGE "dominates other estimators from transaction prices". Negative estimates are set to zero when signed | Abstract + code README (https://github.com/eguidotti/bidask, https://cran.r-project.org/web/packages/bidask/refman/bidask.html). Full text 403/PDF |

Main counter-evidence: Jahan-Parvar and Zikes (2023), "When Do Low-Frequency Measures Really Measure Effective Spreads?", *RFS* 36(10) 4190-4232, DOI 10.1093/rfs/hhad028 (https://ideas.repec.org/a/oup/rfinst/v36y2023i10p4190-4232..html). Fed working paper FEDS 2019-051 (https://www.federalreserve.gov/econres/feds/when-do-low-frequency-measures-really-measure-transaction-costs.htm). Both abstracts read.
- Daily-data measures for US equities are "highly upward biased and imprecise". "the bias arises when the effective spread is small relative to volatility". It "has become more acute over time".
- They also find that volatility, not liquidity, drives the variation in these measures.

Do the estimators work on one-minute bars of one-cent-spread stocks? No source I opened tests this, so it is **UNVERIFIED**.
- What the sources do say: EDGE prefers high frequency and is designed for discretely observed prices. Jahan-Parvar and Zikes show the failure case is a spread that is small relative to volatility.
- My inference: a megacap's one-minute price moves are often several bps against a spread of well under 1 bp. That is the failure case, unless the estimator's bias correction handles it.
- Alpaca bars are built only from trades and skip empty minutes. So the "at least two trades per bar" rule holds for large caps, but bar highs and lows include odd-lot and off-exchange prints, depending on Alpaca's condition rules.
- Because free historical SIP quotes exist (section 1d), the lab can **measure** quoted spreads directly on sample days and compare any estimator against them.

---

## 5. What the lab can build from free data today

- **Universe size.** About 500-1,000 US stocks ranked by trailing dollar volume from Alpaca SIP daily bars, back to 2016.
  - The rank on each date can use only symbols with bars on that date. Symbols come from active plus inactive assets, plus the free S&P 500 history files as a cross-check.
  - How free of survivorship bias this is: partly. Alpaca has no dated historical asset list. Inactive symbols are renamed or numbered. Some delisted names have no bars, or have bars only on OTC, which free users cannot get. Mapping gaps have mixed two companies under one ticker. Coverage of names delisted from 2016 to 2026 is **UNVERIFIED** until it is tested on known cases (for example WFM, and S&P 500 deletions from the GitHub file).
  - The **S&P 500 since 2016** is the only index with a free daily point-in-time list (MIT licence, with stated gaps). The **Nasdaq-100** can be rebuilt from the dated Wikipedia changes table since 2007. The **S&P 100 and Russell 1000** cannot be rebuilt from free sources I found.
- **Corporate actions.** Bars can be adjusted for splits, dividends and spin-offs (`adjustment=all`). Alpaca's corporate-actions endpoint lists splits, dividends, spin-offs, mergers, name changes and worthless removals, but its depth and plan are not documented, and it has had errors that were fixed in 2025. There is no free delisting-return series. Shumway and Warther's -55% (Nasdaq performance delistings) is the literature's stand-in.
- **Trading cost.**
  - Floor: half the quoted spread per side. Since the penny tick holds until at least November 2027, that is half a cent per side for many large stocks, or about 0.1-1 bp depending on price.
  - Measured cost: the lab can compute real quoted spreads from free historical SIP quotes, including the first minutes after the open, on sample days.
  - OHLC estimators (EDGE, AR, CS) are documented to be biased upward when spreads are small relative to volatility, and have no published test on one-minute bars of penny-spread stocks (**UNVERIFIED** for that use).
  - Paper fills: Alpaca paper fills do not model market impact (see the earlier file).
