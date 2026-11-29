# Who profits from trading many times a day, what it costs a small account, and picking winners from a contest of strategies

_Compiled 2026-11-28 by a research agent for the lab. This file extends `2026-11-21-methods-and-base-rates.md`. It does not repeat that file; where an item there is re-checked or corrected, this file says so. Sources were opened by the agent unless an item is marked UNVERIFIED. **Most items were read from abstract or index pages (IDEAS/EconPapers, journal pages, SEC/FINRA/Alpaca pages), not full texts.** Almost every PDF fetched in this session came back as compressed binary that would not parse, and the local PDF renderer is not installed, so full-text tables could not be read. Where a number comes only from a search-engine snippet of a PDF, it is marked "snippet only". These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

## What this means for a bot that trades many times a day

Documented facts only, each with its source. No advice.

1. **Most individual day traders lose money, in every large sample found.** Taiwan 1992–2006: "Less than 1% of the day trader population is able to predictably and reliably earn positive abnormal returns net of fees" (Barber, Lee, Liu & Odean, JFM 2014). The same team estimates that 97% of Taiwanese day traders are likely to lose money in future day trading, and that 74% of day-trading volume comes from traders with a history of losses (Barber, Lee, Liu, Odean & Zhang, RAPS 2020). Brazil futures 2013–2015, traders who lasted 300+ days: 97% lost money (Chague, De-Losso & Giovannetti). US, 1998–99, 324 traders at one day-trading firm: 35.8% profitable after commissions (Jordan & Diltz, FAJ 2003). Items 1–4.
2. **A small persistent winning group does exist.** In Taiwan, the previous year's top 500 day traders went on to earn 37.9 bp per day after fees (61.3 bp before). That group is under 1% of the population. Item 1.
3. **The firms that profit steadily from very many trades a day earn tiny amounts per trade, with a win rate near 50%.** Virtu's 2014 IPO filing reported one losing day in 1,238 trading days (2009–2013). Press reports put its trades at about 5.3 million a day in 2014, with 49% of them making money, and its target at about $10 per trade. Menkveld's HFT market maker earned a gross €0.88 per trade: €1.55 from the spread, net of fees, minus a €0.68 loss on its positions. Items 7 and 8.
4. **Their edge is documented as speed, exchange fee tiers and rebates, co-location, and earning the spread rather than paying it.** Relative latency explains much of the difference in HFT firm performance, and firms that rose in the latency ranking after co-location upgrades did better (Baron, Brogaard, Hagströmer & Kirilenko, JFQA 2019). Latency-arbitrage races typically last 5–10 millionths of a second, and the top 6 firms account for over 80% of race wins and losses (Aquilina, Budish & O'Neill, QJE 2022). Menkveld's HFT made its money on the spread: about four out of five of its trades were passive, meaning others traded against its quotes. Items 6–9.
5. **Quoted cost in SPY is tiny, and fees are small but not zero.** State Street reports SPY's bid-ask spread as $0.01, or 0.0021% (about 0.2 bp), as of 31 Mar 2026. Sales pay the SEC fee of $20.60 per million (about 0.2 bp) from 4 Apr 2026. They also pay the FINRA TAF of $0.000195 per share, capped at $9.79 per trade in 2026; FINRA filed to pause it for trades from 1 Oct to 31 Dec 2026. Alpaca rounds total fees up to the next cent. Items 10–12.
6. **Real execution prices for retail market orders differ a lot by broker.** In 85,000 simultaneous orders, mean account-level round-trip costs, excluding commissions, ranged from 0.07% to 0.46% (7–46 bp) across six accounts at five brokers (Schwarz, Barber, Huang, Jorion & Odean, JF 2025). Item 13.
7. **Costs scale linearly with trade count.** At a round-trip cost of c bp, trading the whole account N times a day for 252 days costs N × 252 × c bp a year. At c = 0.5 bp that is 12.6% a year for N = 10 and 126% a year for N = 100. The arithmetic is in Item 14.
8. **The $25,000 pattern-day-trader rule is gone.** The SEC approved FINRA's replacement on 14 Apr 2026, and it took effect on 4 Jun 2026; firms may phase it in until 20 Oct 2027. Margin accounts now face an intraday-margin standard instead. Cash accounts still face settled-funds rules under T+1 (good-faith and freeriding violations). Items 15–17.
9. **Alpaca paper fills are more generous than live fills.** Alpaca's paper-trading documentation says paper trading does not account for regulatory fees, slippage due to latency, price improvement, the market impact of your orders, or queue position. Orders are matched against the NBBO, and order quantity is not checked against NBBO size. Item 18.
10. **Picking the best of many backtested rules usually fails out of sample.** Item 19 covers six studies:
    - Allen & Karjalainen (1999): genetic-algorithm rules earned no consistent excess returns after costs.
    - Sullivan, Timmermann & White (1999): technical-rule performance was tested with a data-snooping correction.
    - Bajgrowicz & Scaillet (2012): investors could not select the future best rules in advance, and low costs erased even in-sample gains.
    - Wiecki et al. (2016): backtest Sharpe ratios of 888 Quantopian algorithms explained only 1–2% of out-of-sample behaviour (R² < 0.025).
    - Novy-Marx (2015): choosing the best k of n signals biases results almost as much as choosing the best of n^k.
    - M6 (2022–23): observed top Sharpe ratios were within what random portfolios produce.
11. **Results from trading contests are mixed.** In a Paris amateur contest (600+ traders, 2007–09), no performance persisted, for winners or losers. In CME Group trading challenges (2014–18), the authors report "strong evidence" of persistence in preliminary rounds. Item 20.
12. **The one well-known crowd-sourced "best algorithm" fund was closed.** Quantopian's fund, built from community algorithms, was shut and investors' money returned in February 2020 after it underperformed. The platform closed in November 2020. Item 21.

---

## Part 1. Day-trader results

**1. Barber, Lee, Liu & Odean, "The cross-section of speculator skill: Evidence from day trading," *Journal of Financial Markets* 18 (2014) 1–24.** Peer-reviewed. DOI 10.1016/j.finmar.2013.05.006.
- Read: the IDEAS/EconPapers abstract only. The full text on Odean's Berkeley page and eScholarship did not parse.
- Question: do some speculators have persistent skill?
- Data: all day traders in Taiwan, 1992–2006. Traders are ranked by returns in year y, and returns are measured in year y+1.
- Result, quoted from the abstract: the top 500 earn "daily before-fee (after-fee) returns of 61.3 (37.9) bps". The bottom-ranked earn −11.5 (−28.9) bps. "Less than 1% of the day trader population is able to predictably and reliably earn positive abnormal returns net of fees."
- Costs: the after-fee figures include fees. Taiwan's costs are commissions plus a transaction tax on sales; this comes from the 2009 companion paper's description, and I did not see the full text.
- t-statistics: UNVERIFIED (not in the abstract).
- From search snippets of the full text only (not verified on an opened page):
  - About 450,000 Taiwanese individuals day-trade in an average year.
  - Day traders were 17% of Taiwan Stock Exchange volume.
  - Aggregate day-trader performance net of fees "is negative in each of the 15 years."
  - About 4,000 traders a year (under 1%) are predictably profitable.
- Conflict to note: the prior file's line "less than 1% … the previous year's top 500 then earn 37.9 bp/day" is confirmed. The top 500 are a subset of the under-1%.
- https://ideas.repec.org/a/eee/finmar/v18y2014icp1-24.html

**2. Barber, Lee, Liu, Odean & Zhang, "Learning, Fast or Slow," *Review of Asset Pricing Studies* 10(1) (2020) 61–93.** Peer-reviewed. It was earlier circulated as "Do day traders rationally learn about their ability?"
- Read: the IDEAS abstract only. The working-paper PDFs did not parse.
- Data: Taiwan day traders, 1992–2006.
- Findings:
  - "Unprofitable day traders are more likely than profitable traders to quit."
  - Aggregate day-trader performance is negative.
  - "74% of day trading volume is generated by traders with a history of losses."
  - The authors estimate that 97% of day traders are likely to lose money in future day trading.
- Mechanism claimed: overconfidence or biased learning, not rational learning.
- A 2011 Motley Fool summary of the working paper says unprofitable day traders "represent nearly a quarter" of the population but over half of day-trading activity. That was an older draft; treat it as secondary.
- "80% quit within two years" appeared in a search summary only: UNVERIFIED.
- https://ideas.repec.org/a/oup/rasset/v10y2020i1p61-93..html ; secondary: https://www.fool.com/investing/general/2011/06/22/are-you-investing-irrationally.aspx

**3. Chague, De-Losso & Giovannetti, "Day trading for a living?"** FGV EESP working paper no. 525 (2019/2020) and SSRN 3423101. I found no journal version.
- Read: the IDEAS abstract only. SSRN returned 403.
- Data: everyone who began day trading Brazilian equity index futures in 2013–2015 and persisted for 300+ days.
- Findings:
  - 97% lost money.
  - Only 0.4% earned more than a bank teller's wage.
  - The best trader earned about US$310 a day, "with high risk."
  - There was no evidence of learning.
- The authors write that it is "virtually impossible for individuals to compete with HFTs and day trade for a living."
- Sample size is reported in secondary sources as about 1,500 persistent traders. CNN Brasil says 1,500 people, of whom 45 did not lose money. I did not open that article: UNVERIFIED.
- "1.1% beat the minimum wage" is UNVERIFIED (snippet only, as in the prior file).
- https://ideas.repec.org/p/fgv/eesptd/525.html

**3a. Newer Brazil evidence: Chague & Giovannetti, "The COVID-19 and day-trade pandemics in Brazil," *Brazilian Review of Finance* 23(1) e202515 (published 10 Sep 2025).** Peer-reviewed.
- Read: the journal abstract.
- Data: all transactions on the Brazilian exchange.
- Findings:
  - About 100,000 individuals were active per day during the pandemic.
  - Gross losses were R$9.9 billion from the pandemic's onset to Dec 2023, an average of R$10,200 per individual.
  - Day trading was a "persistent transfer of wealth from individuals to financial institutions."
- The abstract does not give a share of traders who lost money.
- https://periodicos.fgv.br/rbfin/article/view/94291

**4. Jordan & Diltz, "The Profitability of Day Traders," *Financial Analysts Journal* 59(6) (2003) 85–94.** Peer-reviewed. DOI 10.2469/faj.v59.n6.2578.
- Read: the IDEAS abstract/summary only.
- Data: 324 day traders at seven branch offices of a US day-trading firm, Feb 1998 – Oct 1999.
- Findings:
  - "About twice as many day traders lose money as make money."
  - After commissions, 116 (35.8%) were profitable and 208 (64.2%) lost money.
  - About one in five were more than marginally profitable, and about 14% made over $10,000.
  - Average net profit after commissions was slightly negative.
  - Profitability rose and fell with the Nasdaq. The sample ends at the peak of the dot-com bubble.
- https://ideas.repec.org/a/taf/ufajxx/v59y2003i6p85-94.html

**4a. Kuo & Lin, "Overconfident individual day traders: Evidence from the Taiwan futures market," *Journal of Banking & Finance* 37(9) (2013) 3548–3561.** Peer-reviewed.
- Read: the EconPapers abstract.
- Data: 3,470 individual day traders in Taiwan index futures, Oct 2007 – Sep 2008.
- Findings:
  - They lost an average of NT$61,500 after costs and NT$26,700 before costs.
  - Heavy trading hurt only the losing traders.
  - More experienced traders traded more aggressively but did not learn.
- https://econpapers.repec.org/RePEc:eee:jbfina:v:37:y:2013:i:9:p:3548-3561

**5. US app-broker retail traders, 2020–2026.** No study I could open measures the share of US app-broker day traders who are profitable. The closest evidence:
- **Barber, Huang, Odean & Schwarz, "Attention-Induced Trading and Returns: Evidence from Robinhood Users," *Journal of Finance* 77(6) (2022) 3141–3190.** Peer-reviewed.
  - Read: the IDEAS abstract.
  - Finding: intense buying by Robinhood users forecasts negative returns. "Average 20-day abnormal returns are −4.7% for the top stocks purchased each day."
  - This measures stocks, not per-trader profitability.
  - https://ideas.repec.org/a/bla/jfinan/v77y2022i6p3141-3190.html
- **Barber, Lin & Odean, "Resolving a Paradox: Retail Trades Positively Predict Returns but Are Not Profitable," *JFQA* 59(6) (2024) 2547–2581.** Peer-reviewed.
  - Read: the IDEAS abstract.
  - Finding: retail order imbalance predicts returns in equal-weighted tests, yet retail trades lose money on average. Long-short strategies on extreme retail-imbalance quintiles earn −14.8% a year among stocks with heavy retail trading and +6.6% among other stocks.
  - Smaller retail trades perform worse.
  - The sample period was not on the page.
  - https://ideas.repec.org/a/cup/jfinqa/v59y2024i6p2547-2581_3.html
- **0DTE options (Beckmeyer, Branger & Gayda, "Retail Traders Love 0DTE Options… But Should They?", 2023 working paper): UNVERIFIED.** I did not open the paper. News reports give conflicting loss totals: Bloomberg via BNN says about $358,000 a day; another outlet says $70 million over about two years.
- **Gap:** I found no 2020–2026 study of US retail traders that reports "X% were profitable after costs over Y years in a sample of Z."

**Verdict, Part 1: ALIVE.** Every opened sample shows most individual day traders lose after costs (Taiwan, Brazil, US 1998–99, Taiwan futures, Brazil 2020–23), and a small persistent minority (under 1% in Taiwan) profits. State variables that make outcomes better or worse:
- the market trend (Jordan & Diltz tie profits to the Nasdaq);
- transaction costs and taxes (in Kuo & Lin, losses roughly double after costs);
- the trader's past results (past losers trade most);
- attention-grabbing stocks (worse);
- smaller trade size (worse).

---

## Part 2. Who earns steady profits from very many trades a day

**6. Baron, Brogaard, Hagströmer & Kirilenko, "Risk and Return in High-Frequency Trading," *JFQA* 54(3) (2019) 993–1024.** Peer-reviewed.
- Read: the IDEAS abstract. The CFTC 2014 draft and the CityU 2017 draft PDFs did not parse.
- Findings from the abstract:
  - Differences in relative latency account for much of the difference in HFT trading performance.
  - Firms that improve their latency rank through co-location upgrades see better results.
  - Speed helps through "short-lived information" and "risk management" channels, in both market making and cross-market arbitrage.
- Numbers from the 2014 draft, via an ai-cio.com article dated 13 May 2014 that I opened (secondary):
  - Data: E-mini S&P 500 futures, Aug 2010 – Aug 2012.
  - The median HFT firm's annualized Sharpe ratio was 4.3.
  - Aggressive (liquidity-taking) HFTs averaged a 122.1% annualized return, against 25.69% for passive HFTs.
  - The authors describe a "winner-takes-all" industry structure.
- A 2012 draft reportedly found 31 HFTs earning over $29 million in one month on one contract, with an average Sharpe of 9.2: snippet only, UNVERIFIED.
- https://ideas.repec.org/a/cup/jfinqa/v54y2019i03p993-1024_00.html ; https://www.ai-cio.com/news/high-frequency-trading-winner-takes-all/

**7. Menkveld, "High frequency trading and the new market makers," *Journal of Financial Markets* 16(4) (2013) 712–740.** Peer-reviewed.
- Read: the IDEAS abstract of the journal version and the EconPapers abstract of the 2011 Tinbergen working paper.
- Data: one large HFT trading Dutch index stocks on Euronext and Chi-X, 2007–08.
- Journal abstract:
  - The HFT loses money on its inventory but earns a profit on the bid-ask spread.
  - Its Sharpe ratio is "very sensitive to cost of capital assumptions."
  - Its participation rates were 8.1% of trades on the incumbent market and 64.4% on the entrant.
  - About four in five of its trades were passive.
- Working-paper abstract (2011):
  - 1,397 trades per stock per day.
  - Gross profit of €0.88 per trade, made up of €1.55 from the spread net of fees minus a €0.68 positioning loss.
  - The positioning loss splits into a €0.45 profit on positions held under 5 seconds and a €1.13 loss on longer ones.
  - Annualized Sharpe ratio of 9.35, on €2.052 million of capital per stock.
  - Whether these exact euro figures carry over to the journal version is unverified.
- https://ideas.repec.org/a/eee/finmar/v16y2013i4p712-740.html ; https://econpapers.repec.org/RePEc:tin:wpaper:20110076

**8. Virtu Financial, Form S-1, filed 2014 (SEC EDGAR).** Primary source, not peer-reviewed.
- Read: the S-1 HTML, the first two-thirds of the text.
- Quoted: "we had only one losing trading day during the period depicted, a total of 1,238 trading days" (1 Jan 2009 – 31 Dec 2013). Elsewhere it says "only one losing trading day since January 1, 2008."
- Average daily Adjusted Net Trading Income was $1,645K in 2013, $1,464K in 2012 and $1,148K in 2011.
- Sources of edge named in the filing:
  - volume that places it "in the top tiers of favorable brokerage, clearing and exchange fees";
  - self-clearing in US equities;
  - co-location at venues;
  - fiber, microwave and wireless links;
  - a "lockdown" risk system.
- The filing also discloses that the CFTC was examining its participation in exchange incentive programs (Jul 2011 – Nov 2013).
- Later counts, which differ because the windows differ: Amendment No. 2 says one losing day in 1,278 days (to 28 Feb 2014), per search snippet only. Traders Magazine (23 Feb 2015, opened) says one losing day in 1,485 days.
- Win rate and size, from opened secondary sources:
  - Traders Magazine (2015): about 5.3 million trades a day in 2014, with "49 percent" of trades making money.
  - Markets Media/Bloomberg (Aug 2016): Virtu makes money "close to 50 percent of the time" and aims for about $10 per trade.
  - The "51–52%" quote from the CEO in 2014 is UNVERIFIED, because Bloomberg is paywalled.
- https://www.sec.gov/Archives/edgar/data/1592386/000104746914002070/a2218589zs-1.htm ; https://www.tradersmagazine.com/?p=18800 ; https://www.marketsmedia.com/virtu-loses-well-never/

**9. The speed race: Budish, Cramton & Shim (QJE 2015), and Aquilina, Budish & O'Neill (QJE 2022).**
- **Budish, Cramton & Shim, "The High-Frequency Trading Arms Race: Frequent Batch Auctions as a Market Design Response," *QJE* 130(4) 1547–1621.** Peer-reviewed.
  - Read: the IDEAS abstract and a Richmond Fed summary.
  - Findings: correlations between related prices, such as the S&P 500 futures (ES) and the SPY ETF, break down at millisecond horizons, which creates mechanical arbitrage. "Competition has not reduced these opportunities," it has only raised the speed needed to capture them.
  - The Richmond Fed summary says the median opportunity lasted 97 ms in 2005 and 7 ms in 2011, while profitability per opportunity "stayed constant."
  - From search snippets only: about a thousand ES–SPY opportunities a day, and a median of about 0.08 index points per unit. The often-quoted annual figure of about $75M is UNVERIFIED.
  - https://ideas.repec.org/a/oup/qjecon/v130y2015i4p1547-1621.html ; https://www.richmondfed.org/publications/research/econ_focus/2015/q3/research_spotlight
- **Aquilina, Budish & O'Neill, "Quantifying the High-Frequency Trading 'Arms Race'," *QJE* 137(1) 493–564 (NBER w29011, 2021).** Peer-reviewed.
  - Read: the NBER abstract.
  - Data: London Stock Exchange message data for FTSE 100 stocks, which include failed attempts to trade or cancel.
  - Findings:
    - Races happen about once a minute per symbol.
    - The modal race lasts 5–10 microseconds.
    - Races are about 20% of volume.
    - The top 6 firms account for over 80% of race wins and losses.
    - The average race is worth about half a tick.
    - Races are about one-third of price impact and effective spread.
    - The effect is a tax of about 0.5 bp on trading, and removing latency arbitrage would cut the cost of liquidity by 17%.
    - The sums at stake are about $5B a year globally.
  - https://nber.org/papers/w29011

**Is any of this available to software on a home laptop that pays the spread?** No study I opened tests a home setup directly. The documented facts that bear on it:
- the profit sources are earning the spread with passive orders (Item 7), fee tiers and rebates (Item 8), and winning races measured in microseconds (Item 9);
- a marketable retail order pays the spread instead of earning it;
- Alpaca paper trading does not model latency, queue position or market impact (Item 18).

**Verdict, Part 2: ALIVE, but concentrated.** Steady profits from very many trades are documented for a few fast, scale-advantaged firms that earn cents per trade with roughly 50% win rates. State variables:
- relative latency rank;
- co-location;
- fee and rebate tier;
- the share of passive (spread-earning) orders;
- inventory holding time (Menkveld: under 5 seconds was profitable, longer lost money);
- market design (frequent batch auctions would remove race rents).

---

## Part 3. What a small marketable order costs in liquid US ETFs and large stocks

**10. SPY quoted spread.**
- State Street, "Comparing SPY and SPYM…" (opened): "Both SPY and SPYM trade, on average, with a $0.01 wide bid-ask spread." Figure 2 lists SPY's bid-ask spread as 0.0021%, about 0.21 bp, as of 31 Mar 2026. The averaging window is not stated.
  - https://www.ssga.com/us/en/intermediary/insights/comparing-spy-and-spym-two-state-street-etfs-for-s-p-500-exposure
- Other State Street figures appeared in search snippets only: 0.27 bp trailing one-year and 0.07 bp spread cost from the NBBO midpoint. Their dates are unclear: UNVERIFIED.
- **QQQ: I found no dated, opened source for its spread.** Invesco's page and ETFcentral did not show the number. If QQQ quotes one cent wide at about $600, that would be about 0.17 bp; this is arithmetic on an assumed price, not a sourced figure.

**11. Regulatory fees on sales (primary sources, opened).**
- **SEC Section 31 fee: $20.60 per million dollars of sales** for charge dates on or after 4 Apr 2026 ($0.00 before that in FY2026). It lasts until 60 days after the FY2027 appropriation is enacted. That is 0.206 bp of the sale value. https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2
- **FINRA Trading Activity Fee (TAF), covered equity sales:**

  | Years | Per share | Cap per trade |
  |---|---|---|
  | 2026–2028 | $0.000195 | $9.79 |
  | 2029 | $0.000232 | $11.61 |

  Source: https://www.finra.org/rules-guidance/rule-filings/sr-finra-2024-019/fee-adjustment-schedule
- **TAF pause:** SR-FINRA-2026-021 pauses TAF for transactions from 1 Oct to 31 Dec 2026, filed for immediate effectiveness. The filing PDF did not parse; these terms come from search snippets of the filing. Partly verified. SR-FINRA-2026-020 would hold fees at 2026 levels through 2028, also from snippets.
- **CAT fee:** Alpaca passes through a Consolidated Audit Trail fee per trade, on buys and sells. I could not find the current rate on an opened page. An older Alpaca docs version listed 0.000046 per share: UNVERIFIED for 2026.

**12. Alpaca's charges (opened pages).**
- "In general, we do not charge a commission for trades." "Relevant SEC and FINRA fees may apply." (Support article dated Aug 2023.) https://alpaca.markets/support/commission-clearing-fees
- SEC and TAF fees are on sells only. CAT is on buys and sells. "We round up total fees … to the nearest decimal place," so $0.00083 becomes $0.01. https://docs.alpaca.markets/us/docs/regulatory-fees ; https://alpaca.markets/support/regulatory-fees
- A search snippet says Alpaca "reserves the right to charge additional fees if … order flow is non-retail." I did not see this on an opened page: UNVERIFIED.

**13. Schwarz, Barber, Huang, Jorion & Odean, "The 'Actual Retail Price' of Equity Trades," *Journal of Finance* 80(5) (2025) 2507–2541.** Peer-reviewed. DOI 10.1111/jofi.13467.
- Read: the IDEAS abstract and a WashU Olin news story (Oct 2022). SSRN returned 403.
- Method: 85,000 simultaneous market orders across six accounts at five brokers.
- Result: mean account-level round-trip costs, excluding commissions, "range from 0.07% to 0.46%." Wholesalers give different prices for the same trade to different brokers, and PFOF differences do not explain the gap.
- From the Olin story:
  - Brokers ranked from best to worst price: TD Ameritrade, Fidelity, E*Trade, Robinhood, then two Interactive Brokers platforms.
  - Price improvement averaged 3–8 cents per share.
  - The average retail trade at these brokers is about $8,000.
  - The researchers lost about $23,000 on the trades.
- Conflicts and gaps:
  - The trading dates conflict: one snippet says Dec 2021 – Jun 2022, and a later comment letter mentions orders Mar–Jun 2024, possibly a follow-up study.
  - The number of stocks conflicts: about two dozen versus 128 in secondary sources.
  - Order sizes were reportedly $100 and $1,000 in a robustness check (slide snippet).
  - All of these details are UNVERIFIED.
- The sample was stocks, not specifically SPY or QQQ.
- https://ideas.repec.org/a/bla/jfinan/v80y2025i5p2507-2541.html ; https://olin.washu.edu/about/news-and-media/news/2022/10/study-finds-astonishing-differences-in-brokers-pricing-of-stock-trades.php

**14. Arithmetic: one round trip, and N round trips a day.**

The arithmetic below is mine. Its inputs are the sourced numbers above. The SPY price of about $650 is an assumption for share counts only, and the CAT fee is excluded.

- **SPY, $1,000 round trip, buying at the ask and selling at the bid:**
  - Spread: about 0.21 bp of notional, which is $0.021.
  - Sale fees: SEC fee $0.0206 plus TAF (about 1.5 shares × $0.000195 = $0.0003), a total of $0.021. Alpaca rounds this up to $0.03, which is 0.30 bp.
  - All-in: about 0.5 bp.
- **SPY, $10,000 round trip:**
  - Spread: about 0.21 bp, which is $0.21.
  - Sale fees: SEC fee $0.206 plus TAF (about 15 shares × $0.000195 = $0.003), a total of $0.209. Rounded up, that is $0.21, or 0.21 bp.
  - All-in: about 0.4 bp.
- **Between 1 Oct and 31 Dec 2026**, if the TAF pause applies, the TAF part is $0.
- **Documented range for one round trip of $1,000–$10,000:**
  - Low end: about 0.4–0.6 bp. This assumes SPY at the quoted spread with no slippage, latency or adverse selection.
  - High end: 7–46 bp. These are measured retail round trips in stocks, across brokers, excluding commissions (Item 13).
  - Neither end includes the price moving between the signal and the fill.
- **Annual cost of N round trips a day**, as a percentage of the account, if each trip turns over the whole account. Formula: N × 252 × c bp.

  | Cost per round trip (c) | N = 1 | N = 10 | N = 100 |
  |---|---|---|---|
  | 0.5 bp | 1.3% | 12.6% | 126% |
  | 2 bp | 5.0% | 50.4% | 504% |
  | 7 bp | 17.6% | 176% | 1,764% |
  | 46 bp | 116% | 1,159% | 11,592% |

**Verdict, Part 3:** cost levels are documented, not an effect, so no ALIVE or DEAD verdict applies. The quoted SPY spread is about 0.2 bp. Measured retail round trips in stocks cost 7–46 bp, excluding commissions (CONTESTED as a guide for SPY specifically, since that study's sample was stocks). State variables:
- the broker and wholesaler (the biggest driver of the measured spread in Item 13);
- price level and tick size (a one-cent tick is a smaller fraction on a high-priced ETF);
- trade size (small orders round fees up to the next cent);
- the fee calendar (the TAF pause; the SEC rate resets with each appropriation).

---

## Part 4. Rules that limit frequent trading in a small US account, as of November 2026

**15. The pattern-day-trader rule was replaced.** Primary sources, opened.
- FINRA's weekly archive (15 Apr 2026): "On April 14, the SEC approved" SR-FINRA-2025-017. It replaces the day-trading margin requirements, including the "$25,000 pattern day trader minimum equity requirement" and the day-trade count test. https://www.finra.org/compliance-tools/weekly-archive/04152026
- FINRA Regulatory Notice 26-10 (Apr 2026): "The effective date of the amendments is June 4, 2026." Firms may phase in "until October 20, 2027." The rule replaces the old requirements "in their entirety." It applies to customer margin accounts, excluding good-faith and portfolio-margin accounts. https://www.finra.org/rules-guidance/notices/26-10
- WilmerHale (23 Apr 2026) adds detail:
  - The approval is Exchange Act Release No. 105226.
  - Firms must compute intraday margin deficits whether or not the customer day-trades.
  - Firms may block trades in real time or issue a margin call at end of day.
  - The maintenance margin rules in Rule 4210(c) are unchanged.
  - https://www.wilmerhale.com/en/insights/client-alerts/20260423-sec-approves-amendments-to-finra-rule-4210-replacing-day-trading-margin-requirements-with-a-modernized-intraday-margin-standard
- Conflict: a FINRA weekly-archive snippet mentions an "implementation date of May 26." I did not open it, and Notice 26-10 says 4 Jun 2026. Alpaca's docs (updated 24 Nov 2026) describe a "12-month interim transition period," while FINRA states 18 months, to 20 Oct 2027.

**16. Alpaca's implementation (opened).**
- Alpaca blog (27 Apr 2026, updated 4 Jun 2026): the new framework is live for the Trading and Broker APIs as of 4 Jun 2026. It removes:
  - the PDT designation;
  - the $25,000 minimum;
  - day-trade counting and day-trading buying power.

  In their place are Intraday Buying Power, intraday margin calls, and pre-trade rejection of orders that would create a deficit. Leverage-enabled accounts need $2,000 for 4x intraday buying power. https://alpaca.markets/blog/finra-retires-the-pdt-rule-introducing-alpacas-new-intraday-margin-framework/
- Alpaca changelog: the PDT and DTBP fields (`daytrade_count`, `daytrading_buying_power`, `pattern_day_trader`, `pdt_check`, and others) are removed on 6 Jul 2026. https://docs.alpaca.markets/us/changelog/2026-06-03-pdt-651df23
- **Paper accounts:** none of the opened Alpaca pages says whether paper accounts follow the same timeline. Alpaca's paper-trading page says nothing about PDT or intraday-margin checks. Its forum points paper-account questions to support. **Status for paper accounts: UNVERIFIED.**

**17. Cash accounts under T+1.**
- The SEC moved to T+1 settlement on 28 May 2024 (press release 2024-62, opened). https://www.sec.gov/news/press-release/2024-62
- Fidelity (opened) defines two violations:
  - A good-faith violation is selling a security bought with unsettled funds before the purchase is fully paid for.
  - Freeriding is paying for a purchase with the proceeds of selling that same security.

  Three good-faith violations or one freeriding violation in 12 months leads to a 90-calendar-day restriction to settled cash. https://www.fidelity.com/learning-center/trading-investing/trading/avoiding-cash-trading-violations
- Reg T is the legal basis for the 90-day freeze. The investor.gov glossary returned 403, so this is per a search snippet.
- Alpaca: its "unsettled funds" page (Feb 2022) says "all of our user's accounts are set up as margin accounts or limited-margin accounts (less than $2,000 in equity)." In Aug 2024, an Alpaca developer-relations post said sale proceeds can be used to trade at the start of the next day under T+1, and that selling before the funding trade settles is a good-faith violation in a cash account. https://alpaca.markets/learn/understanding-unsettled-funds ; https://forum.alpaca.markets/t/question-regarding-cash-account-day-trading/14796
- The penalty ladders differ by broker.

**Verdict, Part 4:** this part describes rules, not an effect, so no ALIVE or DEAD verdict applies. The $25,000 PDT rule no longer binds margin accounts at Alpaca (since 4 Jun 2026). Cash-account settlement limits still apply under T+1. How paper accounts handle these checks is unverified.

---

## Part 5. Picking the best of many strategies

**18. Alpaca paper-trading fill model (opened).** Paper trading does not account for:
- market impact;
- information leakage;
- price slippage due to latency;
- order queue position;
- price improvement;
- regulatory fees.

Orders are matched against the NBBO. "Your order quantity is not checked against the NBBO quantities." Orders receive random partial fills 10% of the time. https://docs.alpaca.markets/docs/paper-trading

**19. Selection from many backtested rules.**
- **Allen & Karjalainen, "Using genetic algorithms to find technical trading rules," *JFE* 51(2) (1999) 245–271.** Peer-reviewed.
  - Read: the IDEAS index page has no abstract. A course summary page from Montana State was opened.
  - Data: S&P 500 daily prices, 1928–1995 (search snippet of the abstract). Costs of 0.1% and 0.25% were applied.
  - Finding, per the snippet of the abstract: after transaction costs the rules do not earn "consistent excess returns over a simple buy-and-hold strategy in the out-of-sample test periods." The course summary states the conclusion as "not possible to make money after transaction costs."
  - Status: partly verified; the wording of the abstract is snippet only.
  - https://ideas.repec.org/a/eee/jfinec/v51y1999i2p245-271.html ; https://www.cs.montana.edu/courses/spring2007/536/materials/Lopez/GAsInFinance.html
- **Sullivan, Timmermann & White, "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap," *JF* 54(5) (1999) 1647–1691.** Peer-reviewed.
  - Read: the IDEAS and LSE abstracts.
  - Method: White's Reality Check applied to an expanded universe built from Brock, Lakonishok & LeBaron's 26 rules, over about 100 years of DJIA data.
  - The headline results are UNVERIFIED, because the full text did not parse: a universe of about 7,846 rules, a significant best rule in the original sample, and a best rule that was not significant out of sample in 1987–1996. A secondary snippet says rules "lose their predictive power for major U.S. stock indices after the mid 80's."
  - https://ideas.repec.org/a/bla/jfinan/v54y1999i5p1647-1691.html
- **Bajgrowicz & Scaillet, "Technical trading revisited: False discoveries, persistence tests, and transaction costs," *JFE* 106(3) (2012) 473–491.** Peer-reviewed.
  - Read: the EconPapers abstract.
  - Data: DJIA, 1897–2011, with a false-discovery-rate control.
  - Findings: persistence tests show that an investor could not have reliably selected the future best rules in advance, and "even in-sample" gains vanish with low transaction costs.
  - https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491
- **Novy-Marx, "Backtesting Strategies Based on Multiple Signals," NBER w21329 (2015).** Working paper; a later JFE version is not checked.
  - Read: the NBER abstract.
  - Findings: combining random signals with no predictive power can yield "highly significant" backtests. Selecting the best k of n signals creates a bias "nearly as large as" selecting the single best of n^k.
  - https://www.nber.org/papers/w21329
- **Wiecki, Campbell, Lent & Stauth (Quantopian 2016).**
  - Re-checked via CXO Advisory (2 Jun 2016, opened).
  - Data: 888 strategies, in-sample from 2010 to deployment in Jan–Jun 2015, out-of-sample from Jun 2015 to Feb 2016.
  - Findings: single in-sample metrics explain 1–2% of out-of-sample behaviour. For volatility the R² was 0.67, and for maximum drawdown 0.34. The best machine-learning model reached R² 0.17. More backtesting went with a larger gap.
  - This confirms the prior file. https://www.cxoadvisory.com/big-ideas/in-sample-vs-out-of-sample-performance-of-888-trading-strategies
- **Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting," *Journal of Computational Finance*.** Volume 20(4), 2017, DOI 10.21314/JCF.2016.322, per a search snippet of the WMU repository; the EconPapers index page was opened.
  - Method details are in the prior file. Here, only the venue is added.
  - https://econpapers.repec.org/RePEc:rsk:journ0:2471206
- **M6 forecasting and investment competition (Feb 2022 – Feb 2023, 100 assets, live).**
  - Makridakis et al., arXiv 2310.13357, later in the *International Journal of Forecasting* 41(4) 2025 (abstract opened). The organisers report "the difficulty of consistently beating the market" and a "limited connection" between forecasts and investment decisions.
  - Staněk (arXiv 2412.04490, Nov 2024, opened):
    - 163 teams took part for the whole year.
    - A test of whether the extreme Sharpe ratios exceed what equal expected Sharpe ratios would produce gives p = 0.926.
    - Random-portfolio teams had a 99th-percentile Sharpe of 29.82, against an observed top of 26.22.
    - Short-heavy teams were about 10 times as likely to finish in the top 10, which reflects the incentive structure rather than skill.
  - Schneider et al. (arXiv 2406.19105, opened): "most competitors could not generate significant out-performance" versus random long-only and long-short portfolios.
  - "54 of 161 teams (33%) beat the equal-weight benchmark" is UNVERIFIED (snippet only, and a second version says 28%).
  - https://arxiv.org/abs/2310.13357v1 ; https://arxiv.org/html/2412.04490v1 ; https://arxiv.org/abs/2406.19105v2

**20. Do contest winners keep winning? The evidence conflicts.**
- **Bernard & Blanchard, "The performance of amateur traders on a public internet site: a case of a stock-exchange contest," *Economics Bulletin* 33(3) (2013) 1729–1737.** Peer-reviewed.
  - Read: the IDEAS abstract.
  - Data: 600+ amateur traders on a Paris monthly contest site with prizes, 2007–09.
  - Findings: portfolio values went from 100 to 7 over 29 months, or 28 counting prizes. There was "no performance persistence, neither for winners nor for losers"; winners seem "lucky not skilled."
  - Its 2011 working-paper version (MPRA 34304) could not reject a "star effect" in the long-run top decile. That comes from a search snippet; I did not open it.
  - https://ideas.repec.org/a/ebl/ecbull/eb-13-00229.html
- **Sabbaghi & Xu, "Is there persistence among non-professionals? Evidence from the Chicago Mercantile Exchange Group Trading Challenges," *Review of Behavioral Finance* 13(3) (2020) 309–331.** Peer-reviewed.
  - Read: the IDEAS abstract.
  - Data: simulated futures trading in CME challenges, 2014–2018.
  - Findings: "strong evidence for performance persistence" in the preliminary rounds, stronger after expenses in the championship rounds. After risk adjustment, most teams had negative excess returns before expenses, and some covered their expenses.
  - The size of the persistent group is not given in the abstract.
  - https://ideas.repec.org/a/eme/rbfpps/rbf-09-2019-0122.html

**21. A fund launched to capture "the best of many strategies": Quantopian.**
- Point72 committed up to $250M in 2016. This comes from search snippets of Fortune and Bloomberg; I did not open those articles.
- What happened (opened sources):
  - In Feb 2020 Quantopian closed its market-neutral fund and returned investors' money after underperformance.
  - It ended its daily contests in May 2020.
  - The community platform closed on 14 Nov 2020, and the founders joined Robinhood.
  - No return figures were published in the sources I opened.
- Neudata also cites WorldQuant's January 2020 layoffs of 130 people as a sign of wider trouble with crowd-sourced investing.
- https://neudata.co/alternative-data-news/quantopian-shuts-its-doors-co-founders-join-robinhood ; https://www.quantrocket.com/blog/quantopian-shutting-down/

**Verdict, Part 5, "the best backtested or contest strategy keeps winning": WEAKENED to CONTESTED.**
- Against persistence: large rule searches (genetic algorithms, technical-rule universes, 888 Quantopian algorithms) and M6 show little carry-over from in-sample winners to out-of-sample results.
- For persistence: one simulated futures contest (CME) reports it.

State variables the literature names:
- the number of candidates tried (more candidates give more bias);
- complexity, or the number of combined signals;
- transaction costs (these remove most technical-rule gains);
- the amount of backtesting (more backtesting gives a larger gap);
- risk metrics, which are more stable than return metrics;
- contest payoffs that reward variance or shorting (they inflate the winners).

---

## Unverified or corrected

- The full-text numbers for Barber et al. (2014) were not seen: 450,000 traders a year, 17% of volume, negative in all 15 years, about 4,000 profitable a year. Neither were t-statistics.
- "80% of Taiwanese day traders quit within two years": UNVERIFIED.
- Chague et al.: the sample size of about 1,500, the 45 who did not lose, and the 1.1% who beat the minimum wage are UNVERIFIED.
- Baron et al.: the 2012-draft figures (31 HFTs, $29M a month, Sharpe 9.2) are UNVERIFIED. The 2014 figures come from a secondary article.
- Menkveld: whether the €0.88/€1.55/€0.68 per-trade figures appear in the 2013 journal version is unverified; they come from the 2011 abstract.
- Budish et al. (2015): about 1,000 opportunities a day and about $75M a year are UNVERIFIED.
- Virtu: the "51–52% of trades profitable" quote (2014) is UNVERIFIED. The opened sources say 49% (2014) and "close to 50%".
- QQQ spread: no opened, dated source.
- CAT fee rate for 2026: not found.
- TAF pause terms: snippet only, because the filing PDF did not parse.
- Schwarz et al.: the stock list, order sizes and trading dates conflict across secondary sources.
- Sullivan, Timmermann & White: the universe size of about 7,846 rules and the out-of-sample 1987–96 result are UNVERIFIED.
- M6: the "33% (or 28%) beat the benchmark" figures are UNVERIFIED.
- 0DTE losses (Beckmeyer et al.): UNVERIFIED, with conflicting press totals.
- Whether Alpaca paper accounts applied, or still apply, day-trade or intraday-margin checks: UNVERIFIED.
- Gap: no 2020–2026 US study reports the profitable share of retail day traders after costs.
- Correction to the prior file: none needed. Its Barber (2014), Chague and Wiecki lines match the opened abstracts.
