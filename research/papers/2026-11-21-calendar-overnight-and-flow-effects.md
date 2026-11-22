# Literature map: calendar, overnight and flow effects testable with daily ETF bars

_Compiled 2026-11-21 by a research agent for the lab. Sources were opened by the agent unless an item is marked UNVERIFIED; several numbers come from abstracts or index pages rather than full texts. These are leads. Re-open a source before relying on it, and add newer evidence below the original notes with a date._

Literature map for daily-bar, long-only ETF anomalies, as of 2026-11-21. I opened a page for every paper cited below and confirmed its authors, year and title. Where a number came only from a search excerpt or a blog summary, the entry says so. Items I could not confirm are marked UNVERIFIED.

## Top 5 candidates (most likely still real and tradable long-only with auction orders)

1. **Month-end rebalancing signal (Harvey-Mazzoleni-Melone).** Hold SPY or IEF/TLT in the last week of the month, depending on which asset a 60/40 fund is underweight. The mechanism is documented in quantities, the sample runs to March 2023, and pension funds told the authors they know about the costs. Post-publication data has not been tested yet.
2. **Macro-announcement-day premium (FOMC, CPI, payrolls).** In Ai-Bansal-Guo it grew larger in 2020–23 instead of decaying. You buy at the previous close, which fits closing-auction orders.
3. **End-of-month Treasury richening (Hartley-Schwarz).** Buy IEF/TLT a few days before month-end and exit at the month-end close. New York Fed data shows month-end Treasury trading concentrating more and more at the 4 p.m. close through 2025. The ETF evidence is contested.
4. **Pre-FOMC drift, only when VIX is high.** The unconditional drift has faded. The literature says the conditional version (high VIX, flat curve) is stronger.
5. **Halloween / Sell in May.** It held out of sample to 2017, needs two trades a year, and costs almost nothing to run. Its weakness is that the newest out-of-sample test I found ends in 2017.

## Per-topic entries
Format: Canon / Mechanism / Original sample and size / Newest evidence / Verdict / State variables / Trading frictions

**1. Overnight vs intraday**
- **Canon:** Cliff-Cooper-Gulen (2008, SSRN working paper; I confirmed the title only through secondary citations). Kelly & Clark (2011), *Journal of Asset Management* 12(2) (not *Journal of Economics and Finance*), https://ideas.repec.org/a/pal/assmgt/v12y2011i2d10.1057_jam.2011.2.html. Lou-Polk-Skouras (2019), *JFE* 134(1), doi 10.1016/j.jfineco.2019.03.011. Hendershott-Livdan-Rösch (2020), *JFE* 138(3), doi 10.1016/j.jfineco.2020.06.006. Bondarenko-Muravyev (2023), *JFQA* 58(3):939–967. Boyarchenko-Larsen-Whelan (2023), *RFS* 36(9), doi 10.1093/rfs/hhad020. Knuteson (2020), arXiv 2010.01727, which argues manipulation; others dispute it.
- **Mechanism:** Dealers absorb end-of-day order imbalances at a discount and earn it back when European and overseas buyers arrive. The expected return equals the imbalance times the variance divided by dealers' risk-bearing capacity.
- **Original size:** 1998–2020 E-mini. The 2–3 a.m. ET window earned about 3.7% a year, more than 60% of the 5.9% close-to-close return. Bondarenko-Muravyev find a 4-hour window around the European open earns the whole premium, with a Sharpe ratio of about 1.6.
- **Newest evidence:**
  - Boyarchenko-Larsen-Whelan, "The Disappearing Overnight Drift," Liberty Street, July 2026, https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/. The window averaged about zero in 2021–2025 for ES, NQ and YM.
  - NightShares NSPY/NIWM launched June 2022 and were liquidated August 2023. NSPY was down 6.9% against the S&P 500's +22% (SEC 497, https://www.sec.gov/Archives/edgar/data/1199046/000158064223003676/nightshares497s.htm).
  - Glasserman et al. (2025), arXiv 2507.04481: the 30-year overnight-minus-intraday gap at the stock level is largely explained by news.
  - Lou-Polk-Skouras, "The Day Destroys the Night…" (FMG DP961, May/July 2026), https://www.fmg.ac.uk/sites/default/files/2026-07/DP961.pdf: smoothed past overnight market returns negatively forecast next-quarter market returns.
- **Verdict:** WEAKENED. The futures-window drift has been gone since 2021. I found no verified 2020–26 test of SPY close-to-open returns, so test it on your own bars.
- **State variables:** dispersion of closing order imbalances (rolling standard deviation fell from 6.5% to 2.9%), VIX, and household sentiment (Lou-Polk-Skouras).
- **Frictions:** You pay the auction spread twice a day, ETF overnight gaps include futures-hours moves you can't time, and the NightShares failure shows the costs.

**2. Turn of the month (TOM)**
- **Canon:** McConnell-Xu (2008), *FAJ* 64(2), doi 10.2469/faj.v64.n2.11. Etula-Rinne-Suominen-Vaittinen (2020), *RFS* 33(1):75–111, doi 10.1093/rfs/hhz054.
- **Mechanism:** Month-start payments (pensions, wages) need settled cash, so institutions sell before month-end and reinvest afterwards. Sell timing is set by the settlement lag.
- **Original size:** CRSP 1926–2005. The 4-day TOM window averaged 0.15% a day (value-weighted) against about 0 on the other days. Etula et al. find a reversal about 4 business days before month-end.
- **Newest evidence:**
  - Han-Han-Tian, "The disappearing turn-of-month effect," *FRL* 71 (2025), doi 10.1016/j.frl.2024.106461: the effect has vanished since 2001, which they tie to falling trading costs.
  - Kayaçetin (2026), *JIFMIM* 109, doi 10.1016/j.intfin.2026.102309: a risk-deferral explanation. I saw only the abstract.
  - **T+1:** Nathan-Suominen-Tasa, "The Intramonth Momentum Cycle" (2026, SSRN 6426026). Their internet appendix, https://danielrnathan.com/assets/pdf/The_Intramonth_Momentum_Cycle_Appendix.pdf, shows that after May 2024 the selling pressure on loser stocks moved one day later, from τ−4 to τ−3. The difference-in-differences estimate is +85.9 bp (t=2.55), and placebo days show nothing. This is stock-level work. I found no index-level T+1 test.
- **Verdict:** WEAKENED/DEAD at index level; the mechanism is still alive in the cross-section.
- **State variables:** settlement lag (the window now ends about 3 trading days before month-end), and the month-to-date losers.
- **Frictions:** The classic window is crowded and widely published.

**3. Month/quarter-end rebalancing**
- **Canon:** Harvey-Mazzoleni-Melone, "The Unintended Consequences of Rebalancing," NBER w33554 (2025), https://www.nber.org/papers/w33554. The version I read is dated January 14, 2026.
- **Mechanism:** 60/40 funds sell whichever asset has outperformed. They do it at fixed bands (threshold rebalancing) or in the last days of the month (calendar rebalancing).
- **Exact signals:**
  - Simulate a 60/40 portfolio of S&P 500 and 10-year note futures. The weight evolves as w(t+1) = w(t)(1+R_SP) / [w(t)(1+R_SP) + (1−w(t))(1+R_10Y)].
  - Signal = w − 60%, measured at the previous close.
  - **Threshold signal:** the weight resets to 60% when |w−60%| exceeds δ, with δ about 2 points as the best fit.
  - **Calendar signal:** the weight resets on the last business day of each month. Predictability shows up only in the last 5 days ("week4"), peaks in the last 4, and is weak on the very last day.
  - **Trading rule:** In week4, go long or short equities against Treasuries using sign(−Calendar signal). On the first business day of the new month, use sign(Calendar signal measured 4 days earlier) to capture the reversal.
- **Original size:** 1997-09 to 2023-03. When stocks are overweight, next-day equity returns are 17 bp lower. The pressure reverts within about two weeks. The managed long-short strategy has a Sharpe ratio above 1.
- **Newest evidence:** this paper is itself the newest.
- **Verdict:** ALIVE in sample; untested after publication.
- **State variables:** predictability rises toward quarter-end, and big month-to-date moves of stocks against bonds make it stronger.
- **Frictions:** The published strategy is long-short in futures. Long-only means switching between SPY and IEF/TLT, which captures roughly half the spread.

**4. Pre-FOMC drift and the FOMC cycle**
- **Canon:** Lucca-Moench (2015), *JF* 70(1):329–371, doi 10.1111/jofi.12196. Cieslak-Morse-Vissing-Jorgensen (2019), *JF* 74(5), doi 10.1111/jofi.12818.
- **Mechanism:** Unresolved. Candidates are risk resolved ahead of the decision and informal Fed communication in "even" weeks.
- **Original size:** 1994–2011, the S&P 500 rose 49 bp in the 24 hours before scheduled announcements, with a Sharpe ratio above 1.1. Cieslak et al. find the whole 1994–2016 premium was earned in even weeks of the FOMC cycle.
- **Newest evidence:**
  - Kurov-Wolfe-Gilbert (2021), *FRL* 40: the drift has been gone since 2016 for meetings without a press conference, weaker for the rest, explained by lower uncertainty.
  - Cieslak et al. themselves report the Lucca-Moench result is not significant in post-publication data.
  - Pan-Peng (working paper, sample to December 2025), https://en.saif.sjtu.edu.cn/junpan/FOMC_new.pdf: the drift moved into long Treasuries and links to equities. I read only a search excerpt.
- **Verdict:** WEAKENED.
- **State variables:** high VIX, a low yield-curve slope, and high past pre-FOMC returns.
- **Frictions:** Only 8 events a year. The window runs from 2 p.m. the day before to 2 p.m. on announcement day, so daily bars only approximate it (close to close on the day before).

**5. Macro-announcement premium**
- **Canon:** Savor-Wilson (2013), *JFQA* 48(2):343–375. The same authors' "Asset Pricing: A Tale of Two Days" (JFE 2014) finds 11.4 bp on announcement days against 1.1 bp on other days.
- **Mechanism:** Investors are paid for bearing macro risk that gets resolved on the day.
- **Original sample:** 1958–2009.
- **Newest evidence:** Ai-Bansal-Guo, "Macroeconomic Announcement Premium," NBER w31923 (November 2023), https://www.nber.org/papers/w31923. The FOMC, CPI and payrolls premia rose sharply from June 2022 to June 2023. The FOMC average was 16.3 bp per announcement in 2020-01 to 2023-08 after a low 2016–19. These figures come from a search excerpt of the PDF; I opened only the abstract page.
- **Verdict:** ALIVE.
- **State variables:** the inflation regime and how uncertain the market is going into the release.
- **Frictions:** CPI and payrolls come out at 8:30 a.m., so you must hold from the previous close. The best estimate's sample ends in 2023.

**6. Option-expiration (OPEX) week**
- **Canon:** Stivers-Sun (2013), *JBF* 37(11), doi 10.1016/j.jbankfin.2013.07.030.
- **Mechanism:** Option dealers unwind delta hedges and implied volatility falls during the third-Friday week.
- **Original size:** S&P 100 stocks earn high returns in OPEX week and slightly weak ones the following week. The abstract gives no magnitude.
- **Newest evidence:** No peer-reviewed index-level update; I found only practitioner backtests.
- **Verdict:** CONTESTED and UNVERIFIED at index level.
- **Frictions:** 0DTE options have changed how dealer gamma behaves.

**7. Pre-holiday, weekend and Halloween**
- **Pre-holiday:** Ariel (1990), *JF* 45(5), doi 10.2307/2328753. In 1963–82, more than a third of the annual return came on the 8 pre-holiday days. I found no rigorous out-of-sample test after 2020, only conference papers. Verdict: CONTESTED.
- **Weekend:** Smith-Robins, "No More Weekend Effect" (*Critical Finance Review*): not significant from 1975 to 2014. Verdict: DEAD.
- **Halloween:** Zhang-Jacobsen (2021), *JIMF* 110:102268, https://ideas.repec.org/a/eee/jimfin/v110y2021ics0261560620302242.html. In the original 37 countries from 1998-09 to 2017-04, the strategy beat buy-and-hold out of sample in 30. Verdict: ALIVE but weak. I found no out-of-sample test after 2017.

**8. End-of-month Treasuries**
- **Canon:** Hartley-Schwarz, "Predictable End-of-Month Treasury Returns" (working paper, November 2019), https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf. I found no journal version.
- **Mechanism:** Bond indexes extend duration at month-end. Life insurers and window-dressers buy the specific securities being added.
- **Original size:** 1990–2018. Excess returns are significant only in the last few days of the month, rise with maturity, and give a Sharpe ratio of about 1 after costs.
- **Newest evidence:** Dyer-Fleming-Shachar, Liberty Street, September 2026, https://libertystreeteconomics.newyorkfed.org/2026/09/treasury-trading-at-the-close/. On month-end days, the share of Treasury volume around 4 p.m. rose from 11.6% in 2021 to 20.4% in 2025. That is volume, not returns. A CXO Advisory blog reports that TLT data since 2002 does not confirm the effect.
- **Verdict:** CONTESTED. The mechanism is strengthening but the ETF evidence is mixed.
- **Frictions:** Exit at the month-end close, because pricing is set at the 4 p.m. strike.

**9. Gold overnight vs intraday**
- **Canon:** Blose-Gondhalekar-Kort (2018), *Journal of Economics and Finance* 42(3):526–549, doi 10.1007/s12197-017-9403-0.
- **Mechanism:** Gold seems overpriced at each market's open. Asian physical demand lifts the price in eastern hours; the London fix is a contested factor.
- **Original finding:** Overnight returns are positive and day returns negative across COMEX futures, the London fix and gold ETFs, and the authors say it survives costs.
- **Newest evidence:** Only a 2019 CBS master's thesis (hat-shaped pattern by session). No peer-reviewed paper after 2020.
- **Verdict:** CONTESTED; no post-publication evidence.

**10. Other mechanism-backed or conditional effects**
1. **Intramonth momentum cycle in sector ETFs.** Nathan-Suominen-Tasa (2026), applied to the nine Select Sector SPDRs by Quantpedia (August 2026), https://quantpedia.com/sectoral-intramonth-momentum-cycle/. Hold the top-3 sectors by 252-day return on days D−10 to D−5 before month-end. Composite Sharpe about 0.55, in sample, costs not modeled. A long-only variant has not been tested.
2. **Smoothed overnight returns as a market-timing signal.** Lou-Polk-Skouras (2026): high smoothed overnight returns signal low returns next quarter. It can be computed from daily open and close prices.
3. **Overnight drift conditional on closing-imbalance dispersion.** Boyarchenko et al. (2026) predict the drift returns if imbalances widen. You would need auction-imbalance data as a proxy.
4. **Rebalancing signal × quarter-end.** In Harvey et al., predictability is strongest in week4 of quarter-end months.
5. **Leveraged-ETF rebalancing at the close.** Barbon-Beckmeyer-Buraschi-Moerke (2021, SSRN 3925725) find closing price pressure in the direction of the day's move that reverts quickly. The paper predates 2022.

Gaps:
- None of the newest effects (1, 2, 3, 5, 8, 10.1) has data after publication yet, so in each case your backtest would be the first out-of-sample test.
- Tested at index or ETF level:
  - Turn of the month after T+1 (only the stock-level test exists).
  - OPEX week at index level.
  - TLT month-end returns after 2018.
