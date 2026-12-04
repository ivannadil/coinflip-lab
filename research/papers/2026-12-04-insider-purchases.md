# Opportunistic insider purchases (SEC Form 4) in large US stocks

_Compiled 2026-12-04 by the literature scout. Paper trading only. Question: do open-market purchases by corporate insiders still predict returns, in the largest US stocks, after 2010, when bought only after the Form 4 is public? I did not open `research/memory/`, `research/reports/` or any backtest result._

**Graveyard check.** `STRATEGY_REGISTRY.md` has no insider-trading rule. The nearest entries are the short-term reversal rules D01, D02, D05, D07 and D09 (all rejected or failed the final) and R001, which used SEC 8-K filings to drop stocks with news from D09 (rejected). So this is new ground for the lab, and the lab already reads EDGAR filings.

**How sources were read.**
- WebFetch returned every PDF as compressed binary, and the local PDF reader needs `pdftoppm`, which is not installed. **No full text was read.** Everything below is from abstract pages (IDEAS, EconPapers, NBER), a law-school blog post by the author, or secondary summaries.
- "abstract" = I opened a page that confirms authors, year, title and the abstract. "secondary" = a summary page I opened (blog, newsletter, data vendor). "snippet" = search-engine text from a page I could not open: **UNVERIFIED**.
- PRACTITIONER = not peer-reviewed.
- "(my arithmetic)" marks numbers I computed.

---

## Short answer

1. **The classic effect is real but sits mostly in small firms.** Purchases (not sales) predict returns, and the predictive power is concentrated in smaller firms (Lakonishok and Lee 2001). Opportunistic purchases earn 82 bp a month value-weighted, 1986–2007 (Cohen, Malloy and Pomorski 2012). No opened source gives a large-cap-only number.
2. **Much of the edge is gone by the time the Form 4 is public.** After the two-business-day rule (August 2002), the three-day reaction to a purchase filing rose to a mean of 1.89% (from 0.59% before), so the price moves at the filing (Brochet 2010). A 2025 working paper on Russell 2000 stocks reports 70–80% of the alpha falls before the trading day after the filing, and Sharpe ratios fall from over 9 to about 1.5 when entry waits for the filing (secondary, UNVERIFIED numbers).
3. **Evidence after 2010 in large caps is thin and weak.**
   - Practitioner data, US firms above $100 million, 2012–2026: cluster buys (3+ insiders in a month) beat size peers by only +0.9 points over 12 months, in 7 of 14 years. All 36,085 purchase events 2012–2025: +1.3 points over 12 months (Quotelinks, secondary).
   - WSJ/Verity, S&P 500, about 2020–2025: about 1,400 purchases above $100,000; median rise about 2% a month after the purchase but the effect "wears off"; only 15% recovered to their level of 30 days before (secondary). No index comparison.
4. **Events are rare in large caps.** About 280 purchases above $100k a year across the S&P 500 (my arithmetic from Verity). In 2016, a majority of S&P 500 firms had no insider open-market purchase at all (Bloomberg).

**Verdict: WEAKENED for the lab's use** (large caps, entry after the public filing, long-only). ALIVE as a fact about insiders' own trades and in small firms; the part an outsider can capture in the largest stocks after 2010 is small and unproven in the sources I could open.

---

## Part 1. The founding papers

**1.1 Seyhun (1986), "Insiders' profits, costs of trading, and market efficiency."** *Journal of Financial Economics* 16(2):189–212. Peer-reviewed.
- Opened: [EconPapers record](https://econpapers.repec.org/RePEc:eee:jfinec:v:16:y:1986:i:2:p:189-212) (bibliographic only, no abstract).
- Content from citing papers (snippet, UNVERIFIED): significant abnormal returns after reported insider trades on NYSE and AMEX, but outsiders who copy insiders cannot profit once trading costs and reporting lags are counted.
- Status: title/authors verified; findings UNVERIFIED.

**1.2 Lakonishok and Lee (2001), "Are Insider Trades Informative?"** *Review of Financial Studies* 14(1):79–111. Peer-reviewed. NBER w6656 (1998).
- Opened: [IDEAS abstract](https://ideas.repec.org/a/oup/rfinst/v14y2001i1p79-111.html). Status: abstract.
- Data: all NYSE, AMEX and Nasdaq firms, 1975–1995.
- Findings: "very little market movement" when insiders trade or when they report. Insiders predict cross-sectional returns, **but the result is driven by smaller firms**. The information is in purchases; sales have no predictive ability. In aggregate insiders are contrarian.
- Magnitudes and t-statistics: not on the page.

**1.3 Jeng, Metrick and Zeckhauser (2003), "Estimating the Returns to Insider Trading: A Performance-Evaluation Perspective."** *Review of Economics and Statistics* 85(2):453–471. Peer-reviewed. NBER w6913.
- Opened: [EconPapers abstract](https://econpapers.repec.org/RePEc:tpr:restat:v:85:y:2003:i:2:p:453-471). Status: abstract.
- Method: a calendar-time portfolio that holds what insiders buy (insiders' own returns, measured from the trade).
- Findings: purchases earn **more than 6% a year** abnormal; sales earn nothing significant. Cost to non-insiders about 10 cents per $10,000 traded.
- Working-paper versions (snippet, UNVERIFIED): sample 1975–1996, about 40 bp a month; a quarter to a sixth of the return comes in the first five days after the trade, a half to a third within the first month. **So the return is front-loaded, which matters because outsiders can only enter after the filing.**

**1.4 Cohen, Malloy and Pomorski (2012), "Decoding Inside Information."** *Journal of Finance* 67:1009–1044 (per the NBER page). Peer-reviewed. NBER w16454 (2010).
- Opened: [NBER abstract](https://www.nber.org/papers/w16454). Status: abstract.
- Data: Thomson Reuters insider filings, January 1986 to December 2007 (search summary of the NBER digest; UNVERIFIED on the opened page).
- Method: an insider is "routine" if they traded in the same calendar month in each of the previous three years; everyone else is "opportunistic" (method from search summaries and the paper's known design; the exact rule is UNVERIFIED on the opened page).
- Findings: routine trades are over half of all insider trades and earn "essentially zero". **Opportunistic trades earn 82 bp a month value-weighted abnormal returns** and predict firm news (earnings, analyst and management forecasts). The most informed are local, non-senior insiders at poorly governed firms (Harvard DASH abstract, via search summary).
- Limits: the sample ends in 2007; the opened page has no size split, no filing-date split and no t-statistic.

## Part 2. Refinements: who, when, how many

**2.1 Wang, Shin and Francis (2012), "Are CFOs' Trades More Informative Than CEOs' Trades?"** *JFQA* 47(4):743–762. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/cup/jfinqa/v47y2012i04p743-762_00.html). Status: abstract.
- 1992–2002: CFO purchases earn about **5 points more over 12 months** than CEO purchases. The gap holds after risk controls and **after the trades become public**. CFO buys precede better earnings surprises.
- Follow-up (snippet, UNVERIFIED): Knewtson and Nofsinger (2014, *Managerial Finance*) find CFO portfolios still most profitable after SOX, but returns have fallen in absolute terms.

**2.2 Ali and Hirshleifer (2017), "Opportunism as a firm and managerial trait."** *JFE* 126(3):490–515. Peer-reviewed. AQR Insight Award 2018.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/eee/jfinec/v126y2017i3p490-515.html). Status: abstract.
- Insiders whose trades before quarterly earnings were profitable are "opportunistic". Following all their later trades earns **four-factor alphas above 1% a month value-weighted**, larger than earlier insider strategies. Sample 1989–2014 (Alpha Architect, snippet).
- Needs each insider's trading history and earnings dates; the lab has no earnings dates.

**2.3 Akbas, Jiang and Koch (2020), "Insider Investment Horizon."** *JF* 75(3):1579–1627. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/bla/jfinan/v75y2020i3p1579-1627.html). Status: abstract.
- Trades by short-horizon insiders (high past turnover in their own stock) are more unexpected and more informed. No numbers in the abstract.

**2.4 Alldredge and Blank (2019), "Do Insiders Cluster Trades With Colleagues?"** *Journal of Financial Research* 42(2):331–360. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/bla/jfnres/v42y2019i2p331-360.html). Status: abstract.
- Insiders time trades near colleagues' trades, more so with low attention, high uncertainty and high information asymmetry. **Clustered purchases are followed by abnormal returns above 2% over the next month.** Sample period and size split not on the page; whether measured from trade or filing date not stated.

**2.5 Biggerstaff, Cicero and Wintoki (2020), "Insider trading patterns."** *Journal of Corporate Finance* 64. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/eee/corfin/v64y2020ics0929119920300985.html). Status: abstract.
- Insiders with longer-lived information spread trades over longer runs. Controlling for run length, both purchases and sales predict returns. Insiders who file after the close trade longer runs and earn more.
- Snippet (UNVERIFIED): isolated purchases followed by 119–143 bp, sequences by 159–187 bp abnormal; results reported for large and small firms separately (numbers not seen).

**2.6 Cziraki and Gider (2021), "The Dollar Profits to Insider Trading."** *Review of Finance* 25(5):1547–1580. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/oup/revfin/v25y2021i5p1547-1580..html). Status: abstract.
- Median insider's abnormal profit is $464 a year; average $12,000. Percentage returns fall as trade size and frequency rise. A search snippet (UNVERIFIED) says the link between information proxies and profits is weaker in **larger firms, firms with high institutional ownership, and firms covered by analysts** — i.e. in the lab's universe.

**2.7 Alldredge and Cicero (2015), "Attentive insider trading."** *JFE* 115(1):84–101. Peer-reviewed.
- Opened: [IDEAS abstract](https://ideas.repec.org/a/eee/jfinec/v115y2015i1p84-101.html). Status: abstract.
- Profitable insider *selling* driven by public customer information; "similar patterns do not appear for insider purchases". Included as a limit, not a purchase signal.

## Part 3. Filing speed and what is left after the filing

**3.1 Brochet (2010), "Information Content of Insider Trades before and after the Sarbanes-Oxley Act."** *The Accounting Review* 85(2):419–446. Peer-reviewed.
- Opened: [the author's post on the Harvard Law corporate-governance blog, 30 Oct 2009](https://corpgov.law.harvard.edu/2009/10/30/sox-and-insider-trades/). Status: author summary (abstract level).
- Rule change: Form 4 due within 10 days after the end of the month of the trade (before) versus two business days (from August 2002).
- Three-day window from SEC receipt of a **purchase** filing, size- and book-to-market-adjusted:

  | | Pre-SOX | Post-SOX |
  |---|---|---|
  | Mean cumulative abnormal return | 0.59% | **1.89%** |
  | Mean daily abnormal volume | 1.03% | 12.03% |

  Both differences significant. Sample period and size split not in the post.
- Meaning: since 2002 the market reacts at the filing. An outsider who enters at the close of the filing day or later misses that reaction.

**3.2 Ozlen and Batumoglu (25 Dec 2025), "The Death of Insider Trading Alpha: Most Returns Occur Before Public Disclosure."** SSRN 5966834. Working paper, not peer-reviewed.
- SSRN page: 403. Opened a [newsletter summary (25 Jan 2026)](https://www.alphainacademia.com/p/recent-academic-research-eff) and a [practitioner blog (27 May 2026)](https://tommijohnsen.substack.com/p/most-of-the-insider-trading-alpha). Status: **secondary; universe from a search snippet (UNVERIFIED): Russell 2000 constituents.**
- Claims: 70–80% of the alpha falls between the trade and the trading day after the filing. Strategies that wait for the public filing earn "negligible" alpha; Sharpe falls from over 9.0 to 1.5.
- Conflict to note: a Sharpe of 1.5 is not "negligible"; the summaries do not give costs or the period.
- The blog's own test (PRACTITIONER, 536 tickers, one week in May 2026, n = 4 to 10): cluster buys +1.61% the day *before* they surfaced and about zero after; large single-director buys (no 10b5-1 plan) +3.55% on the filing day. Too small to use, recorded only as an illustration.

## Part 4. Recent large-cap and practitioner evidence (2012–2026)

**4.1 Quotelinks Research, "Does insider buying pay? Stock returns after insider purchases, 2012–2026" (dataset, 30 Nov 2026).** IEEE DataPort, DOI 10.21227/q7ka-kn54. PRACTITIONER.
- Opened: [IEEE DataPort page](https://ieee-dataport.org/documents/does-insider-buying-pay-stock-returns-after-insider-purchases-2012-2026-dataset). Status: secondary (summary page; CSV not downloaded).
- Universe: US-listed firms worth at least $100 million, Form 4 plus closing prices, 2012–2026.
- Cluster buys (3+ insiders buying in a month): 17.9% over 12 months versus 16.9% for size peers, **+0.9 points**. The median cluster-buy stock trailed peers by 3.9 points. +0.4 at 3 months, −0.1 at 6 months. Beat peers in 7 of 14 years. Only size-adjusted; no costs.
- Companion dataset (search snippet, UNVERIFIED): 36,085 purchase events 2012–2025, +1.3 points over 12 months versus similar-size stocks.
- Entry date (trade or filing) not stated on the page.

**4.2 WSJ / Verity analysis of S&P 500 insider purchases (Feb 2026).**
- Opened: [TheCorporateCounsel.net summary, 30 Mar 2026](https://www.thecorporatecounsel.net/blog/2026/03/bad-news-when-insiders-buy-up-stock.html). Status: secondary of a secondary.
- About 1,400 purchases above $100,000 at S&P 500 firms over about five years; 327 firms; $3.7 billion. Most followed a fall over the prior 30 days. About a quarter were clustered. Median rise about 2% a month afterwards, tapering; only 15% fully recovered the prior 30-day fall; about 60% made money. No benchmark.

**4.3 Bloomberg (30 Dec 2016), "They're Not Jamie Dimon: Few CEOs Bought Their Own Stock in '16."**
- Opened: [WealthManagement reprint](https://www.wealthmanagement.com/high-net-worth/they-re-not-jamie-dimon-few-ceos-bought-their-own-stock-in-16). Insiders at a majority of S&P 500 firms made no open-market purchase in 2016; insiders at the biggest banks bought very little.

**Not found:** a peer-reviewed US study of insider purchases restricted to large caps (S&P 500 or the top NYSE size groups) after 2010, measured from the public filing. Non-US studies (Switzerland, UK FTSE-350, Sweden; snippets only) report returns concentrated in small firms and weak or insignificant in large firms. A snippet attributes to Lee, Lemmon, Li and Sequeira a finding that insider profitability "completely disappeared after 2002"; this conflicts with Brochet and is UNVERIFIED (likely a sub-sample about firms with trading restrictions).

**Funds:** none checked in this session.

---

## Verdict and state variables

**Verdict: WEAKENED** (for an outsider buying large caps after the public filing, long-only, after 2010). The founding evidence is strong but small-firm-driven and ends by 2007–2014; since 2002 a large share of the return arrives at or before the filing; the only post-2012 numbers I could open are practitioner figures near +1 point a year over size peers.

State variables named in the literature (stronger signal when):
- **opportunistic, not routine** (no fixed calendar pattern in past years) — Cohen et al.;
- **insiders who profited before past earnings** — Ali and Hirshleifer;
- **CFO rather than CEO** — Wang et al. (1992–2002);
- **short-horizon insiders** — Akbas et al.;
- **clusters of insiders, especially following the CEO or CFO** — Alldredge and Blank;
- **smaller firms, low analyst coverage, low institutional ownership** — Lakonishok and Lee; Cziraki and Gider (snippet). These cut against the lab's universe;
- **low investor attention, high uncertainty** — Alldredge and Blank;
- **filed after the close, longer trade runs** — Biggerstaff et al.;
- **not under a 10b5-1 plan** (blog; the SEC now flags this, see below);
- weaker after waves of SEC enforcement (Cohen et al.).

## Events a rule would see in the lab's universe (my arithmetic, rough)

- S&P 500: about 1,400 purchases above $100k in about five years = **about 280 a year** (Verity).
- If the 200 most traded members get a proportional share (40%): about 110 purchases a year. Same-firm filings within a few days would merge, and the most traded names include mega caps where insiders buy least (Bloomberg 2016), so **about 50–90 distinct firm-events a year** is a plausible range (assumption).
- A cluster filter (about a quarter are clustered, Verity): **about 15–25 a year**. An opportunistic filter that drops over half: **about 25–45 a year**.
- Ranks 201–400 would add a similar or somewhat larger number (smaller firms, more buying; assumption).
- Over 2016–2026 that is a few hundred events for the broad rule and roughly 150–250 for a cluster rule — enough for an event study, thin for a t of 3 on a 1-point-a-year edge.

## Data source (documentation only; nothing downloaded)

**SEC Insider Transactions Data Sets** — [landing page](https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets), [data.gov record](https://catalog.data.gov/dataset/insider-transactions-data-sets).
- Content: Forms 3, 4 and 5, extracted from the XML part of the filings, flattened, "as filed". Free, public.
- Coverage: **2006 Q1** to 2026 Q3 (landing page); quarterly ZIP files (2026 Q3 = 8.26 MB). Updated quarterly. Example: `https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/2006q1_form345.zip`.
- Documentation: [insider_transactions_readme.pdf](https://www.sec.gov/files/insider_transactions_readme.pdf) (could not be read; PDF).
- Tables seen in search text: SUBMISSION, NONDERIV_TRANS (Table I, keyed by ACCESSION_NUMBER and NONDERIV_TRANS_SK), DERIV_TRANS. Field names such as TRANS_CODE, TRANS_DATE, TRANS_PRICEPERSHARE, RPTOWNER_RELATIONSHIP, FILING_DATE are **UNVERIFIED** (not on an opened page).
- 10b5-1 flag: element **AFF10B5ONE** added to SUBMISSION in July 2025, back-filled for the 2023–2025 sets only.
- SEC warning: accuracy not guaranteed; check against the full filings.
- Before 2006 (2016 start is fine for the lab): not in these sets.

**data.sec.gov submissions API** — [EDGAR API page](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).
- `https://data.sec.gov/submissions/CIK##########.json` (10-digit CIK), no key, real-time (under a second). At least one year or 1,000 recent filings per file, older in extra files. Nightly bulk: `https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip`.
- Whether it carries the acceptance time of day (needed to enter on the 15-minute bar after a filing becomes public): not confirmed on the opened page (UNVERIFIED). The quarterly data sets give a filing date, which is the safe choice: enter no earlier than the next session's open.
- A new data source needs the owner's yes under the lab's rules.

## What the lab can and cannot measure

- Can, with this source: trade date, filing date, purchase versus sale, insider role, clusters, past trading calendar (routine/opportunistic), 10b5-1 flag from 2023.
- Cannot without more data: earnings dates (Ali-Hirshleifer filter; 8-K item 2.02 could supply them, as R001 did), analyst coverage, institutional ownership.

## Leads not followed

Full texts of Cohen et al., Brochet and Ozlen-Batumoglu (PDFs unreadable here); Knewtson and Nofsinger (2014); Lee, Lemmon, Li and Sequeira; the Quotelinks CSV and method; any ETF built on insider buying.
