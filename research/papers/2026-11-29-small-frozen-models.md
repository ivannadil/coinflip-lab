# Literature map: small models fitted once to time an index or a few ETFs (honest out-of-sample results after costs, and how they fail)

_Compiled 2026-11-29 by the literature scout for slate 3, for the brief's "at most two model entrants" (a small model fitted on development data to 2015, then frozen). `2026-11-28-half-hour-horizons-and-conditions.md` already covers machine learning at 15 minutes to 2 hours (Ballarin et al.; Huddleston et al.; Mesfin 2026 on MNQ; Borovkova-Tsiamas) and `2026-11-28-intraday-rules-that-trade-often.md` covers order-book models. This file covers daily to monthly timing of an index or a few funds. Stock-selection models are mentioned only where they show a failure mode. I did not open `research/reports/` or `research/audits/` and looked at no backtest result._

**How to read this file.**
- "Opened" means I loaded a page that confirms authors, year and title. **No PDF rendered**, so peer-reviewed papers are **abstract only**, with one exception: Zhang, Zohren and Roberts (2020), read in full through arXiv's HTML mirror.
- "(search summary)" means content from a search-engine summary of a page I did not open: **UNVERIFIED**.
- Words used: a **frozen** model is fitted once on a fixed early window and never refitted. A **rolling** or **expanding** model is refitted as data arrive. **Look-ahead** means a feature or setting uses information not available on the trade date (for example revised data or a full-sample scaling constant). **Random Fourier features** turn a few predictors into thousands of random nonlinear transformations.

## What this means for testing (facts about the evidence and data, not recommendations)

1. **I found one study of a truly frozen index-timing model with costs, and it failed after costs.** Rules learned by a genetic algorithm on S&P 500 daily prices did not earn consistent excess returns over buy-and-hold out of sample after transaction costs (Allen and Karjalainen 1999).
2. **The positive index-timing results come from models that are refitted, and from monthly predictors.** Kelly-Malamud-Zhou (2024) refit on short rolling windows; Zhang-Zohren-Roberts (2020) refit every two years; Babiak-Baruník and Pinelis-Ruppert are preprints. None is frozen.
3. **The strongest published "complex model" timing result has a simple explanation.** With far more features than observations and a 12-month window, the forecast reduces to a **recency-weighted, volatility-timed momentum** rule; it built the same rule on artificial data with reversals and lost (Nagel 2025). The lab already tested and rejected slow trend rules, so a model of this kind may be a rejected card in another form (my reading of the brief's rule, not a finding).
4. **Costs decide the few-ETF results.** Zhang et al.'s LSTM allocator beat fixed mixes at 1 bp, but the gap nearly closed at 10 bp because it rebalanced daily. Chu (2023) reports gains over buy-and-hold mostly when costs are low (UNVERIFIED).
5. **Failure modes documented in the opened literature:** too little data (a few hundred monthly observations); overfitting and data snooping; look-ahead through revised data or full-sample constants; structural breaks (economic predictors stopped working after the 1970s; customer momentum faded after discovery); and a model's built-in bias mistaken for learned signal.
6. **Data the lab has for a frozen model:** daily OHLCV for 21 funds from 1993 (most sector funds from late 1998, HYG from 2007), daily VIX and T-bill rates. A fit to 2015 gives about 5,500 daily or 270 monthly observations for SPY, fewer for later funds. Macro predictors would be a download.

---

## Per-paper entries

### 1. Allen and Karjalainen (1999): rules found by a genetic algorithm, then tested out of sample

- **Allen, Karjalainen (1999), "Using genetic algorithms to find technical trading rules"**, *Journal of Financial Economics* 51(2):245-271. Peer-reviewed. Opened the [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v51y1999i2p245-271.html), which confirms authors, year and title but shows **no abstract**; the abstract text below is from a search summary (UNVERIFIED wording).
- **Design:** a genetic algorithm learns technical trading rules for the S&P 500 index from daily prices, 1928-1995; rules chosen on a training window are evaluated on later test periods (the frozen design).
- **Result:** "After transaction costs, the rules do not earn consistent excess returns over a simple buy-and-hold strategy in the out-of-sample test periods." A 1995 working-paper version trained on 1963-69 reported positive excess returns after costs in 1970-89, and in other periods "can identify high returns and low volatility but do not lead to excess returns after transaction costs" (search summary). One-way costs of 0.1% to 0.25% are cited by a secondary source (UNVERIFIED).
- **Verdict: DEAD** for a frozen rule search on the index after costs (one study, old).

### 2. Zhang, Zohren and Roberts (2020): an LSTM allocating among four ETFs

- **Zhang, Zohren, Roberts (2020), "Deep Learning for Portfolio Optimization"**, *Journal of Financial Data Science*, doi 10.3905/jfds.2020.1.042 (per arXiv). Peer-reviewed journal. Opened [arXiv 2005.13665 via ar5iv](https://ar5iv.labs.arxiv.org/html/2005.13665); **full text read.**
- **Assets and data:** VTI, AGG, DBC and the VIX index, daily, 2006-2020; out of sample 2011 to April 2020.
- **Model:** one 64-unit LSTM; inputs are the past 50 days of prices and returns; long-only softmax weights chosen to maximise the Sharpe ratio directly; **retrained every 2 years on all data to date** (not frozen); 10% of training data for validation.
- **Costs:** charged on daily turnover at 1 bp and at 10 bp.
- **Results (annualised Sharpe):** 1.858 against 1.228 for the best fixed mix at 1 bp; with a 10% volatility target, 1.962 against 1.579 at 1 bp and **1.403 against 1.299 at 10 bp**. Maximum drawdown with scaling 12.3% against 11.2%.
- **Limits stated:** daily rebalancing drives turnover, so the advantage narrows at higher costs; lagged volatility estimates; only four assets. **My observation:** the VIX index is not directly investable, so one of the four "assets" cannot be held; no equal-weight benchmark is reported.
- **Verdict: CONTESTED** (one study; edge shrinks to a small margin at 10 bp; not frozen).

### 3. Kelly, Malamud and Zhou (2024) and Nagel (2025): complexity in market timing

- **Kelly, Malamud, Zhou (2024), "The Virtue of Complexity in Return Prediction"**, *JF* 79(1):459-503, doi 10.1111/jofi.13298. Peer-reviewed. Opened the [NBER w30217 page](https://nber.org/papers/w30217) (abstract). Theory: models with more parameters than observations raise return-prediction R² and Sharpe ratios even with little regularisation. Empirically, high-complexity models give large out-of-sample gains in US market timing, "due in large part to their remarkable ability to predict recessions" (EconPapers abstract via search summary). Training-window length and predictors are not on the opened page.
- **Nagel (2025), "Seemingly Virtuous Complexity in Return Prediction"**, NBER w34104 (August 2025), working paper. Opened the [NBER page](https://www.nber.org/papers/w34104). Abstract only.
  - The method seemed to time the market out of sample with training windows **as short as 12 months**. When features far exceed observations, the forecast becomes a weighted average of past training returns, weighted by similarity of predictors; in short windows similarity mostly reflects recency, so the forecast is **recency-weighted momentum**, and because similarity falls when predictor volatility rises it is also **volatility-timed**. On artificial data with reversals, the method still builds the momentum rule and performs poorly.
- **Verdict: CONTESTED** (published claim against a working-paper critique with a clear mechanism).

### 4. Other index-timing studies with machine learning

- **Ciner (2019)**, *QREF* 72:152-158 (lead-lag note): a random forest on industry returns has significant out-of-sample power for the market. Abstract only; sample and costs not on the page.
- **Babiak, Baruník, "Deep Learning, Predictability, and Optimal Portfolio Returns"**, [arXiv 2009.03394](https://arxiv.org/abs/2009.03394) (v1 Sept 2020, v4 Feb 2026), preprint. Opened the abstract. Feedforward and LSTM networks on standard predictors give gains in certainty-equivalent return and Sharpe over linear regressions in a stock-cash allocation, robust to **transaction costs**, constraints, rebalancing horizons and subsamples; largest in NBER recessions. Index, frequency and sample not on the page.
- **Pinelis, Ruppert, "Machine Learning Portfolio Allocation"**, [arXiv 2003.00656](https://arxiv.org/abs/2003.00656) (v5 Nov 2021), preprint. Opened the abstract. Two random forests, one for the probability of a positive excess return from payout yields and one for volatility, time a market index against cash; better utility, risk-adjusted returns and drawdowns than buy-and-hold. Costs not on the page.
- **Chu (Dec 2023), "Technical analysis with machine learning classification algorithms: Can it still 'beat' the buy-and-hold strategy?"**, AEA 2024 programme paper (Carleton University). The PDF did not render; **search summary only (UNVERIFIED):** classifiers on an aggregate index earn positive excess returns over buy-and-hold mostly when transaction costs are low.
- **Lohrmann, Luukka (2019), "Classification of intraday S&P500 returns with a Random Forest"**, *International Journal of Forecasting* 35(1):390-407, doi 10.1016/j.ijforecast.2018.08.004. **Search summary of the abstract (UNVERIFIED; page not opened).** Four-class classification of S&P 500 open-to-close returns; four RF-based strategies compared with buy-and-hold; the "strong positive" and "strong negative" classes contribute most. Cost treatment not found.
- **Gu, Kelly, Xiu (2020), "Empirical Asset Pricing via Machine Learning"**, *RFS* 33(5):2223-2273. Opened the [NBER w25398 page](https://nber.org/papers/w25398). Stock-level; trees and neural networks give "large economic gains", sometimes double the leading regression strategies; dominant signals are momentum, liquidity and volatility. An S&P 500 timing Sharpe of **0.77 against 0.51** appears only in a search summary (**UNVERIFIED**; the benchmark is unclear).
- **Jiang, Kelly, Xiu (2023), "(Re-)Imag(in)ing Price Trends"**, *JF* 78(6):3193-3249, doi 10.1111/jofi.13268 (search summary). Stock-level CNN on price charts; patterns learned on US stocks work internationally and across time scales. Whether the model was frozen on an early window is **not confirmed** on any opened page. Included only as the best-known example of a model learned on one sample and applied unchanged to another.

### 5. Why small models are the default in this literature

- **Israel, Kelly, Moskowitz (2020), "Can Machines 'Learn' Finance?"**, *Journal of Investment Management* 18(2):23-36. **Search summary (UNVERIFIED; page not opened).** Return prediction is a **small-data problem**: at a monthly frequency, a few hundred to a few thousand observations per asset, with correlated returns. Small models are rigid but robust; large models risk poor out-of-sample performance; economic theory (limiting inputs to accepted premia) helps. Gains are expected to be "evolutionary rather than revolutionary" (CXO summary).

---

## Failure modes, with the opened evidence for each

| Failure mode | Evidence |
|---|---|
| Overfitting and data snooping | Allen-Karjalainen: frozen GA rules fail after costs. Dichtl et al. 2021 (combination note): almost all published market predictors fail after a snooping correction |
| Look-ahead in features | Tse 2015 (lead-lag note): the industry-leads-market result is less significant after data revisions, so revised data flattered it. Liu-Tang-Zhou 2019 (regime note): a full-sample scaling constant in volatility management |
| Regime change and instability | Baetje-Menkhoff 2016: economic predictors stopped working after the 1970s. Campbell-Thompson: a true predictor can underperform for long periods. Pinchuk 2023: customer momentum faded after discovery. Gains concentrated in recessions (Babiak-Baruník; Kelly et al.; Rapach et al.) mean few independent episodes |
| Built-in bias read as learned signal | Nagel 2025: random-feature models build volatility-timed momentum whatever the data |
| Costs and turnover | Zhang et al.: edge shrinks at 10 bp with daily rebalancing. Chu 2023 (unverified): gains mostly at low costs. Gruener-Finke 2018 (lead-lag note): lead-lag profits gone above 40 bp one-way |
| Too little data | Israel-Kelly-Moskowitz (unverified): a few hundred monthly observations |

## Own sample, after, after publication

- No opened study reports the results of an index-timing ML model **after its own publication date** (UNVERIFIED as a negative). The 2021-2025 MNQ test in the half-hour note found no edge at intraday horizons.
- **Fund launched:** not checked for ML index-timing products in this pass.

## Verdict

- **Machine-learning timing of an index or a few ETFs, honest out of sample after costs: CONTESTED.** Refitted models report gains (several with costs), but the leading published result is explained as volatility-timed momentum (Nagel), the few-ETF result nearly vanishes at 10 bp, and the one frozen design (Allen-Karjalainen) failed after costs.
- **State variables:** recessions and large return swings (where the gains concentrate); predictor volatility (Nagel's mechanism); rebalancing frequency and cost level.

## Data each design would need

- From the lab's data: daily features from prices, volume, VIX and the T-bill rate, fitted to 2015 and frozen (per the brief); minute bars only from 2016, so any intraday model would have no development period before 2016.
- Downloads: Welch-Goyal-type macro predictors (payout yields for Pinelis-Ruppert), industry portfolio returns (Ciner), VIX futures.

## Could not verify

- Allen-Karjalainen abstract wording and cost levels; Chu (2023); Lohrmann-Luukka cost treatment; Israel-Kelly-Moskowitz text.
- The GKX S&P 500 timing figures; whether Jiang-Kelly-Xiu froze their model.
- Kelly-Malamud-Zhou training window and predictors (Nagel's abstract says 12 months).
