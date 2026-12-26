# Forced selling in closed and leveraged funds: tax-loss selling and discounts in closed-end funds, leveraged-ETF rebalancing, and ETF-flow reversal

_Compiled 2026-12-26 by the literature scout. No backtest was run and no market data was downloaded. My role file says not to open `research/memory/`. For this task the lab asked me to read `research/memory/families.yaml` and use the memory search, so I did, and I saw the one-line verdicts it prints for past cards. I opened no file in `research/reports/`. No finding below rests on a lab result._

## Answer first

**Nothing here clears the lab's bar (about 5% a year net over random timing or choice, after publication, long-only, 60 or more trades) on evidence I could open.**

- **The best-documented effect is January in municipal closed-end funds.** It is one of the few effects I have seen that did not shrink after publication. It pays about 3% once a year, before costs, and gives one independent observation a year. That is too small and too rare for the bar.
- **The only idea with published sizes large enough is closed-end fund discount reversion.** The published 18.2% a year is long-short, gross, and ends in 2011. No rule-based size after publication was found. The rule needs a history of net asset values (NAV) including dead funds, and I found no free source for that.
- **ETF-flow reversal fails for this lab.** In the working paper's own table, the long leg is worth nothing (−0.02% a month, t −0.13) once leveraged and inverse funds are set apart.
- **Leveraged-ETF rebalancing is over by the next open and has weakened.** It is also close to cards the lab has already rejected.

## Graveyard check

| Item | Registry cards that touch it | Status |
|---|---|---|
| A. Closed-end funds: January and discounts | None. Memory search for "closed-end", "tax-loss" and "municipal" returned nothing | New |
| B. Leveraged-ETF rebalancing | L12 and L11 (SPY in the last half hour after a large fall or rise); H002 (SPY overnight after a down day); H030 (EFA overnight after a SPY fall); H008, H019 (buying SPY after falls) | All REJECTED |
| C. ETF-flow reversal | None directly. A sector-ETF flow-reversal sleeve sat inside H043 | H043 REJECTED |

Earlier notes already hold: Starks-Yong-Zheng (abstract, 11-29), Tuzun 2013 (11-29), Brown-Davies-Ringgenberg (abstract, 12-11, item E2) and Davies 2022 (12-11, item E3). Below is only what is new.

## How to read this file

- **Full text** = I read the text of the PDF, or the parts of it cited here, tables included. **Abstract only** = a journal, IDEAS or EconPapers page.
- **(search summary)** = seen only in a search engine's summary. **UNVERIFIED.**
- **PRACTITIONER** = news, blog or vendor page.
- **t from p** = my conversion of a published p-value (two-sided, normal). The papers print p-values there, not t.
- **My arithmetic** = simple sums on published numbers, not results.

---

## Summary table

| Idea | Who is forced to trade | Best published size | After publication | Net for a small account | Trades | Verdict | Reaches the bar? |
|---|---|---|---|---|---|---|---|
| A1. Own municipal closed-end funds in January | Individuals selling losers for tax | +3.05% in January against the other months, 2001-2019 (p 0.0015); +2.04% after controlling for the bond index (p 0.0003) | **Held: +3.40% (p 0.011) and +2.12% (p 0.0039) in 2007-2019** | Not published. About 2.5-3% a year (my arithmetic, assumed costs) | One cluster a year | **ALIVE** to 2019; no evidence after | **No**: too small and too few independent events |
| A2. Own the closed-end funds with the deepest or most unusual discounts | Individual sellers; arbitrage is costly | 18.2% a year long-short, gross, 1984-2011 | No rule-based size found. Proxy: CEFS beat PCEF by about 5.4 points a year, 2017-2026 | Not known; one unverified figure says about +1% a year long-only | Hundreds | **ALIVE in sample, unproven since** | **Possible but undocumented**; blocked by NAV data |
| B. Buy after leveraged-ETF selling into a weak close | Leveraged and inverse funds | 6.9 bp per 1% index move, average large stock (search summary) | Weakened over time | Below costs on most days | Many | **WEAKENED / CONTESTED** | **No** |
| C. Own the ETFs with the largest outflows | Authorized participants passing on flows | 1.1-2.0% a month long-short, gross, 2007-2016 | None found | Long leg about zero in unlevered funds | Monthly | **ALIVE long-short in one paper; DEAD for a long-only, unlevered use** | **No** |

---

## A1. January in municipal closed-end funds

**Mechanism.** Individuals hold most municipal closed-end funds. Late in the year they sell losers to book the tax loss. The fund has a fixed share count, so no arbitrageur can redeem shares, and the price can fall below NAV. The pressure lifts in January.

**A1a. Carrion, A. and J. Zhang (2024), "Tax-loss selling and the January effect revisited: Evidence from municipal bond closed-end funds and exchange-traded funds."** *Journal of Financial Research* 47(4):1207-1227, doi 10.1111/jfir.12384. Peer-reviewed. [IDEAS record](https://ideas.repec.org/a/bla/jfnres/v47y2024i4p1207-1227.html) opened. **Full text read of the [August 2021 working paper](https://bondcasebriefs.com/wp-content/uploads/2021/08/SSRN-id3907044.pdf)**; the printed version may differ in its numbers.
- **Data:** 512 municipal closed-end funds and 93 municipal ETFs, 1990-2019, from CRSP and Compustat. The sample is every fund that traded in the period. The paper does not discuss survivorship, but CRSP keeps dead funds.
- **Returns:** monthly, equal-weighted across funds, **excluding dividends**. No costs. No trading strategy is tested.
- **January against the other eleven months (Table 2; p-values are Newey-West):**

| Sample | Raw | p | t from p | After controlling for the municipal index | p | t from p |
|---|---|---|---|---|---|---|
| Closed-end funds 1990-2000 | +2.36% | 0.0059 | 2.8 | +2.07% | 0.0053 | 2.8 |
| Closed-end funds 2001-2019 | +3.05% | 0.0015 | 3.2 | +2.04% | 0.0003 | 3.6 |
| Closed-end funds 2007-2019 | **+3.40%** | 0.011 | 2.5 | **+2.12%** | 0.0039 | 2.9 |
| Municipal ETFs 2007-2019 | +0.79% | 0.0060 | 2.7 | +0.10% | 0.43 | 0.8 |

- **2007-2019 is after publication** of the original paper (December 2006), so the effect held out of sample.
- **December shows no reliable fall** (−0.05% in 2001-2019, p 0.93). A rule that shorts or avoids December has no support. The gain is only in owning January.
- **The mechanism has weakened even though the return has not.** Year-end volume no longer predicts a fund's January return in 2007-2019, and the link between past losses and year-end volume "drops dramatically". Funds with larger losses on holders' estimated cost still have larger January returns in every period.
- **ETFs do not show it** after the index is controlled for. The lab's bond ETFs are therefore no substitute.

**A1b. Starks, L. T., L. Yong and L. Zheng (2006), "Tax-Loss Selling and the January Effect."** *JF* 61(6):3049-3067. Peer-reviewed. [Working-paper PDF](https://www.bus.umich.edu/pdf/mitsui/workshopdocs/ZhengJanuaryEffect.pdf) opened and searched for sizes; not read whole. That version gives a January mean of +2.21% against −0.19% for the other months, significant at 5% in ten of eleven years. A1a says the published version puts the gap at 2.40%. Sample 1990-2000, 168 funds.

**Exact rule that follows from the papers:** buy an equal-weighted basket of municipal closed-end funds at the last close of December and sell at the last close of January. The papers do not test it as a trade. A ranked version (own the funds furthest below holders' estimated cost) follows from A1a's Table 6, but the paper gives a regression slope there, not a portfolio return.

**Costs.** I found no study of spreads in these funds. The average share price is $13.31, so one cent is about 0.08%. If a round trip costs 0.2% to 0.7% (**my assumption**), a single yearly trade keeps most of the 3%.

**Could it reach the bar?** **No, for three reasons.**
1. **Size.** The gain over a random month in the same funds is about 3% a year before costs. That is inside the 2-3% range the lab calls undetectable. Part of it (0.5% to 0.6%) is the bond market's own January.
2. **Count.** Ten funds over 20 years make 200 trades on paper, but all of them share the same January. The honest count is about 20 to 28 events, so it fails the spirit of the 60-trade rule, and the letter too if a basket counts as one trade.
3. **Freshness.** Every January from 1990 to 2019 is already in the published samples. Only 2020 to 2026 is unseen: seven events.

One fair point the other way: the published t-values are high for so few events, because municipal bond returns are quiet. The 5% rule of thumb may be too harsh for a one-month, low-volatility holding. That is a question for the lab's own power calculation, not something the papers settle.

**Verdict: ALIVE to 2019.** No study found for 2020 or later, when rates rose sharply and tax losses were large.

**State variables:** loss in the fund over the holder's period (stronger); a strong prior year (weaker, PRACTITIONER, search summary).

---

## A2. Discount reversion in closed-end funds through the year

**Mechanism.** The fund's price drifts below NAV when individual holders sell and nobody can redeem. Arbitrage needs a hedge, a short and patience. The discount narrows slowly.

**A2a. Patro, D., L. R. Piccotti and Y. Wu (2017), "Exploiting Closed-End Fund Discounts: A Systematic Examination of Alphas."** *Journal of Financial Research* 40(2):223-248, doi 10.1111/jfir.12122. Peer-reviewed. [IDEAS record](https://ideas.repec.org/a/bla/jfnres/v40y2017i2p223-248.html) opened (no abstract there). **Full text not read.** Numbers below come from two pages I opened, both PRACTITIONER summaries of the paper: [CXO Advisory](https://www.cxoadvisory.com/mutual-hedge-funds/enhanced-exploitation-of-closed-end-fund-discounts/) and [Hedge Fund Alpha](https://hedgefundalpha.com/strategies/closed-end-fund-discounts/).
- **Data:** 377 US closed-end funds, monthly prices and NAVs, August 1984 to December 2011.
- **Rule:** each month, predict each fund's next-month return from its own premium history (and, in the second model, recent changes in the premium). Buy the top fifth and short the bottom fifth. The plain version sorts on the current discount alone.
- **Size:** **18.2% a year** for the model against **14.9%** for the plain sort. **Long-short and before costs.** Sharpe 1.92. No t-statistic seen.
- **Speed:** discounts close at 8.6% a month, a half-life of about 7.7 months. Bond funds revert faster than stock funds.
- CXO warns of high turnover and data snooping (the look-back was optimised).
- **Long-only and net (search summary, UNVERIFIED, original page not identified):** long side in the mid-teens gross with a Sharpe below 1; turnover 582% a year for the complex model; with a 0.67% bid-ask spread, the plain model beats its benchmark by **about 1% a year** and the complex one trails it by about 1%. If that is right, the long-only net edge is far below the bar. The full paper would settle it.
- **My arithmetic:** 582% turnover at 0.67% is about 3.9% a year of cost.

**A2b. Reichert, C. and J. D. Timmons (1998), "Closed-End Investment Companies: Historic Returns and Investment Strategies."** *Financial Services Review* 7(2):83-93. Peer-reviewed. [PDF](https://openjournals.libs.uga.edu/fsr/article/download/3851/3298), main text and conclusions read.
- **This is the closest test to a small account:** long-only, at most five deep-discount funds, rebalanced once a year, costs of 0.5% or 1%.
- **Result: no excess return.** After tax and costs, no strategy beats the S&P 500 significantly even at 10%. Before both, two of four do, at 10% only. The comparison is with the S&P 500, not with random closed-end funds, and I did not extract the sample dates.
- It cites Pontiff (1994): round-trip costs of 8.25% to buy and 3.13% to short would be needed to erase the older long-short profits (search summary, UNVERIFIED).

**A2c. Malkiel, B. G. and Y. Xu (2005), "The Persistence and Predictability of Closed-End Fund Discounts."** Working paper. [PDF](https://personal.utdallas.edu/~yexiaoxu/CFDDP.pdf), first sections read.
- 59 US equity funds, weekly, 1993-2002. The average discount predicts the next week's fund return with an R² of 2.45%. The authors call the predictability weak and tie it to how persistent discounts are.
- The data drop each fund's first six months and its last six before it opens up, and need three years of life. That is a survivorship filter.

**A2d. The only number after publication: two funds of closed-end funds. PRACTITIONER.** [24/7 Wall St. via Webull](https://www.webull.com/news/16031415090832384), opened.
- **CEFS** (Saba, picks funds by discount) returned **170.42%** from 13 June 2017 to 1 December 2026, dividends included. **PCEF** (an index of closed-end funds) returned **68.64%**.
- **My arithmetic:** 11.1% against 5.7% a year, a gap of about **5.4 points**, after fees of 2.61% and 2.71% (these include the held funds' own costs).
- Over five years to 2 December 2026 the gap is 12.7% against 4.2% a year (my arithmetic).
- **Why this is not proof:** it is one fund, and one that survived. It hedges with futures and has a bank credit line. Its manager is known as an activist that pushes funds to close their discounts, which a small account cannot copy (the activism point is from a search summary). The funds hold different asset mixes. The article gives no tracking error, so no t can be computed.

**A2e. Activism.** The Investment Company Institute argues that discounts return to about their old level within a year or so of an activist attack (search summary, UNVERIFIED; it represents the funds, so it has a stake).

**Could it reach the bar?** **Not shown, but it is the only one of the four ideas that might.** Trades are plentiful (hundreds). The gross published size is large enough. Against it: it is old, it is long-short, the only small-account test found nothing, and the one net long-only figure I saw is about 1%. CEFS shows that professional selection has paid since 2017, not that a mechanical rule did.

**Verdict: ALIVE in sample (to 2011); size since then unknown.**

**State variables:** bond funds revert faster; international funds revert more; costly-to-hedge portfolios carry larger gaps; crises widen all discounts together, so the long side carries a market-wide discount risk.

---

## B. Leveraged and inverse ETF rebalancing into the close

**Mechanism.** These funds must buy after up days and sell after down days, near the close, to hold their daily leverage. Whoever takes the other side should earn a reversal.

**B1. Barbon, A., H. Beckmeyer, A. Buraschi and M. Moerke (2021, revised 2022), "Liquidity Provision to Leveraged ETFs and Equity Options Rebalancing Flows."** SFI Working Paper 22-40. Not known to be peer-reviewed. [SFI page](https://www.sfi.ch/en/publications/n-22-40-liquidity-provision-to-leveraged-etfs-and-equity-options-rebalancing-flows-evidence-from-end-of-day-stock-prices) and [St. Gallen page](https://alexandria.unisg.ch/publications/264338) opened. **Abstract only**; the PDF did not load.
- The pressure **reverses at the next day's open**.
- The options effect lasts through the sample, while **the leveraged-ETF effect has weakened**, because more traders now supply liquidity to it.
- No basis-point size, sample dates or t seen.

**B2. Ivanov, I. T. and S. L. Lenkey (2018), "Do leveraged ETFs really amplify late-day returns and volatility?"** *Journal of Financial Markets* 41:36-56, doi 10.1016/j.finmar.2018.09.001. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:finmar:v:41:y:2018:i:c:p:36-56) opened. **Abstract only.**
- US equity ETFs, 2006-2014. Investors' flows run against the rebalancing need. After allowing for them, the effect on late-day returns is "economically insignificant".

**B3. Tuzun (2013).** Already in the 11-29 note. New: a 1% index rise lifts the average large stock by **6.9 bp** through this channel (search summary, UNVERIFIED).

**What follows the next day.** I found **no paper that measures a next-day (open-to-close or longer) return** after heavy rebalancing. The one statement available is that it is gone at the open.

**Could it reach the bar?** **No.** The trade would be: buy SPY at the close after a large fall, sell at the next open. My arithmetic: a 3% fall at 6.9 bp per 1% is about 21 bp, if all of it reversed. Even ten such days a year would give about 2% before costs. The same trade is close to H002, which is REJECTED. The half that happens inside the last half hour needs intraday bars and is close to L12, also REJECTED.

**Verdict: WEAKENED, and CONTESTED on whether it was ever large.**

---

## C. ETF flows and later reversal

**C1. Brown, D. C., S. W. Davies and M. C. Ringgenberg (2021), "ETF Arbitrage, Non-Fundamental Demand, and Return Predictability."** *Review of Finance* 25(4):937-972. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:oup:revfin:v:25:y:2021:i:4:p:937-972.) opened. **New in this note: read the ETF-level sections and tables of the [2017 working paper](http://www.aeaweb.org/conference/2018/preliminary/paper/HGzHsdRe).** The printed numbers may differ.
- **Data:** daily shares outstanding from Bloomberg, January 2007 to December 2016. 2,196 US ETFs, **including leveraged and inverse funds**. Main sample: funds above $50 million.
- **Rule:** each month, rank ETFs by last month's percentage change in shares outstanding. Buy the tenth with the largest redemptions, short the tenth with the largest creations, hold one month.
- **Long-short, gross, a month:** 0.83% (value-weighted, t 2.04) to 1.99% (equal-weighted, "mature" funds, t 4.01).
- **Later half weaker:** 18.7% a year in 2012-2016 against 26.1% in 2007-2011.

**Two findings decide it for this lab:**
1. **The profit is in the short leg.** Four-factor alpha of the long tenth in the $50 million sample is 0.07% (equal-weighted) to 0.17% (value-weighted) a month, against −0.99% to −0.69% for the short tenth. So long-only is about 1% to 2% a year gross (my arithmetic). The paper gives no t for each leg.
2. **What is left comes from leveraged and inverse funds.** With those set apart (Table 7), the long tenth's edge in ordinary funds is **−0.02% a month (t −0.13)**. The authors put the whole long-short gap in unlevered funds at about 19 bp a month, 2.3% a year.

**C2. Xu, L., X. Yin and J. Zhao (2018, revised 2021), SSRN 3221852.** Working paper; the summary page does not give its title. Read through [Quantpedia](https://quantpedia.com/how-to-use-etf-flows-to-predict-subsequent-daily-etf-performance/) (PRACTITIONER). **Paper not opened.**
- January 2012 to December 2016, daily. "Unexpected" flow **positively** predicts the next day's return: 14.0% a year long-short, net of spread and creation costs, t 3.40.
- So the sign at one day is the **opposite** of C1's at one month. A daily "buy the outflow" rule would be on the wrong side.

**After publication:** nothing found for either paper after 2016.

**Could it reach the bar?** **No.** The lab cannot short and does not use leveraged funds, and the part it could trade is about zero.

**Verdict: ALIVE long-short in one paper. DEAD as a prior for a long-only, unlevered trader.** This replaces the plain "ALIVE in one paper" of the 12-11 note (E2) for the lab's use.

---

## Data each idea would need

None of the closed-end fund data is in `data/cache`. All of it needs the owner's permission.

| Need | For | Source | Cost | Terms on automated use | Dead funds |
|---|---|---|---|---|---|
| Daily prices and dividends of closed-end funds | A1; the price half of A2 | **Sharadar fund prices**: ETFs and closed-end funds from December 1997 ([docs](https://www.sharadar.com/docs/funds), [prices](https://www.sharadar.com/pricing), opened) | $299 a year or $39 a month, full history. This is the same "Prices" plan the 12-13 data note picked for stocks | Personal-use licence. The 12-13 data note records that a hosted AI may see only limited excerpts. I did not re-read the licence today | **Yes**, the docs say active and delisted |
| Same | A1 | Yahoo through yfinance | Free | "For personal use only" per yfinance (lab's `DATA_SOURCES.md`); the 12-13 data note records that Yahoo bans automated collection | **Mostly no.** Many municipal funds have merged, so this would bias the test |
| Municipal bond index or fund | A1 control | An ETF such as MUB (from September 2007) from either source above | As above | As above | Not needed |
| **Daily or monthly NAV history** | **A2** | **No free source found with clear terms and dead funds** | — | — | — |
| | | CEFConnect: its terms page blocked the request, so terms are **unknown** | Free to view | Unknown; it refuses automated visits | Unknown |
| | | [CEFData](https://cefdata.com/data-page) (opened): price and NAV series "back to 1990 where available", CSV or API | Paid; prices are in a PDF I did not open | Not seen | **The page does not say** |
| | | Compustat through WRDS (search summary): monthly price and NAV | Free to Berkeley academics | The 12-13 data note records that WRDS bans its data in generative AI | Not checked |
| | | SEC [closed-end fund list](https://catalog.data.gov/dataset/closed-end-fund-information) (opened): names and filing identifiers, 2012-2026 | Free, public | Public data; no bar seen on the page | Lists active filers each year, so **dead funds can be identified**. No NAV mentioned |
| Daily shares outstanding, including dead ETFs | C | Bloomberg in the paper; no free archive checked | — | — | — |

**Which part is free today:** nothing complete. Idea B could be read off SPY's daily opens and closes in the cache, but it repeats rejected cards.

## Conflicts in the evidence

- **January:** the return grew after 2000, yet the year-end selling meant to cause it shrank. Either the selling is now spread over the year or something else pays part of the return.
- **Discounts:** large gross long-short profits (Patro and others) against no net long-only profit in a simple yearly rule (Reichert and Timmons).
- **ETF flows:** reversal at one month (Brown and others) against continuation at one day (Xu and others).
- **Leveraged ETFs:** real but shrinking pressure (Barbon and others) against no meaningful effect once flows are counted (Ivanov and Lenkey).

## What I could not check

- The full text of Patro, Piccotti and Wu (2017). Its long-only, net and by-period tables matter most for A2.
- Any January since 2019, or any discount rule since 2011.
- Bid-ask spreads of closed-end funds. The only figure seen (0.67%) is UNVERIFIED.
- The CEFConnect and CEFData terms.
- The Barbon and others PDF, and Lenkey's 2024 survey of leveraged-ETF studies (the page refused the request). A search summary says the survey finds significant late-day links but does not support policymakers' concerns.
- Opened but not used: Lochstoer and Tetlock (February 2023), "Model-Free Mispricing Factors". It uses closed-end fund premiums to predict stock markets, a different question.
