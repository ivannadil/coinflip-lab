# Literature map: a stock against its peers (residual and industry-relative reversal, reversal under stress, pairs, the stock against its sector fund, lead-lag, short-term momentum, machine-learned daily rankings)

_Compiled 2026-11-29 by the literature scout for league 4, question E. It builds on `2026-11-28-conditional-and-relative-value-reversal.md` (volume-conditioned reversal, industry reversal on funds, pairs to 2014, the Avellaneda-Lee abstract), `2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 5: one-line notes on Nagel 2012, Dai et al. 2023, Blitz et al. 2023 and "Asymmetric Reversals"), `2026-11-29-lead-lag-among-the-funds.md` (Hou 2007, Cohen-Frazzini 2008, Menzly-Ozbas 2010, Huth-Abergel 2014), `2026-11-29-small-frozen-models.md` (Gu-Kelly-Xiu; Jiang-Kelly-Xiu as an example) and `2026-11-28-intraday-rules-that-trade-often.md` (minute-level pairs, the Ghosh et al. abstract, Kitron-Wengrowicz). It does not repeat them beyond a pointer. It adds sizes in large stocks, what the long leg kept, tests after 2016 and the decay of daily model rankings. I did not open `research/reports/` or `research/audits/` and looked at no backtest result or price file._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title (IDEAS, EconPapers, NBER, arXiv, a journal, repository or author page). **No PDF rendered** (no `pdftoppm`), so peer-reviewed papers are **abstract only** unless marked "full text". Full text was read through arXiv HTML for five papers: Ghosh et al., Guijarro-Ordonez et al., Bennett et al., Curme et al., Döbelt.
- **Evidence tiers.** Every number from a paper is **T1** (published evidence, not the lab's). Numbers from firm pages, blogs, tutorials and student clubs are T1 but marked **PRACTITIONER**. Numbers from a summary site (CXO Advisory) are marked **(secondary)**. "(search summary)" means a search-engine summary of a page I did not open: **UNVERIFIED**. "My arithmetic" means my own conversion (T0, an idea, not evidence).
- **The session's shared web-search budget ran out partway through.** After that I only opened pages already found. The gaps this left (pairs after 2016, independent tests of short-term momentum) are listed at the end.
- Words used:
  - A **residual return** is the part of a stock's return that its market or sector did not share (for example, the stock's return minus its beta times its sector fund's return). **Peer-relative** means measured against a sector fund, an industry, or similar stocks.
  - **Reversal**: recent losers beat recent winners next. **Momentum**: recent winners keep winning.
  - **Long-short** strategies buy one group and sell another short. The **long leg** is the bought group. The lab can only hold the long leg.
  - **bp** = basis point = 0.01%. A **half-turn** is one side of a round trip (the buy or the sell). **Turnover** is how much of the portfolio is traded, per year. **Break-even cost** is the cost per trade at which the profit falls to zero.
  - **Sharpe ratio**: average return divided by its volatility, per year. **Alpha**: return left after subtracting what known risk factors explain.
  - **k**: the number of stocks bought (and, in long-short papers, sold) each day.

## What this means for league 4 (facts about the evidence and the data, not recommendations)

Ranked by the strength of evidence that the effect still exists in large US stocks after costs. **No source I opened tests any of these on the ~200 largest stocks, at 30 minutes to ten sessions, long-only, after 2016.**

1. **The stock that fell more than its sector or its peers, held about a day to a week (residual reversal, long leg only). Verdict: ALIVE in the residual form, WEAKENED in the plain form.**
   - For: residual reversal earned about twice the plain version and stayed significant after costs in large caps after 1990 (Blitz et al. 2013). Weekly reversal made money after costs only in the 100 and 500 largest US stocks, 1990-2009 (de Groot et al. 2012). Within-industry reversal is larger than the plain kind and appears in large, liquid stocks (Hameed and Mian 2015). Only the residual part of a return reverses, and falls unwind faster than rises (Baldi-Lanfranchi et al. 2026). A mix of short-term signals including industry-relative reversal kept a net alpha after publication and can be held long-only, to 2021 (Blitz et al. 2023).
   - Against: the plain weekly version (raw returns, no peer adjustment) looks dead in mega caps since 2016 in two practitioner tests. A large-cap reversal ETF (UTRN, 2018-2025) closed. After institutional costs, industry-relative reversal was largely unprofitable after 2002 (Do and Faff 2012).
   - Size: tens of bp per week per long position in the 1990-2009 large-cap data (my arithmetic, assuming half the long-short spread came from the long leg). The lab's round trip costs about 2 bp.
2. **The same rule, only when liquidity providers are stretched. Verdict: ALIVE as a condition; untested here.**
   - Reversal pays more when the VIX is high (Nagel 2012), after market declines and in volatile periods (Hameed and Mian 2015), and after a stock's own fall over the past quarter (Cheng et al. 2017). This is a known effect joined to a mechanism for when it is strongest (the brief's second route to "unique").
   - Against: the same trade loses when volatility jumps (Khandani and Lo 2007/2011; Drechsler et al., in the index-reversal note). Stress episodes are few, so statistical power since 2016 is low.
3. **The stock that lagged its closest-moving partner (pairs, long leg only). Verdict: WEAKENED.**
   - Pairs profits are mostly short-term reversal plus one-month industry momentum (Chen et al. 2019). In the largest 30% of stocks the alpha was 24 bp a month after institutional costs (1963-2009). Both pairs and industry-relative reversal were largely unprofitable after 2002 (Do and Faff 2012). The authors' own S&P 500 tests to 2015 report 9-12% a year after costs (Clegg and Krauss 2018; Stübinger et al. 2018).
   - Long-only, this is candidate 1 with a one-stock peer group. It could serve as a neighbour that differs in kind (the peer definition).
4. **Short-term momentum in the most heavily traded stocks, one-month holds. Verdict: CONTESTED.**
   - For: high-turnover stocks continue for a month after costs, and the effect is strongest in the largest stocks (Medhat and Schmeling 2022).
   - Against: one US paper. It fails in China (Yue et al. 2023). I found no US test after publication. The lab cannot compute turnover, because it has no shares outstanding. At one month the sign is opposite to candidate 1 for exactly these stocks. One reading, from Dai et al. (2024): in high-turnover stocks reversal is fast and lasts "a few weeks at most", so the two can coexist at different horizons.
5. **A model's daily ranking of the top 200, long the top group. Verdict: DEAD in the published form; CONTESTED in complex forms.**
   - Against: the published daily rankings of S&P 500 stocks lost their edge. Profit was around zero after costs from 2010 (Fischer and Krauss 2018) and negative in most recent years (Huck 2019). After 2008 all models stayed below 0.1% a day (the text does not say whether before or after costs), and a random forest was near zero in 2018-2024 (Döbelt 2026, preprint). The picks are mostly volatile stocks with a short-term reversal profile (Fischer and Krauss), so this is largely candidate 1 inside a black box.
   - For: a complex residual model reports a net Sharpe of about 1 in the 550 largest stocks to 2016 (Guijarro-Ordonez et al., working paper). The lab's costs are a fifth of the papers'.

**Not a candidate: "the sector fund moves first and the stock follows", within minutes or by the next day. Verdict: DEAD at minutes, WEAKENED at days.** For equity ETFs, fund returns do not lead the prices of the stocks held at minute frequency (Box et al. 2021). Among the 100 largest NYSE stocks, statistically valid lead-lag links at 65-130 minutes almost vanished between 2002-03 and 2011-12 (Curme et al. 2015). A daily lead-lag signal among large NYSE stocks earned 2.4 bp a day before costs and decayed after 2012 (Bennett et al., preprint).

**Caveats that apply to every candidate.**
- **The volatility trap (my inference).** Losers and model picks tend to be high-volatility stocks (Fischer and Krauss). In a rising market, high-volatility stocks can beat a twin of random top-200 stocks without any reversal at all. In one practitioner test, both extreme weekly quintiles beat the middle three (winners +25.7% a year, losers +23.8%). A rule could beat the coin flip through beta (sensitivity to the market) rather than peer-relative mispricing.
- **Trade prices bounce.** Much of the old weekly reversal was bid-ask bounce in trade prices (Conrad, Gultekin and Kaul 1997). The lab's minute bars are trade prices. One cent on a $50 stock is 2 bp, comparable to the published intraday edges in single stocks (my arithmetic; the plan's summary).
- **Earnings.** Reversal is weaker after earnings announcements (Jegadeesh et al. 2025), and the best versions strip announcement days out (Dai et al. 2024). The lab has no earnings dates. SEC EDGAR is the free source and needs the owner's yes.
- **Sector map.** The lab's listed data have no holdings and no sector labels, so each stock's sector must be estimated from returns or come from a new source. The 21 funds include nine sector SPDRs (XLB to XLY) and no communication-services or real-estate fund. That those two sectors exist is my own knowledge; I opened no page on the sector reclassification.
- **Costs.** The papers assume 2 to 25 bp a side, versus the lab's ~1 bp. That helps only if the gross edge still exists in this universe and horizon.

---

## Per-topic entries

### 1. Peer-relative (residual) short-term reversal

- **Papers opened:**
  - Blitz, Huij, Lansdorp, Verbeek (2013), "Short-term residual reversal", *Journal of Financial Markets* 16(3):477-504, doi 10.1016/j.finmar.2012.10.005. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/finmar/v16y2013i3p477-504.html), abstract only. [Robeco summary, 17 Nov 2011](https://robeco.com/en-int/insights/2011/11/short-term-residual-reversal), PRACTITIONER, written by the authors.
  - Huij, Lansdorp (2017), "Residual Momentum and Reversal Strategies Revisited", Erasmus research paper. The record does not say it was peer-reviewed. [RePub](https://repub.eur.nl/pub/100801), abstract only. Numbers from [CXO, 5 Apr 2017](https://www.cxoadvisory.com/momentum-investing/robustness-of-pure-stock-momentum-and-reversal/) (secondary).
  - Da, Liu, Schaumburg (2014), "A Closer Look at the Short-Term Return Reversal", *Management Science* 60(3):658-674, doi 10.1287/mnsc.2013.1766. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v60y2014i3p658-674.html), abstract only. Numbers from [CXO on the 2012 version](https://www.cxoadvisory.com/animal-spirits/refined-short-term-reversal-strategies) (secondary).
  - Hameed, Mian (2015), "Industries and Stock Return Reversals", *JFQA* 50(1-2):89-117. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v50y2015i1-2p89-117_00.html), abstract only. Numbers from [CXO on the March 2010 draft](https://www.cxoadvisory.com/momentum-investing/short-term-reversal-by-industry), co-authored with Huang (secondary).
  - de Groot, Huij, Zhou (2012), "Another look at trading costs and short-term reversal profits", *Journal of Banking & Finance* 36(2):371-382, doi 10.1016/j.jbankfin.2011.07.015. [IDEAS](https://ideas.repec.org/a/eee/jbfina/v36y2012i2p371-382.html), abstract only. Numbers from [CXO on the 2010 working paper](https://www.cxoadvisory.com/?p=6251) (secondary). The 2011 EFMA PDF did not render.
  - Dai, Medhat, Novy-Marx, Rizova (2024), "Reversals and the Returns to Liquidity Provision", *Financial Analysts Journal* 80(2):122-151, doi 10.1080/0015198X.2023.2292534. Abstracts from [NBER w30917](https://www.nber.org/papers/w30917) and the [CFA page](https://rpc.cfainstitute.org/research/financial-analysts-journal/2024/reversals-and-the-returns-to-liquidity-provision). Also the [Dimensional Q&A with Medhat and Novy-Marx](https://www.dimensional.com/dk-en/insights/q-and-a-on-short-run-reversals-with-mamdouh-medhat-and-robert-novy-marx), PRACTITIONER (the authors' firm), read in full.
  - Blitz, Hanauer, Honarvar, Huisman, van Vliet (2023), "Beyond Fama-French Factors: Alpha from Short-Term Signals", *FAJ* 79(4):96-117, doi 10.1080/0015198X.2023.2173492. Peer-reviewed practitioner journal; the authors work at Robeco, which sells such strategies. [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v79y2023i4p96-117.html), abstract only. [Robeco summary of the 2022 working paper](https://robeco.com/en-uk/insights/2022/05/beyond-fama-french-alpha-from-short-term-signals), PRACTITIONER.
  - Blitz, van der Grient, Honarvar (Oct 2023), "Reversing the trend of short-term reversal(s)". SSRN 4575689 returned 403. Read through the [Robeco page](https://www.robeco.com/en-int/insights/2023/10/reversing-the-trend-of-short-term-reversal), PRACTITIONER.
  - Baldi-Lanfranchi, Collin-Dufresne, Daniel (Oct 2026), "Asymmetric Reversals", [NBER w35840](https://www.nber.org/papers/w35840), working paper, abstract only.
  - Jegadeesh, Luo, Subrahmanyam, Titman (2025), "Short-Term Reversals and Longer-Term Momentum around the World", *RFS* 38(12):3673-3728, doi 10.1093/rfs/hhaf057. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v38y2025i12p3673-3728..html), abstract only.
  - Cheng, Hameed, Subrahmanyam, Titman (2017), "Short-Term Reversals: The Effects of Past Returns and Institutional Exits", *JFQA* 52(1):143-173. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i01p143-173_00.html), abstract only.
  - Vo, Liu (2025), "Institutional Investors and Short-Term Return Reversals", *Journal of Accounting, Auditing & Finance*, online 5 June 2025, doi 10.1177/0148558X251347864. [metatoc](https://www.metatoc.com/papers/143033-institutional-investors-and-short-term-return-reversals); the abstract was cut off midway.
  - Hendershott, Menkveld (2014), "Price pressures", *JFE* 114(3):405-423, doi 10.1016/j.jfineco.2014.08.001. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v114y2014i3p405-423.html), abstract only.
  - Conrad, Gultekin, Kaul (1997), *JBES* 15(3):379-386 ([IDEAS](https://ideas.repec.org/a/bes/jnlbes/v15y1997i3p379-86.html)) and Gutierrez, Kelley (2008), *JF* 63(1):415-447 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v63y2008i1p415-447.html)). Both abstract only.
- **Mechanism:**
  - **Who is pushed out of line:** a stock moves on orders that carry no news about its own value. Examples are a fund selling to meet redemptions, a forced sale, or a large buyer working an order. When the whole sector moves, the move is more often news, and it tends to continue. The part of the move the sector did not share is more often noise, and it tends to reverse (Da et al.; Hameed and Mian).
  - **Who is paid to bring it back:** intermediaries and other liquidity providers who take the other side; the reversal is their pay. In NYSE intermediary data the average price pressure is about **0.49%**, with a **half-life of 0.92 days** (Hendershott and Menkveld). The half-life is how long half of the push takes to unwind.
  - **Why it persists:** taking the other side is risky and needs capital. It pays most when providers are constrained (topic 2), it loses when volatility jumps (topic 2), and it needs very high turnover. As a standalone strategy, turnover and costs are "extremely high" (Dimensional Q&A). Dimensional uses reversal only as a screen that delays costly trades in its normal rebalancing.
  - **Which side:** Da et al. tie the loser (long) side to liquidity shocks such as fire sales, and the winner side to sentiment plus limits on short selling. Baldi-Lanfranchi et al. find that only the residual part reverses (the systematic part continues), and that positive residual shocks take much longer to unwind than negative ones.
- **Sample and size** (long-short and gross unless stated):
  - Huij-Lansdorp (secondary), US 1986-2008, monthly, equal-weighted quintiles (fifths of the ranking): residual reversal **11.1% a year**, volatility 9.4%, return-to-risk 1.18. Plain reversal: 4.4%, 19.9%, 0.22.
  - Da et al. (secondary, 2012 version), Jan 1982 to Mar 2009, relatively large and liquid stocks (about 75% of US market value), monthly:
    - Plain reversal: 0.67% a month raw (0.33% three-factor alpha).
    - Within-industry: **1.20%** (0.92%).
    - The residual left after stripping cash-flow news measured from analyst forecasts: 1.57% (1.34%). The residual version stays "economically significant" after a 0.80% monthly friction.
  - Hameed-Mian (secondary, 2010 draft), NYSE/AMEX 1963-2006, 24 industries:
    - Within-industry reversal **1.46% a month** (s.d. 2.9%), against 1.05% (s.d. 4.1%) for the plain version.
    - Skipping a week between ranking and holding removes the plain effect but not the within-industry one.
    - Adding across-industry momentum gives 2.3% a month raw (2.0% risk-adjusted), positive in 77% of months.
  - de Groot et al., 1990-2009, ranked on one-week returns, rebalanced daily with a one-day skip, long the bottom tenth and short the top tenth (secondary):
    - In the 1,500 largest US stocks: **0.9% a week gross**, a loss after costs.
    - Net of costs: about **0.2% a week in the 500 largest** and **0.6% in the 100 largest**. With a rule that trades less: 0.4% and 0.7%.
    - Costs were modelled for trades of about $1 million. The abstract says "30-50 basis points per week net of trading costs".
  - Blitz et al. 2023, MSCI World constituents (small caps excluded), Dec 1985 to Dec 2021, monthly equal-weighted quintiles. Five signals, including industry-relative reversal and one-month industry momentum (Robeco summary):
    - Each signal: six-factor alpha **6-8% a year**, turnover 1,300-2,000% a year, break-even cost **below 25 bp per single trip**, net alpha below −2% a year at 25 bp.
    - The composite of all five: six-factor alpha above 12% a year, break-even above 30 bp.
    - Rule "buy the top 10%, keep while in the top 50%": net six-factor alpha above 6% a year.
- **Large stocks:**
  - For: residual reversal significant after costs in large caps after 1990 (Blitz 2013). Only the 100 and 500 largest were profitable net (de Groot). Within-industry reversal present "including large and liquid" stocks (Hameed-Mian abstract). Weekly data 1980-2017: in the first half, the largest fifth reversed more strongly than the smallest (Vo and Liu; the rest of the abstract was cut off).
  - Against: CXO's reading of the Hameed-Mian draft says the effect is stronger in illiquid, small, volatile stocks. Dai et al.'s framework implies weaker reversal in larger stocks (Q&A, no figures).
- **Costs assumed:** about $1 million per trade under two friction models (de Groot); 0.80% a month (Da et al.); 25 bp per single trip (Blitz 2023); commissions, market impact and short-sale fees (Do and Faff, topic 3). All are far above the lab's ~1 bp a side.
- **Long-only:**
  - Blitz et al. 2023 (abstract): the alpha "can be captured in long-only portfolios". It survives delays of several days and persists out of sample and after publication.
  - Da et al.: the loser side is the liquidity-shock side. Baldi-Lanfranchi et al.: falls unwind faster, so the long side is the faster one.
  - de Groot, Huij-Lansdorp and Hameed-Mian, as summarised, do not split the legs.
- **After the sample, after publication, since 2016:**
  - Huij-Lansdorp, 2009-2015: residual reversal had a higher return-to-risk ratio than plain reversal in every market. Plain reversal was generally unattractive. The out-of-sample gains were mostly modest (gross).
  - Dai et al. (Q&A): average reversal returns fell over the last 20 years as liquidity improved, but the adjusted strategies remain reliable. In high-volatility, high-turnover stocks the reversal lasts "a few weeks at most".
  - Robeco (Oct 2023) treats the possible disappearance of plain reversal as a growing concern. It reports that adding short-term industry and factor momentum gives "double the risk-adjusted return", and that the enhanced versions stay effective over time. This was folded into Robeco's "Quantum short-term alpha" strategy; I found no track record for it.
  - Jegadeesh et al. 2025: reversals are weaker after earnings announcements and larger where noise trading is heavier, in US and international data.
  - **Plain weekly reversal in mega caps since 2016 (PRACTITIONER, raw returns, not residuals):**
    - [QuantConnect tutorial](https://www.quantconnect.com/forum/discussion/15311) by Jing Wu (undated, a draft under review). The 100 stocks with the most dollar volume, 22-day return, weekly, long 10 losers and short 10 winners, costs not stated. Sharpe **0.287 for 2016-2020**, against 0.754 for the S&P 500.
    - [GitHub `nalimmm/short-term-reversal`](https://github.com/nalimmm/short-term-reversal) (undated). Forty hand-picked current large caps, so it has survivorship bias. 5-day return, weekly, 5 bp a leg. Test Sharpe **−0.385** (95% interval −1.26 to +0.38). Both extreme fifths beat the middle (U-shape).
  - **Fund:** see the table near the end (UTRN, 2018-2025).
- **Conflicting evidence:**
  - Do and Faff (2012): after commissions, market impact and short fees, industry-relative reversal and pairs were "largely unprofitable since 2002".
  - A search snippet of the 2011 EFMA version of de Groot et al. mentions −7 bp a week net for one large-cap variant (UNVERIFIED).
  - Conrad et al. (1997): much of the weekly contrarian profit was bid-ask bounce. With bid prices it disappears for NASDAQ-NMS stocks and mostly for NYSE/AMEX, and what remains vanishes at trivial costs.
  - Gutierrez and Kelley (2008): the weekly reversal is followed by momentum that cancels it within a year.
  - Medhat and Schmeling (topic 6): large, high-turnover stocks continue at one month.
- **Verdict:** **ALIVE** in the residual and industry-relative form. Several independent groups find it, with out-of-sample support to 2015, survival after publication to 2021, and long-only capture per Blitz et al. **WEAKENED** in the plain raw form. Untested in any opened source at one to ten sessions on the ~200 largest US stocks after 2016.
- **State variables:** market declines and volatile periods (stronger); a stock's own fall over the past quarter (stronger); stock volatility (faster and shorter); turnover (low means more persistent); earnings announcements (weaker after); the sector's own move (continues); the sign of the residual (falls unwind faster).
- **What the lab's data can measure:**
  - Can: each stock's return minus its sector SPDR's return (with a trailing beta), or minus the average of its most correlated peers in the top 200, daily or in minutes since 2016; the stock's own multi-week decline; SPY; the VIX.
  - Cannot: analyst forecasts (Da et al.'s cash-flow news); earnings dates (Dai et al.; Jegadeesh et al.) without EDGAR; institutional trading (Cheng et al.); order imbalances (Hameed-Mian), where minute trade counts and VWAP give only crude stand-ins; market value (no shares outstanding).
  - The stock-to-sector map is not in the listed data (see the caveats above).
- **Gross edge per trade against ~1 bp a side (my arithmetic, T0):**
  - Suppose the long leg earned half of the long-short spread. Then de Groot's net figure for the 100 largest (≥0.6% a week, 1990-2009) implies roughly **30 bp per one-week long trade**. The within-industry monthly spreads (1.2-1.46% a month) imply **14-17 bp per week**.
  - Against a round trip of about 2 bp, these would clear costs about ten times over, but only if the effect still exists in this universe and at this horizon. No opened source shows that after 2016.
  - Blitz et al.'s break-even below 25 bp per single trip implies a gross edge below about 50 bp per monthly round trip.
  - Hendershott and Menkveld's 0.49% average pressure with a 0.92-day half-life implies roughly 25 bp unwinding in the first day, for the pushes that intermediaries absorb. The lab cannot see inventories, so a residual return is only a noisy proxy for them.

### 2. Reversal pay that rises with stress, and the losses when volatility jumps

- **Papers opened:**
  - Nagel (2012), "Evaporating Liquidity", *RFS* 25(7):2005-2039. [NBER w17653](https://www.nber.org/papers/w17653), abstract only. Sample 1998-2010 per a search summary of the working paper's figure (UNVERIFIED).
  - Khandani, Lo (2007), "What Happened to the Quants in August 2007?", *Journal of Investment Management* 5:29-78. [MIT page](https://web.mit.edu/Alo/www/Papers/august07.html), abstract only.
  - Khandani, Lo (2011), "...Evidence from Factors and Transactions Data", *Journal of Financial Markets* 14(1):1-46 (volume and pages from a search summary of the MIT DSpace record). [MIT page](https://web.mit.edu/Alo/www/Papers/august07b.html), abstract only.
  - [CXO on Khandani-Lo](https://www.cxoadvisory.com/?p=1434) (secondary).
  - Hameed-Mian and Cheng et al. (topic 1). Drechsler, Moreira, Savov (NBER w27959) and Rad, Low, Faff (2016): opened by the index-reversal and 11-28 reversal notes, not re-opened.
- **Mechanism:** liquidity providers have limited capital. When volatility is high they step back. A forced seller then pushes the price further, and the pay for taking the other side rises (Nagel; Hameed-Mian). The same providers lose when volatility jumps suddenly, because they hold the losers when everything falls together (Drechsler et al.; Khandani-Lo). Part of the high average pay is compensation for that crash risk.
- **Sample and size:**
  - Nagel: the VIX predicts reversal returns. Expected returns and conditional Sharpe ratios rise sharply when the VIX is high, as in 2007-09. Reversal across industry portfolios earns little on average but high returns when the VIX is high. No magnitudes on the page.
  - Khandani-Lo (secondary): a simple contrarian strategy (buy yesterday's losers, sell yesterday's winners), daily data Jan 1995 to Aug 2007.
    - Its profitability "declined steadily since 1995". The leverage needed to keep the same average daily return rose **4.5 times from 1998 to 2007**.
    - Gross of costs; small caps gave the largest returns; returns fell as hedge-fund assets grew.
  - Khandani-Lo 2011: a simple market-making strategy on transaction data lost significantly in the week of 6 August 2007 and was positive before and after. The unwind began in July 2007, and market-making capital withdrew from 8 August. The intraday horizons and magnitudes are not on the page (UNVERIFIED).
- **Large stocks:** not in any opened abstract. A search summary says a later paper finds about 9 bp more reversal return per VIX point in a large-stock version (UNVERIFIED, source unclear).
- **Long-only:** the long leg holds the losers, which is the leg hit hardest when a volatility jump forces sellers.
- **After publication:** I found no independent test of VIX conditioning in large stocks after 2012 (UNVERIFIED as a negative). Drechsler et al. (2020, working paper) read the VIX link as pay for volatility risk.
- **Conflict:** a high VIX raises the expected pay, and a jump in the VIX brings the losses. Gains concentrate in a few crises, so a sample since 2016 has few independent episodes.
- **Verdict:** **ALIVE** as a conditioning variable in the literature to about 2010-2014. Untested here, with low statistical power after 2016.
- **State variables:** the VIX level (higher pay); jumps in the VIX (losses); market declines; a stock's own fall over the past quarter; crowding (Khandani-Lo); dealer capital.
- **Lab data:** daily VIX, SPY minutes and days. Measurable. Under the brief, if a fund version ("buy after a drop when the VIX is high") was run, the stock version enters only because the published effect is a single-stock effect.
- **Edge against cost:** no per-trade figure on the opened pages. Qualitatively, it should be larger than topic 1's on fewer days.

### 3. A matched partner: pairs trading, its decline, and what its long leg is

- **Papers opened** (the 11-28 reversal note covers Gatev et al., Do-Faff 2010 and Rad et al. 2016; not repeated):
  - Gatev, Goetzmann, Rouwenhorst (2006), *RFS* 19(3):797-827, doi 10.1093/rfs/hhj020. [EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:19:y:2006:i:3:p:797-827), abstract.
  - Do, Faff (2012), "Are pairs trading profits robust to trading costs?", *J. Financial Research* 35(2):261-287. [Strathprints](https://strathprints.strath.ac.uk/41722/), abstract.
  - Chen, Chen, Chen, Li (2019), "Empirical Investigation of an Equity Pairs Trading Strategy", *Management Science* 65(1):370-389, doi 10.1287/mnsc.2017.2825. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v65y2019i1p370-389.html), abstract.
  - Clegg, Krauss (2018), "Pairs trading with partial cointegration", *Quantitative Finance* 18(1):121-138. [IDEAS](https://ideas.repec.org/a/taf/quantf/v18y2018i1p121-138.html), abstract.
  - Stübinger, Mangold, Krauss (2018), "Statistical arbitrage with vine copulas", *Quantitative Finance* 18(11):1831-1849. [IDEAS](https://ideas.repec.org/a/taf/quantf/v18y2018i11p1831-1849.html), abstract.
- **Mechanism:** two close substitutes drift apart because one receives orders that carry no news. Arbitrageurs bet on them coming back together. It persists because some gaps are news (a real change in one firm), and because convergence can take longer than an arbitrageur's capital lasts.
- **Sample and size:**
  - Gatev et al.: 1962-2002, up to **11% a year** in excess returns for self-financing portfolios of top pairs. Profits exceed conservative cost estimates. Bootstrap tests separate the effect from plain reversal.
  - Do-Faff 2012: 1963-2009, after commissions, market impact and short fees. About 30 bp a month for well-matched pairs within refined industries, and **24 bp a month alpha in the largest 30% of stocks**. Industry-relative reversal earned more, with more risk. Both were "largely unprofitable since 2002".
  - Clegg-Krauss: S&P 500 constituents 1990-2015, free of survivorship bias, above 12% a year after costs (the authors' own backtest; the cost level is not on the page).
  - Stübinger et al.: S&P 500 1992-2015, **9.25% a year after costs**, Sharpe 1.12, maximum drawdown 6.57%. In stress periods, more than 90% of the fitted copulas show joint tail dependence.
- **What pairs profits are:** Chen et al. form pairs on past return correlation. A stock converges toward its partners over the next month. Profits are mostly explained by short-term reversal and a one-month industry momentum.
- **Long-only:** the account can hold only the laggard. That is the bet of topic 1 with a one-stock (or few-stock) peer group in place of a sector fund. No opened paper reports the long leg alone.
- **Since 2016:** I found no opened test (the search budget ran out; UNVERIFIED as a negative).
- **Verdict:** **WEAKENED** in the classic form, net of costs after 2002. In long-only form it reduces to topic 1 with a different peer definition.
- **State variables:** market turbulence and volatility (helps); news behind the gap (hurts); how stable the pair's relation is.
- **Lab data:** daily closes of the top 200 since 2016 give correlation or distance partners. A 6-12 month formation window (the 11-28 note's design) uses part of round 1.
- **Edge against cost:** 24 bp a month after institutional costs in the largest 30% (1963-2009) implies a gross edge of tens of bp per trade held for weeks (my reading). The binding problem is decay, not the lab's cost.

### 4. The stock against its sector fund: residual statistical arbitrage and its successors

- **Papers opened:**
  - Avellaneda, Lee (2010), "Statistical arbitrage in the U.S. equities market", *Quantitative Finance* 10(7):761-782. [NYU CIMS abstract](https://cims.nyu.edu/ams/abstracts/avellaneda.html); the IDEAS record was opened by the 11-28 note.
  - Guijarro-Ordonez, Pelger, Zanotti, "Deep Learning Statistical Arbitrage", arXiv 2106.04028 (September 2022 draft; no venue on the page). Full text through [ar5iv](https://ar5iv.labs.arxiv.org/html/2106.04028), about 90% read.
  - Ghosh et al. (topic 7), full text: it states the cost convention of 0.05% per half-turn and attributes it to Avellaneda and Lee.
  - Sun (2025), [Warsaw WP 2025-21](https://ideas.repec.org/p/war/wpaper/2025-21.html), abstract: Chinese stocks, not US.
- **Mechanism:** the same as topic 1, measured on daily residuals against the stock's sector ETF or statistical factors. A residual far below its own recent average is bought, and the bet is that it reverts. The **s-score** counts how many standard deviations the residual sits from its own mean, so the reference point is the stock's own recent history.
- **Sample and size:**
  - Avellaneda-Lee, net of costs:
    - Factor-based (PCA) strategies: Sharpe **1.44 over 1997-2007**, 0.9 over 2003-2007.
    - Sector-ETF strategies: Sharpe **1.1 over 1997-2007**, with "a similar degradation after 2002".
    - ETF strategies that measure time in volume ("trading time"): Sharpe 1.51 over 2003-2007.
    - Performance is tied to the market cycle and is consistent with the August 2007 unwind.
  - Guijarro-Ordonez et al.: about 550 of the largest US stocks (prior-month value above 0.01% of the total), daily, out of sample Jan 2002 to Dec 2016.
    - A neural network on factor residuals: Sharpe 4.16, 8.7% a year, volatility 2.1%, gross.
    - The parametric benchmark in the Avellaneda-Lee style: Sharpe 0.97, 3.8% a year.
    - Net of 5 bp per transaction and 1 bp per short position: Sharpe **0.94-1.24**, about 5-6.6% a year.
    - Turnover was higher in 2007-09 and lower in 2011-15.
  - Sun (China, 2005-2024, 10 bp round trip): Sharpe about 0.90-0.95. Adding volume helps the ETF models.
- **Large stocks:** Guijarro-Ordonez et al. use large stocks by construction. Avellaneda-Lee test the broad US market.
- **Long-only:** neither splits the legs. Guijarro-Ordonez et al. say the two legs carry roughly equal weights.
- **After:** I found no independent replication of the ETF version after 2007. Guijarro-Ordonez et al. end in 2016, and I found nothing after 2016 (both UNVERIFIED as negatives). At 15-minute bars, only 2.7% of US names show significant out-of-sample directional reversal (Kitron-Wengrowicz, intraday note).
- **Verdict:** **WEAKENED** for the simple residual-reversion rule, which decayed after 2002 by its own authors' account. **CONTESTED** for complex residual models: the authors' results run to 2016, with no independent test and a model refit every 125 days on 1,000 days of data.
- **State variables:** the market cycle and liquidity crises; volume ("trading time"); the volatility regime.
- **Lab data:** stock and SPDR minutes and days since 2016. The papers' 60-day regression windows fit inside the lab's history. Sector map: see topic 1.
- **Edge against cost:** net Sharpe about 1 after 5 bp per transaction, five times the lab's cost. The pages I read give no size per trade.

### 5. Who moves first: the sector fund, bigger peers and linked stocks, inside the day and across days

- **Papers opened** (Cohen-Frazzini, Menzly-Ozbas, Lo-MacKinlay, Chordia-Sarkar-Subrahmanyam and Huth-Abergel are in the lead-lag note):
  - Hou (2007), "Industry Information Diffusion and the Lead-lag Effect in Stock Returns", *RFS* 20(4):1113-1138. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v20y2007i4p1113-1138.html), abstract.
  - Curme, Tumminello, Mantegna, Stanley, Kenett (2015), "Emergence of statistically validated financial intraday lead-lag relationships", *Quantitative Finance* (the HTML header names the journal; volume 15(8):1375-1386 is from an IDEAS address in search results). Full text through [ar5iv](https://ar5iv.labs.arxiv.org/html/1401.0462).
  - Bennett, Cucuringu, Reinert, "Lead-lag detection and network clustering for multivariate time series with an application to the US equity market", arXiv 2201.08283, labelled a preprint. Full text through [ar5iv](https://ar5iv.labs.arxiv.org/html/2201.08283).
  - Box, Davis, Evans, Lynch (2021), "Intraday arbitrage between ETFs and their underlying portfolios", *JFE* 141(3):1078-1095. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:141:y:2021:i:3:p:1078-1095), abstract.
  - Glosten, Nallareddy, Zou (2021), *Management Science* 67(1):22-47 ([IDEAS](https://ideas.repec.org/a/inm/ormnsc/v67y2021i1p22-47.html)) and Huang, O'Hara, Zhong (2021), *RFS* 34(3):1280-1316 ([IDEAS](https://ideas.repec.org/a/oup/rfinst/v34y2021i3p1280-1316..html)). Both abstract only.
  - Cartea, Cucuringu, Shi, "Intraday Lead-Lag Relationships in Idiosyncratic Stock Returns", SSRN 6811380: 403, **UNVERIFIED**. A search summary says the lead-lag in residual returns is stronger and more persistent at higher sampling frequencies.
- **Mechanism:** news about an industry reaches some stocks late because attention is limited (Hou; Cohen-Frazzini). Arbitrageurs who watch both prices close the gap. It persists only where attention is scarce: small, neglected firms. In large stocks, fast traders and ETFs keep related prices in step.
- **Sample and size:**
  - Hou: big firms lead small firms, mainly within industries. The lag comes mostly from slow reactions to bad news and is strongest in small, less competitive, neglected industries.
  - Curme et al.: the 100 largest NYSE stocks, 2002-03 against 2011-12, returns over 5 to 130 minutes.
    - Fewer validated lead-lag links in 2011-12. At 65 minutes: **29 links fell to 2**. At 130 minutes: 2 fell to 1.
    - Same-time correlation rose. There is no trading test.
  - Bennett et al.: 434 NYSE stocks among the 500 with the most dollar volume, daily, 2000-2019.
    - A cluster lead-lag signal: Sharpe **0.62** (S&P 500: 0.40), mean **2.4 bp a day**, volatility-targeted.
    - **No costs.** "A decay in the performance of the signal after 2012".
  - Box et al.: minute returns and order imbalances for equity ETFs (423 domestic equity ETFs per a search summary). **ETF returns do not lead the prices of the stocks they hold.** Gaps open from moves in the stocks and close through ETF quote updates. There is little relation at daily frequency either.
  - Glosten et al.: ETF trading makes systematic earnings news reach stocks with weak information environments sooner, with no effect on well-covered stocks. Huang et al.: investors use industry ETFs to hedge industry risk while trading stock-specific information.
- **Large stocks:** the evidence for lags sits in small stocks (Hou). Among the largest, lags shrank (Curme) and the fund does not lead (Box).
- **After:** Curme et al. to 2012. Bennett et al.: decay after 2012. The lead-lag note: customer momentum smaller and insignificant after discovery (Pinchuk 2023).
- **Verdict:**
  - **DEAD** for "the stock follows its sector fund within minutes" in large stocks: one direct negative and no support.
  - **WEAKENED** for daily lead-lag among clusters of large stocks.
  - Monthly linked-firm momentum: **WEAKENED** (lead-lag note), and the lab cannot measure the links.
- **State variables:** bad news (slower); neglect (stronger, not measurable); hours before macro announcements and large-stock illiquidity (lead-lag note).
- **Lab data:** minute bars for the stocks, the nine SPDRs and SPY since 2016 make every version above testable. There is no analyst coverage, no holdings and no customer-supplier data.
- **Edge against cost:** 2.4 bp a day before costs is about one round trip at the lab's cost if traded daily (my arithmetic). At tick level the edge is below the spread (Huth-Abergel).

### 6. Short-term momentum among high-turnover stocks

- **Papers opened:**
  - Medhat, Schmeling (2022), "Short-term Momentum", *RFS* 35(3):1480-1526 (IDEAS record opened by the 11-28 note). [CEPR DP15857 (Feb 2021)](https://econpapers.repec.org/RePEc:cpr:ceprdp:15857), abstract.
  - Yue, Li, Ruan (2023), "Does short-term momentum exist in China?", *Pacific-Basin Finance Journal* 77, doi 10.1016/j.pacfin.2022.101920. [IDEAS](https://ideas.repec.org/a/eee/pacfin/v77y2023ics0927538x22002153.html), abstract.
- **Definition:** **share turnover** is shares traded divided by shares outstanding. The paper sorts on last month's return and last month's turnover.
- **Mechanism (claimed):** some investors underreact to the information that prices reveal when trading is heavy. Heavy trading signals information rather than noise.
- **Sample and size:**
  - Abstract: low-turnover stocks reverse and high-turnover stocks continue. Short-term momentum is "as profitable and as persistent" as ordinary momentum, survives costs, and is strongest in the largest, most liquid and most widely covered stocks.
  - A search summary gives winners minus losers of **1.37% a month (t 4.74)** in the highest-turnover tenth and −1.41% (t 7.13) in the lowest (UNVERIFIED).
  - A [catalogue page](https://paperswithbacktest.com/strategies/short-term-momentum) quotes the paper calling it "exclusively a large-cap phenomenon" (secondary).
- **Long-only:** not reported on the opened pages.
- **After publication:** I found no US test (the search budget ran out; UNVERIFIED as a negative). In China there is only reversal, no short-term momentum (Yue et al.).
- **Conflict:** at one month in the largest stocks, this runs opposite to topic 1. One reading, from Dai et al. (whose abstract says their patterns help reconcile conflicting results): reversal in high-turnover stocks is fast (weeks), and plain one-month returns are polluted by earnings drift and industry momentum. Gervais et al. (11-28 note): unusually high volume predicts higher returns over the next month.
- **Verdict:** **CONTESTED.**
- **State variables:** turnover (the sort itself); analyst coverage (stronger).
- **Lab data:** no shares outstanding, so no turnover. Dollar volume, and volume relative to the stock's own history, are available, but they are different variables. The horizon is one month, beyond the brief's ten sessions.
- **Edge against cost:** if the long leg earned half of the unverified 1.37% a month, that is about 70 bp per monthly trade against about 2 bp (my arithmetic). Cost is not the problem; the evidence and the measurement are.

### 7. Machine-learned daily rankings of S&P 500 stocks and their decay

- **Papers opened:**
  - Krauss, Do, Huck (2017), "Deep neural networks, gradient-boosted trees, random forests: Statistical arbitrage on the S&P 500", *EJOR* 259(2):689-702, doi 10.1016/j.ejor.2016.10.031. Abstracts from [IDEAS](https://ideas.repec.org/a/eee/ejores/v259y2017i2p689-702.html) and the [FAU working paper](https://ideas.repec.org/p/zbw/iwqwdp/032016.html).
  - Fischer, Krauss (2018), "Deep learning with long short-term memory networks for financial market predictions", *EJOR* 270(2):654-669, doi 10.1016/j.ejor.2017.11.054. Abstracts from [IDEAS](https://ideas.repec.org/a/eee/ejores/v270y2018i2p654-669.html) and the [FAU working paper](https://econpapers.repec.org/RePEc:zbw:iwqwdp:112017).
  - Huck (2019), "Large data sets and machine learning: Applications to statistical arbitrage", *EJOR* 278(1):330-342, doi 10.1016/j.ejor.2019.04.013. [IDEAS](https://ideas.repec.org/a/eee/ejores/v278y2019i1p330-342.html), abstract.
  - Ghosh, Neufeld, Sahoo (2022), *Finance Research Letters* 46:102280. Full text through [ar5iv](https://ar5iv.labs.arxiv.org/html/2004.10178).
  - Döbelt (13 Aug 2026), "Cross-Sectional Heterogeneity in LSTM Networks for Financial Time Series", preprint (q-fin). Full text through [arXiv HTML](https://arxiv.org/html/2608.05755v2), most of it read.
  - Avramov, Cheng, Metzker (2023), "Machine Learning vs. Economic Restrictions", *Management Science* 69(5):2587-2619, doi 10.1287/mnsc.2022.4449. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v69y2023i5p2587-2619.html), abstract.
  - Jiang, Kelly, Xiu (2023), "(Re-)Imag(in)ing Price Trends", *JF* 78(6):3193-3249 (journal details from a search summary; Wiley and SSRN returned 403). Authors and title confirmed by the [Chicago Booth Review summary](https://www.chicagobooth.edu/review/how-self-driving-car-technology-can-help-machines-trade-stocks). Numbers from [BSIC](https://bsic.it/technical-analysis-on-steroids/), a student investment club: PRACTITIONER, secondary.
  - Guijarro-Ordonez et al.: topic 4.
- **Mechanism:** the models bring no mechanism of their own. Fischer and Krauss find that the LSTM's picks are high-volatility stocks with a short-term reversal profile. Döbelt says the time pattern the model learns reflects Lehmann's (1990) short-horizon reversal. So daily rankings built on lagged returns mostly repackage topic 1 in volatile stocks.
- **Sample and size:**
  - Krauss et al.: S&P 500 constituents 1992-2015, free of survivor bias, daily, k = 10 long and 10 short. An ensemble earned above **0.45% a day before costs**, and "profits are declining in recent years". After costs, 0.25% a day per a search summary of the working paper (UNVERIFIED).
  - Fischer-Krauss: LSTM **0.46% a day**, Sharpe 5.8, before costs, 1992-2015.
    - Clear outperformance 1992-2009. **From 2010, profitability fluctuated around zero after costs.**
    - A simple rule-based reversal strategy earned 0.23% a day before costs.
  - Huck: up to 300 US large caps, about 600 predictors, a 22-year trading period, holds of one or five days.
    - Excess returns were positive in 1993-2008 but shrank a lot after costs and risk factors.
    - In the most recent period, **negative in most years**. More features did not reliably raise alpha.
  - Ghosh et al.: out of sample 1993-2018.
    - Trading from open to close: LSTM 0.644% a day before costs and 0.444% after 0.05% per half-turn (0.2% a day).
    - The Fischer-Krauss next-day setup re-run: LSTM **0.414% before, 0.214% after**; random forest 0.389% and 0.189%. Adding Nov 2015 to Dec 2018 cut Fischer-Krauss's 0.46% to 0.41%.
    - The third subperiod is called a "time-period of deterioration", with no numbers.
    - The universe keeps stocks with complete history at the end of each period, a possible survivorship bias that the paper does not discuss.
  - Döbelt (preprint): S&P 500 constituents from monthly lists, Jan 1995 to Dec 2024, with delisted stocks kept. 27 periods of three years' training and one year's testing; k = 10; 2 bp per half-turn.
    - Pooled across all periods: base LSTM 0.091% a day before costs (Sharpe 1.26) and **0.033% after (Sharpe 0.39)**. Sector-aware LSTM 0.100% and 0.053% (0.69). Random forest after costs: Sharpe 0.53.
    - "After 2008, the performance of all 3 models is consistently below 0.1% average daily return" (the text does not say whether before or after costs). Some years after 2009 have negative Sharpe ratios.
    - Random forest in 2018-2024: Sharpe "either marginally above 0 or negative". 2020 is the exception.
  - Jiang-Kelly-Xiu (BSIC, secondary): image models trained 1993-2000 and tested 2001-2019.
    - Equal-weighted long-short Sharpe 7.2, 6.8 and 4.9 for 5-, 20- and 60-day models.
    - "When restricting the universe to the 500 largest stocks, the Sharpe ratio drops to slightly above 1" (not confirmed on the paper).
    - BSIC's own replication on 20 mega caps, 2021-2025 (top 5 against bottom 5, 20-day holds): Sharpe 0.42, against 0.78 for the S&P 500, before costs.
  - Avramov et al.: deep-learning profits come from hard-to-arbitrage stocks and from periods when arbitrage is constrained.
    - They weaken a lot without microcaps, distressed firms or high-volatility periods, and costs hurt further through turnover.
    - They "remain profitable on the long side and in recent years".
- **Large stocks:** Huck (300 large caps) decayed. Jiang-Kelly-Xiu on the 500 largest: Sharpe about 1 (secondary). Guijarro-Ordonez et al. (550 largest): net Sharpe about 1 to 2016.
- **Long-only:**
  - Ghosh et al., next-day setup, before costs: long leg **0.257% a day** against short leg 0.158%. These are raw returns, so the long leg includes the market's drift.
  - Döbelt, appendix table (units not stated): long 0.006 against short 0.028 for the base LSTM, so most of the return came from the short leg.
  - Avramov et al.: the long side survives.
- **Costs assumed:** 5 bp per half-turn (Krauss, Fischer-Krauss and Ghosh, following Avellaneda-Lee); 2 bp (Döbelt); 5 bp plus 1 bp per short position (Guijarro-Ordonez).
- **Fund:** AIEQ, the AI Powered Equity ETF ([TechBrew, 26 Jan 2022](https://www.techbrew.com/stories/2022/01/26/how-the-world-s-first-ai-managed-etf-stacks-up-almost-five-years-later)). It launched in 2017, run by EquBot with IBM Watson, and tracks about 6,000 US companies. At publication it was up 57% since inception, against 84% for the S&P 500 total return. It is not a daily-ranking strategy (it also reads news and fundamentals).
- **Verdict:**
  - **DEAD** for the published daily rankings on lagged returns, after about 2010, at 5 bp a half-turn.
  - **WEAKENED** at 2 bp: positive pooled over 1995-2024, small after 2008, near zero in 2018-2024.
  - **CONTESTED** for complex residual and image models in large stocks.
- **State variables:** crises (2008, and 2020 as the good year since); how widely the tools are available (the decay story told by Ghosh and Huck); the volatility of the picks.
- **Lab data:** daily stock bars only from 2016. Krauss-style models use 240-day inputs and 750-day training windows, so a model trained on the lab's data would use most of round 1 before its first trade (my arithmetic). The frozen-model rules in the small-frozen-models note apply.
- **Edge against cost (my arithmetic):**
  - Döbelt's figure after 2008 is below 10 bp a day for the 20-stock long-short book. Its cost basis is not stated, and the pooled gross was 9.1 bp. If the legs were equal, that is at most about 5 bp a day for the long leg. Against about 2 bp per round trip, that is thin.
  - Fischer-Krauss's "around zero after about 0.2% a day of costs" in 2010-2015 implies about 20 bp a day gross long-short, which conflicts with Döbelt.

---

## Own sample, after the sample, after publication, funds

| Effect | Paper's own sample | After the sample | After publication or since 2016 | Fund launched and what became of it |
|---|---|---|---|---|
| Residual reversal | 1986-2008 (Huij-Lansdorp US); post-1990 large caps (Blitz 2013) | 2009-2015: better than plain, modest gains (gross) | Plain form in doubt and an enhanced form reported (Robeco 2023); composite net alpha, long-only, to 2021 (Blitz 2023) | Robeco "Quantum short-term alpha" (no record found) |
| Within-industry reversal | 1963-2006 (Hameed-Mian draft); 1982-2009 (Da et al.) | Smaller over 20 years but reliable (Dai et al.) | Largely unprofitable after 2002 at institutional costs (Do-Faff 2012) | None found |
| Weekly reversal, large caps | 1990-2009, top 100 and 500 net positive (de Groot) | 2016-2020 Sharpe 0.29 long-short (QuantConnect, PRACTITIONER); a negative test Sharpe on 40 mega caps (GitHub, PRACTITIONER) | — | **UTRN**, Vesper U.S. Large Cap Short-Term Reversal Strategy ETF: inception 20 Sept 2018 per [ETFRC](https://www.etfrc.com/UTRN), 0.75% fee, 25 equally weighted S&P 500 stocks picked weekly (search summary). Liquidation announced 4 Mar 2025, last trading about 25 Mar 2025, no reason given ([PR Newswire](https://www.prnewswire.com/news-releases/exchange-traded-concepts-to-close-and-liquidate-the-vesper-us-large-cap-short-term-reversal-strategy-etf-nyseutrn-302391701.html)). Return record UNVERIFIED (the ETFRC figures are internally inconsistent) |
| VIX-conditioned reversal | 1998-2010 (Nagel, UNVERIFIED dates) | Re-read as volatility-risk pay (Drechsler et al. 2020) | No independent large-stock test found | None found |
| Pairs | 1962-2002 (Gatev et al.) | 0.24% a month in 2003-09 (Do-Faff 2010); fewer trades after 2009 (Rad et al.) | Authors' S&P 500 tests positive to 2015; nothing after 2016 found | None found |
| Sector-ETF residual stat arb | 1997-2007, decline after 2002 (Avellaneda-Lee) | Complex residual models, net Sharpe about 1, 2002-2016 (Guijarro-Ordonez) | Nothing after 2016 found | None found |
| ML daily rankings | 1992-2015 (Krauss; Fischer-Krauss) | Deterioration to 2018 (Ghosh); negative recent years (Huck) | After 2008 below 0.1% a day (cost basis not stated); random forest 2018-2024 near zero (Döbelt, to 2024) | AIEQ (2017): up 57% against 84% for the S&P 500 TR to Jan 2022; not a daily ranking |
| Short-term momentum | US and international (dates UNVERIFIED) | China: none (Yue et al. 2023) | No US test found | None found |
| Lead-lag, large stocks | 2002-03 against 2011-12 links shrinking (Curme); 2000-2019 daily (Bennett) | Decay after 2012 (Bennett) | ETF does not lead its holdings at minute level (Box 2021) | None found |
| Image CNN (Jiang-Kelly-Xiu) | 2001-2019 out of sample | 2021-2025, 20 mega caps, Sharpe 0.42 gross (BSIC, PRACTITIONER) | — | None found |

## State variables across topics

| Variable | Direction | Sources | Can the lab measure it? |
|---|---|---|---|
| VIX level | Higher reversal pay | Nagel 2012 | Yes (daily VIX) |
| A jump in volatility | Losses for reversal and liquidity provision | Drechsler et al.; Khandani-Lo | Yes (VIX change) |
| Market decline | Stronger within-industry reversal | Hameed-Mian 2015 | Yes (SPY) |
| A stock's own fall over the past quarter | Stronger reversal over the next 2 months | Cheng et al. 2017 | Yes |
| Stock volatility | Faster, initially stronger, shorter-lived reversal | Dai et al. 2024 | Yes |
| Turnover | Low: more persistent reversal. High: one-month momentum | Dai et al.; Medhat-Schmeling | No (no shares outstanding); volume relative to its own past is a stand-in |
| Earnings and news | Weaker reversal after announcements; news moves continue | Jegadeesh et al. 2025; Dai et al.; Da et al. | No (EDGAR would be a new source) |
| The sector's own move | The across-industry part continues | Da et al.; Hameed-Mian; Chen et al. 2019; Robeco 2023 | Yes (nine SPDRs) |
| Sign of the residual shock | Falls unwind faster than rises | Baldi-Lanfranchi et al. 2026 | Yes |
| Institutional activity | Fewer active institutions in losers: stronger reversal | Cheng et al. 2017 | No |
| ETF activity and ownership | Systematic news reaches stocks faster | Glosten et al. 2021; Kang 2023 (11-28 note) | No (no holdings) |
| Crowding in stat-arb funds | Lower profits | Khandani-Lo | No |
| Volume, as "trading time" | Improves sector-ETF residual strategies | Avellaneda-Lee; Sun 2025 (China) | Yes |
| Size | Mixed: present in large caps (Blitz; de Groot; Hameed-Mian) against stronger in small caps (CXO reading; Dai et al.) | Topic 1 | Partly (dollar-volume rank; no market value) |

## Conflicting findings

- **Residual reversal after 2002.** Alive and reliable (Huij-Lansdorp to 2015; Dai et al.; Blitz et al. to 2021) against "largely unprofitable since 2002" after institutional costs (Do and Faff 2012).
- **Size.** Present or even stronger in the largest stocks (Blitz 2013; de Groot; Hameed-Mian abstract; Vo-Liu's first half) against stronger in small, illiquid stocks (CXO's reading of the Hameed-Mian draft; Dai et al.'s framework).
- **High-turnover stocks.** Momentum at one month (Medhat-Schmeling) against fast reversal within weeks (Dai et al.).
- **Machine-learned rankings.** Decay to zero or below (Fischer-Krauss; Huck; Döbelt) against net Sharpe about 1 to 2016 (Guijarro-Ordonez) and a surviving long side (Avramov et al.). The implied gross edge in 2010-2015 differs between Fischer-Krauss and Döbelt.
- **Plain weekly reversal in large stocks.** Net positive in 1990-2009 (de Groot) against weak or negative in two practitioner tests since 2016, and the closure of UTRN.
- **Lead-lag.** A statistically significant daily signal among large stocks (Bennett, Sharpe 0.62 gross) against shrinking intraday links (Curme) and no lead from ETF to stock (Box).
- **Long leg against short leg in ML rankings.** Mostly long (Ghosh, before costs, raw) against mostly short (Döbelt, after costs).

## Could not verify (open these before relying on them)

- Blitz, van der Grient, Honarvar (SSRN 4575689): sample, universe, numbers and when the plain effect weakened.
- de Groot et al.: the cost model, separate long and short legs, and the −7 bp a week variant (EFMA PDF saved unrendered at `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/webfetch-1795995235566-j1legx.pdf`).
- Medhat-Schmeling magnitudes, sample dates and long-leg results; any US replication after 2022.
- Jiang-Kelly-Xiu: the abstract on a primary page, the 500-largest result (BSIC only), and costs.
- Krauss et al.: the after-cost 0.25% a day.
- Döbelt: whether "below 0.1% a day after 2008" is before or after costs; the year-by-year figure (Figure 9 only).
- Nagel: the sample dates; the large-stock VIX coefficient (source unclear).
- Vo-Liu (2025): the second half of the abstract.
- Cartea-Cucuringu-Shi (SSRN 6811380).
- Khandani-Lo 2011: the intraday horizons and magnitudes.
- UTRN: the selection rule (search summary only) and its return record.
- Chen et al. (2019): sample and magnitudes. Hameed-Mian: the published magnitudes (only the 2010 draft's are here).
- Drechsler et al.: published version.
- **Not searched, because the shared search budget ran out:** pairs trading tests after 2016; independent tests of short-term momentum; further 2018-2026 tests of residual reversal on S&P 500 stocks at daily to weekly horizons. Absence of these from this file is not evidence that they do not exist.
