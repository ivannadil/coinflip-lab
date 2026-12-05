# Month-end cash selling in the cross-section of large US stocks: the intramonth momentum cycle, the stock-level dash for cash, and flow-driven selling

_Compiled on 2026-12-04 by the literature scout (file dated 2026-12-05 as asked). Paper trading only. These are leads, not recommendations. The note builds on section 2.7 of `2026-11-29-dated-demand-in-single-stocks.md`, entry A1 of `2026-11-29-payment-and-tax-calendars.md` and entry 2 of `2026-11-21-calendar-overnight-and-flow-effects.md`, and corrects them where the papers now say otherwise. I did not open `research/memory/lessons.yaml`, `research/memory/regimes/`, `research/reports/`, `research/audits/` or any backtest result._

**The question.** The lab buys only, so: which large US stocks, if any, earn more than similar stocks over fixed days around month-end, and by how much? There are two legs:
- **(a)** hold past winners inside the selling window before month-end;
- **(b)** buy the window's losers when the window ends and hold them through the turn of the month.

## Graveyard check (read before any search)

- **H009** (REJECTED: G2, G5, G7, G8, G9) held the three strongest sector funds from D−10 to D−5 before month-end. It is the sector-fund form of this cycle's winner leg. The paper now shows the window effect sits in the loser leg, and winners earn no more inside the window than outside it (Part 1). That is a statement about the evidence, not about why H009 failed.
- **H003** (turn of the month in SPY) and **H031** (mid-month payday) are index-level calendar rules. Both were rejected. Nothing here re-tests them. The papers below are about which stocks move against the market.
- **D01, D05, D07, D09 and R001** bought five-session losers against their sector, and all failed. I did not re-research reversal itself.
  - Leg (b) in its Etula form is a short-term reversal tied to a calendar date: sort on the window's own return, then buy the losers when the window closes.
  - What differs from the D-rules: the entry day is fixed by the settlement calendar, and the losers are the window's (or the past year's) losers rather than those of any five sessions.
  - A changed rule would be a new card with a new id.
- **Correction to the 11-29 note (section 2.7).** That note says the lab tested a sector-fund version as H022. The registry shows the sector-fund version is H009; H022 is the ten-month trend rule.
- **What is new since the lab's first reading.**
  - I read the paper itself (main text and internet appendix), so each leg now has a size.
  - A companion paper by the same group ("Anomalies on a Schedule", August 2026) and the full text of Etula et al. add stock-level evidence on what happens after the window.

## How sources were read

- **PDFs.** No PDF renders on this machine (`pdftoppm` is missing).
  - I read PDFs through a public text-extraction service (r.jina.ai), giving it only the public paper URL.
  - The numbers come from the extracted text, read in chunks by the fetch tool's model. I did not see any figure, and a few tables were only partly visible; I say so where it matters.
  - **Full text (extracted)** marks these sources.
- **Blocked sites.** SSRN showed a bot wall for every paper, and Alpha Architect returned 403.
- **Forward citations.**
  - Sources: OpenAlex's list of works citing Etula et al. (69 listed, all pages read), and its list of works citing the intramonth paper (2 listed).
  - Google Scholar was not reachable, and Semantic Scholar returned 429.
  - The OpenAlex pages carried a notice asking automated clients for an email address. I sent none.
- **Labels.** **PRACTITIONER** marks firm or blog material. **(snippet)** marks a search excerpt only, which is UNVERIFIED.

---

## Short answer

- **The sort.** Past return over months −12 to −2, skipping the latest month. Raw returns, not residuals. Deciles on NYSE breakpoints, value-weighted, market-adjusted. It is not a one-month sort.
- **The window.** [τ−9, τ−4], where τ is the last trading day of the month, held fixed over 1980-2025. After T+1 began on 28 May 2024, the losers' selling moved one day later, from τ−4 to τ−3.
- **The loser leg carries the effect.**
  - Losers: −7.98 bp a day against the market inside the window (t = −3.75), against −0.87 outside it (t = −0.58).
  - S&P 500 members: −8.77 bp a day (t = −2.71).
  - Value-weighted results are stronger than equal-weighted.
- **The winner leg does not.** Winners earn +2.17 bp a day inside the window and +1.52 outside it. The difference is +0.65 bp a day (t = 0.39).
- **After the window, past-year losers (12-1 losers) get back only a little.** These are value-weighted market-adjusted returns from the τ−4 close to the τ+4 close (my arithmetic from the paper's Table 7):

  | Group | τ−4 to τ+4 | τ+4 to τ+9 |
  |---|---|---|
  | Losers | +14.2 bp | gives it all back |
  | Middle deciles | +2.8 bp | — |
  | Winners | +15.8 bp | keeps rising |

  The paper gives no t-statistic for these changes. Its cap-weighted test of recovery is not significant (t = 0.75).
- **Stocks sorted on their own fall inside the window bounced harder in 1995-2013.** The window's worst tenth beat its best tenth by 0.72% over T−3 to T−1 (t = 4.19; Etula et al.).
- **Stocks far below their 52-week high partly reverse after the window.** They beat the stocks nearest their highs by 4.61 bp a day over [τ−3, τ+3] (t = 2.23). This is a long-short figure for 1963-2025 (Anomalies on a Schedule).
- **Crash risk at the start of the month.**
  - Winners-minus-losers crashes cluster in the first four trading days of the month (z = 4.68).
  - About 30 extreme days make the month-start average negative.
  - The paper does not split those days by leg.
- **Gaps in all of these papers.**
  - None includes costs.
  - None splits its results at 2016.
  - None tests a long-only portfolio, or a universe limited to the 200 largest stocks.

## Verdicts (one line each)

- **(a) Holding past winners inside the selling window: DEAD (never shown).** In the only paper that splits the legs, US winners earn +2.17 bp a day against the market inside the window and +1.52 outside it. The difference is +0.65 bp (t = 0.39), and the T+1 change moved only the losers.
- **(b) Buying the window's losers when it closes and holding through the turn: CONTESTED.**
  - For: stocks that fell most during the window rebounded strongly in 1995-2013 (+0.72% against the window's winners over T−3 to T−1, t = 4.19). Stocks far below their 52-week high also partly reverse after the window (t = 2.23, long-short, 1963-2025).
  - Against: past-year losers recover only about 14 bp by τ+4. That is no more than past-year winners gain on the same days. The cap-weighted recovery test is not significant (t = 0.75), and the gain is gone by τ+9.
- **Context, not a long-only leg: the losers' fall inside the window: ALIVE in sample.** It is a working paper with data to 2025. The fall is stronger in S&P 500 members (−8.8 bp a day, t = −2.71), and the T+1 change moved it one day later, as the mechanism predicts.

## Exact window dates

| Source | Selling window | After the window | Settlement notes |
|---|---|---|---|
| Nathan-Suominen-Tasa 2026 (NST) | [τ−9, τ−4]. τ = last trading day of the month; τ′ = last trading day of the month before | **Rest:** [τ′+1, τ−10] plus [τ−3, τ]. **Mid:** [τ′+4, τ−10]. **Rebound:** peaks at τ+4 (4th trading day of the next month) and is gone by τ+9. **Crash days:** cluster in [τ′+1, τ′+4] | Window fixed over T+5, T+3, T+2 and T+1. After 28 May 2024 the edge moved from τ−4 to τ−3, so [τ−8, τ−3] is my reading of a single-day test. May 2024 is dropped as the switch month. The US move to T+2 (5 Sep 2017) showed no shift (p = 0.60) |
| Nathan-Suominen 2026 (AoS) | [τ−9, τ−4] | **Post:** [τ−3, τ+3]. **Placebo:** [τ−15, τ−10] | T+2 era: 5 Sep 2017 to 30 Apr 2024. T+1 era: 1 Jun 2024 to 31 Dec 2025 |
| Etula et al. 2020 | T−8 to T−4 (T = last trading day; T+3 era, July 1995 to 2013) | **Buying:** T−3 to T−1 and T to T+3. **Negative reversal:** T+4 to T+8 | Institutions are net sellers from T−6 to T−3 (peak T−4) and net buyers from T−1 to T+3 |
| Choi et al. 2021 | — | Turn of month: the last calendar day plus the first three to five trading days | — |
| McConnell-Xu 2008 | — | The last trading day plus the first three | — |

Settlement dates:
- **T+3 to T+2: 5 September 2017.** This is stated in AoS and in NST's Table IA.18; the SEC compliance date appeared in a search excerpt of the adopting release (34-80295).
- **T+2 to T+1: 28 May 2024.** This is stated in NST, in AoS, and in the opened FTSE Russell note (Batho, February 2024, PRACTITIONER).

---

## Part 1. "The Intramonth Momentum Cycle" (the paper itself)

**Record.**
- **Paper.** Nathan, D., M. Suominen and J. Tasa (2026), "The Intramonth Momentum Cycle." Working paper, not peer-reviewed.
- **Version and authors.** SSRN 6426026, doi 10.2139/ssrn.6426026. The title page is dated 6 November 2026. Nathan is at Hong Kong Polytechnic University; Suominen and Tasa are at Aalto University School of Business. JEL codes G11, G12, G14 and G23.
- **Links.**
  - [Main text PDF](https://danielrnathan.com/assets/pdf/The_Intramonth_Momentum_Cycle.pdf).
  - [Internet appendix PDF](https://danielrnathan.com/assets/pdf/The_Intramonth_Momentum_Cycle_Appendix.pdf). It is undated; its data run to 31 Dec 2025.
  - [Author page](https://danielrnathan.com/). It lists the 6 Nov 2026 revision and a replication package "coming soon". It lists no conference presentations.
  - Press: an Institutional Money article (5 Oct 2026, German), which I did not open.
- **Read:** full text and internet appendix (extracted).

**Question.** When within the month is momentum earned, and who causes it?

**Data.**
- CRSP common stocks on NYSE, AMEX and NASDAQ, 1980-2025, with delisting returns. The same sorts are run back to 1927 for history.
- Twenty developed markets from Compustat Global, 1991 to February 2026.
- TAQ trade direction (2003-2022), Thomson S12 fund holdings, and Morningstar daily fund flows (2008-2023).

**The sort, which answers the lab's first question.**
- Past return over months −12 to −2, skipping the most recent month (the Jegadeesh-Titman 12-1 sort).
- The returns are raw. The text does not mention residual returns.
- Stocks are put into deciles on NYSE breakpoints. Each stock's decile stays fixed within the calendar month.
- The main portfolios are value-weighted by lagged market cap. Equal-weighted versions are also reported.
- Daily returns are adjusted by Kenneth French's value-weighted market return.

**The window.**
- PreTOM is [τ−9, τ−4], six trading days.
- The baseline keeps the window fixed through every settlement regime. Footnote 5: shifting it to each era's settlement rule leaves the estimates "essentially unchanged".
- The window was not pre-registered. Its six-day length "captures the deepest part of the market index decline in our sample".

**Each leg separately** (Table 1: value-weighted, bp a day against the market, Newey-West t with 21 lags, 1980-2025):

| Portfolio | Rest of month | PreTOM [τ−9, τ−4] | PreTOM − Rest |
|---|---|---|---|
| Losers (bottom decile) | −0.87 (t = −0.58) | **−7.98 (t = −3.75)** | −7.12 (t = −2.79) |
| Winners (top decile) | +1.52 (t = 1.78) | +2.17 (t = 1.63) | **+0.65 (t = 0.39)** |
| Winners minus losers | +2.39 (t = 1.24) | +10.15 (t = 3.62) | +7.76 (t = 2.28) |

- **Other benchmarks** (Table IA.27, bp a month of contribution to winners minus losers, 1980-2025):

  | Benchmark | Winner leg | Loser leg |
  |---|---|---|
  | Rest | +3.9 (t = 0.39) | +42.7 (t = 2.73) |
  | Mid-month [τ′+4, τ−10] | +15.0 (t = 1.60) | +30.3 (t = 1.86) |
  | Mid-month, outliers cleaned | +16.9 (t = 1.81) | +28.8 (t = 2.14) |

  So the winner leg never reaches t = 2.
- **International** (19 markets, 1991 to Feb 2026, bp a day):

  | Leg | Inside the window | Outside | Difference |
  |---|---|---|---|
  | Winners | +4.40 | +2.31 | +2.09 (t = 1.56) |
  | Losers | −5.52 | −2.34 | −3.18 (t = −2.24) |

  The loser difference is negative in 14 of 19 markets. Japan shows none.
- **Stock-level regressions** (Table 2, loser × window, bp a day):

  | Specification | Value-weighted | Equal-weighted |
  |---|---|---|
  | Baseline | −7.15 (t = −3.08) | −2.55 (t = −1.85) |
  | With spread controls | −8.04 (t = −2.82) | −4.35 (t = −2.83) |

  A 60-month CAPM beta control leaves −7.02.

**In large stocks.**
- **S&P 500 members.** Loser × window is −8.77 bp a day (t = −2.71), against −4.62 (t = −2.53) for non-members (value-weighted, 1980-2025, Table IA.19). That is about −53 bp over the six days (my arithmetic). Winners are not reported by membership.
- **Value against equal weights.** Value-weighted results are stronger throughout. For 2002-2025 the loser leg's window-minus-rest difference is −8.73 value-weighted (t = −2.02) but only −0.80 equal-weighted, which is not significant (Table IA.4).
- **Spreads.** The loss is largest among losers with the narrowest spreads. Window × spread = +1.54 (t = 2.35), so a wider spread means a smaller loss.
- **Distance from the 52-week high.**
  - Within the losers, those farthest below their high lose 9.6 bp a day more than those nearest it inside the window (t = −2.79), and 2.2 bp more outside it (t = −0.82). The widening is −7.3 (t = −1.81).
  - 89% of the farthest-below group pay no dividend.

**Over time.**
- **Loser × window, value-weighted:** −5.15 (t = −2.07) in 1980-2001 and −9.02 (t = −2.35) in 2002-2025.
- **Winners minus losers on other days fell after 2001,** from +7.01 to −1.95 bp a day, while the window held at about +10.
- **Since 2002 (Table IA.26):**

  | Days | bp a month |
  |---|---|
  | Window | +60.4 (t = 2.19) |
  | Other days | −28.7 |
  | Full month | +31.7 (t = 0.64) |

  That is what the abstract means by "all of the premium since 2002". Since 2002, momentum over the whole month is not significant.
- **The loser difference builds from the 1960s** (value-weighted, bp a day): about 0 before 1962, −5.45 in 1962-1980, −5.51 in 1980-2001 and −8.73 in 2002-2025.
- **No split at 2010 or 2016 is reported.** The nearest evidence comes from cell means for the loser decile on single days, with no t-statistics:
  - In the T+2 era (October 2017 to April 2024), the mean return on τ−4 was −25.10 bp, against −6.86 bp before (Table IA.18).
  - In the T+1 era, the mean on τ−3 was −31.36 bp (see below).
- **Window chosen on early data, then tested later** (Table IA.20, winners minus losers, bp a day over 2001-2025):

  | Window | Earns in 2001-2025 |
  |---|---|
  | The paper's [τ−9, τ−4] | 9.06 (t of the difference 2.02) |
  | Best window on 1980-2000, [τ−8, τ−4] | 10.45 (t = 1.93) |
  | Best six-day block on 1980-2000, [τ−11, τ−6] | 6.07 (t = 1.09) |

**After the window (leg b).**
- **Table 7: cumulative market-adjusted return from the start of the window,** in bp over 552 months. The weighting is presumably value, as in the main tables; the extracted note did not say.

| Day | Losers | Deciles 2-9 | Winners |
|---|---|---|---|
| τ−4 (window closes) | −47.9 (t = −3.71) | −0.4 (t = −0.16) | +13.0 (t = 1.66) |
| τ+4 (4th trading day of next month) | −33.7 (t = −1.62) | +2.4 (t = 0.57) | +28.8 (t = 2.44) |
| τ+9 | −49.6 (t = −2.00) | +0.6 (t = 0.13) | +36.3 (t = 2.69) |

- **What Table 7 implies** (my arithmetic; **the paper gives no t-statistic for these changes**):

  | Leg | τ−4 close to τ+4 close | Against the middle | τ+4 to τ+9 |
  |---|---|---|---|
  | Losers | +14.2 bp | +11.4 | −15.9 |
  | Deciles 2-9 | +2.8 bp | — | −1.8 |
  | Winners | +15.8 bp | +13.0 | +7.5 |

  The conclusion says the same in words: about 30% of the window loss is back by τ+4, and it is gone by τ+9.
- **Recovery regression** (per one standard deviation more window selling, TAQ-signed):

  | Weighting | Window response | Turn-of-month recovery | Share recovered |
  |---|---|---|---|
  | Value-weighted | −131.6 bp (t = −13.25) | +8.7 bp (t = 0.75) | −11% to 24% (95%) |
  | Equal-weighted | −305.1 bp (t = −34.90) | +23.0 bp (t = 3.93) | 4% to 11% |

  Equal-weighted, 211.6 of the 305.1 bp is still missing after twelve months.
- **New entrants to the loser decile** lose 35.6 bp in their first window (t = −2.49) and about 106 bp over four months. They take about nine months to get back.
- **The paper's own caveat.** Turn-of-month buying (Ogden 1990; Etula et al.) lifts all stocks, losers most, and this can overstate the reversal.
- **Beta (my inference).** Losers have high betas; the most "dispensable" decile has a median beta of 1.52 (Part 2). Returns adjusted for the market but not for beta credit high-beta stocks when the market rises at the turn. I saw no beta-adjusted version of the rebound.

**Crash risk at the start of the month.**
- **Definition.** A crash day is one where winners minus losers falls below −200 bp.
- **When crashes happen.**
  - 35.3% of crash days fall in [τ′+1, τ′+4], against a calendar share of 26.7% (ratio 1.32, z = 4.68).
  - This holds at −100 and at −300 bp, and without the 2001-02, 2009 and 2020 episodes.
  - Inside the window, crashes occur at their normal rate.
- **A few days drive the month-start average.**

  | Days | Mean winners minus losers | After dropping the worst 1% of days |
  |---|---|---|
  | Month start | −5.5 bp a day | +4.0 |
  | Window | +10.2 | +17.2 |

  About 30 extreme days make the month-start average negative.
- **Is it a losers' rebound?** In what I read, the paper does not split crash days by leg. Daniel and Moskowitz (Part 6) tie momentum crashes to market rebounds after falls in volatile, panic markets, and to past losers' option-like payoffs. So "a few panic-rebound days on which losers jump" is my reading, not a tested result. For a buyer of losers, the average month-start gain would then come mostly from rare days.

**The T+1 natural experiment.**
- **Design.**
  - US settlement went from T+2 to T+1 on 28 May 2024. The prediction is that the window's last day moves from τ−4 to τ−3.
  - The test takes the change in the loser decile's return on τ−4 minus the change on τ−3, measured against control days 5-8 of the month.
  - There are 19 post-reform months (June 2024 to December 2025). May 2024 is dropped because its window ended before the change.
- **Loser decile mean, bp a day, before and after:**

  | Day | Before | After |
  |---|---|---|
  | τ−4 | −6.90 | +51.36 |
  | τ−3 | −3.69 | −31.36 |
  | Control days 5-8 | −3.51 | +7.04 |

- **Estimates.**
  - Boundary shift: +85.93 bp (t = 2.55) against all earlier months, and +85.66 (t = 2.16) against the T+2 era only. The authors' 95% interval is about 20 to 150 bp.
  - The shift is 196 bp larger for losers than for winners (t = 2.20). The winners' contrast moved the other way, and not significantly.
- **Checks.**
  - Eight pre-reform event-study terms are jointly zero (p = 0.64).
  - None of 305 placebo reform dates (1996-2021) gives as large a shift.
  - The authors: "Nineteen post-reform months is a short sample, so the magnitude is estimated loosely."
- **Europe.** Europe's move from T+3 to T+2 (6 October 2014, 13 markets) gives +17.65 bp (t = 2.00, p = 0.046; p = 0.067 when also clustered by country). Ten of the 13 markets moved the predicted way.
- **The US move from T+3 to T+2 (5 September 2017) shows no significant shift:** +13.08 bp (SE 25.22, p = 0.60). The authors guess that only the 2024 change put stock settlement on the same clock as fund redemptions (T+1).

**Who sells.**
- **Net selling (TAQ).** On ordinary days, losers carry 1.22 percentage points more net selling than other stocks (t = 20.20). Inside the window they carry 0.20 points more again (t = 2.50). The extra selling does not predict bad earnings news.
- **Funds with outflows close loser positions.** Loser × outflow = 0.0728 (t = 4.66), while inflows do nothing (t = 0.47).
- **Flow pressure.** Value-weighted losers face 0.76 bp of shares outstanding more outflow pressure than winners inside the window (t = 8.22).
- **Fund cash.** The median fund's cash share fell from 4.5% (1992-1997) to 1.1% (2016-2024). The paper links the 2016 fall to SEC Rule 22e-4 but does not test it.
- **Not quarter-ends or December.** Quarter-end months are not stronger (loser × window × quarter-end = +0.99, t = 0.18). Without December, the loser effect is −7.03.

**Costs.** None. The paper has no cost, turnover or implementability analysis. Its only spread figures are descriptive, for all CRSP stocks equally weighted (mean quoted spread 8.37% for losers, 2.98% for winners). They say nothing about the top 200.

**Mechanism claimed.**
- Month-end payments need settled cash.
- Institutions sell their most dispensable holdings (losers far below their 52-week highs) in the days before the last sale that settles in time.
- The settlement lag sets the day.

**Limits.**
- The paper is unrefereed.
- It is framed long-short throughout.
- It has no large-cap-only table beyond the S&P 500 split, and no split after 2016.
- The T+1 sample is 19 months.
- The window's length was chosen with knowledge of the market's path.

**Where the 11-29 note's figures came from.**
- **"7.2 bp a day"** was a summary figure. The paper gives −7.98 (the level), −7.12 (the difference from Rest) and −7.15 (the stock-level regression).
- **"77% of the cumulative return"** (Quantpedia) is the share of log wealth: ln 18.78 / (ln 18.78 + ln 2.37) = 0.77 (my arithmetic). The paper's own share of the mean premium is 63%, with a bootstrap interval of 33% to 150% (Table IA.26).

## Part 2. "Anomalies on a Schedule": which stocks are sold (dispensability)

**Record.**
- **Paper.** Nathan, D. and M. Suominen (2026), "Anomalies on a Schedule: Month-End Liquidity Demand and the Factor Zoo." Working paper, not peer-reviewed.
- **Version.** SSRN 6909918, doi 10.2139/ssrn.6909918 (from the OpenAlex record). "This version: August 2026."
- **Links.** [Main text PDF](https://danielrnathan.com/assets/pdf/Anomalies_on_a_Schedule.pdf) and [internet appendix PDF](https://danielrnathan.com/assets/pdf/Anomalies_on_a_Schedule_Appendix.pdf).
- **Read:** full text (extracted; the last quarter of the main text was not reached) and the internet appendix.
- **How found.** It is one of only two works OpenAlex lists as citing the intramonth paper.

**Data.** The 153 characteristics of Jensen, Kelly and Pedersen (2023), each as a decile long-short portfolio. NYSE breakpoints, value-weighted, February 1963 to December 2025.

**Dispensability.**
- **Definition.** At month-end, the within-month z-score of how far a stock sits below its highest close of the past 252 trading days.
- **The most dispensable decile** (Table IA.43):
  - mean size rank: the 24th percentile;
  - median beta: 1.52;
  - idiosyncratic volatility: high;
  - median dividend yield: 0.1%;
  - share with a negative 12-month return: 82%.
- **What the authors claim.** They call it a proxy for "liquidation candidacy".
- **For the lab.** It can be computed from daily closes.

**Findings.**
- **Share earned in the window.** 47% of the average anomaly premium is earned in [τ−9, τ−4]. The first principal component of daily factor returns earns 83% of its mean there.
- **The premium over time.**

  | Period | Average premium (bp a month) | Share earned in the window |
  |---|---|---|
  | 1963-1993 | 35 | 45% |
  | 1994-2025 | 23 | 49% |
  | Since 2010 | 10 | 55% |

- **Least-minus-most-dispensable decile** (raw, value-weighted, bp a day, Table IA.8):

  | Days | Spread |
  |---|---|
  | Mid-month placebo [τ−15, τ−10] | +1.67 (t = 0.72) |
  | Window [τ−9, τ−4] | +8.93 (t = 4.14) |
  | **After the window, [τ−3, τ+3]** | **−4.61 (t = −2.23)** |

  - The most dispensable stocks trail the least dispensable by about 54 bp inside the window. They then beat them by about 4.6 bp a day over the seven turn-of-month days, about 32 bp (my arithmetic).
  - Only the spread is reported. Neither decile is given alone or against the market.
- **Stock level** (Fama-MacBeth, top-minus-bottom dispensability quintile, window minus rest): −7.91 bp a day value-weighted (t = −3.65) and −7.11 equal-weighted (t = −4.61).
- **Size screens** (Table IA.42). Dropping stocks under $5 and below the NYSE 20th size percentile leaves the window spread at +6.6 bp a day, down from +8.9. There is no S&P 500 split.
- **T+1.**
  - The shift slope on dispensability is +52.2 bp per unit (placebo p = 0.010), and momentum's own shift is +183 bp.
  - Across 416 US equity ETFs the difference-in-differences is +36.9 bp a day per unit (t = 2.22).
- **Implementation.** None. The authors say the window return is pay for "standing ready to supply liquidity" when risk is most expensive, not a free arbitrage.

**Limits.** The paper is unrefereed, long-short and in raw returns. Its only large-cap check is the size screen. The reversal after the window is reported only as a spread.

## Part 3. Etula et al. (2020) at stock level

**Record.**
- **Paper.** Etula, E., K. Rinne, M. Suominen and L. Vaittinen (2020), "Dash for Cash: Monthly Market Impact of Institutional Liquidity Needs." *RFS* 33(1):75-111, doi 10.1093/rfs/hhz054. Peer-reviewed, open access.
- **Link.** [Aalto open-access PDF](https://acris.aalto.fi/ws/portalfiles/portal/40965155/hhz054.pdf).
- **Read:** full text (extracted). The internet appendix was not read.

**Data.** T is the month's last trading day.
- CRSP and Datastream index returns from 1980; the US also for July 1995 to 2013, the T+3 era.
- CRSP stocks, July 1995 to December 2013.
- Thomson fund holdings, ICI weekly fund flows (2007-2013) and ANcerno institutional trades (1999-2013).

**Index path** (CRSP value-weighted, since July 1995):

| Days | Average return a day |
|---|---|
| T−8 to T−4 | −0.03% |
| T−3 to T−1 | +0.12% |
| T | +0.04% |
| T+1 to T+3 | +0.12% |
| T+4 to T+8 | −0.03% |

Abnormal returns: −37 bp over T−8 to T−4, +25 bp over T−3 to T−1, and +48 bp over T−3 to T+3.

**Stock-level evidence** (the part the lab's earlier notes lacked).
- **Table 6: stocks sorted on their own T−8 to T−4 return.**
  - Sample: CRSP, price above $5, market cap above the NYSE 10th percentile, July 1995 to December 2013.
  - The table notes do not say how stocks are weighted, or whether returns are adjusted for the market.

| Decile (1 = fell most in the window) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 1−10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Return T−3 to T−1 | 0.98% | 0.72 | 0.60 | 0.58 | 0.53 | 0.48 | 0.46 | 0.44 | 0.41 | 0.26 | **0.72% (t = 4.19)** |
| Return T to T+3 | 0.65% | 0.52 | 0.52 | 0.46 | 0.39 | 0.42 | 0.43 | 0.36 | 0.41 | 0.31 | 0.34% (t = 1.78) |

  - Decile 1 beat the middle deciles (5-6) by about 0.47% over T−3 to T−1 and about 0.25% over T to T+3. That is about 0.7% over the seven days T−3 to T+3 (my arithmetic).
  - Sorted on T to T+3 instead, the bottom decile beat the top by 0.46% over T+4 to T+8 (t = 2.66).
- **Mutual-fund ownership (Figure 8).** The more a stock is owned by funds:
  - the lower its return in T−8 to T−4;
  - the higher its return in T−3 to T−1;
  - the lower its return in T+4 to T+8.

  The reversal correlation is more negative and "highly significant". The text gives no numbers.
- **Size and liquidity (Figure 10).**
  - The reversal is strongest for the largest and most liquid stocks; the gap between extreme deciles is significant at 1%.
  - For small and illiquid stocks it is not significant.
  - In the appendix, which I did not read, it is strongest in "volatile yet liquid" stocks, and ANcerno institutions mainly sell liquid stocks in T−8 to T−4.
- **Flow pressure (Lou 2012 method).** T−8 to T−4 returns are more than three times as negative for the three most-sold deciles as for the three most-bought.
- **Aggregate outflows (Table 8, ICI weekly).** Outflows predict lower T−8 to T−4 returns (−190.0, t = −2.87) and higher T−3 to T−1 returns (212.5, t = 4.30).
- **Who trades (ANcerno).**
  - Institutions are net sellers from about T−6 to T−3, with the peak at T−4. They are net buyers from T−1 to T+3.
  - On T−3 they sell in the morning and are flat by early afternoon. The text reports a morning-to-afternoon reversal on T−3 (correlation −0.23) from an unreported test.
- **Friday month-ends.** When T is a Friday, T−3 to T−1 returns are 2.5 times higher, and reversals are two to three times larger.
- **Funding.** Hedge funds supply liquidity at T−3 when the TED spread is low, and demand it when the spread is high (Table 11).
- **Cost to the sellers.** ANcerno institutions lost $45.9bn (26 bp of volume) in 1999-2013, which scales up to about $30.6bn a year.
- **Settlement.** Europe's 2014 move from T+3 to T+2 shifted the reversal (difference-in-differences −0.777, t = −3.66).
- **Strategy costs.** No strategy is tested. Footnote 13 calls the end of T−4 "the best time to invest" on historical returns.

**Limits.**
- The data end in 2013, in the T+3 era.
- Table 6 does not state its weighting, and it includes stocks down to the NYSE 10th percentile.
- The size and ownership results are correlations of window returns, not return spreads.

## Part 4. The turn of the month in the cross-section

- **Choi, D., C. Y. Hong, D. Lou and A. Mukherjee (December 2021), "Price Pressure and the Turn-of-the-month Effect: Evidence from Retirement Accounts."** ASSA 2022 conference paper, not peer-reviewed. The [AEA page](https://www.aeaweb.org/conference/2022/preliminary/paper/iQikdBKZ) serves the PDF; the [HKUST record](https://researchportal.hkust.edu.hk/en/publications/price-pressure-and-the-turn-of-the-month-effect-evidence-from-ret-2/) confirms the authors. **Read: full text (extracted).**
  - **Data.** 401(k) plan menus from SEC 11-K filings and Thomson holdings. Stocks for 2000-2012 (price at least $1); aggregate returns for 1926-2017.
  - **Turn of month.** The last calendar day plus the first three to five trading days.
  - **Size.** The stock-level turn-of-month return is about 15-20 bp.

    | Test | Equal-weighted | Value-weighted |
    |---|---|---|
    | Turn of month, 2000-2012 | 0.131 (t = 2.49) | 0.081 (t = 1.36) |
    | First trading day, 1991-2017 | 0.285 (t = 5.66) | 0.029 (t = 0.51) |

    The authors say the effect is "primarily on an equal-weighted basis".
  - **Retirement funds.** Stocks heavily held by 401(k) or target-date funds show a weaker turn of month, not a stronger one (insignificant), and higher mid-month returns (t of 1.73-2.33; 2.14-3.58 for target-date funds).
  - **Momentum.** Momentum × turn of month is 0.026 (t = 0.76). **There is no sign that past losers or winners do better at the turn.**
- **McConnell, J. J. and W. Xu (2008), "Equity Returns at the Turn of the Month."** *FAJ* 64(2):49-64, doi 10.2469/faj.v64.n2.11. [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html). Abstract only.
  - CRSP 1926-2005: the four-day turn averaged 0.15% a day value-weighted (0.22% equal-weighted), against −0.001% (0.04%) on other days.
  - It is not confined to small or low-priced stocks, nor to quarter- or year-ends, and it appears in 31 of 35 countries.
  - They find no sign that volume or fund flows are higher at the turn, so they reject month-end buying pressure as the cause.
- **Ogden, J. P. (1990), "Turn-of-Month Evaluations of Liquid Profits and Stock Returns."** *JF* 45(4):1259-1272. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v45y1990i4p1259-72.html). Abstract only. It is now verified; it was UNVERIFIED in the 11-29 payment note. Standard payment timing lifts returns at the turn (index returns, 1969-86).
- **Sias, R. (2007), "Causes and Seasonality of Momentum Profits."** *FAJ* 63(2):48-54, doi 10.2469/faj.v63.n2.4521. [IDEAS](https://ideas.repec.org/a/taf/ufajxx/v63y2007i2p48-54.html). Abstract only.
  - Six-month momentum with January excluded: 59 bp a month in other months, 310 bp in quarter-end months.
  - It is stronger in stocks with heavy institutional trading, and especially in December.
  - Sias reads it as window dressing and tax-loss selling.
- **Index level** (already in the lab's notes). The turn-of-month effect has vanished since 2001 (Han, Han and Tian, *FRL* 71, 2025, doi 10.1016/j.frl.2024.106461). I re-opened only the OpenAlex record; the finding comes from the 11-21 note. The lab rejected H003.

## Part 5. Flow-driven selling: which stocks funds sell, and how fast prices come back

- **Coval, J. and E. Stafford (2007), "Asset fire sales (and purchases) in equity markets."** *JFE* 86(2):479-512, doi 10.1016/j.jfineco.2006.09.007. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v86y2007i2p479-512.html). **Read: full text of [NBER w11357](https://www.nber.org/papers/w11357) (2005, extracted)**, not the journal version.
  - **Data and definitions.** Quarterly holdings, 1980-2003.
    - A forced sale is a holding cut by a fund with outflows above 5% of its assets.
    - A fire-sale stock is one where at least 15% of fund owners are net forced sellers. There are about 152 a year, about 2% of CRSP.
  - **Returns.** Cumulative abnormal return against the CRSP value-weighted market:
    - −10.07% over the event quarter (t = −11.52);
    - +7.74% back over months t+4 to t+12 (t = 4.43);
    - still −2.66% at t+12.
  - **Front-running.** The long-short earns 0.96-2.36% a month (t of 1.61-3.60), about halved by a momentum control. Costs are not netted.
  - **Limits.** No timing within the month, no size split, quarterly data only.
- **Lou, D. (2012), "A Flow-Based Explanation for Return Predictability."** *RFS* 25(12):3457-3489, doi 10.1093/rfs/hhs103. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/oup/rfinst/v25y2012i12p3457-3489.html). **Read: the July 2012 draft (HKUST-hosted PDF, extracted).**
  - **Data.** Quarterly holdings 1980-2006; price at least $5 and above the NYSE bottom size decile.
  - **Flow-induced trading (FIT), top-minus-bottom decile:**

    | Period | Equal-weighted | Value-weighted |
    |---|---|---|
    | Formation quarter | 1.73% a month (t = 7.77) | 2.12% a month (t = 5.96) |
    | Next year | about zero | about zero |
    | Years two and three | −0.30% a month (t = −2.70) | −0.46% a month (t = −2.80) |

  - **Momentum.** Expected FIT explains about half of 12-month momentum among large caps (t = 2.46) and under 20% among small caps. After controlling for it, momentum is no longer significant in large caps or after 1993.
  - **Limits.** No timing within the month.
- **Wardlaw, M. (2020), "Measuring Mutual Fund Flow Pressure as Shock to Stock Returns."** *JF* 75(6):3221-3243, doi 10.1111/jofi.12962. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v75y2020i6p3221-3243.html). Abstract only.
  - The widely used outflow-pressure measure (MFFlow) is "inadvertently a direct function of a stock's actual realized return".
  - Corrected, outflows give only a small quarterly drop that does not reverse.
  - The page did not say whether this also touches Lou's measure.
- **Andonov, A., K. A. E. Jansen and J. Rauh (October 2026), "When Cash Flows Turn Negative: Liquidity-Driven Selling by Pension Funds."** NBER w35896, doi 10.3386/w35896; CEPR DP 22053. Working paper. [NBER](https://www.nber.org/papers/w35896). Abstract only.
  - US public pension funds with negative operating cash flows meet shocks mainly by selling equities ($0.67 per dollar of shock).
  - They sell across their holdings, even after equities have fallen.
  - The page says nothing about the day of the month, about losers, or about prices.

## Part 6. Momentum crashes

- **Daniel, K. and T. J. Moskowitz (2016), "Momentum crashes."** *JFE* 122(2):221-247, doi 10.1016/j.jfineco.2015.12.002. [IDEAS](https://ideas.repec.org/a/eee/jfinec/v122y2016i2p221-247.html). Abstract only.
  - Crashes are partly predictable. They come in panic states after market falls, with high volatility, at market rebounds.
  - The authors tie them to the option-like payoffs of past losers.
  - Read with Part 1, the month-start crash days are plausibly days when losers jump in a rebound. That is my inference.

---

## Own sample, after the sample, after publication

| Effect | Paper's sample | After the sample | After publication | Fund launched |
|---|---|---|---|---|
| Losers fall in [τ−9, τ−4] (NST) | 1980-2025 (from 1927 for history; 19 markets 1991-2026) | 2026: no test found | Not published; first circulated in 2026. The T+1 months (June 2024 to Dec 2025) are inside the sample but are an outside check of the mechanism | None found |
| Winners inside the window | 1980-2025: no extra return in the window | — | — | — |
| 12-1 losers' rebound, τ−4 to τ+4 | 1980-2025: about +14 bp, gone by τ+9 | — | — | None |
| Window losers' reversal, T−3 to T+3 (Etula) | July 1995 to 2013 | Not re-tested in that form. The dispensable-stock spread still reverses after the window to 2025 (Part 2); 12-1 losers barely do (Part 1) | Published 2020 | None found |
| Dispensable stocks (AoS) | 1963-2025 | — | Not published | None |
| Stock-level turn of month (Choi et al.) | 2000-2012 | — | Unpublished | — |
| Index turn of month | 1926-2005 (McConnell-Xu) | Gone since 2001 (Han-Han-Tian) | — | None found |
| Fire sales (Coval-Stafford) | 1980-2003 | — | The standard outflow measure is disputed (Wardlaw 2020: no reversal once corrected) | — |
| Flow-induced trading (Lou) | 1980-2006 | — | — | — |
| Quarter-end momentum (Sias) | To about 2004 | NST: no quarter-end amplification inside the window, to 2025 | — | — |

**Funds launched.** None found. A search for turn-of-month or month-end funds found only strategy write-ups. The nearest thing to a product is Quantpedia's sector-ETF write-up of 17 August 2026 (Vojtko and Dujava, SSRN 7313598, PRACTITIONER). It is a write-up, not a fund, and its long leg is the lab's rejected H009.

## Conflicting findings

1. **Do the window's losses reverse?**
   - Etula et al.: window losers rebound strongly (+0.72% against window winners, t = 4.19, 1995-2013).
   - NST: 12-1 losers get back about 30% by τ+4 and lose it again by τ+9. Their cap-weighted recovery is not significant (t = 0.75), and the paper says the pressure is "not quickly reversed".
   - AoS: dispensable stocks partly reverse after the window (t = −2.23).
   - The three papers use different sorts (the window's return, the past year's return, distance from the high) and different samples.
2. **Large or small stocks?**
   - Larger: NST (S&P 500 members −8.77 against −4.62 for others; value-weighted stronger; equal-weighted not significant since 2002) and Etula et al. (the reversal is strongest in the largest, most liquid stocks).
   - Smaller: Choi et al. (the stock-level turn-of-month effect is mainly equal-weighted, and not significant value-weighted) and AoS (dispensable stocks are small on average, rank 24th percentile, though the effect survives size screens).
   - The two sides partly measure different things: the fall before month-end and its reversal, against the turn-of-month premium.
3. **Which day under T+3?**
   - Etula et al. (T+3 era): selling peaks at T−4 and the morning of T−3.
   - NST's settlement logic puts the T+3 edge one day earlier, at τ−5; their US and European T+3-to-T+2 tests compare τ−5 with τ−4. But their US test of the 2017 change found no shift (p = 0.60).
   - So for January 2016 to August 2017 the edge day is unsettled.
4. **Do fund flows cause it?**
   - Yes: Etula et al. (ICI outflows predict the window fall, t = −2.87, and the rebound, t = 4.30) and NST (funds with outflows close loser positions, t = 4.66).
   - No: McConnell-Xu (flows and volume are not higher at the turn) and Choi et al. (stocks heavy in retirement funds show no stronger turn of month).
5. **Flow-pressure measures.** Coval-Stafford's fire-sale losses reverse over the following year. Wardlaw finds the standard measure is mechanically tied to the stock's own return, and once corrected shows no reversal.
6. **Quarter-ends.** Sias finds momentum concentrated in quarter-end months. NST find quarter-end months no stronger inside the window (t = 0.18).
7. **Index against cross-section.** The index turn of month faded after 2001, and the lab's H003 failed. Meanwhile NST's value-weighted loser effect grew after 2002 (−9.02 against −5.15).
8. **Crashes.** Crash days cluster at the start of the month (NST, z = 4.68), but the paper does not show whether they are loser rebounds. Daniel-Moskowitz suggest they are.
9. **The lab's earlier figures.** "7.2 bp a day" and "77%" were summary figures. Part 1 gives the paper's own.

## State variables named by the literature

- **Settlement lag.** The edge is τ−4 until May 2024 and τ−3 after 28 May 2024 (NST, AoS). The 5 Sep 2017 change to T+2 showed no shift (NST). Under T+3, selling peaked at T−4 (Etula).
- **Past-year loser status.** The loser decile carries the window effect (NST).
- **Distance below the 52-week high.** This is the strongest "which loser" variable: a widening of −7.3 bp a day within losers (NST, section 6). Dispensability explains 72% of the variation in factor returns inside the window and 1% outside it (AoS).
- **Liquidity.** Narrow spreads go with a larger window loss (NST). The largest, most liquid stocks show the strongest reversal, and "volatile yet liquid" stocks the strongest of all (Etula).
- **Size and index membership.** S&P 500 members are stronger, and value weighting is stronger than equal weighting (NST).
- **Mutual-fund ownership and outflows.** Higher ownership goes with a stronger window fall and rebound (Etula). Aggregate weekly outflows deepen both (Etula, ICI data). Funds with outflows close loser positions (NST, Morningstar data).
- **Fund cash buffers.** At their lowest since 2016, with a 1.1% median (NST, descriptive).
- **Month-end on a Friday.** Reversals are two to three times larger (Etula).
- **Funding stress.**
  - When the TED spread is high, hedge funds take liquidity at T−3 instead of supplying it (Etula).
  - More loser closures in late 2008, but not in March 2020 (NST).
- **Market state at the month's start.** Crash days follow market falls in volatile, panic markets (NST, Daniel-Moskowitz).
- **Era.** Stronger after 2002 when value-weighted (NST). The window's share of anomaly premia is rising (AoS).
- **Dividends.** Non-payers dominate the most dispensable losers (89%, NST).
- **Not state variables.** Quarter-end months and December (NST).

## What the lab can measure, and what it would need

| Finding | What it needs | In the lab's data? | If not: free source and size |
|---|---|---|---|
| τ, τ′, the windows and settlement eras | Exchange calendar; the dates 5 Sep 2017 and 28 May 2024 | Yes | — |
| 12-1 losers and winners (NST) | 12 months of daily closes before each month | Yes, from about January 2017 if the bars begin in January 2016 | — |
| NYSE-breakpoint deciles | Returns of all NYSE stocks | No | Not free. Sorting inside the lab's universe is a different portfolio from the paper's |
| Value weights | Shares outstanding | No | SEC EDGAR XBRL company facts, free (see the 12-04 note; size not checked this session) |
| Market adjustment | A market return | Yes (SPY) | — |
| Distance below the 52-week high (NST section 6; AoS) | 252 daily closes | Yes, from about January 2017 | — |
| Window-return sort (Etula) | Daily closes | Yes, from 2016 | — |
| S&P 500 membership | Point-in-time member list | Yes | — |
| Liquidity (Amihud) and volatility | Daily returns and dollar volume | Yes | — |
| Quoted spreads, signed order flow | Quotes and trades (TAQ) | No (bars only) | Paid |
| Fund ownership (Etula Fig. 8) | 13F or N-PORT holdings | No | SEC Form 13F data sets: quarterly ZIPs from 2013 Q2, the latest 96 MB. SEC Form N-PORT data sets: quarterly ZIPs from October 2019 to September 2026, 229-441 MB each |
| Aggregate fund flows (Etula Table 8) | Weekly flows | No | ICI "Weekly Estimated Long-Term Mutual Fund Flows": an xls posted weekly. I saw the current year's file; whether the history back to 2007 is free is UNVERIFIED |
| Fund-level daily flows (NST) | Morningstar | No | Paid |
| Friday month-ends | Calendar | Yes | — |
| Intraday timing on the edge day (Etula's morning selling on T−3) | 15-minute bars | Yes | — |
| Funding stress | The TED spread or another stress series | No | FRED (free). The TED spread is LIBOR-based, so check that the series still updates |

## Events and power (my arithmetic, T0)

- **Windows.**
  - There are 12 windows a year.
  - With bars from January 2016, the 12-1 and 52-week-high sorts start in about January 2017. That gives about 119 windows to November 2026, or 118 without May 2024 (the paper's switch month).
  - Window-return sorts give about 131 windows.
- **Stock-events.** A tenth of 200 stocks is 20 per side per window, about 240 stock-events a year per side (as in the 11-29 note). The same again in ranks 201-400. But there are only 12 independent months a year.
- **Rough power.**
  - From Table 7 (−47.9 bp, t = −3.71 over 552 months), one window's loser-decile return has a standard deviation of about 300 bp. With 118 windows the standard error is about 28 bp.

  | Effect | Size per window | t the lab could expect |
  |---|---|---|
  | Full window loss (short side) | about −48 bp; −53 for S&P members | about 1.7-1.9 |
  | 12-1 losers' rebound | about 14 bp | about 0.5 |
  | Winners' extra inside the window | about +4 bp | about 0.1 |

  - A 20-stock decile inside the top 200 is a different portfolio from the paper's, so these are orders of magnitude only.
- **Cost.** The lab's cost of about 1 bp a side (11-29 note) is small against 14-50 bp per window, but large against the winners' +4 bp.

## Could not verify, or not chased

- **Blocked pages.** The SSRN pages of all three working papers (bot wall); Alpha Architect's summary of NST (403); the Institutional Money article (5 Oct 2026, German), not opened.
- **NST.**
  - Figures 1-6 were not visible.
  - Not seen: the rows of Table 4 for a three-month hold; any leg split of crash days; the S&P 500 split for winners; the values of Table IA.22.
  - The τ+4 rebound has no t-statistic of its own.
- **AoS.** The last quarter of the main text was not reached, and its appendix section IA.10 (exposure-weighted reversal) was not seen.
- **Etula et al.** Its internet appendix (Figures A6-A8, Table A7) was not read.
- **Records only, content UNVERIFIED:**
  - Suominen, M. and E. Tuovinen (2025), "Price Pressures from Daily Mutual Fund Flows: Does it pay to go with the flow?", SSRN 5378243 (OpenAlex record). It may be the closest daily-flow study.
  - Fan, J. (2026), "Calendar Effects of Asset Pricing Factors", SSRN (title and first author from OpenAlex's citing list).
  - Bongaerts, D., J.-P. van Brakel and M. A. van Dijk, "Imputing Daily Mutual Fund Trades", SSRN 4678139. It cites NST.
  - Kayaçetin (2026), *JIFMIM* 102309; its abstract is in the 11-21 note.
  - Han, Han and Tian (2025).
  - Hong et al. (2020), "Month-End Reporting, Cash-Flow News, and Asset Pricing".
  - Da et al., "Same-Weekday Momentum". NST's appendix says the window carries 33% of its return on 28.6% of days.
- **Off topic.** Wagner, Lee and Margaritis (2022), *JBF* 144:106623 (record and a search excerpt): it is about calendar-month seasonality (Sell in May), not days of the month.
- **Not chased, because they are about reversal (graveyard):**
  - Ignashkina, Rinne and Suominen (2022, *JBF*), on one-week price pressure and fund flows.
  - Vo (2025, *JAAF*), on institutions and short-term reversals.
  - Baldi-Lanfranchi, Collin-Dufresne and Daniel (2026, NBER w35840), "Asymmetric Reversals".
- **Cross-reference.** Medhat-Schmeling's 2018 draft finds that the last three trading days of the formation month carry reversal (`2026-12-04-short-term-momentum-large-stocks.md`). This is consistent with month-end buying that reverses, but it was not re-checked here.
