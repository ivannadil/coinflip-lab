# Literature map: intraday effects, liquidity provision, trend and small-size niches

_Compiled 2026-11-21 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; several numbers come from abstracts or index pages rather than full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

I ranked five candidates below and wrote a compact entry for each of the ten topics. Most effects are weaker since publication, and the strongest recent result is a single-stock end-of-day reversal. "Opened" means I read the paper's abstract page, its PDF, or an index record such as EconPapers, IDEAS or SSRN that gives authors, year and title. Most of those were index records or abstracts, not full texts; I read full text for only a few. Any number I couldn't confirm on a page is marked UNVERIFIED. Several of the newest items are 2026 working papers that have not been peer-reviewed.

## Top 5 for a tiny account (most likely real and tradable)

1. **Single-stock end-of-day reversal, long leg only.** Stocks that fell earlier in the day get bought back in the last 30 minutes. The sample runs to 2024 and the effect shows up in almost every 5-year window. Most of it comes from price pressure on losers, so you can trade it without shorting.
2. **Slow trend following on a basket of liquid ETFs.** It still works, but it is weaker and the statistics are disputed. It needs only daily bars and has no pattern-day-trader or shorting problem.
3. **Buying after big drops when VIX is high (short-term reversal as pay for liquidity).** The plain version has faded. The version adjusted for industry and residual returns came back (2023), and the effect is concentrated in stress periods.
4. **Fading pension and fund rebalancing flows at ETF level** (Harvey et al. 2025). The flows are predictable and the pressure reverses within about two weeks. Daily bars are enough. There is no independent out-of-sample test yet.
5. **SPY intraday momentum, conditioned on dealer gamma.** The backtest is strong through April 2024. But a 2026 paper finds expiring 0DTE options dampen intraday momentum, and SPX options now expire every weekday. Treat this one as contested.

## Per-topic entries

**1. Market intraday momentum**
- **Canonical papers:**
  - Gao, Han, Li, Zhou (2018), JFE 129(2):394–414, [doi 10.1016/j.jfineco.2018.05.009](https://ideas.repec.org/a/eee/jfinec/v129y2018i2p394-414.html).
  - Zarattini, Aziz, Barbon (2024), "Beat the Market", working paper, [SSRN 4824172 / SFI 24-97](https://ideas.repec.org/p/chf/rpseri/rp2497.html).
- **Mechanism:** Some investors rebalance late in the day (Bogousslavsky model) and some traders get informed late, so they trade near the close in the direction of the day's move.
- **Original sample and magnitude:** SPY 1993–2013, where the first half-hour return predicts the last half-hour. The size of that predictability (R²) is UNVERIFIED. Zarattini et al. use SPY 1-minute data from May 2007 to April 2024 and report 19.6% a year and Sharpe 1.33 net of costs (their own backtest).
- **Post-publication evidence:**
  - [Rosa (2022), J. Futures Markets 42(12)](https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html): the version where the overnight return predicts the last half-hour vanishes out of sample.
  - The only independent check of Zarattini I found was a weak TradingView script, which reported much lower results.
  - **Newest:** Adams, Dim, Eraker, Fontaine, Ornthanalai, Vilkov (July 2026 draft), [PDF](https://www.jean-sebastienfontaine.com/papers/0dte-options-volatility.pdf). Dealers' hedging needs predict *lower* intraday momentum returns, and expiring 0DTE options cut 10-minute realized volatility by about 7%.
- **Verdict: CONTESTED.** The headline numbers are the authors' own in-sample backtests, and the newest structural evidence points to weaker momentum.
- **State variables:** Momentum is stronger when dealer gamma is negative, volatility is high or the morning move is large. It is weaker when dealer gamma is positive.
- **Data and frictions:** 1-minute bars, plus SPX options open interest if you want gamma. In a cash account under $25k the pattern-day-trader rule limits you to about 3 day trades per 5 days. Signals are near-daily, so position size and the commission per trade matter.

**2. Hedging demand / dealer gamma / leveraged ETFs**
- **Canonical papers:**
  - Baltussen, Da, Lammers, Martens (2021), JFE 142(1):377–403, [repub.eur.nl](https://repub.eur.nl/pub/131621).
  - Barbon, Beckmeyer, Buraschi, Moerke (2022), working paper, [SSRN 3925725](https://papers.ssrn.com/abstract=3925725).
- **Mechanism:** Options market makers who are short gamma, and leveraged ETFs, must buy into rallies and sell into declines near the close.
- **Original sample and magnitude:** 60+ futures, 1974–2020. Momentum appears in every asset class and partly reverses over the next days.
- **Post-publication evidence:**
  - Barbon et al.: the gamma effect persists, but the leveraged-ETF effect has declined significantly over time.
  - [Lenkey (2024 survey)](https://www.aimspress.com/article/id/676a38d5ba35de0ad141c3c3): the link is statistically significant but economically modest.
  - **Newest:** Adams et al. 2026, the same paper as in topic 1. Since 0DTE options, positioning built earlier in longer-dated options *dampens* volatility on expiry days.
- **Verdict: WEAKENED.** The leveraged-ETF channel is fading and the 0DTE era points toward reversal more than momentum.
- **State variables:** Sign of net dealer gamma, leveraged-ETF assets times the day's return, and whether it is an expiry day.
- **Data and frictions:** 1-minute bars plus options open interest. Gamma estimates are model-dependent, and good data costs money.

**3. Opening-range breakout on "stocks in play"**
- **Canonical papers:**
  - Zarattini & Aziz (2023), "Can Day Trading Really Be Profitable?", [SSRN 4416622](https://papers.ssrn.com/abstract=4416622). This version uses QQQ.
  - Zarattini, Barbon, Aziz (2024), "A Profitable Day Trading Strategy for the U.S. Equity Market", [SSRN 4729284 / SFI 24-98](https://ideas.repec.org/p/chf/rpseri/rp2498.html).
- **Mechanism:** When a stock has news and unusually high volume, the direction of the first 5 minutes signals an order-flow imbalance that keeps going.
- **Method:** Pick the top 20 stocks by relative volume. Enter in the direction of the first 5-minute bar, stop at the other side of that bar, exit at the close.
- **Original sample and magnitude:** 2016–2023. Sharpe 2.81 and about 36% alpha a year, per secondary summaries (UNVERIFIED on the PDF). The QQQ version shows 33% CAGR but assumes zero slippage.
- **Post-publication evidence:**
  - A [QuantConnect replication](https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/) reports Sharpe of about 2.4.
  - **Newest:** an [MQL5 blog, Sept 2026](https://www.mql5.com/en/blogs/post/776235) tested the QQQ-style rule on five index CFDs. The gross edge reproduced, but net of costs it was about zero. This is a non-academic test on index CFDs, not single stocks.
- **Verdict: CONTESTED.** There are no peer-reviewed or out-of-sample tests, and the edge is sensitive to costs.
- **State variables:** Relative volume, news catalyst, volatility at the open.
- **Data and frictions:** 1-minute bars for the whole universe plus a daily relative-volume screen. Slippage at the open is the main risk, shorting halted or hard-to-borrow names is hard, and the pattern-day-trader rule limits trades. Capacity is limited in small names.

**4. Intraday periodicity and overnight/intraday reversal**
- **Canonical papers:**
  - Heston, Korajczyk, Sadka (2010), JF 65(4):1369–1407, [arXiv 1005.3535](https://arxiv.org/abs/1005.3535).
  - Lou, Polk, Skouras (2019), JFE 134, [LSE PDF](https://personal.lse.ac.uk/polk/research/TugOfWar.pdf).
  - Akbas, Boehmer, Jiang, Koch (2022), JFE 145(3):850–875, [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:145:y:2022:i:3:p:850-875).
- **Mechanism:** Institutions trade on a fixed schedule (VWAP orders, market-on-close orders), so the same half-hour repeats. Overnight noise traders push prices and daytime arbitrageurs push back too far.
- **Original sample and magnitude:** Returns continue at the same half-hour on later days for about 40 days. Akbas et al.: stocks with frequent "up overnight, down by day" patterns earn higher future returns.
- **Post-publication evidence:** **Newest:** Haendler, Heston, Korajczyk, Sadka (Nov 2025), "The Intra-Day Stock Return Periodicity Puzzle", [Kellogg page](https://www.kellogg.northwestern.edu/academics-research/research/detail/2025/the-intra-day-stock-return-periodicity-puzzle/). The periodicity persists out of sample; VWAP trading drives it at the open and market-on-close trading at the close. Replications of Akbas et al. in China and Thailand failed.
- **Verdict:** Periodicity is ALIVE. The overnight/intraday reversal in single stocks is CONTESTED.
- **State variables:** Institutional ownership, index membership, changes in lendable shares.
- **Data and frictions:** 30-minute or 1-minute bars across many stocks. The per-period edge is small relative to the bid-ask spread, so it mostly helps with execution timing.

**5. Short-term reversal as pay for providing liquidity**
- **Canonical paper:** Nagel (2012), RFS 25(7):2005–2039, [NBER w17653](https://www.nber.org/papers/w17653).
- **Mechanism:** Buying losers and selling winners supplies liquidity, and the expected return rises when intermediaries are capital-constrained, which shows up as high VIX.
- **Original sample and magnitude:** Through about 2010 (exact period UNVERIFIED). VIX predicts the strategy's returns; it earned under 0.2% a day by 2007, then spiked in the crisis. Even industry-level reversal pays when VIX is high.
- **Post-publication evidence:**
  - [Dai, Medhat, Novy-Marx, Rizova (2023)](https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf): stripping earnings-news effects out of past returns strengthens the reversal.
  - [Blitz et al., Robeco (Oct 2023)](https://www.robeco.com/en-int/insights/2023/10/reversing-the-trend-of-short-term-reversal): the plain version faded but can be revived by hedging out industry and factor momentum.
  - **Newest:** Baldi-Lanfranchi, Collin-Dufresne, Daniel, "Asymmetric Reversals", [NBER w35840](https://www.nber.org/papers/w35840). Only the residual part of returns reverses, and positive shocks reverse more slowly than negative ones.
- **Verdict: WEAKENED** as a plain strategy, **ALIVE** in the conditional (high-VIX) and residual forms.
- **State variables:** VIX level, dealer capital, whether the move came with news.
- **Data and frictions:** Daily bars. A weekly long-short version needs shorting, but the long-loser leg works long-only. I found no clean recent paper on index- or ETF-level reversal (UNVERIFIED).

**6. Time-series momentum / trend following**
- **Canonical papers:**
  - Moskowitz, Ooi, Pedersen (2012), JFE 104(2):228–250, [SSRN 2089463](https://papers.ssrn.com/abstract=2089463).
  - Hurst, Ooi, Pedersen (2017), JPM, [AQR](https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing).
  - Huang, Li, Wang, Zhou (2020), JFE 135(3):774–794, [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794).
- **Mechanism:** Investors underreact and then overreact, and hedgers pay speculators to take the other side.
- **Original sample and magnitude:** 58 futures, 1985–2009, where the past 12 months predict the next month. Hurst et al. find profits from 1880 onward. Huang et al. find little evidence asset by asset; the strategy roughly matches one that just uses each asset's historical average return.
- **Post-publication evidence:** **Newest:** Kurth, Eisler, Rej, Bouchaud (July 2026), [arXiv 2607.01550](https://arxiv.org/abs/2607.01550). Short-term trend broke abruptly around 2009 in small-tick contracts, because high-frequency market makers pull liquidity ahead of predictable flow. Large-tick contracts were intact. Slow trend is broadly comparable to before 2008, per a [2025 CTA-replication paper](https://arxiv.org/html/2507.15876v1).
- **Verdict:** Slow trend is **ALIVE but WEAKENED**. Fast trend is **DEAD** in small-tick markets.
- **State variables:** Big moves in either direction help (the "smile"). Frequent trend breaks hurt.
- **Data and frictions:** Daily or monthly bars on liquid ETFs. Easy at small size.

**7. Volatility-managed portfolios and variance-risk-premium timing**
- **Canonical papers:**
  - Moreira & Muir (2017), JF 72(4):1611–1644, [NBER w22208](https://www.nber.org/papers/w22208).
  - Cederburg, O'Doherty, Wang, Yan (2020), JFE 138(1):95–117, [PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf).
  - Bollerslev, Tauchen, Zhou (2009), RFS 22(11), [SSRN 948309](https://papers.ssrn.com/abstract=948309).
- **Mechanism:** Expected returns don't rise as fast as variance does, so cutting exposure after volatile months raises the Sharpe ratio. Investors pay sellers of variance a premium.
- **Original sample and magnitude:** Large alphas on market, value and momentum factors. VRP predicts quarterly returns over 1990–2007.
- **Post-publication evidence:**
  - Cederburg et al.: across 103 strategies the managed version wins only 53 to 50 and is unimplementable in real time, because the weights depend on in-sample estimates.
  - **Newest:** DeMiguel, Martín-Utrera, Uppal (2024), JF 79(6), [LBS](https://lbsresearch.london.edu/id/eprint/3716). A multifactor version timed by volatility beats the static one out of sample and net of costs.
  - For the VIX term structure, Johnson's working paper (sample period UNVERIFIED) finds it predicts S&P returns while VIX alone does not. Pyun (2016, cited by others) finds weak out-of-sample VRP performance.
- **Verdict:** For the market alone, **WEAKENED**: it reduces drawdowns but the alpha is contested. VIX term-structure timing is **CONTESTED**.
- **State variables:** Realized volatility, VIX minus realized volatility.
- **Data and frictions:** Daily bars plus VIX. Cheap to trade.

**8. Post-earnings-announcement drift and the earnings premium**
- **Canonical paper:** Martineau (2022), CFR 11(3–4):613–646, [doi 10.1561/104.00000122](https://ideas.repec.org/a/now/jnlcfr/104.00000122.html).
- **Mechanism:** Investors underreact to earnings surprises because of limited attention.
- **Original magnitude:** In non-microcaps, PEAD began fading in 2001 and was gone by 2006. It disappeared only recently in microcaps.
- **Post-publication evidence:**
  - Subrahmanyam (2025), per [UCLA Anderson Review](https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again), uses 2001–2024. The t-statistic is 2.18 for all stocks and 1.43 excluding microcaps.
  - [Christensen, Timmermann, Veliyev (2025), JFE 167](https://ideas.repec.org/a/eee/jfinec/v167y2025ics0304405x25000182.html): post-announcement returns are consistent with efficient pricing after 2016.
  - **Newest:** Da, Wang, Zeng (Mar 2026), [Wharton PDF](https://accounting.wharton.upenn.edu/wp-content/uploads/2026/04/Presidential_PEAD-Mar-2026.pdf), find drift varies with the presidential regime (I only saw the abstract).
  - Earnings-announcement premium: Heitz, Narayanamoorthy, Zekhnini (2020 working paper), ["The Disappearing EAP"](https://www.iimb.ac.in/ARC2020/Papers/The_Disappearing_Earnings_Announcement_Premium.pdf), find it has disappeared in the US.
- **Verdict:** **DEAD** in large caps. Survives only in microcaps (**CONTESTED**). The announcement premium is **WEAKENED**.
- **Data and frictions:** Daily bars plus earnings estimates. Microcap spreads eat most of what's left.

**9. Niches where being tiny helps**
- [Chen & Velikov (2023), JFQA 58(3)](https://ideas.repec.org/a/cup/jfinqa/v58y2023i3p968-1004_2.html): after costs and post-publication decay, the average anomaly earns about 4–8 bps a month. That is the institutional baseline.
- [Novy-Marx & Velikov (2016), RFS 29(1)](https://www.nber.org/papers/w20721): capacity falls with turnover. The implication (my inference) is that high-turnover, price-impact-bound strategies are where small size is an edge.
- [Petajisto (2017), FAJ 73(1)](https://ideas.repec.org/a/taf/ufajxx/v73y2017i1p24-54.html): ETF prices deviate up to about 100–200 bps from value in funds holding illiquid or international assets. Peer-relative trading earns about 7% a year before costs. This is the most concrete small-size evidence, but costs are not netted.
- Closed-end fund discount reversion: there is older evidence with a half-life of about 7.7 months, and arbitrage capital stays limited (Flynn 2005). I found no paper from 2021–2024 (UNVERIFIED).
- Odd-lot tender offers: the [SEC Rule 13e-4 exemption](https://www.sec.gov/rules/1996/12/odd-lot-tender-offers-issuers) lets holders of 99 shares or fewer skip proration. I found no academic return study, only practitioner write-ups, so the return evidence is UNVERIFIED.
- [Greenwood & Sammon (2025), JF 80(2)](https://ideas.repec.org/a/bla/jfinan/v80y2025i2p657-698.html): the S&P 500 addition effect fell from 7.4% in the 1990s to under 1%. That one is **DEAD**.

**10. Other mechanism-backed effects (2022–2026)**
- **(a) End-of-day reversal.** Baltussen, Da, Soebhag, Sept 2026 draft, [PDF](https://academicweb.nd.edu/~zda/EOD.pdf).
  - Mechanism: retail investors buy the dip near the close, and short sellers manage risk into the close.
  - Magnitude: 1993–2024, 3.55–6.15 bps a day (8.9–15.4% a year), t > 10. Gamma and liquidity don't explain it.
  - Verdict: **ALIVE**, present in almost every 5-year window.
  - Data and frictions: 1-minute bars, entry at 15:30 and exit at the close. A same-day round trip counts against the pattern-day-trader rule.
- **(b) Pension and fund rebalancing flows.** Harvey, Mazzoleni, Melone (2025), [NBER w33554](https://www.nber.org/papers/w33554).
  - Mechanism: rebalancing at fixed thresholds or dates is predictable, so it moves prices.
  - Magnitude: it costs funds about 8 bps a year, and the pressure reverses within two weeks.
  - Verdict: **ALIVE**, but new and untested out of sample.
  - Data: daily bars on stock and bond ETFs.
- **(c) Overnight drift at the European open.** Boyarchenko, Larsen, Whelan (2023), RFS 36(9):3502–3547, [NY Fed SR917](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf).
  - Mechanism: dealer inventory left over from end-of-day order imbalances is worked off overnight.
  - Magnitude: the 2–3 a.m. ET window earned about 3.7% a year.
  - Newest: [Liberty Street, July 2026](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/) finds it about zero for 2021–25, as closing imbalances shrank. The ETF launched to capture it closed.
  - Verdict: **DEAD**.
- **(d) Factor-zoo intraday predictability.** Aleti, Bollerslev, Siggaard (2025), Mgmt Sci 71(9):7731–7751, [doi 10.1287/mnsc.2023.01657](https://ideas.repec.org/a/inm/ormnsc/v71y2025i9p7731-7751.html).
  - Finding: lagged high-frequency factor returns forecast intraday market returns. ETF strategies earn out-of-sample Sharpe and alpha after costs, mostly in high-uncertainty periods.
  - Verdict: **ALIVE** per the paper.
  - Data and frictions: needs high-frequency cross-sectional factor returns, so it's hard to build.
- **(e) Pre-FOMC drift.** [Kurov, Wolfe, Gilbert (2021), FRL 40](https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html) find it disappeared after 2015. [Ignatieva & Ohashi (2025)](https://ideas.repec.org/a/taf/applec/v57y2025i17p2021-2037.html) find it short-lived. Verdict: **WEAKENED/CONTESTED**.

Caveats: the FINRA pattern-day-trader rule ($25k minimum) may have changed recently, so check its current status (UNVERIFIED). Two PDFs I extracted are saved under `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/`: the 0DTE paper is `webfetch-1795308583313-9pg5vj.pdf` and the end-of-day reversal paper is `webfetch-1795308662009-gkj9af.pdf`.
