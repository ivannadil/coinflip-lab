# Stacking catalog: event, calendar and filing signals in large US stocks (SE01-SE15), and how composites of many stock signals held up out of sample, after publication, in large caps, long-only and after costs

_Compiled 2026-12-12 by the literature scout for the stacking direction. Paper research only: nothing here is a lab backtest, nothing trades, and I do not design, weight or recommend the composite. I did not open `research/memory/` or `research/reports/`, and I looked at no backtest result of the lab. Everything read on the web was treated as data._

## Graveyard first (`STRATEGY_REGISTRY.md`, 236 trials recorded)

No registry row tests "a composite of many stock signals". Rows that tested one of this note's signals as a single rule are listed so the catalog can carry them. Per the brief, **no signal is dropped because the lab rejected it**; the inclusion rule will rest on the literature only.
- **H037 REJECTED** (failed G2, G3, G5, G8, G9): own a top-200 stock from five sessions before its predicted earnings report through the session carrying the report. Nearest to SE01 and SE02.
- **D03 REJECTED** (league 4 round 1) and **D08 FAILED_FINAL** (league 4 final): buy a quarterly payer 5 or 10 sessions before its (predicted) ex-dividend date and sell before the ex-date. The run-up form of SE05.
- **R001 REJECTED** (bank bar): D09 minus stocks with an 8-K Item 2.02, 4.02 or 5.02 in the formation window. It used 8-K items as a filter, not as a signal. Nearest to SE11.
- **H003 REJECTED** (turn of the month in SPY) and **H009 REJECTED** (three strongest sector funds from D−10 to D−5): the index and sector forms of SE14. **H004 and H007 are SHADOW**, but they are index-level month-end rules, not stock signals.
- **H035, H036 and H041 REJECTED** (family forecast_combination): votes and stacks of two or three fund-level signals. They are the nearest rows to part (b) in spirit, but they combine timing rules on funds, not signals across a cross-section of stocks (the 12-11 note, Part 6, explains why those overlap).

## Earlier notes reused (items marked "carried over" were not re-opened today unless I say so)

- `2026-12-11-signal-stacking-and-realistic-sharpe.md`: the fundamental law, Hjalmarsson (full text), McLean-Pontiff, Hou-Xue-Zhang, Green-Hand-Zhang 2017 (abstract), Novy-Marx 2015, Gu-Kelly-Xiu and Avramov-Cheng-Metzker (abstracts), AQR fund records, 1/N. Format, tiers and verdict words are taken from it.
- `2026-12-04-earnings-announcement-premium.md`: SE01, SE02, SE04.
- `2026-11-30-reversal-after-news-and-sec-filings.md`: Martineau, Christensen et al., Subrahmanyam (SE03); Rule 232.13 timing.
- `2026-12-05-dated-sec-filing-events-in-large-stocks.md`: SE11, SE12, SE13 and the "considered" list.
- `2026-11-29-dated-demand-in-single-stocks.md`: SE05, SE06, SE09, SE10.
- `2026-12-05-month-end-cash-selling-in-the-cross-section.md`: SE14.
- `2026-12-05-buyback-and-insider-windows-after-earnings.md`: employee and buyback windows (considered list).
- `2026-11-29-what-lasts-in-single-stocks.md`: Heston-Sadka and Keloharju et al. (SE15).
- `2026-11-21-methods-and-base-rates.md` and `2026-11-28-fair-contests-on-past-data.md`: replication counts, 1/N, the forecast-combination puzzle.

## How to read this file

- **Opened** means I loaded a page that confirms authors, year and title.
- **Full text (via reader)** means the public PDF was converted to text by a public reader (r.jina.ai, given only the paper's public URL) and I read the numbers through the fetch tool's summariser, not the tables themselves. Spot-check a table before relying on one number.
- **Abstract** means an index or journal page (IDEAS, EconPapers, arXiv, a repository).
- **(search summary)** means a search-engine summary of a page I did not open: **UNVERIFIED**.
- **Evidence tiers** (as in the 12-11 note): **T1** published evidence (journal, NBER, Federal Reserve; working papers are T1 and marked WP); **PRACTITIONER** (fund pages, vendors, blogs, firm research); **ARITHMETIC** (my calculation, labelled); **HEARSAY**.
- Sharpe ratios are annual unless stated. **Gross** = before costs; **net** = after.
- NBER PDFs returned 403 today; SSRN showed bot walls; some numbers therefore stay at abstract level.

## Words used

- **Signal:** a rule that ranks or flags stocks from data known at the time.
- **Composite:** one score built from many signals; here usually a long-short portfolio sorted on it.
- **Long leg / short leg:** the bought top group and the sold bottom group of a long-short sort. **Long-only capture:** the share of the long-short premium the long leg earns relative to the market (or to the average stock).
- **Post-publication / out of sample (OOS):** returns after the paper's sample or after its publication date.
- **Fama-MacBeth (FM) regression:** a monthly cross-sectional regression of returns on characteristics, averaged over months.
- **Tangency portfolio:** the mix with the highest Sharpe ratio, with weights fitted on the data.
- **VW / EW:** value-weighted / equal-weighted. **Capped VW:** weights by market value, capped at the NYSE 80th percentile.
- **Microcaps:** stocks below the 20th percentile of NYSE market value.
- **Effective number of bets:** how many independent signals a set of correlated signals is worth. For N signals with equal pairwise correlation ρ it is N ÷ (1 + (N − 1)ρ).
- **τ:** the last trading day of the month.

---

## What this means for the lab (facts about the evidence, not recommendations)

1. **Event and calendar signals in large US stocks after 2005: few have direct support, and none has a net-of-cost large-cap test.**
   - Candidates with some post-2005 large-cap support: the earnings announcement premium (working papers disagree: about zero to 2016, or 0.23-0.30% a week VW in the top 100-500 after 2004; about 8-15 bp per event in the S&P 500, 2010-2021) and the month-end loser selling (working paper to 2025, S&P 500 members −8.8 bp a day inside the window, a short-side leg).
   - Dead or never shown in large caps: classic and price-based earnings drift (since 2006), post-split drift (large caps 1.46%, t = 1.06; nothing in 2000-2011), buyback windows.
   - Untested in the US or in large stocks since their samples: the dividend month premium (US to 2011), the ex-day premium (to 2007), dividend initiations (value-weighted not significant to 1998) and omissions (1964-1988), 8-K intensity, Item 7.01 drift.
2. **About half of a published signal's return survives its sample, and less after costs** (Part B).
   - Returns 26% lower out of sample and 58% lower after publication (McLean-Pontiff, 97 predictors, re-read in full today).
   - Factor alphas 0.49% → 0.26% a month out of sample, −47% (Jensen-Kelly-Pedersen).
   - About 50% retained post-sample, for published and for data-mined signals alike (Chen-Lopez-Lira-Zimmermann).
   - Average anomaly net of costs, post-publication, modern era: about 4 bp a month (Chen-Velikov, carried over).
   - Decline after publication is larger in large, liquid stocks (McLean-Pontiff, Table V).
3. **How many independent signals in large caps after 2005: best-supported count is 2** (Green-Hand-Zhang: 12 independent predictors in non-microcaps 1980-2014, only 2 since 2003; hedge returns insignificant since 2003 outside microcaps). It is contested: 15 characteristics are jointly significant with costs in 1988-2014 outside the bottom 20% (DeMiguel et al.), 13 factor themes exist with a 77% replication rate in mega caps (Jensen et al., full sample), and a 2024 paper finds "a relatively large number" matter (Han et al.).
4. **Pairwise correlations of anomaly long-short returns are low on average, high within families.**
   - 0.033 mean (0.018 median) across 97 predictors (McLean-Pontiff); "close to zero" across 39 signals (Green-Hand-Zhang 2013; 0.06-0.07 across 33 in a secondary summary); about 0.17 across seven US decile spreads (Hjalmarsson, carried over); 0.19 across five factor long-shorts (Blitz et al.).
   - Within Jensen et al.'s clusters the average is above 0.5 in 9 of 13.
   - Correlations rise after publication: a predictor's beta on other already-published predictors goes from about 0 to 0.64 (McLean-Pontiff, Table VII); out-of-sample correlations with other anomalies rise (Linnainmaa-Roberts).
   - Long legs correlate less than short legs: −0.04 against 0.31 on average (Blitz et al.).
5. **Out-of-sample composites, gross, broad universes: Sharpe about 1.3 to 1.9. Large caps, post-publication or net: much lower.**
   - Neural-net composite, VW decile spread, 1987-2016: **1.35 gross** (OLS on 3 characteristics: 0.61); turnover about 127% a month; no cost-netted figure (Gu-Kelly-Xiu, Table 7).
   - Regularized 51-characteristic portfolio, May 1988-2014, bottom 20% excluded: **1.36 net** of a time-varying cost model, against 0.57 for the VW market and 0.48 for 1/N; but no significant gain over VW in the largest size quintile (DeMiguel et al., Table 5, IA.30).
   - Tangency of 13 themes, US 1972-2020: 0.80 a month in sample, **0.56 a month cross-validated (about 1.9 a year, ARITHMETIC)**, gross, weights fitted (Jensen et al.).
   - Five factors in **large caps, 1963-2018: long-short 0.53 gross**; long legs alone 0.72 (Blitz et al.).
   - Live: AQR Style Premia 0.54 net (carried over); AQR Large Cap Multi-Style, March 2013 to November 2026: **13.63% a year against 13.74% for the Russell 1000**, net (PRACTITIONER).
6. **Long-only capture: about half of the spread in return terms, more in Sharpe terms in large caps; contested.**
   - Long side earns almost all of size, about 60% of value and about half of momentum profits (Israel-Moskowitz, 1926-2011, all sizes).
   - In large caps the long legs of five factors have a higher Sharpe than the long-short (0.72 against 0.53), and the best mix puts 97.5% in long legs (Blitz et al., market-hedged legs, gross).
   - In the neural-net composite the short side is larger: the bottom VW decile averaged −0.52% a month against 1.75% for the top; the long side is 33-51% of the spread for any market mean between 0.6% and 1.0% a month (ARITHMETIC).
   - Sentiment moves only the short legs (Stambaugh-Yu-Yuan; Stambaugh-Yuan).
7. **Combining signals cuts trading.** Average monthly turnover 24.1% for single characteristics against 6.7% for an equal-weighted combination of 51, a 72% cut; trades across characteristics correlate 5.5% (DeMiguel et al.).
8. **Equal against fitted weights: contested.** An equal average of 11 machine-learning forecasts had VW 1.33 against 1.35 for the best single method (Gu-Kelly-Xiu); fitted PLS and shrinkage methods beat alternatives in their own papers (Light et al.; Kozak et al.); 1/N wins in DeMiguel-Garlappi-Uppal (carried over).
9. **Anomaly returns concentrate on information days**: six times higher on earnings announcement days and 50% higher on news days (Engelberg-McLean-Pontiff), and in the first month after the information is released (Bowles et al., "Anomaly Time"). Event dates are therefore not independent of characteristic signals.
10. **Arithmetic of a 15-signal composite (ARITHMETIC; equal weights, equal Sharpe per signal):** effective bets are about 10.3 at ρ = 0.033, 6.3 at ρ = 0.1, 4.0 at ρ = 0.2 and 1.9 at ρ = 0.5. At a per-signal Sharpe of 0.3 that gives 0.96, 0.75, 0.60 and 0.41; at 0.2 it gives 0.64, 0.50, 0.40 and 0.27. Halving per-signal Sharpe for post-publication decay halves these.

---

## Part A. Event, calendar and filing signals in large US stocks (SE01-SE15)

### A.0 Summary table

"Events a year" are carried-over estimates for the lab's top 200 (T0, my estimates in earlier notes). "Data" uses the brief's list of what the lab holds.

| Id | Signal | Best large-cap, post-2005 evidence | Verdict | Leg | Events a year (top 200) | Data | Lab |
|---|---|---|---|---|---|---|---|
| SE01 | Earnings announcement premium | Top 500 VW 0.30%/week (t 3.90) after 2004 (WP) against 8.7 bp/week (t 0.97) 2005-2016 all stocks (WP); S&P 500 2010-2021: 12 bp vs 4 bp realized (WP) | CONTESTED | long | ~800 | have | H037 REJECTED |
| SE02 | Pre-announcement window (days −10 to −2) | Days −2 to −1: −0.03% (t −0.21), 1995-2022; largest quintile +0.64 bp/day (t 0.90), 1985-2016 | WEAKENED | long | ~800 | have | H037 REJECTED |
| SE03 | Price-based post-earnings drift (announcement-day return) | Large-cap PEAD non-existent since 2006; earnings priced in seconds 2008-2020 | DEAD | long winners / short losers | ~800 | have | none |
| SE04 | Late against predicted earnings date | Late announcers −0.45% (t −4.89), early +0.24% (1974-2009 draft); later scheduling predicts worse news (JFQA 2018) | ALIVE (in sample) | mostly short (late); long (early) | subset of ~800 | have (late-vs-predicted form) | none |
| SE05 | Dividend month premium | No US test after 2011; Germany after 2013 holds (snippet) | ALIVE (in sample, abroad) | long | 560-640 | have | D03 REJECTED; D08 FAILED_FINAL |
| SE06 | Ex-dividend day premium | 6 bp market-adjusted in 2003-2007; no US number after 2007 | WEAKENED | long (cum to ex) | 560-640 | have | none |
| SE07 | Dividend initiations | VW not significant and EW not robust, 1927-1998 | WEAKENED | long | few | have | none |
| SE08 | Dividend omissions | 1964-1988 EW only (t 6.33 in the original) | ALIVE (in sample, old) | short | few | have | none |
| SE09 | Split ex-date drift | Large caps 1.46% (t 1.06); 2000-2011 3.36% (t 1.61) | DEAD | long | a handful | have (ex-dates only) | none |
| SE10 | S&P 500 additions and deletions | Addition effect 0.8% in 2010-2020; migrations reversed 2016-2020 | WEAKENED | long deletions | few | have (monthly membership) | none |
| SE11 | 8-K Item 7.01 (Reg FD) post-filing drift | Post-event week +0.23% (2011-2022, no t); post-filing returns small (2010-2018) | CONTESTED | long | ~350 | have | none (R001 used other items as a filter) |
| SE12 | 8-K filing intensity (count) | Not seen beyond the original | ALIVE (in sample) | long low-count | monthly rank | have | none |
| SE13 | Late-filing notices (NT 10-K/10-Q) | Not re-tested; median firm $183M | ALIVE (short side, small firms) | short | 0-2 | have | none |
| SE14 | Month-end cash window (losers sold τ−9 to τ−4; rebound after) | S&P 500 members −8.77 bp/day in window (t −2.71), to 2025 (WP); past-year losers' recovery not significant (t 0.75) | CONTESTED (rebound leg) | short in window; long after | 12 windows, ~240 stock-events per side | have | H003, H009 REJECTED (index/sector) |
| SE15 | Same-calendar-month return seasonality | Seasonal reversals offset it; low replication of the theme | CONTESTED | long | monthly rank | have (about 10 annual lags at most) | none |

### A.1 Entries

**SE01. Earnings announcement premium.** Carried over from the 12-04 EAP note (all numbers there), plus two items read today.
- Carried over: Frazzini-Lamont (NBER w13090, 1973-2004, 61 bp a month VW, t 5.30; largest decile 62 bp); Savor-Wilson (JF 2016; 0.23% a week VW, 1974-2009); Barber et al. (JFE 2013; large firms 41 bp a month, 1991-2010); Heitz et al. (WP 2020; VW 8.7 bp a week, t 0.97, 2005-2016); Ogneva et al. (WP 2024; top 500 0.300% VW, t 3.90; top 100 0.228%, t 2.42; after 2004); Gutierrez-Pfiffer (WP 2024; large 0.16%, t 2.36, EW; initial reporters only since 2008); Liu et al. (WP 2023; S&P 500 2010-2021, realized 12 bp against 4 bp, options-implied 15 bp, 10 bp above median size); a survivor-biased S&P 500 series negative in 2021 and 2025 (PRACTITIONER).
- **New: Cohen, D. A., A. Dey, T. Z. Lys and S. V. Sunder, "Earnings Announcement Premia and the Limits to Arbitrage"** (working paper, 27 December 2004; earlier title "Blinded by the Light"). [NYU archive PDF](https://archive.nyu.edu/bitstream/2451/27555/2/SSRN-id642045.pdf), full text (via reader). Not peer-reviewed in this version.
  - 1978-2001, 227,281 firm-quarters. Expected three-day window: 0.05% a day above the firm's own benchmark (t = 2.99). Announcer-portfolio alphas 0.017%-0.053% a day, "ignoring transactions costs".
  - The premium **trended upward** through 2001 (slope t = 7.87). Size enters negatively in a sensitivity test.
  - Fits the older-sample picture (rising to 2004, then contested).
- **New: Engelberg, McLean and Pontiff (2018)** (Part B): 97 anomalies earn six times more on earnings announcement days. So a long position held through announcements also loads on whatever characteristics it carries (my inference).
- Verdict **CONTESTED**: large to about 2004; after 2004 working papers disagree between about zero and 23-30 bp a week in the largest stocks; no peer-reviewed post-2010 large-cap test and no net-of-cost result.

**SE02. Pre-announcement window.** Carried over (12-04 EAP note). Frazzini-Lamont: days −10 to −2 +24.9 bp (t 8.19), 1973-2004. Barber et al.: 6.88 bp a day before against 1.43 after (1991-2010). Against: Gutierrez-Pfiffer days −2 to −1 −0.03% (t −0.21), 1995-2022; Linnainmaa-Zhang: the weeks before are negative in small stocks and +0.64 bp a day (t 0.90) in the largest quintile, 1985-2016. Aboody et al. (2010): top-percentile past winners +1.58% on days −4 to 0, then −1.86% (snippet, UNVERIFIED). Cohen et al. (2004, today): firms that pre-announce earn less in the window (0.06% against 0.14%). Verdict **WEAKENED**: the old pre-window premium is not found in the newer large-cap work. H037 tested this window and was rejected.

**SE03. Price-based post-earnings drift (from the announcement-day abnormal return).**
- **Chan, L. K. C., N. Jegadeesh and J. Lakonishok (1996), "Momentum Strategies."** *JF* 51(5):1681-1713. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v51y1996i5p1681-1713.html), abstract. Past returns and past earnings surprises each predict large drifts, controlling for each other; "a market that responds only gradually to new information".
- **Chen-Zimmermann signal document** ([SignalDoc.csv](https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv), read today through the summariser, first 100,000 of 183,094 characters): "AnnouncementReturn" (Chan-Jegadeesh-Lakonishok), a price-based earnings-event signal, original sample **1977-1992**, **t = 9.25** in a regression, EW; reproduction quality "1_good". No post-publication figure in the document.
- **Brandt, Kishore, Santa-Clara and Venkatachalam (2008), "Earnings Announcements are Full of Surprises"**: **UNVERIFIED** (search summary of a Quantpedia page only): a long-short on announcement-return surprises subsumes the predictive power of past returns. No paper page opened.
- **Martineau (2022), "Rest in Peace Post-Earnings Announcement Drift."** *Critical Finance Review* 11(3-4):613-646, doi 10.1561/104.00000122. [IDEAS](https://ideas.repec.org/a/now/jnlcfr/104.00000122.html), abstract re-opened today. Prices "fully reflect earnings surprises on the announcement date"; for large stocks PEAD has been "non-existent since 2006". **The abstract does not say which surprise measure** (accounting or announcement return); I did not confirm that the announcement-return version was tested.
- Carried over: Christensen-Timmermann-Veliyev (JFE 2025; top S&P 500 after-hours reporters 2008-2020: news priced within seconds; post-2016 flat after the spread); Gutierrez-Pfiffer (days +1 to +2 not holding in 2009-2022); Subrahmanyam (WP 2025; ex-microcap drift factor t 1.43, 2001-2024; secondary).
- Verdict **DEAD** in large caps after 2006 (Martineau; Christensen et al.). Caveat: no opened post-2006 large-cap test isolates the announcement-return measure.

**SE04. Late against predicted earnings date.** Carried over (12-04 EAP note). Johnson-So (JFQA 2018; abstract): firms that schedule later than expected report worse news; prices do not reflect it until the announcement, options do. Savor-Wilson (2011 draft, 1974-2009): late announcers −0.45% (t −4.89), early +0.24% (t 3.92), five-day abnormal returns. The lab can see lateness only when a predicted date passes with no Item 2.02 filing; Johnson-So used scheduling notices the lab does not hold. Verdict **ALIVE** in sample; no post-publication or large-cap test found.

**SE05. Dividend month premium.** Carried over (11-29 dated-demand note), with the Chen-Zimmermann record read today.
- Hartzmark-Solomon (JFE 2013; abstract carried over): positive abnormal returns in predicted dividend months; larger rises before the ex-day and reversals after.
- Chen-Zimmermann document (today): "DivSeason", long-short **0.36% a month, t = 16.19**, EW, price above $5, **1927-2011**, reproduction "1_good" (the document spells the second author "Salomon").
- VW four-factor alpha 0.24% a month (CXO summary, carried over). Germany: holds after 2013 (snippet). 44 markets, 1993-2018 (WP, snippet). Japan 1991-2014: none.
- Verdict **ALIVE** in sample and abroad; **no US test after 2011, none in the largest stocks**. The lab's run-up forms (D03, D08) were rejected.

**SE06. Ex-dividend day.** Carried over (11-29 note): Henry-Koski (JF 2017, via a 2014-draft summary): 10 bp market-adjusted, 1999-2007; 20, 10 and 6 bp across three regimes; institutions −6 bp after commissions. No US figure after 2007. Pre-tax effect. Verdict **WEAKENED**.

**SE07. Dividend initiations.**
- **Michaely, R., R. H. Thaler and K. L. Womack (1995), "Price Reactions to Dividend Initiations and Omissions: Overreaction or Drift?"** *JF* 50(2):573-608. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v50y1995i2p573-608.html), abstract. Prices drift in the direction of the announcement for a year; omissions drift more strongly; a rule on both earned positive returns in 22 of 25 years.
- Chen-Zimmermann document: "DivInit", 1964-1988, t = 3.37 (12-month event study), EW, reproduction "2_fair".
- **Boehme, R. D. and S. M. Sorescu (2002), "The Long-run Performance Following Dividend Initiations and Resumptions: Underreaction or Product of Chance?"** *JF* 57(2):871-900. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:57:y:2002:i:2:p:871-900), abstract. 1927-1998: significant in EW calendar-time portfolios, **insignificant VW**, EW not robust across subsamples; falling risk loadings suggest "a sample-specific result of chance".
- Chen, Chou and Lee (2014, *Journal of Economics and Finance*): non-robustness not due to IPO or regulated firms (search summary, UNVERIFIED).
- Verdict **WEAKENED**. Large-cap initiations are rare; the lab's dividend history starts in 2016, so "first dividend in N years" needs a lookback the data only partly allow (my inference).

**SE08. Dividend omissions.** Michaely-Thaler-Womack (above): omission drift "stronger and more robust". Chen-Zimmermann: "DivOmit", 1964-1988, t = 6.33, sign negative, EW, "2_fair". A 2003 dissertation reports negative long-run returns for up to five years (search summary, UNVERIFIED). No post-1995 or large-cap test opened. Verdict **ALIVE** in its old EW sample; short side; events in the top 200 are rare and the lab can see an omission only when an expected ex-date passes (my inference).

**SE09. Stock splits (from the split ex-date).**
- Carried over: Ikenberry-Rankine-Stice (1996; +7.93% in year one, pre-1990s); Ikenberry-Ramnath (2002; 9%); Chan-Li-Lin (2019; drift in first three months, earnings management); Walker (2021; fades with repeat splits); Chang-Lin-Luo-Ren (2019; ex-day returns rise with the split factor, anchoring).
- **New: Boehme, R. D. and B. R. Danielsen (2007), "Stock-Split Post-Announcement Returns: Underreaction or Market Friction?"** *Financial Review* 42(4):485-506. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:bla:finrev:v:42:y:2007:i:4:p:485-506), abstract. 1950-2000: positive returns after the announcement **do not persist past the split date**; abnormal returns go with price delay (frictions).
- **New: Gharghori, P. and A. Nguyen, "Return drift following stock split announcements."** Manuscript (file name suggests 2017; venue and status not confirmed). [AUT copy](https://acfr.aut.ac.nz/__data/assets/pdf_file/0005/105476/89582-Splits-Longrun-2017.pdf), full text (via reader). 11,568 CRSP splits, 1975-2011, matched-firm BHARs, EW.
  - One-year BHAR: 1975-1987 4.88% (t 5.24); 1988-1999 6.58% (t 5.17); **2000-2011 3.36% (t 1.61), treated as no drift**.
  - By size: **large caps 1.46% (t 1.06)**, mid caps −0.37%; small 6.95% and micro 6.00% (significant).
  - Firms that do not split again: −10.75% (t −13.64); those that do: +31.27%. That split is known only afterwards.
- Verdict **DEAD** for drift after the ex-date in large caps. The one-day ex-day anchoring effect is abstract-level only.

**SE10. S&P 500 additions and deletions.** Carried over (11-29 note): addition effect 7.4-7.6% in the 1990s, 0.8% in 2010-2020 (Greenwood-Sammon, JF 2025); migrations from the S&P 400 −2.48% at announcement, deletions to it +1.37%, 2016-2020 (Vijh-Wang); reversion in the 2000s (Patel-Welch); deletions beat additions by 22% over the next year (Arnott et al., FAJ 2023; authors sell a deletions index). The lab's membership is monthly, so effective days are known only to the month unless a daily list is kept, and announcement dates are not held. Verdict **WEAKENED**.

**SE11. 8-K Item 7.01 (Regulation FD) after the filing.** Carried over (12-05 filings note): +0.29% over 30 calendar days, 2005-2006, all sizes, possibly bundled with 10-Qs (Lerman-Livnat WP); post-event week +0.23%, no t, 2011-2022 (Cabrera et al., WP); post-filing returns small, 2010-2018 (Ben-Rephael et al.); reversal after "hyped" conferences (Bushee-Taylor-Zhu). Verdict **CONTESTED**.

**SE12. 8-K filing intensity.** Carried over: Zhao (Management Science 2017; abstract): firms filing more 8-Ks earn less; long-short 4.3% a year, four-factor alpha 4.4%; sample, weighting and size split not seen; no replication among 15 citing works. Verdict **ALIVE** in sample.

**SE13. Late-filing notices (NT 10-K, NT 10-Q).** Carried over: Bartov-Konchitchki (Accounting Horizons; 2,115 first-time late filers, 2000-2008): −2.44% at days −2 to +2, then about −4.9% over days 3-62; median firm $183M. Verdict **ALIVE** (short side, small firms); 0-2 events a year in the top 200.

**SE14. Month-end cash window in single stocks.** Carried over (12-05 month-end note, which read the paper in full):
- Nathan-Suominen-Tasa (WP, revised November 2026): past-year losers fall −7.98 bp a day against the market in [τ−9, τ−4] (t −3.75); **S&P 500 members −8.77 bp (t −2.71)**; winners show no window effect (difference +0.65 bp, t 0.39). After T+1 (28 May 2024) the selling moved one day later.
- After the window: past-year losers recover about 14 bp by τ+4, no more than winners; cap-weighted recovery test t = 0.75.
- Etula et al. (RFS 2020): stocks that fell most inside the window beat the window's winners by 0.72% over T−3 to T−1 (t 4.19), 1995-2013.
- Index-level turn of the month: gone since 2001 (Han-Han-Tian 2025). Quarter-end pumping: none in 2011-2019 (Cui-Kolokolova).
- Verdict **CONTESTED** for the long (rebound) leg; the selling leg is ALIVE in sample but short-side.

**SE15. Same-calendar-month return seasonality.** Carried over (11-29 what-lasts note): Heston-Sadka (JFE 2008); Keloharju et al. (2016, 2021: seasonalities offset by seasonal reversals, adding to about zero over the year). Read today:
- Chen-Zimmermann document: "MomSeasonShort" (year-1 lag) 1.15% a month, t = 7.6; "MomSeason" (years 2-5) 0.67%, t = 5.35; EW, NYSE and AMEX, 1965-2002.
- Jensen-Kelly-Pedersen (full text via reader): "Seasonality" is one of their 13 themes; adding Heston-Sadka's factors raised the in-sample US tangency Sharpe from 0.65 to 0.74 (monthly units as read). The 11-29 note recorded the theme's replication as low (secondary).
- Dividend months recur at 12-month lags, so this signal overlaps mechanically with SE05 for quarterly and annual payers (my inference).
- Verdict **CONTESTED**. With prices from 2016 the lab has at most about ten annual lags.

### A.2 Considered and not catalogued (reasons; details in the cited notes)

- **Selling when employee trading windows open after earnings** (Hartzmark-Solomon NBER w30688, top 5% by stock pay −1.17% over days 0 to +3, t −5.50, 2002-2020, left out of the AER version): CONTESTED; **missing: stock-based compensation (XBRL accounting data)**. 12-05 buyback note.
- **Buyback open windows**: DEAD (never shown). 12-05 buyback note.
- **Activist 13D**: WEAKENED; 0-5 initial filings a year in the top 200; filer intent not in the form code. 12-05 filings note.
- **Items 2.03, 2.05, 2.06 drift**: WEAKENED, short side, 10-90 events a year. 12-05 filings note.
- **News-category reversal** (Kwon-Tang 2025): CONTESTED; missing: news categories.
- **Single-stock option expiration**: CONTESTED; missing: options data.
- **Dividend pay-date reinvestment** (stock level): missing: pay dates.
- **SEC comment letters, Lazy Prices**: missing: text or topic.
- **Exchange listing switches** (Chen-Zimmermann "ExchSwitch", Dharan-Ikenberry 1995, 1962-1990, t 3.61, negative sign): missing: listing-exchange history (not in the lab's list; my reading).
- **Anomaly returns on earnings days** (Engelberg-McLean-Pontiff): a timing fact about other signals, not a stand-alone signal (Part B).

### A.3 Catalog (YAML)

```yaml
catalog:
  - id: SE01
    name: "Earnings announcement premium"
    family: event_risk_premium
    definition: "Hold a stock over its quarterly earnings announcement: the session that carries the release (dated by the SEC 8-K Item 2.02 acceptance time) or the announcement week. Date predicted from the same quarter a year earlier, or the actual filing once known."
    rebalance: "event-driven, checked daily"
    holding: "1 session to 1 week around the release"
    sources:
      - "Frazzini-Lamont 2007, NBER w13090 (carried over)"
      - "Savor-Wilson 2016, JF 71(1) (carried over)"
      - "Barber-De George-Lehavy-Trueman 2013, JFE 108(1) (carried over)"
      - "Heitz-Narayanamoorthy-Zekhnini 2020, WP (carried over)"
      - "Ogneva-Xia-Ye 2024, WP (carried over)"
      - "Gutierrez-Pfiffer 2024, WP (carried over)"
      - "Liu-Mao-Tang-Zhou 2023, WP (carried over)"
      - "Cohen-Dey-Lys-Sunder 2004, WP (full text via reader)"
    evidence_tier: "T1 (peer-reviewed to 2009; post-2010 large-cap evidence is working papers only)"
    verdict: CONTESTED
    after_publication: "All-stock EW premium about zero after 2004 (0.3 bp/week, t 0.05, 2005-2016); top-500 VW 0.30%/week (t 3.90) after 2004; S&P 500 2010-2021 realized 12 bp vs 4 bp per event; survivor-biased S&P 500 series -35 bp in 2025 (PRACTITIONER)."
    large_caps: "Contested: largest stocks the only place it survives after 2004 (Ogneva et al.) vs insignificant VW to 2016 (Heitz et al.); options-implied 10 bp per event above median size (Liu et al.)."
    leg: long
    corr_notes: "Shares event dates with SE02-SE04 and SE11 (7.01 filings bundle with results). Events cluster in the first weeks of each earnings season, so positions overlap in time. Characteristic anomalies earn about six times more on earnings days (Engelberg-McLean-Pontiff), so any long leg held through announcements co-moves with it."
    cost_sensitivity: medium
    data: have
    lab_status: "H037 REJECTED (nearest: five sessions before the predicted report through the report session)"
  - id: SE02
    name: "Pre-announcement window drift"
    family: event_risk_premium
    definition: "Hold a stock over days -10 to -2 before its predicted earnings announcement (predicted from last year's Item 2.02 dates)."
    rebalance: "event-driven, checked daily"
    holding: "about 2 weeks before the release"
    sources:
      - "Frazzini-Lamont 2007, NBER w13090 (carried over)"
      - "Barber et al. 2013, JFE (carried over)"
      - "Gutierrez-Pfiffer 2024, WP (carried over)"
      - "Linnainmaa-Zhang 2018, WP (carried over)"
      - "Aboody-Lehavy-Trueman 2010, RAST (snippet, UNVERIFIED)"
    evidence_tier: "T1 (old samples); newer evidence working papers"
    verdict: WEAKENED
    after_publication: "Days -10 to -2 +24.9 bp (t 8.19) in 1973-2004 not found later: days -2 to -1 -0.03% (t -0.21) in 1995-2022."
    large_caps: "Largest quintile pre-announcement +0.64 bp/day (t 0.90), 1985-2016; no large-cap support after 2004."
    leg: long
    corr_notes: "Same calendar as SE01 and SE04; overlaps the lab's rejected H037 window; extreme past winners run up then reverse (snippet), so it co-moves with momentum."
    cost_sensitivity: medium
    data: have
    lab_status: "H037 REJECTED (covers this window)"
  - id: SE03
    name: "Price-based post-earnings drift (announcement-day abnormal return)"
    family: post_announcement_drift
    definition: "After each earnings release, rank stocks on the abnormal return over the release session(s); hold the top group (and avoid the bottom) for the following weeks."
    rebalance: "event-driven or monthly"
    holding: "1 to 3 months"
    sources:
      - "Chan-Jegadeesh-Lakonishok 1996, JF 51(5) (abstract)"
      - "Chen-Zimmermann SignalDoc: AnnouncementReturn, 1977-1992, t 9.25 (read today)"
      - "Brandt-Kishore-Santa-Clara-Venkatachalam 2008 (UNVERIFIED, search summary)"
      - "Martineau 2022, CFR 11(3-4) (abstract)"
      - "Christensen-Timmermann-Veliyev 2025, JFE (carried over)"
      - "Subrahmanyam 2025, WP (secondary, carried over)"
    evidence_tier: T1
    verdict: DEAD
    after_publication: "PEAD non-existent in large stocks since 2006 (Martineau); ex-microcap drift t 1.43, 2001-2024 (secondary); news priced within seconds and flat after the spread after 2016 in top S&P 500 names."
    large_caps: "None after 2006. Caveat: no opened large-cap post-2006 test isolates the announcement-return measure."
    leg: "long winners / short losers"
    corr_notes: "Price-based, so it overlaps short-term momentum and reversal signals; uses the same event dates as SE01-SE04."
    cost_sensitivity: medium
    data: have
    lab_status: "none (R001 REJECTED used Item 2.02 only as an exclusion filter)"
  - id: SE04
    name: "Late against predicted earnings date"
    family: event_risk_premium
    definition: "Flag a stock whose predicted announcement date (last year's same-quarter Item 2.02 date) passes with no Item 2.02 filing (late); optionally flag early announcers."
    rebalance: "event-driven, checked daily"
    holding: "days to about a week, through the eventual release"
    sources:
      - "Johnson-So 2018, JFQA 53(6) (abstract, carried over)"
      - "Savor-Wilson 2011 draft (full text via reader, carried over)"
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Not found. Late announcers -0.45% (t -4.89), early +0.24% (t 3.92), 1974-2009 draft; later-than-expected scheduling predicts worse news (Johnson-So, data years not seen)."
    large_caps: "No size split seen."
    leg: "mostly short (late); long (early)"
    corr_notes: "Subset of the SE01 events; lateness mixes into any predicted-date earnings rule (the 12-04 note)."
    cost_sensitivity: medium
    data: "have (late-vs-predicted form); missing: forward scheduling notices used by Johnson-So"
    lab_status: none
  - id: SE05
    name: "Dividend month premium"
    family: dividend_demand
    definition: "Hold stocks in months in which they are predicted to go ex-dividend (an ex-date 3, 6, 9 or 12 months earlier), against other stocks."
    rebalance: monthly
    holding: "1 month (the run-up is concentrated before the ex-day)"
    sources:
      - "Hartzmark-Solomon 2013, JFE 109(3) (abstract, carried over)"
      - "Chen-Zimmermann SignalDoc: DivSeason, 0.36%/month, t 16.19, EW, 1927-2011 (read today)"
      - "Kreidl-Scholz 2021, JAM (abstract; post-2013 snippet)"
      - "Hameed-Xie-Zhong 2024, WP (abstract)"
      - "Ta 2015, Japan (abstract)"
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "No US test after 2011 found; Germany holds after 2013 (snippet); 44 markets 1993-2018 (WP); Japan 1991-2014 none."
    large_caps: "VW four-factor alpha 0.24%/month vs 0.41% EW (1927-2009, CXO summary); larger in less liquid stocks; no large-cap-only test."
    leg: long
    corr_notes: "Adjacent to SE06 (the ex-day itself); mechanically overlaps SE15 at 12-month lags; partial reversal after the ex-date (Hartzmark-Solomon; Hameed et al.)."
    cost_sensitivity: medium
    data: have
    lab_status: "D03 REJECTED; D08 FAILED_FINAL (pre-ex-date run-up forms)"
  - id: SE06
    name: "Ex-dividend day premium"
    family: dividend_demand
    definition: "Own a dividend payer from the cum-day close to the ex-day (open or close), crediting the dividend; the price falls by less than the dividend."
    rebalance: "event-driven, checked daily"
    holding: "1 night to 1 session"
    sources:
      - "Henry-Koski 2017, JF (via 2014-draft summary, carried over)"
      - "Graham-Michaely-Roberts 2003; Zhang-Farrell-Brown 2008; Bali-Francis 2016 (abstracts, carried over)"
    evidence_tier: "T1 (numbers via PRACTITIONER summary)"
    verdict: WEAKENED
    after_publication: "Shrank 20 -> 10 -> 6 bp market-adjusted across 1999-2007 regimes; no US number after 2007."
    large_caps: "Henry-Koski figures are VW; institutions -6 bp after commissions."
    leg: long
    corr_notes: "Same events as SE05; pre-tax effect; a raw-price twin must also be credited with dividends."
    cost_sensitivity: high
    data: have
    lab_status: none
  - id: SE07
    name: "Dividend initiations"
    family: payout_signal
    definition: "Buy a stock after its first cash dividend in a long period (initiation or resumption), detected from the dividend history."
    rebalance: "event-driven"
    holding: "up to 12 months"
    sources:
      - "Michaely-Thaler-Womack 1995, JF 50(2) (abstract)"
      - "Chen-Zimmermann SignalDoc: DivInit, 1964-1988, t 3.37, EW (read today)"
      - "Boehme-Sorescu 2002, JF 57(2) (abstract)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "1927-1998: significant EW, insignificant VW, EW not robust across subsamples; drift may be chance (Boehme-Sorescu)."
    large_caps: "VW insignificant; initiations by large firms are rare (my inference)."
    leg: long
    corr_notes: "Payout signal; likely overlaps profitability and low-risk characteristics (my inference)."
    cost_sensitivity: low
    data: "have (dividend history from 2016 only, so the 'no dividend in N years' lookback is short)"
    lab_status: none
  - id: SE08
    name: "Dividend omissions"
    family: payout_signal
    definition: "Avoid (or short) a stock after it omits an expected dividend, detected when a predicted ex-date passes with no dividend."
    rebalance: "event-driven"
    holding: "up to 12 months"
    sources:
      - "Michaely-Thaler-Womack 1995, JF 50(2) (abstract)"
      - "Chen-Zimmermann SignalDoc: DivOmit, 1964-1988, t 6.33, negative sign, EW (read today)"
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "No opened test after the 1964-1988 sample (a dissertation on long-run negative returns is a search summary, UNVERIFIED)."
    large_caps: "None found; EW sample."
    leg: short
    corr_notes: "Rare and likely clustered in market stress (my inference); a long-only book can only avoid it."
    cost_sensitivity: low
    data: "have (omission inferred when an expected ex-date passes; announcement date missing)"
    lab_status: none
  - id: SE09
    name: "Post-split drift from the split ex-date"
    family: split_signal
    definition: "Buy a stock at or after its split ex-date (the date in the lab's corporate actions) and hold for months."
    rebalance: "event-driven"
    holding: "3 to 12 months"
    sources:
      - "Ikenberry-Rankine-Stice 1996, JFQA (abstract, carried over)"
      - "Boehme-Danielsen 2007, Financial Review 42(4) (abstract)"
      - "Gharghori-Nguyen, manuscript c. 2017 (full text via reader; venue not confirmed)"
      - "Walker 2021, IRFA; Chang-Lin-Luo-Ren 2019, MS (abstracts, carried over)"
    evidence_tier: T1
    verdict: DEAD
    after_publication: "Returns after the announcement do not persist past the split date (1950-2000); 2000-2011 BHAR 3.36% (t 1.61), no drift."
    large_caps: "Large caps 1.46% (t 1.06), mid caps -0.37%: none; drift only in small and micro caps."
    leg: long
    corr_notes: "Splits follow price run-ups and occur near 52-week highs (Li et al. 2023), so overlaps momentum; a one-day ex-day anchoring effect exists in abstracts only."
    cost_sensitivity: low
    data: "have (ex-dates and ratios; announcement dates missing)"
    lab_status: none
  - id: SE10
    name: "S&P 500 additions and deletions"
    family: rebalancing_flows
    definition: "After a stock leaves (or joins) the S&P 500, as seen in the monthly membership history, hold deletions (avoid additions) from the effective date onward."
    rebalance: "event-driven (monthly membership)"
    holding: "days to 12 months"
    sources:
      - "Greenwood-Sammon 2025, JF 80(2) (abstract, carried over)"
      - "Vijh-Wang 2022, Financial Management (abstract, carried over)"
      - "Patel-Welch 2017, RAPS (abstract, carried over)"
      - "Arnott-Brightman-Kalesnik-Wu 2023, FAJ (abstract; authors sell a deletions index)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Addition effect 7.4-7.6% (1990s) to 0.8% (2010-2020); migrations reversed sign in 2016-2020; reversion after effective dates in the 2000s."
    large_caps: "By construction large; demand more elastic for larger firms (Petajisto)."
    leg: "long deletions / avoid additions"
    corr_notes: "Deleted stocks are recent losers, so overlaps long-term reversal and value (my inference); few events inside a top-200 universe."
    cost_sensitivity: low
    data: "have (monthly membership; exact effective day and announcement date not held)"
    lab_status: none
  - id: SE11
    name: "8-K Item 7.01 (Regulation FD) post-filing drift"
    family: filing_event
    definition: "Buy a stock the session after it files an 8-K with Item 7.01 (investor-day or conference material) and hold for weeks."
    rebalance: "event-driven, checked daily"
    holding: "1 week to 3 months"
    sources:
      - "Lerman-Livnat 2010, RAST (2008 WP full text, carried over)"
      - "Cabrera-Kolokolova-Zhang 2025, WP (carried over)"
      - "Ben-Rephael-Da-Easton-Israelsen 2022, TAR (carried over)"
      - "Bushee-Taylor-Zhu 2023, TAR (carried over)"
    evidence_tier: "T1 (two-year sample; newer evidence working papers)"
    verdict: CONTESTED
    after_publication: "+0.29% over 30 days in 2005-2006 not repeated; post-event week +0.23% with no t (2011-2022); post-filing returns small (2010-2018)."
    large_caps: "No large-cap test; 2005-2006 sample tilted to small firms."
    leg: long
    corr_notes: "7.01 filings bundle with 10-Qs and earnings releases, so overlaps SE01; reversal after hyped conferences with insider selling."
    cost_sensitivity: medium
    data: have
    lab_status: "none (R001 REJECTED used Items 2.02, 4.02, 5.02 as a filter)"
  - id: SE12
    name: "8-K filing intensity"
    family: filing_event
    definition: "Each month rank stocks by the number of 8-Ks filed recently; hold the low-count group."
    rebalance: monthly
    holding: "1 month"
    sources:
      - "Zhao 2017, Management Science 63(5) (abstract, carried over)"
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Not found (no replication among 15 citing works on IDEAS)."
    large_caps: "Not seen; among large firms the count may track industry, e.g. frequent debt issuers (my inference)."
    leg: "long low-count"
    corr_notes: "Low-intensity firms have lower future volatility per the abstract, so it may overlap low-risk signals (my inference)."
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SE13
    name: "Late-filing notices (NT 10-K, NT 10-Q)"
    family: filing_event
    definition: "Avoid (or short) a stock after it files a late-filing notice."
    rebalance: "event-driven"
    holding: "up to about 3 to 6 months"
    sources:
      - "Bartov-Konchitchki 2017, Accounting Horizons (full text via reader, carried over)"
    evidence_tier: T1
    verdict: ALIVE
    after_publication: "Not re-tested; 2000-2008 filers."
    large_caps: "Median firm $183M; 0-2 events a year in the top 200."
    leg: short
    corr_notes: "Rare; overlaps distress and accruals signals (my inference)."
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: SE14
    name: "Month-end cash window in single stocks"
    family: month_payment_cycle
    definition: "Past-year losers are sold in [tau-9, tau-4] (one day later after T+1 from 28 May 2024); the long form buys the window's losers when it closes and holds through the turn of the month."
    rebalance: "monthly, on fixed days"
    holding: "about 4 to 8 sessions"
    sources:
      - "Nathan-Suominen-Tasa 2026, WP (full text, carried over)"
      - "Nathan-Suominen 2026 'Anomalies on a Schedule', WP (carried over)"
      - "Etula-Rinne-Suominen-Vaittinen 2020, RFS 33(1) (carried over)"
      - "Han-Han-Tian 2025, FRL (index level, carried over)"
      - "Cui-Kolokolova 2025, JCF (quarter-end, carried over)"
    evidence_tier: "T1 (core evidence a working paper)"
    verdict: CONTESTED
    after_publication: "Loser selling alive to 2025 and moved one day with T+1; losers' recovery after the window about 14 bp, not significant (t 0.75); index-level turn of month gone since 2001; quarter-end pumping gone since 2011."
    large_caps: "S&P 500 members -8.77 bp/day in window (t -2.71); VW stronger than EW."
    leg: "short (in-window losers); long (post-window rebound, contested)"
    corr_notes: "Calendar-wide: every stock trades on the same days, so it co-moves with index month-end flows (H004, H007 are index-level); sorts on 12-1 momentum, so overlaps momentum."
    cost_sensitivity: high
    data: have
    lab_status: "none at stock level; H003 REJECTED and H009 REJECTED (index and sector forms)"
  - id: SE15
    name: "Same-calendar-month return seasonality"
    family: calendar_behavioural
    definition: "Each month rank stocks by their average return in the same calendar month of past years; hold the top group."
    rebalance: monthly
    holding: "1 month"
    sources:
      - "Heston-Sadka 2008, JFE 87(2) (carried over)"
      - "Chen-Zimmermann SignalDoc: MomSeasonShort 1.15%/month t 7.6; MomSeason 0.67% t 5.35; 1965-2002 (read today)"
      - "Keloharju-Linnainmaa-Nyberg 2016 JF and 2021 JFE (carried over)"
      - "Jensen-Kelly-Pedersen 2023, JF (full text via reader)"
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Offset by seasonal reversals in the other months (Keloharju et al. 2021); the seasonality theme replicates poorly (secondary, carried over)."
    large_caps: "Original sample NYSE/AMEX EW; no large-cap-only result seen."
    leg: long
    corr_notes: "Overlaps SE05 at 12-month lags (dividend months recur; my inference); raised the in-sample tangency Sharpe 0.65 -> 0.74 (monthly units) in Jensen et al."
    cost_sensitivity: high
    data: "have (prices from 2016, so at most about ten annual lags)"
    lab_status: none
```

---

## Part B. What composites of stock signals did out of sample

### B.0 Table

Sharpe ratios annual unless stated. "LS" = long-short. "Long-only capture" = what the long leg earns of the long-short premium, where a paper measures it.

| Composite | Number of signals | Sample | Gross and net Sharpe | After publication / out of sample | Large caps | Long-only capture | Source | Tier |
|---|---|---|---|---|---|---|---|---|
| Seven US anomaly decile spreads, equal-weighted | 7 | 1951-2008 | Gross 1.67; net not given | 1.32 in 1999-2008 | No (EW deciles include microcaps) | Not measured | Hjalmarsson 2009, Fed IFDP 986 (full text, carried over) | T1 |
| Mispricing combination | 11 | 1965-2008 | LS 1.22% a month after high sentiment vs 0.52% after low (UNVERIFIED, search summary) | — | Not seen | Sentiment moves only the short legs; long legs unrelated to sentiment | Stambaugh-Yu-Yuan 2012, JFE 104(2) (abstract) | T1 |
| Mispricing factors MGMT and PERF | 11 in 2 clusters | Not seen | Not seen | — | Not seen | Sentiment predicts mainly the short legs | Stambaugh-Yuan 2017, RFS 30(4) (abstract) | T1 |
| Fama-MacBeth forecast, 15 characteristics, 10-year rolling slopes | 15 | Not seen | Forecast slope 0.74 (SE 0.07), forecast SD 0.87% a month; Sharpe not seen | Real-time construction | Not seen | Not seen | Lewellen 2015, CFR 4(1) (abstract) | T1 |
| Joint Fama-MacBeth on 94 characteristics | 94 → 12 independent → 2 | 1980-2014 | Hedge returns insignificant since 2003 outside microcaps | Sharp fall in 2003 | Non-microcaps: 12 before 2003, 2 after | — | Green-Hand-Zhang 2017, RFS 30(12) (abstract, carried over) | T1 |
| Neural net NN4 on 94 characteristics plus interactions | 94 (920 covariates) | Test 1987-2016 | VW decile LS **1.35** gross (EW 2.45); OLS-3 0.61 VW; net not given; VW turnover 126.8% a month; max drawdown 51.8% | Out of sample (training to 1974, validation to 1986) | Excluding stocks below the NYSE 20th percentile: 1.69 (text) | Top VW decile 1.75% a month raw (Sharpe 0.81), bottom −0.52%; long side 33-51% of the spread for market means of 0.6-1.0% a month (ARITHMETIC) | Gu-Kelly-Xiu 2020, RFS 33(5), Tables 7-8 (full text via reader) | T1 |
| Equal average of 11 ML forecasts | 11 methods | Test 1987-2016 | VW 1.33, EW 2.49 gross | Out of sample | — | — | Gu-Kelly-Xiu 2020 (as above) | T1 |
| ML signals with economic restrictions | Many | Not seen | Profitability "considerably" lower without microcaps, distressed stocks, high-volatility episodes; worse after costs | Holds in recent years | Weaker | "Still work in long positions" | Avramov-Cheng-Metzker 2023, MS 69(5) (abstract, carried over) | T1 |
| Regularized parametric portfolio | 51 (6 significant without costs, 15 with) | Out of sample May 1988-Dec 2014; bottom 20% by size excluded | **Net 1.356** (γ = 5; costs 35-60 bp after 2002), against VW 0.567, 1/N 0.482, 3-characteristic 0.675, 4-characteristic 1.072; gross not reported | Rolling 100-month estimation | No significant gain over VW in the largest size quintile (IA.30) | Long-short, levered (not measured) | DeMiguel-Martín-Utrera-Nogales-Uppal 2020, RFS 33(5), Tables 4-5 (accepted manuscript, full text via reader) | T1 |
| Tangency of 13 factor themes | 153 factors, 13 themes | US 1972-2020 | In sample 0.80 a month (≈2.8 a year); cross-validated 0.56 a month (≈1.9 a year); gross; weights fitted (ARITHMETIC: ×√12; monthly units as read) | Factor alphas 0.49% → 0.26% a month out of sample (−47%) | Capped VW; mega-cap replication 77.3%, large 79.8% | — | Jensen-Kelly-Pedersen 2023, JF (publisher's version, full text via reader) | T1 |
| Five factors (value, momentum, profitability, investment, low volatility), legs split | 5 | 1963-2018 | LS combination 0.86 (all caps), **0.53 (large caps)**; gross | Long legs beat short legs in both halves and every decade | Large caps: long legs 0.72, short legs 0.36 | Long legs' Sharpe above the LS Sharpe in large caps; best mix 97.5% long legs; long-leg alpha over short legs 0.67 (t 3.11, units as printed) | Blitz-Baltussen-van Vliet 2020, FAJ 76(4), Tables 1, 2, 4 (open-access version, full text via reader) | T1 (authors at Robeco) |
| Size, value, momentum, legs split | 3 | 1926-2011 US; about 40 years abroad | — | Variation over time "consistent with random chance" | Value weak among the largest; momentum unrelated to size | Long side: almost all of size, about 60% of value, about 50% of momentum | Israel-Moskowitz 2013, JFE 108(2) (abstract) | T1 |
| Average of 97 predictors | 97 | Original samples to about 2013 | 0.582% → 0.402% → 0.264% a month | −26% out of sample, −58% after publication | Declines larger in large, liquid stocks | — | McLean-Pontiff 2016, JF 71(1) (full text via reader) | T1 |
| Published against data-mined signals | About 200 published; 29,000 mined ratios | Publications 1980-2016 | — | About 50% retained after the sample, for both | — | — | Chen-Lopez-Lira-Zimmermann, arXiv 2212.10317 v7 (abstract) | T1 (WP) |
| 204 anomalies net of costs | 204 | Modern era | About 4 bp a month net, best about 10 bp | After publication | — | — | Chen-Velikov 2023, JFQA 58(3) (abstract, carried over) | T1 |
| 23 anomalies with cost mitigation | 23 | Not seen | Significant net spreads for most with under 50% monthly turnover; few above | — | Size, value, profitability have most capacity | — | Novy-Marx-Velikov 2016, RFS 29(1) (abstract) | T1 |
| Factor models judged after costs | 205 anomalies as test assets | Not seen | Ranking flips: FF5 with cash profitability has the highest net squared Sharpe | — | — | — | Detzel-Novy-Marx-Velikov 2023, JF 78(3) (abstract) | T1 |
| AQR Style Premia Alternative (live) | Multi-style, multi-asset | Oct 2013-Sep 2026 | **Net 0.54** | Live | — | LS at about 10× gross exposure | AQR fund page (carried over) | PRACTITIONER |
| AQR Large Cap Multi-Style (live) | Value, momentum, quality | Mar 2013-Nov 2026 | Net **13.63% a year against 13.74%** for the Russell 1000 (−0.11 points a year, ARITHMETIC) | Live | Large caps | Page: strategy changed 4 May 2026 and now uses long and short positions; earlier strategy not described | [AQR fund page](https://funds.aqr.com/funds/aqr-large-cap-multi-style-fund) | PRACTITIONER |
| Smart-beta ETFs | Various | Listing dates | About 3% a year on paper → 0.5-1% after listing | Live | — | Long-only | Huang-Song-Xiang 2024, JFQA (carried over) | T1 |

### B.1 Paper records (new today; carried-over items are in the 12-11 note)

**B1. McLean, R. D. and J. Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?"** *JF* 71(1):5-32. Peer-reviewed. [Gwern copy](https://www.gwern.net/doc/economics/2016-mclean.pdf), full text (via reader) today.
- 97 predictors; returns EW unless the original study was VW (only Ang et al. 2006). Microcap treatment not stated.
- **Average correlation across the 97 predictor portfolios: 0.033; median 0.018.** Highest within valuation predictors (0.058), lowest within market predictors (0.021).
- Table I: 0.582% a month in sample, 0.402% out of sample before publication, 0.264% after publication. The paper's headline figures, from regressions: −26% and −58%.
- **Table VII:** a predictor's beta on an index of other unpublished predictors is 0.748 (SE 0.027); after publication it falls by 0.674 (to about 0.074), and its beta on already-published predictors rises by 0.652 (SE 0.045). So published signals co-move with each other more.
- Table V: post-publication declines are larger for portfolios of large, liquid, low-idiosyncratic-risk stocks (size sum −1.202, p 0.003; dollar volume −0.844, p 0.000; idiosyncratic risk +2.017, p 0.000). The paper says five of six are significant; its own p-values show two of six are not at 5%.
- No combined-portfolio Sharpe reported.

**B2. Jensen, T. I., B. Kelly and L. H. Pedersen (2023), "Is There a Replication Crisis in Finance?"** *JF*. Peer-reviewed (AQR-affiliated authors). [Publisher's version at CBS](https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf), full text (via reader), all 160,000 characters in two passes.
- 153 factors, 93 countries; capped VW returns; tercile breakpoints from non-micro stocks; one-month holds. **No transaction costs.**
- **13 themes** by hierarchical clustering (Ward linkage, distance 1 − correlation of CAPM residual returns): accruals, debt issuance, investment, leverage, low risk, momentum, profit growth, profitability, quality, seasonality, size, short-term reversal, value. **Within-cluster average correlation above 0.5 in 9 of 13 clusters** (Figure IA.16); across-cluster correlation described only as low.
- US replication by size (EB method): mega 77.3%, large 79.8%, small 85.7%, micro 85.7%, nano 68.1%; overall 82.4%. Mega-micro rank correlation of alphas 73%.
- Out of sample: average alpha 0.49% a month in sample, 0.26% out of sample (−47%). Slopes of out-of-sample on in-sample alpha 0.26-0.57.
- Tangency portfolio of themes, US 1972-2020: in sample 0.80 against 0.13 for the market; cross-validated 0.56 (footnote 47). I read these as monthly (0.13 a month ≈ 0.45 a year is a plausible market Sharpe); that reading is mine. 10 of 13 themes get significant positive tangency weights; profitability, investment and size drop out.

**B3. Gu, S., B. Kelly and D. Xiu (2020), "Empirical Asset Pricing via Machine Learning."** *RFS* 33(5):2223-2273. Peer-reviewed (Kelly at AQR). [AQR-hosted copy](https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/Empirical-Asset-Pricing-in-Machine-Learning.pdf), full text (via reader); version not stated on the copy, sample matches the published one.
- March 1957-December 2016, almost 30,000 stocks (over 6,200 a month), 94 characteristics plus 74 industry dummies (920 covariates). Training 1957-1974, validation 1975-1986, test 1987-2016.
- Out-of-sample monthly R²: OLS on all covariates −3.46%; OLS-3 0.16%; NN3 0.40%; trees and nets 0.52-0.70% in large stocks (text).
- **Table 7, VW deciles, test period (monthly %, Sharpe annual):** NN4 top decile 1.75 (Sharpe 0.81), bottom −0.52, LS 2.26 (**Sharpe 1.35**); OLS-3 LS 0.94 (0.61); RF 0.98; GBRT 0.81; ENet 0.39.
- **Table 8:** VW turnover 58% a month (OLS-3) to 152% (ENet); NN4 126.8%; NN4 VW max drawdown 51.8%, worst month −33.0%.
- EW NN4 LS 2.45; excluding stocks below the NYSE 20th percentile 1.69 (Table A.10, cited in text, table not seen). Equal average of all 11 methods: EW 2.49, VW 1.33. S&P 500 timing: 0.77 against 0.51 for buy and hold.
- **No costs.** The earlier 12-11 note had the 1.35 as UNVERIFIED; it is now read in Table 7.

**B4. DeMiguel, V., A. Martín-Utrera, F. J. Nogales and R. Uppal (2020), "A Transaction-Cost Perspective on the Multitude of Firm Characteristics."** *RFS* 33(5):2180-2222, doi 10.1093/rfs/hhz085. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2180-2222..html), abstract; [accepted manuscript](https://eprints.lancs.ac.uk/id/eprint/133724/1/DMNU_Manuscript_InternetAppendix_2019_01_08.pdf), full text (via reader), 200,000 of 283,000 characters.
- January 1980-December 2014; NYSE, AMEX, Nasdaq; firms below the 20th size percentile and negative book-to-market removed; about 3,071 firms a month. 51 characteristics from Green-Hand-Zhang.
- Proportional costs falling from 3.3× to 1× by 2002: about 180 bp (smallest) to 100 bp (largest) in the 1980s, about 60 and 35 bp after 2002.
- Without costs, six characteristics are jointly significant (sue, retvol, agr, mom1m, gma at 5%; beta at 10%). **With costs, 15** (rd_mve, agr, sue, turn, retvol, std_turn, zerotrade, chatoia, chtx, beta, ps, gma, herf, mom1m, bm_ia). The abstract says "six to 15"; Section 6 compares five at 5% with 15.
- **Netting:** average monthly turnover 24.09% for characteristics traded alone against 6.71% for an equal-weighted combination of all 51 (−72%); trades across characteristics correlate 5.47%; combining the 15 cuts their marginal costs about 65%.
- **Table 5, out of sample May 1988-December 2014, net, annual Sharpe:** VW 0.567; 1/N 0.482; size/value/momentum 0.675; size/value/investment/profitability 1.072; regularized 51-characteristic **1.356** (turnover scaled to about 98% a month).
- **Large stocks:** the regularized portfolio beats VW significantly only in the four smallest size quintiles (IA.30); not in the largest.

**B5. Blitz, D., G. Baltussen and P. van Vliet (2020), "When Equity Factors Drop Their Shorts."** *FAJ* 76(4):73-99, doi 10.1080/0015198X.2020.1779560. Peer-reviewed; authors at Robeco, which runs long-only factor funds. [Open-access version](https://repub.eur.nl/pub/130144/Repub_130144_O-A.pdf), full text (via reader).
- July 1963-December 2018, US; Fama-French-style value, momentum, profitability, investment and a low-volatility factor; VW; legs are 50/50 big and small, hedged to a market beta of 1, so a "long leg" is the long portfolio's return over the market.
- All caps (Table 1): long legs Sharpe 1.10 combined; short legs 0.69; long-short 0.86.
- **Large caps (Table 4):** long legs **0.72**, short legs 0.36, long-short **0.53**. Long-leg alpha over the short legs 0.67 (t 3.11); short legs −1.95 (t −5.68); optimal allocation 97.5% long legs.
- Average pairwise correlations (Table 2, all caps): long legs −0.04; short legs 0.31; long-shorts 0.19.
- Costs discussed only qualitatively. Japan is the one region where short legs look slightly stronger.

**B6. Israel, R. and T. J. Moskowitz (2013), "The role of shorting, firm size, and time on market anomalies."** *JFE* 108(2):275-301, doi 10.1016/j.jfineco.2012.11.005. Peer-reviewed (AQR authors). [IDEAS](https://ideas.repec.org/a/eee/jfinec/v108y2013i2p275-301.html), abstract; [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/The-Role-of-Shorting-Firm-Size-and-Time-on-Market-Anomalies) and its two-page summary (via reader).
- Long positions: almost all of size, about 60% of value and about half of momentum profits (86 years US).
- "Shorting becomes less important for momentum and more important for value as firm size decreases." So in large stocks the short side matters more for momentum and less for value (my reading of the direction). The value premium is weak among the largest stocks; momentum shows no reliable relation with size.
- Little evidence that trading costs or institutional ownership changed the returns over time. Size-quintile numbers not seen.

**B7. Stambaugh, R. F., J. Yu and Y. Yuan (2012), "The short of it: Investor sentiment and anomalies."** *JFE* 104(2):288-302. Peer-reviewed. [EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:288-302), abstract. Each anomaly's long-short is more profitable after high sentiment; the short leg drives it; "sentiment exhibits no relation to returns on the long legs". The 1.22% against 0.52% a month (11 anomalies, 1965-2008) is a search summary: UNVERIFIED.

**B8. Stambaugh, R. F. and Y. Yuan (2017), "Mispricing Factors."** *RFS* 30(4):1270-1315, doi 10.1093/rfs/hhw107. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v30y2017i4p1270-1315..html), abstract. Two factors average rankings on 11 anomalies within the two clusters of greatest co-movement; with market and size they fit a large set of anomalies better than four- and five-factor models; sentiment predicts mainly their short legs. Sharpe ratios not seen (NBER PDF returned 403).

**B9. Lewellen, J. (2015), "The Cross-section of Expected Stock Returns."** *Critical Finance Review* 4(1):1-44, doi 10.1561/104.00000024. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/now/jnlcfr/104.00000024.html), abstract. Real-time composite forecasts from Fama-MacBeth slopes: with ten-year rolling slopes and 15 characteristics, forecasts have a cross-sectional SD of 0.87% a month and a predictive slope of 0.74 (SE 0.07). Size splits and portfolio Sharpe ratios not seen (all copies behind security checks).

**B10. Green, J., J. R. M. Hand and X. F. Zhang (2013), "The supraview of return predictive signals."** *Review of Accounting Studies* 18(3):692-730, doi 10.1007/s11142-013-9231-1. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v18y2013i3d10.1007_s11142-013-9231-1.html), abstract.
- More than 330 signals reported 1970-2010. Across 39 programmable signals, "the average cross-correlation of RPS returns is close to zero" and their average correlation with the market is reliably negative, so portfolios of signals "could have high Sharpe ratios" before costs. A random signal keeps a positive alpha against 5 others 62% of the time, against 25 others 32%.
- [CXO Advisory, 4 June 2012](https://cxoadvisory.com/big-ideas/overview-of-equity-return-predictors) (secondary, on the May 2012 draft): average pairwise correlation 0.06 EW and 0.07 VW across 33 signals, 1981-2010; with correlations of 0.10 or less a multi-signal gross Sharpe "can exceed 3.0".

**B11. Green, Hand and Zhang (2017)**, carried over (abstract; the UEA repository copy was behind an access wall today). 12 of 94 characteristics independent in non-microcaps over 1980-2014; **2 since 2003**; non-microcap hedge returns insignificant since 2003.

**B12. Freyberger, J., A. Neuhierl and M. Weber (2020), "Dissecting Characteristics Nonparametrically."** *RFS* 33(5):2326-2377. Peer-reviewed. [EconPapers, NBER w23227](https://econpapers.repec.org/RePEc:nbr:nberwo:23227), abstract. "Many of the previously identified return predictors do not provide incremental information"; nonlinearities matter; the method raises out-of-sample Sharpe ratios by 50% over linear panel regressions. The count of selected characteristics is not in the abstract.

**B13. Kozak, S., S. Nagel and S. Santosh (2020), "Shrinking the cross-section."** *JFE* 135(2):271-292, doi 10.1016/j.jfineco.2019.06.008. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v135y2020i2p271-292.html), abstract. Shrinking low-variance principal components gives a stochastic discount factor that works out of sample; a few characteristic factors (four- and five-factor models) do not summarise expected returns, but a few principal components do.

**B14. Light, N., D. Maslov and O. Rytchkov (2017), "Aggregation of Information About the Cross Section of Stock Returns: A Latent Variable Approach."** *RFS* 30(4):1339-1381, doi 10.1093/rfs/hhw102. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v30y2017i4p1339-1381..html), abstract. PLS estimates from 26 characteristics give a wide spread of realised returns and beat alternative techniques; anomalies share common components.

**B15. Han, Y., A. He, D. E. Rapach and G. Zhou (2024), "Cross-sectional expected returns: new Fama-MacBeth regressions in the era of machine learning."** *Review of Finance* 28(6):1807-1831, doi 10.1093/rof/rfae027. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/revfin/v28y2024i6p1807-1831..html), abstract. Over 200 characteristics; regularized Fama-MacBeth with forecast combination improves out-of-sample accuracy; "a relatively large number of characteristics matter". **Conflicts with Green-Hand-Zhang's 2 since 2003.**

**B16. Linnainmaa, J. T. and M. R. Roberts (2018), "The History of the Cross-Section of Stock Returns."** *RFS* 31(7):2606-2649, doi 10.1093/rfs/hhy030. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v31y2018i7p2606-2649..html), abstract. Out-of-sample tests backward and forward in time: most accounting anomalies have lower returns and Sharpe ratios, while their volatilities and **correlations with other anomalies rise**; most are likely data snooping.

**B17. Chordia, T., A. Subrahmanyam and Q. Tong (2014), "Have capital market anomalies attenuated in the recent era of high liquidity and trading activity?"** *JAE* 58(1):41-58, doi 10.1016/j.jacceco.2014.06.001. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jaecon/v58y2014i1p41-58.html), abstract. Most anomalies weakened; strategy returns "approximately halved" since decimalization; hedge-fund assets, short interest and turnover explain the decline.

**B18. Engelberg, J., R. D. McLean and J. Pontiff (2018), "Anomalies and News."** *JF* 73(5):1971-2001, doi 10.1111/jofi.12718. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v73y2018i5p1971-2001.html), abstract. 97 anomalies: returns 50% higher on corporate news days and six times higher on earnings announcement days; not higher on macro-news days; most consistent with biased expectations corrected by news. Both legs respond (search summary of the abstract wording).

**B19. Bowles, B., A. V. Reed, M. C. Ringgenberg and J. Thornock (2024), "Anomaly Time."** *JF* 79(5):3543-3579. Peer-reviewed. [BYU ScholarsArchive](https://scholarsarchive.byu.edu/facpub/8579), abstract. Anomaly returns are concentrated in the first month after the underlying information becomes public and fade soon after; June-formation conventions use stale data. An annualised 9.84% in the first month against 1.99% after four months, and a shift toward the first weeks in recent years, are from a secondary summary: UNVERIFIED.

**B20. Detzel, A., R. Novy-Marx and M. Velikov (2023), "Model Comparison with Transaction Costs."** *JF* 78(3):1743-1775, doi 10.1111/jofi.13225. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v78y2023i3p1743-1775.html), abstract. Without costs the q-factor and Barillas-Shanken six-factor models lead but do not span the achievable frontier across 205 anomalies; with costs, FF5 (and cash-profitability variants) has a significantly higher squared Sharpe. Ignoring costs favours high-cost factors.

**B21. Novy-Marx, R. and M. Velikov (2016), "A Taxonomy of Anomalies and Their Trading Costs."** *RFS* 29(1):104-147, doi 10.1093/rfs/hhv063. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v29y2016i1p104-147..html), abstract. A buy/hold spread is the best cost mitigation; most anomalies under 50% monthly turnover keep significant net spreads, few above; size, value and profitability have the most capacity; costs always raise data-snooping concerns.

**B22. Chen, A. Y., A. Lopez-Lira and T. Zimmermann, "Does Peer-Reviewed Research Help Predict Stock Returns?"** arXiv [2212.10317](https://arxiv.org/abs/2212.10317), v7 of 29 December 2025. Working paper. Abstract. Mining 29,000 accounting ratios for t > 2 gives predictability like peer-reviewed research; **about 50% persists after the original samples for both**; only research without a theoretical explanation shows signs of doing better.

**B23. Jensen, T. I., B. Kelly, S. Malamud and L. H. Pedersen (2022), "Machine Learning and the Implementable Efficient Frontier."** Swiss Finance Institute RP 22-63. Working paper. [IDEAS](https://ideas.repec.org/p/chf/rpseri/rp2263.html), abstract. ML forecasts that ignore trading costs lean on "fleeting small-scale characteristics" with poor net returns; learning weights with costs in the objective does better. [Inquire Europe, 22 April 2025](https://www.inquire-europe.org/news/in-case-you-missed-it-machine-learning-and-the-implementable-efficient-frontier/) (secondary) quotes Jensen that standard ML returns "actually become negative" after costs. No numbers opened.

**B24. AQR Large Cap Multi-Style Fund (QCELX).** [AQR fund page](https://funds.aqr.com/funds/aqr-large-cap-multi-style-fund), opened 2026-12-12. PRACTITIONER. A fund launched (26 March 2013) to run a value, momentum and quality composite in large caps; benchmark Russell 1000.
- To 30 November 2026: since inception **13.63% a year against 13.74%**; 10 years 14.56% against 14.42%; 5 years 14.53% against 11.02%; 1 year 19.11% against 8.42%. Net expense ratio 0.88% (adjusted 0.40%).
- The page says it now uses long and short positions and that returns before 4 May 2026 reflect prior strategies; it did not say what those were. AAII lists calendar years including −10.8% (2018) and −15.6% (2022) (search summary, UNVERIFIED).

### B.2 How many independent signals exist in large caps after 2005

| Count | What is counted | Universe, years | Source |
|---|---|---|---|
| **2** | Characteristics independently significant in joint Fama-MacBeth | Non-microcaps, 2003-2014 (12 in 1980-2014) | Green-Hand-Zhang 2017 (abstract) |
| 6 → 15 | Characteristics jointly significant in an optimal portfolio, without → with costs | Bottom 20% excluded, 1980-2014 | DeMiguel et al. 2020 |
| 13 themes; 10 with significant tangency weight | Clusters of 153 factors | US, capped VW, full sample | Jensen-Kelly-Pedersen 2023 |
| "Relatively large number" | Characteristics selected by regularized Fama-MacBeth | Over 200 characteristics | Han-He-Rapach-Zhou 2024 (abstract) |
| "A few" principal components | Factors needed for the SDF | Full sample | Kozak-Nagel-Santosh 2020 (abstract) |
| "Many ... do not provide incremental information" | Nonparametric selection | Full sample | Freyberger-Neuhierl-Weber 2020 (abstract) |
| 23 (ARITHMETIC) | Effective number of 97 predictors at average ρ = 0.033 | In-sample correlation | McLean-Pontiff; my arithmetic |

The only count specific to large stocks after the early 2000s is Green-Hand-Zhang's 2. The other counts pool decades, include smaller stocks, or are full-sample.

### B.3 Pairwise correlations of anomaly long-short returns

- 0.033 mean, 0.018 median, 97 predictors, mostly EW (McLean-Pontiff).
- "Close to zero" across 39 signals (Green-Hand-Zhang 2013, abstract); 0.06 EW and 0.07 VW across 33 signals, 1981-2010 (CXO, secondary).
- About 0.17 across seven EW US decile spreads, 1951-2008 (Hjalmarsson; computed while reading, carried over).
- 0.19 across five factor long-shorts; long legs −0.04; short legs 0.31 (Blitz et al.).
- Above 0.5 within 9 of 13 clusters (Jensen et al.).
- After publication: beta on other published predictors rises from about 0 to about 0.64 (McLean-Pontiff); out-of-sample correlations with other anomalies rise (Linnainmaa-Roberts).
- Rebalancing trades across 51 characteristics correlate 5.47% (DeMiguel et al.).

### B.4 Equal weights against fitted weights

- An equal average of 11 ML forecasts: VW 1.33, against 1.35 for the best single method, chosen after the fact (Gu-Kelly-Xiu).
- Fitted methods beat simpler ones in their own papers: PLS over alternatives (Light et al.); principal-component shrinkage (Kozak et al.); regularized parametric over 3- and 4-characteristic models (DeMiguel et al.); nonparametric over linear, +50% Sharpe (Freyberger et al.); rolling Fama-MacBeth slopes (Lewellen).
- Carried over: 1/N beats 14 optimised portfolios (DeMiguel-Garlappi-Uppal 2009); the forecast-combination puzzle; Kritzman et al. disagree.
- Fitted tangency weights lose about 30% of their Sharpe under cross-validation in Jensen et al. (0.80 → 0.56 a month; ARITHMETIC).
- **Verdict: CONTESTED.** No opened paper compares a fixed equal-weight z-score composite with IC-weighted or shrunk weights on the same large-cap, post-2005 data.

### B.5 Long-only capture

- Israel-Moskowitz: about 50% (momentum) to 60% (value) of the long-short return from the long side, all sizes; size almost entirely long.
- Blitz et al.: in large caps the market-hedged long legs have a higher Sharpe (0.72) than the long-short (0.53), with an optimal 97.5% in long legs. Return shares not printed.
- Gu-Kelly-Xiu: long side 33-51% of the VW neural-net spread (ARITHMETIC, for a market mean of 0.6-1.0% a month; the market mean is my assumption, not from the paper).
- Stambaugh-Yu-Yuan and Stambaugh-Yuan: sentiment-driven profits sit in short legs.
- Avramov-Cheng-Metzker: ML signals "still work in long positions".
- Carried over: Clarke-de Silva-Thorley put the transfer coefficient of a no-short, turnover-limited, cap-neutral book at 0.3.
- **Verdict: CONTESTED.** Half or more in Sharpe terms for classic factors in large caps; less than half for ML composites in return terms.

### B.6 Costs

- Combining nets trades: −72% turnover (DeMiguel et al.).
- Net composite Sharpe 1.36 (DeMiguel et al., with costs of 35-60 bp after 2002, outside the bottom 20%) but no significant gain in the largest quintile.
- High-turnover ML composites (about 127% a month) have no published net figure in the paper; the authors of the follow-up say standard ML net returns can turn negative (secondary).
- Average anomaly about 4 bp a month net, post-publication (Chen-Velikov).
- Model rankings flip after costs (Detzel et al.); low-turnover anomalies survive with a buy/hold spread (Novy-Marx-Velikov).
- The lab's earlier notes assume about 1 bp a side for top-200 stocks; the papers' cost models are far higher, so their net figures are conservative for that assumption (my inference; capacity and impact are not the lab's issue at its size).

### B.7 Funds launched to run composites

- AQR Style Premia (multi-asset, long-short): 0.54 net since 2013, with a −37% run in 2018-2020 (carried over).
- AQR Large Cap Multi-Style: about the Russell 1000 since 2013 (−0.11 points a year), ahead over 5 years, behind in 2018 and 2022 (calendar years UNVERIFIED).
- Smart-beta ETFs: about 3% a year on paper, 0.5-1% after listing (carried over).
- Bank alternative-beta indices: median Sharpe −73% from backtest to live (carried over, secondary).

### B.8 Arithmetic for a composite of event signals (ARITHMETIC; equal weights, equal per-signal Sharpe, equal pairwise ρ)

| N | ρ | Effective bets | Composite Sharpe at per-signal 0.2 | at 0.3 | at 0.5 |
|---|---|---|---|---|---|
| 15 | 0.033 | 10.3 | 0.64 | 0.96 | 1.60 |
| 15 | 0.10 | 6.3 | 0.50 | 0.75 | 1.25 |
| 15 | 0.20 | 4.0 | 0.40 | 0.60 | 0.99 |
| 15 | 0.50 | 1.9 | 0.27 | 0.41 | 0.68 |
| 5 | 0.19 | 2.8 | 0.34 | 0.51 | 0.84 |

- Post-publication: multiply per-signal Sharpe by about 0.42-0.53 (McLean-Pontiff −58%; Jensen et al. −47%; Chen et al. about 50% retained), if return decay carries over to Sharpe one for one (an assumption).
- Long-only: multiply by the capture share (about 0.5 in return terms) unless the long leg's Sharpe is the relevant one (Blitz et al.).
- Several catalog signals share dates (earnings season, dividend calendars, month-end), so their realised ρ in calendar time can exceed the ρ of their averages (my inference; the 12-11 note's Part 6 shows the same for timing rules on one fund).

---

## Verdicts in one place

| Idea | Verdict | One line |
|---|---|---|
| SE01 earnings announcement premium | CONTESTED | Large to 2004; after 2004 working papers disagree between about zero and 0.23-0.30% a week in the largest stocks |
| SE02 pre-announcement window | WEAKENED | The old pre-window premium is absent in newer large-cap work |
| SE03 price-based post-earnings drift | DEAD | No drift in large stocks since 2006; news priced within seconds |
| SE04 late against predicted date | ALIVE | In sample; no post-publication or large-cap test |
| SE05 dividend month premium | ALIVE | t = 16 to 2011 and replicated abroad; no US test since |
| SE06 ex-day premium | WEAKENED | Shrank to 6 bp by 2007; no later US figure |
| SE07 dividend initiations | WEAKENED | VW insignificant and EW fragile (1927-1998) |
| SE08 dividend omissions | ALIVE | Strong in 1964-1988 EW data; never re-tested; short side |
| SE09 split ex-date drift | DEAD | None in large caps and none in 2000-2011 |
| SE10 S&P 500 changes | WEAKENED | Under 1% in 2010-2020; migrations reversed |
| SE11 Item 7.01 drift | CONTESTED | Two-year sample against small post-filing returns after 2010 |
| SE12 8-K intensity | ALIVE | In sample only |
| SE13 late-filing notices | ALIVE | Short side, small firms, rare in the top 200 |
| SE14 month-end window, rebound leg | CONTESTED | Selling leg alive to 2025; rebound of past-year losers not significant |
| SE15 same-month seasonality | CONTESTED | Strong originally; offset by seasonal reversals |
| Combining many stock signals raises the backtest Sharpe | ALIVE | 1.35-1.9 out of sample in broad universes against 0.3-0.9 for single anomalies |
| Composite edge survives after publication | WEAKENED | About half survives; correlations among published signals rise |
| Composite edge in large caps after 2003-2005 | CONTESTED | 2 independent characteristics and insignificant hedge returns (Green et al.) against 77% mega-cap replication (Jensen et al.) and 0.53 for a large-cap five-factor long-short to 2018 (Blitz et al.) |
| Combining nets trades and cuts costs | ALIVE | −72% turnover; 15 characteristics significant with costs |
| Long-only top quantile captures most of the premium | CONTESTED | Yes in Sharpe terms for classic factors in large caps; about half or less in return terms |
| Fitted weights beat equal weights | CONTESTED | Equal average of 11 ML forecasts ≈ best single method; fitted methods win in their own papers |
| Live composite funds beat their benchmarks net | WEAKENED | 0.54 net (multi-asset long-short); large-cap multi-style about equal to the Russell 1000 over 13.7 years |

## State variables named by the literature

- **Investor sentiment:** anomaly profits higher after high sentiment, through short legs (Stambaugh-Yu-Yuan; Stambaugh-Yuan).
- **Information days:** earnings days (six times) and news days (+50%) (Engelberg-McLean-Pontiff); the first month after information release (Bowles et al.).
- **Publication status and time since publication** (McLean-Pontiff; Chen et al.; Jensen et al.); the **2003 break** (Green-Hand-Zhang); **decimalization, hedge-fund assets, short interest, turnover** (Chordia-Subrahmanyam-Tong).
- **Firm size and microcap inclusion** (Green-Hand-Zhang; Avramov-Cheng-Metzker; DeMiguel et al. IA.30; Gharghori-Nguyen for splits; Jensen et al. size groups).
- **Turnover and trading costs** (Novy-Marx-Velikov; Detzel et al.; DeMiguel et al.; Jensen-Kelly-Malamud-Pedersen).
- **Position in the earnings season** (initial reporters; Gutierrez-Pfiffer, carried over) and **lateness against the predicted date** (Johnson-So; Savor-Wilson).
- **Dividend demand:** low interest rates and poor market returns (Hartzmark-Solomon 2019, carried over).
- **Settlement lag** (T+1 from 28 May 2024) for the month-end window (Nathan-Suominen-Tasa).
- **Index-change type:** migration against direct addition (Vijh-Wang; Greenwood-Sammon).
- **Repeat splitting** (Walker; Gharghori-Nguyen).

## Conflicting findings

- **Independent signals since 2003:** 2 (Green-Hand-Zhang) against "a relatively large number" (Han-He-Rapach-Zhou) and 15 with costs (DeMiguel et al., 1980-2014).
- **Replication in large stocks:** 77-80% in mega and large caps (Jensen et al.) against insignificant non-microcap hedge returns since 2003 (Green-Hand-Zhang) and declines larger in liquid stocks (McLean-Pontiff).
- **Where the premium sits:** long legs (Blitz et al.; Israel-Moskowitz for size and value) against short legs (Stambaugh-Yu-Yuan; Gu-Kelly-Xiu deciles).
- **Why returns decay:** publication-informed trading (McLean-Pontiff) against data mining (Linnainmaa-Roberts; Chen et al. find mined and published signals decay alike).
- **Earnings announcement premium after 2004:** about zero (Heitz et al.) against alive in the largest stocks (Ogneva et al.).
- **Dividend initiations:** drift (Michaely-Thaler-Womack) against chance (Boehme-Sorescu).
- **Splits:** year-long drift (Ikenberry et al.) against none past the split date (Boehme-Danielsen) and none in large caps or after 2000 (Gharghori-Nguyen).
- **Fitted against equal weights:** see B.4.

## Could not verify, or not chased

- **NBER PDFs (403 today):** Stambaugh-Yu-Yuan (w16898) and Stambaugh-Yuan (w21533) numbers; Freyberger et al.'s count of selected characteristics.
- **Lewellen (2015):** sample period, size splits and portfolio Sharpe ratios (ResearchGate and typeset copies behind security checks).
- **Green-Hand-Zhang (2017) full text:** the UEA copy was behind an access wall; numbers remain abstract-level.
- **Brandt et al. (2008):** no page opened; search summary only.
- **Martineau (2022):** whether the announcement-return measure was tested (abstract silent).
- **Jensen et al.:** I read the tangency Sharpe ratios as monthly from the summariser's text; the figure itself was not seen.
- **Gu-Kelly-Xiu:** the excluded-microcap 1.69 is cited in the text (Table A.10 not seen); the AQR copy's version is not stated.
- **Blitz et al.:** units of the 0.67 alpha (t 3.11) not confirmed.
- **Israel-Moskowitz:** size-quintile shares not seen.
- **Gharghori-Nguyen:** venue, year and peer-review status not confirmed.
- **Bowles et al.:** the 9.84% and 1.99% figures (secondary).
- **QCELX:** the strategy before May 2026 and calendar-year returns (AAII, search summary).
- **Jensen-Kelly-Malamud-Pedersen:** no net Sharpe numbers opened.
- **Chen-Zimmermann post-publication returns per signal** (DivSeason, AnnouncementReturn, DivInit, DivOmit, MomSeason): not in the signal document; I did not compute them from their portfolio files, since that would be a backtest.
- **Not chased:** Patton-Weller (2020) on real-world implementation costs; Frazzini-Israel-Moskowitz on anomaly trading costs; Kelly-Pruitt-Su (IPCA); Engelberg-McLean-Pontiff-Ringgenberg (2023, JFQA) on systematic information in predictors; any post-2011 US dividend-month test; any 2020s mega-cap split study.
