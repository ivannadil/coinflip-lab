# Alpaca's options market data: what Alpaca's own documentation says (for a programmer)

_Compiled 2026-12-04 (Friday night, Pacific) by scout S3 for options batch 1 (`research/drafts/options-1/BRIEF.md`). Paper-only
research. No API was called. Every fact below was read on a public page on 2026-12-04._

**Ids checked before starting.**
- Graveyard: H010, H021, H033 are the only entries that touch options. All are REJECTED, and none trades an option.
- Memory: `research/memory/README.md` and `lessons.yaml` (D09, D06, D08, league-4, H004, H007).
- This note is about data, not an edge, so no rejected mechanism applies.
- It builds on `2026-11-28-minute-data-sources.md` (Alpaca stock data, plans, the 15-minute rule) and does not repeat it.
- I did not open `research/reports/` or `research/memory/regimes/`.

**Source rules for this note.**
- Facts come from docs.alpaca.markets and alpaca.markets pages. They are Alpaca describing its own service, so all are
  **PRACTITIONER**.
- forum.alpaca.markets posts by accounts named "..._Alpaca" are labelled **staff (forum)**. They are not documentation.
- Posts by other users are labelled **user (forum)** and are **UNVERIFIED**.
- Anything else is marked **UNVERIFIED**.
- Quotation marks are used only for words seen on the page. Everything else is my paraphrase.
- Most API reference pages show "last updated 2026-05-27". The guide pages show 2026-11-24 unless noted.

**Words used.**
- **OPRA**: the Options Price Reporting Authority feed, carrying every trade and best quote from all US options exchanges.
- **BBO / NBBO**: best bid and offer. Alpaca's docs define OPRA's BBO as the highest bid and lowest offer for a series
  of options across the participating markets.
- **Feed**: which source the data comes from. Here `opra` (the official feed) or `indicative` (Alpaca's free derivative).
- **Snapshot**: one object per contract holding its latest quote, latest trade, the current minute bar, today's daily bar,
  yesterday's daily bar, and greeks.
- **Chain**: all contracts on one underlying (for example SPY), filtered by type, strike and expiry.
- **OCC symbol**: the standard option contract code (see Section 7).
- **Greeks**: delta, gamma, theta, vega, rho, the sensitivities of an option's price.
- **Implied volatility (IV)**: the volatility that makes a pricing model match the option's price.
- **Open interest**: contracts outstanding. **DTE**: days to expiry.

---

## Five facts a builder must know

1. **There is no historical bid/ask for options at Alpaca.**
   - History is option **bars and trades only, "since February 2024."**
   - No historical-quotes endpoint exists. The reference index lists none, and `/reference/optionquotes` returns 404.
   - Staff (forum, 17 Jun 2026), asked whether historical quotes are planned: "No, it isn't. For historical option quotes
     specifically we recommend MASSIVE."
   - Snapshots, greeks and the chain exist only for the present moment.
   - So "sell at the bid, buy at the ask" cannot be replayed from Alpaca history. A quote archive can only be built going
     forward, by saving snapshots.
2. **The free feed's quotes are not the real market.**
   - The free plan gives the `indicative` feed only. Its trades are "delayed by 15 minutes". Its quotes are "modified":
     "not actual OPRA quotes, they're just indicative derivatives."
   - Staff (forum): it is "based upon real time OPRA data but it's randomized a bit"; "It's not real data and should not
     be used for live trading."
   - Real OPRA data needs Algo Trader Plus ($99 a month) plus a signed OPRA agreement.
3. **Market data and the contract list live on different hosts.**
   - All market data is on `https://data.alpaca.markets/v1beta1/options/...`.
   - The contract list is `GET /v2/options/contracts` on the trading host (`paper-api.alpaca.markets` for paper,
     `api.alpaca.markets` for live). It is the only list that includes expired ("inactive") contracts, open interest,
     previous close, the multiplier and the penny flag.
   - The data host's chain snapshot is enough to find today's contracts. It cannot list expired ones.
4. **Greeks and IV are Alpaca's own calculation.**
   - Black-Scholes, computed with the open-source gopriceoptions package (Market Data FAQ). It needs a non-zero bid and
     ask, the underlying's latest SIP trade, and an expiry after today.
   - So there are no greeks for same-day (0DTE) contracts, and they are often missing for deep out-of-the-money contracts
     (the IV solver stops after 100 iterations).
   - The interest rate and dividend inputs are not stated.
   - They are only in snapshots, never in history.
5. **The lab's data fence would not pass options today.**
   - `qlab/data/minute.py` allows only stock, corporate-action and news paths in `_PATH`.
   - Its symbol check `_SYMBOL = [A-Z][A-Z0-9.\-]{0,9}` allows at most 10 characters. OCC option symbols are 15 to 21
     characters (for example `SPY250613C00700000`, 18 characters).
   - The contracts endpoint is on a host outside `DATA_HOST`.
   - The brief already says opening the fence needs the owner's yes.

Also important:
- **Index options exist on the Trading API.** SPX, SPXW, XSP, VIX and DJX were added to paper on 23 Jul 2026 and to live
  on 2 Sep 2026 (Alpaca blog).
- Their quotes are on the OPRA feed. **Alpaca provides no index level** (spot SPX). The index-value endpoints "have been
  removed on July 24th, 2026."

---

## 1. Hosts, authentication and errors

| What | Host |
|---|---|
| Market data, production | `https://data.alpaca.markets` |
| Market data, sandbox (Broker API) | `https://data.sandbox.alpaca.markets` |
| Streaming, production | `wss://stream.data.alpaca.markets/v1beta1/{feed}`, where `{feed}` is `indicative` or `opra` |
| Streaming, sandbox | `wss://stream.data.sandbox.alpaca.markets/v1beta1/{feed}` |
| Trading API (contracts, orders, positions, exercise) | `https://paper-api.alpaca.markets` (paper), `https://api.alpaca.markets` (live) |

- **Authentication:** headers `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`, or HTTP Basic auth. The lab keeps keys out of
  this process (constitution rule 10).
- **Errors:**
  - 400: invalid parameter;
  - 401: missing or invalid authentication;
  - 403: "the subscription does not cover the requested data";
  - 429: rate limit, with headers `X-RateLimit-Limit` ("Request limit per minute"), `X-RateLimit-Remaining` and
    `X-RateLimit-Reset` ("The UNIX epoch when the remaining quota changes");
  - 500: "We recommend retrying these later."

## 2. Every options market-data endpoint

All are `GET` on `https://data.alpaca.markets`.

| Purpose | Path | Required parameters | Optional parameters | Limits and notes |
|---|---|---|---|---|
| Historical bars | `/v1beta1/options/bars` | `symbols` (comma list, at most 100), `timeframe` | `start`, `end`, `limit`, `page_token`, `sort` | `limit` 1-10,000, default 1,000; "applies to the total number of data points, not per symbol!" **No `feed` parameter.** |
| Historical trades | `/v1beta1/options/trades` | `symbols` (at most 100) | `start`, `end`, `limit`, `page_token`, `sort` | Same limits. **No `feed` parameter.** |
| Latest quotes | `/v1beta1/options/quotes/latest` | `symbols` (at most 100) | `feed` (`opra` or `indicative`) | One quote per symbol |
| Latest trades | `/v1beta1/options/trades/latest` | `symbols` (at most 100) | `feed` | One trade per symbol |
| Snapshots by contract | `/v1beta1/options/snapshots` | `symbols` (at most 100) | `feed`, `updated_since`, `limit`, `page_token` | `limit` 1-1,000, default 100 |
| Option chain (snapshots by underlying) | `/v1beta1/options/snapshots/{underlying_symbol}` | `underlying_symbol` (path) | `feed`, `type` (`call`, `put`), `strike_price_gte`, `strike_price_lte`, `expiration_date`, `expiration_date_gte`, `expiration_date_lte` (dates `YYYY-MM-DD`), `root_symbol`, `limit`, `page_token`, `updated_since` | `limit` 1-1,000, default 100. Current contracts only, no time parameter. |
| Condition codes | `/v1beta1/options/meta/conditions/{ticktype}` | `ticktype` = `trade` or `quote` | none | Map of code to name. The doc's example includes `"a": "SLAN - Single Leg Auction Non ISO"`, the auction flag used in the costs note. |
| Exchange codes | `/v1beta1/options/meta/exchanges` | none | none | Map of code to name, for example `"A": "NYSE American Options"`, `"Q": "Nasdaq Options"` |
| Historical quotes | none | | | Not offered (Five facts, item 1) |

**Parameter details.**
- `timeframe`: `[1-59]Min` or `[1-59]T`; `[1-23]Hour` or `[1-23]H`; `1Day` or `1D`; `1Week` or `1W`;
  `[1,2,3,4,6,12]Month` or `[1,2,3,4,6,12]M`.
- `start` / `end` take RFC-3339 or `YYYY-MM-DD` and are inclusive.
  - Default `start`: "the beginning of the current day, but at least 15 minutes ago if the user doesn't have real-time
    access for the feed."
  - Default `end`: the current time with real-time access, "otherwise 15 minutes before the current time."
- `sort`: `asc` (default) or `desc`.
- **Paging:** results are ordered by symbol, then time, so a page may hold bars for only one symbol. Keep passing
  `next_page_token` as `page_token` until it is null.
- **`feed` default** (latest, snapshots, chain): `opra` "if the request uses broker partner API credentials and the
  partner has an OPRA subscription, or if the account has a real-time subscription and has signed the OPRA agreement;
  otherwise `indicative`." Its description: "`indicative` is a free indicative feed where trades are delayed and quotes
  are modified."
- **Chain filters:** `updated_since` returns only snapshots whose trade or quote timestamp is at or after that time.
  The `root_symbol` example is `AAPL1`. My reading: this is a non-standard root such as those created after a corporate
  action.

**Response fields.** Timestamps `t` are "RFC-3339 format with nanosecond precision."

| Object | Fields |
|---|---|
| Bar (`bars[SYMBOL][]`) | `t` start time, `o`, `h`, `l`, `c` prices, `v` volume, `n` trade count, `vw` volume-weighted average price. Top level: `next_page_token`, `currency`. |
| Trade (`trades[SYMBOL][]`) | `t`, `x` exchange, `p` price, `s` size, `c` condition. Top level: `next_page_token`, `currency`. |
| Quote (`quotes[SYMBOL]`) | `t`, `bx` bid exchange, `bp` bid price, `bs` bid size, `ax` ask exchange, `ap` ask price, `as` ask size, `c` condition |
| Snapshot (`snapshots[SYMBOL]`) | `latestQuote` (quote fields), `latestTrade` (trade fields), `minuteBar`, `dailyBar`, `prevDailyBar` (bar fields), `greeks` {`delta`, `gamma`, `theta`, `vega`, `rho`}, `impliedVolatility`. Top level: `next_page_token`. |

**How bars are built** (Market Data FAQ, updated 2026-09-21).
- Option bars follow the stock rules: "The only difference is that option trades have different conditions as stock
  trades."
- A condition-code table decides whether a trade updates open/close, high/low and volume.
- A bar exists only if a qualifying trade happened. Thinly traded contracts have gaps.
- Bars are trade prices, not bid/ask.

**Streaming** ("Real-time Option Data", updated 2026-11-24).
- MessagePack only. A non-MessagePack request gets error 412. Set `Content-Type: application/msgpack`.
- Trade messages: `T`="t", `S`, `t`, `p`, `s`, `x`, `c`. Quote messages: `T`="q", `S`, `t`, `bx`, `bp`, `bs`, `ax`,
  `ap`, `as`, `c`.
- "star subscription is not allowed for option quotes" (error 413).
- Subscription limits are on the plans page: 200 option quotes on Basic, 1,000 on Algo Trader Plus (Section 4).

## 3. How far back the data goes

| Data | Available? | Since when | Source |
|---|---|---|---|
| Bars (minute, hour, day, week, month) | Yes | "Currently we only offer historical option data since February 2024." | Historical Option Data guide (updated 2026-11-24); Alpaca learn page: "Historical options data has been available since February 2024." |
| Trades (tick by tick) | Yes | Same general statement | Same |
| Quotes (bid/ask) | **No historical endpoint** | Only the latest quote, via `/quotes/latest`, snapshots or the stream | Reference index; staff (forum, 17 Jun 2026) |
| Greeks and IV | Only in current snapshots | none | Snapshot reference |
| Chain snapshots | Only the current chain | none | Chain reference has no time parameter |
| Open interest, previous close | Current value with its date, on the trading host | not stated | Contracts reference |

- **Conflict in Alpaca's docs.** The Historical Option Data guide says: "Query historical US option contract bars,
  trades, quotes, Greeks, and chain snapshots since February 2024." The API reference offers no historical quotes,
  greeks or snapshots.
- A user (forum, 7 Jul 2026, Algo Trader Plus) reported "historical option quote requests are returning HTTP 404 for
  real expired contracts and active/recent contracts" while "Historical trades/bars for the same symbols work." That
  post is UNVERIFIED.
- **Expired contracts.**
  - The docs do not say whether bars and trades can be fetched for expired contracts. The user post above says they
    can: UNVERIFIED.
  - The contracts endpoint accepts `status=inactive` ("By default only active contracts are returned"). How far back
    inactive contracts are listed is not stated.
- **Free plan and history.** Basic's options "Historical limitation" is "latest 15 minutes". The learn page says "Data
  older than 15 minutes is accessible on all feeds" and "Free-plan users accessing SIP or OPRA data for recent timestamps
  receive an error."
  - So free history is usable if `end` is at least 15 minutes old.
  - Whether free-plan historical bars and trades are the true OPRA prints or indicative ones is **not stated**. The bars
    and trades endpoints have no `feed` parameter.

## 4. Feeds and plans: free "indicative" against paid OPRA

**Plans** ("About Market Data API", updated 2026-11-24):

| | Basic (free, default for paper and live accounts) | Algo Trader Plus |
|---|---|---|
| Options feed | "Indicative Pricing Feed" | "OPRA Feed" |
| Price | free | "$99 / month". This figure is printed in the equities table. The 2026-11-28 note quoted the plan as including "complete market coverage for stocks and options." |
| Historical limitation | "latest 15 minutes" | "no restriction" |
| Historical API calls | "200 / min" | "10,000 / min" |
| Websocket, options | "200 quotes" | "1000 quotes" |

- "Our options data sources are directly fed by OPRA (Options Price Reporting Authority)."
- To get `opra`, the account needs a real-time subscription **and** must have "signed the OPRA agreement" (feed
  description).
- Whether the 200-per-minute limit is shared between stock and option calls is not stated.

**What "indicative" means.** There are four Alpaca statements, and they do not fully agree:

| Statement | Source |
|---|---|
| "Indicative Pricing Feed is a free derivative of the original OPRA feed." "the quotes are not actual OPRA quotes, they're just indicative derivatives." "The trades are also derivatives and they're delayed by 15 minutes." | Historical Option Data guide, updated 2026-11-24 |
| "a free indicative feed where trades are delayed and quotes are modified" | API reference, `feed` parameter |
| "Derivative of the OPRA feed with 15-minute delayed quotes." | Alpaca learn page "How to Fetch Historical Market Data" (byline 27 Feb 2021, content mentions 2024-2026) |
| "based upon real time OPRA data but it's randomized a bit"; "It's not real data and should not be used for live trading but it provides numbers to use for debugging one's code" (12 Sep 2025); "can vary from the actual `opra` data and is meant primarily for testing"; both feeds "include bid/ask prices and bid/ask sizes" (1 Feb 2026) | staff (forum), Dan_Whitnable_Alpaca |

- **Reading of these statements** (mine): indicative trades are 15 minutes late. Indicative quotes are altered, and
  possibly also delayed (the learn page says delayed; the reference says modified).
- A user (forum, 12 Sep 2025, UNVERIFIED) wrote that paper-account chain data looked 15 minutes delayed. He reported a
  45% win rate on live data that became 82% "when the same strategy and predefined targets was applied to the same data
  delayed by 15 minutes." That is a look-ahead warning, not a measurement.
- **Paper-only accounts:** "As an Alpaca Paper Only Account holder, you are only entitled to receive and make use of IEX
  market data" (Paper Trading page, updated 2026-07-07). That page says nothing about options data or how option orders
  fill in paper. Staff (forum): "There isn't 'paper trading' data, but rather either the free basic or the Algo Trader
  Plus data."
- **Broker API** (not the lab's case): options data is included in StandardPlus5000 and 10000. Standard and
  StandardPlus3000 pay "an additional subscription fee of $1,000 / month."

## 5. Greeks and implied volatility

- Snapshot and chain fields: "The greeks for the contract calculated using the Black-Scholes model" and "Implied
  volatility calculated using the Black-Scholes model."
- Market Data FAQ (updated 2026-09-21), paraphrased by my reading tool from Alpaca's answer:
  - missing values come from the way Alpaca calculates them, not from the data plan;
  - they are calculated with Black-Scholes using the gopriceoptions package;
  - the calculation needs a non-zero bid and ask on the latest quote, the underlying's latest SIP trade, an expiry after
    today, and a valid IV;
  - contracts expiring the same day (0DTE) get no greeks, because the model divides by the days to expiry, which is zero;
  - IV is solved iteratively: "Alpaca calculations have a maximum of 100 iterations";
  - deep out-of-the-money and near-expiry contracts often fail to converge.
- **Not stated:**
  - the interest rate and dividend inputs;
  - whether the option price used is the mid, the bid or the ask;
  - whether American early-exercise value is handled (Black-Scholes is a European model);
  - whether, on the free plan, greeks come from the modified indicative quote;
  - whether the underlying's latest SIP trade is real time for free users.
- **Consequences that follow from these statements:**
  - Greeks cannot be read for history, since they exist only in snapshots.
  - A 0DTE strategy gets no greeks from Alpaca.
  - Delta-based strike choice on the free plan would rest on a model fed by altered quotes (an inference).

## 6. Listing contracts: the trading host against the data host

**`GET /v2/options/contracts`** on `paper-api.alpaca.markets` or `api.alpaca.markets` (Trading API reference, updated
2026-05-27; the learn page calls it "a Trading API endpoint").

| Parameter | Allowed values | Default | Notes |
|---|---|---|---|
| `underlying_symbols` | comma list, for example `AAPL,SPY` | | |
| `show_deliverables` | true or false | | Adds `deliverables` |
| `status` | `active`, `inactive` | `active` | "By default only active contracts are returned." |
| `expiration_date` | `YYYY-MM-DD` | | |
| `expiration_date_gte` | `YYYY-MM-DD` | | |
| `expiration_date_lte` | `YYYY-MM-DD` | the next weekend | Must be set to see later expiries |
| `root_symbol` | any root | | |
| `type` | `call`, `put` | | |
| `style` | `american`, `european` | | |
| `strike_price_gte`, `strike_price_lte` | number | | |
| `page_token` | | | |
| `limit` | up to 10,000 | 100 | |
| `ppind` | true or false | | Penny Program Indicator |

- **Single contract:** `GET /v2/options/contracts/{symbol_or_id}`.
- **Response:** `option_contracts[]` with:
  - `id` (UUID), `symbol`, `name`, `status` (active or inactive), `tradable`, `expiration_date`;
  - `root_symbol`, `underlying_symbol`, `underlying_asset_id`, `type`, `style`, `strike_price`;
  - `multiplier`: "crucial for calculating both the trade premium and the extended strike price";
  - `size`: "Always 100 for standard contracts and should not be used as a multiplier";
  - `open_interest`, `open_interest_date`, `close_price`, `close_price_date`, `deliverables`, `ppind`;
  - plus `next_page_token`.
- The options guide also describes assets with option contracts as carrying an `options_enabled` attribute.

**Is the data host's chain enough without the trading host?**
- **For today:** yes. `/v1beta1/options/snapshots/SPY?type=put&strike_price_gte=...&strike_price_lte=...&expiration_date_gte=...&expiration_date_lte=...`
  returns the current matching contracts, keyed by OCC symbol, with quote, trade, bars, greeks and IV.
- **Not on the data host:**
  - expired or inactive contracts;
  - open interest;
  - previous close with its date;
  - `multiplier`, `size` and deliverables (non-standard contracts after splits or special dividends);
  - `style`, `tradable` and `ppind`.
- **For history:** the list of past contracts needs the trading host (`status=inactive`), or OCC symbols generated from
  the expiry calendar and a strike grid. What the bars endpoint returns for a symbol that never existed is not
  documented.

## 7. Index options and the symbol format

**Symbol format** (Alpaca learn page):
- "Option contract symbols follow the OCC format: underlying symbol, expiration date (YYMMDD), call or put indicator
  (C/P), and strike price (eight digits, multiplied by 1,000)."
- Example: "`SPY250613C00700000` represents an SPY call expiring June 13, 2025, with a $700 strike."
- Alpaca's examples have no space padding after the root (`AAPL240119C00100000`).
- Parsing rule (mine, from the format): the last 15 characters are YYMMDD + C/P + 8 strike digits; everything before
  them is the root.

**Index options.**
- **Products:** SPX, SPXW, SPXO, XSP, VIX, VIXW, DJX, DJXW. The guide says you list and trade by underlier (SPX, XSP,
  VIX, DJX), and that "Weekly OSI roots (SPXW, SPXO, VIXW) sit under SPX and VIX; they are not separate underliers."
  - Staff (forum, 9 Sep 2026): "the underlying index for SPXWxxxxxxxxxxx option contracts is SPX. So search for SPX."
  - Not supported at launch: NDX, NQX, RUT and MRUT.
- **Which API:**
  - The Index Options guide is written for Broker API partners ("Offer ... index options ... to eligible customer
    accounts in Broker API").
  - Alpaca's blog says index options reached the **Trading API** in paper on 23 Jul 2026 ("Initial coverage includes SPX,
    SPXW, VIX, VIXW, DJX, and XSP") and live on 2 Sep 2026 ("through the our Trading API and dashboard").
- **Market data:**
  - "Market data for index option contracts is available on the existing OPRA options feed."
  - "Market data for the underlying index level (spot SPX, VIX, and similar) is not in the initial offering." The blog
    adds: "Alpaca does not currently provide index data through its Market Data offering."
  - Changelog: index-value endpoints `/v1beta1/indices/latest/values` and `/v1beta1/indices/values` "were not publicly
    available" and "have been removed on July 24th, 2026."
  - **Not stated:** whether the indicative feed covers index options; whether index-option history goes back to
    February 2024.
- **Settlement and exercise:** cash-settled, European-style. "Exercise and assignment occur only at expiration." Early
  exercise and do-not-exercise requests "are rejected."
  - AM-settled: SPX, SPXO, VIX, VIXW, DJX. PM-settled: SPXW, XSP, DJXW. Cash settles T+1.
- **Trading hours at expiry:**
  - "Same-day expiring PM contracts stop trading at 4:00 p.m. ET." "Longer-dated PM contracts trade until 4:15 p.m. ET."
  - New orders for AM-settled contracts expiring that session are rejected "after the morning cutoff". No time is given.
- **Levels:**
  - Level 1 on index options is "cash-secured puts only". There are no covered calls, because "there is no underlying
    stock".
  - "Naked / uncovered index shorts" are not supported at launch.
  - Multi-leg orders must share one expiry. No calendars or diagonals.
- **Fees:** $0.50 a contract plus exchange fees (see `2026-12-04-options-trading-costs.md`, Section 2).

## 8. Expiry, exercise and assignment (for the simulation's rules only)

Sources: the Trading API "Options Trading" guide and "Options Expiration & 0 DTE FAQ" (both updated 2026-11-24), and
"Non-Trade Activities for Option Events" (updated 2025-09-24).

**Expiration day.**
- **Opening-order cutoff:** "For stocks and most equity options: 3:15 PM ET." "For broad-based ETFs (e.g. SPY, QQQ):
  3:30 PM ET." "Opening orders after the cutoff are rejected." Closing orders are still accepted.
- **Automatic liquidation:** "Typically 3:30 PM ET for stocks and equity options", "3:45 PM ET" for broad-based ETFs.
  - It applies to "Options with a strike price of about 0.5% of the underlying market price" when the account cannot
    support exercise or assignment. The wording is as printed; it presumably means within about 0.5% of the price. The
    threshold may change with market conditions.
  - Liquidation is best efforts, and the owner stays responsible.
  - The Options Trading guide says that if the account lacks buying power for an in-the-money position, Alpaca sells it
    out within the last hour before expiry.
- **Automatic exercise:** "Long options ITM by at least $0.01 versus the official close are subject to automatic
  exercise," if the account can support the deliverable. Long calls and short puts need buying power for 100 shares a
  contract. Long puts and short calls need the shares.
- **Do not exercise (DNE):** "DNE requests should be submitted before 3:00 PM ET on expiration day." Endpoint
  `POST /v2/positions/{symbol_or_contract_id}/do-not-exercise`.
  - **Conflict:** the Options Trading guide says "To submit a Do-not-exercise (DNE) instruction, please contact our
    support team."
- **Exercise:** `POST /v2/positions/{symbol_or_contract_id}/exercise` (no body) exercises the whole position at once.
  - "Exercise requests submitted between market close and midnight will be rejected."
  - "After 4:00:00 PM ET, self serve exercise requests are no longer accepted." Email requests are handled best effort
    from 4:00 to 5:00 PM ET.

**Assignment.**
- "ITM shorts are likely assigned; OTM shorts usually expire." It is final only when the OCC confirms.
- Short positions closed before the close cannot be assigned.
- "Exercise/assignment activity typically posts the same evening around 9:00pm ET."
- "Alpaca does not allow exercise or assignment that would result in a short stock position." It may liquidate the
  option regardless of buying power.
- **Early assignment** of American-style equity options is not described beyond these general lines. Index options
  cannot be assigned early.

**Records.**
- "Options assignments are not delivered through websocket events." Poll the REST non-trade activities.
- **Activity types:**
  - `OPEXC` (exercise): option quantity negative, net amount 0, plus a paired `OPTRD` for the shares at the strike;
  - `OPASN` (assignment): the same pairing;
  - `OPEXP` (out-of-the-money expiry): "the Alpaca system will flatten the position and no further action is taken."
  - One example on the page prints a price that differs from its text ($90 against $150).
- **Paper:** "In the Paper environment, options trading capability will be enabled by default." The default level is
  not stated. On paper, non-trade activities appear at the start of the next day, while balances and positions update
  at once.

**Levels** (Trading API):
- Level 1: covered call, cash-secured put.
- Level 2: adds long calls and puts.
- Level 3: adds call and put spreads.

## 9. Size of a realistic download (arithmetic)

**Inputs** (each labelled):
- SPY at about $700 (the brief gives $680-720).
- **ASSUMPTION, not sourced:** SPY strikes every $1 across +/-10% of the price. The real count is whatever the chain
  returns.
- SPY expires every weekday:
  - Monday, Wednesday and Friday series already existed;
  - Tuesday and Thursday series began in November 2022, with first expirations on Tuesday 15 Nov and Thursday 17 Nov 2022
    (MIAX exchange alert, 14 Nov 2022, opened);
  - a recent SEC filing excerpt says SPY, IWM and QQQ expirations are permitted Monday to Thursday (UNVERIFIED wording).
- Expiries 0 to 10 calendar days ahead, counting today's: 7 to 9 depending on the weekday, about 8 on average
  (arithmetic, mine; holidays reduce it).
- Trading days from 1 Feb 2024 to 4 Dec 2026: about 231 + 250 + 233 = 714 (arithmetic, mine, from the NYSE holiday
  calendar; `qlab/cal` can give the exact count). That is about 714 SPY expiries.

**A. One chain snapshot a day** (SPY puts within +/-10% of the price, 0-10 days to expiry). This can only be collected
going forward.

| Step | Number |
|---|---|
| Strikes from $630 to $770 at $1 | 141 per expiry (71 if only puts at or below the price) |
| Contracts per snapshot | 141 x 8 = about 1,128 (about 568 out-of-the-money only) |
| Requests per day (page limit 1,000) | 2 (1 for out-of-the-money only) |
| Raw JSON size (estimate: about 45 fields, about 0.8 KB per contract) | about 0.9 MB a day, about 230 MB a year |
| If only about 12 needed fields are kept as CSV (about 120 bytes a row) | about 135 KB a day, about 34 MB a year before compression |

A single expiry near 10 days instead of all expiries: 141 contracts and 1 request a day.

**B. Daily bars since history begins (February 2024)** for every put that sat in that band during its last 10 days.

| Step | Number |
|---|---|
| Distinct contracts: 714 expiries x (141 strikes + about 30 for SPY's drift over 10 days; ASSUMPTION) | about 714 x 170 = about 121,000 (about 72,000 out-of-the-money only) |
| Daily bars inside each contract's last 10 calendar days, at most 8 | at most about 970,000 bars (upper bound: a bar exists only on days with trades) |
| Requests at 100 symbols each (about 800 bars each, under the 10,000 page limit) | about 1,210 |
| Time at 200 calls a minute (Basic) | about 6 minutes (about 7 at the lab's own 170 a minute in `minute.py`) |
| Transfer at about 120 bytes of JSON per bar | about 115 MB |
| Stored as gzipped CSV at about 40 bytes a row | about 40 MB |

- Getting the 121,000 symbols needs the trading host's contracts endpoint (`status=inactive`, outside the fence) or
  generated OCC symbols (Section 6).
- Pulling each contract's whole listed life instead would be several times larger. How far ahead each series is listed
  is not in Alpaca's docs. As of November 2022, the MIAX alert said Monday and Wednesday SPY series would be listed only
  within 15 days of expiry.

**C. One-minute bars for the same contracts** (upper bound):
- 121,000 contracts x 8 days x 390 minutes = about 378 million bar slots.
- At 10,000 bars a page that is at least 37,800 requests, at least 3.2 hours at 200 a minute.
- Gzipped CSV could reach about 15 GB, above the lab's 3 GB project cap.
- The real number is smaller, because only minutes with trades produce bars. How many minutes trade is not documented.

**D. Watching open positions during the day, going forward:**
- `/v1beta1/options/quotes/latest` takes 100 symbols per call.
- Polling once a minute through a 390-minute session is 390 calls a day, far under 200 a minute.
- The stream allows 200 option-quote subscriptions on Basic.

## 10. Conflicts and open questions

**Conflicts in Alpaca's own pages:**
- **Indicative quotes:** "modified" (reference), "15-minute delayed" (learn page), "randomized a bit" (staff).
- **History:** "bars, trades, quotes, Greeks, and chain snapshots since February 2024" (guide) against no historical
  quote, greeks or snapshot endpoint in the reference. Staff say historical quotes are not planned.
- **DNE:** an API endpoint (FAQ) against "contact our support team" (Options Trading guide).
- **Index options:** "Broker API" (docs guide) against "Trading API" (blogs, 23 Jul and 2 Sep 2026).
- **Plan price:** $99 a month is printed in the equities table, not the options table.

**Not stated anywhere I read:**
- Whether free-plan historical bars and trades are OPRA or indicative.
- Whether bars and trades exist for expired contracts (a user says yes).
- What a never-listed symbol returns.
- The greeks' rate, dividend and price inputs.
- Whether index-option history reaches February 2024.
- Whether the 200-per-minute limit is shared with stock calls.
- How option orders are filled in paper. The paper page describes NBBO matching for orders generally and an IEX-only
  entitlement for paper-only accounts. A search summary claimed staff said paper option fills use OPRA quotes; the
  thread I opened does not say so (UNVERIFIED).

## Sources

All Alpaca pages are PRACTITIONER. All were opened unless marked.

- Historical Option Data guide: https://docs.alpaca.markets/docs/historical-option-data ; https://docs.alpaca.markets/us/docs/historical-option-data.md
- Real-time Option Data: https://docs.alpaca.markets/docs/real-time-option-data
- About Market Data API (plans): https://docs.alpaca.markets/docs/about-market-data-api
- Market Data FAQ (greeks, option bars): https://docs.alpaca.markets/us/docs/market-data-faq.md
- API reference: https://docs.alpaca.markets/reference/optionbars ; https://docs.alpaca.markets/reference/optiontrades ;
  https://docs.alpaca.markets/reference/optionlatestquotes ; https://docs.alpaca.markets/reference/optionlatesttrades ;
  https://docs.alpaca.markets/reference/optionsnapshots ; https://docs.alpaca.markets/reference/optionchain ;
  https://docs.alpaca.markets/reference/optionmetaconditions ; https://docs.alpaca.markets/reference/optionmetaexchanges ;
  https://docs.alpaca.markets/reference/optionquotes (404)
- Site index: https://docs.alpaca.markets/llms.txt
- Contracts: https://docs.alpaca.markets/us/reference/get-options-contracts.md ; Options Trading guide:
  https://docs.alpaca.markets/us/docs/options-trading.md
- Expiration and 0DTE FAQ: https://docs.alpaca.markets/us/docs/options-expiration-0-dte-faq-1.md
- Non-trade activities: https://docs.alpaca.markets/us/docs/non-trade-activities-for-option-events.md
- Index Options guide: https://docs.alpaca.markets/us/docs/index-options.md ; blogs:
  https://alpaca.markets/blog/alpaca-introduces-index-options-paper-trading/ ; https://alpaca.markets/blog/alpaca-launches-index-options-via-trading-api/
- Changelog (index values removed): https://docs.alpaca.markets/us/v1.1/changelog/2026-06-03-market-data-9dddd18
- Learn page (OCC format, feeds): https://alpaca.markets/learn/fetch-historical-data
- Paper trading: https://docs.alpaca.markets/us/docs/paper-trading.md
- Data product page: https://alpaca.markets/data
- Staff and user posts (forum): https://forum.alpaca.markets/t/historical-option-quote-question/19029 ;
  https://forum.alpaca.markets/t/historical-options-request/19218 ; https://forum.alpaca.markets/t/paper-trading-options-pricing/17795 ;
  https://forum.alpaca.markets/t/spxw-not-available-in-api-or-dashboard/19681
- SPY expirations (exchange): https://miaxglobal.com/alert/2022/11/14/miax-exchange-group-options-markets-listing-tuesday-and-thursday-weekly
- Lab code read: `qlab/data/minute.py` (top 60 lines: `DATA_HOST`, `_SYMBOL`, `_PATH`, `MAX_CALLS_PER_MINUTE = 170`)
