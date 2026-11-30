# Literature map: night and day in single large US stocks (overnight versus intraday returns)

_Compiled 2026-11-29 by the literature scout for league 4, question B ("Night and day"). Scope: single US stocks, mainly large ones. It covers how a stock's return splits between the night (previous close to open) and the day (open to close); how persistent each part is; momentum at night and reversal by day; the "tug of war" between people who trade at the open and people who trade in the day; whether overnight gaps reverse; and rules that hold chosen stocks only at night or only by day. It does not repeat what earlier notes cover: the index and futures overnight drift, the NightShares funds and the E-mini 2-3 a.m. window (2026-11-21 calendar note, entry 1); same-half-hour periodicity and the end-of-day reversal (2026-11-21 intraday note, entries 4 and 10a; 2026-11-28 half-hour note); gap rules on funds and futures (2026-11-28 rules note, 2d); earnings gaps and stocks-in-play (2026-11-28 scanning note, topics 1 and 4). Where I found newer evidence on those, I say so in one line. I did not open anything in `research/reports/` or `research/audits/`, and I read no price file._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. Each entry says how deep I read: **full text**, **abstract**, **slides**, or **(secondary)** for a summary site such as CXO Advisory that I opened instead of the paper.
- **PDFs do not render in this app.** Early in the session I read several public PDFs through a public text-extraction service (r.jina.ai). Those reads are marked **full text (extracted)**. The text went through an automated reader, so every number should be re-checked against the PDF before a card cites it. When the session's web-search budget ran out, I stopped using that service. After that I only fetched pages I had already found, directly.
- **The web-search budget ran out before I finished.** I could not search for: research on the new 24-hour and overnight trading sessions (2023-2026), the exact auction order cutoffs, any single-stock overnight fund, or an open copy of Akbas et al. These are listed under "Gaps" at the end.
- Labels for anything that is not peer-reviewed: **WORKING PAPER** for an academic draft or preprint, and **PRACTITIONER** for a blog, firm note or practitioner summary. Neither has passed peer review. **UNVERIFIED** means I could not open a page confirming it. **(snippet)** means a search-engine excerpt only.
- Every number is evidence tier **T1** (published evidence) or weaker (marked). None is the lab's own result. All returns are **gross** (before costs) unless stated.
- "(my arithmetic)" marks my own conversions: monthly to per night or per day by dividing by 21, weekly by 5, yearly by 252. I ignore compounding.
- **Terms.** *Night* (overnight return) = previous close to today's open. *Day* (intraday return) = today's open to today's close. These match `research/CONVENTIONS.md` (night[t], day[t]). A *decile* is one tenth of the stocks after sorting. A *long-short* or *10-1* portfolio buys the top decile and sells the bottom one; its return is a spread, not something a long-only account earns. *Value-weighted* means weighted by market size. *Alpha* is the return left after a factor model. A *t-statistic* above about 2 means the average is unlikely to be luck. *VWAP* is the volume-weighted average price. A *midquote* is the midpoint of the bid and the ask. *MOC* and *MOO* are market-on-close and market-on-open orders, which fill in the closing and opening *auctions* (the single-price crosses that set the official close and open). A *clientele* is a group of investors with a shared habit, here a habit of when they trade.

## What this means for league 4

These are facts about the evidence, costs and data, ranked by the evidence that an effect is still there in large US stocks. They are not recommendations, and no number here comes from the lab's data.

**Five facts first.**

1. **The solid single-stock fact is persistence inside each half, with a reversal across halves.** Stocks that earned high overnight returns keep earning high overnight returns for weeks to years, and they give much of it back during the day. Intraday returns behave the same way. Close-to-close returns show little of this: in Aboody et al., next week's overnight spread is 1.76 percentage points but the close-to-close spread is 0.26; in Glasserman et al., the year-to-year close-to-close correlation is -0.04. **Only a rule that holds a stock in one half of the session can use it.**
2. **It is smaller in the biggest stocks, and the newest large-stock evidence is weaker.** The weekly overnight spread is 1.32 points in the largest size decile against 2.50 in the smallest (Aboody). The tug-of-war signal earns 0.43% a month in the biggest stocks against 0.97% in the smallest (Akbas, secondary). After about 2011-2014, two non-peer-reviewed sources find less in S&P 500 stocks. The same-day reversal of the night was absent in 2011-2017 (Branch and Ma, WORKING PAPER, secondary). A night-only S&P 500 long-short "would not have made any money in the last 8 years" at 1 bp per trade (Elm, PRACTITIONER, written June 2022). The academic samples end in 2013 (Lou-Polk-Skouras, Aboody), 2014 (Lachance's working version), 2017 (Akbas), or 2021-2022 (Glasserman, Wang, Bahcivan). **None isolates 2016 onward in large stocks.**
3. **How "the open" is measured moves much of the effect.** With midquote opens, the Lou-Polk-Skouras overnight spread falls from 3.47% to 1.88% a month. With a first-half-hour VWAP as the open, overnight returns come out lowest (Bogousslavsky's thesis). Abnormal overnight returns of the high-bias stocks fade within about 45 minutes of the open (Lachance, secondary). A rule that *sells* in the opening auction collects the high open. A rule that *buys* there pays it: Berkman et al.'s "hidden cost of buying at the open".
4. **Auction-to-auction holds pay no spread, but the signal must be known before the auction.** A night hold (buy in the closing auction, sell in the opening auction) or a day hold (the reverse) is two auction trades. That is about 2 bp per hold at 1 bp a side, or 3 bp at the funds' 1.5 bp convention. Elm notes that auction trades do not cross the spread. Lachance's 2014 broker costs for MOO and MOC orders were 0.015% to 0.031% per round trip (secondary). The decision must use data from before the auction's order cutoff. A gap is not known before the opening auction, so a rule that buys on the gap must enter in continuous trading after the open, when spreads are widest (2026-11-28 scanning note, topic 6).
5. **The mechanism is a clientele story, with a stated reason why it persists.**
   - Individuals and attention-driven retail trade at and just after the open. Small trades cluster near the open (Lou-Polk-Skouras, 1993-2000). Robinhood users react to overnight moves, mostly within about an hour (Ardia et al.).
   - Institutions trade during the day and at the close. Institutional ownership rises with intraday returns, not overnight ones (Lou-Polk-Skouras). The closing auction's share of volume rose from 3.1% in 2010 to 7.5% in 2018 (Bogousslavsky-Muravyev).
   - Arbitrageurs cut positions before the close, because margin requirements are higher overnight and lending fees are charged only on overnight positions (Bogousslavsky 2021).
   - Trading two auctions every day costs money, which limits arbitrage (Elm, PRACTITIONER).

**Candidates, ranked by evidence.** "Edge" means the gross return of the long leg over the average stock in the same half. The lab's twin holds random top-200 stocks in the same half, so this is the number that has to beat the twin. "Cost" is per hold at 1 bp a side.

1. **Night-only hold of recent overnight winners.** Buy in the closing auction the large stocks with the highest recent dividend-adjusted overnight returns. Sell them in the next opening auction. *Who pays:* buyers at the open (retail, attention-driven) pay the overnight holder who sells to them in the opening auction.
   - *For:* Lou-Polk-Skouras 2019 (JFE): one-month sort, 1993-2013, value-weighted, microcaps excluded. The overnight spread is 3.47% a month (t = 16.6), and it survives midquote opens (1.88%, t = 8.8). Aboody et al. 2018 (JFQA): weekly sort, 1992-2013, largest size decile 1.32 points a week (t = 23.5). Lachance 2023 (RFE): stocks with a significant positive "overnight bias", held overnight with MOO and MOC orders, are net positive with 2014 costs for 1995-2014 (secondary). Glasserman et al. (WORKING PAPER): S&P 500 members, overnight-to-overnight correlation 0.29 from one year to the next, 2000-2021.
   - *Against or newest:* Elm (PRACTITIONER): an S&P 500 night-only long-short on a two-year signal made nothing at 1 bp per trade over the eight years to mid-2022. The effect shrinks with size. Glasserman: much of the overnight-minus-intraday gap is explained by news exposure.
   - *Edge per night:* about 3.6 to 13 bp in sample (my arithmetic, details in topic 2). It is probably near the 2 bp cost since about 2014 (my reading of Elm).
   - *Lab data:* fully measurable from daily bars with the dividend factor, plus minute bars.
   - *Verdict:* **WEAKENED.**
   - *Variants the papers themselves use:* the formation window (one week, one month, one year, two years); a significance test per stock (Lachance) instead of a decile; 12-month momentum as the selector, since momentum's profit is earned at night (topic 3).
2. **Day-only hold of recent intraday winners.** Buy in the opening auction the stocks with the highest recent intraday returns. Sell in the closing auction. *Who pays:* the daytime clientele's demand persists, and daytime arbitrage is cheaper than overnight arbitrage.
   - *For:* Lou-Polk-Skouras 2019: intraday spread 2.19% a month (t = 6.7), and 1.35% (t = 4.9) with midquote opens. Glasserman: intraday-to-intraday correlation 0.19 from one year to the next, 2000-2021. Bogousslavsky 2021 (JFE): a mispricing factor earns its return during the day, and the pattern is stronger in the second half of the sample (which ended in 2015 in the working version).
   - *Against:* no trading test after 2013 found. A buyer at the open pays the hidden cost in high-attention names (Berkman). For mispricing-type longs, the last half-hour and the night are weak (Bogousslavsky).
   - *Edge per day:* about 3 to 5 bp (my arithmetic, assuming the long and short legs are equal). *Cost:* 2 bp.
   - *Verdict:* **ALIVE in sample, untested after 2013.**
3. **Night and day by speculative traits.** High-beta and high-volatility stocks rise at night and fall by day; low-beta and low-volatility stocks do the reverse.
   - *For:* Hendershott-Livdan-Rösch 2020 (JFE; numbers from the 2018 draft), 1990-2014: value-weighted slope +0.064% per unit of beta at night (t = 7.8) and -0.079% by day (t = -5.6). Bogousslavsky's thesis (1986-2015): high idiosyncratic-volatility stocks earn +3.45 bp a night.
   - *Against:* much of this is the market's own night premium multiplied by beta (my reading; Hendershott et al. say the CAPM, the model where return is proportional to beta, holds at night). The market's night premium weakened after 2020 at index level (2026-11-21 calendar note). No stock-level test after 2016 was found.
   - *Edge:* about 3 bp a night for beta 1.5 against beta 1.0 (my arithmetic; the units in the draft are partly unclear).
   - *Verdict:* **WEAKENED.**
4. **Multi-day rebound after a large overnight drop.** *Who pays:* overreaction at the open is corrected by daytime arbitrageurs, and Robinhood users buy big overnight losers within the first hour.
   - *For:* Bahcivan, Dam and Gonenc (WORKING PAPER, CRSP 1992-2021): overnight jumps reverse over 1 to 5 days, more for drops than rises, and more in low-volatility (cheaper to arbitrage) stocks. Ardia et al. 2025 document the contrarian retail flow, with more of it in larger firms.
   - *Against:* the same-day reversal is absent in S&P 500 stocks for 2011-2017 (Branch and Ma, secondary). Index gaps continue on the gap day (Plastun et al., index level). Night moves carry much of the news (Glasserman; Barardehi et al.), and the lab cannot see news.
   - *Edge:* no basis-point figure for large stocks in anything I opened. *Cost:* above 2 bp, because the entry comes after the open and pays the spread.
   - *Verdict:* **CONTESTED.**
5. **Monthly tug-of-war intensity (Akbas et al.).** Stocks with unusually many "up at night, down by day" days in a month earn more over the next months.
   - *For:* JFE 2022, sample 1993-2017. A 2024 G7 study confirms it for the US and Canada.
   - *Against:* it fails in France, Germany, Italy, the UK, Japan and China. It is weakest in the biggest stocks (0.43% a month long-short, secondary). It is a hold of about one month, longer than league 4's ten-session limit, with about one round trip a month.
   - *Verdict:* **ALIVE in the US** (weak in large stocks). It is listed last because it does not fit a daily choice of which stocks to hold at night or by day.

---

## Per-topic entries

### 1. The basic split: how much of a large stock's return comes at night?

- **Canonical and newer papers (opened):**
  - Lou, Polk, Skouras (2019), "A tug of war: Overnight versus intraday expected returns", *Journal of Financial Economics* 134(1):192-213, doi 10.1016/j.jfineco.2019.03.011. Peer-reviewed. [LSE record](https://researchonline.lse.ac.uk/id/eprint/87481); accepted version [LSE PDF](https://personal.lse.ac.uk/polk/research/TugOfWar.pdf), **full text (extracted)**.
  - Berkman, Koch, Tuttle, Zhang (2012), "Paying Attention: Overnight Returns and the Hidden Cost of Buying at the Open", *JFQA* 47(4):715-741, doi 10.1017/S0022109012000270. Peer-reviewed. [Cambridge page](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/paying-attention-overnight-returns-and-the-hidden-cost-of-buying-at-the-open/F9AAD159B512C651F09D5D52011D88E0), **abstract**. Numbers from [CXO's summary of the June 2010 version](https://www.cxoadvisory.com/calendar-effects/the-lure-of-trading-at-the-open/) **(secondary)**. The Kansas repository PDF returned 403.
  - Glasserman, Krstovski, Laliberte, Mamaysky (July 2025), "Does Overnight News Explain Overnight Returns?", [arXiv 2507.04481](https://arxiv.org/html/2507.04481v1). **WORKING PAPER**, **full text** (HTML).
  - Bogousslavsky (2021), "The cross-section of intraday and overnight returns", *JFE* 141(1):172-194, doi 10.1016/j.jfineco.2020.07.020. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v141y2021i1p172-194.html), **abstract**. Numbers are from the chapter of the same name in his 2017 [EPFL thesis](https://infoscience.epfl.ch/record/229415/files/EPFL_TH7785.pdf?version=1), **full text (extracted)**. The published numbers may differ.
  - Lachance (2023), "Night trading: Lower risk but higher returns?", *Review of Financial Economics* 41(4):347-363, doi 10.1002/rfe.1180. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/wly/revfec/v41y2023i4p347-363.html), **abstract**. Numbers from [CXO's summary of the July 2015 version](https://cxoadvisory.com/calendar-effects/overnight-momentum-informed-overnight-trading) **(secondary)**. Wiley returned 403.
  - Branch, Ma (Aug 2018), "Overnight Return, the Invisible Hand Behind The Intraday Return? A Retrospective", SSRN 3259614 (doi 10.2139/ssrn.3259614, confirmed through the Semantic Scholar API). **WORKING PAPER.** Numbers from the [CXO summary](https://www.cxoadvisory.com/?p=31761) **(secondary)**. The original Branch-Ma paper is said to be in the *Journal of Applied Finance* 22(2), 2012 (snippet; UNVERIFIED; Semantic Scholar dates it 2015).
  - Index-level context only:
    - Kelly, Clark (2011), *Journal of Asset Management* 12(2):132-145, [IDEAS](https://ideas.repec.org/a/pal/assmgt/v12y2011i2d10.1057_jam.2011.2.html), **abstract**. It covers index ETFs, not single stocks.
    - Cliff, Cooper, Gulen (2008), "Return Differences Between Trading and Non-Trading Hours: Like Night and Day", SSRN 1004081: **UNVERIFIED** (the id comes from a bibliography; I did not open it).
    - Knuteson, [arXiv 2010.01727](https://arxiv.org/abs/2010.01727) (2020) and [arXiv 2107.12516](https://arxiv.org/abs/2107.12516) (2021): **WORKING PAPER** preprints, **abstracts**. He calls the pattern "strikingly suspicious" and argues that no innocent explanation fits. The 2026-11-21 calendar note records that others dispute this.
  - **PRACTITIONER:** "Dr. Sami" (DRT Research), "What Really Happens to Stocks Overnight", [Substack, 29 Oct 2026](https://drradiancetrades.substack.com/p/overnight-returns-vs-buy-and-hold). **Full post.**
- **Mechanism claimed:**
  - The night carries news and risk (Glasserman; Barardehi et al. treat night returns as mostly news).
  - Retail buying at the open pushes opening prices up, so the night looks good and the day looks bad (Berkman; Elm in topic 6).
  - Institutions trade in the day (Lou-Polk-Skouras).
- **Sample and size:**
  - **Lou-Polk-Skouras, 1993-2013.** The market's excess return is 0.55% a month at night and 0.38% by day. For a value-weighted portfolio of the top 1% of NYSE stocks, "essentially all of their risk premium is earned overnight."
  - **Berkman, 3,000 largest US stocks, 1996-2008 (secondary).** About +0.1% a night and about -0.07% a day.
  - **Lachance, 1995-2014 (secondary).** 6.84% a year at night against 3.72% by day. The night is less volatile than the day for 98% of stocks.
  - **Glasserman, S&P 500 members, 2000-2022, equal-weighted.** Night minus day averages 2.75 bp a day ("roughly 7.2% per year"). For stocks *not* picked by their news model (Table 3, 2001-2022), the night earns 3.4 bp and the day 2.0 bp. The difference, 1.4 bp, is not significant.
  - **Branch and Ma, broad US sample, 2011-2017 (secondary).** Average night +0.044%, average day -0.018%.
  - **Bogousslavsky's thesis, Table 3.7, large stocks, bp a day, with a first-half-hour VWAP open:**
    - 1986-1992: night 0.69, day 6.12.
    - 1993-2004: night 3.25, day 1.59.
    - 2005-2015: night 2.02, day 1.45.
    - The text says overnight returns are "lowest using VWAP". For large stocks in 1993-2004, first-trade and midquote opens give *negative* day returns, while VWAP gives positive ones.
- **Results in large stocks:** as above. With a VWAP open, the split in large stocks for 2005-2015 is nearly even (thesis).
- **After publication and since 2016:**
  - Glasserman: a characteristics-adjusted intraday-minus-overnight coefficient of -3.6 bp a day (SE 1.7) for 2001-2022, but -3.1 (SE 2.0) and not significant for 2011-2022.
  - Dr. Sami (PRACTITIONER): ten mega caps from 2016 to Oct 2026, Yahoo adjusted prices. All ten had positive nights, and the average night gained about 9.7 bp before costs (my arithmetic from $0.97 per $1,000). The split differs a lot by stock. Apple earned 27.0% a year by day and 0.8% at night. Amazon earned -4.6% by day and 26.3% at night. SPY earned 9.5% a year at night against 14.9% held. At 0.01% a side, overnight-only beat buy-and-hold in none of the ten over the full period. The test picks today's mega caps (survivorship bias) and is not a twin test.
- **Verdict: WEAKENED** as an average gap in large stocks. On average the night still beats the day, but the gap is small. It depends on how the open is measured, it is not significant in 2011-2022 after characteristics, and since 2016 it differs by stock.
- **State variables:** the definition of the open; retail attention (Berkman); news (Glasserman).
- **Lab data:** both halves are measurable from daily opens and closes with the dividend factor, and from minute bars (the 9:30 print, or a 9:30-10:00 VWAP from the minute VWAP and volume fields). See "Measurement notes" for dividends and splits.
- **Edge against cost:** holding *all* large stocks at night is owning stocks, not choosing them. The twin holds stocks in the same half, so the average split gives no edge over the twin. Against cash, the night was worth about 3 to 4 bp gross (Glasserman's 3.4 bp; Branch and Ma's 4.4 bp), against 2 bp of auction costs (my arithmetic).

### 2. Persistence of each half, and the reversal across halves (the core cross-sectional fact)

- **Papers (opened):**
  - Lou-Polk-Skouras (2019), **full text (extracted)**, plus the [March 2015 working version](http://www.econ.yale.edu/~shiller/behfin/2015-04-11/lou_polk_skouras.pdf), **full text (extracted)**.
  - Aboody, Even-Tov, Lehavy, Trueman (2018), "Overnight Returns and Firm-Specific Investor Sentiment", *JFQA* 53(2):485-505, doi 10.1017/S0022109017000989. Peer-reviewed. [Author-hosted PDF at UCLA Anderson](https://anderson-review.ucla.edu/wp-content/uploads/2021/03/Aboody-et-al_overnight_returns_and_firmspecific_investor_sentiment_JFQA2018.pdf), **full text (extracted)**.
  - Lachance (2023), as in topic 1. Kinlay (June 2024), "[Night Trading: Higher Returns with Lower Risk](https://jonathankinlay.com/wp-content/uploads/Night-Trading-Higher-Returns-with-Lower-Risk.pdf)", a **PRACTITIONER** summary of the published version, **full text (extracted)**.
  - Glasserman et al. (2025), Table 1, **full text**.
  - Wang (2026), "Decoding Momentum Spillover Effects", *JFQA* 61(5):2169-2204, doi 10.1017/S002210902510238X. Peer-reviewed. [Cambridge reader](https://www.cambridge.org/core/product/EB6BE5A096753108881E1514E54035DF/core-reader), **full text, first 40% read**.
  - Bahcivan, Dam, Gonenc (Jan 2023), "Investor Overreaction and Overnight Price Jumps in US Stock Markets", [EFMA 2023 paper](http://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2023-UK/papers/EFMA%202023_stage-4455_question-Full%20Paper_id-332.pdf). **WORKING PAPER**, **full text (extracted)**.
  - Haghani, Ragulin, Dewey (Elm Wealth), "Night Moves: Is the Overnight Drift the Grandmother of All Market Anomalies?", dated June 20, 2022, [PDF](https://elmwealth.com/wp-content/uploads/2026/04/Elm-Night-Moves-Overnight-Drift.pdf). **PRACTITIONER**, **full text (extracted)**.
- **Mechanism claimed:**
  - Clienteles have persistent habits of when they trade, and the halves pull against each other (Lou-Polk-Skouras).
  - The share demand of sentiment-driven investors persists (Aboody).
  - Some stocks carry a persistent "overnight bias" (Lachance).
  - Stocks differ in their exposure to overnight news (Glasserman).
  - Retail trading distorts opening prices, and professionals correct slowly during the day (Wang).
- **Exact definitions in the sources:**
  - **Lou-Polk-Skouras.** Open = TAQ VWAP from 9:30 to 10:00 (observations with under 1,000 shares in that half-hour are dropped). Day = close/open - 1. Night is imputed so that (1 + night)(1 + day) = 1 + the CRSP close-to-close return; so dividends, splits and other corporate events land in the night. Stocks under $5 and in the bottom NYSE size quintile are excluded. Each month, sort on the past month's cumulative night (or day) return.
  - **Aboody.** Night = (open - previous close)/previous close, from CRSP prices adjusted for splits and cash dividends. Each week, sort on the average daily night return. Stocks must be above $5 and $10M in market value.
  - **Lachance (secondary).** Each month, each stock's "overnight bias parameter" is estimated by regressing its night returns on its past-year total returns. The "overnight bias group" holds the stocks whose bias is significantly positive, about a fifth of stocks. Kinlay's summary describes the parameter as the intercept of night returns on full-day returns, so the two summaries differ slightly.
  - **Elm.** S&P 500 stocks, ranked on their past two-year night-minus-day return. Hold the top 20% and short the bottom 20%, at night only.
- **Sample and size:**
  - **Lou-Polk-Skouras, 1993-2013, value-weighted, one-month sort on the night** (all figures a month):
    - The 10-1 night spread is 3.47% (t = 16.6). The three-factor night alpha is also 3.47% (t = 16.8).
    - The same portfolio's day alpha is -3.02% (t = -9.7).
    - Winner decile: night excess return +1.96% (t = 8.2). Loser decile: -1.51% (t = -7.8).
    - With a midquote open: night alpha 1.88% (t = 8.8), day alpha -1.43% (t = -7.1).
    - The persistence lasts up to five years (Figure 2).
    - Footnote 2: results hold under other open and close definitions and when small caps are excluded.
  - **Lou-Polk-Skouras, one-month sort on the day:**
    - The 10-1 day spread is 2.19% (t = 6.7). The three-factor day alpha is 2.41% (t = 7.7).
    - The same portfolio's night alpha is -1.77% (t = -7.9).
    - With a midquote open: day alpha 1.35% (t = 4.9), night alpha -0.85% (t = -3.3).
  - **Lou-Polk-Skouras, nine non-US markets:** night continuation 2.31% a month (t = 6.9), day continuation 2.80% (t = 6.2).
  - **Aboody, 1992-2013, weekly sort, top-minus-bottom decile of next week's night return** (in percentage points):
    - Week +1: 1.76 (t = 46.0). Week +2: 1.48. Week +3: 1.33. Week +4: 1.21.
    - Decile 10 averages +0.86% and decile 1 averages -0.90% in week +1.
    - Close-to-close: only 0.26 points in week +1.
    - By size: 2.50 in the smallest decile, **1.32 (t = 23.5) in the largest**.
    - By institutional ownership: 2.36 in the lowest quartile, 1.07 in the highest.
    - A bid-ask check gave "very similar" untabulated results.
    - Over the longer run, December's night winners underperform the losers by 0.62% a month over the next 12 months (7.4 points a year, t = 3.54).
  - **Lachance, 1995-2014, value-weighted (secondary):**
    - The overnight bias group earned 25.9% a year at night, against 10.0% for the full-day market.
    - Four-factor alpha 20.1%, beta 0.31.
    - Gross alpha was positive in each of the 20 years.
    - The prior month's top bias decile: +40.4% a year at night, -22.1% by day.
  - **Glasserman, S&P 500, 2000-2021, year-to-year correlations:** night to night 0.29, day to day 0.19, night to day -0.26, day to night -0.27, close to close -0.04.
  - **Elm (PRACTITIONER):** S&P 500, night-only long-short, from 1995: about 38% a year gross, unlevered, with t "about 17".
- **Results in large stocks:**
  - Aboody: present in the largest size decile, at about three-quarters of the full-sample spread.
  - Lou-Polk-Skouras: robust to dropping small caps (footnote 2).
  - Elm: present in S&P 500 stocks gross.
  - Glasserman: S&P 500 members.
- **After publication and since 2016:**
  - **Elm (PRACTITIONER, to mid-2022):** "At 1 basis point per trade, the strategy would not have made any money in the last 8 years." The authors also say the effect has been "waning following the circulation of a half dozen relevant papers between 2008 and 2015". They warn this is not proven.
  - Glasserman's annual correlations run to 2021. A correlation is not a trading test.
  - Kinlay's summary (PRACTITIONER) says the published Lachance paper uses CRSP 1995-2021 and reports 24.68% a year for the bias group, with beta 0.35. **UNVERIFIED** against the paper itself.
  - Wang (JFQA 2026), 1992-2021: a *linked-firm* night signal (built from shared analyst coverage) shows the same pattern. Its night return is +1.40% a month and its day return -1.43% (value-weighted). The lab cannot build analyst links.
  - Bahcivan et al.: stocks without jumps "largely replicate" Lou-Polk-Skouras through 2021.
  - I found no large-stock trading test that isolates 2016 onward (UNVERIFIED as a negative; the search budget ended).
- **Conflicting evidence:**
  - Close-to-close tests see little, because the halves cancel (Aboody; Glasserman; Barardehi et al., topic 3).
  - Glasserman: once the stocks picked for news exposure are removed, the night-minus-day gap is not significant.
  - Elm against Lachance after 2014: see topic 6.
- **Verdict:**
  - **Night persistence: WEAKENED.** It is very strong in samples to 2013 and still visible as a correlation to 2021. The one large-stock trading test after 2014 finds no edge at 1 bp per trade.
  - **Day persistence: ALIVE in sample, untested after 2013.**
- **State variables:**
  - Size (smaller is stronger: Aboody).
  - Institutional ownership (lower is stronger: Aboody).
  - How hard the stock is to value, measured by volatility, age, profitability and earnings-to-price (harder is stronger: Aboody).
  - Formation window: a shorter, more recent window gives a larger spread (Aboody, weeks +1 to +4).
  - News exposure (Glasserman).
  - Weekends: Elm reports weekend long-short returns "about one and a half times higher" than weekday nights.
- **Lab data:**
  - Can measure: past night and day returns over a week, a month, one or two years for every top-200 stock; size; volatility; dollar volume.
  - Cannot measure: institutional ownership (13F filings), firm news, earnings dates.
- **Edge per hold against cost** (my arithmetic):
  - Lou-Polk-Skouras long leg over the market: (1.96% - 0.55%)/21 = about 6.7 bp a night. Scaled by the midquote ratio (1.88/3.47), about 3.6 bp.
  - Aboody largest decile: 1.32 points/5 = about 26 bp a night for 10-1, or about 13 bp a leg if the legs are equal (first-trade CRSP opens).
  - Lachance: 25.9%/252 = about 10 bp a night, against about 2.7 bp for the average stock (6.84%/252), so about 7.6 bp over the average.
  - Elm after 2014: if 1 bp per trade erased the long-short, the gross spread was at most about 2 to 4 bp a night. Elm's exact cost accounting is not stated.
  - Cost: 2 bp a night at 1 bp a side.
  - Day persistence: Lou-Polk-Skouras 2.19%/21 = about 10 bp a day for 10-1, and 1.35%/21 = about 6.4 bp with midquotes. That is about 3 to 5 bp a leg, against 2 bp.

### 3. Momentum is earned at night, and the day pulls it back

- **Papers (opened):**
  - Lou-Polk-Skouras (2019 JFE and the 2015 version), **full text (extracted)**.
  - Barardehi, Bogousslavsky, Muravyev (2022), "What Drives Momentum and Reversal? Evidence from Day and Night Signals", SSRN 4069509. **WORKING PAPER.** [Illinois record](https://experts.illinois.edu/en/publications/what-drives-momentum-and-reversal-evidence-from-day-and-night-sig/), **abstract**; [conference slides](https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2022/09/Bogousslavsky.pdf), **slides (extracted)**; numbers from [CXO](https://www.cxoadvisory.com/momentum-investing/intraday-and-overnight-return-momentum-and-reversal-signals) **(secondary)**. SSRN showed a bot check.
- **Mechanism claimed:**
  - Individuals who chase past winners trade near the open. Institutions as a class trade *against* momentum during the day (Lou-Polk-Skouras, Table 8).
  - Barardehi et al.: night moves are mostly news and day moves are mostly trading. Momentum comes from underreaction to the information in other investors' trades, not to public news.
- **Sample and size:**
  - **Lou-Polk-Skouras 2019 (CAPM alpha, a month):** momentum earns 0.98% at night (t = 3.8) and -0.02% by day (t = -0.1).
  - **The 2015 version, three-factor alphas a month (night / day):**
    - Full sample: 0.95% (t = 3.65) / 0.11%.
    - 1993-2002: 1.26% (t = 4.0) / 0.20%.
    - 2003-2013, excluding 2009: 1.19% (t = 4.3) / -0.25%.
    - **Stocks at or above NYSE median size: 1.04% (t = 5.9) / -0.24%.**
    - Stocks at or above the NYSE median price: 1.14% (t = 6.6) / -0.41%.
    - That version's abstract: the patterns "are extremely robust across subsamples and indeed are stronger for large-cap and high-price stocks."
  - **Lou-Polk-Skouras 2019, comomentum:** the paper also splits periods by "comomentum". When it is low, night momentum in the year after formation is 1.20% a month (t = 5.7). I did not open the definition of comomentum.
  - **Barardehi et al., 1963-2019, three-factor alphas a month (secondary).** Sorted on past *day* returns: one-month reversal -1.41%, momentum +1.17%, no long-run reversal. Sorted on past *night* returns: only long-run reversal, -0.45%. The slides say "Momentum profits are realized overnight (at least post 1993)."
- **Results in large stocks:** night momentum holds in above-median-size stocks (2015 version, above).
- **Conflicting evidence:**
  - In nine non-US markets, momentum is earned by day: 0.96% a month (t = 3.6) against 0.23% at night (t = 0.6). Eight of nine countries have larger day momentum.
  - In US data before 1962, momentum was also earned by day: 1.03% (t = 3.4) against 0.21%.
  - Lou-Polk-Skouras read both as consistent with the institutional story (fewer institutions then and there).
- **After publication and since 2016:** Barardehi et al. carry the night share of momentum to 2019. I found nothing after 2019 (UNVERIFIED as a negative).
- **Verdict: ALIVE in sample through 2019 (US).** Untested after that. The sign of the split flips outside the US.
- **State variables:** comomentum (definition not opened); institutional ownership; the trading volume behind the past return (the slides state a volume prediction but show no result).
- **Lab data:** 12-month momentum from daily bars. Comomentum would need its exact definition from the authors' work, which I did not open.
- **Edge per night** (my arithmetic): momentum's long-short at night is 0.98% to 1.19%/21, about 5 to 6 bp a night; the long leg over the average is perhaps 2 to 3 bp. That is about the 2 bp cost, and roughly half the night-persistence sort in topic 2.

### 4. The tug of war: who trades at the open, who trades in the day, and why it persists

- **Papers (opened):**
  - Lou-Polk-Skouras (2019), **full text (extracted)**, for the clientele evidence.
  - Akbas, Boehmer, Jiang, Koch (2022), "Overnight returns, daytime reversals, and future stock returns", *JFE* 145(3):850-875, doi 10.1016/j.jfineco.2021.09.019. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:145:y:2022:i:3:p:850-875) and [SMU record](https://ink.library.smu.edu.sg/lkcsb_research/7712), **abstract**. Numbers from [CXO's summary of the January 2019 version](https://www.cxoadvisory.com/?p=32204) **(secondary)**. The SMU PDF did not load.
  - Hajiyev, Keiber, Luczak (2024), "Tug of war with noise traders? Evidence from the G7 stock markets", *QREF* 95:234-243, doi 10.1016/j.qref.2024.03.011. [IDEAS](https://ideas.repec.org/a/eee/quaeco/v95y2024icp234-243.html), **abstract**.
  - Cheema, Chiah, Man (2022), "...: Is China different?", *Pacific-Basin Finance Journal* 74:101809, doi 10.1016/j.pacfin.2022.101809. [Otago record](https://ourarchive.otago.ac.nz/esploro/outputs/journalArticle/Overnight-returns-daytime-reversals-and-future/9926495283701891), **abstract**.
  - Ardia, Aymard, Cenesizoglu (2025), "Examining high-frequency patterns in Robinhood users' trading behavior", *International Review of Financial Analysis* 105, doi 10.1016/j.irfa.2025.104369. [IDEAS](https://ideas.repec.org/a/eee/finana/v105y2025ics1057521925004569.html), **abstract**. Working version "Fast and Furious" on [ar5iv](https://ar5iv.labs.arxiv.org/html/2307.11012), **full text, first 60% read**.
  - Barber, Huang, Odean, Schwarz (2022), "Attention-Induced Trading and Returns: Evidence from Robinhood Users", *Journal of Finance* 77(6):3141-3190, doi 10.1111/jofi.13183. [WUSTL record](https://profiles.wustl.edu/en/publications/attention-induced-trading-and-returns-evidence-from-robinhood-use/), **abstract**.
  - Bogousslavsky (2021), **abstract** (topic 1).
  - Lou, Polk, Skouras (May 2026), "The Day Destroys the Night, Night Extends the Day: A Clientele Perspective on Equity Premium Variation", [LSE PDF](https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf). **WORKING PAPER**, **full text (extracted)**. The same paper is FMG DP961 in the calendar note.
  - Wang (2026), topic 2.
- **Who trades at the open, and why:**
  - **Individuals.** In 1993-2000, small trades cluster near the open and large trades near the close (Lou-Polk-Skouras, Figure 3). The authors call this "suggestive" and limit the trade-size test to before about 2001, because institutions began splitting orders.
  - **Attention-driven retail.**
    - Overnight-up, day-down patterns are strongest in stocks that recently drew retail attention, and in high-sentiment months, when they are more than twice as large (Berkman, secondary).
    - Heavy Robinhood buying is followed by negative returns. The top stocks bought each day average -4.7% abnormal return over the next 20 days (Barber et al.).
  - **Robinhood users, June 2018 to Aug 2020 (Ardia et al.).**
    - They pay more attention to night moves than to intraday hourly moves.
    - They respond mostly within about an hour, and they buy extreme losers more than extreme winners.
    - The effect is stronger during COVID-19, with more contrarian buying in larger firms.
  - **Wang** attributes his pattern to persistent retail trading that distorts opening prices.
  - **Household sentiment.** It is read as the night clientele at market level (Lou-Polk-Skouras 2026). Smoothed market night returns forecast lower next-quarter market returns, coefficient -3.36% (t = -5.4), 1997-2023. That is a market-timing result, not a stock-level one.
- **Who trades in the day and at the close, and why:**
  - **Institutions.** Quarterly changes in institutional ownership load on day returns, not night returns. In the highest-ownership quintile the coefficients are 0.070 by day (SE 0.010) and -0.008 at night (SE 0.006) (Lou-Polk-Skouras, Table 6).
  - **Index funds and ETFs at the close.** The closing auction's share of volume rose from 3.1% (2010) to 7.5% (2018) (Bogousslavsky-Muravyev, topic 8).
  - **Arbitrageurs.** They cut positions before the close because of overnight margins, overnight lending fees and overnight risk (Bogousslavsky 2021).
- **Akbas et al. (secondary for numbers):**
  - Sample: May 1993 to Dec 2017.
  - Signal: the share of a month's days with a positive night followed by a negative day (a "negative daytime reversal"), divided by its own average over the past 12 months.
  - Only negative reversals predict.
  - The equal-weighted top-minus-bottom decile earns about 0.92% a month gross (five-factor alpha 0.88%). It lasts up to six months, with no later reversal.
  - **By size: 0.97% (smallest), 0.75% (middle), 0.43% (biggest).**
  - The published abstract reads it as daytime arbitrageurs over-correcting persistent overnight buying pressure.
  - At market level (SPY), the effect is "economically very small".
- **Replications:**
  - US and Canada: yes (Hajiyev et al. 2024; their sample is not on the abstract page).
  - France, Germany, Italy, the UK, Japan: no. The authors cite limits on daytime institutional arbitrage.
  - China: no; the night gains and day reversals cancel (Cheema et al.).
- **Verdict:**
  - The **mechanism is ALIVE.** It is consistent across papers with samples to 2020-2023.
  - The **Akbas signal is ALIVE in the US** to 2017 and confirmed in one later US test, but it is weak in the biggest stocks and **CONTESTED abroad**.
- **State variables:** retail attention; retail sentiment; institutional ownership; how easy daytime arbitrage is (market structure, per the G7 paper); COVID-era retail surges (Ardia; Lou-Polk-Skouras 2026).
- **Lab data:**
  - The Akbas frequency signal is computable from daily bars.
  - A crude retail proxy is the average trade size (shares divided by trade count in the minute bars), especially at the open. Since about 2001 order splitting blurs it (Lou-Polk-Skouras), so it is noisy.
  - Ownership and retail flags are not in the data.
- **Edge against cost:** Akbas in the biggest stocks is 0.43% a month long-short gross, about 2 bp per day held, with one round trip a month (my arithmetic). Per trade that clears 2 bp easily, but the hold is about 21 sessions, and the long leg alone is not reported.

### 5. Do overnight gaps reverse during the next day?

- **Papers (opened):**
  - Berkman et al. (2012), abstract plus CXO (topic 1).
  - Branch and Ma (2018), CXO (topic 1).
  - Lachance, CXO (topic 1).
  - Bahcivan et al. (2023), full text (extracted) (topic 2).
  - Plastun, Sibande, Gupta, Wohar (2020), "Price gap anomaly in the US stock market: the whole story", *North American Journal of Economics and Finance* 52:101177. Peer-reviewed. [Pretoria repository](https://repository.up.ac.za/handle/2263/78336), **abstract**. It covers index gaps.
  - Earlier lab notes: Aboody et al. (2010) on earnings gaps and Christensen et al. (2025) are in the 2026-11-28 scanning note, topic 4. The lab's L08 (buy SPY after a large up gap) failed round 2 (brief).
- **Mechanism claimed:**
  - The open is temporarily high after attention-driven buying, and the day corrects it (Berkman).
  - Investors overreact to large overnight jumps, and the correction is larger where arbitrage is cheap (Bahcivan).
  - Gaps with news continue (Plastun at index level; Jiang et al. 2021, in the scanning note).
- **Sample and size:**
  - **Berkman, 1996-2008 (secondary).**
    - The average day after a night is -0.07%.
    - Attention stocks with low institutional ownership: night +0.2% to +0.3%, day -0.2% to -0.4%.
    - Hard-to-value, costly-to-arbitrage stocks: night +0.4% to +0.6%, day -0.4% to -0.7%.
    - The mispricing is strong mainly in about the first hour. It is stronger on Mondays.
    - **It weakened after decimalization (2001) and after algorithmic trading expanded (2005).**
  - **Branch and Ma, 2011-2017 (secondary).** The night-day reversal is weaker than in earlier work. It is **absent among S&P 500 stocks**, where the regression shows a *positive* relation. It persists in smaller stocks. Bigger nights are followed by bigger day reversals across all stocks.
  - **Lachance (secondary).** Abnormal night returns of the high-bias stocks peak minutes before the open and disappear within about 45 minutes.
  - **Bahcivan, CRSP 1992-2021, jumps found by the Lee-Mykland test** (a night return far outside the stock's recent volatility):
    - Cumulative post-jump returns are regressed on the jump.
    - Negative jumps: -0.80 on day 1, falling to -0.69 by day 5.
    - Positive jumps: -0.37 to -0.33.
    - The lowest-volatility quintile reverses about 49% of a negative jump by day 1, against about 14% in the highest-volatility quintile.
    - Only 11% of night-jump days are also jumps in the daily return.
    - I could not tell from the text whether "day 1" is the jump day itself. No size split, no subperiods, no costs.
  - **Plastun, index level, 1928-2018:** prices move in the direction of the gap on the gap day, and gaps tend *not* to be filled.
- **Results in large stocks:** the same-day reversal is absent in S&P 500 stocks for 2011-2017 (Branch and Ma). Low-volatility stocks reverse jumps more over 1 to 5 days (Bahcivan); size itself is only a control there.
- **After publication and since 2016:** Branch and Ma cover 2016-2017 only. Bahcivan's sample includes 2016-2021 without a split. Nothing else was found.
- **Verdict:**
  - **Same-day fade of the night in large stocks: DEAD.** This rests on one secondary source for 2011-2017, plus Berkman's own weakening after 2001 and 2005.
  - **Multi-day rebound after large overnight drops: CONTESTED.** There is one working paper, with no size split and no costs.
  - **A fade in the first 45 minutes of the open:** a short sale, so it is closed to a long-only lab. For a long-only rule it is an execution fact: buying in the opening auction pays the high open.
- **State variables:** retail attention and sentiment; arbitrage cost (volatility, illiquidity); news; the sign of the jump (drops reverse more); Monday.
- **Lab data:**
  - Jumps are measurable as the night return divided by trailing volatility.
  - The entry must come after the open, in continuous trading, because the gap is not known before the opening auction.
  - News and earnings cannot be seen. Night moves carry much of the news (Glasserman; Barardehi et al.), and earnings gaps are priced efficiently since 2016 (Christensen et al., scanning note).
- **Edge against cost:** no basis-point figure for large stocks in anything I opened. Costs exceed 2 bp, because the entry pays the spread at the open, when it is widest (scanning note, topic 6).

### 6. Rules that hold chosen stocks only at night (or only by day)

- **Papers (opened):** Lachance (2023), Elm (2022), Glasserman (2025), and Dr. Sami (2026), all as above. The earlier calendar note has NightShares (SEC 497).
- **What each rule does and how it fared:**
  - **Lachance (secondary).**
    - Rule: hold the overnight bias group only at night, using MOO and MOC orders, which avoid the spread. Broker fees were the lowest US rates of 2014.
    - Assumed daily round-trip frictions: 0.015% for $100,000 positions and 0.031% for $10,000.
    - Net overnight alphas of the group: 15.7% to 21.2% a year. Holding the other stocks at night was generally unprofitable.
    - The paper suggests waiting 30 to 45 minutes after the open before *buying* these stocks.
    - CXO's cautions: 2014 costs are applied back to 1995; MOO and MOC may not take large trades; mid-afternoon selling pressure.
  - **Elm (PRACTITIONER).**
    - S&P 500 night-only long-short: about 38% a year gross, t about 17.
    - A cost of 1 bp each side cuts returns by "about 5% per annum".
    - At 1 bp per trade it "would not have made any money in the last 8 years".
    - Square-root impact for a fund trading 1% of daily volume in a stock with 2% daily volatility would be about 40 bp a round trip. That does not apply at the lab's size (my inference).
    - The authors conclude that for an ordinary investor, buying at the close and selling at the open gains only a few basis points, and that it is better to "trade less rather than trade at the close".
  - **Glasserman (WORKING PAPER).**
    - Rule: 25 S&P 500 stocks picked once a year by a news-topic model, held at night only. They earned 11.0 bp a night, against 3.4 bp for the other stocks (2001-2022).
    - The "intraday short" picks lost 6.3 bp a day.
    - In 2011-2022 the night-long minus day-short spread was 9.5 to 10.7 bp. The model fitted on data to 2010 is fully out of sample there.
    - The authors say "extreme turnover" makes it "fall short of being a viable trading strategy".
    - It needs news data, which the lab does not have.
  - **Dr. Sami (PRACTITIONER):** no selection rule; see topic 1.
- **Day-only rules:** I found no tested day-only long rule on chosen stocks. The day legs above are short sides, or come from the Lou-Polk-Skouras sorts (topic 2).
- **Conflicting evidence:** Lachance (net positive, 1995-2014, broad liquid stocks, a per-stock significance test) against Elm (no net gain at 1 bp, about 2014-2022, S&P 500, a two-year decile sort). They differ in universe, signal and period, so this is not a head-to-head test.
- **Verdict: CONTESTED** in large stocks after 2014.
- **Lab data:** all of it, except the news selection.
- **Edge against cost:** about 7.6 bp a night over the average stock in Lachance's sample, and at most about the cost in Elm's last eight years (my arithmetic, topic 2). Cost: 2 bp a night.

### 7. Night and day by stock traits: beta, volatility and "speculative" stocks

- **Papers (opened):**
  - Hendershott, Livdan, Rösch (2020), "Asset pricing: A tale of night and day", *JFE* 138(3):635-662, doi 10.1016/j.jfineco.2020.06.006. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v138y2020i3p635-662.html), **abstract**. The December 2018 [AEA conference draft](https://www.aeaweb.org/conference/2019/preliminary/paper/G852NrtR), **full text (extracted), first 85% read**.
  - Bogousslavsky (2021) and his thesis (topic 1).
- **Mechanism claimed:**
  - Beta is priced positively at night, when the draft says "the CAPM holds overnight", and negatively by day (Hendershott).
  - Arbitrageurs who hold mispriced stocks against the short leg cut positions before the close (Bogousslavsky).
- **Sample and size:**
  - **Hendershott:** main sample 1990-2014; US data to 2016; TAQ 1994-2016.
    - Fama-MacBeth slopes (a regression of each day's returns on beta, averaged over days), in % per unit of beta. Value-weighted: night +0.064 (t = 7.8), day -0.079 (t = -5.6). Equal-weighted: night +0.122 (t = 13.5), day -0.280 (t = -2.0).
    - The draft calls these daily, but one passage refers to monthly day returns, so the units are partly unclear.
    - The pattern holds internationally, and for industry, book-to-market and cash-flow and discount-rate beta portfolios. The implied risk-free rate also differs between night and day, and so do Treasury futures returns.
  - **Bogousslavsky's thesis, 1986-2015, Table 3.6, bp a night:**
    - Beta anomaly: the long leg (low beta) -0.84, the short leg (high beta) +2.02.
    - Volatility anomaly: the long leg (low idiosyncratic volatility) -1.18, the short leg (high) +3.45. In the last half-hour the legs are -0.26 and +0.99.
    - The short leg drives the low night return. The published abstract adds that the end-of-day pattern strengthens in the second half of the sample.
- **Results in large stocks:** Hendershott's value-weighted slopes are the large-stock-weighted version. I found no separate large-cap split.
- **After publication and since 2016:** none found at stock level. The market's own night premium faded at index and futures level in 2021-2025 (calendar note). Over 2016-2026, SPY earned 9.5% a year at night against 14.9% held (Dr. Sami, PRACTITIONER).
- **Verdict: WEAKENED.** It is strong in sample to 2014-2016. Much of the night tilt toward high beta is the market's night premium multiplied by beta, so its edge over a random-stock twin depends on that premium, which has weakened (my reading).
- **State variables:** the market's night premium; VIX; household sentiment (Lou-Polk-Skouras 2026 sort stocks on sentiment exposure using skewness, idiosyncratic volatility and the maximum daily return, at market level).
- **Lab data:** beta, idiosyncratic volatility, skewness and the maximum daily return against SPY, all from daily bars; VIX daily.
- **Edge against cost** (my arithmetic, value-weighted slope taken as daily): beta 1.5 against 1.0 is about +3.2 bp a night; beta 0.5 against 1.0 is about +4.0 bp a day. Cost: 2 bp per hold.

### 8. The end of the day and the closing auction, where they touch the night

- **Papers (opened):**
  - Bogousslavsky (2016), "Infrequent Rebalancing, Return Autocorrelation, and Seasonality", *Journal of Finance* 71(6):2967-3006, doi 10.1111/jofi.12436. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:6:p:2967-3006), **abstract**.
  - Bogousslavsky, Muravyev (2023), "Who trades at the close? Implications for price discovery and liquidity", *Journal of Financial Markets* 66:100852, doi 10.1016/j.finmar.2023.100852. [IDEAS](https://ideas.repec.org/a/eee/finmar/v66y2023ics1386418123000502.html), **abstract**.
  - Bogousslavsky (2021) (topic 1). The end-of-day reversal (Baltussen, Da, Soebhag) and its 2026 re-test (Vidovich, Zerjal) are in earlier notes.
- **Findings:**
  - When some traders rebalance only now and then, return autocorrelations can flip sign at the rebalancing horizon and create seasonal patterns (2016, theory plus evidence).
  - Closing auctions match volume at low cost. Closing prices typically equal the pre-close bid or ask. Price impact is lower than in continuous trading. **Auction price deviations revert quickly and almost completely on average** (abstract, paraphrased). Auction volume rises after a stock joins the S&P 500 and stays higher (2023).
  - Mispricing portfolios do badly in the last half-hour, as arbitrageurs reduce positions (2021).
- **What it means for night holds** (my reading): a night hold buys at the official close. If a closing imbalance pushed that close away from fair value, the reversal lands in the night return. So part of any night return is the unwinding of the day's closing-auction move.
- **Verdict: ALIVE** for the closing-auction reversal (one peer-reviewed paper, abstract only; the size is not on the page). It is **untested** as a way to pick stocks for the night.
- **Lab data:** the closing-auction move can be proxied as the official close against the last minute before 16:00 in the minute bars. Imbalance feeds would be cleaner and are not in the data. Index-change effective dates are known, and the nights after them carry index-flow reversals; that is question C's subject.
- **Edge against cost:** no figure was opened.

---

## Measurement notes for the lab's data

- **Dividends.**
  - A stock goes ex-dividend at the open of the ex-date. Whoever held it at the previous close gets the dividend, and the open price drops by about the dividend. So the raw close-to-open return on an ex-date understates the holder's return by about the dividend divided by the close.
  - The papers put the dividend in the night:
    - Lou-Polk-Skouras: "dividend adjustments, share splits, and other corporate events ... take place overnight".
    - Glasserman: dividends are counted in the close-to-open return.
    - Aboody: CRSP prices adjusted for cash dividends.
    - Barardehi et al.: dividend-adjusted night returns (secondary).
  - The lab's fund convention already does this. It defines night[t] with an adjusted open = open × (adj_close/close), and that factor steps at the ex-date, so the dividend lands in night[t] (my reading of `research/CONVENTIONS.md`, Segments).
  - For stocks, the minute bars are raw. Any minute-based open (the 9:30 print or a 9:30-10:00 VWAP) must be multiplied by that day's factor before it is compared with the previous adjusted close.
  - Without this, a stock that just went ex looks like a one-night loser. For a quarterly payer, a one-week formation window contains an ex-date about one week in thirteen, which adds a false quarterly pattern to "past night returns" (my arithmetic and reasoning).
  - A night held across an ex-date is a dividend-capture trade, which is question C's subject. Flag those nights so the two effects do not mix.
- **Splits.** The open on a split's effective date is post-split, and the previous close is pre-split. Raw minute prices need the split ratio. A missed 2-for-1 split shows up as a -50% night (my arithmetic).
- **Which "open".** Results change with the definition:
  - Lou-Polk-Skouras use the first-half-hour VWAP and check the CRSP open, the first trade and the midquote.
  - Aboody use the CRSP open.
  - Barardehi et al. check a 9:45 midquote.
  - Lachance and Elm use the auction prices.
  - A rule fills at the auction, so its return is auction to auction whatever its signal uses. The twin should use the same fills. The lab can check whether the daily bar's open equals the official opening auction print by comparing it with the first minute bar (not researched here).
- **When the signal is known.** MOC and MOO orders must be in before each auction's cutoff (the exact times were not researched; the search budget ended). So a night-hold decision cannot use that day's official close, and an opening-auction decision cannot use that day's open. The leak (scramble) test should catch a rule that does.
- **Nights differ in length.** A Monday night spans the weekend. Elm finds weekend long-short returns about 1.5 times weekday nights, and Berkman's pattern is stronger on Mondays (secondary). The cash accrual in `CONVENTIONS.md` already counts calendar days.
- **Auction orders exist on the paper broker.** Alpaca's `opg` and `cls` times-in-force fill only in the opening or closing auction (2026-11-29 brokers note).

## Evidence after the sample, after publication, and since 2016

| Effect | Own sample | Years after the sample | After publication | Since 2016 |
|---|---|---|---|---|
| Night persistence (Lou-Polk-Skouras 2019; Aboody 2018) | 1992/93-2013 | Glasserman: correlation 0.29, S&P 500, 2000-2021. Wang: linked-firm version to 2021. Lachance published version to 2021 (practitioner summary, UNVERIFIED) | Elm: no money at 1 bp per trade, about 2014-2022, S&P 500 (PRACTITIONER) | No large-stock trading test that isolates 2016 onward found |
| Day persistence (Lou-Polk-Skouras) | 1993-2013 | Glasserman: correlation 0.19 to 2021 | None found | None found |
| Momentum at night (Lou-Polk-Skouras) | 1993-2013 | Barardehi et al.: "post 1993" to 2019 | None found | None found |
| Tug-of-war intensity (Akbas 2022) | 1993-2017 | G7 paper (2024) confirms the US; its sample is not on the page | G7 paper | Not isolated |
| Same-day gap fade (Berkman 2012) | 1996-2008 | Branch and Ma 2011-2017: absent in S&P 500 | Same | 2016-2017 only |
| Multi-day jump reversal (Bahcivan 2023) | 1992-2021 | — | — | Included, not split out |
| Beta night and day (Hendershott 2020) | 1990-2014 (to 2016) | None found | None found | None found |
| Night-only chosen stocks (Lachance) | 1995-2014 (working version) | 1995-2021 per a practitioner summary | — | Mega caps 2016-2026, no selection (PRACTITIONER) |

## Conflicting findings

- **Large stocks.**
  - The 2015 Lou-Polk-Skouras abstract says the patterns are "stronger for large-cap and high-price stocks", which their tables show for momentum's night share.
  - Aboody: night persistence is weaker in the largest decile but still has t = 23.5.
  - Akbas: weakest in the biggest stocks.
  - Branch and Ma: no same-day reversal in S&P 500 stocks for 2011-2017.
  - Elm: a large gross spread in S&P 500 stocks, but nothing at 1 bp per trade after about 2014.
- **Where momentum is earned.** At night in the US since 1993. By day in nine other markets and in the US before 1962 (Lou-Polk-Skouras).
- **What drives the night return.**
  - Clienteles (Lou-Polk-Skouras).
  - Firm-level sentiment (Aboody).
  - A persistent per-stock bias (Lachance).
  - News exposure: once news-picked stocks are removed, the gap is not significant (Glasserman).
  - No innocent explanation fits (Knuteson, preprints, disputed).
- **Gaps.** Index gaps continue and do not fill (Plastun). Stock nights reverse by day in small and high-attention stocks (Berkman). They do not reverse in S&P 500 stocks for 2011-2017 (Branch and Ma).
- **How the open is measured.** For large stocks in 1993-2004, the day return is negative with first-trade or midquote opens and positive with a VWAP open (Bogousslavsky's thesis).
- **Retail at the open.** Robinhood users buy big overnight losers within the hour (Ardia, 2018-2020), and heavy Robinhood buying is followed by negative 20-day returns (Barber). These can both be true, since one is about which moves they react to and the other about the returns after herding.
- **Night-only rules after 2014.** Lachance (net positive with MOO and MOC costs) against Elm (zero at 1 bp). They differ in universe, signal and period.

## Funds launched to capture these effects

- NightShares NSPY and NIWM (index level) launched in June 2022 and were liquidated in August 2023 (2026-11-21 calendar note, SEC 497). Elm's June 2022 piece mentions "several ETFs ... in the works" that would invest only while the market is closed.
- I found no fund that holds *chosen single stocks* only at night or only by day. This is **UNVERIFIED as a negative**: the search budget ended before a dedicated search.

## Sources I could not verify or read in full, and gaps

- **Not opened:**
  - Cliff, Cooper, Gulen (2008), SSRN 1004081.
  - The original Branch and Ma (Journal of Applied Finance 2012; snippet).
  - Ahn, Fan, Noh, Park (2024), "Retail Trading Intensity and the Overnight-Intraday Return Gap", SSRN. It is said to link retail trading intensity to inflated opening prices (**snippet**); its record returned 403.
  - The 2026 University of Turku thesis on the night-to-day reversal in US equities (a bot check). It is a thesis and would not be counted.
- **Read only as abstracts or secondary summaries:**
  - Akbas et al. (no open full text found; numbers from CXO's 2019 summary).
  - Berkman et al. (403; numbers from CXO's 2010 summary).
  - Lachance (403; numbers from CXO's 2015 summary and a practitioner summary).
  - Barardehi et al. (SSRN bot check; slides and CXO).
  - Bogousslavsky (2021) published version (I read the 2017 thesis chapter instead).
  - Hendershott et al. published version (I read the 2018 draft).
  - Barber et al. and Bogousslavsky-Muravyev (abstracts).
  - Alpha Architect returned 403.
- **Read through the extraction service, to re-check against the PDF:** Lou-Polk-Skouras (2019 and 2015), Lou-Polk-Skouras (2026), Aboody et al., the Bogousslavsky thesis, the Barardehi slides, Bahcivan et al., Elm, Kinlay, and the Hendershott draft.
- **Saved PDF that did not render:** `/Users/ishanv/.claude/projects/-Users-ishanv-Desktop-Claude/ea0eaa48-8d96-47ab-be10-cdff082a5af1/tool-results/webfetch-1795995150536-yf2xiq.pdf` (Lou-Polk-Skouras, accepted version).
- **Not searched (budget ended):**
  - Research on the 24-hour and overnight trading sessions offered to retail since about 2023, and whether they moved retail demand away from the opening auction. This could change the mechanism behind topics 2 and 5 after 2023.
  - Exact MOC and MOO cutoff times.
  - A dedicated search for post-2016 large-stock tests of night persistence.
  - Single-stock overnight funds.
