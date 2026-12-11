# Literature map: signal stacking and realistic Sharpe ratios (the fundamental law, combined style premia, live records, where Sharpe 3+ is seen, decay, correlated timing signals, win rate against skew)

_Compiled 2026-12-11 by the literature scout for this week's sprint. Paper research only: nothing here is a lab backtest, and nothing trades. I did not open `research/memory/` or `research/reports/`, and I looked at no backtest result of the lab._

**Graveyard checked (ids).** No registry row tests "stack many weak signals" or a Sharpe target as such, so this is not a rejected mechanism. The nearest rows:
- H035 (equal-weight vote of two cross-asset signals, SPY against IEF) and H036 (walk-forward combination forecast across nine sector funds): both REJECTED, family forecast_combination.
- H022 (ten-month average on five asset-class funds): REJECTED.
- O01 and O02 (cash-secured SPY puts): FORWARD_TEST. They bear on Part 7 (win rate and skew).
- The registry counts 214 trials. That count matters for the luck benchmarks in Part 5.

Part 6 gives arithmetic on why votes of long/flat rules on one fund add little. It explains a mechanism; it is not a re-test of H035 or H036.

**Earlier notes I build on and do not repeat.** Items taken from them are marked "carried over" and were not re-opened today unless I say so.
- `2026-11-29-combination-forecasts-and-votes.md`: combinations of macro and technical forecasts of the market. Not redone here.
- `2026-11-28-fair-contests-on-past-data.md`: the forecast-combination puzzle, 1/N, deflated Sharpe, MinTRL, Harvey-Liu haircuts.
- `2026-11-21-methods-and-base-rates.md`: McLean-Pontiff, Harvey-Liu-Zhu, Hou-Xue-Zhang, Chen-Zimmermann, Jensen-Kelly-Pedersen, bank alternative-beta indices, smart-beta ETFs.
- `2026-11-28-who-profits-from-trading-often.md`: Baron et al. (HFT), Menkveld, the Virtu S-1, Aquilina-Budish-O'Neill.
- `2026-11-28-index-reversal-and-price-bands.md` (item 4) and `2026-12-04-options-selling-premium.md`: win rate against payoff, XIV, Lo's "Capital Decimation Partners", put-writing skew.

## How to read this file

- **Opened** means I loaded a page that confirms authors, year and title.
- **No PDF rendered today.** The fetcher returned binary and the local PDF renderer is not installed. So peer-reviewed papers were read from their **abstracts only** unless marked **full text**. Two full texts were read: Hjalmarsson (2009, Federal Reserve HTML) and Polakow-Gebbie (2008, arXiv HTML).
- **(search summary)** means a search-engine summary of a page I did not open. It is **UNVERIFIED**.
- **Evidence tiers:**
  - **T1**: published evidence (journal, NBER, Federal Reserve).
  - **PRACTITIONER**: fund managers, vendors, consultants, press, company filings.
  - **ARITHMETIC**: my own calculation from stated inputs. Every such number is labelled.
  - **HEARSAY**: press or newsletter claims about private firms that no primary document confirms.
- **t-statistics.** Almost no opened page reports one. Where none is given, it was not on the page.
- Sharpe ratios are annual unless stated. **Gross** means before costs and fees; **net** means after.

## Words used

- **Sharpe ratio (SR):** the average return above cash divided by the standard deviation of returns, annualised.
- **Information ratio (IR):** the same, measured against a benchmark. With cash as the benchmark, IR = SR.
- **Information coefficient (IC):** the correlation between a forecast and the return that follows it.
- **Breadth (BR):** the number of *independent* bets a year.
- **Transfer coefficient (TC):** the correlation between the forecasts and the positions actually held. TC = 1 means no constraint gets in the way.
- **Fundamental law:** IR ≈ TC × IC × √BR.
- **Long/flat rule:** a rule that either owns a fund or holds cash. **Time in market (p):** the share of days it owns the fund.
- **Effective number of bets:** how many fully independent bets a set of correlated bets is worth.
- **Skew (skewness):** lopsidedness of returns. **Negative skew** means many small gains and rare large losses.
- **Win rate:** the share of trades or days that make money.
- **Style premia:** long-short strategies built on value, momentum, carry and defensive (low-risk) signals across asset classes. They need shorting and leverage.

## What this means for the lab (facts about the evidence, not recommendations)

1. **The fundamental law is arithmetic, and its √BR counts only independent bets** (Part 1).
   - At an IC of 0.05, an IR of 1, 2 and 3 needs 400, 1,600 and 3,600 independent bets a year. At an IC of 0.02 it needs 2,500, 10,000 and 22,500.
   - A constrained long-only book with TC 0.3 needs about 11 times as many bets. That TC comes from Clarke, de Silva and Thorley's example of a no-short, turnover-limited, cap-neutral portfolio.
   - One fund checked daily gives at most 252 bets a year. A Sharpe of 3 from timing it would need a daily IC of about 0.19. With leverage and shorting allowed, that is a daily R² of about 3.4%.
   - For comparison, the best monthly technical predictor in the 2024 re-test has an out-of-sample R² of 0.20% (combination note). That lifts the market's Sharpe from 0.41 to about 0.44.
   - All of these are ARITHMETIC.
2. **Every empirical count finds far fewer independent bets than positions** (Parts 1 and 5).
   - Of 94 stock characteristics, 12 were independent predictors in non-microcap stocks over 1980-2014. Only 2 have been since 2003, and hedge returns since 2003 are insignificant (Green, Hand and Zhang 2017).
   - 49 South African assets had at most 9 independent dimensions; 62 had at most 13 (Polakow and Gebbie 2008).
   - When the IC itself varies over time, the IR has an absolute ceiling however many assets are added (Ding and Martin 2017).
3. **Long/flat rules on the same fund cannot be uncorrelated** (Part 6; ARITHMETIC).
   - Suppose two such rules are long on shares p1 and p2 of days and their signals are independent. Their daily returns still correlate at about √(p1 × p2).
   - Rules each long 70% of days correlate at no less than 0.57, however their signals are designed (if the positions are unrelated to the next day's return).
   - Moving-average rules on the S&P were in cash about a third of the time (Zakamulin, via CXO). At p = 2/3, averaging any number of independent such rules can raise the Sharpe by at most about 22% over one rule of equal Sharpe.
   - Trend filters are equivalent representations of one another (Levine and Pedersen 2016). So real correlations are higher still.
4. **Stacking streams into a Sharpe of 3 needs near-zero correlation and many streams** (ARITHMETIC). With equal weights, N streams of equal Sharpe SR and pairwise correlation ρ give SR × √(N / (1 + (N − 1)ρ)). The ceiling, however large N is, is SR / √ρ.
   - From streams of SR 0.3, a combined 3.0 needs ρ below 0.01 and at least 100 streams.
   - At ρ = 0.1 the ceiling is 0.95. At ρ = 0.3 it is 0.55.
5. **Combined styles beat single styles in backtests, and earned much less live** (Parts 2 and 3).
   - Gross long-short backtests:
     - 1.17: US value plus momentum, 1951-2008. The same combination earned 0.62 in 1999-2008.
     - 1.45: value plus momentum across eight markets and asset classes, 1972-2011.
     - 1.67: seven US anomalies combined, 1951-2008.
     - About 1.7: four styles across asset classes, 1990-2013 (UNVERIFIED).
   - AQR's Style Premia fund, net, October 2013 to September 2026: **0.54**.
     - It lost about −12.35%, −8.20% and −21.96% in 2018-2020 (year labels partly inferred; see Part 3). That is about −37% compounded (ARITHMETIC). It then gained +24.83% and +30.64% in 2021-2022.
     - At 30 September 2026 it held longs of 506% and shorts of 512% of net assets.
   - AQR's Managed Futures fund, net since 2010: **0.31**.
   - The CTA industry earned a net excess return over T-bills indistinguishable from zero over 1994-2012 (Bhardwaj, Gorton and Rouwenhorst 2014).
6. **A Sharpe of 3 or more is documented only in a few places** (Part 4).
   - **Fast market makers and arbitrageurs.** The median HFT firm in E-mini futures had 4.3 (2010-2012). One HFT market maker had 9.35. Virtu had one losing day in 1,238.
     - These rest on speed, co-location, fee tiers and earning the spread.
     - The rents are concentrated: the top 6 firms win over 80% of latency races, worth about $5bn a year worldwide.
   - **Multi-manager hedge-fund platforms over recent five-year windows: 2.4 to 2.83** (PRACTITIONER, unaudited monthly data).
     - These platforms are leveraged. One page cites average gross leverage of 444%; which funds that figure covers is unclear.
     - Their ten-year returns are about 7.5% to 8.8% a year.
   - **Medallion's reported annual returns.** Mean divided by standard deviation is about 1.9 net and 2.1 gross (ARITHMETIC). The fund closed to outsiders in 2006 "to contain the fund's size".
   - **The lab's setting.** I found no published or practitioner record of a net Sharpe of 2 or more for a long-only, unlevered strategy trading liquid ETFs on daily data.
7. **Published signals decay** (Part 5).
   - Returns are 26% lower out of sample and 58% lower after publication (97 predictors).
   - 64% of 447 anomalies are insignificant at 5%, and 85% fail t of 3.
   - The four style premia lost about 30% out of sample, "more likely due to overfitting than informed trading".
   - Combining the best k of n signals overfits almost as much as picking the best of n^k (Novy-Marx).
   - Publication year alone explains about 30% of Sharpe decay (Falck, Rej and Thesmar).
8. **Equal weights are hard to beat, but this is contested; risk parity's edge needs leverage** (Part 6).
   - 1/N beat 14 optimised models out of sample (DeMiguel et al.). Optimisation with sensible inputs beat 1/N in more than 50,000 portfolios (Kritzman et al.).
   - Equal weight and risk parity had similar Sharpe ratios (Chaves et al.).
   - Levered risk parity fell behind the market after frictions (Anderson, Bianchi and Goldberg).
9. **Win rate is not Sharpe** (Part 7).
   - With normal returns, a Sharpe of 3 still loses on about 42.5% of days and 19% of months. A Sharpe of 1 loses about 16% of years (ARITHMETIC).
   - With equal-sized daily wins and losses, Sharpe 1, 2 and 3 correspond to win rates of 53.1%, 56.3% and 59.3% (ARITHMETIC).
   - Now take a 97% win rate with +1% wins and −30% losses. At 52 trades a year it gives a Sharpe of about 0.1 and a skewness of about −5.5 (ARITHMETIC).
   - Across risk-premium strategies, Sharpe rises roughly linearly with negative skew. Trend following is the exception (Lempérière et al.).
10. **Day-by-day consistency at Virtu's level is a market-making business property.** One losing day in 1,238 would correspond to an annual Sharpe of about 50 if daily P&L were normal (ARITHMETIC). Nothing in the forecasting literature read here comes close.

---

## Table: realistic Sharpe ratios by strategy type

Annual Sharpe ratios. "Gross" means before costs and fees. Rows marked ARITHMETIC are requirements I computed, not observed results.

| Strategy type | Sharpe | Sample; gross or net | Source | Tier |
|---|---|---|---|---|
| **A. Long-only, unlevered, liquid funds** | | | | |
| US stock market, buy and hold (excess over cash) | 0.41; −0.13 in 1999-2008 | 1951-2008, CRSP value-weighted | Hjalmarsson 2009, Fed IFDP 986 (full text) | T1 |
| S&P 500, buy and hold | 0.47; 0.46 | mid-1986 to 2015; 2006-2015 | Bondarenko 2016 via CXO (options note) | PRACTITIONER |
| Equities | 0.53 | five years to December 2025 | Aurum via Long Angle (2026) | PRACTITIONER |
| Long-only timing of the US market with technical indicators | 0.55 | 1966-2014, after costs (level not stated) | Baetje and Menkhoff 2016 (combination note) | T1 |
| Long-only moving-average timing of the S&P Composite | "generally higher" than buy and hold. Over 5 and 10 years, about equally likely to beat or lag it. In cash about a third of the time | 1860-2009, 0.25% one-way cost | Zakamulin (2015 version) via CXO | T1 (summary) |
| Cash-secured index put-writing (PUT, WPUT) | 0.50 to 0.67; skewness −2.09 (1986-2018) | 1986-2015 and 2006-2015, gross | Bondarenko via CXO and Cboe (options note) | PRACTITIONER (Cboe-funded) |
| **B. Long-short academic backtests (need shorting and leverage)** | | | | |
| One US anomaly, decile spread | 0.30 to 0.93 (short-term reversal 1.45) | 1951-2008, gross, equal-weighted, microcaps included | Hjalmarsson 2009 | T1 |
| Value plus momentum, US stocks | 1.17, falling to 0.62 in 1999-2008 | gross | Hjalmarsson 2009 | T1 |
| Seven US anomalies, equal-weighted | 1.67, falling to 1.32 in 1999-2008 | gross | Hjalmarsson 2009 | T1 |
| Value plus momentum, eight markets and asset classes | 1.45 | 1972-2011 | Asness, Moskowitz and Pedersen 2013, via CFA digest | T1 |
| Value plus momentum, four stock markets | 1.88 (US alone 1.13) | February 2009 version, gross | AMP 2009 version, via CXO | T1 (summary) |
| Four styles across asset classes | about 1.7 | 1990-2013, gross | Asness, Ilmanen, Israel and Moskowitz 2015 | T1, **UNVERIFIED** (search summary) |
| Neural-network long-short decile, US stocks | 1.35, value-weighted | out of sample, gross | Gu, Kelly and Xiu 2020 | T1, **UNVERIFIED** number. Avramov et al. 2023: profits shrink without microcaps and distressed stocks, and after costs |
| **C. Live, diversified, systematic** | | | | |
| AQR Style Premia Alternative (QSPIX) | 0.54 | October 2013 to September 2026, net | AQR fund page | PRACTITIONER |
| AQR Managed Futures Strategy (AQMIX) | 0.31 | January 2010 to September 2026, net | AQR fund page | PRACTITIONER |
| CTA industry | net excess over T-bills ≈ 0 (insignificant); gross 6.1% a year | 1994-2012 | Bhardwaj, Gorton and Rouwenhorst 2014 | T1 |
| Bank alternative-beta indices | median Sharpe −73% from backtest to live | about 215 indices | Suhonen et al., via secondary (methods note) | PRACTITIONER |
| Top-quartile active managers | IR about 0.5 | not stated | Grinold and Kahn, 2nd ed. p. 114, as cited by Wikipedia | PRACTITIONER (book not opened) |
| **D. Hedge-fund platforms and private funds** | | | | |
| Top billion-dollar multi-managers | 2.4 (12% a year) | five years to about end-2023, net, monthly | With Intelligence, 22 January 2024 | PRACTITIONER |
| Multi-strategy hedge funds; all other hedge-fund strategies | 2.83; none above 1.06 | five years to December 2025 | Aurum via Long Angle (2026) | PRACTITIONER |
| Numerai One | 2.75 | 2024 only, self-reported | Numerai blog (fair-contests note) | PRACTITIONER |
| Medallion (closed; employees only) | mean ÷ standard deviation of annual returns: about 1.9 net, 2.1 gross, before subtracting cash | 1988-2018, self-reported | Cornell (2019) via CXO; my arithmetic | HEARSAY-level data plus ARITHMETIC |
| **E. Speed-based market making and arbitrage** | | | | |
| HFT firms in E-mini S&P futures | median 4.3 | August 2010 to August 2012 | Baron et al. draft via ai-cio (who-profits note) | T1 (secondary) |
| One HFT market maker, Dutch stocks | 9.35; "very sensitive to cost of capital assumptions" | 2007-2008 | Menkveld 2013 (working-paper figure) | T1 |
| Virtu Financial | one losing day in 1,238, which would correspond to about 50 under normality | 2009-2013 | Form S-1 (who-profits note); my arithmetic | PRACTITIONER plus ARITHMETIC |
| **F. Requirements (ARITHMETIC)** | | | | |
| Sharpe 3 from timing one fund daily | needs a daily IC of about 0.19 (an R² of about 3.4% with leverage and shorting) | fundamental law; timing algebra | Part 1 | ARITHMETIC |
| Sharpe 3 from equal-weighting streams of 0.3 | needs pairwise ρ below 0.01 and 100 or more streams | Part 6 | Part 6 | ARITHMETIC |

Also relevant from earlier notes, as luck benchmarks: with no edge, the best of 100 independent rules over 10 years is expected to show a Sharpe of about 0.80, and the best of 1,000 about 1.03 (fair-contests note, ARITHMETIC). Monthly hedge-fund Sharpe ratios can be overstated by smoothing (Getmansky, Lo and Makarov 2004) and by serial correlation, by up to 65% (Lo 2002, carried over).

---

## Part 1. The fundamental law of active management

**1.1 Grinold (1989), "The fundamental law of active management"**, *Journal of Portfolio Management* 15(3):30-37, doi 10.3905/jpm.1989.409211. Peer-reviewed.
- Read: the [Crossref record](https://api.crossref.org/works/10.3905/jpm.1989.409211) (title, author, issue and pages confirmed). The publisher page redirected to a login. **Content not read.**
- What the law says, from opened secondary pages:
  - [CFA Institute refresher reading, 2026](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/analysis-active-portfolio-management) (curriculum, PRACTITIONER). It splits expected value added into skill (IC), portfolio structure (TC), breadth ("the number of independent decisions per year") and aggressiveness (tracking risk). It names two limits: uncertainty about the ex ante IC, and "the conceptual definition of breadth as the number of independent decisions". It credits Grinold (1989) and Clarke, de Silva and Thorley (2002).
  - [fe.training](https://fe.training/free-resources/portfolio-management/fundamental-law-of-active-management) (education vendor). The relation holds "if each active bet adds incremental value (and each one is statistically independent)". It "begins to erode" when correlations or constraints are added. The formula on that page is an image.
  - [Caseres course notes](https://matthewcaseres.gitbook.io/scs/machine-learning-trading/fundamental-law-active-portfolio-management) (not authoritative) write IR = IC × √BR. Their example: a coin landing heads 51% of the time, bet on 1,000 tables, gives a risk-adjusted reward about √1000 times that of one table.
- Mauboussin and Callahan (Morgan Stanley, 2020) state IR = IC × √breadth and credit Grinold (1989): (search summary), **UNVERIFIED**; the pages returned 403.
- **Verdict on the law: ALIVE as accounting.** It is an identity under its own assumptions. The question is whether the assumptions hold (1.4).

**1.2 Grinold and Kahn, *Active Portfolio Management*, 2nd ed.** McGraw-Hill, 1999 (ISBN 9780070248823 per seller listings; search summary).
- Book not opened.
- [Wikipedia, "Information ratio"](https://en.wikipedia.org/wiki/Information_ratio) (opened) cites the book, p. 114: "Top-quartile investment managers typically achieve annualized information ratios of about one-half." The figure is the book's, as cited; I did not check the page itself.
- A 2018 article quotes the authors saying the law "isn't an operational tool": (search summary), **UNVERIFIED**.

**1.3 Clarke, de Silva and Thorley (2002), "Portfolio Constraints and the Fundamental Law of Active Management"**, *Financial Analysts Journal* 58(5):48-66, doi 10.2469/faj.v58.n5.2468. Peer-reviewed.
- Read: the [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v58y2002i5p48-66.html), the [CFA abstract](https://rpc.cfainstitute.org/research/financial-analysts-journal/2002/portfolio-constraints-and-the-fundamental-law-of-active-management), and [Institutional Investor, "The cost of constraint"](https://www.institutionalinvestor.com/article/b1513547h0wqbx/the-cost-of-constraint) (Capon, October 2002).
- Question: how much do constraints such as no shorting, turnover limits and benchmark neutrality cut the value of a forecast?
- Data: Monte Carlo simulations and S&P 500-based examples.
- Result:
  - TC = 1 with no constraints.
  - TC = 0.73 with turnover limited to 50% a year.
  - TC = 0.3 when that limit is combined with no shorting and market-cap neutrality.
  - Long-short hedge funds reach about 0.7 to 0.8.
  - In practice TC runs from 0.3 to 0.8.
  - At TC 0.3, only about 9% of the variation in realised performance comes from the forecasts (0.3² = 0.09); the rest is "noise" from constraints.
  - Long-only TC falls as tracking error rises, because the no-short limit binds on more securities.
- Limits: equity stock selection against a benchmark. It does not model single-fund timing.
- After publication: extended by the same authors (2006, full covariance matrix; search summary, UNVERIFIED).

**1.4 Critiques of independence and of a constant IC**
- **Buckle (2004), "How to calculate breadth: An evolution of the fundamental law of active portfolio management"**, *Journal of Asset Management* 4(6):393-405, doi 10.1057/palgrave.jam.2240118. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/pal/assmgt/v4y2004i6d10.1057_palgrave.jam.2240118.html).
  - The law's weak point is "the lack of a measurable definition of breadth". Buckle derives a version of the same form with a measurable breadth.
- **Buckle (2005), "Ex post reality versus ex ante theory of the fundamental law of active management"**, *JAM* 6(1):21-32, doi 10.1057/palgrave.jam.2240163. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/pal/assmgt/v6y2005i1d10.1057_palgrave.jam.2240163.html).
  - Ex post, "performance can be quite different to that expected by the law".
  - "Biased forecasting in a trending market is the greatest cause for concern". Portfolio construction matters in some cases.
  - The other assumptions are "surprisingly innocuous". **This conflicts in tone** with the items below.
- **Polakow and Gebbie (2008), "How many independent bets are there?"**, *JAM* 9:278-288, doi 10.1057/jam.2008.26. Peer-reviewed. Read: the [arXiv abstract](https://arxiv.org/abs/physics/0601166) and **full text** via [ar5iv](https://ar5iv.labs.arxiv.org/html/physics/0601166).
  - Breadth is "the number of independent bets", and counting separate positions overstates it.
  - Method: singular-value decomposition of the correlation matrix, counting eigenvalues of at least 1.
  - South Africa: 41 equities plus 8 government bonds (49 assets) had at most **9** independent dimensions. Adding 13 international assets (62 in total) gave at most **13**.
  - The equity-only row in the text is internally inconsistent (88 dimensions for 41 stocks), so I do not use it.
  - Mechanism: market concentration, the commodity cycle, and currency swings drive common movement.
- **Qian and Hua (2004), "Active Risk and Information Ratio"**, *Journal of Investment Management* 2(3) (search summary for the journal details). Also a chapter in *The World of Risk Management* (2005), pp. 151-167. Read: the [IDEAS chapter abstract](https://ideas.repec.org/h/wsi/wschap/9789812700865_0007.html). PRACTITIONER authors (PanAgora, Putnam). The PDF did not parse.
  - The IC varies over time. This "strategy risk" makes true active risk often much higher than a risk model's tracking error.
  - They propose IR = average IC ÷ standard deviation of the IC.
- **Ding and Martin (2017), "The fundamental law of active management: Redux"**, *Journal of Empirical Finance* 43:91-114, doi 10.1016/j.jempfin.2017.05.005. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/eee/empfin/v43y2017icp91-114.html).
  - With a time-varying IC, the IR rises with the mean IC and the number of assets N, and falls with the volatility of the IC.
  - **"As N grows without bound, IR is capped by an absolute upper bound."**
- **Zhang, Wang and Cao (2021), "Turnover-Adjusted Information Ratio"**, arXiv [2105.10306](https://arxiv.org/abs/2105.10306). Not peer-reviewed. Abstract only. It extends the law for IC volatility and turnover costs.
- **Zhou (2008), "On the fundamental law of active portfolio management: What happens if our estimates are wrong?"**, *JPM* 34(4): (search summary) says estimation errors "can easily destroy all the value promised by the law". **UNVERIFIED**; the WUSTL page returned 403.
- **Michaud, Esch and Michaud (2020)**, *Journal of Investing* 29(4): (search summary) says the law's usual corollaries (more assets, more factors, more trading, fewer constraints) "are not necessarily additive" once estimation error is counted. **UNVERIFIED.**
- **Verdict on "many independent weak bets give a high IR": WEAKENED.** It is true by construction for truly independent bets. But measured breadth is far below the position count, a time-varying IC caps the IR, and constraints cut the TC.

**1.5 Arithmetic: what a Sharpe of 1, 2 or 3 requires (ARITHMETIC throughout)**

The law rearranged: BR = (SR ÷ (TC × IC))², and IC = SR ÷ (TC × √BR). Here IR = SR, because cash is the benchmark.

*Independent bets a year needed (TC = 1):*

| IC per bet | SR 1 | SR 2 | SR 3 |
|---|---|---|---|
| 0.01 | 10,000 | 40,000 | 90,000 |
| 0.02 | 2,500 | 10,000 | 22,500 |
| 0.05 | 400 | 1,600 | 3,600 |
| 0.10 | 100 | 400 | 900 |
| 0.20 | 25 | 100 | 225 |

Multiply the counts by 11.1 for TC 0.3, by 1.9 for TC 0.73, and by 1.6 for TC 0.8.

*IC needed for a given number of bets (TC = 1):*

| Setting (bets a year) | SR 1 | SR 2 | SR 3 |
|---|---|---|---|
| One fund, monthly decisions (12) | 0.29 | 0.58 | 0.87 |
| One fund, weekly (52) | 0.14 | 0.28 | 0.42 |
| One fund, daily (252) | 0.063 | 0.126 | 0.189 |
| 21 funds daily, if all were independent (5,292; an upper bound) | 0.014 | 0.027 | 0.041 |
| 21 funds daily with equal pairwise correlation 0.5 (about 1.9 effective funds, so about 480 bets; a rough illustration for bets that all lean the same way) | 0.046 | 0.091 | 0.137 |
| 500 stocks daily, if all were independent (126,000) | 0.0028 | 0.0056 | 0.0085 |

- **Effective number of funds.** For N equally correlated holdings that all lean the same way, it is N ÷ (1 + (N − 1)ρ). For 21 funds that gives 3.0 at ρ = 0.3, 1.9 at ρ = 0.5 and 1.4 at ρ = 0.7. I have no verified figure for the lab's own fund correlations, so these ρ values are hypothetical.
- **Checking a slow signal every day does not add bets.** If daily returns are independent and a position is held for a month, the signal's daily IC is about its monthly IC ÷ √21. So IC × √BR gives the same IR whether you count 12 or 252 decisions.
- **A long/flat switch keeps about 0.80 of the forecast's information.** For a normally distributed forecast f, the correlation of f with the 0/1 position "own if f > 0" is φ(0)/0.5 ≈ 0.80. The switch also adds a constant half-market exposure that is not a bet on the signal.
- **Timing one market, with leverage and shorting allowed.** The best Sharpe S\* from a predictor with R² satisfies S\*² = (S² + R²) ÷ (1 − R²), per period. Here S is the market's own Sharpe; this is standard mean-variance algebra, my derivation. With S = 0.41 a year (Hjalmarsson, 1951-2008), the R² needed is:

| Target SR | Monthly decisions | Daily decisions |
|---|---|---|
| 1 | 6.4% | 0.33% |
| 2 | 23.9% | 1.50% |
| 3 | 42.1% | 3.38% |

  The best monthly technical predictor in Goyal, Welch and Zafirov (2024) has an out-of-sample R² of 0.20% (combination note). That gives S\* ≈ 0.44 a year. A long-only, unlevered trader cannot take the levered or short positions this algebra assumes, so S\* is an upper bound for that trader.

---

## Part 2. Combined style premia: backtests

**2.1 Asness, Moskowitz and Pedersen (2013), "Value and Momentum Everywhere"**, *Journal of Finance* 68(3) (June 2013). Peer-reviewed.
- Read: the [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Value-and-Momentum-Everywhere) (abstract excerpts), the [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/11/value-and-momentum-everywhere-digest-summary) (Rossi, 1 November 2013, doi 10.2469/dig.v43.n4.75), the [CXO summary of the February 2009 version](https://cxoadvisory.com/value-premium/combining-value-and-momentum-across-asset-classes) (27 March 2009), and the [Chicago Booth Review](https://www.chicagobooth.edu/review/better-bet) (1 October 2012). The PDF did not parse.
- Question: do value and momentum premia exist across markets and asset classes, and how do they co-move?
- Data:
  - US and UK stocks from January 1972; European and Japanese stocks from 1974; 18 equity index markets from 1978; 10 currencies from 1979; 10 government bond markets from 1982; 27 commodity futures from 1972.
  - All series end in July 2011, giving 48 test portfolios.
- Returns: long-short, monthly. The digest does not say whether costs are included; I read the results as gross.
- Results:
  - An equal-weighted value plus momentum portfolio across all assets has a **Sharpe of 1.45** (digest).
  - Value and momentum are "negatively correlated with each other, both within and across asset classes" (abstract). Value strategies correlate with other value strategies across unrelated markets, and momentum with momentum.
  - **2009 version, via CXO:** 50/50 value plus momentum in US stocks has a Sharpe of **1.13**. Across US, UK, Japanese and European stocks it is **1.88**, with a value-momentum correlation of **−0.62**. The combination had "less than half the volatility" of either part.
  - Booth Review (US stocks): value beats the market by about 3-4% a year and momentum by 4-5%. The combination beats it by about 5% with roughly half the volatility.
- Single-style Sharpe ratios: not on any opened page. The within-asset-class average correlation of −0.49 is (search summary), **UNVERIFIED**.
- Mechanism claimed: opposite exposures to liquidity risk, among others.
- Limits:
  - Long-short and leveraged; shorting is required.
  - Gross of costs and fees.
  - CXO's summary of the 2009 version adds that value and momentum became "less profitable over time, more positively correlated across markets, and less negatively correlated with each other".
- After the sample: see Part 3, the live fund.

**2.2 Hjalmarsson (2009), "Diversification Across Characteristics"**, Federal Reserve International Finance Discussion Paper 986 (December 2009). Working paper (T1). Read: **full text** ([HTML](https://www.federalreserve.gov/pubs/ifdp/2009/986/ifdp986.htm)).
- Data: Kenneth French decile portfolios of all NYSE, AMEX and NASDAQ stocks, July 1951 to December 2008 (690 months). Equal-weighted deciles, top minus bottom. **Costs ignored.**
- Sharpe ratios, full sample against the last ten years (1999-2008):

| Strategy | 1951-2008 | 1999-2008 |
|---|---|---|
| Short-term reversal | 1.45 | 0.50 |
| Momentum | 0.78 | 0.38 |
| Long-term reversal | 0.59 | 0.64 |
| Book-to-market | 0.84 | 0.69 |
| Cash flow to price | 0.93 | 0.79 |
| Earnings to price | 0.88 | 0.62 |
| Size | 0.30 | 0.61 |
| **All seven, equal-weighted** | **1.67** | **1.32** |
| Momentum plus book-to-market | 1.17 | 0.62 |
| Market (excess) | 0.41 | −0.13 |

- The **momentum and book-to-market correlation is not stable:**
  - −0.06 over 1951-2008;
  - −0.36 over 1951-1979;
  - +0.11 over 1980-2008;
  - +0.28 over 1999-2008.
- The 21 pairwise correlations in its Table 1 average about 0.17. That average was computed while reading and not re-checked by hand.
- Limits:
  - Equal-weighted deciles include microcaps, which inflate anomaly returns (Hou, Xue and Zhang).
  - No costs, while short-term reversal trades heavily.
  - The sample ends in 2008.
- **Conflicts with 2.1** on the sign of the value-momentum correlation in US stocks after 1980.

**2.3 Asness, Ilmanen, Israel and Moskowitz (2015), "Investing With Style"**, *Journal of Investment Management* 13(1):27-63 (search summary for the pages). PRACTITIONER authors (AQR) in a practitioner-oriented journal.
- Read: the [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/Investing-With-Style) (dated 1 January 2015; no numbers).
- The four styles are value, momentum, carry and defensive. The page says the approach uses "the 'three dirty words in finance'": leverage, short-selling and derivatives.
- Numbers, from a search summary of the PDF only (**UNVERIFIED**):
  - The combined four-style portfolio had a Sharpe of about 1.7 (1.74 or 1.69) over 1990-2013, gross.
  - Diversified carry reached 0.87, against at most 0.78 in any single asset class.
  - An AQR-sourced summary says these gross Sharpe ratios "overstate the actual results".

**2.4 Ilmanen, Israel, Lee, Moskowitz and Thapar (2021), "How Do Factor Premia Vary Over Time? A Century of Evidence"**, *Journal of Investment Management* (2021). PRACTITIONER authors (AQR). Author order differs between SSRN and the journal.
- Read: the [AQR page](https://www.aqr.com/insights/research/journal-article/how-do-factor-premia-vary-over-time-a-century-of-evidence) (abstract). The SSRN page returned 403.
- Data: four factors (value, momentum, carry, defensive), six asset classes, about a century.
- Results:
  - A **"30% drop in estimated premia out of sample"**, "more likely due to overfitting than informed trading".
  - "Little reliable relation to macroeconomic risks, liquidity, sentiment, or crash risks".
  - Significant time variation, "mildly predictable" with theoretical restrictions.
  - Timing profits are elusive once "proper data lags and transactions costs are accounted for".
- Sharpe ratios: not on the page.

**Verdict, Part 2.**
- **"A combination of styles has a higher Sharpe than its parts": ALIVE** in every backtest read (gross, long-short).
- **"The backtest Sharpe is a guide to what is earned live": WEAKENED.** The premia fell about 30% out of sample. The live fund in Part 3 earned 0.54 net against backtests of 1.45 to about 1.7 gross.
- **The sign and size of the value-momentum correlation: CONTESTED.** It was strongly negative in global data (AMP) but positive in US stocks after 1980 (Hjalmarsson).

---

## Part 3. Live records of diversified systematic combinations

**3.1 AQR Style Premia Alternative Fund, Class I (QSPIX).** A fund launched to capture 2.1-2.4.
- Read: the [AQR fund page](https://funds.aqr.com/funds/aqr-style-premia-alternative-fund) (opened 2026-12-11; returns to 30 November 2026, risk statistics to 30 September 2026). PRACTITIONER.
- Launched 30 October 2013. Objective: "positive absolute returns" from long and short positions across global asset classes, built on established styles and kept at low correlation to stocks, bonds and credit.
- **Since inception to 30 September 2026:** 8.50% a year against 1.90% for 3-month T-bills. Realised volatility 12.33%; **Sharpe 0.54**; beta to the S&P 500 −0.01.
- To 30 November 2026: 10 years 8.62% a year; 5 years 23.44%; 2026 to date +26.59%.
- Positions at 30 September 2026: longs 505.67% and shorts −511.53% of net assets, about 1,017% gross exposure (my arithmetic).
  - Largest blocks: stock selection 198% long / 189% short; fixed income 120% / 144%; currencies 106% / 107%.
- Costs: net expense ratio 6.13%. This includes 4.60% of dividends on short sales and interest expense; the "adjusted" ratio is 1.53%, of which the management fee is 1.30%.
- **Calendar years:**
  - The [Schwab/Morningstar quartile table](https://www.schwab.wallst.com/Prospect/Research/mutualfunds/performance.asp?symbol=qspix) (opened, as of 30 November 2026) shows top-quartile values 24.83 (2021), 30.64 (2022), 12.81 (2023), 21.03 (2024), 14.81 (2025) and 26.59 (2026 to date).
  - It shows bottom-quartile values −21.96, −8.20 and −12.35. I assign these to 2020, 2019 and 2018: the parse lost the column labels, and the assignment rests on search summaries of YCharts and Morningstar (−12.3%, −8.1%, −21.9%), so it is **partly inferred**.
  - Worst three months: −12.56% (2 March to 31 May 2020).
  - ARITHMETIC: 2018-2020 compounded to about **−37.2%**. 2021-2022 brought it back to about +2.4% above its end-2017 level by end-2022. The deepest intra-year drawdown was not found.
- Context: [Risk.net, 29 October 2018](https://www.risk.net/asset-management/6076171/lesson-from-alt-premias-horrible-year-be-patient) (Mannix; opened).
  - A bad run for alternative premia started in February 2018, and Asness compared it to Ragnarök in client notes.
  - The correlation between trend following and equities was at the 83rd percentile of its history (Deutsche Bank).
  - "Up to two-thirds" of diversified alt-premia portfolio returns can be explained by traditional asset classes (Suhonen).
  - Quote: "Don't rely too heavily on the diversification potential of these investments over a short horizon."
- AQR attributes the 2018-2020 losses to widening value spreads, not crowded unwinds: (search summary of AQR papers), **UNVERIFIED**.

**3.2 AQR Managed Futures Strategy Fund, Class I (AQMIX).** A fund launched to capture trend following.
- Read: the [AQR fund page](https://funds.aqr.com/funds/aqr-managed-futures-strategy-fund) (opened). PRACTITIONER.
- Launched 5 January 2010.
- Since inception to 30 November 2026: 4.10% a year against 1.51% for T-bills. Ten years: 5.62% a year.
- Since-inception risk statistics to 30 September 2026: volatility 9.97%; **Sharpe 0.31**; beta −0.13. The two dates differ, so the figures do not combine exactly.
- Net expense ratio 3.09% (adjusted 1.25%).
- Backtest context: Hurst, Ooi and Pedersen, "A Century of Evidence on Trend-Following Investing" (*JPM*, Fall 2017; [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/A-Century-of-Evidence-on-Trend-Following-Investing), opened). The page says the strategy was "consistently profitable" over the 110 years from 1880. Its Sharpe ratios were not on the page.

**3.3 Bhardwaj, Gorton and Rouwenhorst (2014), "Fooling Some of the People All of the Time: The Inefficient Performance and Persistence of Commodity Trading Advisors"**, *Review of Financial Studies* 27(11):3099-3132. Peer-reviewed. Read: the [NBER w14424 abstract](https://www.nber.org/papers/w14424) (2008) and the [EconPapers abstract](https://econpapers.repec.org/RePEc:oup:rfinst:v:27:y:2014:i:11:p:3099-3132.) (2014).
- Data: CTA returns reported voluntarily to databases. 1994-2007 in the working paper; 1994-2012 in the journal.
- Results:
  - **Net-of-fee excess return over T-bills: 85 bp a year, insignificant** (1994-2007).
  - In the journal sample, net excess returns are statistically indistinguishable from zero, against gross excess returns of 6.1% a year. Before fees, CTAs show no alpha against simple public futures strategies.
  - The usual database bias corrections still leave performance overstated.
- Mechanism claimed: no market discipline because investors lack credible performance data; the managers keep the returns as fees.
- After publication: the AQR trend fund above earned 0.31 net, 2010-2026.

**3.4 Multi-manager ("multi-strategy") hedge-fund platforms.** All PRACTITIONER and unaudited.
- [With Intelligence, "Strategy scrutiny", 22 January 2024](https://www.withintelligence.com/insights/strategy-scrutiny/) (opened).
  - Top billion-dollar multi-managers made **12% a year with a Sharpe of 2.4 over five years**, "dropped only three months on average", and faced scrutiny of "pass-through fee arrangements".
  - The full data are paywalled.
- [Long Angle, 20 August 2026](https://www.longangle.com/alts-education/multi-strategy-hedge-funds) (opened; it cites third parties):
  - Aurum: the multi-strategy category had a **Sharpe of 2.83 over the five years to December 2025** (10.4% a year), and 8.8% a year over ten years. No other hedge-fund master strategy was above **1.06**. Equities had 0.53 and bonds −0.68.
  - Goldman Sachs: multi-manager funds made 7.5% a year over 2015-2025, against 6.8% for all hedge funds and 6.7% for 60/40.
  - Morgan Stanley: a correlation of 0.17 to the S&P 500 over ten years to March 2024.
  - JPMorgan via Reuters: **average gross leverage of 444%** in November 2025; which funds this covers is unclear.
  - The page's own figures are inconsistent in places (7.5% against 8.8% over ten years).
- **Conflicting academic caution.** Getmansky, Lo and Makarov (2004), "An econometric model of serial correlation and illiquidity in hedge fund returns", *JFE* 74(3):529-609 ([IDEAS abstract](https://ideas.repec.org/a/eee/jfinec/v74y2004i3p529-609.html), opened).
  - Hedge-fund returns are "often highly serially correlated". Illiquidity smoothing makes reported returns "understate volatility and increase risk-adjusted performance measures such as the Sharpe ratio".
  - Based on 908 TASS funds. No sizes on the page.
- Limits: five-year windows that end in strong years; self-reported data; leverage; access closed to most investors; hundreds of teams, shorting and financing.

**3.5 Other funds launched to run combinations (carried over).**
- Quantopian's crowd-sourced fund closed in February 2020.
- Bank alternative-beta indices: median Sharpe −73% from backtest to live (secondary source).
- Smart-beta ETFs: about 3% a year on paper fell to 0.5-1% after listing.
- Numerai One: 2.75 in 2024, self-reported, one year.

**Verdict, Part 3.**
- **Public diversified systematic combinations earn a net Sharpe of 1 or more live: WEAKENED.** The two AQR funds earned 0.54 and 0.31 net. The CTA industry earned about zero net over 1994-2012. The style fund needed about 10 times gross exposure.
- **Multi-manager platforms reach 2.4 to 2.8: CONTESTED.** The figures are practitioner-reported, over five-year windows, on monthly data that smoothing can inflate, and they come with heavy leverage.

---

## Part 4. Where Sharpe ratios of 3 or more are observed

**4.1 High-frequency market making and arbitrage (carried over, with one re-check).**
- **Baron, Brogaard, Hagströmer and Kirilenko (2019), "Risk and Return in High-Frequency Trading"**, *JFQA* 54(3):993-1024. Peer-reviewed.
  - Re-opened today: the [IDEAS page of the 2017 CityU working paper](https://ideas.repec.org/p/cth/wpaper/gru_2017_018.html), which lists Baron, Hagströmer and Kirilenko. The abstract says relative latency explains large differences in HFT performance, colocation upgrades improve it, and speed helps through "short-lived information" and "risk management". No Sharpe ratios on the page.
  - Carried over from the who-profits note, from a secondary article on the 2014 draft: **median HFT firm Sharpe 4.3** in E-mini S&P 500 futures, August 2010 to August 2012. Aggressive HFTs made 122.1% a year against 25.69% for passive ones, in a "winner-takes-all" industry.
  - A 2012 draft average of **9.2**: (search summary), **UNVERIFIED**.
- **Menkveld (2013), "High frequency trading and the new market makers"**, *Journal of Financial Markets* 16(4):712-740, doi 10.1016/j.finmar.2013.06.006. Peer-reviewed. Re-opened today: the [IDEAS abstract](https://ideas.repec.org/a/eee/finmar/v16y2013i4p712-740.html).
  - One HFT loses on inventory and profits on the spread. About four in five of its trades are passive.
  - "Sharpe ratio calculations show that performance is very sensitive to cost of capital assumptions."
  - The working paper's Sharpe of **9.35**, on about €2.05m of capital per stock, is carried over.
- **Virtu Financial, Form S-1 (2014)** (carried over): "only one losing trading day" in 1,238 days (2009-2013). About 49% of its trades made money (press, 2015). Its edge came from fee tiers, self-clearing, co-location, microwave links and risk controls.
  - ARITHMETIC: if daily P&L were normal, one loss in 1,238 days means a daily mean/standard deviation of about 3.15, roughly **50 a year**.
  - Later years: I checked the 2017 10-K and found no losing-day statement in the parts read. Later counts were not found.
- **Capacity** (carried over from Aquilina, Budish and O'Neill 2022): latency-arbitrage races are worth about $5bn a year worldwide. The top 6 firms take over 80% of race wins and losses.
- Mechanism: speed rank, co-location, passive spread capture, fee tiers and rebates. None of this is available to a marketable order from a home account (who-profits note).

**4.2 The best-known private fund: Renaissance's Medallion.**
- **Cornell (2019), "Medallion Fund: The Ultimate Counterexample?"**, working paper, December 2019. Read: [CXO summary, 10 February 2020](https://www.cxoadvisory.com/investing-expertise/proof-of-superior-investment-expertise/) (opened). A *JPM* 2020 publication was not confirmed on an opened page.
  - 1988-2018: average gross return **66.1%** a year (63.3% compound), average net **39.2%**.
  - Standard deviation **31.7% gross and 20.3% net**.
  - No losing gross year. The lowest gross year after the first two was 31.5%.
  - Caveats in the summary: the figures are reported, not audited; holders could not compound at those rates; the fund is closed.
  - ARITHMETIC: mean ÷ standard deviation is 39.2/20.3 ≈ **1.9 net** and 66.1/31.7 ≈ **2.1 gross**, before subtracting any cash rate. A Sharpe ratio computed from monthly data could differ; I found none published.
- [Institutional Investor, "Medallion To Become A Close-Knit Fund", 3 January 2006](https://www.institutionalinvestor.com/article/b150npn08dt8ch/medallion-to-become-a-close-knit-fund) (opened).
  - From 2006 only employees, former employees and families could invest, to "contain the fund's size".
  - Assets were $5.4bn; reported annualised returns 34.2% since 1988; fees 5% and 44%.
  - Renaissance had returned money to outside investors for years to limit size.
- **HEARSAY:** a cap of about $10bn with annual profit distributions appears only in a newsletter (search summary). Renaissance's outside funds are said to have much lower returns (CXO's summary says so; no figures opened).

**4.3 Other private trading firms: HEARSAY.** Jane Street and Citadel Securities disclose trading revenue in bond and loan offerings, per press reports (search summaries: Jane Street $10.6bn of net trading revenue for 2023). I found no Sharpe ratio or losing-day count for either.

**Verdict, Part 4: ALIVE but concentrated.** A Sharpe of 3 or more is documented for speed-based market making and arbitrage, at limited capacity and with structural advantages. The best-known private fund's own reported annual numbers give about 2. No record was found for a daily long-only strategy on liquid ETFs.

---

## Part 5. Decay and false discovery

**5.1 McLean and Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?"**, *Journal of Finance* 71(1):5-32. Peer-reviewed.
- Re-checked today: the [EconPapers record](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32) (citation only) and the [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary) (Wiggins, 1 June 2016).
- 97 predictors. In-sample average monthly return 0.582%; out of sample before publication 0.402%; after publication 0.264%.
- The paper's own figures (read in full by the methods note) are **26% lower out of sample and 58% lower after publication**. The digest's monthly figures imply about 31% and 55%; the basis differs.
- The extra decline after publication is attributed to informed trading.

**5.2 Harvey, Liu and Zhu (2016), "... and the Cross-Section of Expected Returns"**, *RFS* (NBER w20592). Re-opened: the [NBER abstract](https://www.nber.org/papers/w20592). A new factor needs "a t-ratio greater than 3.0", and "most claimed research findings in financial economics are likely false".

**5.3 Hou, Xue and Zhang (2020), "Replicating Anomalies"**, *RFS* (NBER w23394). Re-opened: the [NBER abstract](https://www.nber.org/papers/w23394).
- 447 anomalies, with NYSE breakpoints and value-weighted returns.
- 286 (64%) are insignificant at 5%, and 380 (85%) fail a t of 3. That includes 95 of 102 liquidity variables.
- Of the 161 significant ones, 115 lose significance under the q-factor model.
- **Conflict (carried over):** Chen and Zimmermann (98% of clear predictors reproduce) and Jensen, Kelly and Pedersen (82% replicate). The gap comes from methods: microcaps, weighting, and Bayesian against frequentist tests.

**5.4 Green, Hand and Zhang (2017), "The Characteristics that Provide Independent Information about Average U.S. Monthly Stock Returns"**, *RFS* 30(12):4389-4436, doi 10.1093/rfs/hhx019. Peer-reviewed. Read: the [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v30y2017i12p4389-4436..html).
- Method: all **94 characteristics** at once in Fama-MacBeth regressions, adjusted for microcaps and data snooping.
- **12** are reliably independent in non-microcap stocks over 1980-2014.
- "Return predictability sharply fell in 2003 such that **just two** characteristics have been independent determinants since then."
- Outside microcaps, hedge returns have been insignificantly different from zero since 2003.
- **Verdict: ALIVE** (as evidence that independent signals are few and fewer since 2003).

**5.5 Falck, Rej and Thesmar (2021), "Why and how systematic strategies decay"**, arXiv [2105.01380](https://arxiv.org/abs/2105.01380). Not peer-reviewed as listed. Abstract only.
- Publication year alone explains about **30%** of the variance in out-of-sample Sharpe decay across published anomalies. Decay rises about **5 percentage points per year** of publication date.
- Signal complexity and outlier sensitivity add about 15%. Arbitrage-capital variables are significant but marginal.

**5.6 Novy-Marx (2015), "Backtesting Strategies Based on Multiple Signals"**, NBER [w21329](https://www.nber.org/papers/w21329). Working paper. Abstract only.
- Strategies "selected by combining multiple signals suffer severe overfitting biases". Combinations of *random* signals can backtest as "highly significant".
- Choosing the best k of n signals gives a bias "almost as large as" choosing the best of n^k.
- Correct critical values "can be several times standard levels".
- This is the overfitting mechanism specific to signal stacking.

**5.7 Machine-learning combinations of many signals.**
- **Gu, Kelly and Xiu (2020), "Empirical Asset Pricing via Machine Learning"**, *RFS* 33(5):2223-2273 ([NBER w25398](https://www.nber.org/papers/w25398), [EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:33:y:2020:i:5:p:2223-2273.); abstracts opened).
  - Machine-learning forecasts give "large economic gains", "in some cases doubling the performance" of regression strategies.
  - All methods agree on momentum, liquidity and volatility signals.
  - The value-weighted long-short Sharpe of **1.35** is (search summary), **UNVERIFIED**.
- **Conflicting: Avramov, Cheng and Metzker (2023), "Machine Learning vs. Economic Restrictions: Evidence from Stock Return Predictability"**, *Management Science* 69(5):2587-2619, doi 10.1287/mnsc.2022.4449. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/inm/ormnsc/v69y2023i5p2587-2619.html).
  - The signals "extract profitability from difficult-to-arbitrage stocks".
  - Excluding microcaps, distressed stocks or high-volatility episodes "considerably attenuates profitability". Performance "further deteriorates" with reasonable trading costs.
  - The signals still work in long positions, in recent years, and with low downside risk.

**Luck benchmark (carried over, ARITHMETIC).** With no edge, the expected best Sharpe of K independent rules over 10 years is about 0.60, 0.80 and 1.03 for K = 20, 100 and 1,000. The registry records 214 trials.

**Verdict, Part 5: ALIVE** (decay is real and large). Out-of-sample returns fall by a quarter to a third, post-publication returns roughly halve, independent signals are few, and multi-signal combinations add their own overfitting.

---

## Part 6. Correlated timing signals on one market, and how to weight a combination

**6.1 Arithmetic: long/flat rules on the same fund share the market bet (ARITHMETIC).**
- Setup. Let r be the fund's daily return; its daily mean is small next to its daily volatility σ, which holds for index funds. Let s1 and s2 be two long/flat positions: long on shares p1 and p2 of days, and both long on share q.
- If the positions are unrelated to the next day's return:
  - Cov(s1·r, s2·r) ≈ q·σ², and Var(si·r) ≈ pi·σ².
  - So the **correlation ≈ q ÷ √(p1·p2)**.
- **Independent signals** (q = p1·p2) give a correlation of about √(p1·p2).
- **The lowest possible overlap** is q = p1 + p2 − 1. So rules each long 70% of days cannot correlate below 0.4/0.7 ≈ **0.57**, and rules each long two-thirds of days cannot fall below about 0.5.
- Rules long half the time or less can be uncorrelated, but only by taking turns.
- **Combined ceiling.** Take equal-Sharpe rules with pairwise correlation ρ ≈ 0.67 (p ≈ 2/3, independent signals). The equal-weight average of any number of them can beat one rule by at most 1/√0.67 ≈ **1.22 times**.
- The average of N long/flat rules on one fund is a single position between 0% and 100% in that fund. It is therefore bound by the one-market timing limits in Part 1.5.
- If the rules have skill, their positions also move with returns. The formula then holds only roughly, but the shared market exposure remains.

**6.2 Arithmetic: equal-weight stacking of N streams (ARITHMETIC).** With equal Sharpe SR and equal pairwise correlation ρ, the combination's Sharpe is SR × √(N ÷ (1 + (N − 1)ρ)), with ceiling SR ÷ √ρ.

*Combined Sharpe from streams of SR 0.3:*

| Pairwise ρ | N = 5 | N = 10 | N = 50 | Ceiling (any N) |
|---|---|---|---|---|
| 0 | 0.67 | 0.95 | 2.12 | none (N = 100 gives 3.0) |
| 0.1 | 0.57 | 0.69 | 0.87 | 0.95 |
| 0.3 | 0.45 | 0.49 | 0.54 | 0.55 |
| 0.67 (long/flat rules on one fund) | 0.35 | 0.36 | 0.37 | 0.37 |

A combined Sharpe of 3 needs ρ below 0.01 from streams of 0.3, below 0.028 from streams of 0.5, and below 0.11 from streams of 1.0. Ding and Martin's ceiling (Part 1.4) is the same effect seen through a time-varying IC.

**6.3 Trend signals are one signal in different clothes.**
- **Levine and Pedersen (2016), "Which Trend Is Your Friend?"**, *FAJ* 72(3):51-66, doi 10.2469/faj.v72.n3.3. Peer-reviewed. PRACTITIONER authors (AQR). Read: the [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v72y2016i3p51-66.html) and the [AQR page](https://www.aqr.com/insights/research/journal-article/which-trend-is-your-friend).
  - Time-series momentum and moving-average crossovers "are closely related" and, in general form, "equivalent representations". So are Hodrick-Prescott, Kalman and other linear filters.
  - Data: 58 instruments, 1985-2015. The two families performed similarly across horizons.
  - Investors should focus on implementation (costs, sizing, risk) rather than on which filter to use.
- **Marshall, Nguyen and Visaltanachoti (2017), "Time series momentum and moving average trading rules"**, *Quantitative Finance* 17(3):405-421, doi 10.1080/14697688.2016.1205209. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/taf/quantf/v17y2017i3p405-421.html).
  - The two rules are closely related. Time-series momentum signals "coincide with a MA direction change", and moving-average rules "frequently give earlier signals".
  - Both work best outside large stocks.
- **Zakamulin, "Market Timing with Moving Averages: Anatomy and Performance of Trading Rules"** (working paper, March 2015 version). Read: the [CXO summary, 15 April 2015](https://www.cxoadvisory.com/technical-trading/market-timing-with-moving-averages-over-the-very-long-run) (opened).
  - Timing rules differ only in how they weight past price changes.
  - Data: S&P Composite, 1860-2009, with a 0.25% one-way cost (probably too low for early years).
  - The rules were in cash about a third of the time, with lower mean returns but generally higher Sharpe ratios than buy and hold.
  - Over 5- and 10-year horizons they were about equally likely to beat or lag buy and hold.
- Neely, Rapach, Tu and Zhou (2014) reduced their technical indicators to principal components rather than treating them as separate bets (carried over from the combination note).
- **Verdict: "many long-only timing rules on one market are uncorrelated bets": DEAD.** The overlap arithmetic and the equivalence of trend filters both contradict it.

**6.4 Equal weights against optimised weights.**
- **DeMiguel, Garlappi and Uppal (2009)**, *RFS* 22(5):1915-1953. Re-opened: the [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html).
  - None of 14 models consistently beat 1/N out of sample. Estimation error outweighs the gains.
  - Beating 1/N needs about **3,000 months** of data for 25 assets and 6,000 for 50.
- **Conflicting: Kritzman, Page and Turkington (2010), "In Defense of Optimization: The Fallacy of 1/N"**, *FAJ* 66(2):31-39, doi 10.2469/faj.v66.n2.6. Peer-reviewed. PRACTITIONER authors (State Street). [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v66y2010i2p31-39.html).
  - 13 datasets, 1,028 series, more than 50,000 optimised portfolios.
  - With long-run or simple expected returns, optimised portfolios beat 1/N out of sample. 1/N's edge came from short rolling estimates.
  - Optimising the covariance matrix "adds value even without return forecasting ability".
- **The forecast-combination puzzle** (carried over from the fair-contests note: Smith and Wallis 2009; Timmermann 2006; Stock and Watson 2004). Simple averages often beat estimated weights because the weights are noisy. Aiolfi and Timmermann (2006) and Kirby and Ostdiek (2012) disagree.
- **Integrated against mixed long-only signals.** Fitzgibbons, Friedman, Pomorski and Serban, "Long-Only Style Investing: Don't Just Mix, Integrate", *JPM* (Winter 2017; [AQR page](https://www.aqr.com/Insights/Research/White-Papers/Long-Only-Style-Investing), opened; PRACTITIONER).
  - Scoring each stock on all styles and building one portfolio beat combining single-style portfolios.
  - The figures (+1% a year, +40% information ratio) are from a secondary article (search summary), **UNVERIFIED**.
  - This is stock selection, not fund timing.

**6.5 Risk-parity weights.**
- **Chaves, Hsu, Li and Shakernia (2011), "Risk Parity Portfolio vs. Other Asset Allocation Heuristic Portfolios"**, *Journal of Investing* 20(1):108-118 (journal details from a search summary). Read: the [CXO summary of the December 2010 version](https://www.cxoadvisory.com/strategic-allocation/asset-allocation-strategy-horse-race) (opened, 14 September 2011).
  - Six weightings on nine asset classes, January 1980 to June 2010, gross, rebalanced yearly.
  - Equal weight and risk parity had the most consistent Sharpe ratios. Both beat mean-variance and minimum-variance "consistently and significantly".
  - Risk parity did not consistently beat equal weight. Results depend on the asset list.
  - "A very simple equal weighting ... is about as good as any other simple or complex strategy."
- **Asness, Frazzini and Pedersen (2012), "Leverage Aversion and Risk Parity"**, *FAJ* 68(1):47-59, doi 10.2469/faj.v68.n1.1. Peer-reviewed. AQR authors; AQR sells risk parity. [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v68y2012i1p47-59.html).
  - Risk parity levered to market risk beat the market by "about 4 percent a year over 1926-2010".
  - It beat 60/40 risk-adjusted in each of 11 countries over 1986-2010.
  - The premise is that leverage aversion makes safe assets earn more per unit of risk. Unlevered, risk parity has less risk than the market.
- **Conflicting: Anderson, Bianchi and Goldberg (2012), "Will My Risk Parity Strategy Outperform?"**, *FAJ* 68(6):75-93, doi 10.2469/faj.v68.n6.7. Peer-reviewed. [IDEAS abstract](https://ideas.repec.org/a/taf/ufajxx/v68y2012i6p75-93.html).
  - Over 1926-2010, frictions reversed the ranking. Levered risk parity underperformed the market on return and risk-adjusted return after costs.
  - "Performance depends materially on the backtesting period", and "a statistically significant return premium is hard to come by".
  - Unlevered risk parity had the highest Sharpe but the lowest return.
- **Verdict, 6.4-6.5: CONTESTED.**
  - Equal weights match or beat estimated weights in most studies, but not with sensible long-run inputs (Kritzman).
  - Risk parity is close to equal weight in Sharpe. Its claimed advantage needs leverage, and frictions reverse it.

---

## Part 7. Win rate against Sharpe

**7.1 Arithmetic (ARITHMETIC).**

*Chance of a losing period for normal, independent returns at a given annual Sharpe (relative to cash):*

| Annual SR | Losing days | Losing months | Losing years |
|---|---|---|---|
| 0.5 | 48.7% | 44.3% | 30.9% |
| 1 | 47.5% | 38.6% | 15.9% |
| 2 | 45.0% | 28.2% | 2.3% |
| 3 | 42.5% | 19.3% | 0.13% |

- **Equal-sized wins and losses on daily bets.** Sharpe 1, 2 and 3 need daily win rates of **53.1%, 56.3% and 59.3%**. A 52% daily win rate on equal ±1% bets gives a Sharpe of about **0.64**.
- **High win rate with rare large losses.**
  - Wins of +1% 97% of the time and losses of −30% 3% of the time give +0.07% per trade with a standard deviation of 5.29%.
  - At 52 trades a year that is a **Sharpe of about 0.1**, with skewness about **−5.5**.
  - The break-even loss is −32.3%, which matches item 4 of the index-reversal note.
- **Virtu's one losing day in 1,238** would correspond to about 50 a year under normality (Part 4).

**7.2 Lempérière, Deremble, Nguyen, Seager, Potters and Bouchaud, "Risk Premia: Asymmetric Tail Risks and Excess Returns"**, arXiv [1409.7720](https://arxiv.org/abs/1409.7720) (v3, 30 October 2015, revised after a first referee round). The arXiv page lists no journal reference. PRACTITIONER authors (CFM). Abstract only.
- The risk premium is strongly linked to tail-risk skewness and only weakly to volatility.
- The Sharpe ratio rises roughly **linearly with negative skewness** across equity, Fama-French factors, FX carry, short volatility, bonds and credit.
- **Exception: trend following has positive skewness and positive excess returns.** Value and low volatility show a similar but weaker exception.
- No numbers on the page.

**7.3 Brunnermeier, Nagel and Pedersen (2008), "Carry Trades and Currency Crashes"**, *NBER Macroeconomics Annual* 23 (a conference volume with discussants) ([NBER w14473](https://www.nber.org/papers/w14473), opened).
- Carry returns are negatively skewed: "crash risk" from sudden unwinds when funding liquidity and risk appetite fall.
- Funding-liquidity measures predict exchange rates. Losses lower future crash risk but raise its price.

**7.4 Daniel and Moskowitz (2016), "Momentum Crashes"**, *JFE* 122(2):221-247 ([NBER w20439](https://www.nber.org/papers/w20439), opened).
- Momentum earns strong average returns but suffers infrequent, persistent crashes.
- These are partly forecastable: in "panic" states after market declines with high volatility, coinciding with rebounds.
- A dynamic version roughly doubles the static strategy's alpha and Sharpe (in-sample design).

**7.5 Goetzmann, Ingersoll, Spiegel and Welch (2007), "Portfolio Performance Manipulation and Manipulation-proof Performance Measures"**, *RFS* 20(5):1503-1546, doi 10.1093/rfs/hhm025. Peer-reviewed. Read: [IDEAS](https://ideas.repec.org/a/oup/rfinst/v20y2007i5p1503-1546.html) (it lists only Ingersoll and Welch) and the [Yale working paper page](https://ideas.repec.org/p/ysm/wpaper/amz2471.html) (all four authors).
- Popular performance measures "can be gamed", substantially, even with high costs. Hedge funds are the main case because of unconstrained derivatives and nonlinear pay.
- They characterise a manipulation-proof measure, which resembles average power utility over the return history.
- That option selling is the paper's example is (search summary), not seen.

**7.6 Carried over** (options note; index-reversal note item 4):
- Santa-Clara and Saretto: a short strangle's Sharpe of 1.83 fell to 0.16 after costs and margin calls.
- PUT's skewness was −2.09 against −0.81 for the S&P 500.
- XIV fell 84% in one day after years of gains.
- Lo's hypothetical put-selling fund returned 41% a year, positive every year 1992-1999.
- Khandani and Lo: contrarian market making lost in August 2007.
- Drechsler, Moreira and Savov: reversal returns carry negative volatility betas.
- **Conflicting:** Duarte, Longstaff and Yu find positive skew in many fixed-income arbitrage strategies.

**Verdict, Part 7.**
- **"A high win rate means a high Sharpe or consistency": DEAD.** The arithmetic shows win rate and Sharpe can move in opposite directions.
- **"High-win-rate premium strategies carry negative skew and large drawdowns": ALIVE.** Exceptions: trend following, and some fixed-income arbitrage.

---

## Verdicts in one place

| Idea | Verdict | One line |
|---|---|---|
| Fundamental law as accounting | ALIVE | An identity under its assumptions (Grinold 1989; Clarke et al. 2002) |
| Many independent weak bets give a high IR, in practice | WEAKENED | Measured breadth is far below position counts; a time-varying IC caps the IR; constraints cut the TC |
| Combining styles raises the Sharpe (backtests) | ALIVE | 1.17 to 1.88 gross for combinations, against 0.30 to 0.93 for single anomalies (1.45 for short-term reversal) |
| Backtest combination Sharpe carries over live | WEAKENED | AQR Style Premia earned 0.54 net, with about −37% over 2018-2020; premia fell about 30% out of sample |
| Value-momentum correlation is reliably negative | CONTESTED | Negative globally (AMP) but positive in US stocks after 1980 (Hjalmarsson) |
| Public diversified systematic funds earn a Sharpe above 1 net | WEAKENED | 0.54 and 0.31 for two AQR funds; CTA industry about zero net, 1994-2012 |
| Multi-manager platforms earn 2.4 to 2.8 | CONTESTED | Practitioner, five-year, monthly, leveraged; smoothing inflates Sharpe |
| Sharpe of 3 or more exists | ALIVE but concentrated | HFT and market making (median 4.3; Virtu); capacity limited; speed-based |
| Sharpe of 3 or more for a long-only, unlevered daily ETF strategy by stacking signals | DEAD | No record found; it needs a daily IC near 0.19, or ρ below 0.01 across 100+ streams |
| Decay after the sample and after publication | ALIVE | −26% and −58% (97 predictors); 64% of 447 fail at 5%; 12 of 94 independent, 2 since 2003 |
| Long-only timing rules on one market are uncorrelated | DEAD | Overlap arithmetic gives about √(p1·p2); trend filters are equivalent |
| Equal weights beat optimised weights | CONTESTED | DeMiguel et al. against Kritzman et al. |
| Risk-parity weights beat equal weights | CONTESTED | Similar Sharpe (Chaves); levered edge reversed after frictions (Anderson et al.) |
| High win rate means a high Sharpe | DEAD | Equal-sized bets need only 53-59% wins for Sharpe 1-3; a 97% win rate can give about 0.1 |
| High-win-rate premium strategies carry negative skew | ALIVE | Lempérière et al.; carry; momentum crashes; put-writing (exceptions: trend, some fixed-income arbitrage) |

## State variables named by the literature

- **Correlation among signals, and its rise in stress.**
  - Value-momentum correlation changed sign across subperiods (Hjalmarsson).
  - The trend-equity correlation was at its 83rd percentile in 2018 (Risk.net).
  - The premia became less negatively correlated over time (CXO on AMP 2009).
- **Volatility of the IC over time** (Qian and Hua; Ding and Martin).
- **Constraints:** no shorting, turnover limits, benchmark neutrality (Clarke et al.). Time in market p for long/flat rules (arithmetic).
- **Publication year and signal complexity** (Falck et al.). The **2003 break** (Green et al.).
- **Microcaps, distressed stocks and high-volatility episodes**, which carry machine-learning profits (Avramov et al.).
- **Costs, fees and leverage frictions** (Anderson et al.; Bhardwaj et al.; Santa-Clara and Saretto).
- **Panic states:** after market declines with high volatility, for momentum (Daniel and Moskowitz).
- **Funding liquidity and risk appetite**, for carry (Brunnermeier et al.).
- **Value spreads**, for the 2018-2020 losses (AQR, via search summary, UNVERIFIED).
- **Latency rank, co-location, fee tier and capacity**, for HFT (Baron et al.; Aquilina et al.). **Fund size**, for Medallion.
- **Smoothing and serial correlation** in reported returns (Getmansky et al.; Lo).

## Conflicting findings, collected

- Buckle (2005): the law's other assumptions are "innocuous". Polakow-Gebbie, Qian-Hua and Ding-Martin: dependence and IC volatility matter a great deal.
- The value-momentum correlation: AMP (negative everywhere) against Hjalmarsson (positive in US stocks after 1980).
- Hou-Xue-Zhang (64% fail) against Chen-Zimmermann (98% reproduce) and Jensen-Kelly-Pedersen (82% replicate).
- Ilmanen et al. (the decline is overfitting, not informed trading) against McLean-Pontiff (part of it is publication-informed trading).
- DeMiguel et al. (1/N wins) against Kritzman et al. (sensible optimisation wins).
- Asness-Frazzini-Pedersen (risk parity wins) against Anderson-Bianchi-Goldberg (frictions reverse it).
- Practitioner multi-manager Sharpe of 2.4-2.8 against academic evidence that hedge-fund Sharpe ratios are inflated by smoothing.
- Gu-Kelly-Xiu (large machine-learning gains) against Avramov-Cheng-Metzker (gains sit in hard-to-arbitrage stocks and shrink after costs).
- Negative skew with high Sharpe (Lempérière) against positive-skew exceptions (trend following; Duarte et al.).

## What the lab could measure without a backtest (data, not recommendations)

- Each registered long/flat rule's time in market p and the overlap q between pairs, from rule definitions and prices. This gives the arithmetic return correlation in 6.1.
- The pairwise correlation of the lab's funds' daily returns. This gives the effective number of funds in 1.5.
- A signal's IC against next-period returns, before any trading rule is built.

## Could not verify

- **Grinold (1989):** content not read (login). The formula was confirmed only on secondary pages.
- **Grinold-Kahn book:** not opened. The top-quartile IR of 0.5 is Wikipedia's citation of p. 114.
- **Zhou (2008); Michaud, Esch and Michaud (2020); Mauboussin-Callahan (2020):** search summaries only.
- **Asness et al. (2015) "Investing With Style":** all numbers (about 1.7; 0.87 against 0.78) are search summaries of the PDF.
- **AMP (2013):** single-style Sharpe ratios and the −0.49 within-class correlation are not on any opened page. The 1.45 is from the CFA digest.
- **Ilmanen et al. (2021):** no Sharpe ratios on the opened page.
- **QSPIX:** the mapping of −12.35, −8.20 and −21.96 to 2018, 2019 and 2020 is inferred from column order plus search summaries. The intra-year maximum drawdown was not found.
- **Hjalmarsson:** the average pairwise correlation of about 0.17 was computed while reading, not re-checked by hand.
- **Gu-Kelly-Xiu:** the 1.35 Sharpe is from a search summary (SSRN returned 403).
- **Baron et al.:** the median of 4.3 comes from a secondary article (carried over); the 9.2 average is UNVERIFIED.
- **Medallion:** figures are self-reported (Cornell's source data not seen). A *JPM* publication was not confirmed. The $10bn cap is newsletter-only (HEARSAY).
- **Jane Street and Citadel Securities:** revenue only, from press reports; no Sharpe or losing-day data found (HEARSAY).
- **Virtu after 2014:** not checked beyond part of the 2017 10-K.
- **Multi-manager Sharpe ratios:** practitioner, methodology unknown, inconsistent across the cited pages.
- **Hurst-Ooi-Pedersen 2013 and 2017:** Sharpe ratios not on the opened pages. The CME page timed out.
- **Fitzgibbons et al. (2017):** the +1% a year and +40% IR figures are secondary.
- **Qian and Hua (2004):** the journal details come from a search summary; the PDF did not parse.
- **Chaves et al. (2011):** the *Journal of Investing* citation comes from a search summary of a textbook bibliography; the content was read via CXO.
- **All arithmetic:** it assumes normal, independent returns unless stated. Fat tails, autocorrelation and leverage limits change the numbers. The required-R² table allows leverage and shorting, which a long-only, unlevered trader cannot use, so the true requirement for that trader is stricter.
