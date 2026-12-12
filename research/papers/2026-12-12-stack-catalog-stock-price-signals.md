# Stack catalog, part: price, volume and trading-hours signals for US large-cap stocks (S&P 500 members)

_Compiled 2026-12-12 by the literature scout for the stacking direction. Paper research only: nothing here is a lab backtest, and nothing trades. I did not open `research/memory/` or `research/reports/`, and I looked at no backtest result of the lab. This file catalogs and grades evidence. It does not design the composite, choose its members or weights, or recommend any strategy._

**Scope.** Signals for S&P 500 members (the lab's top 200 by size, and ranks 201-400 for replication) that can be computed from the lab's own data: daily OHLCV with adjusted closes since 2016-01, 15-minute bars (so the night and the day can be split), corporate actions, SEC EDGAR filing dates, the 21 funds (including the nine sector SPDRs), VIX and the T-bill rate. Anything that needs accounting data, shares outstanding, analyst data, short interest, options or holdings is flagged "missing: ...". 35 signals are catalogued, in seven families.

## Graveyard check (STRATEGY_REGISTRY.md, read first)

No registry row tests a multi-signal stock composite. The registry records 236 trials. Single-stock rows that touch signals in this catalog:

| Registry id | What it tested | Status | Nearest catalog signal |
|---|---|---|---|
| D01 | Buy the 4 top-200 stocks that fell most against their sector fund over 5 sessions, hold 5 | REJECTED | SP11 (weekly form of industry-adjusted reversal) |
| D02 | RSI(2) ≤ 5 pullback above the 200-session average, exit above the 5-session average | REJECTED | SP09 (a daily-bar form of short-term reversal) |
| D04 | Night-only hold of the 20 stocks with the highest 21-night average overnight return | REJECTED | SP14 |
| D05 | D01 using only the trading-hours part of the fall | REJECTED | SP11 |
| D06 | D04 with a 252-night window | FAILED_FINAL | SP14 |
| D07 | D01 with the fall scaled by residual volatility | REJECTED | SP12 |
| D09 | D05 with 2 stocks held 10 sessions | FAILED_FINAL | SP11 |
| R001 | D09 minus stocks with 8-K items 2.02, 4.02, 5.02 | REJECTED | SP11 |
| H014 | Buy the day's losers at 15:30, sell at the close | AWAITING_DATA | not catalogued (intraday horizon; see "Considered, not catalogued") |

Fund-level relatives (not the stock signals): H009 (strongest sector funds before month end), H026 (sector funds near 52-week highs), H036 (sector combination forecast), H022 (ten-month average on asset-class funds), H020 and L06 (high volume on funds), L13 (same half-hour on sector funds). All REJECTED. As instructed, **no signal is dropped because the lab rejected a single-rule version of it**; the `lab_status` field only records the row.

## Earlier notes I build on (items from them are marked "carried over" and were not re-opened today)

- `2026-11-29-what-lasts-in-single-stocks.md`: plain and residual reversal, short-term momentum, same-weekday and same-month seasonality, volume effects, UTRN, base rates (McLean-Pontiff, Falck et al., Hou-Xue-Zhang, Chen-Velikov, Novy-Marx-Velikov, Israel-Moskowitz).
- `2026-11-29-stocks-against-their-peers.md`: residual and industry-relative reversal, pairs, sector-ETF residuals, machine-learned daily rankings.
- `2026-11-29-52-week-and-all-time-high-anchors.md`: George-Hwang, Hong-Jordan-Liu, Goyal-Jegadeesh-Subrahmanyam (2025).
- `2026-11-29-night-and-day-in-single-stocks.md`: Lou-Polk-Skouras, Aboody et al., Akbas et al., Barardehi et al., Glasserman et al., Elm, Hendershott et al.
- `2026-12-04-short-term-momentum-large-stocks.md`: Medhat-Schmeling and follow-ups.
- `2026-11-28-universe-and-costs-for-many-stocks.md`: costs in large stocks (penny tick until at least November 2027; about 1 bp a side), survivorship.
- `2026-11-29-practitioner-rules-on-large-stocks.md`: RSI(2), IBS, gap rules, trend templates, the IBD 50 fund.
- `2026-12-11-signal-stacking-and-realistic-sharpe.md`: format, tiers and verdict words; fundamental-law arithmetic; Green-Hand-Zhang; Levine-Pedersen; Marshall et al.; Hjalmarsson.

## How to read this file

- **Opened** means I loaded a page today that confirms authors, year and title (IDEAS, EconPapers, Crossref, NBER, a repository, a journal or firm page). **No PDF was read**: peer-reviewed papers are **abstract only** unless marked otherwise.
- **CZ row** means the row for that signal in Chen and Zimmermann's open-source replication catalog, [`SignalDoc.csv`](https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv) (opened today, both halves). A CZ row records the *original paper's* sample, weighting, quantile, holding period, return and t-statistic, plus CZ's own grade of how clearly the paper shows predictability ("1_clear", "2_likely", "4_not") and how closely their code matches it ("1_good" to "3_distant"). Those are T1 numbers about the original sample, not about recent years. Where a CZ row's definition is quoted, it is the definition CZ coded.
- **(secondary)** means a summary site I opened instead of the paper (CXO Advisory, a firm page). **(search summary)** means a search-engine summary of a page I did not open: **UNVERIFIED**.
- **Evidence tiers** (as in the stacking note): **T1** = journal, NBER or Federal Reserve; **T1 (working paper)** = an SSRN or conference draft, not peer-reviewed; **PRACTITIONER** = fund managers, vendors, blogs; **ARITHMETIC** = my own calculation, labelled; **HEARSAY** = unconfirmed claims.
- **Interested parties.** Several important sources are written by managers who sell the strategy (AQR on momentum and low-risk; Robeco on residual signals and low volatility; Dimensional on reversal). I say so where it applies.
- Returns are long-short and gross unless stated. **EW** = equal-weighted (small stocks dominate); **VW** = value-weighted (large stocks dominate).

### Verdict rule used for every signal (the lens is "US large caps after 2005")

- **ALIVE**: at least one opened test after the original sample (later years, or other markets) finds the effect, and no opened test finds it gone in large or value-weighted US stocks after 2005.
- **WEAKENED**: opened tests after the original sample find it materially smaller, or gone after costs, or confined mostly to smaller stocks with a remnant in large ones.
- **CONTESTED**: opened tests disagree, or no test after the original sample was found (so the verdict cannot be confirmed either way).
- **DEAD**: opened tests after publication or in large stocks find nothing, or the effect lives only in micro or small caps.

**Very few of the 35 have a direct, opened test in US large caps after 2005.** The `large_caps` field says which do. A verdict without such a test leans on the nearest evidence and the base rates.

### Words used

- **Momentum**: past winners keep winning. **Reversal**: past losers beat past winners next.
- **12-1**: the return from 12 months ago to 1 month ago, skipping the latest month. In trading days: from the close 252 sessions ago to the close 21 sessions ago.
- **Residual return**: the part of a stock's return its market or sector did not share, from a regression on factor or fund returns.
- **Night** = previous close to today's open (dividends land here). **Day** = today's open to today's close.
- **Turnover of a stock** = shares traded ÷ shares outstanding (the lab cannot compute it). **Turnover of a strategy** = the share of the portfolio replaced per period.
- **Leg**: the long (bought) or short (sold) half of a long-short spread. A long-only composite holds only long legs.
- **Decile / quintile**: the top or bottom 10% / 20% after sorting.

---

## What this means for the stacking direction (facts about the evidence, not recommendations)

1. **Tally in US large caps after 2005, by the rule above: 6 ALIVE, 7 WEAKENED, 19 CONTESTED, 3 DEAD.**
   - ALIVE: residual momentum (SP03), frog-in-the-pan conditioning (SP06), industry-adjusted reversal (SP11), residual reversal (SP12), intraday-return persistence (SP15), low total volatility (SP19).
   - DEAD: Amihud illiquidity (SP25), share turnover (SP26), dollar volume (SP28).
   - Only 9 of the 35 have an opened test that isolates years after 2005 (or after the original sample) in large, value-weighted or S&P 500 stocks: SP01, SP09, SP10, SP11, SP12, SP14, SP15, SP25 and SP27.
     - Several of those 9 are secondary or practitioner sources.
     - For SP01 the test's weighting is not stated.
   - For the other 26, the verdict rests on older or broader evidence.
2. **The 35 signals are far fewer independent bets.** They fall into about seven clusters (Part 8):
   - momentum: SP01-SP08, SP32, SP33 (10 signals);
   - short-term reversal: SP09-SP12 (4);
   - low-risk and lottery: SP18-SP24 (7), with SP34 and SP35 partly;
   - liquidity and size: SP25, SP26, SP28, SP29 (4);
   - night and day: SP14-SP17 (4; SP17 is also a momentum variant);
   - seasonality: SP30, SP31 (2);
   - long-term reversal: SP13 (1).

   The volume-shock premium (SP27) sits between the volume and night clusters. Green, Hand and Zhang found 12 independent characteristics of 94 in non-microcap stocks over 1980-2014, and **2 since 2003** (carried over). The fundamental law counts independent bets only (stacking note).
3. **US momentum weakened sharply after 2000.** In one gross long-short test the Sharpe ratio fell from 0.85 before 2000 to 0.08 after (Ang 2022, via CXO, secondary). In another it fell from 0.78 to 0.38 in 1999-2008 (Hjalmarsson, EW, carried over). After implementation costs, typical mutual funds earned nothing from momentum (Patton and Weller 2020). The momentum cluster is the largest cluster in this catalog.
4. **The short-term reversal evidence in large caps rests on the residual or industry-adjusted forms.** The plain weekly and monthly forms weakened after about 2009-2011, and the one large-cap reversal fund closed (UTRN, carried over). The residual and industry-adjusted forms are found by several groups, net of institutional costs in large caps, to 2021 (carried over). The lab's own weekly sector-relative rules are D01, D05, D07, D09 and R001.
5. **Liquidity-level signals do not survive in large stocks.** The characteristic liquidity premium is now significantly priced only among the smallest stocks (Ben-Rephael, Kadan and Wohl 2015). Amihud's relation is much weaker in recent data (Harris and Amato 2019). 93% of liquidity variables fail with NYSE breakpoints and value weights (Hou, Xue and Zhang, carried over).
6. **The low-risk signals overlap one another heavily.** MAX reverses the idiosyncratic-volatility puzzle (Bali, Cakici and Whitelaw 2011). Lottery demand explains the beta anomaly (Bali, Brown, Murray and Tang 2017). Idiosyncratic volatility's negative relation lives among overpriced, hard-to-short stocks (Stambaugh, Yu and Yuan 2015). The idiosyncratic-volatility relation is not robust to value weighting and NYSE breakpoints (Bali and Cakici 2008).
7. **Which leg earns it.** Anomaly short legs are more profitable after high sentiment; long legs are unrelated to sentiment (Stambaugh, Yu and Yuan 2012).
   - Long leg stronger: moving-average distance (Avramov et al. 2021); the industry 52-week high (about two-thirds, carried over); reversal after falls (negative residual shocks unwind faster, carried over).
   - Short leg carries the low-risk family (Stambaugh, Yu and Yuan 2015) and, in this reading, most lottery signals.
   - Momentum: AQR calls "momentum works mostly on the short side" a myth (Asness et al. 2014). The page gives no split.
8. **Costs.** Anomalies with one-sided turnover below 50% a month usually keep significant net spreads at institutional costs; few above that do. A buy/hold band is the best simple fix (Novy-Marx and Velikov 2016, carried over). One-month signals turn over 1,300-2,000% a year and break even below 25 bp per one-way trade (Blitz et al. 2023, carried over). The lab's cost is about 1 bp a side (carried over). For the weekly and daily signals here (SP09, SP11, SP12, SP14, SP15, SP23, SP31), costs decide the outcome at institutional size; at the lab's cost the gross edge after 2005 is the open question.
9. **The lab's history (from 2016-01) limits several signals.** Each signal's first full value (ARITHMETIC from the lookback):
   - 52-week high and 12-1 momentum: from about January 2017.
   - Long-term reversal (months t-36 to t-13): about 2019.
   - Co-skewness and same-month seasonality over years 2-5 (60 months): about 2021.
   - Frazzini-Pedersen beta (at least 3 years): about 2019.
   - Nominal price needs the *unadjusted* price. Rebuild it from the adjusted close and the split history (the corporate-actions data has the splits).
10. **Funds launched to capture these effects.**
    - Momentum: iShares MTUM (April 2013). It roughly tracked its own index since inception (search summary, UNVERIFIED). No verified comparison with the S&P 500. Search summaries say no US "momentum" mutual fund beat its benchmark net since inception (UNVERIFIED).
    - Low volatility: Invesco SPLV (2011). It gained +337% since its IPO (page opened, undated). Comparisons with the S&P 500 (it lags, mainly since 2020) are search summaries only, UNVERIFIED.
    - Large-cap weekly reversal: UTRN lagged the S&P 500 and was liquidated in 2025 (carried over).
    - New-high and trend templates: the IBD 50 fund lagged (carried over, snippet).
    - Multi-style: AQR Style Premia earned a net Sharpe of 0.54 (carried over).

### Summary table

| Id | Signal | Family | Verdict (large caps after 2005) | Leg | Cost sensitivity | Data | Lab status |
|---|---|---|---|---|---|---|---|
| SP01 | Price momentum 12-1 | momentum | WEAKENED | both (no split seen) | medium | have | none (fund relatives H009, H026 REJECTED) |
| SP02 | Intermediate momentum 12-7 | momentum | CONTESTED | not reported | medium | have | none |
| SP03 | Residual momentum | momentum | ALIVE | not reported | medium | have (factor set approximated) | none |
| SP04 | Industry momentum | momentum | CONTESTED | long ~2/3 (industry 52-week version) | medium | have (sector map inferred) | none (fund relatives H009, H026, H036 REJECTED) |
| SP05 | Time-series momentum, single stocks | momentum | CONTESTED | long/flat per stock | medium | have | none (fund relative H022 REJECTED) |
| SP06 | Frog in the pan (information discreteness) | momentum | ALIVE | not reported | medium | have | none |
| SP07 | Nearness to the 52-week high | momentum | WEAKENED | long ~2/3 (industry version) | low | have | none (fund relative H026 REJECTED) |
| SP08 | Short-term momentum, high turnover | momentum | CONTESTED | not reported | medium | missing: shares outstanding | none |
| SP09 | 1-week reversal | reversal | WEAKENED | long stronger (falls unwind faster) | high | have | nearest D02 REJECTED |
| SP10 | 1-month reversal | reversal | WEAKENED | long stronger | high | have | none |
| SP11 | Industry-adjusted reversal | reversal | ALIVE | long side tied to liquidity shocks | high | have (sector map inferred) | weekly forms D01, D05, R001 REJECTED; D09 FAILED_FINAL |
| SP12 | Residual reversal | reversal | ALIVE | long stronger | high | have | weekly form D07 REJECTED |
| SP13 | Long-term reversal (t-36 to t-13) | reversal | CONTESTED | not reported | low | have (first value ~2019) | none |
| SP14 | Overnight-return persistence | night_day | WEAKENED | both | high | have | D04 REJECTED; D06 FAILED_FINAL |
| SP15 | Intraday-return persistence | night_day | ALIVE | both | high | have | none |
| SP16 | Tug-of-war intensity | night_day | WEAKENED | not reported | medium | have | none |
| SP17 | Day-sourced momentum | night_day | CONTESTED | not reported | medium | have | none |
| SP18 | Low beta / betting against beta | risk | CONTESTED | short leg (high beta) | low | have (first value ~2019) | none |
| SP19 | Low total volatility | risk | ALIVE | short leg mostly | low | have | none |
| SP20 | Low idiosyncratic volatility | risk | CONTESTED | short leg | medium | have | none |
| SP21 | MAX (lottery) | risk | CONTESTED | short leg | medium | have | none |
| SP22 | Daily-return skewness | risk | CONTESTED | not reported | medium | have | none |
| SP23 | Intraday realized skewness | risk | CONTESTED | not reported | high | have | none |
| SP24 | Co-skewness | risk | CONTESTED | not reported | low | have (first value ~2021) | none |
| SP25 | Amihud illiquidity | liquidity | DEAD | — | low | have | none |
| SP26 | Share turnover | liquidity | DEAD | — | low | missing: shares outstanding | none |
| SP27 | High-volume return premium | volume | WEAKENED | long | medium | have | none (fund relatives H020, L06 REJECTED) |
| SP28 | Dollar volume | liquidity | DEAD | — | low | have | none |
| SP29 | Variability of trading volume | liquidity | CONTESTED | not reported | low | have | none |
| SP30 | Same calendar month | seasonality | CONTESTED | not reported | high | have (short lags only until ~2021) | none |
| SP31 | Same weekday | seasonality | CONTESTED | not reported | high | have | none |
| SP32 | Trend factor (Han-Zhou-Zhu) | technical | CONTESTED | not reported | medium | have | none |
| SP33 | Moving-average distance (21/200) | technical | CONTESTED | long stronger | medium | have | none |
| SP34 | Nominal share price | price_level | CONTESTED | not reported | low | have (rebuild raw price) | none |
| SP35 | Prospect-theory value | price_level | CONTESTED | not reported | low | have (long window) | none |

---

## Part 1. Momentum family

### SP01. Price momentum, 12-1

- **Definition.** Cumulative return from the adjusted close 252 sessions ago to the adjusted close 21 sessions ago. Rank monthly. Hold one month; the original overlaps holds of 3 to 12 months. CZ codes it as "Stock return between months t-12 and t-1" for a portfolio formed for month t (CZ row).
- **Original.** Jegadeesh and Titman (1993), "Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency", *JF* 48(1):65-91. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v48y1993i1p65-91.html), abstract only.
  - Abstract: holds of 3 to 12 months earn significant positive returns, not explained by systematic risk. Part of the first-year return dissipates over the next two years.
  - CZ row: 1964-1989, EW deciles, 12-month formation, 3-month hold, **1.31% a month, t = 3.74**. The 6-month version earned 0.84%, t = 2.44.
- **Replications and the years after the sample.**
  - Jegadeesh and Titman (2001), *JF* 56(2):699-720 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v56y2001i2p699-720.html), abstract): profits "continued in the 1990s", so the original was likely not data snooping.
  - Fama and French (1996), *JF* 51(1):55-84 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v51y1996i1p55-84.html), abstract): short-term continuation is the one anomaly their three-factor model does not explain.
  - Fama and French (2008), "Dissecting Anomalies", *JF* 63(4):1653-1678 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v63y2008i4p1653-1678.html), abstract): momentum is pervasive in micro, small and big stocks.
  - Israel and Moskowitz (2013): no reliable relation between momentum profits and size (carried over).
  - Asness, Frazzini, Israel and Moskowitz (2014), "Fact, Fiction and Momentum Investing", *JPM* ([AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Fact-Fiction-and-Momentum-Investing), opened). PRACTITIONER authors (AQR sells momentum). The page lists as myths that momentum works "only among small stocks", "doesn't survive trading costs" and "works mostly on the short side". It gives no numbers.
- **After 2000 and after publication.**
  - Ang (Nov 2022), "Trends and Cycles of Style Factors in the 20th and 21st Centuries", SSRN, via [CXO, 3 Jan 2023](https://www.cxoadvisory.com/?p=43736) (secondary). French-library deciles, long the top two and short the bottom two, gross, July 1963 to August 2022. **Momentum's Sharpe ratio: 0.85 before 2000, 0.08 after.** The market's: 0.41 and 0.47. Weighting not stated.
  - Hjalmarsson (2009): momentum's Sharpe fell from 0.78 (1951-2008) to 0.38 (1999-2008), EW deciles (carried over).
  - Daniel and Moskowitz (2016): crashes in "panic" states, notably 2009 (carried over).
  - Barroso and Santa-Clara (2015), "Momentum has its moments", *JFE* 116(1):111-120 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v116y2015i1p111-120.html), abstract): momentum's risk varies over time and is predictable. Managing it nearly eliminates the crashes and raises the Sharpe ratio.
  - Patton and Weller (2020), "What you see is not what you get: The costs of trading market anomalies", *JFE* 137(2):515-549 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v137y2020i2p515-549.html), abstract): after all-in implementation costs, typical mutual funds earn "nothing from momentum".
  - UNVERIFIED (search summaries): AQR argues most of the poor run is 2009 alone. An NBER paper (w28624; the page returned 403) attributes one-third to two-thirds of the US decline in momentum-type factors to Morningstar's 2002 style-box reform, and finds the decline only in the US.
- **Large caps.** Pervasive across size groups in sample (Fama-French 2008; Israel-Moskowitz). Momentum's profit is earned overnight, and it is stronger in above-median-size stocks: 1.04% a month at night, t = 5.9, 1993-2013 (Lou-Polk-Skouras 2015 version, carried over). No post-2000 large-cap-only figure opened.
- **Fund.** iShares MSCI USA Momentum Factor ETF (MTUM). [Fund page](https://www.ishares.com/us/products/251614/ishares-msci-usa-momentum-factor-etf) opened: inception 16 April 2013, expense ratio 0.15%, 125 holdings at 10 December 2026. Since-inception 15.78% a year against 15.99% for its own index (search summary of the same page, UNVERIFIED). I found no verified comparison with the S&P 500.
- **Leg:** no split on any opened page. **Costs:** monthly; medium. Patton-Weller say implementation costs erased it for mutual funds. **Correlations:** see Part 8. It contains the 12-7 window, overlaps 52-week-high nearness and industry momentum, and is earned at night.
- **Verdict: WEAKENED.** It is pervasive in sample, but its US Sharpe ratio was near zero after 2000 in one gross test and halved in another. Whether this is 2009 alone is disputed (UNVERIFIED).

### SP02. Intermediate momentum, 12-7 (the "echo")

- **Definition.** Cumulative return from the close 252 sessions ago to the close about 126 sessions ago (months t-12 to t-7). Monthly; hold one month. CZ codes it as "Stock return between months t-12 and t-6".
- **Original.** Novy-Marx (2012), "Is momentum really momentum?", *JFE* 103(3):429-453. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v103y2012i3p429-453.html), abstract only.
  - Momentum is driven by performance 12 to 7 months before formation. Recent-performance strategies are less profitable, "especially among the largest, most liquid stocks".
  - The result is also found in international equity indices, commodities and currencies.
  - CZ row: 1927-2010, **VW** deciles, **1.2% a month, t = 5.79**.
- **Conflict.** Goyal and Wahal (2015), "Is Momentum an Echo?", *JFQA* 50(6):1237-1267 ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v50y2015i06p1237-1267_00.html), abstract): there is no robust echo in 37 non-US countries. The US echo "appears to come mainly from" short-term reversals at month −2 carrying forward.
- **After publication:** no US test after 2012 opened.
- **Large caps:** stronger relative to recent momentum in the largest stocks (abstract). **Leg:** not reported. **Costs:** medium.
- **Verdict: CONTESTED.** It is a VW, large-stock result in the US, but it is absent abroad and partly a short-term-reversal artefact. No post-publication test was found.

### SP03. Residual momentum

- **Definition (CZ coding).** A rolling 36-month regression of the stock's monthly excess return on the market, size and value factors. The signal is the mean of the residuals over the past 11 months (lagged one month) divided by their standard deviation. Monthly; hold one month.
  - The lab can build the regression on SPY, the stock's sector SPDR and IWM minus SPY.
  - The value factor needs book values (missing), so the lab's version is an approximation.
- **Original.** Blitz, Huij and Martens (2011), "Residual momentum", *Journal of Empirical Finance* 18(3):506-521. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/empfin/v18y2011i3p506-521.html), abstract only. The authors are Robeco-affiliated (interested party).
  - Ranking on residual returns removes most of momentum's time-varying factor exposure. It roughly **doubles the risk-adjusted profit**, is more consistent over time, and is less concentrated in the extremes.
  - CZ row: 1930-2009, EW deciles, **0.933% a month (factor alpha), t = 8.22**. CZ grades it "1_clear / 1_good".
- **After publication:** Huij and Lansdorp (2017): "robust across different global stock universes and out-of-sample periods" (carried over; abstract, no numbers; Erasmus note, same research group).
- **Large caps:** not stated on opened pages. **Leg:** not reported. **Costs:** medium (monthly).
- **Correlations:** lower factor exposure than SP01 by construction. Baldi-Lanfranchi et al. (2026) find the *short-horizon* residual reverses; that is SP12, not this 12-month signal (carried over).
- **Verdict: ALIVE.** Strong in sample with an independent in-sample replication (CZ), and out of sample after publication. But the out-of-sample evidence is from the originating group only, and I found no US large-cap test after 2015.

### SP04. Industry momentum

- **Definition.** Map each stock to one of the nine sector SPDRs. The lab has no official codes, and no communication-services or real-estate fund, so the map would be inferred, for example by the highest correlation of daily returns over the past year.
  - Industry return: the sector fund's return over the past 6 months, which is already cap-weighted.
  - Long stocks in the top sectors. Monthly; hold 6 months in the original.
  - CZ coding: the VW average of members' 6-month buy-and-hold returns within two-digit industries; 30% quantiles; 6-month hold.
  - A one-month variant (last month's industry return) is one of Blitz et al.'s short-term signals.
- **Original.** Moskowitz and Grinblatt (1999), "Do Industries Explain Momentum?", *JF* 54(4):1249-1290. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v54y1999i4p1249-1290.html), abstract only.
  - Industry momentum accounts for much of stock momentum. Stock momentum is "much less profitable" once industry momentum is controlled for.
  - CZ row: 1963-1995, EW, **0.43% a month, t = 4.65**.
- **Later evidence.**
  - One-month industry momentum: 5-8% a year six-factor alpha gross, global large and mid caps, 1985-2021, break-even below 25 bp (Blitz et al. 2023, carried over; Robeco authors). The two earlier notes quote 5-8% and 6-8%.
  - Industry momentum combined with industry-relative reversal kept a net spread after costs (Novy-Marx-Velikov 2015 draft, snippet, carried over, UNVERIFIED).
  - The industry 52-week high earned 0.60% a month in 1963-2009, two-thirds from the long side (Hong-Jordan-Liu, carried over, secondary).
  - Pairs profits are mostly short-term reversal plus one-month industry momentum (Chen et al. 2019, carried over).
  - UNVERIFIED (search summary of an Ehsani-Linnainmaa working paper): industry momentum "stops working" around 2000.
- **Large caps:** no post-2005 large-cap test of the classic 6-month form opened. **Costs:** medium (6-month); high for the one-month form.
- **Verdict: CONTESTED.** Strong in sample and present in a 2023 short-term composite, but no opened post-2005 test of the classic form, and a search summary says it stopped working around 2000.

### SP05. Time-series momentum in single stocks

- **Definition.** Long a stock while its own return over months t-12 to t-1 exceeds the T-bill return over the same window; otherwise flat. Monthly; hold one month.
  - Lim et al. report results over a range of formation and holding lengths, which I did not see. The 12-month window is the convention of that literature, not a number from an opened page.
- **Original.** Lim, Wang and Yao (2018), "Time-series momentum in nearly 100 years of stock returns", *Journal of Banking & Finance* 97:283-296. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:jbfina:v:97:y:2018:i:c:p:283-296), abstract only.
  - Substantial time-series momentum in US stocks, 1927-2017. It holds across subperiods, firm sizes, and formation and holding lengths, after risk factors.
  - It is conditional on the market state, information discreteness and sentiment.
  - Monthly profits rising from 0.50% (discrete information) to 1.15% (continuous): search summary, UNVERIFIED.
- **Conflict and overlap (carried over).** Time-series momentum and moving-average rules are "equivalent representations" (Levine and Pedersen 2016). Both "work best outside large stocks" (Marshall, Nguyen and Visaltanachoti 2017).
- **Leg:** long or flat per stock. A long-only version in a rising market holds most of the universe, so its edge over random stocks is its cross-sectional part (SP01) plus timing (my reading).
- **Costs:** medium. **Verdict: CONTESTED.** One paper finds it across firm sizes to 2017; another finds trend rules work best outside large stocks. No post-2017 test found.

### SP06. Frog in the pan: information discreteness

- **Definition.** Information discreteness ID = sign(PRET) × (%negative days − %positive days) in the 12-1 formation window. PRET is the formation return, and the shares are of daily returns. Low ID means the move came in many small steps ("continuous").
  - The signal favours 12-1 winners with low ID. Monthly.
  - **The ID formula was not on any opened page (UNVERIFIED)**; it is the form commonly attributed to the paper.
- **Original.** Da, Gurun and Warachka (2014), "Frog in the Pan: Continuous Information and Momentum", *RFS* 27(7):2171-2218. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v27y2014i7p2171-2218..html), abstract only.
  - Momentum falls from **5.94%** for continuous-information stocks to **−2.07%** for discrete-information stocks with similar formation returns. The holding horizon is not on the page.
  - Continuous-information momentum persists and does not reverse. Media coverage goes with discrete information.
- **After publication.**
  - Internationally, the information-discreteness proxy is the most reliable determinant of momentum. Momentum is stronger in rising and less volatile markets (Goyal, Jegadeesh and Subrahmanyam 2025, *Review of Finance*, carried over from the anchors note).
  - Time-series momentum in US stocks is conditional on information discreteness, 1927-2017 (Lim et al. 2018).
- **Large caps:** not split on opened pages. It conditions momentum, whose US post-2000 Sharpe fell (SP01). **Costs:** medium.
- **Verdict: ALIVE** as a determinant of momentum, by an independent international replication. Untested in US large caps after 2005, and its level depends on SP01.

### SP07. Nearness to the 52-week high

- **Definition (CZ coding).** "Price divided by the 12-month maximum price." The lab can use the adjusted close ÷ the highest adjusted close (or high) of the past 252 sessions. The original buys the top 30% and holds 6 months; CZ uses 6/6.
- **Original.** George and Hwang (2004), "The 52-Week High and Momentum Investing", *JF* 59(5):2145-2176. Peer-reviewed. Read via the [Crossref record](https://api.crossref.org/works/10.1111/j.1540-6261.2004.00695.x) (title, authors, issue and abstract).
  - Nearness to the 52-week high "dominates" past stock and industry returns in predicting returns, and its effects do not reverse.
  - CZ row: 1963-2001, EW, **0.45% a month, t = 2.0**, graded "2_likely". The anchors note records that small changes move it near the 1.96 cut-off (carried over).
- **Later (carried over).**
  - Industry version: 0.60% a month gross in 1963-2009, long side about two-thirds (Hong-Jordan-Liu).
  - High-turnover winners near the high earned 1.51% a month and those far from it −0.95%, 1963-2020, VW (Chen-Stivers-Sun 2024, secondary).
- **Large caps:** no large-only post-2005 figure. **Costs:** low; the ranking is slow and the original holds 6 months.
- **Verdict: WEAKENED.** It is borderline in replication (t = 2.0). Later evidence makes it a conditioner of momentum rather than a separate effect.

### SP08. Short-term momentum among high-turnover stocks (carried over)

- **Definition.** A double sort on last month's share turnover, then last month's return. Long high-turnover winners. Monthly; hold one month.
- **Source.** Medhat and Schmeling (2022), *RFS* 35(3):1480-1526, 1963-2018, VW.
  - About 1.31-1.37% a month long-short. The 1.37%, t = 4.74, is a snippet (UNVERIFIED).
  - "Strongest among the largest, most liquid" stocks; "survives transaction costs".
  - Excluding the last three trading days of the formation month raises it to 1.74%.
  - No US test after 2018. China shows only reversal (Yue et al. 2023).
- **Data: missing: shares outstanding.** Dollar volume relative to the stock's own history is a different variable.
- **Verdict: CONTESTED** (as in the 12-04 note).

---

## Part 2. Reversal family

### SP09. One-week reversal (plain)

- **Definition.** Return over the past 5 sessions; long the lowest. Weekly, or daily with overlapping weekly holds. de Groot et al. skip one day between ranking and holding.
- **Sources (all carried over).**
  - Lehmann (1990), *QJE*: sizeable weekly reversals that persist after corrections.
  - Conrad, Gultekin and Kaul (1997): mostly bid-ask bounce. It vanishes at trivial costs.
  - de Groot, Huij and Zhou (2012), *JBF*, 1990-2009, net of institutional costs:
    - **+29.0 bp a week in the 100 largest**, +10.6 bp in the 500 largest, **−31.4 bp in the 1,500 largest** (Quantpedia reading of Table 7, secondary).
    - The abstract says "30-50 bp per week net".
  - Khandani and Lo: contrarian profits declined from 1995 (secondary).
  - Fischer and Krauss (2018): daily S&P 500 rankings arbitraged away from 2010.
  - Gutierrez and Kelley (2008): continuation follows and outweighs the weekly reversal within a year.
- **After 2009.** Practitioner tests on mega caps since 2016 are weak or negative (QuantConnect Sharpe 0.29; GitHub −0.39). The UTRN fund (2018-2025) lagged the S&P 500 by about 3.7 points a year and closed.
- **Leg:** falls unwind faster than rises (Baldi-Lanfranchi et al. 2026). **Costs: high.**
- **Verdict: WEAKENED.** It was net-positive in the largest 100-500 stocks to 2009, then weak in every post-2016 large-cap source.

### SP10. One-month reversal (plain)

- **Definition (CZ).** "Stock return over the previous month" (the last 21 sessions); long the lowest. Monthly.
- **Original.** Jegadeesh (1990), *JF* 45(3):881-898 (carried over): the extreme-decile spread is 2.49% a month, 1934-87. CZ row: 1934-1987, EW, **1.99% a month (CAPM alpha), t = 12.44**.
- **Later (carried over).**
  - Hjalmarsson: Sharpe 1.45 (1951-2008) falling to 0.50 (1999-2008), EW.
  - Medhat-Schmeling (snippet, UNVERIFIED): 0.84% a month in large caps (t = 5.45) against 1.41% in small caps. It tapered after 2011, and costs of 1.94% a month subsume it.
  - Robeco (2023): the classic effect "vanished entirely in most regions" (secondary).
  - Dai et al. (2024): returns came down over 20 years but remain reliable in adjusted forms.
  - Jegadeesh et al. (2025): weaker after earnings announcements.
- **Large caps.** In high-turnover large stocks the one-month sign flips to continuation (SP08). **Leg:** the losers' side (liquidity shocks) per Da et al. (carried over). **Costs: high.**
- **Verdict: WEAKENED.** About a third of its old Sharpe in 1999-2008 (EW), tapered after 2011, and opposite in sign for high-turnover large caps.

### SP11. Industry-adjusted (within-industry) one-month reversal

- **Definition.** Last month's return minus the return of the stock's sector SPDR over the same month; long the lowest. Monthly. The lab's registry tested weekly versions (D01, D05, D09, R001).
- **Sources (carried over).**
  - Da, Liu and Schaumburg (2014), *Management Science*, 1982-2009, large and liquid stocks (about 75% of market value), secondary numbers: within-industry 1.20% a month (0.92% alpha) against 0.67% for plain reversal.
  - Hameed and Mian (2015), *JFQA*, NYSE/AMEX 1963-2006: 1.46% a month against 1.05%; it survives a one-week skip; present in large, liquid stocks.
  - Blitz et al. (2023), *FAJ*, global large and mid caps 1985-2021 (Robeco authors): alpha out of sample, after publication, long-only and with lags of several days. The single-signal break-even is below 25 bp.
  - Novy-Marx-Velikov (snippet): industry-relative reversal kept a net spread among low-volatility stocks.
- **Conflict.** Do and Faff (2012): largely unprofitable after 2002 at institutional costs.
- **Leg:** the loser side is the liquidity-shock side. **Costs: high.** A buy/hold band helps (Blitz; Novy-Marx-Velikov).
- **Verdict: ALIVE** (carried over): several groups, net in large caps, to 2021. Do-Faff conflict noted.

### SP12. Residual reversal (one week to one month)

- **Definition.** Last week's or last month's residual return from a rolling regression on SPY and the sector SPDR (the original uses a factor model), divided by residual volatility; long the lowest. Weekly or monthly.
  - The scaling detail is from the lab's own D07 description, not from an opened page of the original.
- **Sources (carried over).**
  - Blitz, Huij, Lansdorp and Verbeek (2013), *JFM*: risk-adjusted returns about twice plain reversal. Significant **net of costs in large caps after 1990** (abstract).
  - Huij-Lansdorp (secondary), US 1986-2008, EW quintiles: 11.1% a year at volatility 9.4% against 4.4% at 19.9% for plain reversal. Better than plain in every market in 2009-2015 (gross).
  - Baldi-Lanfranchi, Collin-Dufresne and Daniel (2026), NBER w35840: only the residual part reverses; the systematic part continues.
  - Guijarro-Ordonez et al. (working paper): complex residual models in the 550 largest stocks, net Sharpe about 1 to 2016.
  - Avellaneda-Lee: the simple sector-ETF residual rule degraded after 2002.
- **Leg:** negative residual shocks unwind faster. **Costs: high.**
- **Verdict: ALIVE** (carried over). No independent US top-200 test after 2016 was found.

### SP13. Long-term reversal

- **Definition (CZ).** "Stock return between months t-36 and t-13"; long the lowest. Monthly (CZ holds 1 month). De Bondt and Thaler formed on 3-5 years.
- **Original.** De Bondt and Thaler (1985), "Does the Stock Market Overreact?", *JF* 40(3):793-805. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v40y1985i3p793-805.html): title confirmed, no abstract on the page.
  - CZ row: 1929-1982, EW, t = 3.29 (CAPM alpha). The return field reads 0.105; units are unclear.
  - CZ's medium-run version (months t-18 to t-13) is graded "3_distant".
- **Later.**
  - Fama and French (1996): long-term past return is among the anomalies that "largely disappear" in the three-factor model (abstract). So much of it is value.
  - Conrad and Yavuz (2017), *Review of Finance* 21(2):555-581 ([IDEAS](https://ideas.repec.org/a/oup/revfin/v21y2017i2p555-581..html), abstract): stocks that drive momentum do not reverse later. Others do, and size and book-to-market separate them.
  - Hjalmarsson (carried over): Sharpe 0.59 (1951-2008) and 0.64 (1999-2008), EW, so it held up in EW deciles.
  - Night-sorted portfolios show only long-run reversal, −0.45% a month (Barardehi et al., carried over, secondary).
  - UNVERIFIED (search summary): reversal "no longer found" among big, low-arbitrage-cost stocks.
- **Costs:** low. **Data:** the first value is about 2019.
- **Verdict: CONTESTED.** It persisted in EW deciles to 2008, but much of it is explained by value, and a search summary says it is absent in big stocks.

---

## Part 3. Night and day (all carried over from the 11-29 night-and-day note; nothing re-opened)

### SP14. Overnight-return persistence

- **Definition.** Average daily night return (dividend-adjusted, dividend in the night) over the past month (Lou-Polk-Skouras) or week (Aboody et al.). The documented edge is in *future nights*. Close-to-close, the halves cancel: next week's night spread is 1.76 points against 0.26 close-to-close (Aboody).
- **Size.**
  - Lou-Polk-Skouras, 1993-2013, VW: 10-1 night spread **3.47% a month, t = 16.6**; 1.88% (t = 8.8) with midquote opens.
  - Aboody et al.: largest size decile 1.32 points a week (t = 23.5).
  - Glasserman et al.: S&P 500 night-to-night correlation 0.29 from year to year, 2000-2021.
- **After 2014.** The Elm night-only S&P 500 long-short "would not have made any money in the last 8 years" at 1 bp per trade, to mid-2022 (PRACTITIONER).
- **Costs: high** (two auctions a day). **Verdict: WEAKENED.**

### SP15. Intraday-return persistence

- **Definition.** Cumulative day (open-to-close) return over the past month. The edge is in future days.
- **Size.** Lou-Polk-Skouras: 10-1 day spread 2.19% a month, t = 6.7; 1.35% (t = 4.9) with midquote opens. Glasserman: S&P 500 day-to-day correlation 0.19, 2000-2021.
- **Caveat.** Buying at the open pays the "hidden cost" of high opens in attention stocks (Berkman et al.).
- **Costs: high.** **Verdict: ALIVE.** Persistence is visible in S&P 500 members to 2021 as a correlation. No trading test after 2013 was found.

### SP16. Tug-of-war intensity (Akbas, Boehmer, Jiang and Koch 2022)

- **Definition.** The share of a month's days with a positive night followed by a negative day, divided by its own 12-month average; long the highest. Monthly; the effect lasts up to six months.
- **Size (secondary).** EW about 0.92% a month, 1993-2017. **Biggest stocks 0.43%** against 0.97% in the smallest.
- **Replications.** Confirmed for the US and Canada; fails in five other G7 markets and in China.
- **Costs:** medium. **Verdict: WEAKENED.** The effect is weakest in the biggest stocks, and the sample ends in 2017.

### SP17. Day-sourced momentum (Barardehi, Bogousslavsky and Muravyev 2022, working paper)

- **Definition.** Momentum and short-term reversal computed from past *intraday* returns only.
- **Size (secondary).** Sorted on past day returns: one-month reversal −1.41% a month and momentum +1.17% (three-factor alphas), 1963-2019. Sorted on night returns: only long-run reversal.
- **Related.** Lou-Polk-Skouras: 12-1 momentum's profit is *realised* at night, 0.98% a month (t = 3.8), against −0.02% by day.
- **Costs:** medium. **Verdict: CONTESTED.** One working paper, no size split seen, nothing after 2019.

---

## Part 4. Risk family

### SP18. Low beta / betting against beta

- **Definition (CZ coding of Frazzini-Pedersen).**
  - Beta = correlation × (stock volatility ÷ market volatility).
  - The correlation comes from overlapping 3-day returns over five years (at least three); the volatilities from daily returns.
  - Long-only form: hold the lowest-beta stocks. Monthly.
  - The original BAB levers the low-beta leg and shorts the high-beta leg.
- **Original.** Frazzini and Pedersen (2014), "Betting against beta", *JFE* 111(1):1-25. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v111y2014i1p1-25.html), abstract only. AQR authors.
  - High beta goes with low alpha in US equities, 20 other equity markets, Treasuries, corporate bonds and futures.
  - BAB earns significant risk-adjusted returns and does poorly when funding tightens.
  - CZ row: 1929-2012, EW, **0.7% a month, t = 7.12**, graded "2_likely / 3_distant".
- **Large caps.** Baker, Bradley and Wurgler (2011), *FAJ* 67(1):40-54 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v67y2011i1p40-54.html), abstract), 1968-2008. Low-beta and low-volatility portfolios beat high ones "whether ... all stocks or only large caps". $1 in the lowest-beta portfolio grew to $60.46 and in the highest-beta portfolio to $3.77.
- **Conflict.**
  - Novy-Marx and Velikov (2022), "Betting against betting against beta", *JFE* 143(1):80-106 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v143y2022i1p80-106.html), abstract). BAB's performance comes from construction choices that effectively equal-weight. Each dollar in BAB puts about **$1.05 in the bottom 1% of stocks by market value**. After costs it still earns, but through profitability and investment tilts.
  - Bali, Brown, Murray and Tang (2017), *JFQA* 52(6):2369-2397 ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i06p2369-2397_00.html), abstract): lottery demand explains the beta anomaly; it disappears after controlling for it and is concentrated in low-institutional-ownership stocks.
  - Cederburg and O'Doherty (2016), "Does It Pay to Bet Against Beta? On the Conditional Performance of the Beta Anomaly", *JF* 71(2):737-774 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v71y2016i2p737-774.html)): title confirmed, no abstract. **Content UNVERIFIED.**
- **Night and day.** Beta is priced positively at night and negatively by day (Hendershott et al., carried over).
- **Leg:** the high-beta (short) side, per the lottery-demand reading. **Costs:** low.
- **Verdict: CONTESTED.** Large-cap support runs to 2008. A 2022 peer-reviewed critique ties BAB's strength to microcaps, and a 2017 paper attributes it to lottery demand.

### SP19. Low total volatility

- **Definition.** Standard deviation of daily returns over a trailing window: one month of daily data in Ang et al.; longer windows in practitioner versions (Blitz-van Vliet's window is not on any opened page). Long the lowest. Monthly.
- **Sources.**
  - Ang, Hodrick, Xing and Zhang (2006), *JF* 61(1):259-299 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v61y2006i1p259-299.html), abstract). CZ's "RealizedVol" row for this paper (CAPM-residual volatility): 1963-2000, VW, 0.97% a month, t = 2.86.
  - Baker, Bradley and Wurgler (2011), above: $1 in the lowest-volatility portfolio grew to $59.55 in 1968-2008, and to $0.58 in the highest. The result holds in large caps.
  - Blitz and van Vliet (2007), "The Volatility Effect", *JPM*: SSRN 980865 returned 403. A 12% annual alpha spread for global large caps, 1986-2006, is a search summary only, **UNVERIFIED**. Robeco authors.
  - Baltussen, Blitz and van Vliet (2020), "The Volatility Effect Revisited", *JPM* 46(2) ([EUR repository](https://repub.eur.nl/pub/131601), abstract). PRACTITIONER authors (Robeco sells low-volatility funds).
    - The effect is persistent across time and markets. Volatility is the main driver.
    - Low-risk investing needs little trading. Low-risk indexes are suboptimal and can become crowded.
    - "Little evidence that the low-risk effect is being arbitraged away."
- **Fund.** Invesco S&P 500 Low Volatility ETF (SPLV), launched 2011: +337% since its IPO ([Motley Fool quote page](https://www.fool.com/quote/nysemkt/splv/), opened, undated). The S&P 500's figure was not on the page. That it lagged the S&P 500, mostly since 2020, is a search summary only (UNVERIFIED).
- **Leg:** high-volatility losers carry it (Stambaugh-Yu-Yuan reading; Bogousslavsky: the short leg drives the night pattern, carried over). **Costs: low.**
- **Caveat.** It is a *risk-adjusted* effect. In strong markets the low-volatility leg can trail in raw return.
- **Verdict: ALIVE.** It holds in large caps to 2008 in a peer-reviewed test, and a 2020 practitioner review finds it persistent. No independent post-2008 large-cap number was opened.

### SP20. Low idiosyncratic volatility

- **Definition (CZ coding).** Standard deviation of residuals from a three-factor regression on the past month of daily data. The lab would use residuals against SPY and the sector SPDR. Long the lowest. Monthly.
- **Original.** Ang, Hodrick, Xing and Zhang (2006), above: "extremely low" returns for high idiosyncratic volatility. CZ row: 1963-2000, VW quintiles, **1.06% a month (three-factor alpha), t = 3.1**.
  - Ang et al. (2009), *JFE* 91(1):1-23 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v91y2009i1p1-23.html), abstract): the extreme-quintile spread is −1.31% a month across 23 developed markets, significant in each G7 country.
- **Conflict.**
  - Bali and Cakici (2008), *JFQA* 43(1):29-58 ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v43y2008i01p29-58_00.html), abstract): no robustly significant relation. The result depends on data frequency, weighting, breakpoints and size, price and liquidity screens.
  - Stambaugh, Yu and Yuan (2015), *JF* 70(5):1903-1948 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v70y2015i5p1903-1948.html), abstract): the relation is negative among overpriced stocks (more so if hard to short) and positive among underpriced ones. Sentiment strengthens the negative side.
  - Bali, Cakici and Whitelaw (2011): adding MAX reverses the relation.
- **Leg:** short (overpriced, hard-to-short stocks). **Costs:** medium (one-month window).
- **Verdict: CONTESTED.** Strong internationally, not robust to value weighting and NYSE breakpoints in the US, and largely a short-leg effect.

### SP21. MAX (lottery demand)

- **Definition (CZ).** "Maximum of daily returns over the previous month"; long the lowest. Monthly.
- **Original.** Bali, Cakici and Whitelaw (2011), "Maxing out: Stocks as lotteries and the cross-section of expected returns", *JFE* 99(2):427-446. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v99y2011i2p427-446.html), abstract only.
  - The lowest-MAX decile beats the highest by more than 1% a month, raw and risk-adjusted, after controls for size, value, momentum, short-term reversal, liquidity and skewness.
  - CZ row: 1962-2005, **VW deciles, 1.03% a month, t = 2.83**.
- **Later.** Lottery demand explains the beta anomaly and is concentrated in low-institutional-ownership stocks (Bali et al. 2017). In Taiwan the lottery anomaly sits mostly in stocks far from their 52-week highs (Wang and Lien 2023, carried over).
- **Large caps:** VW significant in sample; no post-2005 large-cap test opened. **Leg:** short. **Costs:** medium.
- **Verdict: CONTESTED.** VW significant to 2005, but no test after the original sample was opened, and later work locates lottery demand in low-institutional-ownership stocks.

### SP22. Daily-return skewness

- **Definition (CZ).** Skewness of daily returns over the previous month; long the lowest. Monthly.
- **Source.** CZ row, citing Bali, Engle and Murray (2016 book; CZ lists 2015), *Empirical Asset Pricing: The Cross Section of Stock Returns*, Wiley. The book's details come from a search summary only (UNVERIFIED). 1963-2012, EW quintiles, **0.47% a month, t = 4.01**; the factor-residual version is t = 4.35.
- **Related.** The MAX effect survives a skewness control (Bali, Cakici and Whitelaw 2011).
- **Large caps:** only EW reported; no VW or post-2012 test found. **Costs:** medium.
- **Verdict: CONTESTED.** EW-only evidence from a textbook; untested in large caps.

### SP23. Intraday realized skewness (weekly)

- **Definition.** Realized skewness of a week's intraday returns. The lab has 15-minute bars, about 26 a day; the paper's sampling frequency is not on the opened page. Long the lowest-skewness decile; weekly.
- **Original.** Amaya, Christoffersen, Jacobs and Vasquez (2015), "Does realized skewness predict the cross-section of equity returns?", *JFE* 118(1):135-167. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v118y2015i1p135-167.html), abstract only.
  - The lowest-skewness minus highest-skewness decile earns **about 19 bp the following week, t = 3.70**, not explained by the Fama-French and Carhart factors.
  - Realized kurtosis is weakly positive. Realized volatility has no strong relation.
- **Later:** no post-publication test found. **Large caps:** not on the page. **Costs: high** (weekly).
- **Verdict: CONTESTED.** One study; untested after publication.

### SP24. Co-skewness

- **Definition (CZ).** Sample co-skewness of the demeaned stock and market excess returns over 60 months; long the most negative. Monthly.
- **Original.** Harvey and Siddique (2000), "Conditional Skewness in Asset Pricing Tests", *JF* 55(3):1263-1295 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v55y2000i3p1263-1295.html), abstract).
  - Systematic skewness earns about **3.60% a year**. Momentum is linked to skewness.
  - CZ row: 1964-1993, VW, about 0.3% a month, **t = 1.96** (borderline).
  - A related co-skewness row (Ang, Chen and Xing 2006): EW t = 2.76. That paper's title was not confirmed on an opened page.
- **Later:** none found. **Data:** 60 months, so the first value is about 2021. **Costs:** low.
- **Verdict: CONTESTED.** Borderline t in the original; no later test opened.

---

## Part 5. Liquidity and volume family

### SP25. Amihud illiquidity

- **Definition (CZ).** "Past twelve month average of daily |return| ÷ dollar volume"; long the most illiquid. Monthly or yearly.
- **Original.** Amihud (2002), *JFM* 5(1):31-56 ([IDEAS](https://ideas.repec.org/a/eee/finmar/v5y2002i1p31-56.html), no abstract; abstract read on the [NYU working-paper record](https://archive.nyu.edu/handle/2451/27420)). The effect of illiquidity is "stronger for small firm stocks". CZ row: 1964-1997, NYSE, price above $5, regression **t = 6.6**.
- **Later.**
  - Harris and Amato (2019), *Critical Finance Review* 8(1-2):173-202 ([EconPapers](https://econpapers.repec.org/RePEc:now:jnlcfr:104.00000058), abstract): the original reproduces, but recent data show a "much weaker relation". Simpler measures do as well.
  - Ben-Rephael, Kadan and Wohl (2015), "The Diminishing Liquidity Premium", *JFQA* 50(1-2):197-229 ([IDEAS](https://ideas.repec.org/a/cup/jfinqa/v50y2015i1-2p197-229_00.html), abstract): the characteristic liquidity premium fell over four decades. Recently it is significant **only among the smallest stocks**.
- **Costs:** low. **Verdict: DEAD** in large caps.

### SP26. Share turnover

- **Definition (CZ).** Share volume over 3 months ÷ (3 × shares outstanding); long low turnover. **missing: shares outstanding.**
- **Original.** Datar, Naik and Radcliffe (1998), "Liquidity and stock returns: An alternative test", *JFM* 1(2):203-219 ([IDEAS](https://ideas.repec.org/a/eee/finmar/v1y1998i2p203-219.html), no abstract). CZ row: 1962-1991, NYSE, regression **t = 8.86**.
- **Later:** category-level evidence only (Ben-Rephael et al.; Hou-Xue-Zhang). No turnover-specific large-cap test was opened. In large caps, turnover's main documented role is as a *conditioner* of the one-month return (SP08), not a level effect.
- **Verdict: DEAD** in large caps, inferred from the category evidence.

### SP27. High-volume return premium (volume shock)

- **Definition.** A day's or week's volume ÷ its trailing average (Gervais et al. use a formation window and a reference period; details carried over). Long the top shock group; hold one month.
- **Sources.**
  - Gervais, Kaniel and Mingelgrin (2001), *JF*: unusually high day or week volume is followed by higher returns over the next month (carried over).
  - Kaniel, Ozoguz and Starks (2012), "The high volume return premium: Cross-country evidence", *JFE* 103(2):255-279 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v103y2012i2p255-279.html), abstract): present in 41 countries, not explained by risk or liquidity, in line with investor recognition (visibility).
- **Later (carried over).**
  - Wang, Qian and Wang (2018): out of sample, mainly before 2000, about 0.73% a year.
  - A CFA digest (Australia): large firms benefit less.
  - Llorente et al. (snippet): larger firms mostly reverse after high-volume days.
  - Cartea et al. (2025, secondary): after the largest shocks, higher *overnight* returns, 17% a year VW against 71% EW, 2000-2022.
- **Leg:** long. **Costs:** medium.
- **Verdict: WEAKENED.** Found in other markets, but small after 2000 out of sample and weaker in large firms.

### SP28. Dollar volume

- **Definition (CZ).** Log of (volume × price), lagged two months; long the lowest. Monthly.
- **Original.** Brennan, Chordia and Subrahmanyam (1998), "Alternative factor specifications, security characteristics, and the cross-section of expected stock returns", *JFE* 49(3):345-373 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v49y1998i3p345-373.html), no abstract). CZ row: 1966-1995, regression t = 2.86.
- **Later.** In a top-200 pool, dollar volume is mostly a size proxy. The size theme replicates poorly (Jensen-Kelly-Pedersen, carried over), and the liquidity premium survives only in the smallest stocks.
- **Verdict: DEAD** in large caps, inferred.

### SP29. Variability of trading volume

- **Definition (CZ).** "Rolling standard deviation of monthly trading volume over the past 36 months (at least 24)". Chordia et al. also use the variability of dollar volume and turnover. Long low variability. Monthly.
- **Original.** Chordia, Subrahmanyam and Anshuman (2001), "Trading activity and expected stock returns", *JFE* 59(1):3-32 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v59y2001i1p3-32.html), no abstract). CZ rows: 1966-1995, NYSE: volume t = 3.56; turnover t = 3.74.
- **Later:** none found. The Hou-Xue-Zhang category failure rate (93% of liquidity variables) is the only later evidence that applies.
- **Verdict: CONTESTED.** No signal-specific later test.

---

## Part 6. Seasonality family

### SP30. Same calendar month (Heston and Sadka 2008; carried over, plus CZ rows)

- **Definition (CZ).** The average return in the same calendar month over years 2-5 back ("MomSeason"), or in the same month last year ("MomSeasonShort"); long the highest. Monthly. A different set of stocks every month.
- **Size (CZ rows, 1965-2002, EW deciles).**
  - Years 2-5: **0.67% a month, t = 5.35**.
  - Year 1: 1.15%, t = 7.6.
  - Years 6-10: 0.68%, t = 6.15.
  - The other months of years 2-5 *reverse*: −1.25%, t = 5.6. That is the seasonal reversal of Keloharju et al.
- **Later (carried over).**
  - Keloharju, Linnainmaa and Nyberg (2021): seasonalities and seasonal reversals add up to zero over the year.
  - Jensen-Kelly-Pedersen: seasonality is one of three low-replication themes (secondary).
  - Blitz et al. (2023) include same-month seasonality in their global large/mid composite to 2021.
- **Data:** about ten annual lags exist by 2026. **Costs: high.**
- **Verdict: CONTESTED.**

### SP31. Same weekday (Da and Zhang 2024, working paper; carried over)

- **Definition.** Each stock's average return on the coming weekday over months t-12 to t-1. VW decile long-short, reformed daily.
- **Size.** 2.05% a month gross, 1963-2021, excluding stocks under $5 and the bottom NYSE size decile (secondary). No costs. About 70% of momentum is same-weekday continuation.
- **Costs: high** (daily). **Verdict: CONTESTED.** A single unpublished source with no independent test.

---

## Part 7. Technical and price-level signals

### SP32. Trend factor (Han, Zhou and Zhu 2016)

- **Definition.**
  - Each month, compute moving averages of daily prices over several lengths covering short, intermediate and long horizons, each divided by the current price.
  - Fit a monthly cross-sectional regression of returns on them.
  - Forecast each stock's next-month return with averaged past coefficients. Sort into quintiles (CZ: EW quintiles). Monthly.
  - **The exact lengths and averaging window are in the paper's sections 2.1-2.2, which I did not read (UNVERIFIED).** CZ applies filters of price above $5 and size above the bottom NYSE decile.
- **Original.** "A trend factor: Any economic gains from using information over investment horizons?", *JFE* 122(2):352-375. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v122y2016i2p352-375.html), abstract only.
  - It more than doubles the Sharpe ratios of the short-term reversal, momentum and long-term reversal factors.
  - In the financial crisis it earned **+0.75% a month** while the market lost −2.03%, short-term reversal −0.82%, momentum −3.88% and long-term reversal +0.03%.
  - CZ row: 1930-2014, EW, **1.63% a month, t = 15.0**.
- **Later.**
  - Only a Chinese extension that adds volume (search summary, UNVERIFIED).
  - Moving-average rules work best outside large stocks (Marshall et al. 2017, carried over).
- **Correlations:** it combines short-term reversal, momentum and long-term reversal by design.
- **Costs:** medium. **Verdict: CONTESTED.** Very strong in EW in sample; no post-publication or large-cap test found.

### SP33. Moving-average distance (21-day ÷ 200-day)

- **Definition.** The 21-day moving average of the adjusted close ÷ its 200-day moving average; long the highest. Monthly.
- **Original.** Avramov, Kaplanski and Subrahmanyam (2021), "Moving average distance as a predictor of equity returns", *Review of Financial Economics* 39(2):127-145. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/wly/revfec/v39y2021i2p127-145.html), abstract only.
  - Hedge portfolios earn about **9% a year VW alpha**, beyond momentum, 52-week highs and profitability. The payoff survives institutional trading costs.
  - **The long leg is stronger.**
  - [UCLA Anderson Review](https://anderson-review.ucla.edu/moving-average) (opened): monthly US data from mid-1977 to October 2015; anchoring on the 200-day average.
- **Later:** none found. **Costs:** medium.
- **Verdict: CONTESTED.** VW and long-leg evidence in sample; no test after 2015 found.

### SP34. Nominal share price

- **Definition.** The log of the *unadjusted* share price (CZ: "log of the absolute share price"). The lab's adjusted closes are scaled back for splits, so the raw price must be rebuilt from the corporate-actions split history. Monthly.
- **Sources.**
  - Blume and Husic (1973), "Price, Beta, and Exchange Listing", *JF* 28(2):283-299 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v28y1973i2p283-99.html), no abstract). CZ row: 1932-1971, EW, regression t = 2.9, with lower prices earning more.
  - Birru and Wang (2015), "The Nominal Price Premium", Ohio State Dice Center WP 2015-15 ([IDEAS](https://ideas.repec.org/p/ecl/ohidic/2015-15.html), abstract).
    - Investors are too optimistic about low-priced stocks. A strategy that avoids the mechanical link between price and expected return earns a four-factor alpha of **85 bp a month VW** (88 EW).
    - **Raw price does not robustly predict returns.** The effect is stronger in hard-to-arbitrage stocks and after high sentiment, and is distinct from MAX, idiosyncratic volatility and skewness.
    - The page does not state which leg is long; the framing implies low-priced stocks underperform (my inference).
  - The *JFE* 2016 "Nominal price illusion" (skewness overestimated for low-priced stocks) is a search summary only (UNVERIFIED).
- **Costs:** low. **Verdict: CONTESTED.** The old sign and the newer construction point in opposite directions, and raw price alone does not robustly predict.

### SP35. Prospect-theory value

- **Definition.** The prospect-theory value of the stock's past monthly return distribution; long the lowest. Monthly. The window and the parameters are in the paper, which I did not read (UNVERIFIED).
- **Original.** Barberis, Mukherjee and Wang (2016), "Prospect Theory and Stock Returns: An Empirical Test", *RFS* 29(11):3068-3107 ([IDEAS](https://ideas.repec.org/a/oup/rfinst/v29y2016i11p3068-3107..html), abstract). High values predict lower returns in the US and in a majority of 46 other markets.
- **Later:** no independent post-publication test found. **Costs:** low.
- **Verdict: CONTESTED.**

---

## Part 8. Correlations and clusters (how many independent bets the 35 are)

Each cluster below names the sources for the links. "My inference from the definitions" marks links I derived and did not read.

1. **Momentum cluster** (SP01-SP08, SP32, SP33; SP17 is a momentum variant measured on day returns).
   - Industry momentum explains much of stock momentum (Moskowitz-Grinblatt).
   - The 52-week high dominates past returns (George-Hwang).
   - 12-1 contains the 12-7 window (definitions).
   - Time-series momentum and moving-average rules are equivalent (Levine-Pedersen). The trend factor and moving-average distance are moving-average signals (definitions).
   - Information discreteness conditions momentum (Da et al.; Lim et al.).
   - Short-term momentum sits with winners near the 52-week high (Chen-Stivers-Sun).
   - Same-month year-1 seasonality uses month t-12, which is inside the 12-1 window (my inference from the definitions).
2. **Short-term reversal cluster** (SP09-SP12).
   - These share one mechanism, liquidity provision. The residual and industry-adjusted forms remove the systematic part, which *continues* (Baldi-Lanfranchi et al.).
   - **Negative link to momentum:** monthly reversal and longer-term momentum profits are negatively related across countries and over time (Jegadeesh, Luo, Subrahmanyam and Titman 2025, carried over).
   - 12-1 momentum skips the last month to avoid the reversal (definition).
   - The US 12-7 echo is partly month −2 reversal (Goyal-Wahal).
3. **Low-risk and lottery cluster** (SP18-SP24, and SP34-SP35 partly).
   - MAX reverses the idiosyncratic-volatility relation (Bali-Cakici-Whitelaw).
   - Lottery demand explains low beta (Bali et al. 2017).
   - Low volatility and low beta move together (Baker-Bradley-Wurgler).
   - The nominal-price effect is distinct from MAX, idiosyncratic volatility and skewness (Birru-Wang 2015).
   - Co-skewness is linked to momentum (Harvey-Siddique).
4. **Liquidity and size cluster** (SP25, SP26, SP28, SP29). All are size and liquidity proxies. The illiquidity effect is "stronger for small firms" (Amihud).
5. **Night and day cluster** (SP14-SP17).
   - The night and day halves pull against each other: night-to-day correlation −0.26 (Glasserman).
   - Momentum's profit is realised at night (Lou-Polk-Skouras), so SP01 and SP14 share nights.
   - High beta earns at night and low beta by day (Hendershott et al.), linking SP18 to this cluster.
6. **Seasonality cluster** (SP30, SP31). Same-weekday continuation is about 70% of momentum (Da-Zhang, secondary), which links SP31 to cluster 1.
7. **Long-term reversal** (SP13). Largely value (Fama-French 1996). Momentum stocks do not reverse (Conrad-Yavuz).

The volume-shock premium (SP27) sits between the volume and night clusters: its large-stock payoff is reported in overnight returns (Cartea et al., secondary).

**ARITHMETIC on breadth (from the stacking note's formula, not a measurement).** If the 35 signals reduce to about 7 roughly independent clusters, √7 ≈ 2.6, against √35 ≈ 5.9 if all 35 were independent. Green-Hand-Zhang's count (2 independent characteristics since 2003) suggests the lower end.

## State variables named by the literature

- **Market state.**
  - Momentum is stronger in rising and less volatile markets (Goyal-Jegadeesh-Subrahmanyam 2025).
  - It crashes in panic states after market falls with high volatility (Daniel-Moskowitz).
  - Its risk is predictable and scaling helps (Barroso-Santa-Clara).
  - Time-series momentum is conditional on the market state (Lim et al.).
- **Sentiment.**
  - Short legs pay after high sentiment (Stambaugh-Yu-Yuan 2012).
  - The negative idiosyncratic-volatility side strengthens with sentiment (Stambaugh-Yu-Yuan 2015).
  - The nominal-price effect is stronger after high sentiment (Birru-Wang).
  - Time-series momentum depends on sentiment (Lim et al.).
- **Funding constraints:** BAB does poorly when funding tightens (Frazzini-Pedersen).
- **VIX and liquidity-provider stress:** reversal pays more when VIX is high, and loses on volatility jumps (carried over).
- **Turnover level:** it flips the sign of the one-month return (Medhat-Schmeling). Not measurable here.
- **Information discreteness:** continuous moves continue (Da et al.; Lim et al.). Measurable.
- **Institutional ownership:** lottery-driven beta effects sit in low-ownership stocks (Bali et al. 2017); overnight persistence is stronger with low ownership (Aboody). Not measurable.
- **Earnings announcements:** reversal is weaker after them (Jegadeesh et al. 2025). The lab can date them from 8-K item 2.02.
- **Era.**
  - US momentum and value Sharpe ratios fell after 2000 (Ang 2022).
  - Anomalies roughly halved after decimalisation (Chordia et al., carried over).
  - Predictability fell in 2003 (Green-Hand-Zhang).
  - Morningstar's 2002 reform is a proposed cause (UNVERIFIED).
- **Size:** the liquidity premium remains only in the smallest stocks (Ben-Rephael et al.). Size-adjusted Sharpe ratios in the top 500 are 0.80 times those of all stocks (Falck et al., carried over).

## Conflicting findings, collected

- Momentum after 2000: near-zero Sharpe (Ang 2022; Hjalmarsson) against "only 2009" (AQR, UNVERIFIED) and the absence of myths (AQR 2014).
- 12-7 echo: US and VW (Novy-Marx) against none in 37 countries and a month −2 reversal artefact (Goyal-Wahal).
- Time-series momentum: across sizes (Lim et al.) against best outside large stocks (Marshall et al.).
- Betting against beta: robust everywhere (Frazzini-Pedersen; Baker-Bradley-Wurgler) against a microcap construction artefact (Novy-Marx-Velikov) and lottery demand (Bali et al. 2017).
- Idiosyncratic volatility: robust internationally (Ang et al. 2009) against not robust to weighting and breakpoints (Bali-Cakici) and subsumed by MAX (Bali-Cakici-Whitelaw).
- Residual and industry reversal after 2002: alive (Blitz 2013, 2023; Dai et al.) against unprofitable at institutional costs (Do-Faff).
- Long-term reversal: persisting in EW deciles to 2008 (Hjalmarsson) against explained by value (Fama-French 1996) and absent in big stocks (UNVERIFIED).
- Nominal price: lower price, higher return (Blume-Husic) against overpriced low-priced stocks (Birru-Wang 2015) and raw price not robust (same).
- Blitz et al. (2023) single-signal alpha: 5-8% against 6-8% in the two earlier notes.
- Short-term momentum against short-term reversal in high-turnover large stocks (carried over).

## Considered, not catalogued (and why)

- **End-of-day reversal** (Baltussen-Da-Soebhag; Vidovich-Zerjal 2026): a 30-minute hold. WEAKENED in the most traded names (carried over). Registry H014 is AWAITING_DATA.
- **Same-half-hour periodicity** (Heston-Korajczyk-Sadka): a half-hour hold. ALIVE gross, DEAD net (carried over).
- **RSI(2) and IBS pullbacks:** practitioner forms of SP09 (carried over). D02 REJECTED.
- **Downside beta** (Ang-Chen-Xing): the CZ row is a placebo, t = 0.6.
- **Price delay** (Hou-Moskowitz 2005) and **volume trend** (Haugen-Baker 1996): CZ rows only, EW, graded "3_distant" and "2_fair". Not opened beyond the catalog.
- **Capital-gains overhang, size, volume-conditioned momentum (Lee-Swaminathan):** missing shares outstanding. Not opened today.
- **Earnings-announcement and filing-event signals:** they use EDGAR dates, not prices, so they belong to another part of the stacking catalog.

## Could not verify

- No PDF was read. Every peer-reviewed paper opened today was read at abstract level.
- The CZ numbers are the original papers' figures as CZ recorded them; I did not check them against the papers.
- These were not on any opened page: the ID formula (SP06); the trend factor's moving-average lengths and coefficient window (SP32); the prospect-theory window (SP35); the volatility window in Blitz-van Vliet (SP19); and the residual-reversal scaling in Blitz et al. 2013 (SP12).
- Search summaries only:
  - MTUM's since-inception returns against its index, and its comparison with the S&P 500.
  - SPLV against the S&P 500 (+306% against +418%; 8.92% against 10.55% over ten years; the lag since 2020).
  - The AQR "Momentum loses its momentum" claim.
  - NBER w28624 (403).
  - The Ehsani-Linnainmaa claim that industry momentum "stops working".
  - Long-term reversal absent in big stocks.
  - The Bali-Engle-Murray book details.
  - The Birru-Wang 2016 *JFE* content.
  - Blitz-van Vliet's 12% figure.
  - The Lim et al. 0.50% to 1.15% figures.
- Abstract pages without abstracts (title confirmed only): Amihud (*JFM*), Datar-Naik-Radcliffe, Brennan-Chordia-Subrahmanyam, Chordia-Subrahmanyam-Anshuman, De Bondt-Thaler, Blume-Husic, Cederburg-O'Doherty.
- Blocked: SSRN (403), PortfoliosLab (403), NBER w28624 (403). Alpha Architect was not tried (403 in earlier notes).
- Not found (UNVERIFIED as negatives):
  - Any post-2016 test of these signals on the US top 200.
  - Post-publication tests of the trend factor, moving-average distance, prospect-theory value, intraday realized skewness and co-skewness in large caps.
  - Novy-Marx-Velikov's per-anomaly turnover figures. The cost classes in this file are my categorisation from rebalance frequency and window length.

```yaml
catalog:
  - id: SP01
    name: "Price momentum, 12-1"
    family: momentum
    definition: "Cumulative return from the adjusted close 252 sessions ago to the adjusted close 21 sessions ago; rank the universe; long the top group"
    rebalance: monthly
    holding: "1 month (original overlaps 3-12 months)"
    sources: ["Jegadeesh-Titman 1993 JF (CZ row t=3.74 EW)", "Jegadeesh-Titman 2001 JF", "Fama-French 1996 JF", "Fama-French 2008 JF", "Israel-Moskowitz 2013 JFE (carried over)", "Asness et al. 2014 JPM (AQR)", "Daniel-Moskowitz 2016 JFE (carried over)", "Barroso-Santa-Clara 2015 JFE", "Patton-Weller 2020 JFE", "Ang 2022 SSRN via CXO", "Hjalmarsson 2009 Fed IFDP (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Persisted in the 1990s (JT 2001); US Sharpe 0.85 before 2000 vs 0.08 after, gross (Ang 2022 via CXO); 0.78 to 0.38 in 1999-2008 EW (Hjalmarsson); 2009 crash; mutual funds earn nothing net of implementation costs (Patton-Weller)"
    large_caps: "Pervasive across size groups in sample (Fama-French 2008; Israel-Moskowitz); night-earned and stronger above median size to 2013 (Lou-Polk-Skouras); no opened post-2000 large-cap-only figure; MTUM (2013) roughly matched its own index (UNVERIFIED)"
    leg: "both; no split on opened pages (AQR calls short-side dominance a myth)"
    corr_notes: "Contains SP02; overlaps SP03, SP04, SP05, SP07, SP32, SP33; negatively related to short-term reversal profits (Jegadeesh et al. 2025); profit realised at night (SP14/SP17)"
    cost_sensitivity: medium
    data: have
    lab_status: "none for stocks; fund-level relatives H009, H026 REJECTED"
  - id: SP02
    name: "Intermediate momentum, 12-7 (echo)"
    family: momentum
    definition: "Cumulative return from the close 252 sessions ago to the close about 126 sessions ago (months t-12 to t-7); long the top group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Novy-Marx 2012 JFE (CZ row VW t=5.79)", "Goyal-Wahal 2015 JFQA"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No US test after 2012 found; no echo in 37 non-US countries (Goyal-Wahal)"
    large_caps: "In sample, recent-month momentum is weaker than 12-7 especially among the largest stocks (Novy-Marx); no post-2012 large-cap test"
    leg: "not reported"
    corr_notes: "Subset of SP01's window; US echo partly month -2 reversal (Goyal-Wahal), so linked to SP10"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP03
    name: "Residual momentum"
    family: momentum
    definition: "Rolling 36-month regression of monthly excess returns on factors (lab: SPY, sector SPDR, IWM minus SPY); signal = mean of the past 11 months of residuals (lagged one month) divided by their standard deviation; long the top group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Blitz-Huij-Martens 2011 JEmpFin (CZ row EW t=8.22)", "Huij-Lansdorp 2017 ERIM note (carried over)"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Robust across global universes and out-of-sample periods (Huij-Lansdorp 2017, same research group, no numbers on page)"
    large_caps: "Not stated on opened pages; no independent US large-cap test after 2015 found"
    leg: "not reported"
    corr_notes: "Lower factor exposure and fewer crashes than SP01 (Blitz et al.); value factor in the original needs book values, so the lab's residual is an approximation"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP04
    name: "Industry momentum"
    family: momentum
    definition: "Assign each stock to one of nine sector SPDRs (inferred map); industry return = the sector fund's past 6-month return; long stocks in the top sectors (CZ: 30% quantiles, VW industry averages); one-month variant uses last month's sector return"
    rebalance: monthly
    holding: "6 months in the original (1 month for the one-month variant)"
    sources: ["Moskowitz-Grinblatt 1999 JF (CZ row EW t=4.65)", "Blitz et al. 2023 FAJ (carried over)", "Hong-Jordan-Liu 2015 PBFJ (carried over)", "Chen et al. 2019 MS (carried over)", "Novy-Marx-Velikov 2015 draft (snippet, carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "One-month version 5-8% alpha gross in global large/mid caps to 2021 (Blitz 2023); classic 6-month form not tested after 2005 in opened sources; 'stops working around 2000' is a search summary (UNVERIFIED)"
    large_caps: "No opened post-2005 large-cap test of the classic form"
    leg: "long side about two-thirds in the industry 52-week-high version (Hong-Jordan-Liu)"
    corr_notes: "Explains much of SP01 (Moskowitz-Grinblatt); one-month version plus STR is most of pairs profits (Chen et al. 2019)"
    cost_sensitivity: medium
    data: "have (sector map must be inferred; no XLC or XLRE)"
    lab_status: "none for stocks; fund-level relatives H009, H026, H036 REJECTED"
  - id: SP05
    name: "Time-series momentum in single stocks"
    family: momentum
    definition: "Long a stock while its own return over months t-12 to t-1 exceeds the T-bill return over the same window, otherwise flat (window is the literature convention; Lim et al. test several)"
    rebalance: monthly
    holding: "1 month"
    sources: ["Lim-Wang-Yao 2018 JBF", "Levine-Pedersen 2016 FAJ (carried over)", "Marshall-Nguyen-Visaltanachoti 2017 QF (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Sample 1927-2017 across subperiods; no test after 2017 found"
    large_caps: "Across firm sizes (Lim et al.) vs works best outside large stocks (Marshall et al.)"
    leg: "long/flat per stock; long-only version mostly holds the market in rising years"
    corr_notes: "Equivalent to moving-average rules (SP32, SP33); cross-sectional part overlaps SP01; conditional on SP06"
    cost_sensitivity: medium
    data: have
    lab_status: "none for stocks; fund-level relative H022 REJECTED"
  - id: SP06
    name: "Frog in the pan (information discreteness)"
    family: momentum
    definition: "ID = sign(12-1 return) x (share of negative days - share of positive days) in the 12-1 window (formula UNVERIFIED); prefer 12-1 winners with low ID (continuous moves)"
    rebalance: monthly
    holding: "1 month (original horizon not on page)"
    sources: ["Da-Gurun-Warachka 2014 RFS", "Goyal-Jegadeesh-Subrahmanyam 2025 RoF (carried over)", "Lim-Wang-Yao 2018 JBF"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Most reliable determinant of momentum internationally (Goyal et al. 2025); conditions US time-series momentum to 2017 (Lim et al.)"
    large_caps: "Not split on opened pages; untested in US large caps after 2005; its level depends on SP01"
    leg: "not reported"
    corr_notes: "A conditioner of SP01/SP05, not an independent bet; media coverage goes with discrete information"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP07
    name: "Nearness to the 52-week high"
    family: momentum
    definition: "Adjusted close divided by the highest adjusted price of the past 252 sessions; long the top 30%"
    rebalance: monthly
    holding: "6 months in the original"
    sources: ["George-Hwang 2004 JF (CZ row EW t=2.0)", "Hong-Jordan-Liu 2015 PBFJ (carried over)", "Chen-Stivers-Sun 2024 JEmpFin (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Borderline replication (t=2.0, graded likely); industry version to 2009; locates short-term momentum to 2020"
    large_caps: "No large-only post-2005 figure opened"
    leg: "long side about two-thirds (industry version)"
    corr_notes: "Dominates past returns in the original (SP01); carries high-turnover winners (SP08); lottery stocks sit far from highs (Taiwan)"
    cost_sensitivity: low
    data: have
    lab_status: "none for stocks; fund-level relative H026 REJECTED"
  - id: SP08
    name: "Short-term momentum among high-turnover stocks"
    family: momentum
    definition: "Double sort on last month's share turnover, then last month's return; long high-turnover winners"
    rebalance: monthly
    holding: "1 month"
    sources: ["Medhat-Schmeling 2022 RFS (carried over)", "Yue-Li-Ruan 2023 PBFJ (carried over)", "Chen-Stivers-Sun 2024 (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No US test after 2018; reversal only in China"
    large_caps: "Strongest among the largest stocks in sample (abstract)"
    leg: "not reported"
    corr_notes: "Opposite sign to SP10 in high-turnover stocks; sits with SP07 winners"
    cost_sensitivity: medium
    data: "missing: shares outstanding (turnover)"
    lab_status: none
  - id: SP09
    name: "One-week reversal (plain)"
    family: reversal
    definition: "Return over the past 5 sessions (optionally skipping one day); long the lowest group"
    rebalance: "weekly (or daily with overlapping weekly holds)"
    holding: "1 week"
    sources: ["Lehmann 1990 QJE (carried over)", "Conrad-Gultekin-Kaul 1997 JBES (carried over)", "de Groot-Huij-Zhou 2012 JBF (carried over)", "Fischer-Krauss 2018 EJOR (carried over)", "UTRN N-CSR (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Net +29 bp a week in the 100 largest, 1990-2009 (secondary); weak or negative in practitioner tests since 2016; UTRN lagged the S&P 500 and closed 2025"
    large_caps: "Net profit was larger in the top 100 than the top 1,500 to 2009 because costs are lower there"
    leg: "long stronger (falls unwind faster, Baldi-Lanfranchi et al.)"
    corr_notes: "Same mechanism as SP10-SP12; continuation follows within a year (Gutierrez-Kelley); much of the old effect was bid-ask bounce"
    cost_sensitivity: high
    data: have
    lab_status: "nearest D02 REJECTED (RSI(2) pullback)"
  - id: SP10
    name: "One-month reversal (plain)"
    family: reversal
    definition: "Return over the previous 21 sessions; long the lowest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Jegadeesh 1990 JF (CZ row EW t=12.44; carried over)", "Hjalmarsson 2009 (carried over)", "Medhat-Schmeling 2022 (snippet, carried over)", "Dai et al. 2024 FAJ (carried over)", "Jegadeesh et al. 2025 RFS (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Sharpe 1.45 to 0.50 in 1999-2008, EW (Hjalmarsson); tapered after 2011 and subsumed by costs (snippet, UNVERIFIED); weaker after earnings announcements"
    large_caps: "0.84% a month in large caps vs 1.41% small, 1963-2018 (snippet, UNVERIFIED); sign flips to continuation in high-turnover large stocks"
    leg: "long (liquidity-shock losers)"
    corr_notes: "Negatively related to momentum profits (Jegadeesh et al. 2025); SP01 skips this month; part of SP32"
    cost_sensitivity: high
    data: have
    lab_status: none
  - id: SP11
    name: "Industry-adjusted (within-industry) reversal"
    family: reversal
    definition: "Last month's (or last week's) return minus the stock's sector SPDR return over the same period; long the lowest group"
    rebalance: "monthly (weekly forms exist)"
    holding: "1 month (1 week for weekly forms)"
    sources: ["Da-Liu-Schaumburg 2014 MS (carried over)", "Hameed-Mian 2015 JFQA (carried over)", "Blitz et al. 2023 FAJ (carried over)", "Novy-Marx-Velikov 2016 RFS (carried over)", "Do-Faff 2012 JFR (carried over)"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Composite including it holds out of sample, after publication and long-only to 2021 (Blitz 2023); conflict: largely unprofitable after 2002 at institutional costs (Do-Faff)"
    large_caps: "Present in large, liquid stocks (Hameed-Mian; Da et al. on about 75% of market value); global large/mid caps to 2021 (Blitz)"
    leg: "long (loser side is the liquidity-shock side)"
    corr_notes: "Removes the industry part, which continues (SP04); close to SP12"
    cost_sensitivity: high
    data: "have (sector map must be inferred)"
    lab_status: "weekly forms D01, D05, R001 REJECTED; D09 FAILED_FINAL"
  - id: SP12
    name: "Residual reversal"
    family: reversal
    definition: "Last week's or month's residual return from a rolling regression on SPY and the sector SPDR, divided by residual volatility; long the lowest group"
    rebalance: "weekly or monthly"
    holding: "1 week to 1 month"
    sources: ["Blitz-Huij-Lansdorp-Verbeek 2013 JFM (carried over)", "Huij-Lansdorp 2017 (carried over)", "Baldi-Lanfranchi-Collin-Dufresne-Daniel 2026 NBER (carried over)", "Guijarro-Ordonez et al. WP (carried over)", "Avellaneda-Lee 2010 QF (carried over)"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Better than plain reversal in every market 2009-2015 (gross); simple ETF-residual rule degraded after 2002; complex residual models net Sharpe about 1 to 2016 (working paper)"
    large_caps: "Significant net of costs in large caps after 1990 (Blitz 2013 abstract); no independent US top-200 test after 2016"
    leg: "long stronger (negative residual shocks unwind faster)"
    corr_notes: "Systematic part continues while residual reverses (Baldi-Lanfranchi et al.); overlaps SP11"
    cost_sensitivity: high
    data: have
    lab_status: "weekly form D07 REJECTED"
  - id: SP13
    name: "Long-term reversal"
    family: reversal
    definition: "Return from month t-36 to month t-13; long the lowest group"
    rebalance: monthly
    holding: "1 month (CZ)"
    sources: ["De Bondt-Thaler 1985 JF (CZ row EW t=3.29)", "Fama-French 1996 JF", "Conrad-Yavuz 2017 RoF", "Hjalmarsson 2009 (carried over)", "Barardehi et al. 2022 WP (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Sharpe 0.64 in 1999-2008 EW (Hjalmarsson); largely explained by the three-factor model (Fama-French 1996); absent in big stocks (search summary, UNVERIFIED)"
    large_caps: "No opened large-cap test after 2005"
    leg: "not reported"
    corr_notes: "Largely value (needs book values to control); momentum-driving stocks do not reverse (Conrad-Yavuz); night-sorted portfolios show only this effect"
    cost_sensitivity: low
    data: "have (first value about 2019)"
    lab_status: none
  - id: SP14
    name: "Overnight-return persistence"
    family: night_day
    definition: "Average dividend-adjusted close-to-open return over the past month (or week); long the top group, held from the closing auction to the opening auction"
    rebalance: "monthly or weekly signal, daily night holds"
    holding: "nights only"
    sources: ["Lou-Polk-Skouras 2019 JFE (carried over)", "Aboody et al. 2018 JFQA (carried over)", "Glasserman et al. 2025 WP (carried over)", "Elm 2022 (PRACTITIONER, carried over)", "Lachance 2023 RFE (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Correlation 0.29 night to night in S&P 500, 2000-2021; no money at 1 bp per trade in S&P 500 since about 2014 (Elm)"
    large_caps: "Largest size decile 1.32 points a week, t=23.5, 1992-2013 (Aboody)"
    leg: both
    corr_notes: "Reverses in the day half (night-to-day correlation -0.26); close-to-close spread small (0.26 vs 1.76 points); momentum earned at night"
    cost_sensitivity: high
    data: have
    lab_status: "D04 REJECTED; D06 FAILED_FINAL"
  - id: SP15
    name: "Intraday-return persistence"
    family: night_day
    definition: "Cumulative open-to-close return over the past month; long the top group, held open to close"
    rebalance: "monthly signal, daily day holds"
    holding: "trading hours only"
    sources: ["Lou-Polk-Skouras 2019 JFE (carried over)", "Glasserman et al. 2025 WP (carried over)", "Berkman et al. 2012 JFQA (carried over)"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Day-to-day correlation 0.19 in S&P 500 members, 2000-2021; no trading test after 2013"
    large_caps: "S&P 500 members (Glasserman, correlation only)"
    leg: both
    corr_notes: "Opposite to SP14 in the other half; buying at the open pays high opens in attention stocks (Berkman)"
    cost_sensitivity: high
    data: have
    lab_status: none
  - id: SP16
    name: "Tug-of-war intensity"
    family: night_day
    definition: "Share of a month's days with a positive night followed by a negative day, divided by its own 12-month average; long the highest group"
    rebalance: monthly
    holding: "1 month (effect lasts up to 6)"
    sources: ["Akbas-Boehmer-Jiang-Koch 2022 JFE (carried over)", "Hajiyev-Keiber-Luczak 2024 QREF (carried over)", "Cheema-Chiah-Man 2022 PBFJ (carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Sample to 2017; confirmed for the US and Canada; fails in five other G7 markets and China"
    large_caps: "0.43% a month in the biggest stocks vs 0.97% in the smallest (secondary)"
    leg: "not reported"
    corr_notes: "Built from SP14/SP15 halves"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP17
    name: "Day-sourced momentum"
    family: night_day
    definition: "Momentum and short-term reversal computed from past intraday (open-to-close) returns only"
    rebalance: monthly
    holding: "1 month"
    sources: ["Barardehi-Bogousslavsky-Muravyev 2022 WP (carried over)", "Lou-Polk-Skouras 2019 JFE (carried over)"]
    evidence_tier: "T1 (working paper)"
    verdict: CONTESTED
    after_publication: "Sample 1963-2019; nothing later found"
    large_caps: "No size split seen"
    leg: "not reported"
    corr_notes: "Variant of SP01/SP10; 12-1 momentum profit realised at night (Lou-Polk-Skouras)"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP18
    name: "Low beta / betting against beta"
    family: risk
    definition: "Beta = correlation of overlapping 3-day returns with SPY over 5 years (min 3) x ratio of daily volatilities; long the lowest-beta group (long-only form; BAB levers it and shorts high beta)"
    rebalance: monthly
    holding: "1 month"
    sources: ["Frazzini-Pedersen 2014 JFE (CZ row EW t=7.12)", "Baker-Bradley-Wurgler 2011 FAJ", "Novy-Marx-Velikov 2022 JFE", "Bali-Brown-Murray-Tang 2017 JFQA", "Cederburg-O'Doherty 2016 JF (content UNVERIFIED)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "BAB strength traced to equal-weighting and microcaps ($1.05 per $1 in the bottom 1% of stocks; Novy-Marx-Velikov); explained by lottery demand (Bali et al. 2017)"
    large_caps: "Low beta beat high beta in large caps 1968-2008 (Baker-Bradley-Wurgler)"
    leg: "short leg (high beta) per the lottery-demand reading"
    corr_notes: "Overlaps SP19-SP21 (lottery demand, low volatility); beta priced positively at night and negatively by day (Hendershott et al.)"
    cost_sensitivity: low
    data: "have (first 3-year estimate about 2019)"
    lab_status: none
  - id: SP19
    name: "Low total volatility"
    family: risk
    definition: "Standard deviation of daily returns over a trailing window (one month in Ang et al.; longer in practitioner versions); long the lowest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Ang-Hodrick-Xing-Zhang 2006 JF (CZ row VW t=2.86)", "Baker-Bradley-Wurgler 2011 FAJ", "Baltussen-Blitz-van Vliet 2020 JPM (Robeco)", "Blitz-van Vliet 2007 JPM (UNVERIFIED numbers)", "SPLV fund page"]
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Persistent across time and markets and not arbitraged away (Baltussen et al. 2020, practitioner review, no numbers); SPLV lagged the S&P 500 since 2020 (search summary, UNVERIFIED)"
    large_caps: "Holds in large caps 1968-2008 (Baker-Bradley-Wurgler); global large caps 1986-2006 (UNVERIFIED)"
    leg: "short leg mostly (high-volatility stocks)"
    corr_notes: "Moves with SP18; MAX (SP21) reverses the idiosyncratic part; risk-adjusted effect, raw returns can trail in strong markets"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SP20
    name: "Low idiosyncratic volatility"
    family: risk
    definition: "Standard deviation of residuals from a regression of the past month's daily returns on factors (lab: SPY and sector SPDR); long the lowest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Ang-Hodrick-Xing-Zhang 2006 JF (CZ row VW t=3.1)", "Ang et al. 2009 JFE", "Bali-Cakici 2008 JFQA", "Stambaugh-Yu-Yuan 2015 JF", "Bali-Cakici-Whitelaw 2011 JFE"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "-1.31% a month quintile spread in 23 markets (Ang 2009); not robust to weighting, breakpoints and screens (Bali-Cakici)"
    large_caps: "Not robust with value weights and NYSE breakpoints (Bali-Cakici)"
    leg: "short (overpriced, hard-to-short stocks; Stambaugh-Yu-Yuan 2015)"
    corr_notes: "Reversed by MAX (SP21); overlaps SP19 and SP22; sentiment strengthens the negative side"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP21
    name: "MAX (lottery demand)"
    family: risk
    definition: "Maximum daily return over the previous 21 sessions; long the lowest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Bali-Cakici-Whitelaw 2011 JFE (CZ row VW t=2.83)", "Bali-Brown-Murray-Tang 2017 JFQA", "Wang-Lien 2023 NAJEF (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No test after the 2005 sample end opened; lottery demand concentrated in low-institutional-ownership stocks (Bali et al. 2017)"
    large_caps: "VW deciles 1.03% a month, t=2.83, 1962-2005; no post-2005 large-cap test"
    leg: "short (lottery stocks)"
    corr_notes: "Reverses the idiosyncratic-volatility relation (SP20); explains the beta anomaly (SP18); robust to skewness control (SP22)"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP22
    name: "Daily-return skewness"
    family: risk
    definition: "Skewness of daily returns over the previous 21 sessions; long the lowest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Bali-Engle-Murray 2016 book via CZ row (EW t=4.01; book details UNVERIFIED)", "Bali-Cakici-Whitelaw 2011 JFE"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No later test found"
    large_caps: "EW only; untested in large caps"
    leg: "not reported"
    corr_notes: "Lottery cluster with SP21 and SP20"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP23
    name: "Intraday realized skewness"
    family: risk
    definition: "Realized skewness of the past week's intraday returns (lab: 15-minute bars); long the lowest group"
    rebalance: weekly
    holding: "1 week"
    sources: ["Amaya-Christoffersen-Jacobs-Vasquez 2015 JFE"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No post-publication test found"
    large_caps: "Not on the opened page"
    leg: "not reported"
    corr_notes: "Lottery cluster; realized volatility itself has no strong relation (same paper)"
    cost_sensitivity: high
    data: have
    lab_status: none
  - id: SP24
    name: "Co-skewness"
    family: risk
    definition: "Sample co-skewness of demeaned stock and market excess monthly returns over 60 months; long the most negative group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Harvey-Siddique 2000 JF (CZ row VW t=1.96)", "Ang-Chen-Xing 2006 RFS via CZ row (EW t=2.76; title UNVERIFIED)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "None found"
    large_caps: "VW t=1.96 in 1964-1993 (borderline)"
    leg: "not reported"
    corr_notes: "Linked to momentum (Harvey-Siddique)"
    cost_sensitivity: low
    data: "have (first value about 2021)"
    lab_status: none
  - id: SP25
    name: "Amihud illiquidity"
    family: liquidity
    definition: "Average over the past 12 months of daily |return| divided by daily dollar volume; long the most illiquid"
    rebalance: monthly
    holding: "1 month to 1 year"
    sources: ["Amihud 2002 JFM (CZ row t=6.6)", "Harris-Amato 2019 CFR", "Ben-Rephael-Kadan-Wohl 2015 JFQA", "Hou-Xue-Zhang 2020 RFS (carried over)"]
    evidence_tier: T1
    verdict: DEAD
    after_publication: "Much weaker relation in recent data (Harris-Amato); premium significant only among the smallest stocks recently (Ben-Rephael et al.)"
    large_caps: "Effect stronger for small firms even in the original"
    leg: "-"
    corr_notes: "Size and liquidity proxy, with SP26, SP28, SP29"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SP26
    name: "Share turnover"
    family: liquidity
    definition: "Share volume over 3 months divided by 3 x shares outstanding; long low turnover"
    rebalance: monthly
    holding: "1 month"
    sources: ["Datar-Naik-Radcliffe 1998 JFM (CZ row t=8.86)", "Ben-Rephael-Kadan-Wohl 2015 JFQA", "Hou-Xue-Zhang 2020 RFS (carried over)"]
    evidence_tier: T1
    verdict: DEAD
    after_publication: "No signal-specific later test opened; category evidence: liquidity premium only in the smallest stocks; 93% of liquidity variables fail value-weighted"
    large_caps: "Inferred dead as a level effect; turnover matters in large caps as a conditioner (SP08)"
    leg: "-"
    corr_notes: "Liquidity cluster; conditions the sign of SP10"
    cost_sensitivity: low
    data: "missing: shares outstanding"
    lab_status: none
  - id: SP27
    name: "High-volume return premium (volume shock)"
    family: volume
    definition: "Day or week volume divided by its trailing average; long the highest-shock group"
    rebalance: "monthly (event-driven entries possible)"
    holding: "1 month"
    sources: ["Gervais-Kaniel-Mingelgrin 2001 JF (carried over)", "Kaniel-Ozoguz-Starks 2012 JFE", "Wang-Qian-Wang 2018 IRFA (carried over)", "Cartea et al. 2025 WP (secondary, carried over)"]
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Present in 41 countries (Kaniel et al.); out of sample mainly before 2000, about 0.73% a year (Wang et al.)"
    large_caps: "Large firms benefit less; larger firms mostly reverse after high-volume days (snippet); overnight version 17% a year VW vs 71% EW"
    leg: long
    corr_notes: "Visibility story; relates to SP08 and to overnight returns (SP14)"
    cost_sensitivity: medium
    data: have
    lab_status: "none for stocks; fund-level relatives H020, L06 REJECTED"
  - id: SP28
    name: "Dollar volume"
    family: liquidity
    definition: "Log of monthly dollar volume (volume x price), lagged two months; long the lowest"
    rebalance: monthly
    holding: "1 month"
    sources: ["Brennan-Chordia-Subrahmanyam 1998 JFE (CZ row t=2.86)", "Ben-Rephael-Kadan-Wohl 2015 JFQA", "Jensen-Kelly-Pedersen 2023 JF (carried over)"]
    evidence_tier: T1
    verdict: DEAD
    after_publication: "No signal-specific later test; liquidity premium only in the smallest stocks; size theme replicates poorly"
    large_caps: "Inferred dead; inside the top 200 it is mainly a size proxy"
    leg: "-"
    corr_notes: "Size and liquidity cluster with SP25, SP26"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SP29
    name: "Variability of trading volume"
    family: liquidity
    definition: "Rolling standard deviation (or coefficient of variation) of monthly volume over the past 36 months, at least 24; long low variability"
    rebalance: monthly
    holding: "1 month"
    sources: ["Chordia-Subrahmanyam-Anshuman 2001 JFE (CZ rows t=3.56 and 3.74)", "Hou-Xue-Zhang 2020 RFS (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "None found; category failure rate high (Hou-Xue-Zhang)"
    large_caps: "NYSE-only in the original; no later large-cap test"
    leg: "not reported"
    corr_notes: "Liquidity cluster"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SP30
    name: "Same calendar month seasonality"
    family: seasonality
    definition: "Average return in the same calendar month over years 2-5 back (or the same month last year); long the highest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Heston-Sadka 2008 JFE (CZ rows EW t=5.35, 7.6, 6.15; carried over)", "Keloharju-Linnainmaa-Nyberg 2016 JF and 2021 JFE (carried over)", "Jensen-Kelly-Pedersen 2023 (secondary, carried over)", "Blitz et al. 2023 FAJ (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Offset by seasonal reversals in the other months (Keloharju 2021; CZ off-season row t=5.6 reversing); low replication theme (JKP); in a global large/mid composite to 2021 (Blitz)"
    large_caps: "Across sizes in the original (carried over); no opened post-2005 large-cap figure"
    leg: "not reported"
    corr_notes: "Year-1 lag uses month t-12, inside SP01's window (my inference); same-weekday relative SP31"
    cost_sensitivity: high
    data: "have (about ten annual lags by 2026; years 2-5 from about 2021)"
    lab_status: none
  - id: SP31
    name: "Same weekday seasonality"
    family: seasonality
    definition: "Each stock's average return on the coming weekday over months t-12 to t-1; long the highest group"
    rebalance: daily
    holding: "1 day"
    sources: ["Da-Zhang 2024 SSRN WP (secondary, carried over)"]
    evidence_tier: "T1 (working paper)"
    verdict: CONTESTED
    after_publication: "Single unpublished source, 1963-2021, gross; no independent test"
    large_caps: "Value-weighted, excluding the bottom NYSE decile and stocks under $5"
    leg: "not reported"
    corr_notes: "About 70% of momentum is same-weekday continuation (secondary)"
    cost_sensitivity: high
    data: have
    lab_status: none
  - id: SP32
    name: "Trend factor (Han-Zhou-Zhu)"
    family: technical
    definition: "Moving averages of daily prices over several lengths (short, intermediate, long; exact lengths UNVERIFIED) divided by the current price; monthly cross-sectional regression; forecast with averaged past coefficients; long the top quintile"
    rebalance: monthly
    holding: "1 month"
    sources: ["Han-Zhou-Zhu 2016 JFE (CZ row EW t=15.0)", "Marshall et al. 2017 QF (carried over)"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No US post-publication test found; Chinese extension only (search summary)"
    large_caps: "EW in the original; moving-average rules work best outside large stocks (Marshall et al.)"
    leg: "not reported"
    corr_notes: "Combines short-term reversal, momentum and long-term reversal by design (SP10, SP01, SP13); +0.75% a month in the crisis when momentum lost 3.88%"
    cost_sensitivity: medium
    data: have
    lab_status: none
  - id: SP33
    name: "Moving-average distance (21-day / 200-day)"
    family: technical
    definition: "21-session moving average of the adjusted close divided by its 200-session moving average; long the highest group"
    rebalance: monthly
    holding: "1 month"
    sources: ["Avramov-Kaplanski-Subrahmanyam 2021 RFE", "UCLA Anderson Review summary"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Sample mid-1977 to October 2015; no later test found"
    large_caps: "About 9% a year value-weighted alpha; survives institutional costs (abstract)"
    leg: "long stronger"
    corr_notes: "Predicts beyond momentum and 52-week highs (abstract); moving-average family with SP05, SP32"
    cost_sensitivity: medium
    data: have
    lab_status: "none for stocks; D02 used a 200-session filter; H022 (fund ten-month average) REJECTED"
  - id: SP34
    name: "Nominal share price"
    family: price_level
    definition: "Log of the unadjusted share price (rebuild from adjusted close and split history); sign disputed"
    rebalance: monthly
    holding: "1 month"
    sources: ["Blume-Husic 1973 JF (CZ row EW t=2.9)", "Birru-Wang 2015 Dice WP"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Raw price does not robustly predict returns; a construction avoiding the mechanical link earns 85 bp a month VW alpha, stronger after high sentiment (Birru-Wang 2015)"
    large_caps: "VW alpha reported for the constructed strategy; raw price untested in large caps"
    leg: "not reported (low-priced stocks implied overvalued; my inference)"
    corr_notes: "Distinct from MAX, idiosyncratic volatility and skewness (Birru-Wang)"
    cost_sensitivity: low
    data: "have (rebuild raw price from splits)"
    lab_status: none
  - id: SP35
    name: "Prospect-theory value"
    family: price_level
    definition: "Prospect-theory value of the stock's past monthly return distribution (window and parameters in the paper, UNVERIFIED); long the lowest values"
    rebalance: monthly
    holding: "1 month"
    sources: ["Barberis-Mukherjee-Wang 2016 RFS"]
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "US plus a majority of 46 other markets in the original; no independent later test found"
    large_caps: "Not on the opened page"
    leg: "not reported"
    corr_notes: "Lottery cluster (SP21, SP22) by construction (my inference)"
    cost_sensitivity: low
    data: "have (long window; first value late in the lab's history)"
    lab_status: none
```
