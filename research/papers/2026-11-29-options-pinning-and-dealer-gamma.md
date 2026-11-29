# Literature map: options-driven price levels, expiration pinning, dealer gamma and same-day (0DTE) options

_Compiled 2026-11-29 by the literature scout for the lab. This file builds on three earlier notes and does not repeat them: `2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 1-2: Baltussen-Da-Lammers-Martens 2021, Barbon-Beckmeyer-Buraschi-Moerke, Adams et al. 2026), `2026-11-28-index-reversal-and-price-bands.md` (Barbon-Buraschi "Gamma Fragility", Dim-Eraker-Vilkov, Baule et al.) and `2026-11-28-half-hour-horizons-and-conditions.md` (FirmTape's short-gamma result; the option-expiration row). The OPEX-week calendar effect (Stivers-Sun 2013) is in `2026-11-21-calendar-overnight-and-flow-effects.md`. I did not open anything in `research/reports/` and did not look at any backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. **No PDF rendered in this run** (two conference PDFs came back as binary), so I read **abstracts only** for the peer-reviewed papers, and full pages for central-bank and exchange notes.
- "(snippet)" means a search-engine excerpt of a page I could not open: UNVERIFIED.
- **PRACTITIONER** marks exchange, vendor or bank research. Cboe lists the products it studies; SpotGamma, SqueezeMetrics and FirmTape sell positioning data.
- Words used below:
  - **Delta** is how much an option's value changes when the underlying moves by one unit. A dealer who **delta-hedges** holds the underlying (or futures) to offset it.
  - **Gamma** is how fast delta changes as the underlying moves. If dealers are **long gamma** (net long options), hedging makes them sell into rises and buy into falls, which damps moves and can pull the price toward a strike (**pinning**). If dealers are **short gamma**, hedging makes them buy into rises and sell into falls, which amplifies moves.
  - **Charm** is how fast delta changes with the passage of time alone. For at-the-money options it rises sharply in the last hours before expiry, so dealers must re-hedge even when price does not move.
  - **0DTE** options expire on the day they trade. **SOQ** (special opening quotation) is the settlement value of the monthly, morning-settled S&P 500 index options, computed from each member stock's opening price on expiration Friday.
  - **Open interest** is the number of contracts outstanding at a strike.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **Pinning was documented, then seems to have disappeared for the S&P 500.**
   - Optionable stocks' closing prices clustered at strikes on expiration dates, shifting returns by at least 16.5 bp per expiration (Ni, Pearson, Poteshman 2005).
   - S&P 500 futures were pulled toward the at-the-money strike on serial futures-option expiration days and pushed away from it just before index-option expiration, shifting at least $115 million of notional value per expiration day (Golez and Jackwerth 2012; sample 1992-2009, snippet).
   - A 2026 preprint on SPY options for 2016-2025 (2,294 days) finds **no pinning in five tests**. High near-expiry at-the-money open interest goes with **about 16% wider** daily ranges, not narrower ones (Elms 2026, via a secondary summary).
2. **A newer expiration effect is about the morning settlement, not the close.** A 2024 working paper reports that the SOQ was on average **18.5 bp above Thursday's close on monthly expiration days, 2003-2021**, and that prices revert right after settlement (Baltussen, Terstegge, Whelan; snippet, UNVERIFIED). Daily open and close prices for SPY can measure the Thursday-close-to-Friday-open move and the Friday-morning reversal, but SPY's 9:30 open is not the SOQ.
3. **Whether dealer gamma now damps or amplifies intraday moves is contested.**
   - Damping or no effect: Cboe (market makers' net 0DTE gamma is 0.04-0.17% of daily S&P futures volume; no rise in 2-sigma one-minute moves; PRACTITIONER), Dim-Eraker-Vilkov (no gamma propagation; earlier file), Adams et al. 2026 (expiring 0DTE cut 10-minute volatility by about 7%; earlier file).
   - Amplifying: Brogaard, Han and Won (one standard deviation more 0DTE volume goes with about 14% higher daily volatility; via Bloomberg, UNVERIFIED), Elms 2026 (wider ranges at high at-the-money open interest), FirmTape (momentum into the close on short-gamma closes only; earlier file).
4. **The structure changed in 2022.** SPX 0DTE share of SPX option volume rose from about 5% in 2016 to over 40% after Tuesday and Thursday expiries were added (18 April and 11 May 2022), and averaged about 50% in August 2023 (Cboe; ECB). Since then every weekday is an SPX expiration day, so "expiration day" is no longer a rare state for the index. Monthly third Fridays (and the quarterly ones) remain distinct because of the morning SOQ settlement.
5. **The BIS does not attribute the 2023 drop in VIX to 0DTE.** It finds 0DTE growth "did not, on net, lure activity away from one-month options" and calls dealer hedging of yield-enhancing structured products (such as covered-call funds) the more likely cause. Its evidence is called "suggestive".
6. **Proxies the lab can compute without options data** (each is a stand-in, and none is validated in the opened sources as a substitute for measured gamma):
   - The **expiration calendar**: third Fridays (monthly, morning-settled), quarterly third Fridays (March, June, September, December), and every weekday since May 2022.
   - **Thursday close to Friday open, and Friday morning**, on monthly expiration weeks (the 3FPS window).
   - **Time to the close** on any day since 2022, since charm and 0DTE hedging concentrate in the last hours.
   - **The size of the day's move so far**: leveraged-ETF and short-gamma hedging flows scale with the day's return (Baltussen et al. 2021; Barbon et al., earlier file).
   - **Round index levels** as likely high-open-interest strikes. That open interest concentrates at round S&P 500 strikes is my inference from strike spacing and vendor commentary; **no opened source tests it** (T0).
7. **What needs a download.** Open interest by strike and expiry, signed customer volume (who bought and who sold), dealer gamma estimates, SOQ values, intraday VIX, and leveraged-ETF assets. Vendor gamma numbers differ by sign convention (SqueezeMetrics assumes dealers are long the calls customers sold and short the puts customers bought; others infer direction from trades), so two vendors can give opposite signs on the same day.

---

## Per-topic entries

### 1. Expiration-day pinning

- **Ni, Pearson, Poteshman (2005), "Stock price clustering on option expiration dates"**, *JFE* 78(1):49-87, doi 10.1016/j.jfineco.2004.08.005. Peer-reviewed. Opened the [HKBU scholars record](https://scholars.hkbu.edu.hk/en/publications/stock-price-clustering-on-option-expiration-dates-3/) and the [OptionMetrics summary](https://optionmetrics.com/?p=1084) of the August 2004 version. Abstract only.
  - **Result:** "the closing prices of stocks with listed options cluster at option strike prices" on expiration dates. Returns are altered by **at least 16.5 bp** on each expiration date, about **$9 billion** of market value.
  - **Mechanism:** hedge rebalancing by option market makers, and manipulation by firms' proprietary traders.
  - **Not on the pages:** the sample period and the split between stocks whose options were net bought or net written.
  - **Relevance:** single stocks. It is the reference result for the mechanism, not a test on index funds.
- **Golez and Jackwerth (2012), "Pinning in the S&P 500 futures"**, *JFE* 106(3):566-585, doi 10.1016/j.jfineco.2012.06.010. Peer-reviewed. Opened the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:566-585). Abstract only.
  - **Result:** S&P 500 futures gravitate to the at-the-money strike on days when serial options on the futures expire (**pinning**), and move away from the carry-adjusted at-the-money strike just before S&P 500 index options expire (**anti-cross-pinning**). The shift in notional futures value is **at least $115 million per expiration day**.
  - **Mechanism:** market makers rebalance delta hedges as time value decays; individual investors resell or exercise in-the-money options early.
  - **Sample:** November 1992 to November 2009 (working-paper snippet). The 2010 working paper says the effect was asymmetric, stronger above the strike, and more pronounced in recent years (snippet).
- **Elms (2026), "From Pinning to Amplification: Evidence of a Regime Shift in S&P 500 Options Expiration Dynamics, 2016-2025"**, SSRN 6564078. Preprint, single author. I read only a secondary summary: Nam Nguyen, Harbourfront Quantitative Finance Substack, [22 May 2026](https://harbourfrontquant.substack.com/p/from-pinning-to-amplification-evidence) (opened). **UNVERIFIED** at the source.
  - **Data:** 1.6 million near-expiry SPY option contracts; 2,294 trading days, 2016-2025.
  - **Result:** "no evidence of options pinning" across five tests. High near-expiry at-the-money open interest goes with wider daily ranges (p < 0.001), about 16% wider.
  - The author offers a regime shift from pinning to amplification, possibly driven by short-dated option growth and dealer positioning, **as a hypothesis**. Dealer positioning is inferred from open interest, not observed.
- **Own sample vs after:** pinning in 1992-2009 S&P futures; none found in SPY options 2016-2025 (one preprint). No post-publication replication of Golez and Jackwerth by other authors was found.
- **Fund launched:** none found.
- **Verdict: CONTESTED.** Pinning is documented through 2009, and the only post-2015 test I found (unrefereed, read secondhand) finds the opposite.
- **State variables:** sign of dealers' net gamma; open interest near the money; time to expiry; side of the strike (stronger above, snippet).

### 2. The morning-settlement effect on monthly expiration Fridays ("Third Friday Price Spike")

- **Baltussen, Terstegge, Whelan, "The Derivative Payoff Bias"** (also cited as "The Equity Derivative Payoff Bias"), working paper, versions dated January and September 2024, presented at the AEA 2025 meetings. The [AEA](https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N) and [AFA](https://afajof.org/management/viewp.php?n=98196) pages returned PDFs that did not render. **UNVERIFIED**: everything below is from search excerpts.
  - **Result:** prices drift up from Thursday's close to the third-Friday open and revert immediately after payoffs are set. The SOQ is on average **18.5 bp above Thursday's close on monthly expiration days only**, over 2003-2021. The effect appears in equity futures too and is confined to the morning settlement window.
  - **Money:** buyers of bullish calls gained about $2.8 billion a year relative to settlement at Thursday's close (press excerpt); retail investors, being net delta negative, lose at least $3.8 billion a year (paper excerpt).
  - **Mechanism:** a "charm" channel from market makers' hedging, since at-the-money deltas change fast in the last hours. Manipulation is discussed but not settled ("impossible to prove", Whelan quoted in the press).
  - **Liquidity:** pre-open trading is thin, which makes the window easier to move.
- **Verdict: ALIVE per the authors' own sample, UNVERIFIED here, with no independent test found.**
- **State variables:** monthly (morning-settled) versus other expirations; pre-open liquidity; open interest in the expiring monthly series.
- **Data:** the lab's daily open and close and its minute bars cover SPY's Thursday close, Friday open and Friday morning. SOQ values themselves need a download.

### 3. Dealer gamma and intraday momentum or reversal (additions to the earlier files)

- **Ni, Pearson, Poteshman, White (2021), "Does Option Trading Have a Pervasive Impact on Underlying Stock Prices?"**, *Review of Financial Studies* 34(4):1952-1986, doi 10.1093/rfs/hhaa082. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/oup/rfinst/v34y2021i4p1952-1986..html) (it also lists Andrew Karolyi, probably as editor). Abstract only.
  - **Result:** beyond the known informational channel, there is a **noninformational channel**: market makers' hedge rebalancing affects stock return volatility and the probability of large price moves. An earlier draft says the impact is pervasive, beyond expiration weeks (snippet).
  - **Not on the page:** sample, magnitudes, and how the sign of gamma enters (UNVERIFIED).
- **Barbon and Buraschi, "Gamma Fragility"** (earlier file). This run's search shows a St. Gallen record (November 2020) listing **Buraschi alone**, while the author page lists Barbon and Buraschi: the author list conflicts. Abstract: intraday momentum (reversal) comes from negative (positive) aggregate gamma imbalance interacting with illiquidity, more in the least liquid underlyings.
- **Anderegg, Ulmann, Sornette (2022), "The impact of option hedging on the spot market volatility"**, *Journal of International Money and Finance* 124 (per IDEAS listing in search results; not opened, **UNVERIFIED**). FX market: spot volatility rises with market makers' short gamma. The SNB 2019 working-paper version estimates that a short gamma of about −1,000 billion USD raises volatility by 0.7% (EURUSD) and 0.9% (USDJPY) (snippet).
- **PRACTITIONER:** SqueezeMetrics, "Gamma Exposure" white paper (2016, revised December 2017). Search excerpts only (**UNVERIFIED**): daily S&P 500 volatility is lower when GEX is high and rises when GEX goes below zero. Vendors themselves say GEX describes volatility, not direction.
- **Verdict on the gamma channel: CONTESTED** (unchanged from the earlier files). The new peer-reviewed item (Ni et al. 2021) supports that hedging moves volatility; the 0DTE evidence below is split on the sign.

### 4. Has 0DTE trading changed intraday behaviour?

- **PRACTITIONER (exchange):** Mandy Xu, Cboe, "Volatility Insights: Much Ado About 0DTEs", 8 Sep 2023, [page](https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options), opened.
  - SPX 0DTE volume averaged over 1.23 million contracts (about $500bn notional) a day in 2023.
  - Market makers' average net 0DTE gamma ran from $170mm to $670mm through the day, **0.04-0.17% of daily S&P futures volume**. The 3:30 pm median was +$173mm; the interquartile range −$1.1bn to +$2.4bn.
  - Close-to-close minus intraday realized volatility averaged 2.7 vol points in 2023, equal to the 10-year average. Two-sigma one-minute moves did not become more frequent, including in the last hour.
  - On 15 Aug 2023, 100k contracts traded in one put strike but market makers ended only about 3k short (3% of gross).
  - **Limits stated:** SPX 0DTE only; dealers may hold offsetting positions elsewhere.
- **BIS Quarterly Review, March 2024, "What could explain the recent drop in VIX?"** (box, authors not named), [page](https://www.bis.org/publ/qtrpdf/r_qt2403x.htm), opened. 0DTE was more than 50% of SPX option volume in August 2023, up from about 5% in 2016. 0DTE growth "did not, on net, lure activity away from one-month options". Dealer hedging of yield-enhancing structured products is "presumably more likely" to explain low VIX. No gamma or intraday data are tested.
- **ECB Financial Stability Review, November 2023**, box by Andrzej Sowiński, "The risks from hidden leverage in short-term equity options", [page](https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2023/html/ecb.fsrbox202311_02~0cf2c71d00.en.html), opened. Tuesday and Thursday SPX expiries were added on **18 April and 11 May 2022**. Hedging of short short-dated options may "amplify intraday volatility spirals"; aggregate impact depends on positioning, and hedges by different participants may offset.
- **Bank of England, Bank Underground blog**, Bowen Xiao, "Zero-day options and financial market vulnerability", 4 Dec 2024, [page](https://bankunderground.co.uk/2024/12/04/zero-day-options-and-financial-market-vulnerability/), opened (staff blog, author's views).
  - 0DTE is over 75% of retail S&P 500 option trades (Beckmeyer et al. 2023, cited), and about 60% of retail daily 0DTE losses are transaction costs (cited).
  - In the August 2024 sell-off, 0DTE's share of S&P 500 option volume fell to 26% from a 48% yearly average, then recovered.
  - Conclusion: too little history (high volume only since 2022) to judge the risk.
- **Brogaard, Han, Won (2023)**, "How does zero-day-to-expiry options trading affect the volatility of underlying assets?" Seen only through Bloomberg coverage in search results (**UNVERIFIED**): with five-minute S&P 500 data over a decade, one standard deviation more 0DTE volume goes with almost 14% higher daily volatility.
- Earlier-file items: Dim, Eraker, Vilkov (no evidence that 0DTE open-interest gamma propagates volatility; still a working paper per this run's search) and Adams et al. (July 2026 draft; expiring 0DTE damp intraday volatility and momentum).
- **Fund launched:** none found to trade pinning or gamma. (The BIS links low VIX to the growth of covered-call and similar income funds, which are on the *supply* side of options.)
- **Verdict: CONTESTED.** Exchange data and two academic papers point to damping or no effect; one academic paper (secondhand) and one preprint point to amplification; regulators flag risk without measuring an effect.
- **State variables:** dealers' net gamma sign and size relative to futures liquidity; customer flow balance (Cboe); market stress (0DTE share fell in August 2024); time of day (last hour); structured-product and covered-call hedging (BIS).

---

## Conflicting findings

- **Pinning versus amplification at expiry:** Ni et al. (stocks) and Golez-Jackwerth (S&P futures, to 2009) find pinning; Elms (SPY, 2016-2025) finds wider ranges at high open interest.
- **0DTE and volatility:** Cboe, Dim-Eraker-Vilkov and Adams et al. (damping or no effect) against Brogaard et al. and Elms (more volatility). ECB and BoE describe amplification risk without measuring it.
- **The cause of low VIX in 2023:** some observers cite 0DTE; the BIS box argues against it and favours structured-product hedging.
- **Gamma estimates themselves:** vendor sign conventions differ (SqueezeMetrics assumption versus trade-inferred direction), and FirmTape's own tape-signed gamma finds an effect that the public open-interest convention does not (earlier file).
- **Author list of "Gamma Fragility":** Buraschi alone (St. Gallen record, search) or Barbon and Buraschi (author page).

## Exact definitions a rule would need (from the sources)

- **Monthly expiration day:** third Friday of the month; S&P 500 monthly index options settle on the SOQ from that morning's opening prices (3FPS paper, snippet; Golez-Jackwerth describe the separate serial futures-option expirations). Holiday exceptions apply; the lab's exchange calendar handles shifted dates.
- **3FPS window:** Thursday close to Friday SOQ, then the reversal "immediately after" settlement (snippet; exact window UNVERIFIED).
- **Pinning distance:** distance between the close and the nearest strike with large open interest (Ni et al.; Golez-Jackwerth use the at-the-money strike; exact statistics not on the opened pages).
- **Daily SPX expiries:** every weekday since May 2022 (ECB; Cboe).

## Could not verify (open these before relying on them)

- The 3FPS paper: authors' affiliations, the 18.5 bp figure, the 2003-2021 sample and the exact reversal window (snippets only; PDFs did not render).
- Elms (2026) at the source (SSRN not opened).
- Brogaard, Han, Won (2023) at the source.
- Golez-Jackwerth sample dates and asymmetry (working-paper snippets).
- Ni et al. (2005) sample; Ni et al. (2021) magnitudes and sign results.
- Anderegg et al. (2022) and SqueezeMetrics (search excerpts only).
- Unrendered PDFs saved under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`:
  - `webfetch-1795970297736-xn8pb6.pdf` (AEA 2025 copy of the derivative payoff bias paper)
  - `webfetch-1795970341263-nakcuc.pdf` (AFA copy of the same paper)
