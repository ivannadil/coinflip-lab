# Literature map: what "stock experts" teach for single stocks at short horizons, and who else has tested it

_Compiled 2026-11-29 by the literature scout for league 4, question D. It builds on `2026-11-28-index-reversal-and-price-bands.md` (topic 3: RSI(2) and IBS on index funds), `2026-11-28-scanning-many-stocks-intraday.md` (stocks-in-play breakouts, single-stock gaps, large intraday moves), `2026-11-29-52-week-and-all-time-high-anchors.md` and `2026-11-29-support-resistance-and-round-numbers.md`, and does not repeat them. Where a practitioner rule here shares its mechanism with an academic effect in those notes, I point to the note instead of re-citing it. I did not open anything in `research/reports/` or `research/audits/`, did not read any price file, and did not look at any lab backtest result._

**Scope.** The owner asked for "lots of research into what these stock experts are saying". This note takes the rules that well-known trading authors teach for individual stocks over 30 minutes to about ten sessions, and asks one question of each: has anyone other than the seller tested it on large US stocks, after costs, with delisted stocks in the data, and how has it done since 2016? It covers eight rule families: buying short pullbacks in an uptrend (Connors and Alvarez), multi-day pullbacks, where the close sits in the day's range (internal bar strength), buying gaps down (Ernest Chan), narrow-range and inside days (Toby Crabel), new highs and trend templates (William O'Neil, Mark Minervini), "episodic pivots" (Kristjan Kullamägi), and the *Street Smarts* patterns (Linda Raschke and Larry Connors). For each it gives the rule as published, the teacher's claim, the tests I opened, the record since 2016, the mechanism, a verdict, the number of trades across about 200 large stocks, what the lab's data can measure, and the gross edge per trade against a cost of about 1 basis point a side.

**How to read this file.**
- "Opened" means I loaded a page that confirms the authors, year and title: a journal record (IDEAS, EconPapers), an arXiv page, an SEC filing, or the author's or firm's own page. **No PDF rendered in this run**, so peer-reviewed papers are read at **abstract level only**. Blog posts and firm pages were read in full unless I say "preview".
- "(snippet)" means a number came from a search-engine excerpt of a page I could not open. Treat it as UNVERIFIED.
- **PRACTITIONER** means not peer-reviewed: a blog, a vendor page, a forum or a firm's own backtest. "Seller's own" means the person reporting the result sells the rule, a course or a book about it.
- **Co-author test** means a test by Cesar Alvarez, who co-wrote the Connors book. His later tests are not independent of the rule, but most use point-in-time data with delisted stocks.
- "(my arithmetic)" marks numbers I computed from sourced inputs. "(rough estimate, UNVERIFIED)" marks counts I could not source.
- **Evidence tier:** everything here is T1 (published evidence). Most of it is the weakest kind of T1: a practitioner's own backtest, usually before costs.
- **Costs:** "1 bp a side" is the brief's figure, so a round trip costs 2 bp. The lab's fund convention is 1.5 bp a side (`research/CONVENTIONS.md`), which would make it 3 bp.
- **The shared web-search budget ran out part-way through this run.** After that I only opened pages whose addresses I already had. The gaps this leaves are listed at the end.

**Words used.**
- A **basis point (bp)** is 0.01%.
- **RSI(2)** is Wilder's relative strength index computed over two days. It runs from 0 to 100. A reading below 5 or 10 means the last two days were sharp falls. (Standard definition, not from an opened source.)
- A **200-day SMA** is the simple average of the last 200 daily closes. A stock above it is said to be "in an uptrend".
- **Internal bar strength (IBS)** is (close − low) / (high − low) for one day. Near 0 means the stock closed at the day's low.
- A **gap** is a difference between today's open and yesterday's close, or (where a rule says so) yesterday's low or high.
- **NR7 / NR4**: today's high-to-low range is the narrowest of the last 7 / 4 days. An **inside day**: today's high is below yesterday's high and today's low is above yesterday's low. (Standard definitions; Crabel's book was not opened.)
- A **point-in-time universe** uses the index members as they were on each past date. Using today's members instead adds **survivorship bias**: the stocks that later failed or were dropped are missing.
- **Win rate** is the share of trades that make money. **Average win / average loss** are the mean gain of winners and mean loss of losers. The **payoff ratio** is average win ÷ average loss. The **profit factor** is total gains ÷ total losses.
- A **limit order** buys only at a set price or better. A "**touch fill**" backtest assumes the order filled whenever the day's price reached the limit.
- The **twin** (from the brief) buys random stocks from the same day's top 200 at the same moments and holds them for the same time.

---

## What this means for league 4

These are facts about evidence, ranked by how much evidence says the effect still exists in large stocks after costs and since 2016. They are not recommendations.

1. **Buying a two-to-five-day pullback in a stock that is above its 200-day average, held about 2 to 10 sessions (Connors' RSI(2) family). Verdict: WEAKENED.**
   - The best evidence of any practitioner family. Every point-in-time test on large stocks that I opened is positive per trade before costs, including after 2016:
     - S&P 500 members since 2004: +0.36% a trade, 64.8% winners (Quantitativo 2024, using a close cousin of RSI(2); its RSI(2) version is "pretty similar").
     - Nasdaq-100 members, November 2016 to August 2026: about +0.9% a trade with limit orders (Trading Time Machine 2026).
   - Against that, the co-author's own count halved, and nothing is peer-reviewed. His average trade was 0.89% in 2003–07, 0.52% in 2010–18 and 0.33% in 2017–18 (Russell 3000, before costs). His simpler live version lost money in 2017 and 2018.
   - No test compares with random stocks held over the same days.
   - Size: about 30 to 90 bp gross a trade, against a 2 bp round trip. About 300 to 1,700 trades a year across 200 stocks (my arithmetic).
2. **The same pullback, graded or triggered by a close near the day's low (IBS). Verdict: CONTESTED.**
   - One co-author test on S&P 500 members (2022): the share of winners fell from about 71% at IBS near 0 to about 57% near 100. Keeping only IBS below 25 kept 63% of the trades and raised the average trade by 21%.
   - IBS alone "did not work well" on stocks (same author).
   - On SPY its returns shrank after about 2013 (11-28 band note).
   - It shares its mechanism with the end-of-day reversal, which the lab's notes already cover.
3. **A first break to a new 52-week high, held for days. Verdict: CONTESTED.**
   - Peer-reviewed evidence: volume spikes at the crossing and returns afterwards are "reliably positive" (Huddart, Lang, Yetman 2009). The effect is stronger in small firms, and the sample is old.
   - The stock-level 52-week-high effect is WEAKENED (11-29 anchors note).
   - Minervini's trend template on point-in-time S&P 500 members (2000 to October 2026, delisted stocks included, 0.1% commission) made 7.9% a year against 8.2% for SPY.
   - The IBD 50 fund trailed the S&P 500 by about 10 points a year after its 2015 launch (snippet).
   - I found no test at 1 to 10 sessions since 2016.
4. **An open above the prior day's high, held to the close (gap continuation). Verdict: CONTESTED.**
   - Sturm (2021, *Journal of Behavioral Finance*): days that open outside the prior day's range show excess momentum, "consistent over time". The effect is smaller above the high than below the low.
   - Index gaps from 1928 to 2018 continued on the gap day and did not tend to fill (Plastun et al. 2020).
   - Its mirror image, buying gaps down (Chan), is DEAD.
   - The lab's fund version (L08, buying SPY after a large up gap) failed round 2. A stock version may enter only as a single-stock effect, and I could not see Sturm's sample or universe.
5. **A very large gap on very heavy early volume (an "episodic pivot" without its news check), held for days. Verdict: CONTESTED.**
   - Large moves that come with news drift on in peer-reviewed work on 1995–2009 data (Savor 2012).
   - Against that:
     - Post-earnings drift is dead in large caps (11-21 note, entry 8).
     - The high-volume premium is weak out of sample after 2000 (Wang, Qian, Wang 2018).
     - The one systematic test of the setup found "0 edge" until it added filters built from earnings data (Stonks Capital 2025).
   - It is rare in the 200 most traded stocks: tens of events a year (rough estimate, UNVERIFIED).
   - The lab cannot see the news that defines it.

**Not candidates on this evidence.**
- **Buying gaps down at the open (Chan's "buy on gap"): DEAD.**
  - Chan wrote in 2012 that the inefficiency had "disappeared, or at least greatly diminished, since the financial crisis".
  - In 2015 he wrote that his live results were "nowhere near" the backtest.
  - A rebuild on S&P 500 stocks for December 2020 to early 2024 lost money before costs in every variant.
- **Narrow-range and inside-day breakouts (Crabel).** No test on single stocks with costs. The one large tally (snippet) shows breakouts going up and down about equally often.
- **Trend templates and CAN SLIM as pickers of large stocks.** No edge over the index in the one point-in-time test, and the IBD 50 fund lagged.
- ***Street Smarts* patterns (Turtle Soup, Holy Grail).** No test on stocks found.

**Three facts that cut across all families.**
- **Costs do not decide these rules; the twin does.**
  - At 1 bp a side, a round trip costs 2 bp. Published gross results for family 1 are 30 to 90 bp a trade.
  - But an average large stock also rises about 15 to 25 bp over 4 to 5 sessions (my arithmetic, from 8–12% a year).
  - In 2014, the Russell 1000 RSI(2) trade averaged about 0.13%. Simply holding the index over the same 4.8 days made about 0.22% (a reader's comment on Alvarez 2015).
  - None of the tests below compares with random stocks bought the same day.
- **A high win rate comes with bigger losses than wins.**
  - Every test that reports both shows about 64–65% winners and an average loss larger than the average win.
  - Examples: Hill 2016; Quantitativo's payoff ratio of 0.69; Trading Time Machine's +2.33% / −3.02% and +3.16% / −3.25%.
- **The fill is where these rules break between backtest and live trading.**
  - A rule that needs today's close cannot buy at that same close.
  - "Limit touched = filled" is optimistic. Alvarez: "Just because the limit price gets touch or exceeded does not guarantee we will exit or fully exit in real trading."
  - The open in daily or minute bars is not the opening-auction price. Chan (2015) blamed this for his live gap results.
  - A blog commenter's Russell 1000 gap rebuild went from about 29% a year at 5 bp slippage to between −6% and +6% a year at 30–40 bp.

---

## Per-topic entries

### 1. Buying a short pullback in an uptrend: RSI(2) and its relatives

**The rule as published (PRACTITIONER, seller's own).**
- Larry Connors and Cesar Alvarez, *Short Term Trading Strategies That Work* (2008). **I did not open the book.** The rules below come from [StockCharts' ChartSchool page on RSI(2)](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2) (opened) and [CXO Advisory's review, 26 Jan 2009](https://cxoadvisory.com/technical-trading/a-few-notes-on-short-term-trading-strategies-that-work) (opened).
  - **Trend filter:** close above the 200-day SMA. Short only below it.
  - **Entry:** RSI(2) at 5 or lower. Connors tested levels from 0 to 10, and "buy below 5" did better than "below 10". He enters just before the close, or at the next open.
  - **Exit:** a close above the 5-day SMA.
  - **No stops.** His testing of "hundreds of thousands of trades" found that stops hurt for stocks and stock indices.
  - **Other rules in the book (CXO):** buy pullbacks, not breakouts; buy fear, not greed; hold overnight; the end of the month.
- **What the book's tests rest on (CXO):**
  - Mostly daily data, 1995–2007, for a large set of stocks and the S&P 500 index. Several analyses cite "8 million trades of stocks".
  - No costs, no correction for data mining, no out-of-sample test and no subperiods.
  - Few readers can replicate the stock tests.
- **Later versions from the same company (all seller's own, all without costs):**
  - **ConnorsRSI on S&P 500 stocks**, January 2001 to March 2013. "Over 80%" winners in some variants; the numbers are only in an image ([TradingMarkets, 24 May 2013](https://tradingmarkets.com/?p=1583991), opened).
  - **"First Pullback"** ([TradingMarkets, 31 May 2013](https://tradingmarkets.com/?p=1584306), opened).
    - Rule: close above the 200-, 100-, 50- and 20-day SMAs and below the 5-day SMA. Limit buy X% below the prior close. The stock must be an S&P 500 member on the setup day.
    - The top 10 variations gave 97 to 319 trades in 2001–2012, with an average gain of 3.00% to 4.16%.
    - That is about 8 to 27 trades a year across the whole index. The page lists 6 limit depths, 5 waiting periods and 3 exits, so about 90 variations, and the top 10 were picked on the same data (both my arithmetic).
  - ***The Alpha Formula*** (Connors and Cain).
    - Rule: weekly RSI(2) below 20 among the 500 most liquid S&P 500 stocks. Trade only when SPY's 126-day return is positive. Buy the 10 lowest-volatility names.
    - A QuantConnect user's rebuild ([forum, late 2024](https://www.quantconnect.com/forum/discussion/18219/quot-the-alpha-formula-quot-mean-reversion-strategy-by-cabedovestment/), opened): 1998–2024, 12.5% CAGR, 22.8% maximum drawdown, 63% winners. There is no fee model in the code.
  - **Connors' own post-publication check** ([Traders Journal, 17 Apr 2018](https://tradingmarkets.com/?p=1593757), opened) is on SPY only, not stocks.
    - An RSI(4) rule had 85 trades and 88% winners in 1993–2008.
    - It had 62 trades, 97% winners and +1.32% a trade in 2009–2017.
    - The page sells books, a course and a subscription.

**The co-author's later tests (PRACTITIONER; Alvarez Quant Trading; Norgate data, AmiBroker; none charges costs).**

| Post (all opened) | Universe; delisted stocks? | Sample | Rule | Result before costs |
|---|---|---|---|---|
| ["Is mean reversion dead?"](https://alvarezquanttrading.com/blog/is-mean-reversion-dead/), 20 Sep 2013 | Top 1,000 US stocks by dollar volume, price above $1. The author says the data are survivorship-free, with delisted stocks | 2001 to Aug 2013 | Buy at the close when RSI(2) < 5; sell at the close when RSI(2) > 70; every signal counted | Average trade 0.33% (2007), 1.58% (2008), 1.57% (2010), 0.94% (2013 to August). 5.1–8.0% of stocks hit the signal |
| ["The Health of Stock Mean Reversion"](https://alvarezquanttrading.com/blog/the-health-of-stock-mean-reversion-dead-dying-or-doing-just-fine/), 19 Aug 2015 | Russell 1000 as it stood on each date; delisted included (author's reply to a reader) | 1995 to Jun 2015 | Same as above | Average trade about 0.75%, held 4.1–5.1 days. 2014: about 0.13%, against about 0.22% for the Russell 1000 itself over 4.8 days (a reader's comment). Author's view then: "doing just fine" |
| ["How is mean reversion doing?"](https://alvarezquanttrading.com/blog/how-is-mean-reversion-doing-dead-shrinking-or-doing-just-fine/), 13 Mar 2019 | Russell 3000 (point-in-time and delisting not stated on the page) | 2001–2018 | RSI(2) crosses below 1, price above $2. Buy at the next open; sell at the next open after RSI(2) > 70 | 88,750 trades (about 5,000 a year). Average 0.52%: 0.89% in 2003–07, 0.52% in 2010–18, 0.33% in 2017–18. Winners "very consistent around 65%". A 200-day filter "does not add anything". Author's view: "slowly shrinking". His simpler live strategy worked until 2015, was stopped in 2016 and lost money in 2017 and 2018 |
| ["RSI2 Strategy: Double returns with a simple rule change"](https://alvarezquanttrading.com/blog/rsi2-strategy-double-returns-with-a-simple-rule-change/), 1 Aug 2018 | Russell 3000 | 2007 to Jun 2018 | Close above the 100-day SMA, RSI(2) < 10. Limit buy 5% below the close. Exit when RSI(2) > 50 or after 10 days | 1,947 trades; "2016 and 2017 returns were bad". Keeping only stocks that had left the index raised the compound annual return by 121% (relative), found across 142 optimisation runs. The author calls the results cherry-picked |
| ["Internal Bar Strength for Mean Reversion"](https://alvarezquanttrading.com/blog/internal-bar-strength-for-mean-reversion/), 16 Feb 2022 | S&P 500 members (point-in-time not stated) | Not stated | RSI(2) < 2.5, close above the 200-day SMA, S&P 500 126-day return above 0. Buy and sell at the next open; exit RSI(2) > 50 | See topic 3 |
| ["Mean Reversion vs Trend Following Through the Years"](https://alvarezquanttrading.com/blog/mean-reversion-vs-trend-following-through-the-years/), 24 Jan 2024 | S&P 500 index only | 1957 to Nov 2023 | 5-day returns after low RSI(2) or RSI(4) readings | "Little change from the mid-2000s". The author: "edges are harder to find and smaller". His own long and short strategies "performed well in 2023" |

**Tests by others on single large stocks (all PRACTITIONER).**

| Test (all opened) | Universe; delisted stocks? | Sample | Rule | Costs | Result | Win rate; average win / average loss |
|---|---|---|---|---|---|---|
| [Quantitativo, "A different indicator"](https://www.quantitativo.com/p/a-different-indicator), 26 Sep 2024 | S&P 500 members as of each date; Norgate, survivorship-free | 2004 to about 2024 | DV2 < 10 (a smoothed oscillator; the RSI(2) version is "pretty similar") and close above the 200-day SMA. Buy at the next open. Sell at the next open after a close above the prior day's high. 10 slots, ranked by volatility | Only in an image (not visible) | 9,844 trades (about 475 a year), +0.36% a trade, Sharpe 0.87, maximum drawdown 34%. A 6-month-return filter added after seeing the results gave 20.9% a year and Sharpe 1.01; that version's worst month was −12.7% (March 2020) and its best +36.7% (November 2020). No out-of-sample period | 64.8%. Payoff ratio 0.69, so about +2.6% / −3.8% (my arithmetic) |
| [Trading Time Machine (Johnson), "The 2-Period RSI"](https://backtest.substack.com/p/the-2-period-rsi-a-simple-system), 4 Mar 2026 | Nasdaq-100 members (point-in-time not stated) | Dec 2006–2025 | Close above the 200-day SMA, close below the 5-day SMA, RSI(2) < 10. Buy at the next open; sell at the next open after a close above the 5-day SMA. 4 slots | None mentioned | "Kept pace with the market"; maximum drawdown 29%; Sharpe 1.10. About +0.42% a trade (my arithmetic) | 64.3%; +2.33% / −3.02% |
| [Trading Time Machine (Johnson), "Buying Weakness on the Nasdaq 100"](https://backtest.substack.com/p/buying-weakness-on-the-nasdaq-100), 6 Aug 2026 | Nasdaq-100, survivorship-free, including names dropped later | Nov 2016 to Aug 2026, plus a 2007–2015 holdout "never used to build" the rules | RSI(3) < 10, top half by volatility. Limit buy 1% below that day's low, next session. Limit sell 1.75% above the prior close. No stop | No commissions. Slippage "close to nothing" because both orders are limits (touch fills on daily bars) | 1,668 trades (about 170 a year), about +0.90% a trade, held about 3 days. Lagged the index in rising years: 2019 +4.3% vs +33.9%; 2023 +5.4% vs +28.2%; 2024 +5.4% vs +26.5%. 2020: −0.3%. 2022: +53.6% vs −16.8%. The holdout's yearly return was within 0.2 points | 64.2%; +3.16% / −3.25% |
| [Arthur Hill (StockCharts)](https://articles.stockcharts.com/article/articles-arthurhill-2016-07-systemtrader---testing-a-basic-mean-reversion-system---catch-the-knife-or-wait-for-the-bounce-), Jul 2016. Run "with help from Cesar Alvarez", so not fully independent | S&P 500 "real historical constituents" | 1990 to May 2016 | 50-day SMA above 200-day SMA for both the stock and the index. Buy when RSI(5) < 30; sell when RSI(5) > 70. 20 slots | $10 a trade; no slippage | 9.5% a year, maximum drawdown 21.5%. 2015 lost about 10% | "Average gain was less than average loss in all cases"; profitable "because of the high win percentage" |
| [Concretum, "Where to Buy the (Deeper) Dip"](https://concretumgroup.com/where-to-buy-the-deeper-dip/), 2026 (preview only; the full text costs $40) | S&P 500 stocks (construction not visible) | Jan 2010 to May 2026 | One pullback signal, several entry policies | Not visible | More than 70,000 trades (about 4,300 a year across the index). From about 30 to almost 180 bp a trade, depending on the entry policy | Not visible |
| [Kinlay, "Pattern Trading"](https://jonathankinlay.com/tag/stocks), 16 Sep 2018 | A few stocks with data from the 1970s (survivorship-biased by his own note) | In sample to 2012; out of sample Jan 2013 to Jun 2014 | Buy at the close if the close is below the day's mid-range; sell at the next close | 1¢ commission + 2¢ slippage a share | MMM in sample: +165% net, profit factor 1.38. Out of sample: "positive" | 54% in sample, 55% out |

**Peer-reviewed background (abstract level, or secondary where marked).** The rule is a daily-bar form of short-term reversal.
- **de Groot, Huij, Zhou (2012)**, "Another look at trading costs and short-term reversal profits", *Journal of Banking & Finance* 36(2):371–382, [IDEAS](https://ideas.repec.org/a/eee/jbfina/v36y2012i2p371-382.html).
  - Reversal strategies earn 30–50 bp a week net of costs once the universe is limited to large caps.
  - Via [Quantpedia](https://quantpedia.com/strategies/short-term-reversal-in-stocks) (secondary): the 100 largest US stocks, long the 10 weekly losers and short the 10 winners, 1990–2009. Net of Nomura cost estimates, 29.0 bp a week (Sharpe 1.09). With 500 stocks, 10.6 bp; with 1,500 stocks, −31.4 bp.
  - Long-short and weekly. The Quantpedia page also links Blitz et al., who say the classic effect "has steadily weakened over time" (see the 11-21 note, entry 5).
- **Cheng, Hameed, Subrahmanyam, Titman (2017)**, "Short-Term Reversals: The Effects of Past Returns and Institutional Exits", *JFQA* 52(1):143–173, [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i01p143-173_00.html).
  - Price declines over the previous quarter lead to stronger reversals over the next two months.
  - Active institutions, the de facto liquidity providers, trade less in losing stocks.
  - Monthly horizon. This points against an uptrend filter: the 200-day filter picks stocks that did *not* fall over the quarter.
- **Medhat and Schmeling (2022)**, "Short-term Momentum", *RFS* 35(3):1480–1526, [EconPapers](https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:3:p:1480-1526.).
  - Last month's return reverses in low-turnover stocks but continues in high-turnover stocks.
  - The continuation is strongest in large, liquid, heavily covered stocks, and it survives costs.
  - Monthly horizon. The lab's top 200 by dollar volume are high-turnover names: the group where this paper finds continuation, not reversal.
- **Moon, Kim, Moon (2019)**, [arXiv 1909.04327](https://arxiv.org/abs/1909.04327), preprint. Online-portfolio mean-reversion rules on S&P 500 stocks, 2000–2017, "may fail" with explicit or implicit costs. It is a different rule design (daily rebalanced portfolios), so it is background only.

**Mechanism.**
- A seller who must trade now pushes a stock down for a few days. Examples: a fund meeting redemptions, a risk limit, a stop order, a frightened retail holder.
- Whoever buys from that seller is paid the bounce.
- The 200-day filter is meant to skip stocks that are falling on real bad news.
- In large stocks, statistical-arbitrage desks compete for the same pay. Alvarez (2019): "As more people trade mean reversion the smaller the edge gets."

**Own sample vs after vs after publication.**
- **Book sample, 1995–2007:** gross results only, no subperiods.
- **After the book:** 2008 and 2010 were strong (Alvarez 2013). 2010–18 averaged about 0.5% a trade, and 2017–18 about 0.33% (Alvarez 2019). In 2014 the average trade was below the index's own return over the same days.
- **Since 2016:** positive before costs in the Nasdaq-100 and S&P 500 tests above. Weak spots: Alvarez's own strategies in 2016–2018, Hill's −10% in 2015, and a flat 2020 (−0.3%) for Trading Time Machine's Nasdaq-100 rule. Strong spots: 2022 (+53.6% for that rule against −16.8% for the index) and a "performed well" 2023 (Alvarez). The rule lagged the index in strongly rising years.

**Fund launched:** none found (UNVERIFIED as a negative). Alvarez says he trades long and short mean-reversion strategies himself.

**Verdict: WEAKENED.** It is positive before costs in every point-in-time large-stock test I opened, including after 2016. But by the co-author's own count it is about half its 2003–07 size. It has never been peer-reviewed, and it has never been compared with random stocks held over the same days.

**State variables (as the sources state them).**
- **Volatility:** "Mean reversion likes volatility" (Alvarez, 2018 comment). Signals are commonest in high-volatility stocks. Most tests rank candidates high-volatility first.
- **Market trend:** a positive 126-day S&P 500 return (Alvarez 2022; *The Alpha Formula*).
- **Depth of the pullback:** stricter RSI thresholds give larger average trades and fewer trades (Connors, via StockCharts).
- **Entry method:** the average trade ranges from 30 to about 180 bp depending on entry policy (Concretum). Alvarez's surviving strategy differs from his failed one mainly by "order entry" (2019).
- **Close location:** see topic 3.
- **Recent volume:** in Alvarez's own undisclosed strategy, a higher ratio of 10-day to 63-day dollar volume gave a larger average trade, 3.03% against 1.58% ([22 Mar 2023](https://alvarezquanttrading.com/blog/volume-and-mean-reversion-part-2/)). This conflicts in direction with Medhat and Schmeling, at a different horizon.
- **Index exits:** stocks that had left the Russell 3000 bounced more (Alvarez 2018). He flags this as cherry-picked, and the stocks are mostly small.

**Count and size across about 200 large stocks.**
- **Trades a year:** about 300 at RSI(2) below 1, up to about 1,700 at RSI(2) below 5 without a trend filter (my arithmetic).
  - The low end uses Alvarez 2019: about 1.6 trades per stock per year.
  - The high end uses Alvarez 2015: 6.7% of stock-days, of which I assume about half are new entries.
  - Concretum's count implies about 1,700 a year for 200 names. Quantitativo's 10-slot portfolio took about 475 a year.
- **Gross edge per trade:** from +0.33% (Alvarez, 2017–18) to about +0.90% (the limit-order version, 2016–26), against a 2 bp round trip.
- **Against the twin:** subtracting a random stock's drift of about 0.15–0.25% over the hold (my arithmetic) leaves perhaps 0.1% to 0.65%. That range comes from tests with no costs and optimistic fills.

**What the lab's data can measure.**
- RSI, SMAs and prior highs and lows can be computed from daily bars with split- and dividend-adjusted closes.
  - Adjusted prices are needed, or an ex-dividend drop will look like a pullback.
  - The 200-day SMA needs 200 sessions. With daily bars from January 2016, it exists only from about October 2016, while round 1 starts in April 2016. Check whether the daily download reaches further back.
- A signal that needs the day's close cannot fill at that close.
  - One choice is the next open (the first minute bar).
  - Another is to estimate the signal from a minute bar shortly before the close and fill at the last minute. The minute bars are not the closing-auction price.
- Limit-below-the-low entries can be checked on minute bars, requiring a trade through the price rather than a touch.
- Earnings and news filters cannot be built (no earnings dates).

### 2. Multi-day pullbacks: several down days in a row, or an N-day low

- **The rule (PRACTITIONER, seller's own):** Connors, *How Markets Really Work*. Its finding: "short-term weakness is followed by short-term strength", with "an edge on the long side when the market has declined multiple days in a row" ([TradingMarkets excerpt](https://tradingmarkets.com/?p=137266), opened). The page gives no numbers, universe or years. The RSI rules in topic 1 are smoothed versions of the same idea.
- **Tests on single stocks:** none found (UNVERIFIED as a negative; the search budget ran out before I could look further).
- **Index level:** [CXO Advisory, 20 Mar 2020](https://www.cxoadvisory.com/technical-trading/are-strong-or-weak-daily-closes-predictive/) (opened). On the S&P 500 index since 2000, the two lowest deciles of the average close location over the prior 5 or 10 days had relatively strong 5- and 10-day returns. This is in-sample, with many rules tried.
- **Verdict: CONTESTED** (no stock-level test found). As a neighbour of topic 1, it changes the trigger, not the mechanism.
- **Count:** depends on N. I found no count (UNVERIFIED).
- **Data:** daily closes are enough.

### 3. Where the close sits in the day's range (internal bar strength) on single stocks

- **The rule:** IBS = (close − low) / (high − low). Buy at the close when IBS < 0.2; sell at the next close (Pagonidis 2013, on ETFs; in the 11-28 band note via Kinlay).
- **Tests on stocks.**
  - [Alvarez, 16 Feb 2022](https://alvarezquanttrading.com/blog/internal-bar-strength-for-mean-reversion/) (co-author test; S&P 500 members; years and delisting not stated; no costs). He used IBS as a filter on the RSI(2) rule of topic 1:
    - The share of winners falls from about 71% at IBS near 0 to 57% near 100.
    - IBS below 10: 34% of the trades, with a "58% increase" (the metric is not clear on the page).
    - IBS below 25: keeps 63% of the trades and raises the average trade by 21%.
    - IBS alone "did not work well" as a stand-alone signal.
  - Kinlay (2018), in the topic 1 table: a close below the day's mid-range, on a few long-lived stocks.
- **Index level:**
  - CXO (2020, opened): on the S&P 500 index, 1962–2020, the correlation of the close location with the next day's return is 0.02, which is none.
  - Since 2000, weak closes were followed by relatively high returns, more so on days with a range of at least 2%.
  - Kinlay (11-28 band note): SPY IBS returns shrank after about 2013.
- **Mechanism:** a close at the day's low often marks selling pressure into the close, which partly reverses overnight or the next day. That is the end-of-day reversal mechanism (Baltussen, Da, Soebhag; Vidovich and Zerjal; both in the 11-28 scanning note). So as a stand-alone signal it overlaps a family the lab has already reviewed.
- **Verdict: CONTESTED.** It helped as a condition in one co-author test, failed alone in the same author's test, and decayed on SPY.
- **Count and size:** as a condition, it keeps about two-thirds of topic 1's trades. I found no stand-alone frequency or per-trade size for stocks.
- **Data:** daily open, high, low and close. To trade at the close, the day's high, low and close must be estimated from minute bars shortly before the close.

### 4. Buying gaps down at the open (Ernest Chan's "buy on gap")

**The rule (PRACTITIONER).**
- [Chan's blog, 20 Apr 2012](https://epchan.blogspot.com/2012/04/life-and-death-of-strategy.html) (opened):
  - Universe: S&P 500 stocks.
  - The gap is the return from the previous day's **low** to today's open.
  - Keep stocks whose gap is below minus one standard deviation of 90-day close-to-close returns.
  - Buy the 100 lowest at the open; sell at the close.
  - Long only: the short side "does not perform very well".
- The book version, *Algorithmic Trading* (2013), Example 4.1, as Chan described it in [2015](https://epchan.blogspot.com/2015/04/beware-of-low-frequency-data.html) (opened): buy the 10 S&P 500 stocks that gapped down most, short the 10 that gapped up most, and close everything at the close.
- Two re-implementers say the book adds one filter: the open must be above the 20-day average of closes (secondary). **I did not open the book, so its reported results are UNVERIFIED.**

**What the author reported (his own trading, not a sales claim).**
- **3 Jan 2007 to 29 Oct 2008:** 19% a year unlevered, Sharpe 1.4, maximum drawdown 4%. Costs: 5 bp one way for large caps.
- **Afterwards:** −6% a year. 29 October 2008 "turned out to be the high watermark".
- **His explanation:** "this inefficiency has disappeared, or at least greatly diminished, since the financial crisis". He suspects fewer retail sellers at the open and more statistical-arbitrage funds.
- **Live trading:** about two years, with "a consistently high winning ratio".
- **2015:** live results were "still mildly profitable, but nowhere near the profitability of the backtest".
  - The cause, in his words: the backtest should have used "the official/auction/primary open price".
  - Market-on-open orders must be sent before 9:28.
  - He concluded that the rule "actually requires TAQ (ticks and quotes) data to backtest properly".

**Tests by others.**

| Test (opened unless marked) | Universe; delisted stocks? | Sample | Rule | Costs | Result |
|---|---|---|---|---|---|
| [Hsu, 18 Jan 2024](https://mikelhsia.github.io/2024/01/18/2024-01-18-Revisit-Buy-On-Gao-Strategy) (QuantConnect) | SPY constituents (point-in-time not stated) | 27 Dec 2020 to about Jan 2024 | Up to 10 lowest gaps below −1 standard deviation; buy near the open, sell at the close | None | **Plain:** −83% total, 3,366 trades, 47% winners. **With the 20-day filter:** −5.4%, 604 trades, 46% winners. **Equal-weighted with the filter:** +0.5%, Sharpe −0.97. Every variant had a negative Sharpe |
| [QuantRocket (Stanley), 2 Sep 2020](https://www.quantrocket.com/blog/buy-or-sell-down-gaps/) | Top 10% of about 8,000 US common stocks by 30-day dollar volume, closing above their 20-day SMA (point-in-time not stated) | 2014–2020 for the short test | Open at least one standard deviation below the prior low; 1-minute data; buy 1 minute after the open, hold to the close | Not discussed | Buying "performed poorly". Adding an open above the 20-day SMA gave a positive equity curve (no numbers). Shorting the same gaps, a bet on continuation: Sharpe 1.30, 10% a year |
| [Pavlov (financialnoob), 27 Jul 2024](https://financialnoob.substack.com/p/buy-on-gap-strategy-and-its-performance) | Current members of a small-cap value ETF: not large caps, survivorship not handled | 2005–2021, rolling 3-year windows | The book's rules with the 20-day filter, 10 stocks | 10 bp a round trip | Sharpe 3.58 in 2005–07 (no costs); 1.57 in 2008–11 (with costs). Among windows after 2013, only 2014–17 was positive |
| A commenter on Chan's 2012 post, 2021 (a comment, secondary) | Russell 1000 | 2000–2020 | 0.8 standard deviations, top 5 | 5 bp, then 30–40 bp entry slippage | About 29% a year at 5 bp; between −6% and +6% at 30–40 bp |

**Related peer-reviewed evidence.**
- **Sturm (2021)**, "The Influence of Daily Price Extremes on Short-Term Stock Returns", *Journal of Behavioral Finance* 22(3):254–264, [IDEAS](https://ideas.repec.org/a/taf/hbhfxx/v22y2021i3p254-264.html), abstract only.
  - Days that open outside the previous day's range show excess momentum.
  - This is "robust to market direction and is consistent over time".
  - The effect for opens above the prior high is "lesser (although significant)".
  - The sample and universe are not on the page.
- **Plastun, Sibande, Gupta, Wohar (2020)**, "Price gap anomaly in the US stock market: the whole story", *North American Journal of Economics and Finance* 52:101177, [repository](https://repository.up.ac.za/handle/2263/78336), abstract.
  - Data: the DJI, S&P 500 and Nasdaq indices, 1928–2018.
  - On gap days, prices tend to move in the direction of the gap. The momentum is temporary.
  - The results contradict the belief that gaps tend to get filled.
  - These are indices, not stocks.
- Berkman et al. (2012), in the 11-28 scanning note: overnight gains in high-attention stocks reverse during the day.

**Mechanism claimed:** sellers at the open (retail investors, stop orders) push the open below value, and buyers are paid by the close. The author says competition removed the pay. The academic gap papers find the opposite drift dominates on the day.

**Fund launched:** none. Chan traded it in his own account (about $100,000 at 4x leverage, "with good success" at first, per his 2012 comments).

**Verdict: DEAD.** The author reported its decline in 2012 and a live shortfall in 2015. A rebuild on S&P 500 stocks for 2021–24 lost money before costs. Two other sources find continuation, not reversal, after gaps beyond the prior day's range.

**Count:** Hsu's counts across about 500 stocks are about 1,100 trades a year without the 20-day filter (capped at 10 a day) and about 200 with it. Scaled to 200 stocks, that is about 450 and 80 (my arithmetic).

**Size:** zero or negative before costs since 2020 in the one test that covers those years. There is nothing to set against the 2 bp round trip.

**Data:** the gap needs the official open. Minute bars give the first trades, not the auction print (Chan 2015). The exit at the close has the same problem.

### 5. Narrow-range and inside days (Toby Crabel)

- **The rule (PRACTITIONER).**
  - The common definitions are in "Words used" above; they are not from an opened source.
  - Crabel's *Day Trading with Short Term Price Patterns and Opening Range Breakout* (1990, per secondary sources; book not opened) paired these days with breakouts from the open.
  - [Oxford Capital Strategies' description of his NR-N rule](https://oxfordstrat.com/trading-strategies/narrow-range/) (opened): place a buy stop at the open plus a "stretch" and a sell stop at the open minus it. The stretch is twice the 10-day average of the smaller of the open-to-high and open-to-low distances.
- **Tests.**
  - Oxford Capital Strategies (opened): 42 futures markets, 1980 to February 2013, with $0 and $50 round-turn costs. The numbers are only in charts. The firm rates the rule "C". Futures, not stocks.
  - Bulkowski (thepatternsite.com returned 403; **snippet only, UNVERIFIED**):
    - Sample: 1,201 stocks, January 1990 to March 2013, price at least $5, one trade in 25 sampled.
    - In bull markets, upward breakouts fail 46% of the time and rise 7% on average; downward breakouts fail 47% of the time and fall 6% on average.
    - Moves are measured to the eventual high or low, which no trading rule can capture.
    - Up and down are about equally likely.
  - Opening-range breakouts: on funds they are DEAD, and on stocks in play they are net negative after fills (11-28 notes).
- **Mechanism:** volatility clusters and reverts to its average, so a narrow day tends to be followed by a wider one. The direction comes from whoever is stopped out beyond the range. In the 11-29 support-resistance note, Osler's stop-loss cascades act over hours, not days.
- **Verdict: CONTESTED.** There is no single-stock test with costs. The one large tally, seen only in a snippet, shows no directional edge.
- **Count:** if daily ranges were exchangeable, NR7 would occur on at most about one day in seven. That is up to about 7,000 stock-days a year across 200 stocks (my arithmetic). Inside days were not counted.
- **Size:** I found no directional per-trade number.
- **Data:** daily bars and minute bars are enough.

### 6. New highs, breakouts and trend templates (William O'Neil, Mark Minervini)

**The rules (PRACTITIONER).**
- **CAN SLIM, as AAII screens it** ([AAII, July 2023](https://www.aaii.com/journal/article/68036-a-tribute-to-william-o-neil-revisiting-the-can-slim-strategy), opened):
  - Quarterly earnings per share (EPS) up at least 20% on a year earlier, and accelerating.
  - Five years of EPS growth, averaging at least 25% a year.
  - Price at least 90% of the 52-week high.
  - 52-week relative strength in the top 30%.
  - A float of 20 million shares or less (original screen only).
  - At least five institutional holders.
  - O'Neil also looks for "sound base patterns", and for new highs on a big volume increase.
  - Most criteria need accounting data.
- **Minervini's trend template, as MarketInOut coded it** ([21 Oct 2026](https://www.marketinout.com/blog/minervini-trend-template-backtest-markets), opened):
  - Price above the 50-day SMA, which is above the 150-day SMA, which is above the 200-day SMA.
  - The 200-day SMA higher than 21 days earlier.
  - Price at least 25% above the 52-week low and within 25% of the 52-week high.
  - One-year relative strength of 70 or more.
  - His "volatility contraction pattern" (VCP) has no systematic test that I found.

**Funds launched.**
- **Innovator IBD 50 ETF (FFTY)**, launched in April 2015 (snippet).
  - Since inception to 31 Dec 2025: about 3.7% a year at net asset value, against 13.7% for the S&P 500 (the issuer's factsheet, **snippet only**; the issuer's pages now return "not found").
  - Reorganised into the Capital-FORCE ETF Trust on 27 April 2026 ([SEC form N-CSRS](https://www.sec.gov/Archives/edgar/data/0002104659/000113322826010009/cf-efp24939_ncsrs.htm), opened).
  - Net assets $87.7 million on 30 April 2026. +53.6% in the fiscal year to 31 Oct 2025; −4.9% in the six months to 30 Apr 2026.
- **IBD Breakout Opportunities ETF (BOUT)**, same filing:
  - Net assets $15.9 million.
  - +3.9% in the fiscal year to October 2025; +20.7% in the six months to April 2026.
  - Launch date not verified.

**Tests.**

| Test (opened unless marked) | Type | Universe; delisted stocks? | Sample | Costs | Result |
|---|---|---|---|---|---|
| [MarketInOut, "Minervini trend template backtest"](https://www.marketinout.com/blog/minervini-trend-template-backtest-markets), 21 Oct 2026 | PRACTITIONER (promotes its own screener) | Index members as of each date, delisted included. 20 slots; buy the highest relative strength first; sell on a close below the 200-day SMA | From 2000 (S&P 500, Nasdaq-100) or 2012 (Russell 1000) to Oct 2026 | 0.1% commission plus a small spread | **S&P 500 members:** 7.9% a year vs 8.2% for SPY (maximum drawdown 48% vs 54%). **Nasdaq-100:** 12.3% vs 8.4%, but 15.0% vs 15.9% from 2003; the edge came from 2000–02. **Russell 1000:** 14.3% vs 14.3%. **Russell 2000:** 3.8% vs 8.2%. **All liquid US stocks:** 0.0% vs 8.2%. No split after 2016 |
| Zarattini, Pagani, Wilcox, "Does Trend-Following Still Work on Stocks?" (SSRN 5084316, Jan 2025), via the [Concretum page](https://concretumgroup.com/does-trend-following-still-work-on-stocks/) and [CXO, 7 Feb 2025](https://cxoadvisory.com/momentum-investing/all-time-high-trend-following) | PRACTITIONER | All liquid US stocks, survivorship-free; Russell 3000 from 1991; price above $10; dollar volume above $1 million | 1950 to Nov 2024; out of sample 2005–2024 | Commissions, slippage and financing included; "hard to implement" below $1 million | Buy at the next open after a close at an all-time high. Trailing stop based on the 42-day average true range. 30% volatility target. **Gross:** 15.0% a year vs 11.2% for the market, 1991 to Oct 2024 (CXO), or 15.19% with 6.18% alpha (Concretum page). More than 66,000 trades; fewer than 7% of trades make most of the profit. Holds last months |
| Lutey and Rayome (2022), *Journal of Accounting and Finance* 22(2), doi [10.33423/jaf.v22i2.5134](https://articlegateway.com/index.php/JAF/article/view/5134) | Journal (peer review not stated on the page) | 5 stocks at a time, live paper trading | Jul 2014 to Feb 2017 | Not mentioned | Beat the S&P 500 by 20%, the Nasdaq by 9% and the Dow by 17% over the period. No t-statistics |
| Lutey, Hassan, Rayome (2018), *Asian Journal of Economic Modelling* 6(3):274–286, [IDEAS](https://ideas.repec.org/a/asi/ajemod/v6y2018i3p274-286id320.html) | Journal | A modified, reweighted CAN SLIM against the Dow | Overlapping 5-, 10- and 16-year windows | Not stated | Beats the Dow on a risk-adjusted basis in all three windows; only weak evidence for 16 years |
| AAII CAN SLIM screen (July 2023) | Practitioner paper portfolio | Small-float stocks | 1998 to May 2023 | Not stated | 19.2% a year price gain vs 5.7% for the S&P 500. A "No Float" version: 13.4% vs 7.3% to February 2026 (snippet) |

**Peer-reviewed evidence at short horizons (abstracts only).**
- **Huddart, Lang, Yetman (2009)**, "Volume and Price Patterns Around a Stock's 52-Week Highs and Lows: Theory and Evidence", *Management Science* 55(1):16–31, [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v55y2009i1p16-31.html).
  - Volume rises sharply when the price crosses its 52-week high or low, then fades.
  - The rise is larger the longer since the last extreme, in smaller firms, with more individual-investor interest and with more ambiguity about value.
  - Returns after either crossing are "reliably positive". The sample is not on the page.
- **Driessen, Lin, Van Hemert (2013)**, *Review of Finance* 17(1):369–401, [IDEAS](https://ideas.repec.org/a/oup/revfin/v17y2013i1p369-401.html). Implied volatility and beta fall as a stock approaches its 52-week high or low. Volatility rises after a breakthrough.
- **George and Hwang (2004)** and its borderline replication: in the 11-29 anchors note (WEAKENED).
- **Kurth, Eisler, Rej, Bouchaud (July 2026)**, [arXiv 2607.01550](https://arxiv.org/abs/2607.01550), preprint, abstract.
  - Short-term trend following in about 100 futures stopped working around 2009, on contracts whose price tick is small relative to their volatility.
  - It survived on contracts with a large tick relative to volatility.
  - Futures, not stocks. It may matter as a state variable for breakouts in high-priced stocks, where one cent is a small tick.

**Mechanism.** Holders anchor on the old high and sell into it, so good news is absorbed slowly. A break brings attention and new buyers (Huddart et al.; George and Hwang).

**Verdict.**
- **DEAD** as a picker of large stocks over months. The trend template roughly matched the index in S&P 500 members since 2000 and in the Russell 1000 since 2012. The IBD 50 fund lagged the index by about 10 points a year after 2015 (snippet).
- **CONTESTED** for buying the first break of a 52-week high and holding for days. The peer-reviewed support is old and leans on small firms, and there is no test since 2016 at the lab's horizon.

**Count:** new 52-week highs are frequent in rising markets, from hundreds to thousands of stock-days a year across 200 stocks (rough estimate, UNVERIFIED). First crossings after a long gap are fewer.

**Size:** I found no per-trade figure at 1 to 10 sessions.

**Data:**
- Daily highs are enough for the 52-week rule.
- A 52-week high needs 252 sessions, so with daily bars from January 2016 it exists from about January 2017.
- All-time highs cannot be measured without older history.
- The EPS criteria cannot be built (no accounting data).

### 7. "Episodic pivots": a big gap on very heavy volume after news (Kristjan Kullamägi, Pradeep Bonde)

**The rule (PRACTITIONER, self-reported).** Kullamägi, ["3 TIMELESS setups that have made me TENS OF MILLIONS!"](https://qullamaggie.com/my-3-timeless-setups-that-have-made-me-tens-of-millions/), 8 Jan 2021, updated 28 Apr 2021 (opened):
- **The catalyst:** unexpected good news, mainly earnings and guidance. Best in a "neglected" stock that has not rallied over the past 3 to 6 months.
- **The gap:** "An EP needs to be a gap of 10%+ and big volume should be there." The best examples trade their average daily volume in the first 15 to 30 minutes.
- **Fundamentals:** strong earnings and sales growth.
- **Entry and exit:** buy the opening-range high (the first 1-, 5- or 60-minute bar). Stop at the day's low. Trail the stop with the 10- or 20-day average.
- **Claim:** "tens of millions" over a few years. No trade logs or statements.
- **Bonde** (a 2024 conference talk, [third-party summary](https://retailtradersrepository.substack.com/p/pradeep-bonde-episodic-pivots), opened): about 70% winners in good markets and 10–12 classic setups a year. These are his claims, unverified.

**Tests.**
- [Stonks Capital (Goren), 23 Feb 2025](https://stonkscapital.substack.com/p/modeling-kullamagi-part-3-episodic) (opened). Polygon prices, FMP earnings data. Universe and costs not stated. Trades since the end of 2007.
  - Buying every stock on its earnings day, with a 20-day trailing stop: about 50,000 cases and "0 edge".
  - With filters on gap size, the prior 30-day return, EPS growth and the EPS surprise, all chosen on the same data: 30% a year, maximum drawdown 29%, 1,878 trades.
  - No large-cap split.
- I found no other test.

**Peer-reviewed analogues (abstracts or digests).**
- **Savor (2012)**, "Stock returns after major price shocks: The impact of information", *JFE* 106(3):635–659, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v106y2012i3p635-659.html), and the [CFA digest](https://rpc.cfainstitute.org/research/cfa-digest/2013/02/stock-returns-after-major-price-shocks-the-impact-of-information-digest-summary).
  - Sample: 1995–2009, stocks with at least five analyst reports a year.
  - Event: a daily abnormal return beyond ±10%.
  - Shocks that come with an analyst report drift on; shocks without one reverse.
  - A strategy trading both earned 35% a year abnormal, over holds of 5 to 40 days. Costs were not modelled.
- **Gervais, Kaniel, Mingelgrin (2001)**, "The High-Volume Return Premium", *Journal of Finance* 56(3):877–919, [IDEAS](https://ideas.repec.org/a/bla/jfinan/v56y2001i3p877-919.html). Stocks with unusually high volume over a day or a week rise over the following month. The authors attribute this to visibility.
- **Wang, Qian, Wang (2018)**, "Dynamic trading volume and stock return relation: Does it hold out of sample?", *International Review of Financial Analysis* 58:195–210, [EconPapers](https://econpapers.repec.org/RePEc:eee:finana:v:58:y:2018:i:c:p:195-210). Out of sample, higher returns follow heavy trading in the US "especially in the pre-2000 period". The gain is about 0.73% a year.
- **Wang (2021)**, *JFE* 140(1):325–345, [IDEAS](https://ideas.repec.org/a/eee/jfinec/v140y2021i1p325-345.html). The volume premium predicts industrial production. Risk factors explain little of it.
- **Patel and Michayluk (2016)**, *IRFA* 45:202–214, [EconPapers](https://econpapers.repec.org/RePEc:eee:finana:v:45:y:2016:i:c:p:202-214). In Australia, large moves driven by public or private information are permanent. Moves with no information are followed by an overreaction that investors could profit from.
- **Already in the lab's notes:**
  - Post-earnings drift is DEAD in large caps (11-21 note, entry 8).
  - News moves continue for days (Jiang, Li, Wang 2021, in the 11-28 scanning note).

**Mechanism.** A real change in a company's prospects is absorbed over days, because institutions build positions slowly and a neglected stock has few people watching it.

**Fund launched:** none found (UNVERIFIED as a negative).

**Verdict: CONTESTED.** The setup itself has no independent test. Its academic analogues are strong in older samples but weak or dead in large caps since the 2000s. The news check that defines it is not in the lab's data.

**Count:** gaps of 10% or more on heavy volume are rare in the 200 most traded stocks: tens a year (rough estimate, UNVERIFIED).

**Size:** I found no per-trade figure for large caps.

**Data:**
- The gap and the early volume (the first 15 to 30 minutes against average daily volume) come from minute bars.
- "Neglect" can be measured as the return over the prior 3 to 6 months.
- The catalyst needs earnings dates or news. SEC EDGAR 8-K filings would be a free source, which needs the owner's yes.

### 8. *Street Smarts* patterns (Linda Raschke and Larry Connors) and teachings not covered

- ***Street Smarts*** is still sold by Connors' company (listed on the [TradingMarkets page](https://tradingmarkets.com/?p=1593757), opened). The year (1995) and the rules come from snippets only, UNVERIFIED:
  - **Turtle Soup** buys a new 20-day low that fails to hold.
  - **Holy Grail** buys a pullback in a strong trend measured by ADX.
- **Tests on single stocks:** none found (UNVERIFIED as a negative). Oxford Capital Strategies has Turtle Soup pages for futures, which I did not open.
- **Verdict: CONTESTED** (untested on stocks).
- **Not researched, because the search budget ran out:** Larry Williams' "Oops" (a gap below the prior low that climbs back to it), Connors' "Double 7s", Stan Weinstein's stage analysis and Darvas boxes.

---

## Verdicts in one place

| Family | Verdict | One line of reasoning |
|---|---|---|
| 1. Short pullback in an uptrend (RSI(2) and relatives) | **WEAKENED** | Positive before costs in every point-in-time large-stock test to 2026, but halved since 2003–07 by the co-author's own count, not peer-reviewed, never compared with random stocks |
| 2. Multi-day pullbacks (N down days, N-day low) | **CONTESTED** | No stock-level test found; the index-level evidence is in-sample |
| 3. Close location in the day's range (IBS) on stocks | **CONTESTED** | Helps as a condition in one co-author test; fails alone; decayed on SPY |
| 4. Buying gaps down at the open (Chan) | **DEAD** | The author reported its decline after 2008 and a live shortfall; a 2021–24 rebuild loses before costs; gap-day evidence points to continuation |
| 5. Narrow-range and inside days (Crabel) | **CONTESTED** | No single-stock test with costs; the only large tally (snippet) shows no direction |
| 6a. Trend template / CAN SLIM as a large-stock picker | **DEAD** | About equal to the index in point-in-time S&P 500 and Russell 1000 members; the IBD 50 fund lagged (snippet) |
| 6b. First break of a 52-week high, held days | **CONTESTED** | Peer-reviewed support is old and tilted to small firms; no test since 2016 at 1–10 sessions |
| 7. Episodic pivots (big gap, heavy volume, news) | **CONTESTED** | No independent test; the analogues are weak or dead in large caps since the 2000s; needs news data |
| 8. *Street Smarts* patterns | **CONTESTED** | No test on stocks found |

## State variables named by the sources

| Variable | Direction the source claims | Source | Measurable with the lab's data? |
|---|---|---|---|
| Volatility of the stock and the market | Higher volatility, bigger and more frequent bounces | Alvarez (2015 post; 2018 comment); ranking by volatility in Quantitativo and Alvarez; Nagel 2012 (11-21 note) | Yes (VIX daily; stock volatility from daily bars) |
| Market trend | Trade pullbacks only when the S&P 500's 126-day return is positive | Alvarez 2022; *The Alpha Formula* | Yes |
| The stock's own trend | Connors: buy only above the 200-day SMA. Alvarez 2019: the filter "does not add anything". Cheng et al.: reversals are stronger after a quarter of declines | Topic 1 | Yes (from about October 2016) |
| Depth of the pullback | Stricter thresholds, larger average trade, fewer trades | Connors via StockCharts | Yes |
| Close location (IBS) | Lower, better | Alvarez 2022 | Yes |
| Recent volume | Higher recent dollar volume, larger average trade (one undisclosed strategy). High monthly turnover, continuation rather than reversal | Alvarez 2023; Medhat and Schmeling 2022 | Yes (volume) |
| News or analyst information | With news, drift; without news, reversal | Savor 2012; 11-28 scanning note | No (needs news or earnings dates) |
| Gap beyond the prior day's range | Continuation on the day, stronger below the low | Sturm 2021; Plastun et al. 2020; QuantRocket 2020 | Yes, but the open in minute bars is not the auction price |
| Time since the last 52-week high; firm size; individual-investor interest | A larger volume spike at the crossing | Huddart et al. 2009 | Partly (no measure of individual-investor interest) |
| Entry and order method | 30 to about 180 bp a trade depending on entry; limit fills are optimistic | Concretum 2026; Alvarez 2019 | Yes, with minute bars |
| Leaving an index | Ex-members bounced more (flagged as cherry-picked) | Alvarez 2018 | Partly (membership dates are known) |
| Tick size relative to volatility | Short-term trends died after 2009 where the tick is small (futures) | Kurth et al. 2026 | Yes (price and volatility) |
| Calendar regime | Pullback rules lag the index in strongly rising years (2019, 2023, 2024) and do best in falling years (2008, 2022) | Trading Time Machine 2026 | Yes |

## What the lab's data can and cannot measure, by family

| Family | Signal from the lab's data | Honest fills | Missing |
|---|---|---|---|
| 1. Pullback in an uptrend | Yes, from adjusted daily closes | Next open from the first minute bar, or a signal estimated just before the close and filled at the last minute; limit orders need a trade through the price on minute bars | Earnings dates; the first ~200 sessions of 2016 for the 200-day SMA |
| 2. N down days / N-day low | Yes | As in family 1 | Nothing |
| 3. IBS | Yes; estimated from minute bars before the close | The closing auction is not in the bars | Nothing else |
| 4. Gap down at the open | The gap, yes; the official open, no | The opening and closing auction prints are not in the bars | Auction prices |
| 5. NR4 / NR7 / inside days | Yes | Stop entries can be checked on minute bars | Nothing |
| 6. New highs, trend template | 52-week highs from about January 2017; all-time highs, no | As in family 1 | EPS and other accounting data; history before 2016 |
| 7. Episodic pivots | Gap, early volume and "neglect", yes | The opening print | News and earnings dates |
| 8. *Street Smarts* patterns | Yes | As in family 1 | Nothing |

All published rules here are long-only, except Chan's book version (long-short) and the short side of the Connors RSI rule.

## Conflicting findings

- **After a gap down:** Chan found reversal in 2007–08. QuantRocket found continuation in liquid stocks in 2014–2020 (shorting the gap had a Sharpe of 1.30). Sturm finds continuation, "consistent over time". Hsu found that buying lost money in 2021–24.
- **The uptrend filter:** Connors says buy only above the 200-day SMA. Alvarez (2019) found the filter added nothing to the average trade. Cheng et al. (2017) find reversals are stronger after a quarter of declines, the opposite of what the filter selects.
- **Volume and bounces:** in Alvarez's own strategy (2023), higher recent volume meant larger average trades. Medhat and Schmeling (2022) find high-turnover stocks continue rather than reverse. Their horizons differ (days versus a month).
- **Is stock mean reversion alive?**
  - Alvarez said "not dead" in 2013 and 2015, then "slowly shrinking" in 2019, after his simple strategy lost money in 2017–18.
  - In 2024 he wrote that his strategies "performed well in 2023".
  - Connors (2018) says "alive and well", but on SPY only.
- **Breakouts in stocks:** all-time-high trend following beat the market before fees in 1991–2024 (Zarattini et al.). The trend template matched the index in large caps and lost in "all liquid US" stocks (MarketInOut). The IBD 50 fund lagged (snippet). The rules and holding times differ.
- **Episodic pivots:** buying on every earnings day had "0 edge" (Stonks Capital), while news-driven price shocks drift in 1995–2009 (Savor). The event definitions differ: an earnings day versus a ±10% abnormal move with an analyst report.

## Funds launched to capture these effects

- **Innovator IBD 50 ETF (FFTY)**, April 2015 (snippet): since inception, about 3.7% a year against 13.7% for the S&P 500 to the end of 2025 (snippet). Moved to the Capital-FORCE ETF Trust on 27 April 2026, with $87.7 million in net assets (SEC filing, opened).
- **IBD Breakout Opportunities ETF (BOUT):** $15.9 million in net assets on 30 April 2026 (same filing). Launch date and since-inception record not verified.
- **Buy on gap:** Chan traded it in his own account; no fund.
- **RSI(2) on stocks, narrow-range days, episodic pivots:** no fund found (UNVERIFIED as a negative).

## Who sells what (commercial interests of the sources)

| Source | What it sells (as seen on an opened page) |
|---|---|
| Connors Research / TradingMarkets | Books (*Street Smarts*, *High Probability ETF Trading*, *Buy the Fear, Sell the Greed*, *The Alpha Formula* PDF at $39.95), a course (Swing Trading College) and a subscription |
| Alvarez Quant Trading | Newsletter-gated PDFs, a private group ("The Crew"), research for clients; posts carry Norgate referral links |
| Concretum Group | Premium articles ($40 a PDF, or a Substack subscription) and research notes |
| Quantpedia | Prime, Premium and Pro subscriptions and an API |
| Robot Wealth | "Trade Like a Quant" bootcamp and "RW Pro" |
| QuantRocket | Software and data |
| SetupAlpha | RealTest strategy code |
| Alpha Algo Trading Research | A paid Substack |
| MarketInOut | Promotes its own screener and backtester |
| Quantitativo | No paid product visible on the opened post |
| Trading Time Machine, Stonks Capital, Hsu, Pavlov | None visible |
| Kullamägi | No product on the opened post; his results are self-reported |
| QuantifiedStrategies | Not opened (bot check); commercial status UNVERIFIED this session |
| Alpha Architect | Returned 403; not checked this session |

## Could not verify (open these before relying on them)

- **Books not opened:**
  - Connors and Alvarez (2008); its rules here come from StockCharts and CXO.
  - Chan (2013): Example 4.1's results, and the 20-day filter (secondary).
  - Crabel (1990).
  - *Street Smarts*: its year and rules (snippets).
- **Snippet-only numbers:**
  - Bulkowski's NR7 statistics (the page returned 403).
  - FFTY's launch date and since-inception returns (the issuer's pages are gone).
  - AAII's "No Float" 13.4% vs 7.3%.
- **Secondary-only numbers:**
  - de Groot et al.'s universe results (via Quantpedia).
  - The 2021 Russell 1000 gap result (a blog comment).
  - The 2014 index comparison in Alvarez (2015) (a reader's comment).
- **Not visible on opened pages:**
  - Quantitativo's cost assumptions and its yearly results after 2016 (images).
  - Concretum's full "deeper dip" article (paywalled).
  - The full results of Zarattini, Pagani, Wilcox (SSRN and PDF not opened).
  - The samples and magnitudes in Huddart et al., Driessen et al. and Sturm (abstracts only).
  - BOUT's launch date.
  - Whether the Hsu, QuantRocket and Trading Time Machine (March 2026) universes are point-in-time.
- **Blocked pages:** Alpha Architect (403), QuantifiedStrategies (bot check), thepatternsite.com (403), the Innovator fund pages (404), PortfoliosLab (403), Pensions & Investments (500), the University of Pennsylvania repository (403).
- **Not searched, because the shared search budget ran out:**
  - Academic papers on consecutive down-day streaks in single stocks.
  - Larry Williams' "Oops" pattern.
  - Robot Wealth or QuantifiedStrategies tests of RSI(2) on single stocks.
  - Studies of limit-order fill bias in daily-bar backtests.
  - Any fund that traded RSI(2) pullbacks on stocks.
