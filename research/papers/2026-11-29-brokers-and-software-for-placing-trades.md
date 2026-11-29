# Brokers, delay, fill quality and software for placing trades: what is documented on 2026-11-29

_Compiled 2026-11-29 by a research agent for the lab. This file compares tools only. The lab stays on paper, and nothing here is a recommendation. It builds on `2026-11-28-minute-data-sources.md` (data feeds, Alpaca paper fills, the Schwab 7-day token) and `2026-11-28-who-profits-from-trading-often.md` (costs, regulatory fees, the end of the pattern-day-trader rule, Schwarz et al. on broker price differences). Those facts are referred to here, not repeated._

**How to read the labels**
- No label: I opened the provider's own page, a regulator's page or a filing, and the fact is on it.
- **snippet**: the fact came only from a search-engine excerpt of the provider's page, because the page itself refused to load (HTTP 403). Treat it as likely but unconfirmed.
- **third-party**: the fact comes from a review site, a library's docs or a forum, not the provider.
- **UNVERIFIED**: I could not confirm it on any opened page.

**Pages that blocked automated reading:** every interactivebrokers.com page, schwab.com, developer.schwab.com, tradestation.com, developer.etrade.com, and most of docs.tradier.com (404 on the JavaScript-rendered pages). For those brokers, the regulatory filings hosted by FINRA, the broker's GitHub-hosted API docs, and third-party pages were used instead. Re-check them in an ordinary browser before relying on them.

Nothing was signed up for, downloaded or installed. No personal details were entered anywhere.

---

## How the options compare for a small account trading a few times an hour

Documented facts only. "PFOF" means payment for order flow: the broker is paid by a wholesaler (a market-making firm such as Citadel Securities or Virtu) for sending it customer orders.

| Broker | US stock/ETF commission | Where orders go (as the broker states it) | Real-time data | API and limits | Paper or test account through the API | Login or upkeep burden |
|---|---|---|---|---|---|---|
| **Alpaca** | $0, plus regulatory fees on sells (prior file) | Receives PFOF. In Q3 2026, S&P 500 orders went to Citadel (47-54%), Jane Street, Virtu and G1 (GTS) | Free: IEX only (about 2.5% of volume). Full consolidated feed (SIP): $99/month (prior file) | REST and websocket. 200 requests/min per account (support article, Dec 2022) | Yes. Fills simulated at the NBBO, with no latency, queue or market impact (prior file) | API keys. No daily login is documented |
| **Interactive Brokers, Pro plan** | Fixed $0.005/share, $1.00 minimum, 1% maximum. Tiered from $0.0035/share plus pass-through fees (**snippet**, page 403; one IBKR table gives a $0.80 minimum and a 0.4% maximum, a conflict) | Its own Smart Order Router sends orders to exchanges, its own ATS and some market makers. The 606 report says "no payment for order flow" with the "PRO" market-maker venues. It keeps exchange volume rebates and does not pass them on | Free streaming from Cboe One and IEX, not consolidated. A $10/month bundle is waived at $30 of commissions (**snippet**) | TWS API: 50 messages/second. It also needs IBKR's TWS or IB Gateway program running | Yes, for an approved, funded live account | Daily restart (automatic since v974). Manual login weekly after the Saturday reset |
| **Interactive Brokers, Lite plan** | $0, with exceptions for heavy use of open, close and after-hours orders | "Normally routed to select over-the-counter market makers". They pay IBKR 12% of the quoted spread on marketable orders, and IBKR states this may reduce clients' price improvement | as Pro (**snippet**) | Whether the Lite plan can use the API was not confirmed (**UNVERIFIED**) | **UNVERIFIED** | as Pro |
| **Charles Schwab** (thinkorswim owner) | $0 online (**UNVERIFIED**, page blocked) | Receives PFOF: at most $0.001/share on marketable orders and $0.0033/share on non-marketable orders (**snippet** of its 606 report; PDF not machine-readable) | Real-time for account holders (**UNVERIFIED**) | 120 non-order requests/min. Orders 0-120/min, set by the user at app registration (**third-party**, transition-era forum post) | No API sandbox (**third-party**). thinkorswim paperMoney exists but is used by hand | Developer app approval. 7-day refresh token, so a browser re-login about weekly (prior file, third-party) |
| **Tradier** | Lite $0.35/trade with $0/month. Pro $0/trade at $10/month. Pro Plus $0/trade at $35/month. $0 minimum | Receives PFOF. All orders go to its clearing firm, Apex, which routes them and "shares in payment" (**snippet** of its 2025-26 606 reports) | Real-time consolidated data for account holders (**snippet**) | Rate limits **UNVERIFIED** (docs page would not render) | Sandbox with 15-minute delayed data. QuantConnect says the demo account has no streaming data (**third-party**) | Token |
| **TradeStation** | "$0 to $0.003 per share, depending on volume" (**third-party**, NerdWallet, Dec 2025) | "Does accept payment for order flow ... only under certain circumstances" (**third-party**) | **UNVERIFIED** | Quotas, e.g. 320 account or order requests per 5 minutes and 500 quote-stream requests per 5 minutes | Yes, SIM API. Fills are "simulated and fill instantly" | **UNVERIFIED** |
| **E\*TRADE** (Morgan Stanley) | **UNVERIFIED** | **UNVERIFIED** | **UNVERIFIED** | OAuth 1.0a. Each order must be previewed, then placed within 3 minutes of the preview | Sandbox keys exist (**snippet**) | Token expires at midnight ET, and after 2 hours with no requests |
| **Webull** | **UNVERIFIED** | **UNVERIFIED** | Separate market-data subscription needed (**third-party**) | Place-order limit 600 per 60 s. Order and position queries limited to 2 per 2 s | Sandbox: conflicting reports (Webull docs and one guide say yes; QuantConnect says no) | App key and secret, plus a token verified in the Webull app |
| **Public.com** | **UNVERIFIED** | Not stated on the API pages | Quotes and bars endpoints. Fees not stated | 10 requests/second per account | No. API orders "are real orders using real money" | Secret key, exchanged for a token |
| **Robinhood** | n/a | n/a | n/a | **No official stock API.** The official API is crypto only | n/a | n/a |

What every row shares:
- None of these brokers gives a retail API user co-location or direct exchange access.
- Every sell also pays the SEC fee and the FINRA TAF (prior file).
- Since 1 Aug 2026, larger brokers must publish new-format Rule 605 execution-quality reports (Part 3). None of the broker pages I could open quoted their own new statistics.

---

## Part 1. The brokers, one by one

### 1.1 Alpaca (alpaca.markets)

**Order types through the API** (https://docs.alpaca.markets/docs/orders-at-alpaca)
- Market, limit, stop, stop-limit and trailing stop orders.
- Auction orders: time in force `opg` is "eligible to execute only in the market opening auction". `cls` is "eligible to execute only in the market closing auction".
- Time in force `day`, `gtc` (auto-cancelled after 90 days), `ioc` and `fok`.
- Bracket, OCO and OTO orders, which must use `day` or `gtc`. "Extended hours are not supported" for these.
- **Extended hours:** "Only limit orders with `time_in_force` set to `day` or `gtc`". Sessions are pre-market 4:00-9:30, after-hours 4:00-8:00 pm, and "Overnight: 8:00pm - 4:00am ET, Sunday to Friday".
- Stop and trailing stops "are elected on the consolidated print". Trailing stops do not trigger outside regular hours.
- The routing note says "We do not necessarily route retail orders to the exchange".

**Fractional shares** (https://docs.alpaca.markets/docs/fractional-trading)
- From $1, "for over 2,000 eligible US equities".
- Market, limit, stop and stop-limit orders with `day` only.
- The page also says fractional shares "can only be bought or sold with market orders during normal market hours". That contradicts the limit-order support stated on the same page.
- Notional (dollar-amount) orders "cannot be replaced".

**Payment for order flow and routing**
- Alpaca's PFOF disclosure (PDF, v.2020.02, opened): "Alpaca Securities LLC ('Alpaca') receives remuneration for directing orders in securities to particular market centers for execution." https://files.alpaca.markets/disclosures/library/PFOF.pdf
- Rule 606 report for Q3 2026 (XML, opened): https://files.alpaca.markets/disclosures/library/SEC+606a1+-+2026Q3.xml

  **S&P 500 stocks:**

  | Month | Market orders, share of orders | Top venues | Citadel's payment to Alpaca |
  |---|---|---|---|
  | July 2026 | 49.2% (marketable limit orders: 21.0%) | Citadel 46.7%, Jane Street 20.9%, Virtu 18.6%, G1 (GTS) 13.7% | 158.38 cents per hundred shares on market orders; 107.18 on marketable limit orders |
  | August 2026 | 51.6% | Citadel 49.9% | |
  | September 2026 | 47.7% | Citadel 54.2% | |

  - The July Citadel figures were checked against the raw XML values. The "cents per hundred shares" figures are averages over Alpaca's order mix as reported. I did not check how they were computed.
  - **Material aspects text:** marketable orders filled in the core session earn Alpaca "12% of the spread per share, capped at 5 cents per share" in July. August says "Marketable orders filled during the core session will receive 15% of the spread per share". September adds a payment for overnight-session fills.
  - "Non-S&P 500" figures were much lower: about 13-27 cents per hundred shares on market orders.
- **Rule 605 reports:** Alpaca lists monthly "Agency Flow" and "Fractional Executions" files up to October 2026, as zip files (https://alpaca.markets/disclosures/605-reports). I did not open the zip files, so **no Alpaca execution-quality numbers are given here.**

**Rate limits**
- "The API is throttled, currently 200 requests per minute, per account" (support article dated December 2022, https://alpaca.markets/support/usage-limit-api-calls). The current docs page for this limit returned 404.
- An Alpaca staff forum answer (third-party summary in search) says a paid data plan does not raise trading-API limits.

**Reliability (Alpaca's own status page, RSS feed, https://status.alpaca.markets/history.rss)**
- The feed covers only 18 Sep - 28 Nov 2026.
- Incidents that touch trading or data during market hours:
  - 30 Sep: "order processing delays", some orders stayed pending for about 50 minutes, 1:13-2:02 pm ET.
  - 7 Oct: API timeouts, 12:18-12:28 pm.
  - 15 Oct: a third-party outage affected IEX and SIP data, and fractional/notional trading was paused for about 1 h 15 min, 1:32-2:46 pm.
  - 19 Nov: stale market data until about 9:30 am.
  - 25 Nov: incomplete options data.
- Paper-specific incident: 23 Sep, paper-trading endpoints failed for 24 minutes after a release (3:33-3:57 am).
- Scheduled maintenance windows are announced, mostly outside market hours.
- Older incidents were not in the feed.

**Intraday margin (replacement for the pattern-day-trader rule):** live at Alpaca since 4 Jun 2026 (prior file, Items 15-16). Whether paper accounts follow the new rule is still **UNVERIFIED**. A search turned up only an older Alpaca page saying PDT protection "triggers in your paper trading account".

### 1.2 Interactive Brokers (IBKR)

All interactivebrokers.com pages returned HTTP 403. The sources used are the IBKR Rule 606 report hosted by FINRA (PDF, opened in full) and IBKR's GitHub-hosted TWS API docs (opened).

**Routing and PFOF.** IBKR 606 report, Q4 2025, generated 28 Jan 2026 (https://cdn.finra.org/606/2025/36418_606_NMS_2025_Q4_V1.pdf).

*October 2025, S&P 500 stocks:*
- Market orders were only 0.20% of non-directed orders. Marketable limit orders were 24.67% and non-marketable limit orders 72.65%.
- Top venues by share of orders: Nasdaq 34.5%, Cboe EDGX 18.4%, NYSE 13.6%, IBKR ATS 10.1%, Blue Ocean ATS 4.9%, IB Corp single-dealer platform 3.6%, NYSE Arca 3.1%, Citadel "LITE" 1.1%.
- Exchange rows show IBKR *paying* about 20-26 cents per hundred shares on marketable limit orders, which are exchange take fees. It *receives* about 17-27 cents on non-marketable limit orders, which are rebates.
- "To the extent that IBKR receives volume discounts, such discounts are not passed on to clients. Likewise ... enhanced rebate payments ... it does not pass these enhanced rebate amounts directly to clients."

*IBKR Lite:*
- "IBKR-LITE orders are normally routed to select over-the-counter market makers for handling."
- "Each market maker pays IBKR a rebate of 12% of the spread between the National Best Bid and Offer" on marketable orders, and $0.27 per 100 shares on non-marketable orders.
- "A potential effect of these payments is reduced price improvement on executions received by IBKR-LITE clients."
- There is no payment on open and close auction orders or outside regular hours.
- Lite commission is zero, "except for certain order types, orders that execute at the open or close, and orders that execute outside of regular trading hours" above a share of monthly volume.

*Pro venues:*
- For Jane Street "PRO", Virtu "PRO", HRT, XTX and LeveL ATS: "IBKR has no payment for order flow, profit sharing, or fee or payment arrangement with this venue."
- IB Corp's single-dealer platform gets orders "only when it offers the best price, as determined by IBLLC's Smart Order Router", with "no compensation or profit sharing arrangements".

*Rule 605 statistics:* the 606 report points to separate 605 reports for the IBKR ATS and IB Corp pages on IBKR's site. Those pages were blocked, so **no IBKR 605 numbers are given here.**

**Commissions** (**snippet** only; IBKR pages 403)
- Fixed: USD 0.005/share, minimum USD 1.00, maximum 1% of trade value.
- Tiered: USD 0.0035/share up to 300,000 shares a month, falling with volume, plus exchange, clearing and regulatory fees passed through.
- Conflict: one IBKR table in the same search gave a USD 0.80 minimum and a 0.4% maximum.

**Market data** (**snippet**)
- Free real-time streaming for US stocks and ETFs from Cboe One and IEX, described as "non-consolidated". It does not show the NBBO, the best bid and offer across all exchanges.
- "US Securities Snapshot and Futures Value Bundle" USD 10.00/month, waived at USD 30 of monthly commissions.
- US equity snapshots cost USD 0.01 each beyond a USD 1.00 monthly waiver.

**The API products** (https://interactivebrokers.github.io/tws-api/introduction.html, https://interactivebrokers.github.io/tws-api/initial_setup.html)
- **TWS API:** "requires network connectivity to a running instance of one of these programs" (TWS or IB Gateway). It is "designed to accept up to fifty messages per second coming from the client side", shared across all clients on one TWS.
- **Restarts:** "Both TWS and IBGW were designed to be restarted daily." Since version 974 there is an option to restart "without user intervention". Credentials must be re-entered after the Saturday-night server reset.
- **IB Gateway** "consumes about 40% fewer resources" than TWS.
- **Paper:** an approved, funded live account can open a paper account in Account Management. The paper environment "has its own limitations", but the docs page listing them returned 404 (**UNVERIFIED**).
- **Web API** (REST, the Client Portal Gateway): per a search summary of IBKR's FAQ (**snippet**), a brokerage session "will timeout if no requests are received within a period of 5 minutes". Its rate-limit page was blocked (**UNVERIFIED**).

### 1.3 Charles Schwab Trader API

The owner already has a thinkorswim account, which is now Schwab. schwab.com and developer.schwab.com refused automated requests.

- **Order types and sessions** (schwab-py library docs, **third-party**, https://schwab-py.readthedocs.io/en/latest/order-builder.html)
  - Order types: MARKET, LIMIT, STOP, STOP_LIMIT, TRAILING_STOP, TRAILING_STOP_LIMIT, MARKET_ON_CLOSE and LIMIT_ON_CLOSE. No market-on-open type is listed.
  - Sessions: NORMAL; AM (8:00-9:30 am); PM (4:00-8:00 pm); SEAMLESS, "all trading sessions except the overnight session".
  - The library has OCO and "first triggers second" templates.
- **PFOF** (**snippet** of Schwab's Q1 2026 quarterly report and its FINRA-hosted Q2 2026 606 report; both PDFs were unreadable)
  - Marketable orders: "$0.001 per share or less". Non-marketable: "$0.0033 per share or less". Extended hours: "$0.0006 per share or less".
  - All market makers pay the same rate.
  - Schwab does not negotiate "a tradeoff between payment and price improvement".
  - A third-party site (ChartRow) puts Schwab's Q2 2026 equity PFOF at $166.6M (**third-party**).
- **Rate limits** (**third-party**, quoted in a search result from a transition-era forum post): "Non-order related throttles are set to 120 requests per minute on an application level". Order throttles are "0-120 per minute", set at app registration. These may have changed.
- **Paper:** no Trader API sandbox (**third-party**: a GitHub port of TD Ameritrade tools and a package README). thinkorswim paperMoney is a separate, manual feature.
- **Fractional shares through the API:** **UNVERIFIED**.
- **Access and tokens:** a developer app must reach "Ready For Use", which takes a few days. Tokens last 7 days (prior file, from schwab-py).

### 1.4 Tradier

- **Pricing** (https://tradier.com/individuals/pricing, opened)
  - Lite: $0.35 per stock trade, $0/month.
  - Pro: $0 per trade, $10/month.
  - Pro Plus: $0 per trade, $35/month.
  - "$0 account minimum".
- **Routing** (**snippet** of 606 reports for 2025 Q3 to 2026 Q2; PDFs unreadable)
  - Tradier "receives payment for order flow for equity and option transactions".
  - It "routes all orders to our clearing firm, Apex Clearing Corporation", and Apex "shares in payment received with Tradier Brokerage".
- **Data** (**snippet** of Tradier docs): "Real-time data is available to all Tradier Brokerage account holders for US-based stocks and options." The sandbox has "Delayed 15 minutes" data.
- **QuantConnect's Tradier page** (**third-party**, opened)
  - Supports cash and margin accounts, with market, limit, stop and stop-limit orders.
  - In the paper (demo) environment, "Streaming Tradier market data is unavailable due to exchange restrictions related to delayed data", and "Account activity is unavailable".
- **Rate limits, order-type list, fractional shares:** **UNVERIFIED** (docs pages rendered as 404).

### 1.5 TradeStation

- **API rate limits** (https://api.tradestation.com/docs/fundamentals/rate-limiting/rate-limiting-overview, opened)
  - Accounts, Order Details, Balances and Positions: 320 requests per 5 minutes each.
  - Quote snapshot and stream: 500 per 5 minutes.
  - Order stream: 40 concurrent connections.
  - Exceeding a limit returns HTTP 429.
- **SIM** (https://api.tradestation.com/docs/fundamentals/sim-vs-live, opened)
  - "Identical to the Live API in all ways except it uses fake trading accounts seeded with fake money."
  - Base URL `sim-api.tradestation.com/v3`.
  - Orders are not sent to market, and fills are simulated and instant.
- **Commission and PFOF** (**third-party**, NerdWallet, updated 15 Dec 2025): "$0 to $0.003 per share, depending on volume". TradeStation "does accept payment for order flow (PFOF), but only under certain circumstances". "No account minimum."
- **Snippet** of TradeStation's own pricing-disclosure page: it "no longer offers TS GO or TS SELECT pricing to new customers".
- TradeStation's developer pricing page says API pricing is "customized", which appears aimed at businesses. Whether an individual pays anything for API access is **UNVERIFIED**.

### 1.6 E\*TRADE

- **Order API** (https://apisb.etrade.com/docs/api/order/api-order-v1.html, opened)
  - Price types: MARKET, LIMIT, STOP, STOP_LIMIT, trailing stops, MARKET_ON_OPEN, MARKET_ON_CLOSE, LIMIT_ON_OPEN, LIMIT_ON_CLOSE.
  - Order terms: GOOD_FOR_DAY, GOOD_UNTIL_CANCEL, IMMEDIATE_OR_CANCEL, FILL_OR_KILL.
  - Market sessions: REGULAR or EXTENDED.
  - "The Place Order API is used to submit an order after it has been successfully previewed". The preview ID "must be used with place order within 3 minutes".
- **Tokens** (https://apisb.etrade.com/docs/api/authorization/get_access_token.html, opened)
  - The token "expires at the end of the current calendar day, US Eastern time".
  - "If the application does not make any requests for two hours, the access token is inactivated", and must then be renewed.
- **Not confirmed** (developer.etrade.com returned 403): commission, PFOF, data, rate limits, and whether the sandbox simulates fills. Search snippets say the API is free and that live keys require an "API Developer Agreement and User Intent Survey" (**snippet**).

### 1.7 Webull

- **What the OpenAPI covers** (https://developer.webull.com/apis/docs/, opened): "programmatic access to trading, market data, and account management for the US market". It is aimed at "individual traders, quant developers, and institutions", and supports fractional shares.
- **Rate limits** (https://developer.webull.com/apis/docs/rate-limits, opened)
  - Place order: 600 per 60 s. Preview: 150 per 10 s.
  - Order queries and balance/position queries: 2 per 2 s.
  - Sandbox: generally 30 per 60 s.
  - Repeated violations "may lead to temporary IP blocking".
- **Sandbox and approval:** conflicting. A third-party guide says sandbox keys are issued automatically and production approval takes 1-2 business days. QuantConnect says the Webull API does not support paper trading.
- **Market data:** a separate OpenAPI data subscription is needed (**third-party**).
- **Commission, PFOF, data price:** **UNVERIFIED**.

### 1.8 Public.com

- **API FAQ** (https://public.com/api/docs/faq, opened)
  - Rate limit: "10 requests per second per account, across all endpoints".
  - Order types: "MARKET, LIMIT, STOP, STOP_LIMIT, MARKET_ON_CLOSE, and LIMIT_ON_CLOSE, with DAY or GTD time in force". Trailing stops are available as bracket legs.
  - Fractional orders: $5 minimum during regular hours.
  - Sessions: `EXTENDED` covers 4 am-8 pm. `TWENTY_FOUR_HOURS` covers 24 hours, 5 days a week.
  - There is no paper mode: API orders are real orders with real money.
  - The FAQ does not discuss PFOF.
- A search snippet says the individual API is "for your own personal, non-commercial use".

### 1.9 Popular apps with no official stock-trading API

- **Robinhood:** its API page (https://robinhood.com/us/en/support/articles/crypto-api/, opened) covers crypto only: "view crypto market data, access your account information, and place crypto orders". Stock tools on GitHub call Robinhood's internal endpoints and are unofficial (**third-party**).
- **Fidelity, Firstrade, SoFi, Cash App:** I found no official individual trading API, but I did not check their own pages, so this is **UNVERIFIED**.

### 1.10 How the 2026 intraday-margin standard affects each broker

- FINRA's replacement for the pattern-day-trader rule took effect on 4 Jun 2026, and firms may phase it in until 20 Oct 2027 (prior file, Item 15). It applies to **margin** accounts.
- **Cash accounts** stay under settlement rules: T+1, good-faith and freeriding violations (prior file, Item 17).
- **Alpaca:** has documented its implementation (prior file, Item 16).
- **IBKR, Schwab, Tradier, TradeStation, E\*TRADE, Webull, Public:** I could not open a page from any of them describing their implementation date, so this is **UNVERIFIED**. Because the phase-in runs to October 2027, brokers may legitimately differ until then.

---

## Part 2. Delay: what decides how fast a home order reaches the market

**The path.** Your program sends a web request to the broker's servers. The broker checks and routes the order, usually to a wholesaler or an exchange in northern New Jersey. Then the confirmation comes back. Each step adds time.

**Where the matching engines are**
- **Cboe:** "housed in the NY5 Equinix data center in Secaucus, New Jersey", with access points in Equinix NY4 and NY6 and backups in Chicago (https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-u.s.-equitiesoptions-connectivity-manual/overview).
- **NYSE:** in Mahwah, NJ.
- **Nasdaq:** in Carteret, NJ.
- The NYSE and Nasdaq locations come from Data Center Knowledge (13 Oct 2013, **third-party**, https://www.datacenterknowledge.com/archives/2013/10/14/the-nj-trading-hub-powering-the-financial-markets). It also says NY4 is "about 11 miles due west of Wall Street".
- Search snippets of NYSE (U.S. Liquidity Center, Mahwah) and Nasdaq (Carteret, "NY11") documents agree with this (**snippet**).

**Where the brokers' servers are**
- **Alpaca:** an Alpaca staff member wrote in May 2021 that "The Alpaca data servers are located in New York" and "The account servers are hosted by Google at their us-east4 data center North Virginia" (forum, https://forum.alpaca.markets/t/what-are-your-response-times/5550). That is five years old, so it may have changed.
- **Other brokers:** **UNVERIFIED**.

**Documented or reported response times**

| Item | Number | Source type |
|---|---|---|
| Alpaca internal order processing (OMS v2) | "~150ms" before, "consistently under 1.5ms" after. 85% of orders under 1.5 ms, 95% under 5 ms | Alpaca blog, 22 Nov 2021 (provider). It measures only inside Alpaca's order system, not network time or time to fill |
| Alpaca order submission, round trip as seen by users | "between 120-250ms" | Alpaca staff forum post, Apr 2021 (provider staff, informal) |
| Alpaca trade data, from trade to websocket receipt | about 150-300 ms. Internal latency "about a 20ms" | same post |
| A user's Alpaca API response | "about 200-350ms", with total execution about 600 ms-1 s | user report, Apr 2021 |
| Alpaca paper fills | thread title: limit orders "filled 50-260 seconds after submission" | user report; only the search-result title was seen (**UNVERIFIED**) |
| IBKR, Schwab, Tradier, TradeStation, E\*TRADE, Webull, Public | no published order-latency figure found | **UNVERIFIED** |
| New Rule 605 reports | "time-to-execution buckets with timestamp conventions of a millisecond or finer" | SEC fact sheet. These will become the first standard public speed numbers for larger brokers (Part 3) |

**Home connection versus a cloud server near New Jersey**
- **Distance (my arithmetic, not from a source).** Light in optical fibre travels at about two-thirds of its speed in a vacuum, roughly 200 km per millisecond. That is a textbook figure I did not re-check on a page here.
  - A straight line across the US is about 4,000 km, so the one-way floor is about 20 ms and the round-trip floor about 40 ms. Real routes are longer.
  - A server in northern Virginia or New York is a few hundred km from New Jersey, so its floor is a few milliseconds.
- **Home broadband latency:** the FCC's Measuring Broadband America report measures this, including "latency under load" since its thirteenth report (released 9 Aug 2024; data from Sept-Oct 2022). I could not open the report or its chart data, so I give **no figures**.
- **Cloud server prices** (opened pricing pages):
  - DigitalOcean Basic Droplets: $4/month (512 MiB RAM) and $6/month (1 GiB). US regions include NYC (https://www.digitalocean.com/pricing/droplets).
  - AWS Lightsail Linux: $5/month (0.5 GB, public IPv4) and $7/month (1 GB) (https://aws.amazon.com/lightsail/pricing/).
  - Data egress, backups and taxes are not included.

**Why none of this approaches co-located firms**
- The prior file (Item 9) gives the numbers: latency-arbitrage races last 5-10 microseconds, and the top 6 firms take over 80% of race wins (Aquilina, Budish & O'Neill, QJE 2022).
- Those firms rent space inside the exchange buildings.
- A retail API order goes through the broker's checks and routing, and usually to a wholesaler, before any exchange. The reported times above are 10s to 100s of **milliseconds**, about a thousand to ten thousand times slower than the race windows.
- For a program deciding a few times an hour, the documented delays are a small fraction of a second. The literature says nothing about whether such delays matter for an hourly decision. The cost that matters is the price moving between signal and fill (prior file, Item 14), which none of these sources measures for home setups.

---

## Part 3. Accuracy of fills: what research and regulators say

**3.1 Market orders versus limit orders**
- **Harris & Hasbrouck, "Market vs. Limit Orders: The SuperDOT Evidence on Order Submission Strategy," *JFQA* 31(2), 1996, 213-231.**
  - Peer-reviewed. I read the abstract only (https://ideas.repec.org/a/cup/jfinqa/v31y1996i02p213-231_00.html).
  - Data: NYSE SuperDOT orders, 1990s.
  - Findings: "Limit orders placed at or better than the prevailing quote perform better than do market orders". "Unconditional order submission strategies that use SuperDOT to offer liquidity" did not appear profitable.
  - Limit: the data are from before decimal prices, wholesalers and sub-penny price improvement.
- **Peterson & Sirri, "Order Submission Strategy and the Curious Case of Marketable Limit Orders," *JFQA* 37(2), 2002, 221-241.**
  - Peer-reviewed. Abstract only (https://ideas.repec.org/a/cup/jfinqa/v37y2002i02p221-241_00.html).
  - Findings: "The unconditional trading costs of marketable limit orders are significantly greater than market orders". The authors attribute this to "a selection bias": traders use them when markets are harder. "After correcting for the selection bias ... the average trader chooses the order type with lower conditional trading costs."
  - A search snippet says the data were NYSE 1990, so the sample period is **UNVERIFIED**.
- **Battalio, Corwin & Jennings, "Can Brokers Have It All? On the Relation between Make-Take Fees and Limit Order Execution Quality," *Journal of Finance* 71(5), 2016, 2193-2238.**
  - Peer-reviewed. The IDEAS record (opened) has no abstract, so the findings come from search summaries (**snippet**).
  - Findings: a negative relation between exchange rebate levels and limit-order execution quality. Routing to the venues that pay the biggest rebates gave "lower fill rates and higher adverse selection costs".
  - Relevance: this matters for brokers that keep exchange rebates. IBKR's 606 report shows it earns rebates on non-marketable limit orders and does not pass enhanced rebates on.
- **Verdict on "limit orders at or inside the quote cost less than market orders": CONTESTED.** The old NYSE evidence favours them, but only after accounting for who chooses them and when. The cost of orders that never fill is the open question, and no opened modern US study settles it for small orders.
- **State variables named:** market conditions at submission; the venue's fee and rebate level; spread width; whether the order is at, inside or outside the quote.

**3.2 Wholesalers and price improvement for small marketable orders**
- **Dyhrberg, Shkilko & Werner, "The Retail Execution Quality Landscape," CEPR DP 19364, 2024.**
  - Working paper. Abstract read (https://ideas.repec.org/p/cpr/ceprdp/19364.html).
  - Findings: wholesaler executions give retail investors "meaningful cost savings", with the largest wholesalers having the lowest costs. When a new large wholesaler entered, execution costs rose.
  - From search summaries only (**snippet**): price improvement of 47% of the quoted spread in S&P 500 stocks at wholesalers, against about 5% on exchanges; savings "close to a billion dollars per month". A citation says it appeared in the *Journal of Financial Economics* 168 (2025), which is **UNVERIFIED**.
- **Schwarz et al., JF 2025** (prior file, Item 13): the same market order got very different prices at different brokers, with round trips costing 7-46 bp.
- **"Wholesaler Execution Quality," *Management Science*, DOI 10.1287/mnsc.2023.04156.** Data: May 2022. The page was blocked (403), so the authors and the "6.5 times" size-improvement claim are **UNVERIFIED**.
- **Verdict on "wholesaler routing gives retail orders better prices than exchanges": CONTESTED.** One large study finds net savings. Another finds large, unexplained differences between brokers sending to the same wholesalers.
- **State variables named:** the broker's routing and its PFOF rate; wholesaler concentration; stock size (larger gains in small stocks); order size.

**3.3 The first minutes after the open**
- **McInish & Wood, "An Analysis of Intraday Patterns in Bid/Ask Spreads for NYSE Stocks," *Journal of Finance* 47(2), 1992, 753-764.**
  - Peer-reviewed. Abstract only (https://ideas.repec.org/a/bla/jfinan/v47y1992i2p753-64.html).
  - Findings: minute-by-minute spreads follow "a crude reverse J-shaped pattern". "Spreads are higher at the beginning and end of the day relative to the interior period."
  - Limit: NYSE before decimal prices.
- I found no opened, peer-reviewed 2020s study measuring US opening-minute spreads for liquid ETFs. A search returned a Euronext pre-open study (*Management Science*) and a 2001 NYSE/Nasdaq working paper, neither opened (**UNVERIFIED**).
- **Verdict on "spreads are wider just after the open": ALIVE in old evidence, not re-tested here for 2020s ETFs.**
- **State variables:** overnight news and volatility; time since the opening auction; stock size and liquidity.

**3.4 Opening and closing auctions**
- **Bogousslavsky & Muravyev, "Who trades at the close? Implications for price discovery and liquidity," *Journal of Financial Markets* 66, 2023.**
  - Peer-reviewed. Abstract read (https://ideas.repec.org/a/eee/finmar/v66y2023ics1386418123000502.html).
  - Findings:
    - Closing auctions were about 7.5% of daily volume in 2018, up from 3.1% in 2010.
    - Auction prices usually match the pre-close bid or ask.
    - Price impact is lower than during continuous trading.
    - Deviations "reverse quickly and nearly fully".
    - Auction volume rises after S&P 500 inclusion, which the authors link to indexing and ETFs.
- **Which APIs offer auction orders** (from Part 1): Alpaca (`opg`, `cls`), E\*TRADE (MOO, MOC, LOO, LOC), Schwab (MOC, LOC; **third-party** list), Public (MOC, LOC). IBKR Lite pays no PFOF on auction orders, and Lite commissions apply to heavy auction use.
- **Verdict on "the closing auction is a low-impact place to trade": ALIVE** (one opened peer-reviewed study). The opening auction was not covered by an opened study.

**3.5 The new Rule 605 reports (regulator)**
- **SEC fact sheet** (adopted 6 Mar 2024, PDF opened, https://www.sec.gov/files/34-99679-fact-sheet.pdf):
  - Who reports: broker-dealers with "100,000 or more customer accounts" must now publish.
  - New size buckets by dollar value and by fractional share, odd lot or round lot.
  - New statistics:
    - "Average effective divided by average quoted spread (a percentage-based metric that represents how much price improvement an order received)";
    - realized spreads measured from "less than 100 microseconds to 5 minutes" after receipt;
    - size improvement;
    - time to execution in millisecond buckets.
  - Every reporting firm must also publish a summary report.
- **Compliance date:** moved "from December 14, 2025, to August 1, 2026" (Release 34-104147, 30 Sep 2025, https://sec.gov/rules-regulations/2025/09/disclosure-order-execution-information).
- A search summary of the Federal Register notice says August 2026 reports were due by the end of September 2026 (**snippet**).
- **A broker's caution** (provider, not neutral): a Robinhood policy post dated 28 Sep 2026 says raw 605 statistics can mislead, because brokers with different order mixes look better or worse without any difference in skill (https://robinhood.com/us/en/policy/blog/rule-605-and-the-limits-of-efficacy/).
- No first-batch new-format 605 statistics were read for any broker. Alpaca's are zip files I did not open, and IBKR's and Schwab's pages were blocked.

---

## Part 4. Software for running a program that trades

**4.1 Frameworks that run the same strategy code in backtest and live trading**

Licence and last-push dates come from the GitHub API, read 2026-11-29.

| Framework | Licence | Last code push | Maintained in 2026? | Live US-stock brokers (from its own docs) | Notes |
|---|---|---|---|---|---|
| **NautilusTrader** | LGPL-3.0 | 2026-11-29 | Yes | Interactive Brokers only, among stock brokers ("Stable"). It connects through TWS or IB Gateway, with paper ports 7497/4002. No Alpaca, Schwab or Tradier adapter | "The same strategy and execution-algorithm code can run across backtest and live systems". Docs warn live can differ "because of venue, timing, and reconciliation behavior" |
| **QuantConnect LEAN** | Apache-2.0 | 2026-11-27 | Yes | IBKR, TradeStation, Alpaca, Charles Schwab, Webull, Tradier, plus Tastytrade, Public and others | QuantConnect's CLI: "To use the CLI, you must be a member in an organization on a paid tier". Tier prices did not render on the pricing page (**UNVERIFIED**) |
| **Lumibot** | GPL-3.0 | 2026-11-28 | Yes | Alpaca, Charles Schwab, Interactive Brokers (REST and TWS), Tradier | "The strategy class can stay the same. The code that starts it decides whether it runs as a backtest or against a broker." Backtest data includes Yahoo, Polygon, Databento, ThetaData, Alpaca and broker history |
| **backtrader** | GPL-3.0 | 2024-08-19 | No pushes for about 15 months, but not archived | Interactive Brokers, Visual Chart, Oanda (from release 1.5.0) | Its IB support predates IBKR's current API packaging (**UNVERIFIED** whether it works today) |
| **zipline-reloaded** | Apache-2.0 | 2026-11-25 | Yes, but for backtesting only | None. The README mentions live trading only historically (Quantopian) and recommends a different library for new projects | Python 3.11-3.14 |

Sources: https://api.github.com/repos/{nautechsystems/nautilus_trader, QuantConnect/Lean, Lumiwealth/lumibot, mementum/backtrader, stefan-jansen/zipline-reloaded}; https://nautilustrader.io/docs/latest/integrations/ ; https://nautilustrader.io/docs/latest/integrations/interactive_brokers/ ; https://www.quantconnect.com/docs/v2/lean-cli/live-trading/brokerages ; https://quantconnect.com/docs/v2/lean-cli/key-concepts/getting-started ; https://lumibot.lumiwealth.com/ ; https://lumibot.lumiwealth.com/brokers.html ; https://www.backtrader.com/docu/live/live/ ; https://github.com/stefan-jansen/zipline-reloaded

**Licence meanings in brief.** These are general descriptions of the licence families, not legal advice.
- **Apache-2.0** is permissive.
- **LGPL-3.0** allows use as a library, with conditions on modifications to the library itself.
- **GPL-3.0** requires derived works that are *distributed* to be released under the GPL. Private, undistributed use is generally not affected.

**4.2 Writing directly against a broker's API**
- Every broker above offers either REST plus streaming (Alpaca, Tradier, TradeStation, Webull, Public, Schwab, E\*TRADE) or a socket API through a local program (IBKR TWS/Gateway).
- Writing directly avoids a framework's assumptions but means handling the broker's quirks yourself. The documented quirks:
  - E\*TRADE: preview then place within 3 minutes; token dies at midnight ET or after 2 idle hours.
  - Schwab: 7-day re-login.
  - IBKR: daily restart and weekly login.
  - Alpaca: 200 requests/min.
- The lab already has a paper loop. This file does not compare it with these frameworks.

**4.3 What running reliably requires (documented sources only)**
- **An always-on machine.** A home computer must stay awake and online through every session it trades; sleep or a network drop ends sessions (IBKR's docs note the API needs a running TWS or Gateway). The alternative is a small cloud server at $4-7/month (Part 2 prices). The lab's own note on this Mac says it is already short of disk and memory (owner's environment notes, not an outside source).
- **Clock synchronisation.**
  - NIST's Internet Time Service says time accuracy seen by a user "will usually be determined largely by the stability and reciprocity" of the network path (https://www.nist.gov/pml/time-and-frequency-division/time-distribution/internet-time-service-its).
  - For scale: FINRA requires *broker-dealer* clocks recording NMS-stock events to be "synchronized within a 50-millisecond tolerance of the NIST clock" (FINRA Rule 4590, https://www.finra.org/rules-guidance/rulebooks/finra-rules/4590). This rule binds firms, not individuals. It shows the precision regulators consider meaningful for order timestamps.
- **Monitoring, alerts, safeguards and a kill switch.** FINRA Regulatory Notice 15-09 (26 Mar 2015, https://www.finra.org/rules-guidance/notices/15-09) is written for firms, but it is the clearest regulator list. It recommends:
  - "mechanisms by which the firm may quickly disable the algorithm";
  - "controls to manage outbound message volume via threshold parameters";
  - "deploying new algorithmic strategies in a pilot phase of limited size";
  - testing "independently of code development";
  - "controls, monitors, alerts and reconciliation processes".
- The SEC Market Access Rule (15c3-5, for brokers) requires controls that block orders exceeding "pre-set credit or capital thresholds" or that "appear to be erroneous" (https://www.sec.gov/rules-regulations/2011/06/risk-management-controls-brokers-or-dealers-market-access). The broker applies these to every customer order, on top of anything the customer's own program does.
- **Broker-side protections that exist:** Alpaca applies wash-trade protection, including in paper (prior file). Intraday-margin pre-trade rejections now replace PDT counting at Alpaca (prior file).

---

## Conflicts found

- IBKR's minimum per order: $1.00 with a 1% cap in most snippets, against $0.80 with a 0.4% cap in one IBKR table. Both are snippets.
- Alpaca's fractional-trading page lists limit orders as supported, and also says fractional shares trade "only ... with market orders during normal market hours".
- Alpaca's 606 marketable-order PFOF rate rose from 12% to 15% of the spread in August 2026. That is a change, not an error.
- Webull sandbox: yes per Webull docs and one guide; no per QuantConnect.
- Tradier streaming in the sandbox: no per its FAQ and QuantConnect; an old article says it was planned.
- McInish & Wood's own wording is "reverse J", while later papers call the same pattern "U-shaped".

## Not verified, and what would settle it

- **IBKR commissions, market data and Web API limits:** open interactivebrokers.com in a browser.
- **Schwab commission, data, rate limits and sandbox:** developer.schwab.com, after logging in.
- **Tradier rate limits:** docs.tradier.com in a browser.
- **E\*TRADE, Webull and Public commissions and PFOF:** each broker's pricing page and 606 report.
- **Any broker's new-format 605 statistics:** Alpaca's zip files and each broker's 605 page.
- **Whether paper accounts follow the 2026 intraday-margin rules:** Alpaca support.
- **Current location of Alpaca's servers:** the 2021 forum answer may be out of date.
- **FCC home-latency figures:** the 13th MBA report chart data.
- **Authors and figures of "Wholesaler Execution Quality" (Management Science):** the INFORMS page.
