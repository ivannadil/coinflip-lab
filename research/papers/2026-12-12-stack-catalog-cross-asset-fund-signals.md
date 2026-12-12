# Literature catalog for the stack: signals for trading asset-class funds at daily or slower frequency, composites of such signals, and extra funds that would add independent breadth

_Compiled 2026-12-12 by the literature scout for the stacking direction. Paper research only: nothing here is a lab backtest, and nothing trades. I did not open `research/memory/` or `research/reports/`, and I looked at no backtest result of the lab. Verdicts below come from the literature only; the lab's own rejections are listed but were not used to grade anything._

## Graveyard check first

`STRATEGY_REGISTRY.md` (236 trials recorded) has no row that stacks many cross-asset signals with fixed weights, so the stacking mechanism itself is not a rejected idea. But many single rules in this catalog, or close relatives, were tested one at a time. Per the brief, **no signal is dropped because the lab rejected it**; the registry status is recorded in each entry and in the YAML.

| Registry id | Status | Catalog entry it touches |
|---|---|---|
| H022 (five asset-class funds above their ten-month average) | REJECTED | XA01 (same trend family per Levine-Pedersen), XA02, XA07 |
| H026 (three sector funds nearest their 52-week highs, six-month hold) | REJECTED | XA04 (related, not the same rule) |
| H009 (three strongest sectors, D−10 to D−5 before month-end) | REJECTED | XA04, XA24 (related) |
| H036 (sector combination forecast from last-month returns) | REJECTED | XA24 (related), XA04 |
| H038 (SPY with a profit/loss step-aside rule) | REJECTED | XA01 (related) |
| H039 (IEF while 10y−3m > 0, else bills) | REJECTED | **XA11 is this rule** |
| H035 (SPY/IEF vote of a credit signal and the T-bill rate) | REJECTED | XA12, XA23 (related inputs) |
| H003 (SPY turn of the month) | REJECTED | **XA17** (same rule on SPY) |
| H007 (TLT last three sessions of the month) | SHADOW | **XA18 is this rule** |
| H004 (month-end rebalancing flow, SPY against IEF) | SHADOW | **XA19 is this family** |
| H005, H006 (pre-FOMC SPY), H023 (FOMC even weeks), H027 (pre-FOMC TLT), H024 (post-FOMC TLT) | REJECTED | XA20 |
| H011 (SPY before market holidays) | REJECTED | **XA21** |
| H016 (stocks November to April) | INSUFFICIENT_DATA | **XA15** |
| H030 (EFA overnight after a SPY fall) | REJECTED | XA25 (different lead-lag) |
| H041 (equal-risk stack of H038, H039, H040) | REJECTED | composites section |

## Earlier notes this builds on (items taken from them are marked "carried over" and were not re-opened today)

- `2026-12-11-trend-following-century-and-long-only.md`: HOP, MOP, Kim-Tse-Wald, Huang et al., Levine-Pedersen, Baltas-Kosowski, Faber, Zakamulin, Durham, Pitkäjärvi et al., SG Trend Index, AQMIX.
- `2026-12-11-carry-across-assets-and-bond-term-premium.md`: KMPV "Carry" (full text read there), Ilmanen et al. 2021 carry tables (full text read there), Andreasen et al., Thornton-Valente, Bauer-Hamilton, credit carry, FRED series and start dates.
- `2026-12-11-strongest-untested-long-only-effects.md`: KLN seasonality at index level, Durham re-tests, Pitkäjärvi, GWZ rows.
- `2026-12-11-signal-stacking-and-realistic-sharpe.md`: fundamental law, AMP, AIIM, Ilmanen, live AQR funds, decay, long/flat overlap arithmetic. Format, tiers and verdict words follow this note.
- `2026-11-29-lead-lag-among-the-funds.md`, `2026-11-29-regime-variables-volatility-credit-dispersion.md`, `2026-11-29-combination-forecasts-and-votes.md`, `2026-11-29-behavioural-calendars.md`, plus `2026-11-21-calendar-overnight-and-flow-effects.md` and `2026-11-29-macro-release-drift.md` for turn of month, pre-FOMC, FOMC cycle, pre-holiday and Halloween.

## How to read this file

- **Opened** means I loaded a page today that confirms authors, year and title (IDEAS, EconPapers, a journal, firm or fund page). **No PDF rendered in this run** (WebFetch returned compressed binary for the AQR, NYU and EFMA PDFs, and the local reader lacks `pdftoppm`). So every peer-reviewed paper opened today was read as an **abstract only**; numbers beyond abstracts come from opened secondary pages, marked **(secondary)**.
- **(search summary)** means a search-engine summary of a page I did not open. It is **UNVERIFIED**.
- **Evidence tiers** (as in the stacking note): **T1** published evidence (journal, NBER, Federal Reserve); **PRACTITIONER** (firms, blogs, vendors, fund pages, Quantpedia, CXO); **ARITHMETIC** (my calculation, labelled); **HEARSAY** (unconfirmed press).
- **Verdict basis.** Each verdict answers: how has this signal held up **after 2008, in a form the lab could trade (liquid ETFs, daily or slower)**? Where no post-2008 ETF evidence exists, it leans on the latest evidence in any form and says so. Words: ALIVE, WEAKENED, CONTESTED, DEAD.
- Sharpe ratios are annual. **Gross** = before costs and fees; **net** = after. "LS" = long-short.

## Notation used in the definitions (also used in the YAML)

- `P_i(d)`: adjusted close of fund i at session d. `ME(m)`: last session of calendar month m; `ME(m-k)` is k month-ends earlier.
- `R_i(a,b) = P_i(b)/P_i(a) - 1`.
- `RF(a,b)`: cumulative T-bill return over sessions in (a, b], approximated as the product of (1 + IRX/100/252) using the prior session's 13-week T-bill rate. (^IRX is a discount-basis yield; the lab's own cash convention may differ.)
- `XR_i(a,b) = R_i(a,b) - RF(a,b)`. `sigma_i(d,n)`: annualised standard deviation of fund i's daily returns over the n sessions ending at d.
- Fund sets: **A** = {SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD} (one or two funds per asset class); **E** = {SPY, QQQ, IWM, DIA, EFA, EEM}; **S** = the nine sector SPDRs; **T** = {SHY, IEF, TLT}; **G** = {SPY, EFA, EEM} (the only "country" funds held).
- Signals use closes through the signal session; positions change at the next session's close unless the lab's conventions say otherwise. Long-only "cash" = T-bill accrual. A fund enters a ranking only once it has the history the signal needs.

---

## What this means for the stack (facts about the evidence, not recommendations)

1. **Verdict count, after 2008 in liquid ETFs: 25 signals — 3 ALIVE, 10 WEAKENED, 11 CONTESTED, 1 DEAD.** All three ALIVE entries rest on in-sample or thin out-of-sample evidence (XA10 Treasury curve carry, tested to 2012; XA15 Halloween, out of sample to 2017; XA19 month-end rebalancing flow, in sample to 2023).
2. **The large published composite Sharpe ratios are long-short, levered, futures-based and gross.** Value plus momentum "everywhere" 1.45 (AMP 2013, carried over); global carry 1.20 (KMPV, carried over); diversified TSMOM about 1.3 (MOP, secondary, carried over); four styles about 1.7 (AIIM 2015, UNVERIFIED, carried over). The live long-short funds built on them earned **0.54 net** (QSPIX, 2013-2026) and **0.31 net** (AQMIX, 2010-2026); the SG Trend Index **0.36** (2000-2026) (all carried over).
3. **Long-only ETF composites, live.** The one live, long-only ETF-of-ETFs built on two of these signals (relative momentum plus trend over 50+ ETFs) with a ten-year record, the Cambria Global Momentum ETF (GMOM, launched November 2014), returned **7.7% a year net over the ten years to 31 October 2026, against 7.9% for its Morningstar category**, with a standard deviation of 11.0% (AAII, opened). ARITHMETIC: (7.7 − 2.48) / 11.0 ≈ **0.47** Sharpe, using AQR's ten-year T-bill figure of 2.48% (carried over; the windows differ by one month). Faber's single trend rule on five asset classes, re-run unchanged out of sample for January 2006 to March 2025, had a Sharpe of **0.68 gross** (Concretum, PRACTITIONER, carried over). **The best-supported number for a long-only multi-signal ETF composite out of sample is a net Sharpe of about 0.5, no better than its peer category.**
4. **What removing the short side does.** In stocks, long positions supply about 60% of value profits and half of momentum profits (Israel-Moskowitz 2013), and most of the added value of five factors (Blitz-Baltussen-van Vliet 2020). For trend, removing volatility scaling makes TSMOM look like buy-and-hold (Kim-Tse-Wald 2016, carried over). For carry and betting against beta, the published premium is built with shorts and leverage to beta 1; a long-only version holds only the "cheap" or "low-risk" leg, unlevered.
5. **The lab's 21 funds are few independent bets.** Monthly correlations over 2008-2026 (Portfolio Visualizer, PRACTITIONER, opened): S&P 500 with EFA 0.87, with EEM 0.76, with HYG 0.74; IEF with TLT 0.92; S&P 500 with GLD 0.09; S&P 500 with IEF −0.06. My reading (not a computed eigenvalue count): the funds behave like about four clusters (equities including HYG; Treasuries; investment-grade credit between them; gold). The futures literature's breadth comes from commodities and currencies, which the lab lacks apart from GLD.
6. **Many catalog entries share funds, inputs or direction.** XA01, XA02, XA07 and XA25 are all trend-type long/flat rules on equities; XA06, XA10, XA11 and XA18 are all bets inside the Treasury sleeve; XA16 cuts exposure when volatility is high while XA22 adds it when VIX is high. Long/flat rules on the same fund correlate at about √(p1·p2) even with independent signals (stacking note, ARITHMETIC). ARITHMETIC illustration with hypothetical inputs: 25 streams of Sharpe 0.3 combine to 0.81 at average correlation 0.1, 0.62 at 0.2 and 0.42 at 0.5.
7. **Calendar entries (XA15, XA17-XA21) are few events a year with mostly weak post-publication records.** Turn of the month has "vanished since 2001" at index level (Han-Han-Tian 2025, carried over); the pre-FOMC drift faded after 2015 (Kurov-Wolfe-Gilbert, carried over). Halloween is the one with peer-reviewed out-of-sample tests that held (published 2013 and 2021; the later one runs to April 2017).
8. **Decay applies to almost every entry.** Out of sample −26% and post-publication −58% across 97 predictors (McLean-Pontiff, carried over); about −30% for the four style premia (Ilmanen et al. 2021, carried over); country and industry anomalies declined to 2018, "mainly through value and reversal" (Zaremba et al. 2020, carried over). Country-ETF momentum alpha turned negative after 2008/09 in a practitioner test (Du 2024).
9. **Data gaps.** XA09 needs fund distribution history (or raw closes beside adjusted closes); XA10 needs FRED constant-maturity yields and fund durations; XA12 needs FRED BAA10Y. Everything else is computable from the lab's closes, VIX, ^IRX, T10Y3M and its FOMC-date file.

---

## Summary table of the catalog

| Id | Signal | Family | Verdict (post-2008, ETFs) | Best evidence tier | Lab status | Data |
|---|---|---|---|---|---|---|
| XA01 | Slow time-series momentum (12-month) | trend | WEAKENED | T1 (LS futures, gross) | H022 REJECTED (same family) | have |
| XA02 | Fast time-series momentum (1-month) | trend | WEAKENED | T1 (gross); preprints | none (H022 family) | have |
| XA03 | Cross-asset relative momentum (12-1) | cross-sectional momentum | WEAKENED | T1 (LS, gross) | none | have |
| XA04 | Sector (industry) momentum (6-month) | cross-sectional momentum | CONTESTED | T1 abstracts; PRACTITIONER | H026/H009/H036 REJECTED (related) | have |
| XA05 | Country momentum among SPY/EFA/EEM | cross-sectional momentum | WEAKENED | T1 abstracts; PRACTITIONER | none | have |
| XA06 | Treasury-curve momentum, risk-neutral | cross-sectional momentum | CONTESTED | T1 (one author) | none | have |
| XA07 | Bond trend as a filter for equities | lead_lag / trend | CONTESTED | T1 (one paper, gross) | none (H022 rescue type) | have |
| XA08 | Five-year reversal ("value") across asset classes | value | WEAKENED | T1 (LS, gross) | none | have |
| XA09 | Equity-index yield (dividend yield) value/carry | value / carry | WEAKENED | T1 | none | missing: distributions |
| XA10 | Treasury curve carry (duration-adjusted) | carry | ALIVE | T1 (full text, in sample) | none | missing: FRED yields, durations |
| XA11 | Term-spread timing of IEF | carry | WEAKENED | T1 | **H039 REJECTED** | have |
| XA12 | Credit-spread timing of LQD against IEF | carry | CONTESTED | T1 (in sample) | H035 REJECTED (related) | missing: BAA10Y |
| XA13 | Defensive / betting against beta across funds | defensive | CONTESTED | T1 | none | have |
| XA14 | Same-calendar-month seasonality | seasonality | WEAKENED | T1 | none | have |
| XA15 | Halloween (November-April) in equity funds | seasonality | ALIVE | T1 (out of sample) | H016 INSUFFICIENT_DATA | have |
| XA16 | Volatility-managed exposure | volatility timing | CONTESTED | T1 | none | have |
| XA17 | Turn of the month in equity funds | calendar / payment cycle | DEAD | T1 | **H003 REJECTED** | have |
| XA18 | Month-end Treasury duration extension | bond index flows | CONTESTED | working paper | **H007 SHADOW** | have |
| XA19 | Month-end 60/40 rebalancing flow | rebalancing flows | ALIVE | NBER WP (in sample) | **H004 SHADOW** | have |
| XA20 | FOMC cycle (even weeks, incl. pre-FOMC) | event risk premium | WEAKENED | T1 | H023, H005, H006, H027 REJECTED | have |
| XA21 | Pre-holiday sessions in equity funds | calendar | CONTESTED | T1 (old) | **H011 REJECTED** | have |
| XA22 | VIX level as an equity timer | macro timing | CONTESTED | T1 (conflicting) | H006 REJECTED (related) | have |
| XA23 | Relative T-bill rate as an equity timer | macro timing | WEAKENED | T1 (GWZ) | H035 REJECTED (related) | have |
| XA24 | One-month sector momentum or reversal | short-term cross-ETF | CONTESTED | T1 (conflicting) | H036, H009 REJECTED (related) | have |
| XA25 | LQD's last month as an SPY timer | lead_lag | CONTESTED | PRACTITIONER (in sample) | none | have |

---

## Per-signal entries

### Trend and momentum

**XA01. Slow time-series momentum (12-month).**
- Carried over (trend note): Moskowitz-Ooi-Pedersen 2012 (*JFE* 104(2)): 58 futures, significant TSMOM in each, gross Sharpe about 1.31 (secondary). Hurst-Ooi-Pedersen 2017 (*JPM*): 67 markets 1880-2016, per-market gross Sharpe about 0.4, net positive in every decade, each lookback (1, 3, 12 months) positive in every decade. Levine-Pedersen 2016 (*FAJ*): TSMOM and moving-average crossovers are "equivalent representations".
- Carried over, the critics: Huang-Li-Wang-Zhou 2020 (*JFE*): little asset-by-asset predictability; TSMOM about equal to a "time-series history" rule. Kim-Tse-Wald 2016: unscaled TSMOM ≈ buy-and-hold. Baltas-Kosowski (SSRN 2140091; Imperial record opened in the trend note): post-2008 weakness from "an increased level of pairwise correlations"; Baltas: volatility-parity trend Sharpe 1.31 (1988-2013) but 0.31 (2009-2013) (secondary).
- Long-only multi-asset (carried over): Faber five assets 1973-2012, Sharpe 0.73 vs 0.44 gross; unchanged out of sample 2006-March 2025, 0.68 gross (PRACTITIONER). Zakamulin 2014: at best marginally better risk-adjusted performance, from a few deep bear markets.
- After publication: SG Trend Index 2000-2026 Sharpe 0.36; −20.7% (2015-2021) and −20.4% (2024-25) drawdowns; AQMIX 0.31 net (carried over).
- **Verdict: WEAKENED.** Robust over two centuries in diversified long-short futures; much weaker net after 2008; long-only it mainly cuts drawdowns in slow bear markets.

**XA02. Fast time-series momentum (1-month lookback).**
- Carried over: HOP: the 1-month lookback alone is positive in every decade to 2016, but adding a one-month skip worsens results most for short lookbacks. Lempérière et al. 2014 (arXiv 1404.3274): "shorter trends have clearly weakened" while long trends show no statistical decline. Kurth et al. 2026 (arXiv 2607.01550, preprint): since about 2009 trend P&L on small-tick contracts "collapsed... across all signal horizons". Benhamou et al. 2025 (arXiv 2507.15876): short-term trend sleeve Sharpe 0.20 against 0.39 long-term, 2010-2025.
- **Verdict: WEAKENED** (DEAD on small-tick futures per one preprint). Positive but small after 2009 in the one replication with numbers.

**XA03. Cross-asset relative (cross-sectional) momentum, 12-1 months.**
- Carried over: AMP 2013 (*JF* 68(3)): momentum premia in all eight markets and asset classes, gross LS. Geczy-Samonov 2015 (secondary): 215 years; country equities 0.88% a month, bonds 0.13%, multi-asset 0.45% a month gross; many negative ten-year spells; cross-class momentum correlations "have recently risen". Blitz-van Vliet 2008: 12 asset classes 1986-2007, about 12% a year LS on value plus momentum. Goyal-Jegadeesh 2018 (*RFS*): risk-scaled cross-sectional strategies "clearly outperform" time-series ones across asset classes.
- New, PRACTITIONER: Faber, "Relative Strength Strategies for Investing" (SSRN 1585517), via [Quantpedia](https://quantpedia.com/strategies/asset-class-momentum-rotational-system) (opened, secondary): top 3 of 5 asset classes by 12-month return, 1973-2009: 14.49% a year, volatility 11%, **Sharpe 0.78**, maximum drawdown −47.77%, costs excluded. Quantpedia adds that ETF momentum strategies "began to show signs of waning" after about 2010.
- New, PRACTITIONER: Jiang Du, "Robustness Testing of Country and Asset ETF Momentum Strategies", [Quantpedia, 20 Feb 2024](https://quantpedia.com/robustness-testing-of-country-and-asset-etf-momentum-strategies/) (opened). Liquid asset ETFs (SPY, EEM, EFA, VNQ, AGG, GLD, DBC, IWM): holding 1 or 2 ETFs gave **negative** alpha against the equal-weight universe; holding 3 to 7 gave **positive but small** alpha. Fees set to zero; numbers only in charts; sample dates not stated.
- New, PRACTITIONER: Antonacci, "Optimal Momentum" (2011), via [CXO, 4 May 2011](https://www.cxoadvisory.com/momentum-investing/which-kind-of-etf-momentum-is-best) (opened): 2003-2010 ETF data, six-month ranking, 0.2% switching cost. Geographic momentum Sharpe 0.64; with Treasury ETFs added 1.12; with gold too 1.31. "The basic sample period is very short for reliable inference."
- **Verdict: WEAKENED.** Two centuries of gross LS evidence; in liquid asset-class ETFs after 2008 the long-only top-k edge over equal weight is small and depends on holding at least three funds.

**XA04. Sector (industry) momentum.**
- New, T1: Moskowitz-Grinblatt 1999, "Do Industries Explain Momentum?", *JF* 54(4):1249-1290, doi 10.1111/0022-1082.00146 ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v54y1999i4p1249-1290.html), opened, abstract only). "A strong and prevalent momentum effect in industry components of stock returns" that accounts for much of stock momentum; industry momentum strategies "appear highly profitable" after size, book-to-market, stock momentum and microstructure controls. That the effect is strongest at a one-month horizon is a (search summary) of a later paper, **UNVERIFIED**. Sample period not on the opened page.
- New, T1: Andreu-Swinkels-Tjong-A-Tjoe 2013, "Can exchange traded funds be used to exploit industry and country momentum?", *Financial Markets and Portfolio Management* 27(2):127-148, doi 10.1007/s11408-013-0207-8 ([IDEAS](https://ideas.repec.org/a/kap/fmktpm/v27y2013i2p127-148.html), opened, abstract only). With actual ETF prices, country and industry momentum earned **about 5% a year** excess return; not explained by Fama-French exposures; daily average bid-ask spreads "substantially below" break-even costs. Sample period not on the page.
- New, T1: Vanstone-Hahn-Earea 2021, "Industry momentum: an exchange-traded funds approach", *Accounting and Finance* 61(3):4007-4024, doi 10.1111/acfi.12724 ([IDEAS](https://ideas.repec.org/a/bla/acctfi/v61y2021i3p4007-4024.html), opened, abstract only): sector-ETF industry momentum "performs very differently" from stock momentum; a group of sector-ETF momentum portfolios performs strongly after risk controls. No numbers on the page.
- New, T1 (conflicting mechanism): Arnott-Kalesnik-Linnainmaa-Ramadorai 2023, "Factor Momentum", *RFS* 36(8):3034-3070, doi 10.1093/rfs/hhad006 ([IDEAS](https://ideas.repec.org/a/oup/rfinst/v36y2023i8p3034-3070..html), opened): momentum in industry-neutral factors "explains industry momentum, but industry momentum explains none of the factor momentum".
- New, PRACTITIONER: Faber (via [Quantpedia sector page](https://quantpedia.com/strategies/sector-momentum-rotational-system), opened, secondary): top 3 of 10 sectors by 12-month return, 1928-2009: 13.94% a year, volatility 18.38%, Sharpe 0.54, drawdown −46.29%, gross. Antonacci via CXO (XA03): on 2003-2010 ETFs "the style and sector momentum strategies underperform their equal-weighted counterparts". A thesis claim that sector ETFs show no momentum after 2000 is (search summary), UNVERIFIED.
- Live fund: First Trust Dorsey Wright Focus 5 ETF (FV, launched 5 March 2014), which holds five First Trust sector ETFs chosen by relative strength ([AAII](https://www.aaii.com/etf/ticker/FV), opened): 10 years to 31 Oct 2026 **13.4% a year** against 11.9% for its mid-cap blend category; standard deviation 17.6%; expense ratio 0.89%. ARITHMETIC: (13.4 − 2.48)/17.6 ≈ 0.62. No S&P 500 comparison on the page.
- **Verdict: CONTESTED.** Two peer-reviewed ETF abstracts report gains; a practitioner ETF test (2003-2010) finds sector momentum below equal weight; industry momentum is subsumed by factor momentum.

**XA05. Country momentum (SPY, EFA, EEM; more with added country funds).**
- New, PRACTITIONER journal: Asness-Liew-Stevens 1997, "Parallels Between the Cross-Sectional Predictability of Stock and Country Returns", *Journal of Portfolio Management* ([AQR page](https://www.aqr.com/insights/research/journal-article/parallels-between-the-cross-sectional-predictability-of-stock-and-country-returns), opened, abstract only): country versions of book-to-market, size and one-year momentum help explain expected country returns. No numbers on the page.
- New, PRACTITIONER: Muller-Ward (about 2010) via [Quantpedia](https://quantpedia.com/strategies/momentum-factor-effect-in-country-equity-indexes) (opened, secondary): 1969-2008/09 MSCI countries, long-only top 4-6 by 10-12 month return: about 10% a year above an equal-weight benchmark (abstract as cited), maximum drawdown −65.39%, costs not deducted; momentum "picks small and emerging countries late in the business cycle".
- New: Andreu et al. 2013 (XA04): about 5% a year with country ETFs.
- New, PRACTITIONER: Du 2024 (XA03 link): liquid country ETFs (EWJ, FXI, EWC, EWZ, EWU, EWY, EWT, EWA, EWW, EWL, EWQ): "post-2008/2009, there was a marked underperformance across all variations in the number of selected symbols."
- Carried over: Zaremba-Umutlu-Maydybura 2020 (*JBF*): country and industry anomaly predictability declined to 2018, most in large developed markets. Rapach-Strauss-Zhou 2013: US returns lead foreign markets monthly, concentrated in recessions.
- Richards 1997 (*JF* 52(5)): winner-loser **reversals** in 16 national indexes at long horizons, not explained by risk: (search summary), **UNVERIFIED**.
- **Verdict: WEAKENED.** Long in-sample record; the one ETF test after 2008 shows underperformance; index-level predictability declining in big developed markets. With three funds the lab has one choice a month.

**XA06. Treasury-curve momentum, risk-neutral within the Treasury sleeve.**
- Carried over: Durham 2015 (*FAJ* 71(5)): long-only, index-duration-neutral momentum across maturity buckets, IR 0.46, about 34 bp a year, 1985-2013. Martellini-Rebonato-Maeso 2022 (*JFI*): after duration adjustment, cross-sectional **reversal** is stronger. Sihvonen 2024 (*RoF*): time-series momentum in the level factor, linked to post-FOMC drift.
- **Verdict: CONTESTED.** One author, to 2013; a later peer-reviewed paper finds the opposite sign after duration adjustment. The catalog definition uses volatility as a duration proxy; Durham's exact neutrality would need fund durations or FRED yields.

**XA07. Bond trend as a filter for equities (cross-asset TSMOM).**
- Carried over: Pitkäjärvi-Suominen-Vaittinen 2020 (*JFE* 136(1)): 20 countries 1980-2015; past bond returns predict equities positively; Sharpe 45% above standard TSMOM; gross, partly in sample; gains "modest" for the US (CXO). GWZ 2024: last month's long-bond return as a US market predictor has out-of-sample R² −0.94%.
- **Verdict: CONTESTED.** One peer-reviewed paper, never re-tested; the one-month US version fails.

### Value

**XA08. Five-year reversal ("value") across asset classes.**
- Carried over: AMP 2013: value premia in every asset class; value and momentum "negatively correlated with each other, both within and across asset classes". Ilmanen et al. 2021: about 30% lower premia out of sample (value numbers not on any opened page).
- New, (search summary), **UNVERIFIED**: AMP's value measures (from a student review of the paper): for commodities and currencies, the log of the average price 4.5 to 5.5 years ago over today's price; for bonds, the five-year change in 10-year yields, "similar to the negative of the past 5-year return", plus real yields.
- Carried over: Zaremba et al. 2020: the decline in country and industry index predictability came "mainly through value and reversal". QSPIX lost about 37% over 2018-2020, attributed by AQR to value (carried over).
- New, (search summary), **UNVERIFIED**: Alpha Architect reports the "everywhere" LS portfolio at a Sharpe of 1.25 before publication and 0.20 after (page returned 403).
- **Verdict: WEAKENED.** Gross LS evidence across classes; the documented decay is largest in value and reversal at the index level; the after-publication figure I saw is unverified.

**XA09. Equity-index yield value/carry (dividend yield across SPY, EFA, EEM).**
- Carried over (carry note, KMPV full text): futures-implied equity carry Sharpe 0.91 (1988-2012), but a trailing D/P ranking only 0.36; Ilmanen et al. century: equity-index carry 0.17 (t 1.70), 0.16 after 1984.
- New, PRACTITIONER: Faber 2012, "Global Value: Building Trading Models with the 10 Year CAPE", via [CXO, 4 Sep 2012](https://www.cxoadvisory.com/fundamental-valuation/trading-country-stock-markets-based-on-relative-pe10/) (opened, secondary): 32 countries, 1980-2011, annual rebalance; the cheapest group beat equal weight by about 4% to 7% a year, gross; CXO warns of look-ahead in filter thresholds and few independent ten-year intervals.
- New, PRACTITIONER journal: Asness-Ilmanen-Maloney 2017, "Market Timing: Sin a Little", *JOIM* ([AQR page](https://www.aqr.com/insights/research/journal-article/market-timing-sin-a-little), opened, abstract only): in-sample value timing evidence is encouraging but out-of-sample results were "directionally right but weak and disappointing"; adding momentum helps. The +50 bp a year figure for a 50/50 portfolio after 1950 is a (search summary) of a Morningstar column (403), **UNVERIFIED**.
- New, (search summary), **UNVERIFIED**: an Advisor Perspectives piece (403) reports the CAPE country premium at −0.2% over a recent 30-year sample.
- **Verdict: WEAKENED.** Strong in sample, weak in long-run equity-carry tests and in out-of-sample timing.

### Carry

**XA10. Treasury curve carry (duration-adjusted carry across SHY, IEF, TLT).**
- Carried over (KMPV full text): US Treasury maturity carry Sharpe 0.68 (carry1m) and 0.78 (12-month smoothed), 1971-2012, gross LS; smoothed version keeps 0.71 at five times the estimated half-spread; Treasury carry loads positively on volatility shocks (t 2.37). Panel coefficient 0.45 (t 2.65); 0.60 (t 1.68) with contract fixed effects only. TLT's 20-plus-year maturities lie outside KMPV's buckets.
- **Verdict: ALIVE** (in sample; no test after 2012 found).

**XA11. Term-spread (slope) timing of IEF.**
- Carried over (carry note): KMPV time-series US Treasury timing 0.60 (signal against zero) and 0.31 (against its expanding mean), LS; Andreasen et al. 2021 out-of-sample CER gains 0.32-1.30% a year, none significant; Thornton-Valente 2012: no value out of sample 1970-2010; cross-country bond carry 0.37 after 1984 (break January 1986). The 2022 rate shock and 2022-24 inversion are in no peer-reviewed test found.
- **Verdict: WEAKENED.**

**XA12. Credit-spread timing (LQD against IEF).**
- Carried over: KMPV credit carry 0.47 (duration-adjusted, LS), raw spread ranking 0.07, kurtosis 18; time-series credit 0.64/0.59; CXO 2022: high-yield spreads show little power for next-month SPY; issuer quality and credit sentiment (Greenwood-Hanson; López-Salido et al.) are the better timing variables.
- **Verdict: CONTESTED.**

### Defensive

**XA13. Betting against beta / low-beta tilt across sector and asset-class funds.**
- New, T1: Frazzini-Pedersen 2014, "Betting against beta", *JFE* 111(1):1-25, doi 10.1016/j.jfineco.2013.10.005 ([EconPapers](https://econpapers.repec.org/RePEc:eee:jfinec:v:111:y:2014:i:1:p:1-25), opened, abstract only): a BAB factor, long leveraged low-beta and short high-beta assets, earns significant risk-adjusted returns in US equities, 20 international equity markets, Treasury bonds, corporate bonds and futures; it loses when funding constraints tighten.
- New, PRACTITIONER (secondary, [Quantpedia](https://quantpedia.com/strategies/betting-against-beta-factor-in-country-equity-indexes), opened): country-index BAB 1980-2009, 0.55% a month, volatility 13.08%, **Sharpe 0.51**, drawdown −46.56%; all-asset BAB alpha 0.57% a month (t 3.66), 1973-2009; costs not reported.
- New, T1: Asness-Frazzini-Pedersen 2014, "Low-Risk Investing without Industry Bets", *FAJ* 70(4):24-41, doi 10.2469/faj.v70.n4.1 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v70y2014i4p24-41.html), opened): BAB works both within industries and as a pure bet across industries; industry-neutral BAB positive in 49 US industries and 60 of 70 global industries.
- New, T1 (conflicting): Novy-Marx-Velikov 2022, "Betting against betting against beta", *JFE* 143(1):80-106: the supporting evidence is an artefact of FP's non-standard beta estimation; costs reduce profitability: (search summary), **UNVERIFIED** content (abstract page not opened).
- **Verdict: CONTESTED.** Strong published cross-asset evidence, built with leverage; a peer-reviewed critique of the construction; no post-2009 cross-asset test found. A long-only, unlevered low-beta tilt is not the published strategy.

### Seasonality and calendars

**XA14. Same-calendar-month seasonality (KLN).** Carried over (strongest-untested note): KLN 2016 (*JF* 71(4)): country indexes 0.48% a month (t 2.20); KLN 2021: offset by seasonal reversals; Li et al. 2024: commodity seasonality only in early years; Zaremba et al. 2020: index-level decline; Quantpedia on the nine SPDRs 2000-2023 (one annual lag): "at best, comparable" to equal weight. **Verdict: WEAKENED.**

**XA15. Halloween / Sell in May in equity funds.**
- New, T1: Andrade-Chhaochharia-Fuerst 2013, "'Sell in May and Go Away' Just Won't Go Away", *FAJ* 69(4):94-105, doi 10.2469/faj.v69.n4.4 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v69y2013i4p94-105.html), opened, abstract only): an **out-of-sample** test of the effect documented in earlier research; across **37 countries**, November-April returns about **10 percentage points** higher than May-October; 0%/200% timing has a Sharpe 40% above buy-and-hold and an information ratio of 0.34; the effect also appears in size, value, FX carry, equity volatility and credit premiums; attributed to seasonal risk aversion. Sample period not on the page.
- Carried over: Zhang-Jacobsen 2021 (*JIMF* 110): out of sample September 1998 to April 2017, the strategy beat buy-and-hold in 30 of 37 countries. Quantpedia rates the global out-of-sample backtest "significantly negative" (PRACTITIONER, carried over; method unknown).
- **Verdict: ALIVE** (weak; one practitioner conflict). No out-of-sample test after 2017 found.

**XA16. Volatility-managed exposure.** Carried over (regime note): Moreira-Muir 2017 (large alphas, spanning regressions); Liu-Tang-Zhou 2019 (look-ahead; corrected drawdowns 68-93%); Cederburg et al. 2020 (real-time versions usually earn lower Sharpe across 103 strategies); Barroso-Detzel 2021 (only the market survives costs, only in high sentiment); Harvey et al. 2018 (helps equities and credit, not bonds, FX or commodities); Bongaerts et al. 2020 (plain targeting fails in global equities; extremes-only version helps). **Verdict: CONTESTED.**

**XA17. Turn of the month in equity funds.**
- New, T1: McConnell-Xu 2008, "Equity Returns at the Turn of the Month", *FAJ* 64(2):49-64, doi 10.2469/faj.v64.n2.11 ([EconPapers](https://econpapers.repec.org/RePEc:taf:ufajxx:v:64:y:2008:i:2:p:49-64), opened, abstract only): CRSP 1926-2005, the four-day window (last day plus first three) averaged 0.15% a day value-weighted against about −0.001% on other days; present in **31 of 35 countries**; not explained by flows or volume.
- Carried over: Han-Han-Tian 2025 (*FRL* 71): the effect "has vanished since 2001", tied to falling trading costs; Nathan-Suominen-Tasa 2026: after T+1 (May 2024) stock-level pre-month-end selling moved one day later.
- **Verdict: DEAD** at the US index level after 2001; no international test after 2005 found.

**XA18. Month-end Treasury duration extension (TLT, last three sessions).** Carried over: Hartley-Schwarz 2019 working paper (1990-2018, Sharpe about 1 after costs); CXO: TLT since 2002 does not confirm; Liberty Street 2026: month-end closing volume share rising (volume, not returns). **Verdict: CONTESTED.**

**XA19. Month-end 60/40 rebalancing flow.** Carried over: Harvey-Mazzoleni-Melone 2025 (NBER w33554): 1997-2023, when stocks are overweight next-day equity returns are 17 bp lower in the last week of the month, reverting within about two weeks; managed LS Sharpe above 1; long-only switching captures roughly half the spread. **Verdict: ALIVE** (in sample; untested after publication).

**XA20. FOMC cycle (even weeks, including the pre-FOMC day).**
- New, T1: Cieslak-Morse-Vissing-Jorgensen 2019, "Stock Returns over the FOMC Cycle", *JF* 74(5):2201-2248 ([EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:74:y:2019:i:5:p:2201-2248), opened): since 1994 the US equity premium was "earned entirely in weeks 0, 2, 4, and 6". The abstract does not mention other countries; that the pattern appears outside the US is from a (search summary) of the working paper, **UNVERIFIED**.
- Carried over: Lucca-Moench 2015 (49 bp pre-FOMC 1994-2011; no pre-FOMC effect in Treasuries); Kurov-Wolfe-Gilbert 2021 (drift "essentially disappeared after 2015"); Cieslak et al. themselves report the Lucca-Moench result is not significant after publication; Pan-Peng (unpublished) claim a Treasury pre-FOMC drift.
- **Verdict: WEAKENED.**

**XA21. Pre-holiday sessions in equity funds.** Carried over: Ariel 1990 (*JF*): more than a third of 1963-82 returns on the eight pre-holiday days; no rigorous out-of-sample test after 2020 found; other-asset versions rest on practitioner images and an unverified 1994 paper. **Verdict: CONTESTED.**

### Macro timing and lead-lag

**XA22. VIX level as an equity timer.**
- New, T1: Johnson 2017, "Risk Premia and the VIX Term Structure", *JFQA* 52(6):2461-2490 ([EconPapers](https://econpapers.repec.org/RePEc:cup:jfinqa:v:52:y:2017:i:06:p:2461-2490_00), opened): the term-structure slope predicts excess returns of variance swaps, VIX futures and straddles. **The published abstract makes no claim about the S&P 500's own return.** A 2011 working version's 5.2% adjusted R² for next-quarter S&P returns is a (search summary), UNVERIFIED.
- Carried over: positive VIX-level studies (Giot 2005; Banerjee et al. 2007; snippets, UNVERIFIED); GWZ 2024: Martin SVIX out-of-sample R² −2.90%, variance risk premium −8.88%; VIX moving-average switches "do not work well" (CXO 2016).
- **Verdict: CONTESTED** (VIX level); the variance-risk-premium predictor is DEAD (carried over). A VIX term-structure version would need VIX3M or VIX futures, which the lab does not hold.

**XA23. Relative T-bill rate as an equity timer (term and credit spreads as alternatives).** Carried over (GWZ 2024 table): T-bill rate (Campbell 1987) out-of-sample R² 0.14% (one asterisk); term spread 0.02% (insignificant); CXO 2022: high-yield spread little power. **Verdict: WEAKENED** for the T-bill rate; term spread and credit spread as equity timers are DEAD in the same re-test.

**XA24. One-month sector momentum (or reversal).**
- New, T1: Hameed-Mian 2015, "Industries and Stock Return Reversals", *JFQA* 50(1-2):89-117 ([EconPapers](https://econpapers.repec.org/RePEc:cup:jfinqa:v:50:y:2015:i:1-2:p:89-117_00), opened): monthly **within-industry** stock reversals are larger than market-relative reversals, stronger after market declines and in volatile periods. This is a stock-level result; it does not say industries themselves reverse.
- Moskowitz-Grinblatt 1999 (XA04): industry momentum; strongest at one month per a (search summary), UNVERIFIED. Du 2024: 1- and 3-month ETF rankings "more volatile".
- **Verdict: CONTESTED** (sign disputed at the sector level; no ETF test of the one-month horizon found).

**XA25. LQD's last-month return as an SPY timer.** Carried over: CXO 2018 (PRACTITIONER, in sample 2007-2018): most HYG/LQD/SPY lead-lags "unexploitably coincident"; LQD leading SPY by one month flagged; timing gains mostly from 2008-09. Stocks lead high-yield bonds at bond level (Tolikas 2018; Downing et al. 2009), but ETF prices lead their NAVs, so the bond-level lag is likely absorbed in the ETF price (lead-lag note's inference). **Verdict: CONTESTED.**

---

## Composites: backtests, long-only versions and live funds

**Backtests (all carried over unless stated).**
- AMP 2013: value plus momentum across eight markets, Sharpe 1.45 gross LS (CFA digest); after publication 1.25 → 0.20 per Alpha Architect (search summary, **UNVERIFIED**).
- AIIM 2015 "Investing With Style": four styles about 1.7 gross, 1990-2013 (**UNVERIFIED**); the AQR page says they use leverage, short-selling and derivatives.
- Ilmanen-Israel-Lee-Moskowitz-Thapar 2021: four factors, six asset classes, a century; about 30% lower premia out of sample, "more likely due to overfitting"; multi-asset carry 0.73 in 1984-2020 (full text read in the carry note).
- KMPV global carry 1.20 (1983-2012); Baltas-Kosowski: correlation-aware trend 1.48 (1988-2013) and 0.78 (2009-2013) against 1.31 and 0.31 for plain volatility parity (secondary).
- Blitz-van Vliet 2008: 12 asset classes, value plus momentum, about 12% a year LS (1986-2007).
- Clare et al. 2016: long-only trend combined with relative momentum keeps momentum's return with "much reduced" volatility and drawdowns (abstract; numbers not seen).

**Long-only ETF versions against long-short futures versions.**

| Comparison | Long-short / futures | Long-only / ETF | Source |
|---|---|---|---|
| Trend | MOP gross ≈ 1.3; HOP per market ≈ 0.4 | Unscaled TSMOM ≈ buy-and-hold; Faber 0.73 (1973-2012) and 0.68 out of sample (2006-2025), gross | Kim-Tse-Wald; Faber; Concretum (carried over) |
| Relative momentum, asset classes | Geczy-Samonov 0.45% a month gross | Top 3 of 5: Sharpe 0.78 (1973-2009, gross); ETFs after 2008: small positive alpha only with 3+ holdings | Faber via Quantpedia; Du 2024 |
| Country momentum | — | about 5% a year (ETF period, Andreu); negative after 2008/09 (Du 2024) | as cited |
| Value, momentum in stocks | full LS | long side ≈ 60% of value, ≈ half of momentum; long legs give most added value | Israel-Moskowitz 2013 ([IDEAS](https://ideas.repec.org/a/eee/jfinec/v108y2013i2p275-301.html), opened); Blitz-Baltussen-van Vliet 2020 ([IDEAS](https://ideas.repec.org/a/taf/ufajxx/v76y2020i4p73-99.html), opened) |
| Carry, BAB | built with shorts and leverage to beta 1 | no long-only test of cross-asset carry or BAB found | KMPV; FP 2014 |
| Constraint cost | TC 0.7-0.8 for LS funds | TC 0.3 for no-short, turnover-limited books | Clarke-de Silva-Thorley 2002 (carried over) |

Israel-Moskowitz 2013, *JFE* 108(2):275-301, doi 10.1016/j.jfineco.2012.11.005: "long positions make up almost all of size, 60% of value, and half of momentum profits"; 86 years of US data plus about 40 years in four international markets and five asset classes. Blitz-Baltussen-van Vliet 2020, *FAJ* 76(4):73-99, doi 10.1080/0015198X.2020.1779560: most added value comes from long legs, which "offer more diversification"; short legs largely subsumed (Robeco authors; 1963-2018 per a search summary).

**Funds launched to capture these effects, and what became of them.**

| Fund | Design | Launched | Record | Source |
|---|---|---|---|---|
| Cambria Global Momentum ETF (GMOM) | long-only ETF-of-ETFs, momentum plus trend over "50+ ETFs"; 18 holdings listed | 4 Nov 2014 | 10 years to 31 Oct 2026: **7.7% a year** vs 7.9% category; 5 years 7.5% vs 4.9%; std 11.0%; ER 0.95%; years: 2018 −8.7%, 2022 −2.8%, 2023 +0.9%, 2025 +20.0%. ARITHMETIC Sharpe ≈ 0.47 | [AAII](https://www.aaii.com/etf/ticker/GMOM) (opened); [Cambria page](https://www.cambriafunds.com/gmom) (opened; its performance table is stale or misaligned, not used). Since inception 5.69% a year to 31 Mar 2026: (search summary of the fact sheet), UNVERIFIED |
| Cambria Trinity ETF (TRTY) | tactical allocation using value, momentum and trend across asset classes | 10 Sep 2018 | 5 years to 31 Oct 2026: **6.4% a year** vs 4.9% category; 3 years 13.1% vs 14.1%; std 7.9%; ER 0.39% | [AAII](https://www.aaii.com/etf/ticker/TRTY) (opened) |
| First Trust Dorsey Wright Focus 5 (FV) | top 5 of First Trust sector ETFs by relative strength | 5 Mar 2014 | 10 years: 13.4% vs 11.9% mid-cap blend category; std 17.6% | [AAII](https://www.aaii.com/etf/ticker/FV) (opened) |
| Cambria/AdvisorShares GTAA ETF | Faber trend model | Oct 2010 | lagged buy-and-hold early; later status unverified | carried over |
| Pacer Trendpilot US Large Cap (PTLC) | 200-day average switch | Jun 2015 | 5 years +45.33% vs SPY +66.19% | carried over |
| AQR Style Premia (QSPIX) | LS value, momentum, carry, defensive | Oct 2013 | 0.54 net; about −37% in 2018-20 | carried over |
| AQR Managed Futures (AQMIX) | LS trend | Jan 2010 | 0.31 net | carried over |
| Invesco DB G10 Currency Harvest (DBV); iPath currency carry ETN | carry | 2006; — | wound down March 2023; delisted April 2018 | carried over |

Context (carried over): none of 57 tactical allocation funds beat a balanced index fund over three or five years in a study cited by Klement (CFA Institute blog, 2016).

---

## Candidate extra ETFs: what would add independent breadth

Correlations are monthly total returns, January 2008 to November 2026, from two Portfolio Visualizer pages ([asset-class matrix](https://www.portfoliovisualizer.com/asset-class-correlations) and a [ticker matrix](https://www.portfoliovisualizer.com/asset-correlations?s=y&symbols=SPY+IEF+TLT+HYG+GLD+UUP+FXY+FXE+BWX+EMB+DBC+USO+DBA+EWJ&timePeriod=2&months=36); both opened; PRACTITIONER tool). The asset-class matrix uses IVV for the S&P 500. Spreads are issuer-reported **30-day median bid/ask spreads as of 10-11 December 2026**; I found no historical (2007-onward) spread series, so "typical spread after 2007" is not established.

| Ticker | Asset class | Inception (opened page) | 30-day median spread | Correlation with held funds (monthly, 2008-2026) | Why it adds breadth |
|---|---|---|---|---|---|
| UUP | US dollar index futures | 2007-02-20 ([stockanalysis](https://stockanalysis.com/etf/uup/)) | not found | SPY −0.46, IEF −0.20, TLT −0.10, HYG −0.52, GLD −0.45 | First currency exposure; negative to equities, credit and gold. MOP and HOP use 12 currency pairs |
| FXY | Japanese yen | 2007-02-12 ([stockanalysis](https://stockanalysis.com/etf/fxy/)) | not found | SPY −0.06, IEF 0.53, TLT 0.45, HYG 0.14, GLD 0.40; UUP −0.43 | Safe-haven currency near zero with equities; distinct from UUP |
| FXE | Euro | 2005-12-09 ([stockanalysis](https://stockanalysis.com/etf/fxe/)) | not found | SPY 0.42, HYG 0.46, GLD 0.40; **UUP −0.96** | Nearly the mirror of UUP; little extra if UUP is added |
| USO | WTI crude oil futures | 2006-04-10 ([stockanalysis](https://stockanalysis.com/etf/uso/)) | not found | SPY 0.35, IEF −0.34, TLT −0.36, HYG 0.28, GLD 0.01; DBC 0.85 | Energy; zero with gold, negative with Treasuries |
| DBA | Agriculture futures | **UNVERIFIED** (page not opened) | not found | SPY 0.30, IEF −0.06, TLT −0.14, HYG 0.35, GLD 0.30; DBC 0.62, USO 0.37 | Lowest maximum correlation with held funds in the matrix (0.35) |
| DBC | Broad commodity futures | 2006-02-03 ([stockanalysis](https://stockanalysis.com/etf/dbc/)) | not found | SPY 0.46, EFA 0.51, EEM 0.52, IEF −0.28, TLT −0.33, SHY −0.22, LQD 0.07, HYG 0.41, GLD 0.27 | One-fund commodity sleeve; overlaps USO (0.85) |
| GSG | S&P GSCI commodity futures | 2006-07-10 ([iShares](https://www.ishares.com/us/products/239757/ishares-sp-gsci-commodityindexed-trust-fund)) | 0.03% | not in either matrix | Alternative to DBC |
| BWX | International government bonds, unhedged | 2007-10-02 ([SSGA](https://www.ssga.com/us/en/intermediary/etfs/spdr-bloomberg-international-treasury-bond-etf-bwx)) | 0.05% | SPY 0.45, IEF 0.55, TLT 0.45, HYG 0.55, GLD 0.48; **UUP −0.86** | Foreign rates, but unhedged it is largely a dollar bet. A hedged fund (BNDX, 2013) was not checked |
| TIP | US TIPS | 2003-12-04 ([iShares](https://www.ishares.com/us/products/239467/ishares-tips-bond-etf)) | 0.01% | IVV 0.36, SHY 0.49, IEF 0.70, TLT 0.60, LQD 0.73, GLD 0.47 | Real rates and breakevens; limited independence from IEF/LQD |
| EMB | EM US-dollar sovereign bonds | 2007-12-17 ([iShares](https://www.ishares.com/us/products/239572/ishares-jp-morgan-usd-emerging-markets-bond-etf)) | 0.01% | SPY 0.60, IEF 0.43, HYG 0.77, GLD 0.36 | Overlaps HYG |
| VNQ | US REITs | 2004-09-23 ([stockanalysis](https://stockanalysis.com/etf/vnq/)) | not found | IVV 0.74, EFA 0.72, LQD 0.54, IEF 0.16 | Overlaps equities |
| EWJ | Japan equities | 1996-03-12 ([iShares](https://www.ishares.com/us/products/239665/ishares-msci-japan-etf)) | 0.01% | SPY 0.74, HYG 0.64 | Adds a country to XA05's one-of-three choice; overlaps equities. Other single-country ETFs (EWU, EWC, EWZ, FXI ...) were not checked |

**Reading of the table (facts, my arithmetic on the opened correlations).**
- Lowest maximum absolute correlation with the held funds: DBA 0.35, USO 0.36, FXE 0.46, UUP 0.52, DBC 0.52, FXY 0.53, BWX 0.55; then TIP 0.73, VNQ 0.74, EWJ 0.74, EMB 0.77.
- Overlaps among candidates: FXE with UUP −0.96; BWX with UUP −0.86; USO with DBC 0.85; DBC with DBA 0.62; USO with DBA 0.37; UUP with FXY −0.43.
- On these numbers, the five that add the most independent breadth are **USO, DBA, UUP, FXY and one international government bond fund**. The only one checked, unhedged **BWX** (maximum 0.55 with held funds), overlaps UUP at −0.86, so with UUP held it adds little; a currency-hedged fund (not checked) or TIP (0.70 with IEF, 0.73 with LQD) is the alternative fifth. DBC is the one-fund alternative to USO plus DBA.
- These are the asset classes that supply most of the breadth in the futures literature (24-29 commodities and 12 currency pairs in MOP and HOP; carried over). For long-only holders, commodity-futures funds carry roll costs and currency funds carry the rate differential; neither was researched here.

---

## Own sample, after the sample, after publication

| Signal | Own sample | After the sample | After publication |
|---|---|---|---|
| XA01 slow trend | MOP to 2009, gross ≈ 1.3; HOP to 2016 positive every decade | 2009-13 Sharpe 0.31 (Baltas) | SG Trend 0.36 since 2000; −20.4% 2024-25; AQMIX 0.31 net |
| XA02 fast trend | HOP 1-month positive each decade | Short trends weakened (to 2013) | Collapse after 2009 on small-tick futures (preprint); 0.20 Sharpe 2010-25 |
| XA03 cross-asset momentum | 1973-2009 top 3 of 5: 0.78 gross | — | ETFs: small positive alpha only with 3+ holdings (Du 2024); GMOM ≈ category |
| XA04 sector momentum | MG sample not on the opened page; 1928-2009 (Faber) | 2003-10 ETFs: below equal weight (Antonacci) | Subsumed by factor momentum (2023); FV 13.4% vs 11.9% category |
| XA05 country momentum | 1969-2009 (Muller-Ward) | ETF era about 5% a year (Andreu) | Negative after 2008/09 in liquid country ETFs (Du 2024) |
| XA06 curve momentum | 1985-2013 IR 0.46 | — | Reversal stronger after duration adjustment (2022) |
| XA07 bond trend filter | 1980-2015, 20 countries | — | One-month US version fails (GWZ) |
| XA08 5-year reversal | AMP to 2011 | Index value and reversal declined to 2018 | 1.25 → 0.20 everywhere (UNVERIFIED) |
| XA09 equity yield/CAPE | 1980-2011 CAPE +4-7% gross | Century equity carry 0.17 | Value timing "weak and disappointing" out of sample |
| XA10 curve carry | 1971-2012 Sharpe 0.68-0.78 | none found | none found |
| XA11 slope timing | in-sample robust | OOS 1970-2010 none; to 2016 not significant | 2022-24 untested |
| XA12 credit timing | 1973-2012 | — | none found |
| XA13 BAB | 1980-2009 country 0.51 | — | construction disputed (2022, UNVERIFIED content) |
| XA14 same-month | to 2011, countries t 2.20 | commodities faded to 2023 | sector SPDRs: at best equal weight |
| XA15 Halloween | earlier research (original study not opened) | out of sample in 37 countries (Andrade et al. 2013; sample end not on the page) and 1998-2017 (30 of 37 positive) | practitioner OOS "significantly negative" |
| XA16 vol-managed | to 2015 | real-time versions lose (2019-2020 critiques) | market only, high sentiment (2021) |
| XA17 turn of month | 1926-2005, 31 of 35 countries | vanished since 2001 (US) | T+1 shifts timing at stock level |
| XA18 month-end Treasuries | 1990-2018 | TLT since 2002 does not confirm (CXO) | untested |
| XA19 rebalancing flow | 1997-2023 | — | untested (2025 paper) |
| XA20 FOMC cycle | 1994-2016 | pre-FOMC gone after 2015 | not significant after publication |
| XA21 pre-holiday | 1963-82 | — | no rigorous test after 2020 found |
| XA22 VIX level | older positive studies | SVIX, VRP fail OOS | — |
| XA23 T-bill rate | Campbell 1987 | OOS R² 0.14% to 2020s | — |
| XA24 one-month sector | — | — | no ETF test found |
| XA25 LQD → SPY | 2007-2018 in sample | — | — |

## Conflicting findings

1. **Trend asset by asset:** MOP (all 58 instruments) against Huang et al. (little asset-level evidence) and Kim-Tse-Wald (unscaled ≈ buy-and-hold) against Jo-Kim (holds whatever the scaling). Carried over.
2. **Sector momentum with ETFs:** Andreu et al. 2013 and Vanstone et al. 2021 (works) against Antonacci 2011 (below equal weight, 2003-2010) and Arnott et al. 2023 (industry momentum is factor momentum).
3. **Country momentum:** about 5% a year in the ETF period (Andreu) against marked underperformance after 2008/09 (Du 2024, practitioner); long-horizon country reversals (Richards 1997, UNVERIFIED).
4. **Curve momentum against curve reversal:** Durham against Martellini et al. Carried over.
5. **BAB:** Frazzini-Pedersen and Asness-Frazzini-Pedersen against Novy-Marx-Velikov (UNVERIFIED content).
6. **Value-momentum correlation:** negative everywhere (AMP) against positive in US stocks after 1980 (Hjalmarsson). Carried over.
7. **Halloween:** two peer-reviewed out-of-sample confirmations against one practitioner "significantly negative" rating.
8. **Volatility management:** Moreira-Muir against Cederburg et al. and Liu-Tang-Zhou. Carried over.
9. **VIX:** VIX level predicts index returns (older, unverified) against little power alone and failure of option-implied predictors in GWZ; Johnson's published abstract confines itself to variance products.
10. **Industry one-month horizon:** industry momentum strongest at one month (search summary) against monthly reversal at the stock level within industries (Hameed-Mian).
11. **Long-only value of signals:** long legs carry most added value in stocks (Blitz et al.; Israel-Moskowitz) against the trend literature, where scaling and the short side carry much of the alpha (Kim-Tse-Wald; Hamill and Harvey: barring longs raises crisis alpha).

## State variables named by the literature

| Variable | Strengthens | Weakens | Signals | Source |
|---|---|---|---|---|
| Pairwise correlation across markets | low correlation | high post-2008 correlation | XA01-XA05 | Baltas-Kosowski; Du 2024 (country ETFs react "almost simultaneously") |
| Size of market moves; trend breaks | large moves | more corrections and rebounds after 2008 | XA01, XA02 | Babu et al.; Goulding et al. (carried over) |
| Tick size | large-tick contracts | small-tick after 2009 | XA02 | Kurth et al. (preprint) |
| Business cycle / recessions | technical signals near peaks; US lead in recessions | carry and slope in recessions (slope sign flips) | XA03, XA05, XA10-XA12 | Neely et al.; RSZ 2013; Andreasen; KMPV |
| Funding liquidity | — | BAB loses when funding tightens; carry crashes | XA10, XA12, XA13 | Frazzini-Pedersen; Brunnermeier et al. |
| Valuation extremes | — | equity trend fails near CAPE/term-spread extremes | XA01, XA07, XA09 | Suominen-Hjalmarsson 2026 (carried over) |
| Market declines and volatility | reversal within industries | momentum (crashes in panic states) | XA03-XA05, XA24 | Hameed-Mian; Daniel-Moskowitz |
| Investor sentiment | vol management of the market | — | XA16 | Barroso-Detzel |
| Seasonal risk aversion | November-April | May-October | XA15 | Andrade et al. |
| Settlement lag (T+1) | — | shifts month-end timing | XA17, XA18 | Nathan et al. |
| Uncertainty, press conferences | pre-FOMC drift | lower uncertainty after 2015 | XA20 | Lucca-Moench; Kurov et al. |
| Month-to-date stock-bond gap, quarter-end | rebalancing pressure | — | XA19 | Harvey-Mazzoleni-Melone |
| Number of funds held | 3-7 holdings | 1-2 holdings (negative alpha) | XA03 | Du 2024 |
| Publication and arbitrage | — | decay after publication, mainly value and reversal at index level | all | McLean-Pontiff; Zaremba et al.; Ilmanen et al. |

## Data the catalog needs

- **Have:** daily closes of the 21 funds, VIX, ^IRX, T10Y3M, the FOMC date file (`data/reference/fomc_dates.csv`, named in earlier notes), and NYSE holidays (computable).
- **Missing:** fund distribution history or raw closes beside adjusted closes (XA09); FRED DGS1, DGS2, DGS5, DGS7, DGS10, DGS20, DGS30 and fund durations (XA10; exact duration-neutrality in XA06); FRED BAA10Y (XA12); VIX3M or VIX futures (term-structure variant of XA22); country CAPE series (CAPE variant of XA09); sector index history before December 1998 (early XA14 signals); extra ETFs in the table above (more breadth for XA01-XA05, XA08, XA13).

## Could not verify (open these before relying on them)

- No PDF rendered: AMP 2013 per-class Sharpe ratios and value definitions; Ilmanen et al. 2021 value, momentum and defensive tables; Andreu et al. 2013 sample and design (EFMA PDF binary); Vanstone et al. 2021 numbers.
- AMP after-publication 1.25 → 0.20 (Alpha Architect, 403); AMP value definitions (student review via search summary).
- Novy-Marx-Velikov 2022 content (search summary only); Richards 1997 (not opened).
- Cieslak et al.'s non-US evidence (working-paper search summary).
- Moskowitz-Grinblatt "strongest at one month" (search summary of a later paper) and the MG sample period.
- Asness-Ilmanen-Maloney +50 bp figure (Morningstar, 403); Advisor Perspectives CAPE premium −0.2% (403).
- Johnson's 2011 working-paper S&P result (search summary).
- GMOM since-inception 5.69% (fact sheet via search summary); GMOM's exact rules (the opened pages give no lookbacks or trend filter); the period of AAII's standard deviations.
- Andrade et al. 2013 sample period; the original Halloween study (not opened).
- DBA inception date; spreads for UUP, FXY, FXE, USO, DBA, DBC, VNQ; historical spreads after 2007 for any candidate.
- Correlations are from a practitioner tool, monthly, one window (2008-2026); not re-computed.
- All ARITHMETIC uses mismatched windows where stated (GMOM, FV) and assumes the T-bill figure carried over from AQR's page.

---

## Catalog (YAML)

```yaml
catalog:
  - id: XA01
    name: "Slow time-series momentum (12-month trend)"
    family: trend_following
    definition: "At ME(m), for each fund i in A plus QQQ and IWM: x_i = XR_i(ME(m-12), ME(m)). Long-only: weight 1/N in fund i if x_i > 0, otherwise that 1/N is held in cash. Long-short mode: w_i = sign(x_i) * (0.10 / sigma_i(ME(m),63)) / N."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD, HYG, GLD; cash = T-bill accrual"
    sources: "Moskowitz-Ooi-Pedersen 2012 JFE 104(2); Hurst-Ooi-Pedersen 2017 JPM; Levine-Pedersen 2016 FAJ 72(3); Baltas-Kosowski SSRN 2140091; Huang-Li-Wang-Zhou 2020 JFE 135(3); Kim-Tse-Wald 2016 JFM 30; Faber 2007 and Concretum 2026; Zakamulin 2014 JAM 15(4) (all carried over)"
    evidence_tier: "T1 (long-short futures, gross); PRACTITIONER for long-only ETF versions"
    verdict: WEAKENED
    after_publication: "SG Trend Index Sharpe 0.36 (2000-2026); AQMIX 0.31 net (2010-2026); vol-parity trend 0.31 in 2009-13; Faber long-only rule 0.68 gross out of sample 2006-2025"
    long_only_note: "Long-only keeps only the in/out half; gains concentrate in slow bear markets (2001-02, 2008); unscaled TSMOM is close to buy-and-hold (Kim-Tse-Wald)"
    corr_notes: "Equivalent filter family to H022, XA02 and moving-average rules; contains part of XA07 and XA25; long/flat positions on the same funds correlate about sqrt(p1*p2) with any other long/flat rule"
    cost_sensitivity: low
    data: have
    lab_status: "H022 REJECTED (ten-month average on five funds, same family); related H026 and H038 REJECTED"
  - id: XA02
    name: "Fast time-series momentum (1-month lookback)"
    family: trend_following
    definition: "At ME(m), for each fund i in A plus QQQ and IWM: x_i = XR_i(ME(m-1), ME(m)). Long-only: 1/N in fund i if x_i > 0, else cash. Long-short: w_i = sign(x_i) * (0.10 / sigma_i(ME(m),63)) / N."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, QQQ, IWM, EFA, EEM, IEF, TLT, LQD, HYG, GLD"
    sources: "Hurst-Ooi-Pedersen 2017 JPM; Lempérière et al. 2014 arXiv 1404.3274; Kurth-Eisler-Rej-Bouchaud 2026 arXiv 2607.01550; Benhamou et al. 2025 arXiv 2507.15876 (carried over)"
    evidence_tier: "T1 (gross, futures); preprints for the post-2009 decline"
    verdict: WEAKENED
    after_publication: "Short trends clearly weakened (to 2013); small-tick futures collapsed after about 2009 at all horizons (preprint); short-term sleeve Sharpe 0.20 in 2010-2025"
    long_only_note: "Long/flat on one-month signs switches often; no long-only test found"
    corr_notes: "Same linear-filter family as XA01 (Levine-Pedersen); overlaps XA24 in input (one-month returns) but is time-series, not cross-sectional"
    cost_sensitivity: medium
    data: have
    lab_status: "none (H022 family; fast version never registered)"
  - id: XA03
    name: "Cross-asset relative momentum (12-1 months)"
    family: cross_sectional_momentum
    definition: "At ME(m), score_i = R_i(ME(m-12), ME(m-1)) for each fund i in A with 12 months of history. Long-only: equal weight in the top third by score (ceil(N/3) funds). Long-short: + top third, - bottom third, equal weights."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD (plus any added commodity or currency funds)"
    sources: "Asness-Moskowitz-Pedersen 2013 JF 68(3); Geczy-Samonov 2015 WP; Blitz-van Vliet 2008 ERIM; Goyal-Jegadeesh 2018 RFS 31(5) (carried over); Faber SSRN 1585517 via Quantpedia; Du 2024 Quantpedia; Antonacci 2011 via CXO (new)"
    evidence_tier: "T1 (long-short, gross); PRACTITIONER for ETF versions"
    verdict: WEAKENED
    after_publication: "Liquid asset ETFs: small positive alpha against equal weight with 3-7 holdings, negative with 1-2 (Du 2024); GMOM (momentum plus trend) 7.7% a year over 10 years vs 7.9% category"
    long_only_note: "Long-only top third is always invested, so it carries the asset-class mix's beta; published premia include the short leg"
    corr_notes: "Positively related to XA01 (TS and CS momentum differ mainly by the net long position, Goyal-Jegadeesh); expected negative correlation with XA08 (value-momentum, AMP; positive in US stocks after 1980 per Hjalmarsson)"
    cost_sensitivity: low
    data: have
    lab_status: "none (sector relatives H026, H036 REJECTED)"
  - id: XA04
    name: "Sector (industry) momentum, 6-month formation"
    family: cross_sectional_momentum
    definition: "At ME(m), score_s = R_s(ME(m-6), ME(m)) for the nine sector SPDRs. Long-only: equal weight in the top 3. Long-short: top 3 minus bottom 3, equal weights. Faber variant uses a 12-month formation."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY"
    sources: "Moskowitz-Grinblatt 1999 JF 54(4); Andreu-Swinkels-Tjong-A-Tjoe 2013 FMPM 27(2); Vanstone-Hahn-Earea 2021 Accounting and Finance 61(3); Arnott-Kalesnik-Linnainmaa-Ramadorai 2023 RFS 36(8); Faber SSRN 1585517 via Quantpedia; Antonacci 2011 via CXO"
    evidence_tier: "T1 (abstracts); PRACTITIONER"
    verdict: CONTESTED
    after_publication: "ETF studies report about 5% a year (Andreu) and strong sector-ETF portfolios (Vanstone); 2003-2010 sector ETF momentum below equal weight (Antonacci); FV live 13.4% vs 11.9% category over 10 years"
    long_only_note: "Long-only top 3 of 9 keeps full equity beta; the industry momentum premium in MG is long-short"
    corr_notes: "Same family as XA03 and XA24; Arnott et al.: industry momentum is factor momentum; overlaps in holdings with H026's 52-week-high picks"
    cost_sensitivity: low
    data: have
    lab_status: "related H026, H009, H036 REJECTED; this rule itself not registered"
  - id: XA05
    name: "Country momentum among SPY, EFA, EEM"
    family: cross_sectional_momentum
    definition: "At ME(m), score_c = R_c(ME(m-12), ME(m-1)) for c in {SPY, EFA, EEM} (and any added country funds). Long-only: hold the top fund (top third if more funds are added). Long-short: top minus bottom."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, EFA, EEM; more breadth needs single-country ETFs (not held)"
    sources: "Asness-Liew-Stevens 1997 JPM; Andreu et al. 2013 FMPM; Muller-Ward via Quantpedia; Du 2024 Quantpedia; Zaremba-Umutlu-Maydybura 2020 JBF 121 (carried over); Richards 1997 JF 52(5) (UNVERIFIED)"
    evidence_tier: "T1 (abstracts); PRACTITIONER"
    verdict: WEAKENED
    after_publication: "Liquid country ETFs: marked underperformance after 2008/09 across holding counts (Du 2024); index anomalies declined most in big developed markets (Zaremba 2020)"
    long_only_note: "One choice among three highly correlated funds (EFA-IVV 0.87, EEM-IVV 0.76); Muller-Ward long-only drawdown -65%"
    corr_notes: "Same family as XA03; strongly tied to the US-vs-foreign and EM cycle; RSZ 2013 US-leads-foreign effect is a related input"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA06
    name: "Treasury-curve momentum, risk-neutral within the Treasury sleeve"
    family: cross_sectional_momentum
    definition: "Base sleeve: 1/3 each in SHY, IEF, TLT. At ME(m), z_j = XR_j(ME(m-12), ME(m)) / sigma_j(ME(m),252) for j in T. Move weight 1/6 from the fund with the lowest z_j to the fund with the highest z_j, then scale the sleeve by sigma_base/sigma_tilted (252-day covariance), capped at 1 with the remainder in cash, so its risk does not exceed the base sleeve's."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SHY, IEF, TLT"
    sources: "Durham 2015 FAJ 71(5); Martellini-Rebonato-Maeso 2022 JFI 31(3); Sihvonen 2024 RoF 28(3) (carried over)"
    evidence_tier: "T1 (one author for the long-only design)"
    verdict: CONTESTED
    after_publication: "No re-test of Durham's design after 2013; duration-adjusted reversal found stronger (2022)"
    long_only_note: "Durham's design is long-only and duration-neutral by construction; IR 0.46, about 34 bp a year"
    corr_notes: "Shares the Treasury sleeve with XA10, XA11 and XA18; volatility-based neutrality only approximates Durham's duration neutrality (exact version would need fund durations or FRED constant-maturity yields)"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA07
    name: "Bond trend as a filter for equities (cross-asset TSMOM)"
    family: lead_lag
    definition: "At ME(m), own SPY in month m+1 if XR_SPY(ME(m-12), ME(m)) > 0 and XR_IEF(ME(m-12), ME(m)) > 0; otherwise cash. Long-short mode: short SPY when both are negative. Bond leg of the paper: own IEF when XR_IEF > 0 and XR_SPY < 0."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY (signal from IEF; TLT as an alternative bond input)"
    sources: "Pitkäjärvi-Suominen-Vaittinen 2020 JFE 136(1); Goyal-Welch-Zafirov 2024 RFS 37(11) (carried over)"
    evidence_tier: "T1 (one paper, gross, partly in sample)"
    verdict: CONTESTED
    after_publication: "No re-test found; the one-month US long-bond predictor has out-of-sample R2 -0.94% (GWZ)"
    long_only_note: "Long-only equity leg is XA01 on SPY plus a bond filter; the US gain was modest even long-short"
    corr_notes: "Nested in XA01 (shares the SPY trend condition); related input to XA25 and XA11"
    cost_sensitivity: low
    data: have
    lab_status: "none (a filter on the H022 family; H035 REJECTED used other cross-asset inputs)"
  - id: XA08
    name: "Five-year reversal (value) across asset classes"
    family: value
    definition: "At ME(m), v_i = ln( mean of P_i over sessions from ME(m-66) to ME(m-54) / P_i(ME(m)) ) for each fund i in A with 66 months of history. Long-only: equal weight in the top third by v (cheapest). Long-short: top third minus bottom third."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD (GLD from about 2010, HYG from about 2012 on this definition)"
    sources: "Asness-Moskowitz-Pedersen 2013 JF 68(3) (definitions via search summary, UNVERIFIED); Ilmanen et al. 2021 JOIM; Zaremba et al. 2020 JBF (carried over)"
    evidence_tier: "T1 (long-short, gross)"
    verdict: WEAKENED
    after_publication: "Index-level value and reversal predictability declined to 2018 (Zaremba); multi-style fund lost about 37% in 2018-20, attributed to value; everywhere portfolio 1.25 before and 0.20 after publication (UNVERIFIED)"
    long_only_note: "Long-only holds the losers of the last five years; for IEF/TLT the price reversal approximates AMP's five-year yield-change bond value"
    corr_notes: "Expected negative correlation with XA03 and XA01; related to XA09 for equity funds"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA09
    name: "Equity-index yield value/carry (trailing dividend yield across SPY, EFA, EEM)"
    family: value
    definition: "At ME(m), y_c = sum of fund c's per-share distributions with ex-dates in the 12 months to ME(m) divided by c's raw close at ME(m), for c in {SPY, EFA, EEM}. Long-only: hold the highest-yield fund. Long-short: highest minus lowest. CAPE variant: rank by country CAPE instead."
    rebalance: "monthly at ME(m) (annual in the CAPE studies)"
    holding: "one month"
    instruments: "SPY, EFA, EEM"
    sources: "Koijen-Moskowitz-Pedersen-Vrugt 2018 JFE 127(2); Ilmanen et al. 2021 JOIM (carried over); Asness-Liew-Stevens 1997 JPM; Faber 2012 via CXO; Asness-Ilmanen-Maloney 2017 JOIM (new)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Equity-index carry 0.16 after 1984 and 0.17 (t 1.70) over 1926-2020; trailing D/P ranking 0.36 in 1988-2012; value timing out of sample 'weak and disappointing'"
    long_only_note: "Long-only picks one of three correlated equity funds; KMPV's 0.91 used futures-implied yields and local rates, not trailing yields"
    corr_notes: "Related to XA08 on equity funds; likely tilted toward EEM in most years (my inference, not tested)"
    cost_sensitivity: low
    data: "missing: fund distribution history (or raw closes beside adjusted closes); CAPE variant also needs country CAPE series"
    lab_status: none
  - id: XA10
    name: "Treasury curve carry (duration-adjusted)"
    family: carry
    definition: "At ME(m), for j in {SHY, IEF, TLT} with representative maturity tau_j (2, 8.5, 25 years): carry_j = (y(tau_j) - y_3m) + D_j * (y(tau_j) - y(tau_j - 1)), the yield spread over bills plus one year of roll-down, with yields interpolated from FRED constant-maturity series and D_j the fund's modified duration; score_j = carry_j / D_j. Long-only: inside a Treasury sleeve, hold the fund with the highest score_j scaled to the equal-weight sleeve's 252-day volatility (cap 1, rest cash). Long-short: rank-weighted, duration-neutral. Smoothed variant: average score_j over the last 12 month-ends."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SHY, IEF, TLT"
    sources: "Koijen-Moskowitz-Pedersen-Vrugt 2018 JFE 127(2), full text read in the carry note (carried over)"
    evidence_tier: "T1 (full text; in sample, long-short)"
    verdict: ALIVE
    after_publication: "No test after 2012 found; the 12-month smoothed version kept Sharpe 0.71 at five times the half-spread"
    long_only_note: "Published version is long-short and duration-adjusted; a long-only pick among three funds is untested"
    corr_notes: "Close to XA11 (bond carry vs slope strategy correlation 94.4% across countries); shares the Treasury sleeve with XA06 and XA18; Treasury carry hedged volatility shocks"
    cost_sensitivity: low
    data: "missing: FRED DGS1, DGS2, DGS5, DGS7, DGS10, DGS20, DGS30 and fund durations"
    lab_status: none
  - id: XA11
    name: "Term-spread (slope) timing of intermediate Treasuries"
    family: carry
    definition: "At ME(m), own IEF in month m+1 if T10Y3M at ME(m) > 0; otherwise cash. Variant: T10Y3M above its expanding mean. Long-short mode: short IEF when T10Y3M < 0."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "IEF (TLT as an alternative)"
    sources: "KMPV 2018 JFE; Andreasen-Engsted-Møller-Sander 2021 RFS 34(6); Thornton-Valente 2012 RFS 25(10); Bauer-Hamilton 2018 RFS 31(2); Ilmanen et al. 2021 JOIM (carried over)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Out-of-sample economic value 0 to 1.3% a year, not significant (to 2016); none over 1970-2010; cross-country bond carry 0.37 after 1984; 2022 shock and 2022-24 inversion untested"
    long_only_note: "Long-or-cash version never published; KMPV timing Sharpe 0.60 (vs zero) and 0.31 (vs mean) is long-short"
    corr_notes: "Near-duplicate of XA10 in information; overlaps XA23 (rate inputs) and XA06, XA18 (same sleeve)"
    cost_sensitivity: low
    data: have
    lab_status: "H039 REJECTED (this rule)"
  - id: XA12
    name: "Credit-spread timing (LQD against IEF)"
    family: carry
    definition: "At ME(m), hold LQD in place of IEF in the bond sleeve for month m+1 if BAA10Y at ME(m) exceeds its mean over the previous 60 month-ends; otherwise hold IEF. Long-short mode: long LQD and short a duration-matched IEF position when above, the reverse when below."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "LQD, IEF (HYG as an alternative credit fund from 2007)"
    sources: "KMPV 2018 JFE; Asvanunt-Richardson 2017 JFI; Greenwood-Hanson 2013 RFS; López-Salido-Stein-Zakrajšek 2017 QJE; CXO 2022 (carried over)"
    evidence_tier: "T1 (in sample)"
    verdict: CONTESTED
    after_publication: "No out-of-sample test of high-yield, investment-grade and Treasury timing found; raw spread ranking only 0.07; spreads show little power for SPY"
    long_only_note: "Switching between LQD and IEF is long-only but not duration-matched (LQD duration differs from IEF's)"
    corr_notes: "Credit carry crashes around recessions; related to XA25 (LQD input) and H035's credit vote"
    cost_sensitivity: low
    data: "missing: FRED BAA10Y (daily from 1986)"
    lab_status: "related H035 REJECTED"
  - id: XA13
    name: "Defensive / betting against beta across sector and asset-class funds"
    family: defensive
    definition: "At ME(m), beta_i = cov(r_i, r_SPY) / var(r_SPY) over the last 252 daily returns, for the nine sector SPDRs (sector version) or for A (cross-asset version). Long-only: equal weight in the three lowest-beta sectors (or lowest-beta third of A). Long-short (Frazzini-Pedersen): long the below-median-beta funds rank-weighted and scaled to beta 1, short the above-median funds scaled to beta 1."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "nine sector SPDRs; or SPY, EFA, EEM, IEF, TLT, LQD, HYG, GLD"
    sources: "Frazzini-Pedersen 2014 JFE 111(1); Asness-Frazzini-Pedersen 2014 FAJ 70(4); Quantpedia country BAB summary; Novy-Marx-Velikov 2022 JFE 143(1) (content UNVERIFIED)"
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "No post-2009 cross-asset test found; construction and cost critique published 2022"
    long_only_note: "The published premium needs leverage of the low-beta leg to beta 1; long-only low-beta holds less risk and, cross-asset, becomes bond-heavy"
    corr_notes: "Opposite tilt to XA04 in high-beta momentum phases; sector version leans to XLU, XLP, XLV; cross-asset version overlaps the Treasury sleeve signals"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA14
    name: "Same-calendar-month seasonality"
    family: seasonality
    definition: "For month m+1 with calendar month k, score_i = mean of fund i's returns in calendar month k over the last 20 years (at least 5 years required), for i in the nine sector SPDRs (or G, or A). Long-only: equal weight in the top 3 during month m+1. Long-short: top 3 minus bottom 3. KLN 2021 variant: subtract the mean of the other eleven months."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "nine sector SPDRs (or SPY, EFA, EEM; or A)"
    sources: "Keloharju-Linnainmaa-Nyberg 2016 JF 71(4) and 2021 JFE 139(1); Heston-Sadka 2008, 2010; Li-Liu-Miao-Tse 2024 IREF; Zaremba et al. 2020 JBF; Quantpedia 2024 (carried over)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Commodity seasonality only in early years (to 2023); sector SPDRs 2000-2023 one-lag version at best equal to the benchmark"
    long_only_note: "Long-only top 3 of 9 sectors keeps equity beta; the index-level premium (0.48% a month, t 2.20, countries) was long-short"
    corr_notes: "Low expected correlation with price-trend signals; offset by seasonal reversal (KLN 2021); fixed-month calendars like XA15 are a different family. With SPDR history alone, ten annual lags first exist in 2009; earlier signals would need sector index history"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA15
    name: "Halloween (November-April) in equity funds"
    family: calendar_behavioural
    definition: "Own the equity funds (SPY, EFA, EEM; optionally all of E) from the close of the last session of October to the close of the last session of April; cash from the last session of April to the last session of October."
    rebalance: "twice a year"
    holding: "six months"
    instruments: "SPY, EFA, EEM (and QQQ, IWM, DIA)"
    sources: "Andrade-Chhaochharia-Fuerst 2013 FAJ 69(4) (new); Zhang-Jacobsen 2021 JIMF 110 (carried over)"
    evidence_tier: "T1 (out of sample)"
    verdict: ALIVE
    after_publication: "Out of sample after the original publication: 37 countries about 10 points higher November-April (Andrade et al. 2013; sample end not on the page); 30 of 37 countries beat buy-and-hold September 1998 to April 2017; one practitioner page rates global out-of-sample results significantly negative"
    long_only_note: "The published 0%/200% timing is levered; long-only 0%/100% is in the market half the year"
    corr_notes: "Fixed calendar, so unrelated to signal timing but shares equity exposure with XA01, XA03, XA05; also reported in size, value, FX carry and credit premiums"
    cost_sensitivity: low
    data: have
    lab_status: "H016 INSUFFICIENT_DATA"
  - id: XA16
    name: "Volatility-managed exposure"
    family: volatility_timing
    definition: "At ME(m), RV_i = (252/n) * sum of squared daily returns of fund i over month m (n sessions); c_i = median of all past month-end RV_i values (expanding, no look-ahead). Weight for month m+1: w_i = min(1, c_i / RV_i) in fund i, rest in cash. Apply to equity and credit funds."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY, QQQ, IWM, EFA, EEM, HYG, LQD"
    sources: "Moreira-Muir 2017 JF 72(4); Liu-Tang-Zhou 2019 JPM 46(1); Cederburg-O'Doherty-Wang-Yan 2020 JFE 138(1); Barroso-Detzel 2021 JFE 140(3); Harvey et al. 2018 JPM 45(1); Bongaerts-Kang-van Dijk 2020 FAJ 76(4) (carried over)"
    evidence_tier: T1
    verdict: CONTESTED
    after_publication: "Real-time versions usually earn lower Sharpe across 103 strategies; corrected market version beats the market only in the financial crisis; survives costs only for the market and only in high sentiment"
    long_only_note: "Unlevered traders can only scale down, so the published up-scaling in calm periods is unavailable (capped at 1)"
    corr_notes: "Adds a short-term momentum element (leverage effect, Harvey et al.); leans opposite to XA22 (cuts exposure when volatility is high)"
    cost_sensitivity: low
    data: have
    lab_status: none
  - id: XA17
    name: "Turn of the month in equity funds"
    family: month_payment_cycle
    definition: "Own the fund from the close of the second-last session of month m to the close of the third session of month m+1 (the last session plus the first three); cash otherwise."
    rebalance: "monthly"
    holding: "four sessions"
    instruments: "SPY, EFA, EEM (and other equity funds)"
    sources: "McConnell-Xu 2008 FAJ 64(2) (new); Han-Han-Tian 2025 FRL 71; Etula et al. 2020 RFS 33(1); Nathan-Suominen-Tasa 2026 SSRN (carried over)"
    evidence_tier: T1
    verdict: DEAD
    after_publication: "Vanished since 2001 at the US index level (2025); T+1 moved stock-level pre-month-end selling one day later after May 2024; no international test after 2005 found"
    long_only_note: "Long-only by nature"
    corr_notes: "Overlaps XA18 and XA19 sessions at month-end, and some FOMC weeks (XA20)"
    cost_sensitivity: medium
    data: have
    lab_status: "H003 REJECTED (SPY version)"
  - id: XA18
    name: "Month-end Treasury duration extension"
    family: bond_index_flows
    definition: "Own TLT (or IEF) from the close of the fourth-last session of the month to the close of the last session (three sessions); cash otherwise."
    rebalance: "monthly"
    holding: "three sessions"
    instruments: "TLT, IEF"
    sources: "Hartley-Schwarz 2019 working paper; CXO (TLT since 2002); Dyer-Fleming-Shachar Liberty Street 2026 (carried over)"
    evidence_tier: "working paper; PRACTITIONER"
    verdict: CONTESTED
    after_publication: "Untested in peer review; the ETF evidence is mixed; month-end closing volume share rose 2021-2025"
    long_only_note: "Long-only by nature"
    corr_notes: "Same sessions as XA17's start and XA19's last week; same sleeve as XA06, XA10, XA11"
    cost_sensitivity: medium
    data: have
    lab_status: "H007 SHADOW (this rule)"
  - id: XA19
    name: "Month-end 60/40 rebalancing flow"
    family: rebalancing_flows
    definition: "From the last close of month m-1, simulate w(d) = w(d-1)(1+r_SPY(d)) / (w(d-1)(1+r_SPY(d)) + (1-w(d-1))(1+r_IEF(d))) with w = 0.60 at the start. In the last five sessions of month m, hold IEF if w(d-1) > 0.60, else SPY. On the first session of month m+1, hold SPY if w measured four sessions earlier was > 0.60, else IEF. Outside these sessions hold the lab's default (cash or 60/40)."
    rebalance: "daily within the last five sessions and the first session of each month"
    holding: "one session each"
    instruments: "SPY, IEF (TLT as an alternative)"
    sources: "Harvey-Mazzoleni-Melone 2025 NBER w33554 (carried over)"
    evidence_tier: "NBER working paper (in sample)"
    verdict: ALIVE
    after_publication: "Untested after publication (2025); in sample 1997-2023 includes post-2008 years"
    long_only_note: "Published as long-short futures; a long-only SPY/IEF switch captures roughly half the spread"
    corr_notes: "Overlaps XA17 and XA18 sessions; stronger at quarter-ends"
    cost_sensitivity: medium
    data: have
    lab_status: "H004 SHADOW"
  - id: XA20
    name: "FOMC cycle: even weeks including the pre-FOMC day"
    family: event_risk_premium
    definition: "With day 0 = each scheduled FOMC announcement day from the lab's FOMC date file, own SPY on days -1 to +3, 9 to 13, 19 to 23 and 29 to 33 of the cycle (weeks 0, 2, 4, 6; day counting to be checked against Cieslak et al.); cash otherwise."
    rebalance: "per FOMC cycle"
    holding: "about four to five sessions per even week"
    instruments: "SPY (international funds untested)"
    sources: "Cieslak-Morse-Vissing-Jorgensen 2019 JF 74(5) (new); Lucca-Moench 2015 JF 70(1); Kurov-Wolfe-Gilbert 2021 FRL 40 (carried over)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Pre-FOMC drift essentially gone after 2015; Cieslak et al. report the Lucca-Moench result not significant after publication"
    long_only_note: "Long-only by nature"
    corr_notes: "Week 0 can overlap XA17 (turn of month); FOMC dates also drive XA06 via post-FOMC Treasury momentum"
    cost_sensitivity: medium
    data: have
    lab_status: "H023 REJECTED (even weeks); H005, H006, H027 REJECTED (pre-FOMC); H024 REJECTED (post-FOMC TLT)"
  - id: XA21
    name: "Pre-holiday sessions in equity funds"
    family: calendar_behavioural
    definition: "Own SPY (and other US equity funds) from the close two sessions before each NYSE holiday to the close of the last session before the holiday; cash otherwise."
    rebalance: "per holiday (about nine a year)"
    holding: "one session"
    instruments: "SPY, QQQ, IWM, DIA"
    sources: "Ariel 1990 JF 45(5) (carried over)"
    evidence_tier: "T1 (original sample only)"
    verdict: CONTESTED
    after_publication: "No rigorous out-of-sample test after 2020 found; other-asset versions rest on practitioner material"
    long_only_note: "Long-only by nature"
    corr_notes: "Some pre-holiday sessions fall at month-ends (XA17) or year-end"
    cost_sensitivity: medium
    data: have
    lab_status: "H011 REJECTED"
  - id: XA22
    name: "VIX level as an equity timer"
    family: macro_timing
    definition: "At ME(m), own SPY in month m+1 if the VIX close at ME(m) exceeds the median VIX close of the previous 252 sessions; otherwise cash."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: SPY
    sources: "Johnson 2017 JFQA 52(6) (new); Banerjee-Doran-Peterson 2007 JBF and Giot 2005 (UNVERIFIED); Goyal-Welch-Zafirov 2024 RFS; Nagel 2012 (carried over)"
    evidence_tier: "T1 (conflicting)"
    verdict: CONTESTED
    after_publication: "Option-implied predictors fail out of sample in GWZ (SVIX -2.90%, variance risk premium -8.88%); Johnson's published claim is about variance products, not the index"
    long_only_note: "Long/flat; in the market about half the time by construction"
    corr_notes: "Leans opposite to XA16; high VIX coincides with XA01 exits. A term-structure variant would need VIX3M or VIX futures (not held)"
    cost_sensitivity: low
    data: have
    lab_status: "related H006 REJECTED (FOMC day when VIX above median)"
  - id: XA23
    name: "Relative T-bill rate as an equity timer"
    family: macro_timing
    definition: "At ME(m), own SPY in month m+1 if IRX at ME(m) is below the mean of IRX over the previous 12 month-ends; otherwise cash."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: SPY
    sources: "Campbell 1987 via Goyal-Welch-Zafirov 2024 RFS 37(11); CXO 2022 (carried over)"
    evidence_tier: T1
    verdict: WEAKENED
    after_publication: "Out-of-sample R2 0.14% (one asterisk) in the 2024 re-test; term spread 0.02% and credit spreads show no power"
    long_only_note: "Long/flat timing of one fund; the OOS R2 implies a Sharpe gain of a few hundredths at most (stacking note arithmetic)"
    corr_notes: "Rate-based like XA11; H035 combined a T-bill input with credit"
    cost_sensitivity: low
    data: have
    lab_status: "related H035 REJECTED"
  - id: XA24
    name: "One-month sector momentum (reversal is the contested opposite sign)"
    family: short_term_cross_section
    definition: "At ME(m), score_s = R_s(ME(m-1), ME(m)) for the nine sector SPDRs. Momentum sign: equal weight in the top 3 for month m+1. Long-short: top 3 minus bottom 3. Reversal variant: hold the bottom 3."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "nine sector SPDRs"
    sources: "Moskowitz-Grinblatt 1999 JF (one-month detail UNVERIFIED); Hameed-Mian 2015 JFQA 50(1-2); Du 2024 Quantpedia"
    evidence_tier: "T1 (conflicting, not at ETF level)"
    verdict: CONTESTED
    after_publication: "No ETF test of the one-month horizon found; one- and three-month ETF rankings more volatile (Du 2024)"
    long_only_note: "Long-only top 3 keeps equity beta"
    corr_notes: "Same input as XA02 but cross-sectional; overlaps XA04 holdings when trends persist"
    cost_sensitivity: medium
    data: have
    lab_status: "related H036 and H009 REJECTED"
  - id: XA25
    name: "LQD's last-month return as an SPY timer"
    family: lead_lag
    definition: "At ME(m), own SPY in month m+1 if R_LQD(ME(m-1), ME(m)) > 0; otherwise cash."
    rebalance: "monthly at ME(m)"
    holding: "one month"
    instruments: "SPY (signal from LQD)"
    sources: "CXO 2018 Bond and Stock ETFs Lead-lag; Tolikas 2018 EJF; Downing-Underwood-Xing 2009 JFQA (carried over)"
    evidence_tier: "PRACTITIONER (in sample)"
    verdict: CONTESTED
    after_publication: "In-sample 2007-2018 only, gains mostly 2008-09; most ETF lead-lags peak at lag zero"
    long_only_note: "Long/flat timing of SPY"
    corr_notes: "Overlaps XA01 and XA07 (trend-like condition on a bond input) and XA12 (credit input)"
    cost_sensitivity: low
    data: have
    lab_status: "none (H030 REJECTED is a different SPY-to-EFA lead-lag)"
```
