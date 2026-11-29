# One-minute US stock and ETF data sources: what is true on 2026-11-28

Scope: a factual check of where the lab could get (a) 10+ years of historical one-minute bars for SPY, QQQ, IWM, the sector SPDRs and some large stocks, and (b) near-real-time prices for a paper loop that decides about once a minute. Each fact comes from the provider's own page, opened on 2026-11-28, unless it is marked **UNVERIFIED** or **third-party**. Nothing was signed up for or downloaded. Prices and limits change often, so check them again before relying on them.

## Comparison table

| Source | Account / key needed | Free 1-min history depth | Feed for bars | Adjusted? | Free "live" data | Free rate limit | Cheapest paid step |
|---|---|---|---|---|---|---|---|
| **Alpaca Basic** (free) | Yes, email sign-up, API key | "Since 2016" (about 10.9 years) | IEX by default. SIP (all US exchanges) can be requested if the window ends at least 15 minutes ago | Optional: `adjustment` = raw (default), split, dividend, spin-off, all | Real-time **IEX only**, websocket up to 30 symbols | 200 historical calls/min, 10,000 bars per page | Algo Trader Plus $99/mo: real-time SIP, no 15-minute limit, 10,000 calls/min |
| **Massive** (was Polygon.io) Basic | Yes, API key | 2 years | SIP | not checked | None ("End-of-day") | 5 calls/min | Starter $29/mo: 5 yrs, 15-min delayed. Developer $79/mo: 10 yrs, 15-min delayed, flat files |
| **Tiingo** Starter | Yes, API key | Intraday "from August 2017" (about 9.3 yrs) | IEX only | not stated | Real-time IEX (REST + websocket) | 50/hour, 1,000/day, 500 symbols/month, 1 GB/month | Power $30/mo: 10,000/hour, 40 GB |
| **Twelve Data** Basic | Yes, API key | 1-min "only from February 10, 2020" (about 6.8 yrs). Homepage says "2022" (conflict) | not stated | not checked | Pricing page lists US equities for Basic, but "real-time US stocks" is listed as a Grow add-on (unclear) | 8 credits/min, 800/day | Grow $29/mo |
| **Alpha Vantage** free | Yes, email | Endpoint covers "since 2000-01", but it is labelled "Premium" | not stated | Yes by default (`adjusted=true`) | None. Real-time and delayed need a premium entitlement | 25 requests/day | $49.99/mo (75 req/min) |
| **Finnhub** free | Yes, API key | None. Candles say "Premium Access Required" | n/a | Intraday "unadjusted" | `/quote` real-time US quote, not marked premium. Websocket trades | 30 calls/sec cap on all plans. Free per-minute cap **UNVERIFIED** (third-party says 60/min) | Price not seen (pricing page would not render) |
| **EODHD** free | Yes, email | None (free tier excludes intraday) | not clear | Intraday raw, "does not retroactively adjust" | 15-min delayed | 20 calls/day | $29.99/mo: 1-min "since 2004" |
| **Yahoo** via yfinance | No account | 1m: last 30 days (8 days per call). 2m-30m: 60 days. 1h: 730 days | Yahoo (not stated) | `auto_adjust=True` default | Unofficial | Unpublished | n/a. Yahoo terms forbid automated collection |
| **Stooq** | Third-party says a CAPTCHA key is now needed | **UNVERIFIED** (third-party: 5-min about 1 month, hourly about 9 months) | not stated | not stated | n/a | Daily hit limit (third-party) | n/a |
| **Kibot free samples** | Not stated for intraday | 3 months, **IBM and OIH only**. Plus 30 days of tick data for IVE and WDC | not stated | Adjusted and unadjusted files | n/a | one-time snapshot | paid archive (price not checked) |
| **FirstRate Data free samples** | "No sign-up needed" | 2 weeks (21 Sep to 2 Oct 2026), 686 tickers | Paid data: "25 exchanges (including dark pools)" | Paid bundles: "adjusted for splits and dividends" | n/a | n/a | SPY 1-min from 3-Jan-2000. Price not shown in page text. Updates $99.95/yr |
| **Schwab Trader API** | Schwab login + developer app approval | 1-min about 48 days (library observation, not official) | Schwab (not stated) | not stated | Real-time quotes for account holders (official page **UNVERIFIED**: 403) | **UNVERIFIED** | Free with an account |
| **Databento** | Yes, account + **credit card** | US equities history "starting from 2018" (about 7-8 yrs), so 10 years is not available | Consolidated across exchanges/ATSs (EQUS datasets) or per exchange | n/a (raw prints) | Live needs a paid plan ($199/mo Standard) | n/a | Pay-as-you-go "from $0.40/GB". $125 free credits |

---

## 1. Alpaca (alpaca.markets)

**Free "Basic" market-data plan** (https://docs.alpaca.markets/docs/about-market-data-api)
- Basic is free and is the default for Paper and Live accounts. The page says "this plan only includes limited real-time data."
- Historical timeframe for equities: "Since 2016". The Basic limit on historical data is the "latest 15 minutes". On Algo Trader Plus it is "no restriction."
- Real-time feed on Basic: "only the IEX exchange." On Algo Trader Plus: "All US Stock Exchanges."
- Rate limits: historical calls "200 / min" on Basic and "10,000 / min" on Plus. Websocket: "30 symbols" for equities on Basic, "Unlimited" on Plus.
- Paid plan: **Algo Trader Plus, $99/month**, "includes complete market coverage for stocks and options."

**Which feed the free history comes from** (https://docs.alpaca.markets/docs/historical-stock-data-1, https://docs.alpaca.markets/docs/market-data-faq, https://docs.alpaca.markets/reference/stockbars)
- IEX: "This is the only feed that can be used without a subscription." IEX carries about 2.5% of market volume.
- SIP consolidates all US exchanges (100% of volume). The FAQ says free users can query SIP history only if the `end` time is at least 15 minutes old. Otherwise they get "subscription does not permit querying recent SIP data." An Alpaca forum post (third-party, user-written) says the same thing: free plans get full-market history older than 15 minutes.
- So the 15-minute restriction applies to the most recent SIP data, not to older history.
- The bars endpoint `feed` parameter takes `iex`, `otc`, `sip`, `boats`. The reference lists the default as `sip`, though other pages describe IEX as the free default. Pass `feed` explicitly.
- Adjustment: `adjustment` = `raw`, `split`, `dividend`, `spin-off`, `all`. "Default: `raw`."
- Timeframe: "`[1-59]Min`". Limit: default 1000, maximum 10000, and "The limit applies to the total number of data points, not per symbol!"
- Without real-time access, `end` defaults to "15 minutes before the current time."
- Rough size (my arithmetic, not from Alpaca): 12 symbols x 10.9 years x about 252 days x up to about 960 extended-hours bars per day is about 32 million bars. At 10,000 bars per call that is about 3,200 calls, roughly 16 minutes at 200 calls/min.

**Paper-trading-only account** (https://docs.alpaca.markets/docs/paper-trading)
- To open: "All you need to do is sign up with your email address." Anyone globally can create one.
- Fills: simulated "based on the real-time quotes", and "all orders submitted in paper trading will be matched against the best available current market price (NBBO)." Orders fill only when marketable. Size is not checked against NBBO quantity, and about 10% of eligible orders get a random partial fill.
- Not simulated: market impact, information leakage, latency slippage, queue position, price improvement, regulatory fees, and dividends ("does NOT simulate dividends").
- Data entitlement on paper-only accounts: "you are only entitled to receive and make use of IEX market data." The page does not explain how NBBO fills fit with IEX-only data.
- **Pattern-day-trader checks:** the paper-trading page does not mention PDT. Older forum threads (third-party) show paper orders rejected with "trade denied due to pattern day trading protection" under $25,000 equity. That regime has since ended:
  - FINRA Regulatory Notice 26-10 (https://www.finra.org/rules-guidance/notices/26-10): "The effective date of the amendments is June 4, 2026". The new standards "replace in their entirety the outdated day trading margin requirements, including the day trade count requirements" for "pattern day trader". Brokers may phase in until October 20, 2027.
  - Alpaca's intraday margin page (https://docs.alpaca.markets/us/docs/the-intraday-margin-rule, updated 2026-11-24): "The definition of a 'pattern day trader' has been eliminated" and "The specific $25,000 equity minimum required to day trade has been removed." Reg T still applies (about $2,000 for margin accounts).
  - Alpaca blog (https://alpaca.markets/blog/finra-retires-the-pdt-rule-introducing-alpacas-new-intraday-margin-framework/, updated June 4, 2026): "We have officially lifted the Pattern Day Trader rule". The PDT fields are to be "completely removed from the API by July 6, 2026."
  - Whether the **paper** environment follows the same rule is not stated on any page I opened (**UNVERIFIED**). Alpaca's wash-trade protection does apply to paper ("Our wash trade protection also applies to your paper trading account", https://docs.alpaca.markets/docs/user-protection).
- Terms on personal automated use: the product is an API built for automated use. I did not open Alpaca's legal agreements (**not checked**).

## 2. Polygon.io, now Massive (massive.com)

- polygon.io/pricing returns "301 Moved Permanently" to https://massive.com/pricing. The company name is "Massive.com, Inc."
- Plans, read from https://massive.com/stocks (the pricing page did not render all tiers):
  - Basic $0/month: 5 API calls/min, **2 years** history, "End-of-day" timeliness, minute aggregates included, no flat files, no websockets.
  - Starter $29/month: unlimited calls, 5 years, 15-minute delayed, flat files, websockets.
  - Developer $79/month: unlimited calls, **10 years**, 15-minute delayed, flat files.
  - Advanced $199/month: 20+ years, real-time.
  - "Individual plans are SIP-based end to end", so the bars come from all US exchanges. Plans are for individual use. Advanced is limited to non-professional users.
- Rate limit (https://massive.com/knowledge-base/article/what-is-the-request-limit-for-massives-restful-apis): "the free Basic tier of each product allows 5 requests a minute". Every paid tier "is unlimited for that product."
- Not checked: adjustment default, sign-up fields, and the terms text.

## 3. Tiingo, Twelve Data, Alpha Vantage, Finnhub, EODHD

**Tiingo** (https://www.tiingo.com/products/iex-api, https://www.tiingo.com/about/pricing, https://www.tiingo.com/documentation/iex)
- "Intraday data from August 2017". Source is the IEX exchange: "a direct cross-connect into the IEX exchange." Volume is "The number of shares traded on IEX only."
- Real-time: "Real-time - Prices Updated Instantly". Websockets for "real-time tick trades and top-of-book updates."
- Free Starter: 50 requests/hour, 1,000/day, 500 unique symbols/month, 1 GB/month. Power: $30/month.
- Licence: "Internal Use Only", meaning personal use with no sharing or displaying the data.
- The docs suggest users "switch to 24x5" for a consolidated successor feed. Its history depth was not found (**UNVERIFIED**).
- 1-min resampling is not confirmed on the docs page I read. pandas-datareader (third-party) documents "1min" as the minimum.
- A 2018 user report (third-party) found intraday reached only about 4 months back. This conflicts with the product page's August 2017 claim.
- Adjustment: not stated.

**Twelve Data** (https://twelvedata.com/pricing, https://support.twelvedata.com/en/articles/5656039-how-to-get-historical-prices)
- Basic is free: 8 credits/min, "daily API limit of 800." Basic markets are US equities and ETFs, forex and crypto.
- Grow ($29/month) is listed as adding "real-time US stocks", so the US data freshness on Basic is unclear.
- History: "the 1-minute OHLC data is available only from February 10, 2020". At most 5000 records per request. The homepage gives a different start ("2022"), which is a conflict.
- Basic is for personal or internal use and "not licensed for commercial use."

**Alpha Vantage** (https://www.alphavantage.co/documentation/, https://www.alphavantage.co/premium/, https://www.alphavantage.co/support/)
- TIME_SERIES_INTRADAY: "Any month in the last 25+ years since 2000-01 (January 2000) is supported." Data is adjusted by default and includes extended hours by default.
- The endpoint is labelled "This is a premium endpoint." The docs say realtime, 15-minute delayed and historical intraday all require a premium plan.
- Free tier: "25 API requests per day." The cheapest premium plan is $49.99/month for 75 requests/min.
- Sign-up asks for a role, an optional organization, and an email ("We highly recommend that you use a legitimate email address").

**Finnhub** (https://finnhub.io/static/swagger.json. The pricing and docs pages would not render)
- `/stock/candle`: "Premium Access Required". "Daily data will be adjusted for Splits. Intraday data will remain unadjusted." Intraday comes one month per request.
- `/quote`: "Get real-time quote data for US stocks. Constant polling is not recommended. Use websocket if you need real-time updates." No premium flag.
- "On top of all plan's limit, there is a 30 API calls/ second limit." The websocket allows "1 API key can only open 1 connection at a time."
- The free per-minute limit and the prices are **UNVERIFIED**.

**EODHD** (https://eodhd.com/pricing, https://eodhd.com/financial-apis/intraday-historical-data-api)
- Free plan: "20 free API calls per day". It includes end-of-day prices (1 year) and 15-minute delayed live data. Intraday is not included.
- Intraday needs "EOD + Intraday" at $29.99/month: "1-minute data available since 2004, including pre-market and after-hours trading." Each 1-minute request covers at most 120 days and costs 5 calls.
- "EODHD does not retroactively adjust historical intraday prices for later stock splits or dividends."
- "Intraday data is delayed and finalized about 2-3 hours after the market close."
- Source: the page heading is "US Stocks (NYSE and NASDAQ)". A site-wide disclaimer says pricing comes from "OTC, peer to peer trades and trading platforms over 100+ sources" and "We are not using exchanges data feeds for the pricing data". That disclaimer seems aimed at CFDs and forex, so its meaning for US stock bars is unclear.

## 4. Sources with no account

**Yahoo Finance via yfinance** (https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html, https://github.com/ranaroussi/yfinance, source `yfinance/scrapers/history.py`)
- Intervals: "1m,2m,5m,15m,30m,60m,90m,1h,1d,5d,1wk,1mo,3mo". The docs say "Intraday data cannot extend last 60 days".
- Limits in the code: 1m lookback `timedelta(days=30)` with `period="max"` start "8 days". 2m-30m: 60 days. 1h: 730 days. So 1-minute history is about 30 days at most, and 1h about 2 years.
- `auto_adjust` default is True.
- The yfinance README says "the Yahoo! finance API is intended for personal use only" and points users to Yahoo's terms.
- Yahoo Terms (https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html), section 2(d)(9), forbid you to "access or collect data ... from our Services using any automated means ... including but not limited to robots, spiders, scrapers ... for any purpose without our express, prior permission." Section 2(e) says you must not "try to access them using a method other than the interface."

**Stooq**: stooq.com/db/ and /db/h/ returned empty pages, so this is **UNVERIFIED**. Third-party sources (apis.io, 2026) say an API key from a CAPTCHA form is now needed, hourly history is about 9 months and 5-minute history about 1 month, and there is a daily hit limit.

**Kibot free samples** (http://www.kibot.com/free_historical_data.aspx)
- "One-minute regular-session bars covering the most recent three months", for **IBM and OIH only**, in adjusted and unadjusted files.
- Tick and 1-min bid/ask data for IVE and WDC, "Last 30 days".
- SPY is not included. The samples are a one-time snapshot, "not a trial of the full catalog."

**FirstRate Data** (https://firstratedata.com/free-intraday-data, https://firstratedata.com/i/etf/SPY, https://firstratedata.com/)
- Free: "two weeks of intraday data for any ticker listed below" (21 Sep to 2 Oct 2026, 686 tickers), "No sign-up needed."
- Paid: SPY 1-min "3-Jan-2000 to 27-Nov-2026", "aggregated from 25 exchanges (including dark pools)", "adjusted for splits and dividends."
- Updates cost "$99.95" a year after the first month. The dataset price was not shown in the page text (**UNVERIFIED**).

## 5. Charles Schwab Trader API

- developer.schwab.com returned 403, so the official pages are **UNVERIFIED**. Facts below come from the schwab-py library docs (third-party).
- History (https://schwab-py.readthedocs.io/en/latest/client.html): 1-minute "currently appears to return up to 48 days of data". 5/10/15/30-minute data appears to return "approximately nine months". Daily data goes back as far as 1985 for AAPL. Extended hours default to true.
- Requirements (https://schwab-py.readthedocs.io/en/latest/getting-started.html, .../auth.html): "create a developer account with Schwab and register an application". The app must reach "Ready For Use", which "can take up to a few days". It needs a callback URL such as `https://127.0.0.1:8182`, plus an app key and secret, and a browser sign-in.
- "Tokens are only good for seven days", and "There is currently no way to make a refresh token last longer than seven days". The owner would have to sign in again about weekly.
- It is not a source of 10-year minute history.

## 6. Databento and pay-as-you-go

- Sources: https://databento.com/stocks, https://databento.com/catalog/us-equities, https://databento.com/docs/faqs/usage-pricing-and-data-credits.md, https://databento.com/blog/why-payment-information-required
- History: "Up to 7 years of stock price history", "starting from 2018". The catalog says "8+ years". Either way, **ten years is not available.**
- Historical data is usage-based, "from $0.40/GB" and "billed per byte consumed." "All new users receive $125 in free credits upon signup", and they "expire after 6 months".
- Sign-up: "Credit or debit card information is required to verify the authenticity of your account."
- Plans: Standard "$199" per month. Plus "$1,500" and Unlimited "$4,000" per month, both with an annual contract. Live data needs a plan.
- The Jan 2025 blog said Standard includes "the entire history of OHLCV-1s/-1m". The catalog now says Standard includes "1 year of L1 history". These conflict.
- OHLCV: "If no trade occurs within the interval, no record is printed."
- Estimate (mine, not Databento's): a record is about 55-56 bytes. 10 ETFs x about 8 years x 252 days x up to about 960 bars is about 19 million records, or about 1.1 GB. At $0.40/GB that is under $1, well inside the $125 credit. The actual per-GB rate for the chosen dataset (consolidated EQUS.MINI or a single exchange like XNAS.ITCH) was not shown, so the cost is **UNVERIFIED**. Use the portal quote or `metadata.get_cost`.

---

## What the lab could get for free today

1. **Alpaca free Basic (best fit).**
   - History: one-minute bars "Since 2016", about 10.9 years. Request `feed=sip` to get the consolidated all-exchange tape, with the window ending at least 15 minutes ago. Without that, the default may be IEX, only about 2.5% of volume.
   - Adjustment: set `adjustment=all` (or split/dividend), because the default is `raw`.
   - Limits: 200 calls/min, 10,000 bars per call. My estimate is that about 12 symbols download in well under an hour.
   - Live: the paper loop gets real-time **IEX-only** prices (websocket, 30 symbols) or SIP that is 15 minutes late. Paper fills are simulated against NBBO.
   - The owner would have to sign up with an email (paper-only), generate API keys himself, and store them with `ops/set-secret.sh`.
   - Open question: whether Alpaca paper still applies PDT-style checks after FINRA retired PDT on June 4, 2026 is not stated (**UNVERIFIED**).
2. **Tiingo free Starter (backup).**
   - History: IEX-only intraday "from August 2017", about 9.3 years, with real-time IEX.
   - Limits: 1,000 requests/day, 500 symbols/month and 1 GB/month make a ten-year download slow. A third-party report suggests the real depth may be shorter.
   - The owner would have to create an account and generate an API token himself.

No free option gives ten years of consolidated minute bars plus real-time consolidated quotes. Massive free gives only 2 years (Developer at $79/mo gives 10). Yahoo gives only 30 days of 1-minute data and its terms forbid automated collection. Databento starts in 2018 and needs a card.
