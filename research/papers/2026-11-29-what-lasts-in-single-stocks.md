# What lasts: short-horizon effects in single large US stocks after publication, after costs, and since 2016

_Compiled 2026-11-29 by a research agent for league 4, question A ("What lasts"). Paper trading only. This note asks which effects in single US stocks, held from about 30 minutes to about two weeks, still exist after they were published, after realistic costs, in the largest stocks, and since 2016. It ranks families by the evidence that they persist, not by the size of their backtests._

_It builds on, and does not repeat:_
- _`2026-11-21-methods-and-base-rates.md` (headline numbers for McLean-Pontiff, Jacobs-Müller, Chen-Zimmermann, Jensen-Kelly-Pedersen, Hou-Xue-Zhang);_
- _`2026-11-21-intraday-liquidity-trend-and-niches.md` (Nagel 2012, PEAD, the end-of-day reversal, Chen-Velikov in one line);_
- _`2026-11-28-conditional-and-relative-value-reversal.md` (volume-conditioned reversal, Hameed-Mian, Da-Liu-Schaumburg, pairs, Avellaneda-Lee, the closing of the UTRN fund);_
- _`2026-11-28-half-hour-horizons-and-conditions.md` and `2026-11-28-scanning-many-stocks-intraday.md` (half-hour reversal and periodicity in large stocks, "stocks in play", news versus no-news moves);_
- _`2026-11-28-who-profits-from-trading-often.md`, `2026-11-28-universe-and-costs-for-many-stocks.md`, `2026-11-28-fair-contests-on-past-data.md` (costs, fees, selection bias)._

_Where this note adds to one of them, it says so. I did not open anything in `research/reports/`, `research/audits/` or any price file, and I looked at no backtest result of the lab._

**How the sources were read.**
- "Opened" means I loaded a page that confirms authors, year and title: an IDEAS or EconPapers record, an NBER, Federal Reserve or arXiv page, a journal or repository page, a firm page, or an SEC filing.
- **No PDF could be read.** WebFetch returns PDFs as compressed binary, and the local reader needs `pdftoppm`, which is not installed. So for almost every paper I read **the abstract only**. Full text was read for one paper (Falck, Rej and Thesmar, on ar5iv) and one primary document (the UTRN fund's annual report on SEC EDGAR).
- "(secondary)" means a summary site that I opened (CXO Advisory, Quantpedia, a CFA Institute digest, a firm's own summary). "(snippet)" means a search-engine excerpt of a page I could not open. Treat both as UNVERIFIED until checked against the paper.
- **PRACTITIONER** means not peer-reviewed: a firm's working paper, a blog, a thesis or a fund document. Some authors work at, or publish through, firms that sell the strategies they study; I say so where an opened page shows it.
- "(my arithmetic)" marks numbers I computed from sourced inputs.
- **The shared web-search budget ran out near the end of this session.** After that I only opened pages whose addresses I already had. A few leads could not be followed; they are listed at the end.

## Words used in this note

- **bp (basis point):** 0.01%. A cost of 1 bp a side means 2 bp for a round trip (buy, then sell).
- **Long-short:** buy one group of stocks and sell short another, so the market's move cancels. Almost all the academic numbers below are long-short.
- **Long leg:** the "buy" half only. The lab is long-only, and its coin-flip twin buys random stocks from the same pool. So the edge that matters is the long leg minus the pool's average. If the two legs are equally strong, that is about half the long-short spread (an assumption, used below and marked).
- **Decile / quintile:** the top or bottom 10% / 20% of stocks on a ranking.
- **Value-weighted:** each stock counts in proportion to its market value, so large stocks dominate. Equal-weighted results are usually driven by small stocks.
- **Turnover (of a stock):** shares traded divided by shares outstanding. **Turnover (of a strategy):** the share of the portfolio replaced each period.
- **Residual return:** the part of a stock's return not explained by the market, its industry or common factors.
- **Effective spread:** what a trade really pays against the midpoint of the bid and ask.
- **In sample / out of sample / post-publication:** the authors' own data period / the years after it / the years after the paper appeared.
- **t-statistic:** the effect divided by its standard error. About 2 is the usual bar; the lab asks for 2.0 for a replication and 3.0 for a new idea.

---

## What this means for league 4

These are facts about the evidence and the data. They are not recommendations, and nothing here comes from a backtest.

1. **The base rate: about half of a published effect survives after its sample, and very little survives after institutional costs.**
   - About 50% of predictability remains after the original sample, for published and for data-mined predictors alike (Chen, Lopez-Lira and Zimmermann, 2025 version).
   - Out-of-sample Sharpe ratios are about 0.57 times in-sample ones after publication, and decay is larger for later publication years (Falck, Rej and Thesmar 2022).
   - McLean and Pontiff's 97 predictors fall from 0.582% a month in sample to 0.264% after publication (CFA digest).
   - After effective spreads, post-publication decay and the trading era since the early 2000s, the average of 204 anomalies nets about 4 bp a month (Chen and Velikov 2023).
   - Part 0 has the sources.
2. **"Dead after costs" in the literature usually means dead at institutional costs. The lab's cost is far lower, so for the lab the open question is the gross edge since 2016, not the cost.**
   - Single one-month signals break even below 25 bp per one-way trade (Blitz et al. 2023). Short-term reversal is "the most constrained by trading costs" among the anomalies AQR studied (Frazzini, Israel and Moskowitz, secondary). De Groot et al. used a broker's cost model at $1 million per stock (secondary).
   - The lab's assumed cost is about 1 bp a side, 10 to 25 times lower.
   - What has almost no published test is whether the gross effects survived in the largest US stocks after 2016.
3. **In the largest stocks, the effects that come from illiquidity are weakest, and one effect runs the other way.**
   - Reversal is stronger in more volatile stocks (Dai et al. 2024) and in small caps (Medhat and Schmeling, snippet).
   - The end-of-day reversal in the full S&P 500 fell to 0.74 bp a day in 2023–2026, with the weakness concentrated in the very largest names (Vidovich and Zerjal 2026).
   - The high-volume premium is weaker in large firms (Part 4). Earnings drift has been absent in large stocks since 2006 (Martineau 2022).
   - The exception: among high-turnover stocks, last month's winners keep winning ("short-term momentum"), and this is strongest in the largest, most liquid stocks (Medhat and Schmeling 2022).
   - The lab's universe is the 200 most traded S&P 500 members. It sits exactly where the illiquidity effects are smallest. That last point is my inference from the papers, not a tested result.
4. **The same stocks carry two opposite effects, so a rule that ignores which one applies mixes them.**
   - Losers tend to bounce when the move is the stock's own (residual) and its turnover is low.
   - Winners tend to continue when turnover is high, when the stock is near its 52-week high, or when the move is shared with the market or the industry.
   - Sources: Medhat and Schmeling 2022; Chen, Stivers and Sun 2024; Baldi-Lanfranchi, Collin-Dufresne and Daniel 2026; Da, Liu and Schaumburg 2014 (11-28 note).
5. **The one fund launched to capture large-cap short-term reversal lagged the market and closed.**
   - The Vesper US Large Cap Short-Term Reversal ETF (UTRN) earned 9.85% a year at net asset value from 20 Sept 2018 to 31 Aug 2024. Its own index earned 11.43% and the S&P 500 13.55%.
   - Its turnover was 4,697% a year, and it had $23.6 million in assets. It was liquidated in March 2025 (11-28 note).
   - Caveat: the fund is equal-weighted and the S&P 500 is not, so part of the gap is the weighting.
6. **Daily long-short ranking of S&P 500 stocks on their own past returns has been near zero after costs since about 2010.**
   - Fischer and Krauss (2018), S&P 500 members, 1992–2015: "as of 2010, excess returns seem to have been arbitraged away".
   - Krauss, Do and Huck (2017) report profits "declining in recent years".
   - Khandani and Lo report that contrarian profits declined steadily from 1995 (secondary).
7. **Published evidence from after 2016 in large US stocks is thin.** I found:
   - one pre-registered preprint (end-of-day reversal, 2016–2026);
   - one peer-reviewed global study of one-month signals to 2021 (Blitz et al. 2023);
   - two working papers to 2021–2022 (Da and Zhang; Cartea et al.);
   - one fund's record (UTRN, 2018–2024);
   - one student thesis (snippet only).

   For most families, the lab's round 1 (2016–2019) and round 2 (2020–2021) will be the first look at the lab's universe. That makes them T3 evidence, not replications of a known recent result.
8. **The lab's data cannot build several of the best-documented versions.**
   - No earnings dates, so no earnings-adjusted reversal and no earnings drift.
   - No analyst revisions.
   - No shares outstanding, so no turnover and no exact market value.
   - No industry codes: industry membership would have to be inferred from prices, against the nine sector funds, or brought in from a new source.
   - Long-only, so no short leg.

### Five candidates, ranked by evidence that the effect persists (not by backtest size)

| Rank | Family | Evidence in one line | Verdict | Lab can measure? | Gross edge per trade vs 1 bp a side |
|---|---|---|---|---|---|
| 1 | **Residual (market- and industry-adjusted) short-term reversal, long the losers, held days to a month, traded with a hold band** | Several groups find it net of institutional costs in large stocks after 1990, after publication and long-only to 2021: Blitz et al. 2013 and 2023; Huij and Lansdorp 2017; Dai et al. 2024. Only the residual reverses, and drops reverse faster than rises (Baldi-Lanfranchi et al. 2026). It is stronger after market stress (Nagel 2012) | **ALIVE** in residual form. The plain form is **WEAKENED** | Partly. Residual against SPY and the sector funds: yes. Earnings and analyst adjustments: no | Historically tens of bp per week or month for the long-short book: break-even above 25 bp per one-way trade (Blitz et al.); de Groot et al. net 29 bp a week in the top 100 (secondary). Against 2 bp a round trip this is ample *if* the effect survived. No 2016+ test in US mega caps found |
| 2 | **Short-term momentum in the highest-turnover large stocks (one-month formation, one-month hold)** | One peer-reviewed study, 1963–2018: strongest in the largest stocks, survives costs (Medhat and Schmeling 2022). It sits with winners near 52-week highs (Chen, Stivers and Sun 2024). It does not exist in China (Yue, Li and Ruan 2023). No US test after 2018 found | **ALIVE** in its sample. **CONTESTED** out of sample | No direct turnover (needs shares outstanding). Dollar volume and volume relative to the stock's own history are different variables | No magnitude on any opened page. At one trade a month, 2 bp a round trip is small against any edge of the documented kind |
| 3 | **Same-weekday and same-half-hour continuation (institutions trade on fixed schedules)** | Same-half-hour periodicity persists out of sample (Heston, Korajczyk and Sadka 2010; 2025 follow-up). Same-weekday continuation earned 2.05% a month gross, value-weighted, 1963–2021 (Da and Zhang 2024, working paper). Seasonal reversals offset the monthly version (Keloharju et al. 2021) | **ALIVE** gross. Net **CONTESTED** | Yes: minute and daily bars | Half-hour: 1–3 bp gross, negative after paying the spread (11-28 notes). Same-weekday: about 10 bp a day long-short, about 5 bp per one-day trade on the long leg (my arithmetic, halving assumption), against 2 bp. Untested net and since 2021 |
| 4 | **End-of-day reversal (buy the day's losers for the last 30 minutes)** | Strong in-sample (t > 10, 11-21 note). Pre-registered re-test: 3.13 bp a day (t = 7.5) in 2016–2019, about zero in 2020–2022, and 3.05 bp (t = 3.0) in 2023–2026 excluding about 80 heavily traded names. Only 0.74 bp in the full index, weakest in the very largest (Vidovich and Zerjal 2026) | **WEAKENED** in the most traded names | Yes: minute bars. The closing auction print is not separate | 0.74–3.1 bp a day long-short, so roughly 0.4–1.6 bp on the long leg (my arithmetic). Below a 2 bp round trip in the top names |
| 5 | **Volume shock today, return overnight** | One 2025 working paper, all US stocks 2000–2022: the largest same-day volume shocks are followed by higher overnight returns, not next-day returns. 71% a year equal-weighted versus 17% value-weighted, gross (Cartea et al., secondary). The older high-volume premium is weaker in large firms | **CONTESTED** (single recent source; overlaps question B) | Yes: minute and daily volume, open and close | 17% a year is about 6.7 bp a night (my arithmetic, assuming the summary's figure is a long-short traded every night, which it does not state). That has to cover a close and an open, and spreads are widest at the open |

**Not candidates (dead, or not measurable with the lab's data):**
- Post-earnings-announcement drift: **DEAD** in large stocks since 2006 (Martineau 2022), and the lab has no earnings dates.
- Daily machine-learned or contrarian ranking of S&P 500 stocks on their own past returns: **DEAD** after costs since about 2010 (Fischer and Krauss 2018).
- Plain weekly large-cap reversal as a stand-alone fund: the one attempt (UTRN) lagged the S&P 500 and closed.
- Same-calendar-month seasonality: the hold is a month, outside the brief. Jensen, Kelly and Pedersen report the seasonality theme as one of three with low replication (secondary). The lab's data allow at most about ten annual lags.

---

## Part 0. Base rates: how much published effects shrink, and where

These are monthly anomaly studies. They give the base rate the short-horizon families below should be judged against.

**0.1 McLean and Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?"** *Journal of Finance* 71(1):5–32, doi 10.1111/jofi.12365. Peer-reviewed.
- Read: the [IDEAS record](https://ideas.repec.org/a/bla/jfinan/v71y2016i1p5-32.html) (no abstract), the [CFA Institute digest (June 2016)](https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary) and a [Boston College news page](https://www.bc.edu/content/bc-web/schools/carroll-school/news/2017/pontiff-paper.html).
- Data: 97 predictors from 79 papers. Long-short monthly returns in three windows: the original sample, after the sample but before publication, and after publication.
- New here (digest numbers):
  - The average monthly return is 0.582% in sample, 0.402% out of sample before publication, and 0.264% after publication.
  - The digest also gives "26 pps lower" and "58 pps lower". From the monthly means I get about 31% and 55% (my arithmetic). The digest does not explain the difference.
  - It attributes 32 points (58 − 26) to investors trading on the published finding.
- **On horizon (digest wording, not the paper's):** an anomaly "is more easily accepted (and returns decline quickly) when the pattern of returns is not too noisy and the payoff horizon is short."
- Whether the decline is larger in liquid stocks: UNVERIFIED (not on any opened page).

**0.2 Falck, Rej and Thesmar (2022), "When do systematic strategies decay?"** *Quantitative Finance* 22(11):1955–1969. Peer-reviewed. The authors work at Capital Fund Management, a hedge fund (per the paper).
- Read: **full text** of the preprint, arXiv 2105.01380, "Why and how systematic strategies decay", on [ar5iv](https://ar5iv.labs.arxiv.org/html/2105.01380), read through a summarising fetch tool in two passes.
- Data: 72 published anomalies rebuilt on CRSP-Compustat, 1963 to April 2014. About 60 have an in-sample Sharpe ratio above 0.3. The list includes "Industry adjusted short term reversal" and Heston-Sadka seasonality, but with no separate results.
- Decay after publication:
  - Out-of-sample Sharpe ≈ 0.57 × in-sample Sharpe, a 43% drop. The median ratio is 0.55 (Figure 1, Table 3).
  - Publication year alone explains 30% of the variation in decay (R² 0.30). The ratio falls about 0.05 per later year of publication (Table 8).
- **Holding period does not predict decay:** coefficient −0.05, t = −0.41 (Table 6). So in this sample short-horizon strategies did not decay faster. That conflicts with the McLean-Pontiff digest's wording above.
- **Largest stocks.** The same anomalies rebuilt among the largest 500 (1,000) stocks give size-adjusted Sharpe ratios of 0.80 (0.67) times the all-stock ones (Table A.2, t = 8.68 and 8.52).
  - The adjustment multiplies a pool's Sharpe by √(N_all / N_pool), so the raw Sharpe in the top 500 is lower.
  - This compares stock pools. It is not a before-and-after-publication test.
- Overfitting signs that predict decay: strategies built with more than two operations, and results sensitive to dropping a few observations (Table 7). The in-sample t-statistic did not predict decay, which the authors say was "contrary to our expectations".

**0.3 Chen, Lopez-Lira and Zimmermann, "Does Peer-Reviewed Research Help Predict Stock Returns?"** arXiv 2212.10317, v7 (29 Dec 2025). Working paper.
- Read: the [arXiv abstract](https://arxiv.org/abs/2212.10317).
- Finding: mining accounting ratios "leads to cross-sectional return predictability similar to the peer review process". "For both, ≈50% of predictability remains after the original sample periods."
- Limit: these are monthly accounting signals, not price signals.

**0.4 Chen and Zimmermann (2022), "Open Source Cross-Sectional Asset Pricing."** *Critical Finance Review* 11(2):207–264, doi 10.1561/104.00000112. Peer-reviewed.
- Read: the [Federal Reserve page](https://www.federalreserve.gov/econres/feds/open-source-cross-sectional-asset-pricing.htm) (Nov 2021 version).
- Of 161 clearly significant original predictors, 98% reproduce with t > 1.96. Reproduced on original t-statistics: slope 0.90, R² 83%.
- A search snippet of the SSRN abstract gives a slope of 0.88 and R² 82%, so the versions differ slightly.
- Reproduction is not persistence: these are the original sample periods.

**0.5 Jensen, Kelly and Pedersen (2023), "Is There a Replication Crisis in Finance?"** *Journal of Finance* 78(5):2465–2518. Peer-reviewed.
- Read: the [NBER abstract (w28432)](https://www.nber.org/papers/w28432) and a [Twitter thread summarising the paper](https://threadreaderapp.com/thread/1371235486988001281.html) (secondary).
- Abstract: most factors replicate; they cluster into 13 themes; and they work out of sample in 93 countries.
- Secondary (the thread):
  - 10 of 13 themes replicate at 75% or more. The exceptions are **seasonality**, leverage and size.
  - Replication is high "throughout the size distribution". The rank correlation of mega-cap with micro-cap alphas is 73%.
  - Portfolios are monthly, one-month holding, tercile long-short.
- Not found: the short-term-reversal theme's own replication rate, and mega-cap results by theme.

**0.6 Hou, Xue and Zhang (2020), "Replicating Anomalies."** *Review of Financial Studies* 33(5):2019–2133. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html) and [NBER w23394](https://www.nber.org/papers/w23394).
- With NYSE breakpoints and value-weighted returns (so microcaps do not drive results), 65% of 452 anomalies fail |t| ≥ 1.96 and 82% fail 2.78.
- **The trading-frictions category, which holds the short-horizon and liquidity signals, fails at 96%.** The working paper says 95 of 102 liquidity variables (93%).

**0.7 Jacobs and Müller (2020), "Anomalies across the globe: Once public, no longer existent?"** *Journal of Financial Economics* 135(1):213–230. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:1:p:213-230).
- 241 anomalies, 39 markets, more than two million anomaly-country-months. **The US is the only country with a reliable post-publication decline.**
- The authors read this as "barriers to arbitrage trading can create segmented markets", and as mispricing rather than data mining.

**0.8 Chordia, Subrahmanyam and Tong (2014), "Have capital market anomalies attenuated in the recent era of high liquidity and trading activity?"** *Journal of Accounting and Economics* 58(1):41–58. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:jaecon:v:58:y:2014:i:1:p:41-58).
- "The majority of the anomalies have attenuated". A portfolio of prominent anomalies roughly halved after decimalization (2001). The decline is linked to hedge fund assets, short interest and share turnover.
- Conflict (snippet only): Auer and Rottmann (2019, *Journal of Economics and Business* 103:61–79) find this US evidence "not fully robust".

**0.9 Chen and Velikov (2023), "Zeroing in on the Expected Returns of Anomalies."** *JFQA* 58(3):968–1004. Peer-reviewed. Working paper FEDS 2020-039.
- Read: the [Federal Reserve page](https://www.federalreserve.gov/econres/feds/zeroing-in-on-the-expected-returns-of-anomalies.htm) and the [Cambridge abstract](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/zeroing-in-on-the-expected-returns-of-anomalies/945133D5A3ECEEAF466AEE91551FD225). No HTML full text.
- They adjust for effective spreads, post-publication effects and "the modern era of trading technology that began in the early 2000s".
- The average anomaly nets 4 bp a month (JFQA, 204 anomalies), or 8 bp (FEDS, 120 anomalies). The strongest net at most 10 bp after a data-mining control. Combinations net about 20 bp.
- Costs: half the effective spread per weight change (snippet). Price impact and shorting fees are left out.
- No breakdown for short-horizon anomalies on the opened pages.

**0.10 Novy-Marx and Velikov (2016), "A Taxonomy of Anomalies and Their Trading Costs."** *RFS* 29(1):104–147. Peer-reviewed. NBER w20721.
- Read: the [NBER](https://www.nber.org/papers/w20721) and [IDEAS](https://ideas.repec.org/a/oup/rfinst/v29y2016i1p104-147..html) abstracts.
- "Most anomalies with less than 50% turnover per month generate significant net spreads". "Few of the strategies with higher turnover do."
- A **buy/hold spread** is "the single most effective simple cost mitigation strategy". That means stricter rules for entering a position than for keeping it.
- (Snippet, 2015 draft) Two high-turnover strategies keep significant net spreads: industry momentum combined with industry-relative reversals, and industry-relative reversals traded only among **low-volatility** stocks.

**0.11 Frazzini, Israel and Moskowitz (2018), "Trading Costs."** AQR working paper, not peer-reviewed.
- Read: the [AQR abstract page](https://www.aqr.com/Insights/Research/Working-Paper/Trading-Costs).
- $1.7 trillion of live trades in 21 markets over 19 years. Actual costs are "an order of magnitude smaller than previous studies suggest". No bp figures on the page.
- Their earlier "Trading Costs of Asset Pricing Anomalies" (SSRN 2294498) finds short-term reversals "the most constrained by trading costs" (Quantpedia, secondary).

**0.12 Israel and Moskowitz (2013), "The role of shorting, firm size, and time on market anomalies."** *JFE* 108(2):275–301. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/eee/jfinec/v108y2013i2p275-301.html).
- Size, value and momentum. "The value premium decreases with firm size and is weak among the largest stocks." "Momentum profits, however, exhibit no reliable relation with size."
- Changes over time are "consistent with random chance".
- Not a short-horizon paper. It is a base rate for whether an effect lives in large stocks.

**Verdict, Part 0 ("a published effect keeps its in-sample size"): WEAKENED.** About half survives after the sample. Net of spreads, the average anomaly earns almost nothing. The US is where decay is reliable.

State variables the literature names:
- publication date (later means more decay);
- overfitting signs (complex construction, outlier sensitivity);
- the market (the US decays; other markets less);
- the trading-cost era (after decimalization);
- strategy turnover (above 50% a month rarely survives institutional costs);
- noise and payoff horizon (digest; contradicted by Falck et al.).

---

## Part 1. Short-term reversal: last week's or last month's losers beat winners

**Mechanism.** Someone must trade now: a fund meeting redemptions, an index trade, a margin call. Market makers and other liquidity providers take the other side and must be paid for holding the risk. The price is pushed away from value and comes back as the inventory is worked off. The pay is higher when providers have less capital (high VIX, after market falls) and when the move carried no news.

### 1a. Plain reversal, and what costs and large stocks do to it

**Lehmann (1990), "Fads, Martingales, and Market Efficiency."** *QJE* 105(1):1–28. Peer-reviewed. Working paper NBER w2533 (1988).
- Read: the [NBER abstract](https://www.nber.org/papers/w2533).
- Weekly winners and losers show "sizeable return reversals" the next week. The apparent arbitrage profits "persist after corrections" for thin trading, bid-ask spreads and plausible transaction costs.
- No numbers on the page.

**Jegadeesh (1990), "Evidence of Predictable Behavior of Security Returns."** *JF* 45(3):881–898. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:bla:jfinan:v:45:y:1990:i:3:p:881-98).
- The negative first-order serial correlation in monthly returns is "highly significant". The 12-month lag is positive and strong.
- The extreme-decile spread is **2.49% a month over 1934–87**.

**Lo and MacKinlay (1990), "When Are Contrarian Profits Due to Stock Market Overreaction?"** *RFS* 3:175–206. Peer-reviewed.
- Read: the [MIT abstract page](https://web.mit.edu/Alo/www/Papers/lo-mackinlay-90b.html).
- Much of the weekly contrarian profit comes from **large stocks leading small ones**, not only from overreaction.

**Conrad, Gultekin and Kaul (1997), "Profitability of Short-Term Contrarian Strategies."** *JBES* 15(3):379–386. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/bes/jnlbes/v15y1997i3p379-86.html).
- The profits are "largely generated by the bid-ask bounce in transaction prices". Using bid prices removes all of them for NASDAQ-NMS stocks and most for NYSE/AMEX stocks. What is left disappears "at trivial levels of transaction costs".
- Horizon and sample are not on the page.

**de Groot, Huij and Zhou (2012), "Another look at trading costs and short-term reversal profits."** *Journal of Banking & Finance* 36(2):371–382, doi 10.1016/j.jbankfin.2011.07.015. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/eee/jbfina/v36y2012i2p371-382.html), a [CXO summary of the May 2010 working paper](https://www.cxoadvisory.com/?p=6251) (secondary) and [Quantpedia's reading of Table 7](https://quantpedia.com/strategies/short-term-reversal-in-stocks) (secondary).
- Question: are reversal profits really killed by costs, or by trading small stocks?
- Data (working paper): US, 1990–2009, the 1,500 largest stocks. Long the lowest one-week-return decile, short the highest. Daily rebalancing, with one day skipped.
- Returns by version:

  | Universe | Working paper (CXO), net a week | With turnover reduction (CXO) | Table 7 Panel C (Quantpedia), net a week |
  |---|---|---|---|
  | 1,500 largest | loss (gross about 0.9%) | — | −31.4 bp |
  | 500 largest | about 0.2% | about 0.4% | +10.6 bp |
  | 100 largest | about 0.6% | about 0.7% | **+29.0 bp** |

  - Turnover reduction means not selling or buying back until a stock leaves the top or bottom half of the ranking. Table 7 Panel C uses the Nomura cost model with five-day rebalancing.
  - The published abstract: "30–50 basis points per week net of trading costs".
- Costs (secondary):
  - The Nomura model covers spread plus permanent and temporary impact.
  - Commissions were 5 bp in the 1990s and 3 bp later. Trades were $1 million per stock at end-2009, deflated 10% a year going back.
  - A Keim-Madhavan model gave lower, sometimes negative, costs.
- **Result in large stocks:** net profit is *larger* in the largest 100 than in the 1,500, because costs there are much lower.
- Limits:
  - The sample ends in 2009.
  - The figures are long-short, at institutional size.
  - The versions report different numbers.
  - The t-statistics are UNVERIFIED.

**Gutierrez and Kelley (2008), "The Long-Lasting Momentum in Weekly Returns."** *JF* 63(1):415–447. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/bla/jfinan/v63y2008i1p415-447.html).
- The weekly reversal is "brief". A "long-lasting continuation" follows and outweighs it over the next year, with and without public news.
- **Conflict on horizon:** a week is the reversal's horizon, but over longer holds the same signal points the other way.

**Medhat and Schmeling (2022), on plain reversal (STREV).** Read: the abstract (Part 2). Numbers from an Alpha Architect summary I could not open (403), **snippet only**:
- STREV earned 0.84% a month among large caps (t = 5.45) against 1.41% among small caps (t = 9.03), over 1963–2018.
- It was "remarkably consistent until 2011 but slightly tapered off more recently".
- Its average monthly transaction cost of 1.94% "subsumed" its gross return.

**Blitz, van der Grient and Honarvar (2023), "Reversing the trend of short-term reversal."** SSRN 4575689. **PRACTITIONER** (Robeco working paper).
- Read: the [Robeco summary page](https://www.robeco.com/en-int/insights/2023/10/reversing-the-trend-of-short-term-reversal).
- The paper responds to "growing concerns" that the effect vanished. The strategy "can be revived" by offsetting short-term industry and factor momentum. The enhanced version offers "double the risk-adjusted return and remain[s] effective over time".
- Quantpedia (secondary) quotes the paper as saying the classic effect "vanished entirely in most regions".
- The page gives no sample, numbers or cost treatment. Robeco uses these signals in its own "Quantum short-term alpha" strategy.

**Fund record: Vesper US Large Cap Short-Term Reversal Strategy ETF (UTRN).**
- Read: the fund trust's [annual report (N-CSR) for the year to 31 Aug 2024](https://www.sec.gov/Archives/edgar/data/1452937/000121390024091787/ea0217636-01_ncsr.htm) on SEC EDGAR, a primary source. The filing list came from EDGAR full-text search.
- Average annual total returns to 31 Aug 2024:

  | | 1 year | 5 years | Since 20 Sept 2018 |
  |---|---|---|---|
  | Fund (NAV) | 27.72% | 11.16% | **9.85%** |
  | Its own reversal index | 29.52% | 12.64% | 11.43% |
  | S&P 500 | 27.14% | 15.92% | **13.55%** |

- Other figures: portfolio turnover 4,697%, net assets $23.6 million, expense ratio 0.75%.
- The report credits the latest year to "more short-term reversal opportunities" as market breadth widened. It gives no reason for the longer shortfall.
- Liquidation was announced on 4 Mar 2025 (11-28 note).
- Limits:
  - The fund is equal-weighted (per a search summary), and the S&P 500 is cap-weighted during years led by mega caps. An equal-weighted index of the same stocks would be the fairer benchmark; I did not check one.
  - Its index trailed the S&P 500 by about 2.1 points a year before fees (my arithmetic).

**Koski (2026), "Study of short-term reversals in stocks of the S&P100 stock market index."** Master's thesis, University of Vaasa. Not peer-reviewed. **Snippet only.**
- Daily data 2018–2025, event study after large daily moves.
- Reversals appear but vary by period. Quiet periods show "weaker or insignificant effects and, in some cases, momentum behavior".

**Verdict, 1a (plain reversal in large caps): WEAKENED.**
- For: it was net-positive in the largest 100–500 US stocks to 2009 at institutional costs.
- Against: summaries report it faded after about 2011. The one large-cap fund lagged the S&P 500 from 2018 to 2024 and closed.
- Own sample versus later: Lehmann's and Jegadeesh's samples end in the 1980s, and de Groot's in 2009. After 2009 the only direct US evidence I found is the fund record and a thesis snippet.

### 1b. Residual, industry-relative and news-adjusted reversal

**Blitz, Huij, Lansdorp and Verbeek (2013), "Short-term residual reversal."** *Journal of Financial Markets* 16(3):477–504, doi 10.1016/j.finmar.2012.10.005. Peer-reviewed. The first author is Robeco's chief researcher (Robeco page).
- Read: the [EUR repository abstract](https://repub.eur.nl/pub/40707).
- Plain reversal has shifting exposures to the Fama-French factors. Reversal on residual returns has risk-adjusted returns "twice as large".
- It is "statistically and economically significant" **net of trading costs, even in large-cap stocks after 1990**. The authors write: "inconsistent with the notion that reversal effects are the result of trading frictions."
- Country, years and cost model are not on the page.

**Huij and Lansdorp (2017), "Residual Momentum and Reversal Strategies Revisited."** ERIM/SSRN note. Not peer-reviewed.
- Read: the [EUR repository abstract](https://repub.eur.nl/pub/100801).
- The results are "robust across different global stock universes and out-of-sample periods" after publication. No numbers on the page.

**Blitz, Hanauer, Honarvar, Huisman and van Vliet (2023), "Beyond Fama-French Factors: Alpha from Short-Term Signals."** *Financial Analysts Journal* 79(4):96–117, doi 10.1080/0015198X.2023.2173492. Peer-reviewed. Robeco presents it as its own research.
- Read: the [CFA Institute abstract](https://rpc.cfainstitute.org/research/financial-analysts-journal/2023/beyond-fama-french-factors-alpha-from-short-term-signals) and [Robeco's summary of the May 2022 working paper](https://www.robeco.com/en-sg/insights/2022/05/beyond-fama-french-alpha-from-short-term-signals).
- Data: MSCI World members (large and mid caps; small caps excluded), Dec 1985 to Dec 2021. Equal-weighted quintiles, rebalanced monthly.
- Five one-month signals: industry-relative reversal, one-month industry momentum, 30-day analyst revisions, same-month seasonality, and one-month idiosyncratic volatility.
- Single signals:
  - 5–8% a year long-short, with turnover of 1,300–2,000% a year.
  - **Break-even cost below 25 bp per one-way trade.** At 25 bp, net alpha is below −2%.
- The five combined:
  - Six-factor alpha above 12% a year gross, turnover about 1,800%, break-even above 30 bp.
  - With a "buy 10 / hold 50" band, net six-factor alpha is above 6%.
- Abstract: the alpha holds "out-of-sample and after publication, across regions, and in long-only applications", and survives "implementation lags of several days".
- Limits:
  - Global, not the US top 200.
  - Two of the five signals need analyst data the lab lacks.
  - Robeco uses these signals in a strategy it sells.

**Dai, Medhat, Novy-Marx and Rizova (2024), "Reversals and the Returns to Liquidity Provision."** *FAJ* 80(2):122–151, doi 10.1080/0015198X.2023.2292534. Peer-reviewed. NBER w30917.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v80y2024i2p122-151.html) and [a Q&A with two of the authors](https://www.dimensional.com/be-en/insights/q-and-a-on-short-run-reversals-with-mamdouh-medhat-and-robert-novy-marx). The Q&A is published by Dimensional, a fund manager that uses reversal screens, so it comes from an interested party (secondary).
- Abstract: higher volatility means "faster, initially stronger reversals". Lower turnover means more persistent, ultimately stronger reversals. The findings hold outside the US.
- The Q&A adds:
  - US data from the 1970s.
  - Average reversal returns "have indeed come down over the last 20 years" but "remain reliable".
  - In volatile stocks the reversal "lasts a few weeks at most".
  - Signals are "polluted" by earnings drift and industry momentum, and removing both "perform[s] much better".
  - A stand-alone strategy is "impractical" because of turnover. Dimensional uses reversal as a screen that delays costly trades.

**Baldi-Lanfranchi, Collin-Dufresne and Daniel (2026), "Asymmetric Reversals."** NBER w35840 (October 2026). Working paper.
- Read: the [NBER abstract](https://www.nber.org/papers/w35840).
- Each return is split into a systematic part (SYS) and a residual (RES). **RES reverses; SYS continues.**
- **Positive residual shocks reverse more slowly than negative ones**, which favours a long-the-losers leg.
- Their factor "subsumes" idiosyncratic volatility and other short-horizon anomalies. No sample or sizes on the page.
- An earlier draft (Collin-Dufresne and Daniel, Dec 2014, "Liquidity and Return Reversals", marked preliminary) used the **100 largest US stocks, daily, 1927 to March 2013**, with earnings days set to zero (snippet only).

**Jegadeesh, Luo, Subrahmanyam and Titman (2025), "Short-Term Reversals and Longer-Term Momentum around the World."** *RFS* 38(12):3673–3728, doi 10.1093/rfs/hhaf057. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v38y2025i12p3673-3728..html).
- Reversals are weaker after earnings announcements and larger when there is more noise trading. Monthly reversal and longer-term momentum profits are negatively related across countries and over time.

Also relevant (11-28 conditional note, not repeated): within-industry reversal is larger, persistent and present in large, liquid stocks (Hameed and Mian 2015). Only the residual part of the standard reversal is significant (Da, Liu and Schaumburg 2014).

**Verdict, 1b: ALIVE.** Several separate groups find the residual or news-adjusted form stronger than plain reversal:
- Robeco's researchers;
- the Dimensional and Rochester authors;
- the "Asymmetric Reversals" authors;
- Hameed and Mian;
- Da, Liu and Schaumburg.

It is present in large stocks net of institutional costs, and it holds after publication to 2021.
- The gaps: no independent test on US top-200 stocks since 2016 was found. Most evidence is monthly and long-short, and the two strongest recent sources come from firms that use these signals.

### 1c. How big and how fast the liquidity-provision channel is in large stocks

**Hendershott and Menkveld (2014), "Price pressures."** *JFE* 114(3):405–423, doi 10.1016/j.jfineco.2014.08.001. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:jfinec:v:114:y:2014:i:3:p:405-423).
- NYSE specialist (market-maker) inventory data. **Price pressure averages 0.49% with a half-life of 0.92 days.**
- The 2010 draft gives 0.28% per $100,000 inventory shock (snippet). The data cover twelve years (snippet).
- Meaning (my reading): the pure inventory part of a move in NYSE stocks mostly decays within one to a few days. That fits reversal being strongest at daily to weekly horizons.

**Cheng, Hameed, Subrahmanyam and Titman (2017), "Short-Term Reversals: The Effects of Past Returns and Institutional Exits."** *JFQA* 52(1):143–173. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/cup/jfinqa/v52y2017i01p143-173_00.html).
- Stocks that fell over the previous quarter show stronger reversals over the next two months. Active institutions trade less in losers, and monthly reversals move with the number of active institutions.

**State variables (from 1a–1c and the earlier notes):**
- Stronger reversal:
  - high VIX or constrained liquidity providers (Nagel 2012, 11-21 note);
  - market declines and volatile periods (Hameed and Mian);
  - high stock volatility, which makes the reversal faster and shorter;
  - low stock turnover, which makes it more persistent;
  - moves without news, and moves that are the stock's own rather than the industry's;
  - prior-quarter losers;
  - drops rather than rises.
- Weaker or reversed:
  - high turnover;
  - industry-wide or market-wide moves;
  - earnings and news days;
  - the largest, most traded names (end-of-day evidence);
  - quiet markets (thesis snippet).

### 1d. Daily statistical arbitrage in S&P 500 stocks: the decay

**Khandani and Lo (2007, 2011), "What Happened to the Quants in August 2007?"** *Journal of Investment Management* 5 (2007) 29–78; *Journal of Financial Markets* (2011). Peer-reviewed.
- Read: the MIT abstract pages ([2007](https://web.mit.edu/Alo/www/Papers/august07.html), [2011 version](https://web.mit.edu/Alo/www/Papers/august07b.html)) and a [CXO summary, Sept 2007](https://www.cxoadvisory.com/mutual-hedge-funds/no-fire-exit-at-the-overcrowded-hedge-fund-party) (secondary).
- CXO: the profitability of the simple Lehmann/Lo-MacKinlay contrarian strategy "has declined steadily since 1995". The leverage needed to keep the same daily return "increased by 4.5 times from 1998 to 2007". A highly leveraged fund would have lost over 25% on 7–9 Aug 2007.
- The MIT page: a simple market-making strategy was "significantly negative during the week of August 6, 2007".
- Yearly return figures were only in a table image: UNVERIFIED.

**Krauss, Do and Huck (2017), "Deep neural networks, gradient-boosted trees, random forests: Statistical arbitrage on the S&P 500."** *European Journal of Operational Research* 259(2):689–702, doi 10.1016/j.ejor.2016.10.031. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/eee/ejores/v259y2017i2p689-702.html).
- S&P 500 members without survivor bias, 1992–2015, daily, trained on lagged returns. The ensemble earned more than 0.45% a day for the top and bottom 10 stocks, **before costs**.
- "Profits are declining in recent years." A university press release says profitability turned negative at times late in the sample (snippet).

**Fischer and Krauss (2018), "Deep learning with long short-term memory networks for financial market predictions."** *EJOR* 270(2):654–669, doi 10.1016/j.ejor.2017.11.054. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:ejores:v:270:y:2018:i:2:p:654-669).
- S&P 500 members, 1992–2015. 0.46% a day and a Sharpe ratio of 5.8 **before costs**.
- "As of 2010, excess returns seem to have been arbitraged away with LSTM profitability fluctuating around zero after transaction costs." The cost level is not on the page.

**Conflicting: Guijarro-Ordonez, Pelger and Zanotti, "Deep Learning Statistical Arbitrage."** arXiv 2106.04028 (v2, Oct 2022). Working paper.
- Read: the [arXiv abstract](https://arxiv.org/abs/2106.04028).
- Residual portfolios from latent factors, with a neural network on the residuals. "Consistently high out-of-sample mean returns and Sharpe ratios" on daily US equities.
- The universe, sample, numbers and costs are not on the page.

Also (11-28 conditional note): Avellaneda and Lee's (2010) sector-ETF residual strategies declined after 2002.

**Verdict, 1d:**
- Daily ranking of S&P 500 stocks on their own past returns: **DEAD** after costs since about 2010 (two peer-reviewed papers from one group). Own sample versus later: strong in 1992–2009, near zero net in 2010–2015.
- Residual deep-learning variants: **CONTESTED** (one working paper; numbers not seen).

### 1e. End-of-day reversal in the most traded names (follow-up to the 11-21 and 11-28 notes)

- **Baltussen, Da and Soebhag, "End-of-Day Reversal."** Working paper. Second place in the 2025 Quantpedia Awards. **The versions differ:**
  - The November 2024 version, 1993–2019: about 3.5 bp a day value-weighted and 4.4 bp equal-weighted, gross, long-short, stocks above $5 (secondary).
  - The September 2026 draft, 1993–2024: 3.55–6.15 bp a day, t > 10 (11-21 note).
  - Mechanism: retail dip-buying near the close, and short sellers managing risk. Losers carry the effect.
- **Vidovich and Zerjal (6 Nov 2026), "The End-of-Day Reversal After 2019: A Pre-Registered Test on S&P 500 Stocks Excluding Heavily Traded Names."** arXiv 2611.09286. Preprint.
  - Read: the [arXiv abstract](https://arxiv.org/abs/2611.09286), re-opened today.
  - Dollar-volume-weighted, measured to the last trade before the closing auction:

    | Period | bp a day | t |
    |---|---|---|
    | 2016–2019 | 3.13 | 7.5 |
    | 2020–2022 | about zero | — |
    | 2023–2026 | 3.05 | 3.0 (much of it from 2023) |
    | 2020 onward | 1.69 | 2.3 |

  - **Including the heavily traded names, it falls from 3.40 to 0.74 bp.** "Descriptive comparisons concentrate the full-index weakness in the very largest stocks." No pre-registered mechanism test passed. The authors make no net-of-cost claim.
- **Verdict: WEAKENED in the most traded names, ALIVE in the rest of the S&P 500.** Gross 0.74 bp a day long-short in the full index after 2022 is below a 2 bp round trip.

### What the lab can and cannot measure (Part 1)

- **Can:**
  - past returns over any window, from minute and daily bars;
  - residual returns against SPY and the nine sector funds, estimated from past prices only;
  - stock volatility;
  - VIX at the previous close;
  - market declines;
  - the last 30 minutes;
  - every stock's daily bars across the S&P 500, for peer comparisons.
- **Cannot:**
  - earnings-announcement adjustment (no earnings dates; SEC EDGAR 8-K filings could supply them with the owner's yes);
  - analyst revisions;
  - turnover (no shares outstanding);
  - official industry codes (they must be inferred from prices or sourced);
  - the closing-auction print as a separate price;
  - the short leg.

### Gross edge per trade against 1 bp a side (Part 1)

- **Weekly residual or plain reversal in the largest 100 stocks, 1990–2009:** about 29–60 bp a week net of institutional costs, long-short (de Groot et al., by version). The long leg alone is about half if the legs are symmetric (assumption). That is well above a 2 bp round trip, **if the effect survived**. No 2016+ number in US mega caps was found.
- **Monthly residual or industry-relative reversal, global large and mid caps, 1985–2021:** break-even above 25–30 bp per one-way trade long-short (Blitz et al.). That is roughly 10 times the lab's cost on the long leg alone (my arithmetic, halving assumption).
- **Daily ranking:** 46 bp a day gross long-short through 2015, about zero net after 2010 (Fischer and Krauss).
- **Last 30 minutes:** 0.4–1.6 bp per trade on the long leg in the S&P 500 after 2022 (my arithmetic). That is below cost.

---

## Part 2. Short-term momentum among high-turnover stocks

**Mechanism.** A large move on heavy trading is more likely to carry information that some traders underweight. So it continues, while a move on light trading is more likely to be liquidity pressure, and it reverses. In the authors' words, some traders underappreciate "the information in prices".

**Medhat and Schmeling (2022), "Short-term Momentum."** *RFS* 35(3):1480–1526, doi 10.1093/rfs/hhab055. Peer-reviewed.
- Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:3:p:1480-1526.) and the [IDEAS record of CEPR DP 15857](https://ideas.repec.org/p/cpr/ceprdp/15857.html).
- Sample: all common non-financial NYSE/AMEX/NASDAQ shares, **July 1963 to December 2018**, value-weighted, rebalanced monthly. This comes from snippets of the CEPR PDF and the Alpha Architect summary.
- Method: a double sort on last month's return and last month's share turnover.
- Results (abstract):
  - Low-turnover stocks show "significant short-term reversal". High-turnover stocks "exhibit short-term momentum".
  - It is "as profitable and as persistent as conventional price momentum", "survives transaction costs", and "is strongest among the largest, most liquid, and most extensively covered stocks". It also appears internationally.
- Magnitudes and t-statistics for the momentum leg: not on any opened page (UNVERIFIED).
- **Own sample versus later:** the US sample ends Dec 2018. The out-of-sample test is international, not a later US period (snippet). Published 2022. **I found no US test after 2018.**

**Yue, Li and Ruan (2023), "Does short-term momentum exist in China?"** *Pacific-Basin Finance Journal* 77. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/eee/pacfin/v77y2023ics0927538x22002153.html).
- Replication: "no short-term momentum but only short-term reversal exists" in China.

**Chen, Stivers and Sun (2024), "Short-term momentum and reversals, turnover, and a stock's price-to-52-week-high ratio."** *Journal of Empirical Finance* 79, doi 10.1016/j.jempfin.2024.101556. Peer-reviewed.
- Read: a [CXO summary of the May 2022 working paper](https://www.cxoadvisory.com/technical-trading/proximity-to-52-week-high-and-short-term-momentum-reversal/) (secondary). The journal abstract was not available.
- US stocks at $1 or more, July 1963 to Dec 2020, 125 value-weighted portfolios.
- **High-turnover winners near their 52-week high earned 1.51% a month. High-turnover winners far from it earned −0.95%** (gross). Losers near and far: 0.49% and 0.54%.
- So the short-term momentum sits with winners near their highs. Another 11-29 note covers 52-week-high anchors.

**Funds launched:** none found (UNVERIFIED as a negative; the search budget ran out).

**Verdict: ALIVE in its own sample (one peer-reviewed US and international study), CONTESTED out of sample.** It fails in China, and no US test after 2018 was found.

**State variables:**
- high turnover (momentum) against low turnover (reversal);
- nearness to the 52-week high;
- size and analyst coverage (strongest in the largest, most covered stocks);
- whether the move was systematic or residual (Baldi-Lanfranchi et al., Part 1b).

**What the lab can and cannot measure.**
- **Cannot:** share turnover. It needs shares outstanding, which the lab's data lack. A free source exists (SEC EDGAR XBRL), but a new source needs the owner's yes.
- **Can:**
  - dollar volume;
  - volume relative to the stock's own history (abnormal volume), which is a different variable from the turnover level the paper sorts on;
  - distance to the 52-week high, from daily bars.
- A one-month version holding N names trades about 12 × N times a year, for example 240 for N = 20 (my arithmetic). That is "hundreds", not "thousands".

**Gross edge against 1 bp a side:** no verified number. At one round trip a month, 2 bp is small against a monthly edge of the size reported for conventional momentum, but I did not see the paper's figure.

---

## Part 3. Seasonalities at short horizons: the same half-hour, the same weekday, the same month

**Mechanism.** Some institutions trade on fixed schedules: the same time of day, the same weekday, the same month. Their orders recur, so the price pressure recurs. A second story is mood: some stocks are more sensitive to investor mood, which rises and falls on known days.

**Same half-hour (follow-up only).**
- Heston, Korajczyk and Sadka (2010) and the 2025 follow-up ("persists out of sample", VWAP orders at the open and market-on-close orders at the close) are in the 11-21 and 11-28 notes.
- New here: nothing. Their large-stock edge is about 1–3 bp per half-hour gross, and it turns negative after paying the spread in every size group.

**Da and Zhang (2024), "Same-Weekday Momentum."** SSRN 4806275 (March 2024, revised Oct 2024), EUROFIDAI-ESSEC 2024 proceedings. Working paper, not peer-reviewed.
- Read: a [CXO summary](https://www.cxoadvisory.com/?p=45674) (secondary). The abstract was read via search snippets. The [author PDF](https://www3.nd.edu/~zda/Same_Weekday_Momentum.pdf) did not render.
- Data: US stocks, 1963–2021, excluding stocks under $5 and the bottom NYSE size decile.
- Method: each weekday, a value-weighted decile long-short on each stock's average return on that weekday over months t−12 to t−1. It is reformed daily.
- **Gross 2.05% a month, against 1.28% for standard momentum.** No costs.
- About 70% of momentum is same-weekday continuation. After reversals on the other weekdays, the net share is 18–62% (snippet).
- Mechanism: ANcerno institutional trades. 26.7% of institutions show a within-week trading pattern (snippet).
- Not reported on opened pages: t-statistics, large-cap results, costs, and results by period.

**Birru (2018), "Day of the week and the cross-section of returns."** *JFE* 130(1):182–214, doi 10.1016/j.jfineco.2018.06.008. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/eee/jfinec/v130y2018i1p182-214.html).
- For anomalies with a speculative short (long) leg, "Monday (Friday) alone accounts for over 100% of returns". The proposed mechanism is mood.
- A secondary source says momentum-type anomalies show no such pattern.
- These are anomaly legs built from accounting data, which the lab cannot build.

**Hirshleifer, Jiang and Meng (2020), "Mood Beta and Seasonalities in Stock Returns."** *JFE*. Peer-reviewed. NBER w24676.
- Read: the [NBER abstract](https://www.nber.org/papers/w24676).
- Relative performance in past high- or low-mood months and weekdays "recur[s]" when mood is congruent and reverses when it is not. Tested around daylight-saving changes, weather and holidays.

**Same calendar month.**
- **Heston and Sadka (2008), "Seasonality in the cross-section of stock returns."** *JFE* 87(2):418–445, doi 10.1016/j.jfineco.2007.02.003. Peer-reviewed.
  - Read: the [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:87:y:2008:i:2:p:418-445) (no abstract) and the [UMD news page](https://rhsmith.umd.edu/news/seasonality-stock-market-returns).
  - NYSE/AMEX, 1963–2002. Decile spreads above 60 bp a month, significant "for up to 20 years" of lags, across industries and sizes, independent of earnings announcements.
- **Keloharju, Linnainmaa and Nyberg (2016), "Return Seasonalities."** *JF* 71(4):1557–1590. Peer-reviewed.
  - Read: the [EconPapers record](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:4:p:1557-1590) (no abstract).
  - "13% per year" for the same-month rule: snippet only.
- **Keloharju, Linnainmaa and Nyberg (2021), "Are return seasonalities due to risk or mispricing?"** *JFE* 139(1):138–161. Peer-reviewed.
  - Read: the [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:jfinec:v:139:y:2021:i:1:p:138-161).
  - The seasonalities are offset by seasonal reversals in the other months. Together they "add up to zero over the calendar year", consistent with temporary mispricing.
- **Conflict:** Jensen, Kelly and Pedersen report the seasonality theme as one of three themes with a low replication rate (secondary, Part 0.5).

**Verdict:**
- Same half-hour: **ALIVE gross, DEAD net** at half-hour holds (earlier notes).
- Same weekday: **ALIVE** in one working-paper sample to 2021, gross only, no independent test.
- Same calendar month: **CONTESTED**. It is strong in the original papers, weak in the largest replication, and offset by seasonal reversals.

**State variables:**
- institutional trading schedules (VWAP and market-on-close orders; within-week patterns);
- mood days (Monday, Friday, daylight-saving changes, holidays);
- speculative stocks (Birru).

**What the lab can and cannot measure.**
- **Can:**
  - same half-hour, from minute bars;
  - same weekday, from daily bars. A 12-month lookback means the first full signal date is about January 2017 on the all-member daily bars;
  - weekday, holiday and daylight-saving dates, from the calendar.
- **Cannot:**
  - ANcerno-style institutional trade data;
  - more than about ten annual lags for the same-month rule.

**Gross edge against 1 bp a side:**
- Same half-hour: 1–3 bp gross, below cost (earlier notes).
- Same weekday: 2.05% a month ÷ about 21 trading days ≈ 9.8 bp a day long-short gross, so about 4.9 bp per one-day round trip on the long leg (my arithmetic, halving assumption). That is against 2 bp, before any decay since 2021 and in a broader universe than the top 200.

---

## Part 4. Volume effects

**Mechanism.** Unusual volume can mean new attention, which brings new buyers (the "visibility" story). It can mean an uninformed liquidity shock, which reverses. Or it can mean informed trading, which continues. Which one dominates depends on the stock and the horizon.

- **Gervais, Kaniel and Mingelgrin (2001):** stocks with unusually high volume over a day or a week rise over the next month. This is in the 11-28 conditional note.
- **Llorente, Michaely, Saar and Wang (2002):** "larger firms show almost no continuation and mostly return reversal" after high-volume days. This is a snippet of the full text; the abstract is in the 11-28 note.
- **Kang (2023):** volume-conditioned reversals weaken as ETF ownership grows (11-28 note).
- **CFA Institute digest (18 Jul 2018), "Volume Shocks and Stock Returns: An Alternative Test."**
  - Read: the [digest page](https://rpc.cfainstitute.org/research/cfa-digest/2018/07/dig-v48-n7-5). The original authors are not named on the page.
  - Australia, 1992–2013, mostly stocks under US$1. The top volume-shock decile earned 2.87% the next month, against −0.05% for the bottom.
  - Stronger in low-visibility stocks. Large companies benefit less "because they were better known". No costs.
- **Cartea, Cucuringu, Jin and Wilson (February 2025), "Volume Shocks and Overnight Returns."** SSRN working paper, not peer-reviewed.
  - Read: a [CXO summary](https://www.cxoadvisory.com/equity-premium/exploit-stock-volume-spikes-overnight) (secondary, partly paywalled).
  - All NYSE/AMEX/NASDAQ common stocks, Jan 2000 to Dec 2022. The shock is the day's regular-hours volume divided by an exponential average with a 60-day half-life, minus one. Quintiles.
  - The largest same-day shocks led to "higher subsequent overnight returns, but not next-day returns". **71% a year equal-weighted against 17% value-weighted, gross.**
  - Forecast models trained through 2015 were tested on 2016–2022. Those results were not visible.
- **Medhat and Schmeling (Part 2):** the level of turnover flips the sign of last month's return effect.

**Verdict: CONTESTED.** The sign depends on the horizon (overnight, a day, a month), on whether the measure is the volume level or the shock, and on size. The value-weighted (large-stock) results are much weaker than the equal-weighted ones in every source that reports both.

**State variables:**
- stock visibility (size, institutional ownership);
- informed against uninformed trading;
- ETF ownership;
- horizon;
- turnover level against turnover shock.

**What the lab can measure:** everything here except the turnover level. Minute and daily volume, open and close prices are all in the data.

**Gross edge against 1 bp a side:** 17% a year value-weighted ≈ 6.7 bp a night (my arithmetic). This assumes the summary's figure is a long-short traded every night, which it does not say. A close-to-open trade pays the open's spread, which is the widest of the day (11-28 notes). Question B covers overnight effects in depth.

---

## Part 5. Earnings drift and news-driven continuation

**Martineau (2022), "Rest in Peace Post-Earnings Announcement Drift."** *Critical Finance Review* 11(3–4):613–646, doi 10.1561/104.00000122. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/now/jnlcfr/104.00000122.html).
- "For large stocks, PEAD have been non-existent since 2006." It "has only disappeared recently for microcap stocks". Prices now "fully reflect earnings surprises on the announcement date".

Also in the 11-21 note: Subrahmanyam (2025), with t = 1.43 outside microcaps for 2001–2024, and Christensen, Timmermann and Veliyev (2025), consistent with efficient pricing after 2016. The 11-28 scanning note covers news against no-news moves: moves without news reverse, moves with news continue at a horizon of days.

**Verdict: DEAD** in large stocks. **Not measurable here:** the lab has no earnings dates or news. SEC EDGAR 8-K filings (item 2.02) could supply dates, but a new source needs the owner's yes.

---

## Part 6. Overnight and intraday parts (pointer to question B)

- **Lou, Polk and Skouras (2019), "A tug of war: overnight versus intraday expected returns."** *JFE* 134(1):192–213, doi 10.1016/j.jfineco.2019.03.011. Peer-reviewed.
  - Read: the [LSE repository abstract](https://researchonline.lse.ac.uk/id/eprint/87481).
  - Across 14 strategies, "profits are either earned entirely overnight" (reversal and several momentum strategies) or entirely intraday, usually with opposite signs.
  - Both parts continue at the firm level for years.
- **Barardehi, Bogousslavsky and Muravyev (2022), "What Drives Momentum and Reversal? Evidence from Day and Night Signals."** SSRN working paper.
  - Read: the [Illinois listing](https://experts.illinois.edu/en/publications/what-drives-momentum-and-reversal-evidence-from-day-and-night-sig/).
  - Sample stated as 1926–2019. Portfolios formed on **past intraday returns** show short-term reversal and momentum. Portfolios formed on **past overnight returns** show only long-term reversal.
- No verdict here. I found no post-2016 large-cap test, and question B covers this family.

---

## Funds launched to capture these effects

- **UTRN (large-cap weekly reversal):** lagged the S&P 500 by about 3.7 points a year at NAV from 2018 to 2024, and was liquidated in 2025 (Part 1a).
- **Robeco "Quantum short-term alpha":** uses the short-term signals in Parts 1b and 3 (Robeco page). No returns are published on the opened pages.
- **Overnight-drift ETFs (NightShares):** closed in 2023 (11-21 and 11-28 notes).
- **Quantopian's crowd-sourced fund:** closed in 2020 (11-28 note).
- No fund for short-term momentum, same-weekday seasonality or earnings drift was found (UNVERIFIED as a negative; the search budget ran out).

## Conflicting findings

- **Do costs kill plain reversal?**
  - No: Lehmann 1990 says profits survive plausible costs. De Groot et al. 2012 find large caps net-positive to 2009.
  - Yes: Conrad, Gultekin and Kaul 1997 (bid-ask bounce; "trivial" costs remove the rest); Frazzini, Israel and Moskowitz (STR is the most cost-constrained); Medhat and Schmeling (snippet: costs "subsumed" STREV).
- **Is reversal a small-stock or a large-stock effect?** Dimensional's Q&A predicts it should be stronger in small stocks. Medhat and Schmeling (snippet) report 1.41% a month in small caps against 0.84% in large. De Groot et al. find the *net* profit is largest in the top 100, because costs are lower there. Medhat and Schmeling find the largest high-turnover stocks show momentum instead.
- **Weekly horizon:** a brief reversal (Lehmann) against a long-lasting continuation that outweighs it within a year (Gutierrez and Kelley).
- **Daily statistical arbitrage on US stocks:** near zero after costs since 2010 (Fischer and Krauss) against "consistently high" out-of-sample Sharpe ratios for residual deep-learning portfolios (Guijarro-Ordonez et al.; numbers not seen).
- **Decay and horizon:** the McLean-Pontiff digest says short-payoff anomalies decline quickly. Falck et al. find holding period does not predict decay.
- **Decay by market:** only the US shows reliable post-publication decline (Jacobs and Müller), while other markets are smaller and noisier (Falck et al. Table 3).
- **Decimalization:** anomalies halved after it (Chordia et al.) against "not fully robust" (Auer and Rottmann, snippet).
- **Short-term momentum:** present in the US and internationally (Medhat and Schmeling), absent in China (Yue et al.).
- **Seasonality:** robust for 20 annual lags (Heston and Sadka) against a low replication rate (Jensen et al., secondary) and offsetting seasonal reversals (Keloharju et al. 2021).
- **Volume:** continuation over a month (Gervais et al.) against reversal in large firms (Llorente et al., snippet), momentum at high turnover (Medhat and Schmeling), and overnight-only gains (Cartea et al.).
- **End-of-day reversal:** t > 10 in 1993–2024 (Baltussen et al., 11-21 note) against 0.74 bp in the full S&P 500 for 2023–2026 (Vidovich and Zerjal). The two Baltussen versions also differ in sample end and size.

## Sources I could not verify, or read only in part

- **No PDF rendered.** These were saved but not read:
  - Chen and Velikov FEDS 2020-039 (`webfetch-1795995131288-jwnxzd.pdf`);
  - Baltussen, Da and Soebhag, "End-of-Day Reversal" (`webfetch-1795995701886-wdjmab.pdf`);
  - an AFA page that returned a PDF (`webfetch-1795995596603-7z4md0.pdf`).

  They are all under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`.
- **Blocked (403 or bot walls):** Alpha Architect (every page), SSRN, Wiley, ScienceDirect, City Research Online, EconBiz, ETF Database, Barchart and Yahoo Finance.
- **Snippet or secondary only, so UNVERIFIED on the paper:**
  - Medhat and Schmeling's STREV numbers (0.84%, t = 5.45; 1.41%, t = 9.03; the 1.94% cost; "tapered off" after 2011) and their sample dates.
  - De Groot et al.'s Table 7 numbers (Quantpedia) and working-paper numbers (CXO).
  - Novy-Marx and Velikov's low-volatility industry-relative reversal result (2015 draft).
  - Frazzini, Israel and Moskowitz's "most constrained" quote and the capacity remark.
  - Jensen, Kelly and Pedersen's theme and size results (Twitter thread).
  - Khandani and Lo's 4.5× leverage and "declined steadily since 1995" (CXO).
  - Krauss et al.'s press-release remark.
  - Hendershott and Menkveld's 0.28% per $100,000 and twelve years.
  - Collin-Dufresne and Daniel's 2014 draft details.
  - Da and Zhang's 70% and 18–62% shares and the ANcerno figure.
  - Keloharju et al.'s 13% a year.
  - Llorente et al.'s large-firm sentence.
  - Auer and Rottmann (2019).
  - The Koski thesis.
  - Cartea et al. (CXO only).
  - The CFA digest's original authors.
  - UTRN's equal weighting (search summary of a Yahoo page).
- **Not found (UNVERIFIED as negatives):**
  - any test of short-term momentum on US data after 2018;
  - any peer-reviewed test of residual or plain reversal on US mega caps after 2016;
  - the short-term-reversal theme's replication rate in Jensen, Kelly and Pedersen;
  - Kaniel, Ozoguz and Starks (2012) on the international high-volume premium (the search budget ran out before I could open it);
  - funds for short-term momentum or same-weekday seasonality;
  - an equal-weighted benchmark for UTRN's record.
- **Arithmetic and assumptions.** All the per-trade conversions are mine. The "long leg ≈ half the long-short spread" step is an assumption of symmetric legs. The reversal evidence suggests the losers' leg is the stronger one (Baldi-Lanfranchi et al.; Baltussen et al.), but no opened page gives the split.
