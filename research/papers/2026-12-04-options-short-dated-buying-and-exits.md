# Short-dated options as a trade, option buying by individuals, and exit rules for options

_Options batch 1, scout S2. Compiled Friday 2026-12-04, evening Pacific. Paper-only research: nothing here trades, and nothing here is a recommendation._

## What I checked before starting

- **Read first, in order:** `CLAUDE.md`, `research/drafts/options-1/BRIEF.md`, `STRATEGY_REGISTRY.md`, `research/memory/README.md`, `research/memory/lessons.yaml`, and `research/papers/2026-11-29-options-pinning-and-dealer-gamma.md`.
- **Not opened:** `research/reports/` and `research/memory/regimes/`. I did not look at any lab backtest result.
- **No shell in this session**, so I could not run `qlab memory search`. I read the registry and the lessons file directly.
- **Ids checked.**
  - Registry: H010, H021, H033 (owning SPY around option-expiration events, all REJECTED); H015, L01, L11, L16 (family `options_hedging`; H015 AWAITING_DATA, the L ideas REJECTED); D09 (the UNPROVEN shadow stock bot); H004 and H007 (shadow); R001 and H037 (this week's cards).
  - Lessons: D09 (two entries), D06, D08, league-4, H004, H007, h004_month_end_rebalancing_flow_v1.
- **What they mean here.** No graveyard entry ever bought or sold an option, so no rejection covers the mechanisms in this note. The closest lesson is D06: a rule that trades every night "has to earn far more than the spread". Short-dated options pay a spread that is a large share of a small premium (Part B).
- **Not repeated here:** 0DTE market structure, dealer gamma and pinning (`2026-11-29-options-pinning-and-dealer-gamma.md`); Adams et al. 2026 and Dim-Eraker-Vilkov on 0DTE and volatility (`2026-11-21-intraday-liquidity-trend-and-niches.md`, `2026-11-28-index-reversal-and-price-bands.md`). The 11-28 note `2026-11-28-who-profits-from-trading-often.md` left Beckmeyer et al. UNVERIFIED; here it is confirmed through two opened summaries, but still not read at the source.

## How to read this note

- **Evidence tier.** Every number is T1 (published evidence) unless marked **T0** (my own arithmetic or inference). None is a lab result.
- **Reading labels.**
  - **FULL**: I read the full text, or most of it, as a web page.
  - **ABSTRACT**: abstract or listing page only.
  - **SECONDARY**: the numbers come from an opened third-party summary. I did not see them in the paper.
  - **SNIPPET**: a search-engine excerpt of a page I could not open. Treat as **UNVERIFIED**.
  - **PRACTITIONER**: vendor, exchange, blog, fund or broker material. Not peer-reviewed.
- **Access limits.** No PDF rendered in this session, and SSRN refused automated access (HTTP 403). Several key working papers are therefore known only from abstracts and summaries.

## Words used

- **Option.** A contract to buy (a **call**) or sell (a **put**) the underlying at a set price (the **strike**) until a set date (the **expiry**). The price is the **premium**. One SPY contract covers 100 shares.
- **DTE** is days to expiry. **0DTE** means the option expires the same day it is traded. **1DTE** has one more session to run. **Weeklies** expire within about a week.
- **Credit.** The premium a seller collects when opening a short position.
- **Theta.** How much an option's value falls as one day passes, all else equal. Sellers collect it; buyers pay it.
- **Delta and gamma.** Delta is how much the option's value moves per unit move in the underlying. Gamma is how fast delta itself changes. Gamma is largest for near-the-money options close to expiry, so small moves then swing a short option's profit and loss hard (fuller definitions in the 11-29 note).
- **Implied volatility** is the volatility the option price implies. **Realized volatility** is what the market then did.
- **Variance risk premium (VRP).** The average amount by which option-implied variance exceeds the variance that then occurs. It is what option sellers are paid, on average, for carrying volatility risk.
- **Delta-hedged return.** The return on an option whose exposure to small moves in the underlying is offset by trading the underlying. It isolates the volatility part of the option's return.
- **Straddle**: a call and a put at the same strike. **Strangle**: a put below and a call above the current price. A **spread** (as a structure) buys one option and sells another to cap the risk.
- **Take-profit** (traders say "managing winners"). Closing a short option early once it has gained a set share of the credit. "50%" means buying it back for half the credit.
- **Stop-loss.** Closing a position once the loss passes a set level. For a short option, "2x" means buying it back once it costs twice the credit. For a long option, it means selling once its value has fallen by a set share.
- **Time exit.** Closing a set number of days before expiry, for example at 21 DTE.
- **Roll.** Closing an option and opening a similar one with a later expiry.
- **Bid-ask spread.** The gap between the price you can sell at (bid) and buy at (ask). The **half-spread** is the cost of one trade measured from the midpoint. The **effective spread** is twice the distance from the trade price to the midpoint.
- **PFOF.** Payment for order flow: wholesalers pay brokers to execute their customers' orders.
- **SPX, SPXW, SPY.** SPX options are on the S&P 500 index and SPXW are its weekly and daily series (European-style and cash-settled, per Wysocki-Ślepaczuk below). SPY options are on the fund. Their exercise and settlement terms are S3's topic.

## What this means for a card (facts, not recommendations)

1. **Buying short-dated options lost money on average in every sample I opened.** These were US retail flow in weeklies (2019-2021), US single-stock options around earnings (2010-2021), S&P 500 0DTE options (2021-2023), Dutch brokerage clients (2000-2006), Taiwan index options (2002-2005) and Indian equity derivatives (FY22-FY26). The one milder result (Bogousslavsky-Muravyev) studies self-selected users of a trading journal, whom the authors call relatively sophisticated.
2. **Costs are usually the larger part of the buyers' loss.**
   - About 60% of retail daily 0DTE losses were transaction costs (Beckmeyer et al., SECONDARY).
   - A $1.14 billion trading loss plus $4.13 billion in trading costs (Bryzgalova et al., working-paper numbers via the press). That puts costs at about 78% of the total (T0 arithmetic).
   - Around high-volatility earnings, buyers lost about 7% before costs and about 12% after. Around other earnings, a pre-cost gain of about 1% became a loss of about 6% after costs (de Silva et al., FULL).
3. **Option sellers are paid a premium, and per unit of time it is largest at short maturities.**
   - Only near-term realized variance was priced in 1996-2014. Hedging news about variance further out was about free (Dew-Becker et al.).
   - The price of variance risk falls as maturity lengthens, and it is higher and steeper in stress (Andries et al.).
   - Zero-beta at-the-money straddles lost about 3% a week for their buyers (Coval-Shumway).
4. **Inside the 0DTE day the premium is small, and studies disagree.**
   - Vilkov (SECONDARY): the premium is positive but tiny. Static rules entered at 10:00 and held to the close "seldom paid off" even before costs. The day's realized skewness explains most of the profit and loss.
   - Chong (summary): 0DTE options carry large premia, but after costs and estimation risk the Sharpe ratios are insignificant.
   - Almeida et al. (ABSTRACT): high compensation for intraday variance, mainly for upside moves.
5. **Before daily expiries, the premium was earned overnight, not during the day.** Delta-hedged S&P 500 option returns averaged -0.7% a day. That split into -1% overnight and +0.3% intraday, for all maturities (Muravyev-Ni). Read from the seller's side, sellers earned overnight and gave a little back intraday. A 0DTE trade opened after the open and settled at the close holds no night (T0). No opened source re-tests this split after 2022.
6. **Tails are fat and arrive fast.**
   - In one live record (n = 1), a 3.66% opening gap on 5 August 2024 erased four to five months of option income within the day. It recovered by the close because the trader held.
   - Costed backtests of naked weekly SPX selling show maximum drawdowns of 13% to 46% (Wysocki-Ślepaczuk).
7. **Put prices fell after the 2022 change to daily SPX expiries.** SPX put skew compressed, by up to 72 bp at 30 days. Customers' net put buying is concentrated at 0-2 days to expiry (O'Donovan, ABSTRACT). That reads as less put premium per unit of risk since 2022 (T0).
8. **No independent test shows that early management of short options raises returns after costs.**
   - Two costed independent tests found it lowered returns. On SPX at-the-money straddles out of sample, 2024-2026: 11.56% when held to expiry, 1.91% with a 25% take-profit and 50% stop (Wang et al.). On SPY, 2007-2024, a "50% or 21 DTE" rule lowered annual return at every strike tested (spintwig, PRACTITIONER).
   - Some tests found smaller drawdowns or less volatility.
   - Peer-reviewed theory: a stop adds expected return only if returns have momentum (Kaminski-Lo). Tight stops lose to trading costs (Lo-Remorov).
9. **Whether to cut a short option after volatility jumps is contested.**
   - Compensation for variance risk rises in stress (Andries et al.). Buying back then pays the dearest price.
   - The VIX futures premium falls or stays flat when risk rises (Cheng). Cutting then can help.
10. **SPY has had an expiry every weekday since mid-November 2022.** The first Tuesday and Thursday SPY expiries were 15 and 17 November 2022 (MIAX alert). No opened academic paper measures the short-dated premium on SPY options; every pricing study here uses SPX or SPXW. On one retail platform, SPY was 81% of users' 0DTE trades (Option Alpha, PRACTITIONER).
11. **For a long option, the loss that "only gets worse" is mainly time decay after the event.** Retail buyers who kept options after earnings lost about 9% more over two weeks around high-volatility announcements (de Silva et al.). Exiting promptly cuts that loss. It does not turn buying into a gain.
12. **Funds launched to sell 0DTE premium still trade.** XDTE (0DTE covered calls, March 2024) returned 8.82% over the year to 4 December 2026. WDTE (0DTE put-writing, launched as JEPY in September 2023) returned 8.46%. SPY returned 7.61%. These are one year, not risk-adjusted, from a third-party data page.

---

## Part A. Short-dated options (0DTE and weeklies) as a trade

### A1. Pricing and the premium

**Andersen, Fusari, Todorov (2017), "Short-Term Market Risks Implied by Weekly Options."** *Journal of Finance* 72:1335-1386, doi 10.1111/jofi.12486. Peer-reviewed. Opened the [NBER page](https://www.nber.org/papers/w21491) of the 2015 working paper ("The Pricing of Short-Term Market Risk: Evidence from Weekly Options", w21491), which gives the JF citation. ABSTRACT.
- **Question:** what weekly S&P 500 options reveal about short-term market risk.
- **Result:** weekly options isolate volatility and jump risk. Unlike longer options, they are "largely insensitive" to shifts in the economic environment. The shape of the negative-jump (crash) tail varies in ways that volatility does not capture. These shifts coincide with "serious mispricing" of standard models for longer-dated options.
- **Not on the page:** sample, risk-premium sizes, any trading returns.
- **Relevance:** much of a weekly option's price is the price of crash risk. That is the seller's tail.

**Bandi, Fusari, Renò (2023), "0DTE Option Pricing."** SSRN 4503344, doi 10.2139/ssrn.4503344. Working paper; I found no journal version (presentations at NFA 2024 and in 2025). Opened the [Liverpool seminar page](http://www.liverpool.ac.uk/redbrick/management/conferences-and-events/0dte-option-pricing-seminar/) (1 Nov 2023) and the [Johns Hopkins Carey article](https://carey.jhu.edu/articles/risk-reward-insights-0dte-option-trading) (22 Apr 2024). ABSTRACT.
- **Data:** intraday SPX option data, 2 January 2014 to 11 May 2023.
- **Result:** a pricing formula that fits out-of-the-money 0DTE options through jumps and at-the-money ones through continuous volatility. It reports "considerable" pricing gains. The authors estimate 0DTE return and variance risk premia and report "preliminary evidence of near-instantaneous predictability". No premium sizes were on either page. The university article says the model also hedges 0DTEs better (no figures).

**Vilkov (2023, revised 2024), "0DTE Trading Rules."** SSRN 4641356. Working paper; the data is posted on OSF (7q86u) and meant to be updated. SECONDARY: [CXO Advisory](https://www.cxoadvisory.com/equity-options/0dte-strategy-outcomes) (20 Dec 2023) and [Hull Tactical commentary](https://hulltactical.com/2026/07/08/0dte-options-tiny-edge-huge-distribution/) (8 Jul 2026, PRACTITIONER). The SSRN page and third-party copies of the text refused access.
- **Data:** SPX 0DTE prices on a 30-minute grid, "partly interpolated", moneyness 0.98 to 1.02. September 2016 to May 2023 (the January 2024 version runs to 11 January 2024).
- **Rules:** static positions opened every day at 10:00 (main case), with 13:00 and 15:00 as checks, held to the 16:00 expiry. Single calls and puts, straddles, strangles, vertical spreads, ratio spreads and risk reversals.
- **Costs:** **not included**.
- **Results (from the summaries):**
  - "Simple unhedged 0DTE S&P 500 Index option strategies seldom paid off gross of costs."
  - The variance risk premium is "positive but tiny". A snippet of the paper text says it is statistically significant over 09/2016-05/2023 but small because the time to expiry is so short (UNVERIFIED wording).
  - Most median outcomes are negative.
  - Most average returns are not statistically significant.
  - Realized skewness of the index return "explains well" the realized profit and loss of most strategies.
- **Effect sizes and t-statistics:** not available to me.

**Almeida, Freire, Hizmeri (draft May 2025, first draft January 2024), "0DTE Asset Pricing."** Working paper; presented at WFA 2025 and EFA 2026 (seminar list on [Almeida's site](https://sites.google.com/view/caio-almeida)). Opened the [Liverpool seminar abstract](http://www.liverpool.ac.uk/redbrick/institute-for-financial-and-actuarial-mathematics/past-seminars/rodrigo-hizmeri/). ABSTRACT. The conference PDF did not render.
- **Results (abstract):**
  - Most of the intraday equity premium comes from market moves between -5% and 0%.
  - Investors demand high compensation for variance risk within the day, **mainly for upside risk**.
  - The variance risk premium predicts intraday market returns negatively, through its upside part.
  - 0DTE options violate stochastic-dominance bounds, and exploiting this is "highly profitable".
- **Not on the page:** the size of the premium, costs and the sample.
- **Relevance:** if this holds, the intraday premium sits more in 0DTE calls than in puts. Longer maturities show the opposite.

**Chong (2026 summary; SSRN 4933153), "Are 0DTE Options Mispriced?"** Working paper. Opened the [HKUST BizInsight summary](https://bm.hkust.edu.hk/bizinsight/2026/04/are-0dte-options-mispriced) (18 Apr 2026). Co-authors are not listed on the page. ABSTRACT-level.
- **Data:** 0DTE options, 2020-2024.
- **Method:** volatility-arbitrage strategies. The premise is that rare large moves may carry a premium while frequent small moves should not.
- **Result:** "large risk premia" are embedded in 0DTE prices. But transaction costs and estimation risk leave the strategies' Sharpe ratios "economically insignificant". The summary's conclusion: 0DTEs "are expensive but do not appear to be mispriced". No numbers were on the page.

**O'Donovan (2026), "0DTE Options and the Price of Tail Protection."** City University of Hong Kong working paper, online 27 May 2026. Opened the [CityU record](https://scholars.cityu.edu.hk/en/publications/0dte-options-and-the-price-of-tail-protection/). ABSTRACT.
- **Design:** a cross-tenor difference-in-differences around 16 May 2022, when Tuesday and Thursday SPX expiries were added.
- **Results:**
  - SPX put skew compressed across tenors, peaking at **72 bp at 30 days**. The decline sits in the put wing and is absent in placebo tests.
  - Customer net put buying rises within a week of expiry, **concentrated at 0-2 days**.
  - Gap risk limits the compression at the shortest tenor.
  - The cost of equity tail insurance fell by **$0.9-1.5 billion** over May 2022-June 2024.

**Dim, Eraker, Vilkov (2024), "0DTEs: Trading, Gamma Risk and Volatility Propagation."** SSRN 4692190, working paper. It is covered in the 11-28 note: high 0DTE gamma does not spread volatility. The [Oxford talk abstract](https://www.maths.ox.ac.uk/node/67396) (11 Apr 2024), opened again, says nothing about who profits or about the premium.

### A2. When in the day and the week the premium is earned

**Muravyev and Ni (2020), "Why Do Option Returns Change Sign from Day to Night?"** *Journal of Financial Economics* 136(1):219-238, doi 10.1016/j.jfineco.2018.12.006. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v136y2020i1p219-238.html). ABSTRACT.
- **Results:**
  - Delta-hedged S&P 500 index option returns average **-0.7% a day**.
  - Overnight (close to open) they average **-1%**. Intraday (open to close) they are **+0.3%**.
  - The same pattern holds for all maturities, all moneyness groups and equity options.
- **Mechanism:** option prices do not fully reflect that volatility is much higher during the trading day than overnight.
- **Sample:** not on the page.
- **After the sample:** a 2024 *Journal of Futures Markets* paper on Indian index options (Bhat, Pandey, Rao) re-tests the day-night split. I saw it only in a SNIPPET (UNVERIFIED) and do not know its result. I found no test that uses data after daily SPX expiries began (2022).

**Jones and Shemesh (2018), "Option Mispricing around Nontrading Periods."** *Journal of Finance* 73(2):861-900, doi 10.1111/jofi.12603. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/bla/jfinan/v73y2018i2p861-900.html) (ABSTRACT) and a [CXO summary](https://www.cxoadvisory.com/calendar-effects/weekend-effect-for-individual-stock-options/) of the 2010 working paper (SECONDARY).
- **Result:** option returns are significantly lower over non-trading periods, mostly weekends. The authors say risk cannot explain this; they attribute it to persistent mispricing.
- **Working-paper version (SECONDARY):** US equity options, January 1996 to June 2007, unhedged. Friday-to-Monday returns averaged **-0.62%**, while other days were positive. Returns used midpoints and "ignore trading frictions". The summary says "there is little evidence of a weekend effect in S&P 500 Index options".

**Coval and Shumway (2001), "Expected Option Returns."** *Journal of Finance* 56(3):983-1009, doi 10.1111/0022-1082.00352. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:983-1009). ABSTRACT. Zero-beta, at-the-money S&P 500 straddles lose **"approximately three percent per week"** for their buyers. The authors read this as a priced factor, such as systematic stochastic volatility. Snippets give weekly call and put returns, but I could not confirm them (UNVERIFIED).

**Dew-Becker, Giglio, Le, Rodriguez (2017), "The Price of Variance Risk."** *Journal of Financial Economics* 123(2):225-250, doi 10.1016/j.jfineco.2016.04.003. Peer-reviewed. Opened the [Penn State record](https://pure.psu.edu/en/publications/the-price-of-variance-risk/). ABSTRACT.
- **Result:** over 1996-2014 it was "costless on average to hedge news about future variance" (horizons of one quarter to 14 years). Only unexpected, transitory realized variance was significantly priced.
- **Working-paper snippet (UNVERIFIED):** only very short-term variance claims earn large negative Sharpe ratios.
- **Relevance:** the variance premium is concentrated at the front of the maturity curve.

**Andries, Eisenbach, Kahn, Schmalz, "The Term Structure of the Price of Variance Risk."** Federal Reserve Bank of New York Staff Report 736 (August 2015, revised January 2025). Opened the [NY Fed page](https://www.newyorkfed.org/research/staff_reports/sr736.html). ABSTRACT. A snippet says it was published in the *Review of Finance* in 2025 (UNVERIFIED).
- **Result:** the price of variance risk "decreases in absolute value with maturity" but stays significant up to nine months. Sharpe ratios of delta-neutral straddles agree. The curve slopes down in calm and stress alike. In stress, the "required compensation for variance risk increases" and the curve "steepens further".
- **Not on the page:** the shortest maturity used.

### A3. Costed tests of selling short-dated index options

**Wysocki and Ślepaczuk (2025), "Systematic index option-writing strategies with Black-Scholes-Merton and Variance-Gamma Models."** *Economic Modelling* 152, doi 10.1016/j.econmod.2025.107234. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/ecmode/v152y2025ics0264999325002299.html) and the [arXiv 2407.13908 full text](https://arxiv.org/html/2407.13908v1) (FULL, read in part).
- **Data:** SPXW options at 7 DTE, 1-minute bars with bid and ask from Cboe, 2018-2023.
- **Rules:** reopened at each expiry before the close and held to expiry. Strikes at the money or 2%, 5% or 10% out of the money. Sized by delta or by VIX rank. No take-profit or stop-loss.
- **Costs:** Interactive Brokers commissions. The text says orders execute "at the midpoint of the bid and ask prices". If so, the spread is undercharged (T0).
- **Results (annual return, maximum drawdown):**
  - Naked at-the-money straddle: -1.18%, 31.9%.
  - Naked 5% out-of-the-money strangle sized by delta: 10.27%, 18.9%.
  - Naked at-the-money put: 3.99%, 45.6%.
  - Naked at-the-money put sized by VIX rank: 6.57%, 13.0%.
  - Buy-and-hold S&P 500: 9.89%, 34.0%.
- **Limits:** many configurations were tested (a risk of false discovery), one six-year sample and no t-statistics. Only two naked configurations beat buy-and-hold on return.

**Wysocki (2025), "Sizing the Risk: Kelly, VIX, and Hybrid Approaches in Put-Writing on Index Options."** [arXiv 2508.16598](https://arxiv.org/html/2508.16598v1). Not peer-reviewed. FULL, read in part.
- **Data and rules:** SPXW puts at 0, 1, 3 and 5 DTE, 0-10% out of the money, 1-minute data. In-sample 2018-2023 and out-of-sample 2024. Interactive Brokers fees; entries cross half the spread. No exits other than expiry.
- **2024 results:** a Kelly-sized 1-DTE put 5% out of the money returned 17.24%, against 17.93% for Cboe's PUT index and 24.01% for buy-and-hold.
- **Limits:** dozens of configurations and one out-of-sample year. Low weight.

**PRACTITIONER, spintwig LLC (ORATS data, $1.32 per index contract, a slippage table, entries at 15:46 New York, held to expiry, short puts margined at 20% of notional, starting capital set with hindsight):**
- [Short SPX put, 7 DTE](https://spintwig.com/short-spx-put-7-dte-s1-signal-options-backtest) (published 27 Sep 2024; 2007-01-03 to 2024-07-31), 10 delta, opened daily:
  - Total gain 300% against SPY's 444%.
  - Return-to-volatility ratio (their "Sharpe") 1.27 against 0.64.
  - Maximum drawdown -20.05% against -50.79%.
  - About 41% of the premium kept.
- [Short SPX put, 45 DTE](https://spintwig.com/short-spx-put-45-dte-s1-signal-options-backtest) (published 16 Aug 2024; to 2024-06-30), 50 delta, opened daily:
  - Total gain 474% against 394%.
  - Ratio 0.57 against 0.61.
  - Maximum drawdown -65.03%.
- The two tests use different strikes, so they are not a clean maturity comparison.

**PRACTITIONER, live record, n = 1.** Early Retirement Now (Karsten), ["Options Trading Series Part 13: Year 2024 Review"](https://earlyretirementnow.com/2025/01/14/options-trading-series-part-13-year-2024-review/) (14 Jan 2025). Real money at Interactive Brokers, net of all costs.
- **Trades:** mostly 1-DTE SPX puts sold near the close (median about 5.3% out of the money, median premium $0.10). Also 0DTE puts and calls sold at the open.
- **2024 results:**
  - About $95,900 net from $124,000 gross premium (77.3% kept).
  - Overnight puts brought about two-thirds of earnings.
  - 0DTE puts kept 32.2% of their premium.
  - 19 loss events.
- **Bad days:**
  - On 5 August 2024 the open erased "about four to five months" of income. He held, and the position recovered by the close.
  - On 18 December 2024 his stop orders were hit after a late FOMC drop.
- **Limits:** one survivor's account.

**PRACTITIONER, Option Alpha, ["0DTE options strategy performance"](https://optionalpha.com/blog/0dte-options-strategy-performance)** (Aug 2023, updated Feb 2025).
- **Data:** about 230,000 0DTE trades by platform users since September 2021. SPY was 81% of trades.
- **Results:** 49.64% of traders were profitable. Profitable trades were typically entered around 10:15 New York. Monday was the best day.
- **Limits:** costs are not discussed, and the trades are a selected group.

### A4. Who is on the other side, and SPY specifically

- **Cboe, Mandy Xu, ["0DTEs Decoded"](https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact)** (2 May 2025), PRACTITIONER (exchange).
  - SPX 0DTE volume is almost 2 million contracts a day. Retail is 50-60% of it; that share fell from 57% to 47% in the April 2025 spike.
  - Customer activity is "extremely balanced".
  - Over 95% of 0DTE trades are limited-risk, and only 4% are naked short options.
  - Market-maker net gamma is "de minimis", at most about 0.2% of SPX daily liquidity.
- **Fu, Li, Musto, Pearson (2025), "Hope at a Reasonable Price: Customer Use of Limit Orders in the 0DTE Market."** SEC DERA working paper.
  - The [DERA list](https://www.sec.gov/about/divisions-offices/division-economic-risk-analysis/working-papers) (opened) confirms the title and an April 2025 date.
  - Authors, the 14 March 2025 date and the finding come from a SNIPPET (UNVERIFIED): a large share of SPXW 0DTE volume is customers' non-marketable limit orders, which "execute at low cost". The PDF is encrypted.
- **SPY expiries.** Per a [MIAX alert](https://miaxglobal.com/alert/2022/11/14/miax-exchange-group-options-markets-listing-tuesday-and-thursday-weekly-1) (14 Nov 2022), Tuesday SPY and QQQ expiries were listed on 14 November 2022 (first expiry Tuesday 15 November), and Thursday listings were expected on 16 November (first expiry 17 November). Both were subject to approval. With the existing Monday, Wednesday and Friday expiries, SPY has expired every weekday since. IWM's Tuesday and Thursday expiries came later; a 2024 SEC filing changed them from 0 to 2 (SNIPPET).
- **No opened academic paper prices short-dated SPY options.** Elms (2026, in the 11-29 note) uses SPY, but for pinning, not premium.

### A5. Funds launched to capture the 0DTE premium

- **Roundhill XDTE** (S&P 500 0DTE covered calls: long deep in-the-money calls, short 0DTE out-of-the-money calls).
  - Launched 7 March 2024. Expense ratio 0.97%; assets $290 million.
  - Total return 8.82% over the year to 4 December 2026 ([stockanalysis.com](https://stockanalysis.com/etf/xdte/), PRACTITIONER data).
- **Defiance WDTE** (launched 18 September 2023 as JEPY, selling 0DTE puts; ticker changed in September 2024).
  - Expense ratio 1.03%; assets $66 million.
  - Total return 8.46% over the same year ([stockanalysis.com](https://stockanalysis.com/etf/wdte/)).
- **SPY:** 7.61% over the same year ([stockanalysis.com](https://stockanalysis.com/etf/spy/)).
- **Reading:** one year only and not risk-adjusted. Neither fund has closed. Commentary I saw only in search results warns of NAV erosion in strong markets (UNVERIFIED).

### Part A, plain answers

- **Premium per day, short against monthly.** Per unit of time the premium is larger at short maturities (Dew-Becker et al., Andries et al., Coval-Shumway). Inside the 0DTE trading day it is small and contested (Vilkov against Almeida et al.). Before 2022 it accrued overnight rather than intraday (Muravyev-Ni). Costs per day of exposure are higher for short options, because the spread is paid each cycle on a smaller premium (T0).
- **Tails.** Fat, path-dependent, and driven by the day's skewness (Vilkov). Drawdowns of 13% to 65% appear in the costed backtests above.
- **Time of entry.**
  - The studies enter at 10:00 (Vilkov's main case, with 13:00 and 15:00 checks), before the close (Wysocki-Ślepaczuk, spintwig at 15:46), at the open (ERN's 0DTE trades) or around 10:15 (Option Alpha's profitable users).
  - No opened study compares net results across entry times.
  - The only evidence on time of day for the premium is Muravyev-Ni's overnight-against-intraday split.
- **What costs take.** For sellers: Chong finds costs erase the 0DTE premium's Sharpe; Wysocki-Ślepaczuk's weekly selling roughly matched buy-and-hold; spintwig's costed hold-to-expiry tests stayed positive. For buyers, see Part B.
- **SPY.** No academic pricing evidence; only practitioner tests and the expiry calendar.

---

## Part B. Option buying by individuals

**Bryzgalova, Pavlova, Sikorskaya (2023), "Retail Trading in Options and the Rise of the Big Three Wholesalers."** *Journal of Finance* 78(6):3465-3514, doi 10.1111/jofi.13285. Peer-reviewed. Opened the [LBS record](https://lbsresearch.london.edu/id/eprint/2827) and the [IDEAS record](https://ideas.repec.org/p/cpr/ceprdp/17688.html) (CEPR DP 17688). ABSTRACT. Loss figures from the press (SECONDARY).
- **Data:** new flags in transaction data that mark wholesaler trades (an OPRA requirement since November 2019).
- **Results (abstract):**
  - Retail exceeded 60% of US option volume.
  - About 90% of PFOF came from three wholesalers.
  - Retail investors "prefer cheaper, weekly options with average bid-ask spread of 12.6%, and lose money on average". Drafts said 12.3%.
- **Loss size (press, working-paper version):** [FA Magazine / Bloomberg](https://www.fa-mag.com/news/mom-and-pop-investors-took-a-billion-dollar-bath-trading-options-during-the-pandemic-67571.html?section=43) (27 Apr 2022) reports retail losses of **$1.14 billion from November 2019 to June 2021, assuming a 10-day holding period**. "Trading costs ate up an additional $4.13 billion." The [LBS release](https://london.edu/news/amateur-investors-lost-big-during-pandemic-2034) (10 May 2022) says "more than US$1 billion".
- **T0 arithmetic:** costs are about 78% of the roughly $5.3 billion total. The published version's numbers may differ.

**de Silva, So, Smith (2026), "Losing Is Optional: Retail Option Trading and Expected Announcement Volatility."** *Review of Finance* 30(2):489-535, doi 10.1093/rof/rfaf052 (online 24 Oct 2025). Peer-reviewed. Opened the [Oxford Academic full text](https://academic.oup.com/rof/article-lookup/doi/10.1093/rof/rfaf052). FULL, read in part.
- **Data:** Nasdaq NOTO and PHLX PHOTO end-of-day files. "Non-professional customer" trades stand in for retail. January 2010 to February 2021, 32,758 earnings announcements.
- **Measurement:** straddle returns from OptionMetrics closing midpoints. Spread costs added as half-spreads, with sensitivity to the price improvement assumed (20% to 100%).
- **Results:**
  - Retail loses **5-9%** of option investments around earnings on average, and **10-14%** for high expected-volatility announcements. That is about $3 billion in total.
  - Straddles underperform by about 11% on high- against low-expected-volatility announcement days (t about 19.5). They underperform a further 9% over the next two weeks (t about 8.3).
  - Around high expected-volatility announcements, the cumulative retail return is about **-7% before costs and -12% after** (Table 10). Retail loses about 61 bp a day over 11 days (t = -3.32).
  - In the bottom four quintiles, a pre-cost gain of about 1% becomes "a cumulative 6 percent loss" after costs.
  - Typical retail half-spreads are about 8% of the midpoint (9% in the top quintile).
  - Retail positions take about 10 days to unwind, and losses on the announcement day make holding longer.
- **Limits:** single-stock options around earnings, not index options. The retail proxy is imperfect.

**Beckmeyer, Branger, Gayda (2023), "Retail Traders Love 0DTE Options... But Should They?"** SSRN 4404704. Working paper; a FoFI 2024 conference copy exists, but its PDF did not render. SECONDARY: [Swedroe in WealthManagement](https://www.wealthmanagement.com/equities/retail-investors-are-in-love-with-same-day-options) (23 May 2023) and [CXO Advisory](https://www.cxoadvisory.com/individual-investing/retail-0dte-option-trader-performance).
- **Data:** Cboe S&P 500 index option trades with trader-type codes, January 2021 to February 2023.
- **Who trades:** retail is above 6% of 0DTE volume, and about 75% of retail S&P 500 option trades are 0DTE. 72.2% of retail orders were for a single contract. Retail bought more than it sold.
- **Losses:**
  - More than $70 million in total over about two years.
  - Average daily retail loss of $184,000 over the full sample, rising to $358,000 after 16 May 2022.
  - About **60% of daily losses came from transaction costs**, and about 60% from puts.
- **Effective spreads:** retail paid 6.1% (calls) and 4.9% (puts), against 13.1% and 10.1% for non-retail.
- **Returns on premium:** retail long positions lost 53% (61% since May 2022); short positions earned 48% (56%). A SNIPPET of the abstract adds that losses occur "despite lower effective spreads from the price improvement mechanism" (UNVERIFIED wording).

**Bogousslavsky and Muravyev, "An Anatomy of Retail Option Trading."** Working paper (SSRN 4682388, January 2024; 2025 conference versions). Opened the [HKU abstract](https://hkubs.hku.hk/event/an-anatomy-of-retail-option-trading) (ABSTRACT) and a [CXO summary](https://www.cxoadvisory.com/individual-investing/actual-retail-option-trading-returns) (SECONDARY). Two PDFs did not render.
- **Abstract:**
  - The first trader-level study of modern retail option trading, covering $15 billion of retail trades.
  - Options are "over one-third" of trades, concentrated in a few underlyings, especially the S&P 500. Short-term purchases dominate.
  - Option trades "incur relatively small losses despite wide bid-ask spreads".
  - Retail investors use options to reach high-priced underlyings, with "limited evidence" of leverage- or skew-seeking.
  - The average investor is "relatively sophisticated".
- **CXO numbers:** a trading-journal service whose users link their brokerage accounts. 5,182 traders, 2.1 million trades, about $20 billion, January 2020 to December 2022. Option trades average **-0.8%**; uncovered option sales average **+21%**. Whether these are gross or net of costs is not stated.
- **SNIPPET (UNVERIFIED):** 0DTE trades lose 4.71% relative to other option trades (t = -10.09), while non-0DTE trades earn 0.19% (insignificant). The result is weaker with controls.
- **Limits:** self-selected users of a performance-tracking tool.

**Ernst and Spatt (2022), "Payment for Order Flow and Asset Choice."** NBER Working Paper 29883 (March 2022, revised May 2022); no journal listed. Opened the [NBER page](https://www.nber.org/papers/w29883). ABSTRACT.
- PFOF is small in stocks and large in single-name equity options.
- Retail option traders get less price improvement and worse prices from market makers that pay PFOF.
- Option routing is "comparatively worse" than stock routing, which may give brokers a reason to steer customers into options.
- No numbers in the abstract.

**Bauer, Cosemans, Eichholtz (2009), "Option Trading and Individual Investor Performance."** *Journal of Banking & Finance* 33(4):731-746. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jbfina/v33y2009i4p731-746.html). ABSTRACT.
- Most investors incur substantial losses on options, much larger than on stocks.
- The causes are poor market timing (overreacting to past market returns) and high trading costs.
- Gambling and entertainment are the main motives. Performance persists.
- A SNIPPET gives 68,146 Dutch investors, January 2000 to March 2006 (UNVERIFIED).

**Han, Lee, Liu (2009), "Investor Trading Behavior and Performances: Evidence from Taiwan Stock Index Options."** SSRN 1343270, working paper (I did not check whether it was later published). SECONDARY: [CXO](https://www.cxoadvisory.com/individual-investing/actual-index-options-trading-results).
- **Data:** all Taiwan index option trades, 2002-2005, including 238,303 individuals.
- **Results:**
  - Individuals' average net return per trade was **-3.4%**, and about 27% were profitable overall.
  - Foreign institutions averaged +14.3% per trade.
  - Individuals made money on average only with short puts.
- How costs entered is not stated.

**Indian regulator data (SEBI).**
- [Press release 37/2024](https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html) (23 Sep 2024; headline opened): 93% of individual equity derivatives traders lost money in FY22-FY24. Aggregate losses exceeded ₹1.8 lakh crore.
- [Business Today](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14) (14 Nov 2026), SECONDARY. The headline figures come from a commentator citing SEBI:
  - 87.7% of individual traders lost money in FY26, totalling ₹91,685 crore.
  - 65.6% of traders active through FY22-FY26 lost money every year.
  - 0.5% were profitable in all five years.
- SNIPPETS (UNVERIFIED): options were 92% of individuals' losses in FY26, and losses are net of transaction costs.
- **Limits:** a different market, with weekly index options and very small contracts.
- A related AEA 2026 paper, Agarwal, Ghosh, Prabhala, Zhao, "Animal Spirits on Steroids: Evidence from Retail Options Trading in India" (24 Nov 2025), uses weekly expiries on one index but not another as a natural experiment. SNIPPET only (UNVERIFIED).

### Part B, plain answer

- **Yes. Short-term option buying by individuals loses on average.** This holds in every sample I opened, across 2000-2026 and four countries.
- **How much:**
  - 5-14% of the money invested around earnings (de Silva et al.).
  - 53-61% of premium on retail long 0DTE positions (Beckmeyer et al., SECONDARY).
  - About $1.1 billion before costs and about $5.3 billion with costs over 20 months for US retail as a whole (Bryzgalova et al., via the press).
  - -3.4% net per trade in Taiwan.
- **Costs against premium:**
  - Costs are about 60% of the 0DTE loss (Beckmeyer et al.) and about 78% of the total in Bryzgalova et al.'s press numbers (T0).
  - Around high-volatility earnings they are about 40%: 7% of the 12% loss (T0 from de Silva et al.). Around other earnings, costs are the whole loss.
  - So overpaying for the option is real, but the spread is usually the bigger part.
- **The milder result.** Bogousslavsky-Muravyev find small average losses among sophisticated journal users. Even there, 0DTE trades did much worse (SNIPPET).

---

## Part C. Exit rules for options

### C1. Stop-loss theory and tests outside options

**Kaminski and Lo (2014), "When Do Stop-Loss Rules Stop Losses?"** *Journal of Financial Markets* 18:234-254, doi 10.1016/j.finmar.2013.07.001. Peer-reviewed. Opened the [MIT DSpace record](https://dspace.mit.edu/handle/1721.1/114876?show=full) and the [IDEAS record](https://ideas.repec.org/p/hhs/sifrwp/0063.html) of the 2008 working paper. ABSTRACT (the full-text PDF returned "too many requests").
- **Theory:** under a random walk, "simple 0/1 stop-loss rules always decrease a strategy's expected return". With momentum they can add value.
- **Working-paper test:** a US stock buy-and-hold switched into long-term government bonds after losses, monthly, January 1950 to December 2004. "Certain stop-loss rules add 50 to 100 basis points per month" during stop-out periods.
- **Journal version:** daily index futures data. At longer sampling intervals some rules raise expected return while sharply cutting volatility.
- **Costs and t-statistics:** not on the pages.
- **Relevance:** the asset studied is a long stock position. A short option's losses grow faster as the price nears the strike (gamma), and implied volatility jumps when they do. No options test is in the paper.

**Lo and Remorov (2017), "Stop-Loss Strategies with Serial Correlation, Regime Switching, and Transaction Costs."** *Journal of Financial Markets* 34:1-15, doi 10.1016/j.finmar.2017.02.003. Peer-reviewed. The journal details come from a catalog SNIPPET; the DOI resolves to an Elsevier PII for that journal. The November 2015 working paper was read through a [CXO summary](https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth) (SECONDARY).
- **Data:** daily returns of US stocks, 1964-2014. Stops at 0% to -6% daily and 0% to -14% over 10 days. A 0.2% cost (the average half-spread in 2013-2014).
- **Results:**
  - Tight stops "significantly lower returns" against buy-and-hold, mainly because of trading costs. Wide 10-day stops do about as well on a risk-adjusted basis.
  - Executing one day late works marginally better in most settings, and much better for tight stops, "because of return reversion during the one-day delay".
  - Stock return autocorrelations were positive in the first half of the sample and significantly negative in the second.
  - Wide stops help for assets that switch between calm bull and volatile bear regimes, when switches are rare. Downside risk falls, but "not substantially" (catalog snippet).

### C2. Tests of early management on short options

**Wang, Ślepaczuk, Sakowski (2026), "MLP-Initialized Reinforcement Learning for Exit Timing in SPX Short-Straddle Portfolios."** [arXiv 2610.13126](https://arxiv.org/abs/2610.13126) (v1 9 Oct 2026, v2 7 Nov 2026). Not peer-reviewed. FULL (HTML, read in part). This is the only independent costed test of fixed exits on short index options I found.
- **Data:** Cboe SPX quotes every 30 minutes, 2016-2026. At-the-money straddles opened at about 20 trading days to expiry.
- **Costs:** sold at the combined bid, bought back at the combined ask, $1.50 per contract. A minimum hold of about two days.
- **Out of sample:** 2 January 2024 to 5 June 2026 (Table 3).

| Exit rule | Cumulative return | Sharpe | Max drawdown | Trades |
|---|---|---|---|---|
| Hold to expiry | 11.56% | 0.441 | 12.82% | 425 |
| Exit after about 5 days | -2.12% | -0.150 | 9.78% | 479 |
| Take profit at 25% of premium or stop at a 50% loss (buy back at 1.5x) | 1.91% | 0.144 | 10.45% | 477 |
| Either trigger, combined rule | 1.15% | 0.133 | 6.52% | 495 |

- **Authors:** "The three mechanical exits fail to improve its return profile." The paper cites Kaminski-Lo: stop effectiveness depends "on return dynamics, persistence, and transaction costs".
- The paper's machine-learning exit claims better results, but it is trained on hindsight-optimal labels. I do not evaluate it.
- **Limits:** about 2.4 years out of sample, one structure and one set of thresholds. It does not test take-profit alone.

**PRACTITIONER, tastylive (vendor research; no costs disclosed in any page I opened).**
- **["Our 3 Favorite Strangle Studies"](https://www.tastylive.com/news-insights/our-3-favorite-strangle-studies)** (23 Mar 2015).
  - Design: SPY, GLD, EWW, TLT and IWM over five years; more than 300 one-standard-deviation strangles at 45 DTE.
  - Result: 50% management against holding showed "strong support for both managing winners and selling premium in high IV". No numbers.
- **Josh Fabian, ["Why manage at 50% not 25%"](https://www.tastylive.com/news-insights/why-manage-at-50-not-25-for-short-strangles)** (23 Sep 2016).
  - Design: SPY 1-SD strangles at 45 DTE since 2005.
  - Success rates: 95% (close at 25%), 90% (at 50%) and 82% (hold to expiry).
  - Profit per day was about 77% higher at 50% than at 25%. Average time in trade was 23.5 against 13.5 days.
- **Kai Zeng, ["How capital allocation impacts volatility"](https://www.tastylive.com/news-insights/How-Capital-Allocation-Impacts-Volatility)** (1 Jul 2024).
  - Design: SPY 45-DTE strangles: hold, 50%, or 21 DTE.
  - Result: "exiting at 21 DTE generated the highest return and the lowest volatility". The 50% rule "does not control volatility as effectively". No period, trade count or costs given.
- **SNIPPETS (UNVERIFIED):**
  - Holding earned more per trade, while 50% earned more per day.
  - Managing at 21 DTE removed 67% of outlier losses (2018).
  - A 1-SD strangle takes 22 days on average to reach 50%.

**PRACTITIONER, independent blogs and vendors.**
- **SteadyOptions, Jesse Blom, ["Does 'managing winners' add value to short strangles?"](https://steadyoptions.com/articles/does-%E2%80%9Cmanaging-winners%E2%80%9D-add-value-to-short-strangles-r618)** (page dated 27 Jun 2022; data to May 2020).
  - Design: SPX 16-delta strangles, end-of-day data, 2001 to May 2020, **no commissions or slippage**.
  - Managed (45 DTE, exit at 50% or 21 DTE): annual return 4.44%, volatility 8.62%, Sharpe 0.52.
  - Unmanaged (30 DTE, exit at 5 DTE): 5.46%, 8.19%, 0.67.
  - The author: "it's unclear whether active management adds or subtracts from expected returns".
- **Option Alpha, ["Stop-loss strategies for options"](https://optionalpha.com/stop-loss-option-strategies-21775.html)** (24 Oct 2016, updated 14 Sep 2022).
  - Design: SPY short strangles in five configurations. The period and costs are not stated.
  - Stops lowered total return in all five; for example, 6,349% fell to 4,420% with a 3x stop.
  - Stops lowered the win rate in all five.
  - Maximum drawdown was lower in four and higher in one (14.8% rising to 23.69%).
  - Their summary: "average in annual return was 87% higher" without stops.
- **spintwig, ["SPY Wheel 45 DTE"](https://spintwig.com/spy-wheel-45-dte-options-backtest)** (28 Jun 2024).
  - Design: 3 Jan 2007 to 31 Mar 2024; ORATS data; $1.00 per contract; a slippage table; entries at 15:46; margin at 20%.
  - Holding to expiry earned 5.5-7.4% a year across strikes from 5 to 50 delta.
  - Closing at "50% or 21 DTE" earned 4.52% at 5 delta and was negative at 10 and 16 delta. At 30 and 50 delta the account went negative. Drawdowns were much deeper.
  - SPY earned 9.96% a year.
  - Results this extreme suggest the leverage and re-entry assumptions drive them; I could not see the methodology page (T0 caution).
- **projectfinance strangle-management studies** (11-year SPY test). SNIPPETS only; the site did not resolve. Reported: the best success rate came from a 25% target with a 100% stop, and almost half of strangles touched a 50% stop. UNVERIFIED.
- **Option Alpha 0DTE users** (Part A): "Smaller profit targets and stop losses played a major role in successful trades". This is selected from the profitable subset, with no costs.

### C3. Mechanisms: the case for and against managing short options early

- **Against stops: selling insurance back when it is dearest.**
  - After a loss, implied volatility is usually up, so the buy-back price includes a rich premium (T0).
  - Andries et al. find the compensation for variance risk is higher in stress.
  - Lo-Remorov find reversion after stop triggers: a one-day delay helped.
  - Spreads are paid at exit as well, and spreads are likely widest in stress (T0; S3's topic).
  - Gaps jump past stop levels. ERN's 5 August 2024 open erased months of income before any intraday stop could act; holding recovered it. On 18 December 2024 his stops were hit.
- **For stops: volatility clustering and a premium that does not keep up.**
  - Volatile days tend to follow volatile days (T0 background; not re-sourced here). After a loss, the risk of further loss is higher.
  - Cheng finds the VIX futures premium "fall[s] or stay[s] flat when ex ante measures of risk rise". Hedging demand and dealer exposure fall together.
  - A search summary (SNIPPET, UNVERIFIED) says that cutting short-VIX exposure when the estimated premium turns negative improved Sharpe ratios.
  - Kaminski-Lo: stops add value exactly when losses predict more losses (momentum).
- **The equity analogue fails out of sample.** Scaling exposure down when volatility is high (Moreira and Muir 2017, *JF* 72(4):1611-1644; bibliographic record only, [IDEAS](https://ideas.repec.org/a/bla/jfinan/v72y2017i4p1611-1644.html)) did not beat unmanaged portfolios in real-time tests across 103 equity strategies (Cederburg, O'Doherty, Wang, Yan 2020, *JFE* 138(1):95-117, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html), ABSTRACT).
- **Take-profit and time exits.**
  - Closing at 50% of the credit or at 21 DTE removes the highest-gamma weeks. But per unit of time, the premium is largest near expiry (Dew-Becker et al., Andries et al.). An early exit gives up the part of the trade where the premium per day is largest (T0 synthesis).
  - Vendor studies favour 50% on profit per day. That metric rises partly because capital is recycled into more trades, which also means more spreads and more total exposure (T0).
- **Rolling.** I found no independent or peer-reviewed test of rolling short options.

### Part C, plain answer

- **No independent evidence supports managing options early as a source of return.**
- No peer-reviewed paper tests take-profit or stop rules on options.
- The independent, costed tests I found (one preprint and one blog) show that fixed take-profit, stop and early time exits **lowered** returns against holding to expiry. Some tests show smaller drawdowns or less volatility at that cost.
- The support for 50% take-profits and 21-DTE exits is vendor research that does not state costs.
- Theory says a stop raises expected return only if losses predict further losses, and on option prices that question is contested (Andries et al. against Cheng).

---

## Verdicts

| Family | Verdict | One line of reasoning |
|---|---|---|
| A1. Selling weekly or 1-DTE index options, held to expiry, after costs | **WEAKENED** | The premium per unit of time is largest at short maturities (peer-reviewed). But the one peer-reviewed costed weekly test roughly matched buy-and-hold with 13-46% drawdowns, and SPX put skew compressed after 2022. |
| A2. Selling 0DTE options within the day (enter in the morning, hold to the close) | **CONTESTED** | Tiny premium with static rules that seldom pay even before costs (Vilkov), and large premia not exploitable after costs (Chong). Against these: high, mostly upside, compensation and profitable dominance violations (Almeida et al.). |
| A3. The premium accrues overnight (and over weekends in single-stock options) | **ALIVE** | Peer-reviewed for S&P 500 options across all maturities (Muravyev-Ni), and consistent with one live record (ERN). But no opened test uses data after daily expiries began, and the weekend effect is weak in S&P 500 index options. |
| B. Short-term option buying by individuals loses on average | **ALIVE** | Every opened sample from 2000 to 2026, in four countries, shows losses. Costs are roughly 40-80% of the loss depending on the measure. |
| C1. Take-profit at a share of the credit, as a source of return | **CONTESTED** | No peer-reviewed test, and no clean costed test of take-profit alone. Costed combined-rule tests lowered returns. Vendor studies favour it on profit per day, without stated costs. |
| C2. Stop-loss at a multiple of the credit, as a source of return | **DEAD** | Theory needs momentum. Costed stops lowered returns in stocks (Lo-Remorov), SPX straddles (Wang et al.) and every practitioner strangle test opened. As a drawdown control it is CONTESTED: lower in four of five vendor tests, higher in one. |
| C3. Time exit (for example 21 DTE) | **CONTESTED** | Vendor (no costs): best return and lowest volatility. Independent, no costs: a 50%-or-21-DTE rule lagged a 5-DTE exit. Costed SPY wheel: the 50%-or-21-DTE rule lowered returns. |
| C4. Rolling | **No verdict** | No independent or peer-reviewed test found. |

## State variables the literature names

- **Strengthen the seller's premium:**
  - A wide gap between implied and realized volatility.
  - Holding over the night (Muravyev-Ni) and, in single-stock options, over weekends (Jones-Shemesh).
  - Short maturity (Dew-Becker et al., Andries et al.).
  - Stress, per Andries et al. (compensation rises), against Cheng (the VIX premium falls when risk rises).
  - The VIX term-structure slope predicts variance-swap, VIX-futures and straddle returns (Johnson 2017, *JFQA* 52(6):2461-2490, [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i06p2461-2490_00.html), ABSTRACT; the sign is not on the page).
- **Weaken the seller's premium:**
  - Compressed put skew since daily expiries (O'Donovan).
  - Intraday-only exposure (Muravyev-Ni).
  - The day's realized skewness (Vilkov).
  - Upside rather than downside variance inside the day (Almeida et al.).
  - Wide spreads relative to a small premium (Chong, Lesson D06).
- **Make buyers' losses larger:**
  - Wide spreads on weeklies (Bryzgalova et al.).
  - High expected event volatility and holding after the event (de Silva et al.).
  - 0DTE puts (Beckmeyer et al.).
  - PFOF routing (Ernst-Spatt).
  - Less experienced or gambling-motivated traders (Bauer et al.).
  - Repeated losers persisting (SEBI).
- **Decide whether a stop helps:**
  - Serial correlation of returns (Kaminski-Lo; it turned negative after the 1990s in Lo-Remorov's stocks).
  - Transaction costs and stop width (Lo-Remorov).
  - Calm-bull and volatile-bear regimes with rare switches (Lo-Remorov).
  - Execution delay (Lo-Remorov).
  - Overnight gap risk (ERN).

## Conflicting findings

- **Size of the 0DTE intraday premium:** tiny (Vilkov), large but not exploitable after costs (Chong), high and mostly upside (Almeida et al.). Before 0DTE, intraday delta-hedged returns favoured buyers (Muravyev-Ni).
- **Who sits on which side of 0DTE:** retail net buyers (Beckmeyer et al., 2021-2023); customer flow "extremely balanced" and mostly limited-risk (Cboe, 2025); customers net put buyers at 0-2 days (O'Donovan).
- **Retail share of 0DTE:** above 6% of volume (Beckmeyer et al., 2021-2023) against 50-60% (Cboe, 2025). The definitions and periods differ.
- **Size of retail option losses:** large (Bryzgalova et al., Beckmeyer et al., de Silva et al.) against small for sophisticated journal users (Bogousslavsky-Muravyev).
- **Costs' share of buyers' losses:** about 60% (Beckmeyer et al.), about 78% (Bryzgalova et al. press numbers, T0), about 40% around high-volatility earnings and the whole loss around other earnings (de Silva et al., T0).
- **Premium in stress:** rises (Andries et al.) against falls or flat (Cheng, VIX futures).
- **Early management:** vendor studies (tastylive) favour 50% and 21-DTE exits; independent tests (Wang et al., spintwig, SteadyOptions) find lower or no better returns.
- **Weekly spread in Bryzgalova et al.:** 12.6% (published) against 12.3% (drafts).

## The owner's short-hold preference against the evidence (facts)

- **If the short hold is a bought option** sold "when there's a profit, or when the loss is only going to get worse": buying short-dated options loses on average, and costs are most of the loss (Part B). Exiting promptly after a catalyst avoids a predictable decay loss (de Silva et al.), but no study shows exits turn buying into a gain.
- **If the short hold is a sold option:** the premium exists and is largest per unit of time at short maturities. It is thin and contested inside the 0DTE day, and before 2022 it accrued overnight (Part A).
- **Early exits** (take-profit at a share of the credit, stops at a multiple of it) have no independent support as a source of return, and the costed tests show they cut return (Part C).
- **The short-hold structure with the most support** in what I opened is a short expiry held to expiry, with the hold spanning a night. The hold is short because the expiry is short, not because of an early exit. This is a reading of the evidence, not a parameter choice.

## Could not verify (open these before relying on them)

- **Beckmeyer et al. at the source:** every number is from two summaries. The SSRN page is blocked, and the FoFI 2024 PDF (`webfetch-1796446106606-6lw2is.pdf`) did not render.
- **Vilkov's numbers:** means, medians, tails and t-statistics. Only summaries were read. Third-party copies (studylib, collegesidekick) refused, and OSF showed no text.
- **Almeida et al.:** premium sizes, costs and sample (PDF `webfetch-1796445512155-lzaimb.pdf` did not render).
- **Bandi et al.:** premium estimates.
- **Chong:** co-authors and numbers.
- **Bogousslavsky-Muravyev:** whether -0.8% is gross or net, the 0DTE -4.71% (t -10.09), and the holding periods (PDFs `webfetch-1796446108270-4jbo5m.pdf` and `webfetch-1796446307058-d06rnk.pdf` did not render).
- **Bryzgalova et al.:** the published version's loss figures. The $1.14 billion and $4.13 billion are from the 2022 press.
- **Fu, Li, Musto, Pearson:** authors and findings (encrypted PDF `webfetch-1796445936675-w1t9yh.pdf`).
- **Agarwal et al. (India) and SEBI FY25 and FY26 details:** snippets and secondary reports only (SEBI PDF `webfetch-1796446342099-4w8wf6.pdf` did not render).
- **Coval-Shumway** call and put weekly returns and sample; **Muravyev-Ni** sample; **Dew-Becker et al.** short-maturity Sharpe figure; **Andries et al.** journal status and shortest maturity; the **Johnson (2017)** sign.
- **Lo-Remorov** journal details (catalog snippet; DOI redirect only).
- **tastylive** episode results (episode pages redirect to show indexes); **projectfinance** (domain did not resolve); **spintwig's** slippage methodology.
- **IWM's** Tuesday and Thursday expiry start date.
- All unrendered PDFs are saved under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/6e5cf33d-43ab-49aa-a66e-259d5d004a71/tool-results/`. That folder also holds `webfetch-1796445509907-1zjn61.pdf` (the AEA 2026 India paper), `webfetch-1796445637964-8z37i3.pdf` (an NBER conference copy, probably Bryzgalova et al.), `webfetch-1796446245199-pdxdtk.pdf` (an AFA copy of de Silva et al.) and `webfetch-1796446493199-3w6s6a.pdf` (an NYU Stern student paper on short-dated SPY, QQQ and IWM volume).

## Sources opened

Peer-reviewed or official working papers:
- Andersen, Fusari, Todorov: https://www.nber.org/papers/w21491
- Bandi, Fusari, Renò: http://www.liverpool.ac.uk/redbrick/management/conferences-and-events/0dte-option-pricing-seminar/ ; https://carey.jhu.edu/articles/risk-reward-insights-0dte-option-trading
- Almeida, Freire, Hizmeri: http://www.liverpool.ac.uk/redbrick/institute-for-financial-and-actuarial-mathematics/past-seminars/rodrigo-hizmeri/ ; https://sites.google.com/view/caio-almeida
- Chong: https://bm.hkust.edu.hk/bizinsight/2026/04/are-0dte-options-mispriced ; https://bm.hkust.edu.hk/faculty/chong-carsten
- O'Donovan: https://scholars.cityu.edu.hk/en/publications/0dte-options-and-the-price-of-tail-protection/
- Dim, Eraker, Vilkov (talk): https://www.maths.ox.ac.uk/node/67396
- Muravyev, Ni: https://ideas.repec.org/a/eee/jfinec/v136y2020i1p219-238.html
- Jones, Shemesh: https://ideas.repec.org/a/bla/jfinan/v73y2018i2p861-900.html
- Coval, Shumway: https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:983-1009
- Dew-Becker et al.: https://pure.psu.edu/en/publications/the-price-of-variance-risk/
- Andries et al.: https://www.newyorkfed.org/research/staff_reports/sr736.html
- Wysocki, Ślepaczuk: https://ideas.repec.org/a/eee/ecmode/v152y2025ics0264999325002299.html ; https://arxiv.org/html/2407.13908v1
- Wysocki: https://arxiv.org/html/2508.16598v1
- Bryzgalova, Pavlova, Sikorskaya: https://lbsresearch.london.edu/id/eprint/2827 ; https://ideas.repec.org/p/cpr/ceprdp/17688.html ; https://london.edu/news/amateur-investors-lost-big-during-pandemic-2034
- de Silva, So, Smith: https://academic.oup.com/rof/article-lookup/doi/10.1093/rof/rfaf052 ; https://www.gsb.stanford.edu/faculty-research/publications/losing-optional-retail-option-trading-expected-announcement
- Bogousslavsky, Muravyev: https://hkubs.hku.hk/event/an-anatomy-of-retail-option-trading
- Ernst, Spatt: https://www.nber.org/papers/w29883
- Bauer, Cosemans, Eichholtz: https://ideas.repec.org/a/eee/jbfina/v33y2009i4p731-746.html
- Kaminski, Lo: https://dspace.mit.edu/handle/1721.1/114876?show=full ; https://ideas.repec.org/p/hhs/sifrwp/0063.html
- Wang, Ślepaczuk, Sakowski: https://arxiv.org/abs/2610.13126 ; https://arxiv.org/html/2610.13126v2
- Cheng: https://ideas.repec.org/a/oup/rfinst/v32y2019i1p180-227..html
- Johnson: https://ideas.repec.org/a/cup/jfinqa/v52y2017i06p2461-2490_00.html
- Moreira, Muir (record only): https://ideas.repec.org/a/bla/jfinan/v72y2017i4p1611-1644.html
- Cederburg et al.: https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html
- SEC DERA working papers list: https://www.sec.gov/about/divisions-offices/division-economic-risk-analysis/working-papers
- SEBI PR 37/2024: https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html
- MIAX alert: https://miaxglobal.com/alert/2022/11/14/miax-exchange-group-options-markets-listing-tuesday-and-thursday-weekly-1

Secondary summaries and press:
- https://www.wealthmanagement.com/equities/retail-investors-are-in-love-with-same-day-options
- https://www.cxoadvisory.com/individual-investing/retail-0dte-option-trader-performance
- https://www.cxoadvisory.com/equity-options/0dte-strategy-outcomes
- https://www.cxoadvisory.com/individual-investing/actual-retail-option-trading-returns
- https://www.cxoadvisory.com/individual-investing/actual-index-options-trading-results
- https://www.cxoadvisory.com/calendar-effects/weekend-effect-for-individual-stock-options/
- https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth
- https://mitsloan.mit.edu/ideas-made-to-matter/retail-investors-lose-big-options-markets-research-shows
- https://quantpedia.com/how-retail-losses-money-in-option-trading/
- https://www.fa-mag.com/news/mom-and-pop-investors-took-a-billion-dollar-bath-trading-options-during-the-pandemic-67571.html?section=43
- https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14

PRACTITIONER:
- https://hulltactical.com/2026/07/08/0dte-options-tiny-edge-huge-distribution/
- https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact
- https://optionalpha.com/blog/0dte-options-strategy-performance
- https://optionalpha.com/stop-loss-option-strategies-21775.html
- https://www.tastylive.com/news-insights/our-3-favorite-strangle-studies
- https://www.tastylive.com/news-insights/why-manage-at-50-not-25-for-short-strangles
- https://www.tastylive.com/news-insights/How-Capital-Allocation-Impacts-Volatility
- https://steadyoptions.com/articles/does-%E2%80%9Cmanaging-winners%E2%80%9D-add-value-to-short-strangles-r618
- https://spintwig.com/spy-wheel-45-dte-options-backtest
- https://spintwig.com/short-spx-put-7-dte-s1-signal-options-backtest
- https://spintwig.com/short-spx-put-45-dte-s1-signal-options-backtest
- https://spintwig.com/research
- https://the7circles.uk/?p=34924
- https://earlyretirementnow.com/2025/01/14/options-trading-series-part-13-year-2024-review/
- https://stockanalysis.com/etf/xdte/ ; https://stockanalysis.com/etf/wdte/ ; https://stockanalysis.com/etf/spy/
