# Rebalancing the lab's own prices can predict: volatility-target and risk-control funds, risk parity, trend-following (CTA) rules, and leveraged-ETF rebalancing beyond the late-day story

_Compiled 2026-11-29 by the literature scout for slate 3 of the lab. Sources were opened by the agent unless an item is marked UNVERIFIED or (excerpt). These are leads, not recommendations. Re-open a source before relying on it, and add newer evidence below with a date. I did not open `research/reports/`, `research/audits/` or any backtest or price file._

**What I could read.** No PDF rendered in this session, so **no full texts**. "Opened" means an HTML abstract or landing page loaded. **(excerpt)** means a search-engine excerpt only, UNVERIFIED. **PRACTITIONER** marks bank, vendor or blog material.

**Already covered and not repeated:** volatility-managed portfolios as a *timing rule* (Moreira-Muir, Cederburg et al., Liu-Tang-Zhou, Barroso-Detzel, Harvey et al. 2018) in 2026-11-29-regime-variables-volatility-credit-dispersion.md; time-series momentum and its post-2009 decline at fast speeds (Moskowitz-Ooi-Pedersen, Hurst-Ooi-Pedersen, Kurth et al.) and leveraged-ETF closing pressure (Barbon et al., Lenkey survey) in 2026-11-21-intraday-liquidity-trend-and-niches.md; the February 2018 VIX-ETP episode in 2026-11-28-index-reversal-and-price-bands.md. The late-day leveraged-fund story is already tested and rejected by the lab. This note asks a different question: **what is documented about the timing, size and price effect of other investors' rule-based rebalancing**, which the lab could reconstruct from its own prices.

---

## 1. Rules and sizes found (the inputs a reconstruction would need)

| Strategy family | Rule found | Rebalance timing | Size found | Source status |
|---|---|---|---|---|
| S&P 500 Daily Risk Control 10% (index used in insurance products) | Weight on the S&P 500 = 10% ÷ realized volatility; the rest in cash; up to **125%** in the S&P 500 | **Daily** | — | S&P DJI research paper (2023), excerpt. Methodology PDF not found or opened; the EWMA decay and any lag are **UNVERIFIED** |
| S&P 500 Average Daily Risk Control 10% | Volatility = the **higher** of the 20-day and 40-day simple-average realized volatilities | Daily | — | S&P DJI index page, excerpt |
| S&P 500 Volatility Stabilizer family | Up to 120% exposure; end-of-day rebalancing plus up to seven intraday rebalances | Daily and intraday | — | S&P DJI brochure, excerpt |
| Volatility-control ("VC") mutual funds | Target a fixed volatility, sell equities and buy bonds or cash when volatility rises; Milliman's own strategy trades futures inside a band | Daily, with bands | **~$342bn at end-2018** (Morningstar data), most in variable-annuity and insurance funds; ~$156bn (46%) in US equities; a second figure of **$360bn** (2.1% of mutual fund and ETF assets) includes risk parity | Milliman fact sheet, PRACTITIONER, excerpt |
| Risk parity (ECB stylised model) | Equal risk contribution across assets; **8%** volatility target; one-month rolling volatility of ETF returns; leverage up to **2×** before March 2020 | Daily | Up to **$2tn** globally in some form of volatility strategy; **~$300bn** in about 100 risk-parity funds | ECB FSR box, opened |
| Short-volatility-like strategies, broadly | Volatility targeting, risk parity and other volatility sellers grouped together | — | About **$1.5tn**, "could be off by a factor of 2" | Bhansali-Harris (2018), excerpt |
| Trend followers (CTAs) | Signals on many horizons; one replication uses **20, 60, 125, 250 and 500 trading days** | Daily | Not found | CFA Institute blog (2026), excerpt; the page redirected and was not read |
| Leveraged and inverse ETFs | Rebalance to keep daily leverage constant | At the close (already tested) | **$1.04bn** of stock per 1% index move (2011) | Tuzun (2013), opened |

---

## 2. Paper records

### A. Volatility-target and risk-control funds

**A1. Vassallo, D., L. Hermans and T. Kostka (May 2020), "Volatility-targeting strategies and the market sell-off."** ECB *Financial Stability Review* box, not peer-reviewed. [Page](https://www.ecb.europa.eu/pub/financial-stability/fsr/focus/2020/html/ecb.fsrbox202005_02~f6616db9be.en.html) (opened, full HTML).
- **Question:** did volatility-targeting strategies amplify the March 2020 sell-off?
- **Method:** a stylised daily risk-parity portfolio of euro-area equities, sovereign bonds, investment-grade and high-yield corporates; 8% annual volatility target; one-month rolling volatilities from ETF returns.
- **Timing:** until mid-March backward-looking volatility was below target in every asset except equities, and correlations were low. In March volatility rose across all assets and correlations hit historic highs.
- **Size:** the model implies selling assets worth nearly **225% of capital**, ending with nearly **25% cash**. Sales reach the safe assets too; the relative pressure is smaller on sovereign and highly rated bonds than on high-yield.
- **Price effect:** the strategies "may have reinforced the downturn, but their contribution remains hard to quantify". Fund sizes, leverage and calibration are not observed.
- **Limits:** a model, not observed trades; euro assets.

**A2. Milliman (PRACTITIONER; it runs its own volatility-management strategy, per its methodology document): VC fund fact sheet (December 2018) and commentary.** Excerpt only.
- Size as in the table. Milliman's view is that the funds create a feedback loop but are "not necessarily forced sellers". It also says that in December 2018, when realized volatility spiked, most VC strategies cut exposure and accelerated the equity sell-off (GARP article quoting Milliman, excerpt).
- An Insurance Journal piece puts the target-volatility market at about $350bn against a US stock market of nearly $30tn (excerpt).

**A3. IMF, "Volatility Strikes Back" (blog, 3 May 2018), drawing on the April 2018 GFSR.** Search excerpt; page not opened, so **UNVERIFIED**.
- Variable annuities and algorithmic funds are apparently more likely to sell when volatility spikes, which may worsen turbulence; "the exact extent and speed of such rebalancing are unclear".

**A4. Bongaerts, D., X. Kang and M. van Dijk (2020), "Conditional Volatility Targeting."** *Financial Analysts Journal* 76(4), peer-reviewed. Excerpt only (CFA Institute page not opened), **UNVERIFIED**.
- Conventional volatility targeting has high turnover and has not consistently improved risk-adjusted equity returns. A conditional version that scales only in extreme volatility states has lower turnover and leverage.

**A5. Koijen, R. S. J. and M. Yogo (2022), "The Fragility of Market Risk Insurance."** *Journal of Finance* 77(2):815–862, peer-reviewed, doi 10.1111/jofi.13118. Search listings only, **UNVERIFIED** for anything about volatility-controlled funds.
- (excerpt) Variable annuities were **$1.5tn, about 35% of US life-insurer liabilities**, in 2015. A value-weighted portfolio of variable-annuity insurers fell **51%** from January to April 2020. This is the economic reason insurers moved policyholders into volatility-controlled funds; that link is my inference from the ESRB excerpt below.
- An ESRB working paper (no. 75, excerpt) says insurers have turned to target-volatility funds to manage variable-annuity guarantee risk, and models how hedging those guarantees can create collective selling that feeds realized volatility. **UNVERIFIED.**

**A6. Bhansali, V. and L. Harris (2018), "Everybody's Doing It: Short Volatility Strategies and Shadow Financial Insurers."** *Financial Analysts Journal* 74(2):12–23, peer-reviewed. Search listings and a secondary summary only, **UNVERIFIED**.
- (excerpt) Volatility targeting, risk parity, risk-premium collectors and other strategies are implicitly short volatility with a common nonlinear risk factor. Size about **$1.5tn**, possibly "off by a factor of 2". The authors argue this raises crash risk.

**A7. No peer-reviewed estimate of the price impact of volatility-target rebalancing on US index returns was found.** The quantities exist (A1, A2). The price effect is described as plausible but unmeasured by the ECB, the IMF and Milliman.

### B. Risk parity

**B1. Practitioner debate on risk-parity deleveraging (PRACTITIONER, excerpts; UNVERIFIED).**
- The mechanism (AllianceBernstein, Neuberger Berman, MSCI pages via search): forced selling comes when volatility and the stock-bond correlation rise together. With positive correlation, managers must sell stocks and bonds at once. The 2013 taper tantrum is the usual example.
- Nomura: even a full one-day deleveraging would be "a drop in the bucket" of total volume. Bank of America: the danger assumes mechanical, rapid deleveraging; funds with quick triggers have probably already delevered.
- MSCI: risk parity lost about half what a 60/40 portfolio lost in 2008.
- Risk.net headline: "The risk-parity fire sale that didn't happen" (title only).
- I found **no** peer-reviewed or central-bank measurement of risk-parity flows moving US Treasury or equity prices, and nothing on 2022.

### C. Trend followers (CTAs)

**C1. Kurth, J. G., Z. Eisler, A. Rej and J.-P. Bouchaud (2 Jul 2026), "Is Trend Still Your Friend?: A Microstructural Account of the Demise of Short-Term Trend-Following."** arXiv 2607.01550 (q-fin.TR), preprint, not peer-reviewed. [arXiv](https://arxiv.org/abs/2607.01550) (opened; already in the 2026-11-21 note, reread here for the flow question).
- **Data:** about 100 liquid futures, 1995–2025, plus an industry CTA proxy.
- **Flow mechanism stated:** trend signals trigger directional trades whose impact reinforces the moves that produced the signals. That self-fulfilling loop needs trend followers to trade aggressively at reasonable cost.
- **What broke it:** after the crisis, HFT market makers **withdraw liquidity in front of predictable directional flow**. On thin small-tick books this broke the loop; post-2008 trend profits collapsed there at all signal speeds. On large-tick books enough depth remains and trends survived. Capacity limits, electronification and changes in how CTAs interact with order flow do not fit the timing or the cross-section.
- **Which contracts:** the split is by volatility-normalised tick size, not by asset class. The abstract does not classify equity-index, Treasury or gold futures, so whether the futures behind the lab's funds fall on the degraded side is **not known from what I read**.
- **Relevance:** the clearest statement found that **predictable rule-based flow gets front-run**, and that this changed after 2009.

**C2. Kang, W., K. G. Rouwenhorst and K. Tang (2020), "A Tale of Two Premiums: The Role of Hedgers and Speculators in Commodity Futures Markets."** *Journal of Finance* 75(1):377–417, peer-reviewed, doi 10.1111/jofi.12845. IDEAS listing via search; not opened, so **UNVERIFIED** in detail.
- (excerpt) Short-term position changes are driven by **noncommercial (speculator) liquidity demand**, long-term changes by hedgers. Speculators pay for short-term liquidity: futures they buy short-term underperform, against Keynes' normal backwardation. Commodity futures only; relevant to GLD through gold futures (my inference).

**C3. Bank positioning models (PRACTITIONER, UNVERIFIED).** BofA's Systematic Flows Monitor (via a broker blog, excerpt, November 2026) estimates CTA index-futures positions and flags "meaningful CTA selling risk" after declines of more than about 4%. LPL Research (excerpt) says trend funds are net long equities and a decline could amplify selling. These are model estimates, published to clients in advance, with no tested return predictions.

**C4. BIS Quarterly Review, March 2018** (overview and media briefing; search excerpts, pages not opened, **UNVERIFIED**): on 5 February 2018, leveraged and inverse VIX ETPs were key; CTAs were "wrong-footed and forced to sell", and risk parity seemingly played a smaller part. Sushko-Turner special feature: XIV fell 84% and was terminated.

### D. Leveraged-ETF rebalancing (only what is not the tested late-day story)

**D1. Tuzun, T. (2013), "Are Leveraged and Inverse ETFs the New Portfolio Insurers?"** FEDS 2013-48, Federal Reserve Board, not peer-reviewed. [Page](https://federalreserve.gov/econres/feds/are-leveraged-and-inverse-etfs-the-new-portfolio-insurers.htm) (opened).
- Rebalancing is positive-feedback, like 1987 portfolio insurance. A **1%** rise in broad indexes generates rebalancing worth **$1.04bn** of stock. It may have added to price impact and volatility in 2008–09 and late 2011. No disruption is proven.

**D2. Nothing new beyond the tested story.** Barbon et al. (working paper, excerpt in this run) find the leveraged-ETF price pressure **reverts at the next day's open**, which is the reversal half of the tested late-day story. I found **no study of leveraged Treasury ETFs** (for example on TLT) or leveraged gold ETFs. A 2025-era paper (excerpt) finds anticipated leveraged-ETF rebalancing predictably moves **SPX option** prices (January 2017–March 2025), not the index. **UNVERIFIED.**

---

## 3. Own sample, after the sample, after publication

| Effect | Evidence window | After | Fund launched to capture it |
|---|---|---|---|
| Volatility-target selling after volatility rises | Modelled March 2020 (A1); December 2018 per Milliman (A2) | No systematic study of later episodes found | The funds *are* the flow (VC funds in insurance products); no fund found that trades against them |
| Risk-parity deleveraging | 2013, 2020 anecdotes | Nothing on 2022 found | None found |
| Trend-flow feedback | 1995–2025 (C1) | Short-term trend broken since about 2009 in small-tick contracts | Managed-futures funds exist; not checked in this run |
| Leveraged-ETF rebalancing | To 2011 (D1); later in the earlier note | Declining over time (earlier note) | — |

## 4. Conflicting findings

- **Do volatility-target funds move prices?** Milliman says they accelerated the December 2018 sell-off but are "not necessarily forced sellers". The ECB says they may have reinforced March 2020 but cannot quantify it. Nomura says risk-parity deleveraging is small relative to volume.
- **Size:** $342bn to $360bn (Milliman, VC funds), $300bn (ECB, risk parity only), $1.5tn possibly off by 2× (Bhansali-Harris, all short-volatility-like strategies), up to $2tn (ECB, all volatility strategies).
- **Trend feedback:** a self-reinforcing loop that still works on large-tick contracts, against front-running that broke it on small-tick ones (both in C1). Which applies to the S&P 500, Treasury and gold futures is not stated in what I read.

## 5. Verdicts (one line each)

- **Volatility-target and risk-control deleveraging moving index prices after volatility rises: CONTESTED.** The mechanism and fund sizes are documented, but no peer-reviewed price-impact estimate exists, and the institutions that looked say it is "hard to quantify".
- **Risk-parity deleveraging (stocks and bonds together when correlation turns positive): CONTESTED.** Practitioners disagree on size, and I found no study.
- **Trend-follower flows as a predictable price push: WEAKENED.** HFT front-running of predictable directional flow broke the loop in small-tick futures after about 2009 (preprint), and banks publish CTA flow estimates in advance.
- **Leveraged-ETF rebalancing beyond the late-day window: WEAKENED.** Nothing found beyond the next-morning reversal, which is part of the tested story.

## 6. State variables named by the literature

- **Realized-volatility windows:** 20-day and 40-day simple averages (S&P Average Daily Risk Control), one-month rolling (ECB), possibly EWMA (unverified).
- **Volatility targets** (8% ECB model, 10% S&P indexes) and **leverage caps** (120%, 125%, 150% by index family; 2× in the ECB model).
- **Starting leverage:** low-volatility periods leave more to sell (ECB).
- **Stock-bond correlation:** a rise forces risk parity to sell both (ECB; practitioners).
- **Speed:** daily rules against bands (Milliman), and whether quick-trigger funds have already sold (BofA).
- **Tick size and market-maker behaviour:** whether predictable flow is front-run (C1).
- **Drawdown size:** CTA selling risk after declines beyond about 4% (BofA, practitioner).
- **Leveraged-ETF assets × the day's return** (D1; earlier note).

## 7. Data each idea would need

- **The lab can compute from its own prices:**
  - Realized volatility of SPY, QQQ, IWM, TLT, IEF, LQD, HYG and GLD on 20-, 40- and one-month windows.
  - The implied daily exposure of a 10% risk-control index on SPY, min(125%, 10%/σ), and its day-to-day change: the **direction and relative size** of the rebalancing flow.
  - A stylised risk-parity allocation across the lab's stock, bond, credit and gold funds, and its required trades when volatility or the stock-bond correlation jumps.
  - Trend signals at 20, 60, 125, 250 and 500 days for SPY, EFA, EEM, IEF, TLT and GLD.
- **Downloads needed:**
  - Assets in volatility-control funds over time (Morningstar or Milliman; no free series found).
  - Exact S&P risk-control methodology parameters (S&P DJI methodology PDF).
  - CFTC Commitments of Traders positions for equity-index, Treasury and gold futures (free).
  - Leveraged-ETF assets by fund (issuer pages or a vendor).
  - Bank CTA flow estimates are proprietary.
