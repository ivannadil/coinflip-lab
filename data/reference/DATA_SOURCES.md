# Data sources, brokers and rules: fact sheet

_Compiled 2026-11-21 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; several numbers come from abstracts or index pages rather than full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

# Fact sheet: paper-trading research system (checked 2026-11-21)

Most pages were read through WebFetch, which summarizes with a small model, so figures are second-hand to that extent. The few I re-checked directly are marked "(curl)" or "(local man)". Anything marked UNVERIFIED I could not confirm. Where no page date is given, I say so.

## Ten facts most likely to change a design decision

1. **The $25,000 pattern-day-trader (PDT) minimum is gone, subject to phase-in.**
   - The SEC approved FINRA's Rule 4210 amendment on 2026-04-14 and it took effect 2026-06-04.
   - Members may phase in until 2027-10-20.
   - The new intraday-margin standard replaces day-trading margin "in their entirety", including the day-trade count test and the $25k minimum.
   - Source (dated 2026-04-20): https://www.finra.org/rules-guidance/notices/26-10
   - Federal Register notice of filing, 2026-04-17: https://www.federalregister.gov/documents/2026/04/17/2026-07485/self-regulatory-organizations-financial-industry-regulatory-authority-inc-notice-of-filing-of
   - Margin accounts still need $2,000 minimum equity, and cash-account rules still apply (see D).
2. **Alpaca paper fills are optimistic by design.**
   - Orders fill only when marketable, matched against the NBBO (national best bid and offer) without checking quantity.
   - About 10% of eligible orders get a random partial fill.
   - The page lists no modelling of market impact, latency slippage, queue position, price improvement, regulatory fees or dividends.
   - Source (updated 2026-07-07): https://docs.alpaca.markets/docs/paper-trading
   - Dividends are not simulated, so total-return accounting must be done in your own code.
3. **The default Alpaca paper balance is $100k.**
   - The page contradicts itself on whether you can set a custom amount (like $10k) or reset.
   - One section says a reset can use any amount. Another says the dashboard now creates and deletes accounts instead.
   - Multiple paper accounts are supported: "Open New Paper Account", each with its own keys.
   - Same page as item 2. Treat a custom $10k as UNVERIFIED and track virtual capital in your own ledger.
4. **Auction orders (opg/cls) work on Alpaca paper, with early cutoffs.** Times are ET.
   - Opening-auction (opg) orders are rejected from 9:28am to 7:00pm and queue if sent after 7:00pm.
   - Closing-auction (cls) orders are rejected from 3:50pm to 7:00pm and queue if sent after 7:00pm.
   - Fractional or notional orders support only `day` time-in-force, so opg and cls cannot be fractional.
   - Source (updated 2026-10-13): https://docs.alpaca.markets/docs/orders-at-alpaca
5. **The free Alpaca data plan is IEX-only for real-time.**
   - Historical data goes back to 2016, with 200 calls per minute and 30 websocket symbols.
   - Recent SIP (consolidated) data is blocked on the free plan.
   - The latest-data endpoints reject `feed=sip`; the default feed is `iex`. Historical SIP queries need an `end` at least 15 minutes old.
   - Paid Algo Trader Plus is $99 per month: all exchanges, 10,000 calls per minute, unlimited websocket symbols.
   - Sources: https://docs.alpaca.markets/docs/about-market-data-api (updated 2026-10-06) and https://docs.alpaca.markets/docs/market-data-faq (updated 2026-09-21).
   - IEX volume and prices are not consolidated, so open and close auction prints on paper will differ from the real consolidated tape.
   - **2026-12-25, checked by asking:** the corporate-actions list goes by the day an action is processed, which for a
     dividend is the day it is paid, not the ex-date. SPY's of 2026-12-18 is paid on 2027-01-29, and a request for
     December does not show it. Ask for a window that reaches 120 days further and pick the ex-dates yourself. Asked
     that way, its dividends for the 21 funds agree with Yahoo's on 677 of 680 days from September 2016 to 2021 and on
     all 25 of 2026-11-23 to 12-24. The three: SPY's of 2018-06-15 is not at Alpaca; QQQ's of 2020-09-21 ($0.388) and
     XLF's of 2016-09-19 ($0.139) are not at Yahoo.
6. **Yahoo and yfinance are research-only and unreliable.**
   - yfinance states the Yahoo API is "for personal use only" and is not affiliated with Yahoo: https://ranaroussi.github.io/yfinance/
   - Community reports (none dated 2026) say 1-minute data covers about 7 days, other intraday intervals about 60 days, and 60m/1h about 730 days.
   - Rate-limit errors (`YFRateLimitError`) are widely reported: https://github.com/ranaroussi/yfinance/issues/2431
7. **Stooq is no longer a plain CSV.**
   - A curl to `https://stooq.com/q/d/l/?s=spy.us&i=d` returned a JavaScript proof-of-work page ("requires JavaScript to verify your browser"), not CSV (curl, 2026-11-21).
   - An unattended script will not work. Do not plan on it.
8. **FRED CSV needs no API key.** Verified by curl on 2026-11-21.
   - `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3` (3-month T-bill secondary market rate, daily) returned data through 2026-11-19.
   - `...id=VIXCLS` (VIX close) also worked.
   - Series page: https://fred.stlouisfed.org/series/DTB3
9. **Cboe's VIX CSV is free and needs no key.**
   - `https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv` returns OHLC from 1990-01-02 to 2026-11-20 (curl).
   - The Cboe page says it is "updated daily": https://www.cboe.com/tradable_products/vix/vix_historical_data/
   - **Checked 2026-11-27: the file has rows dated on days the exchange was closed and a few extreme
     intraday prints.** The lab's copy matched a fresh download exactly, so both come from Cboe, not from the
     lab's processing. 35 of 9,325 rows fall on closed days, mostly U.S. holidays (2025-11-27 and 2026-11-26,
     Thanksgiving, among them). 14 bars have a low more than 25% under the lower of open and close, or a high
     more than 50% over the higher. Some are real spikes (2024-08-05, high 65.73); some look like bad prints
     (2026-11-23: low 15.39 against an open of 31.38 and a close of 26.62). Research uses only the VIX close,
     reindexed to exchange sessions in `qlab/data/panel.py`, so closed-day rows never reach a panel.
     `qlab data check` lists both kinds (`validate.check_index`), and `tests/test_vix_quality.py` holds them.
     No live bot reads VIX.
   - **2026-12-25: no longer downloaded,** on the owner's yes. The licence is unclear (Cboe's index documents bar AI use
     of its index data without consent) and no bot uses it. The stored file stays as it was, to 2026-12-24, for old
     research; a new card that needs VIX needs a source first.
10. **launchd runs a missed calendar job once on wake.**
    - The local man page says: "Unlike cron which skips job invocations when the computer is asleep, launchd will start the job the next time the computer wakes up. If multiple intervals transpire... coalesced into one event" (local man launchd.plist, Darwin 25.6).
    - Jobs do not fire while the Mac sleeps. Scheduling a wake is a separate step (see F).
    - A LaunchAgent cannot read `~/Desktop` or `~/Documents` unless the process has Full Disk Access (see F).

## A. Alpaca paper

- **A1 Sign-up:** The docs say anyone globally can create a Paper Only Account with an email. The page mentions no funding, ID, age or country limits. That is not the same as confirming none exist. Source: https://docs.alpaca.markets/docs/paper-trading
- **A2 Base URL and keys:**
  - Paper is `https://paper-api.alpaca.markets` and live is `api.alpaca.markets`. Both use `data.alpaca.markets` for market data.
  - Credentials are separate per environment; live keys do not work on paper. Source: https://docs.alpaca.markets/docs/authentication (no date, "Updated 5 days ago").
  - The docs do not state the prefixes. Alpaca's learning article calls "PK" (paper) and "AK" (live) "visual hints": https://alpaca.markets/learn/api-key-security-best-practices-for-alpaca-builders
- **A3 Orders** (https://docs.alpaca.markets/docs/orders-at-alpaca, updated 2026-10-13):
  - Types: market, limit, stop, stop-limit, bracket, OCO (one-cancels-other), OTO (one-triggers-other), trailing stop.
  - Time in force: day, gtc (expires after 90 days), opg, cls, ioc, fok.
  - Limit-on-open is a limit order with opg. Limit-on-close is a limit order with cls.
  - Extended hours need `extended_hours: true`, a limit order, and day or gtc. Bracket orders are not allowed in extended hours.
  - Sessions in ET: overnight 8pm–4am, pre-market 4–9:30am, after-hours 4–8pm.
  - Trailing stops do not trigger outside regular hours.
  - Notional orders cannot be changed with PATCH.
- **A4 Fill model:** See fact 2. Alpaca's wash-trade protection also applies to paper. PDT handling on paper is UNVERIFIED: https://docs.alpaca.markets/docs/user-protection
- **A5 Balance, reset, multiple accounts:** See fact 3.
- **A6 Free data:** See fact 5. Resolution is UNVERIFIED (not stated on the pages read).
- **A7 SDK and MCP:**
  - The Python SDK is `alpaca-py`, described on PyPI as "The Official Python SDK for Alpaca APIs", version 0.45.0, released 2026-11-05. The page notes the upload has no Trusted Publishing or provenance attestations: https://pypi.org/project/alpaca-py/
  - The official MCP server is `alpaca-mcp-server` (v2, FastMCP). Docs (updated 2026-11-13) say paper mode is the default (`ALPACA_PAPER_TRADE=true`) and install is via `uvx`: https://docs.alpaca.markets/docs/alpaca-mcp-server and https://github.com/alpacahq/alpaca-mcp-server
  - Alpaca does not host it. Do not expose it publicly with your keys.

## B. Other paper APIs

- **Interactive Brokers (IBKR) paper:**
  - A paper account is available to IBKR clients, and a free-trial account is an option for non-clients.
  - Live data needs a funded account. Otherwise delayed data (about 15 minutes) is available via `reqMarketDataType(3)`.
  - Default ports: TWS paper 7497 and Gateway paper 4002.
  - It needs a running TWS or Gateway on your Mac.
  - Sources: https://www.interactivebrokers.com/support/faq/content/market-data-considerations-paper-trading-1136176599 and https://www.interactivebrokers.com/docs/tws-api/doc/md/delayed-data (ports as reported in search results). IBKR's paper-trading lesson page returned 403.
- **Tradier sandbox:**
  - Docs say every Tradier Brokerage account includes the sandbox with free API access. Whether a non-customer can use it is UNVERIFIED.
  - Data is delayed 15 minutes and there is no streaming for paper.
  - Tokens are environment-specific (sandbox token on the production host returns 401).
  - Source: https://docs.tradier.com/docs/faq (found in search; the direct fetch returned 404).
- **tastytrade sandbox:**
  - REST base is `api.cert.tastyworks.com`. The environment resets every 24 hours.
  - REST `/market-data` returned 502; streaming gave a delayed demo feed in one test.
  - Equity fills route to `MARKET_SIMULATOR_A`. Sandbox and production use separate OAuth apps.
  - Source: https://developer.tastytrade.com/docs/sandbox (no publication date; latest test noted 2026-10-28).
- **Schwab / thinkorswim:**
  - paperMoney exists as a thinkorswim feature: https://www.schwab.com/trading/thinkorswim/paper-trading
  - I found no evidence that the Trader API supports paperMoney. Third-party sources say the API covers live accounts only. UNVERIFIED on developer.schwab.com (not opened).
- **Public.com API:** Public's learning page says a paper environment exists for code testing: https://public.com/learn/what-is-trading-api. The API page itself mentions no paper mode or sandbox: https://public.com/get/api. UNVERIFIED.
- **Webull OpenAPI:**
  - It needs an existing Webull brokerage account, and live approval takes 1–2 business days.
  - A paperTrade sandbox is approved automatically within minutes. Market data there may be delayed or synthetic.
  - Whether the API is free and funding requirements are not stated.
  - Source: https://developer.webull.com/apis/docs/authentication/IndividualApplicationAPI/
- **Robinhood:** The official API is crypto only, with no stock API and no paper mode found: https://robinhood.com/us/en/support/articles/crypto-api. The stock side is unofficial and reverse-engineered, so not suitable.

## C. Free historical data

Depth and limits as found. "Not stated" means the page I read did not say.

- **yfinance / Yahoo:** Free but unofficial, with no SLA. See fact 6. Delisted tickers are generally not available (UNVERIFIED).
- **Stooq:** See fact 7.
- **Tiingo:**
  - Free tier reported as 50 requests per hour and 1,000 per day, with 1 GB per month. The 500 unique symbols per month figure comes from a competitor's page.
  - Plans are "internal use only". I could not open Tiingo's own pricing page, so this is partly second-hand.
  - Docs: https://api.tiingo.com/documentation
- **Alpha Vantage:** Free key reported as 25 requests per day and 5 per minute, with compact output (about 100 points) on free keys. Source: search results citing https://www.alphavantage.co/premium. I did not open the page itself.
- **Polygon.io (now Massive):**
  - The rebrand took effect 2025-10-30 per one source (another says early 2026). Keys and endpoints are unchanged.
  - Free tier reported as end-of-day data, 2 years of history, 5 calls per minute.
  - Pricing is from third-party pages only. Check https://massive.com/pricing.
- **Twelve Data:**
  - Free Basic plan: 8 credits per minute, 800 per day, "internal non-display usage".
  - Historical depth not stated. Source: https://twelvedata.com/pricing.md
- **Financial Modeling Prep:** Page returned 403. UNVERIFIED.
- **EODHD:**
  - Free plan: 20 calls per day, 1 year of end-of-day history, no intraday.
  - Paid end-of-day plan is $19.99 per month with 30+ years of history.
  - Delisted coverage not stated. Source: https://eodhd.com/pricing
- **Databento:**
  - $125 free credit for new users, billed per byte. US equities listed as 20,000+ stocks and ETFs since initial listing.
  - Whether the credit covers equities is UNVERIFIED.
  - Sources: https://databento.com/docs/faqs/usage-pricing-and-data-credits and https://databento.com/equities
- **FRED:** See fact 8. Series IDs are `DTB3` (3-month T-bill, discount basis) and `VIXCLS` (VIX close). Series start date is not stated on the page.
- **Cboe VIX:** See fact 9.
- **FOMC meetings:**
  - The calendar page lists 2021–2026, plus 2027 (tentative dates). Unscheduled meetings appear as labelled entries, for example the 2025-08-22 "notation vote". Conference calls are not mentioned.
  - The 2026 schedule is January 27–28, March 17–18, April 28–29, June 16–17, July 28–29, September 15–16, October 27–28 and December 8–9.
  - Source: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
  - Pre-2021 meetings are in the historical materials index back to 1936: https://www.federalreserve.gov/monetarypolicy/fomc_historical.htm. I could not confirm that unscheduled meetings are listed there, so that is UNVERIFIED.
- **Kenneth French library:**
  - Daily factors are a free CSV zip. No terms beyond a copyright line.
  - Daily start date and last-update date are not stated on the page.
  - Source: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- **Nasdaq Data Link:** Most datasets are premium and some are license-restricted. One result says the docs site retires 2026-08-31. UNVERIFIED on current free-dataset list: https://help.data.nasdaq.com/article/568-how-much-does-nasdaq-data-link-data-cost-how-do-i-find-pricing

**Delisted securities** are not confirmed as included for any free source above.

**Best free source, by need:**
- **(i) 20+ years of daily adjusted ETF data:** yfinance has deep ETF history but is unofficial and rate-limited, so cache aggressively. Stooq no longer downloads unattended. Alpaca free is 2016 onward only. By elimination, yfinance with caching is the practical free choice. This is a judgement from the facts above, not a documented claim.
- **(ii) Multi-year 1-minute bars:** I found no free source with confirmed multi-year 1-minute depth. Alpaca free history goes back to 2016 on IEX only, with the resolution limit unverified, at 200 calls per minute. Databento's credit is the other candidate (UNVERIFIED for equities). yfinance 1-minute data covers about a week.

## D. PDT, cash accounts, T+1

- See fact 1. The intraday-margin deficit must be met "as promptly as possible". Repeated failure to meet it can trigger a 90-day freeze on new short positions or debit balances.
- The small-amount exception is the lesser of 5% of equity or $1,000, from Regulatory Notice 26-10.
- Schwab said it stopped counting day trades from June 8 (search snippet only; UNVERIFIED on schwab.com).
- Cash accounts:
  - Securities must be fully paid before sale. Selling before paying is "free-riding", a Regulation T violation.
  - A good-faith violation is buying with unsettled sale proceeds and then selling before those proceeds settle.
  - Most equity trades settle T+1 (next business day).
  - Source: https://www.finra.org/investors/investing/investment-products/stocks/day-trading (dated June 4, 2026).
- I did not open an SEC T+1 release, so cite the SEC separately if needed.

## E. Discord webhooks

- Message `content` is up to 2,000 characters. Up to 10 embeds per message. Source: https://docs.discord.com/developers/resources/webhook (no date shown).
- Embed limits (https://docs.discord.com/developers/resources/message):
  - Title 256, description 4,096, 25 fields per embed.
  - Field name 256, field value 1,024.
  - Footer text 2,048, author name 256.
  - Combined text across all embeds is 6,000 characters.
- `wait=true` returns the created message. The default is 204 with no body.
- Rate limits:
  - Webhooks are limited per webhook ID, and Discord gives no fixed number, so read the headers.
  - The headers are `X-RateLimit-Remaining` and `X-RateLimit-Reset-After`. On a 429, honour `Retry-After`.
  - Repeated 401, 403 or 429 responses count toward an IP restriction at 10,000 in 10 minutes.
  - Source: https://docs.discord.com/developers/topics/rate-limits
- Steps to create a webhook: UNVERIFIED. The help article returned 403: https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks

## F. macOS launchd

- **Sleep at fire time:** See fact 10. Local man page; launchd.info says the same: https://www.launchd.info/
- **Lid closed:** UNVERIFIED. I did not open an Apple doc. A sleeping Mac runs nothing until it wakes.
- **`pmset`:**
  - Syntax is `pmset repeat type weekdays time`, where type is one of sleep, wake, poweron, shutdown or wakeorpoweron.
  - Weekdays are a subset of MTWRFSU and time is HH:mm:ss. Example: `sudo pmset repeat wakeorpoweron MTWRF 09:25:00`.
  - Only one pair of repeating events is allowed.
  - The man page says `pmset` must be run as root to modify settings, so it needs sudo.
  - Source: local man pmset (Darwin 25.6).
- **TCC (privacy permissions):**
  - Agents are blocked from Desktop, Documents, Downloads, iCloud Drive and removable volumes. A launchd job normally cannot trigger the prompt.
  - The fix reported on Apple developer forums is granting Full Disk Access (System Settings > Privacy & Security) to the exact interpreter in the plist, or keeping data outside those folders. I did not read Apple's own documentation on this.
  - Threads: https://developer.apple.com/forums/thread/118508 and https://developer.apple.com/forums/thread/661178
  - Your own Mac note says Desktop and Documents are iCloud-synced, so keep the data under `~/` outside those folders.
- **Time zone:** The man page text I read does not say. launchd using local time is UNVERIFIED. Note that DST changes can shift 09:25 ET jobs if the Mac's time zone is not ET.
- **Agent locations:** `~/Library/LaunchAgents` (per user), plus `/Library/LaunchAgents` and `/System/Library/LaunchAgents`. Source: https://www.launchd.info/

## G. Auction cutoffs (ET)

- **NYSE:**
  - MOC/LOC entry cutoff is 3:50pm. After that only offsetting regulatory-imbalance orders are accepted, and cancels are rejected.
  - There is no fixed MOO/LOO cutoff. Entry and cancel are allowed until the DMM (designated market maker) opens the security.
  - Source: https://www.nyse.com/trade/auctions (no page date, © 2026).
- **NYSE Arca:**
  - MOO/LOO cancels are rejected from 9:29am. New MOO/LOO orders are rejected from 9:29:55am.
  - The closing freeze begins at 3:59pm (only offsetting MOC/LOC accepted, cancels rejected). That is later than NYSE's 3:50pm.
  - Same source as NYSE.
  - Alpaca's own cutoffs (9:28am, 3:50pm) are stricter than both venues. Design to Alpaca's, not the exchange's.
- **Nasdaq:**
  - Trading and order entry begin at 4:00am. Opening-cross imbalance data starts at 9:25am and closing-cross imbalance data at 3:50pm. Source: https://www.nasdaqtrader.com/trader.aspx?id=openclose
  - MOC/LOC and MOO/LOO order-entry cutoffs: UNVERIFIED. Search snippets cite 3:55pm for the closing cross cutoff (from a 2018 rule change) and 3:58pm for LOC. The current FAQ PDF would not extract text: https://www.nasdaqtrader.com/content/productsservices/trading/crosses/openclose_faqs.pdf
- **Holidays and early closes (2026):**
  - Early closes at 1:00pm on 2026-11-27 and 2026-12-24.
  - Closed 2026-11-26 and 2026-12-25.
  - Source: https://www.nyse.com/markets/hours-calendars
