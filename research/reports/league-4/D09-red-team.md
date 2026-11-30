# D09 red-team memo (league 4): the last check before the shadow bot

PAPER ONLY. Written 2026-11-29, about 23:45 Pacific, by the red team, the night before D09 starts as the daily shadow
bot (Monday 2026-11-30). My job was to show the result is an illusion. I give each attack a number and a verdict:
SURVIVES, WEAKENED or BROKEN.

**The rule.** D09 (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`, D05's rule with a ten-session
hold). At 15:45 each session it buys the two top-200 stocks with the lowest five-session trading-hours residual against
their sector fund (the nights left out). It holds each for ten sessions. It holds at most 20 positions of 5%.

**Where it stands.** It failed league 4's held-back final (2022-01-03 to 2026-11-27): twin p 0.078 against a 0.05 bar,
and net t 1.44 against its own hurdle of 3.0. It runs only because of the owner's pre-registered fallback
(`APPROVED.md`, last section). It is labelled UNPROVEN.

**How I tested it.**
- **New runs used dates up to 2021-12-31 only.** I ran D09's own class on the lab's own panel for 2016 to 2021. Round 2
  came out exactly as published (33.888% a year, daily correlation 1.000000). Round 1 (D05.n3, the same settings) came
  out within 0.01 points (19.13% against 19.12%; conventions 1.5 and 1.6 moved a few 2019 days). Then I kept what the
  reports do not show: each coin-flip twin's daily series and the rule's positions.
- **For 2022 to 2026 I used only published numbers and market prices.** That is `final_daily.csv` plus the series the
  live bots already read (SPY, T-bills, VIX, QQQ, IWM, TLT and the sector funds). No rule was run on held-back data. My
  SPY beta and alpha for the final match the lab's (1.316 and +6.07% a year).
- **Labels.** Every figure is a **backtest** figure, **net** of costs and in excess of cash, unless it says otherwise.

**Terms.**
- **Beta:** how far the book moves when SPY moves 1%.
- **Alpha:** what is left after paying for that beta.
- **Twin:** the rule's own trades, each moved to a random stock in the same volatility fifth (quintile) of the top 200.
- **Drawdown:** the fall from the book's previous high.

## The answer in short

- **Most of the +16% a year is market exposure.**
  - D09 is a stock book about 1.3 times as sensitive as SPY.
  - In the final, 1.32 × SPY alone earned +9.95% a year, about 62% of D09's +16.0%. A book of random stocks with the
    same volatility (the twins) earned +11.25%.
  - Over 2016 to 2026, beta explains 79% of the mean.
- **What is left is small and comes in bursts.**
  - Alpha against SPY never reached t = 1.1 in any stretch.
  - In 2022 to 2025 it was +0.8% a year (t 0.15). The final's alpha came from 2026, mostly the 105 sessions after the
    model's knowledge cutoff.
  - Take out 158 of 1,736 out-of-sample sessions (the 2020 rebound and the second half of 2026) and the 2020-2026 alpha
    falls from +5.1% to +0.4% a year (t 0.07).
- **The twin wins are real at face value, but thinner than they look.**
  - Luck alone would give D09's round-2 and final record about 1% of the time.
  - In 2020-21, though, the rule took more market risk than all 500 of its twins. Judged on alpha, round 2's twin p
    becomes 0.060, not 0.034.
  - Before 2022, five stocks gave 76% (2016-19) and 49% (2020-21) of its edge over same-risk stocks. One sector gave
    about 61% and 51%.
- **The stated mechanism does not show in the data.**
  - The card's reason is selling pressure that unwinds within a day or two.
  - But the edge is not front-loaded: entering every trade a session late changed nothing that matters (2016-21).
- **Costs and look-ahead are not the problem.** It survives three times the costs and a one-session delay.
- **Live, the bot will not trade exactly like the backtest.**
  - It chases missed entries the next day, and on its first day it buys the rule's whole book.
  - It does not notice stale sector-fund data.
  - Its member list stops at 2026-08-18.
  - Small data differences change the day's picks on 2.5% to 11% of days.
- **Overall: WEAKENED, close to BROKEN.**
  - As a profit claim, BROKEN: the headline is mostly beta.
  - As a stock-picking claim, WEAKENED: not shown to be luck, not shown to be skill.
  - It is reasonable as an UNPROVEN shadow bot that tests the plumbing. Ten sessions, or even a year, of shadow results
    cannot tell its edge from a coin flip (section 13).

## Verdicts

| # | Attack | The number that decides it (backtest, net) | Verdict |
|---|---|---|---|
| 1 | Market exposure | Final: beta 1.32; 1.32 × SPY made +9.95% a year of D09's +16.0%; alpha +6.1% (t 1.03); alpha 2022-25 +0.8% (t 0.15) | **BROKEN** as a profit claim |
| 2 | Selection and luck | Pure luck about 1% (best of four second tries); 1.9% with round 2 judged on alpha; in 2020-21 0 of 500 twins took as much market risk | **WEAKENED** |
| 3 | Concentration | 2020-26 alpha +5.1% → +0.4% (t 0.07) without 9% of sessions; pre-2022 edge: 76% and 49% from five stocks | **BROKEN** (no steady edge) |
| 4 | Drawdowns | Worst 44.9% (2020); final 27.6%; about what 1.3 × SPY did | **SURVIVES** (no worse than its beta), but deep |
| 5 | Costs and fills | Final at 3× costs about +12.2% a year; break-even near 9× costs; one cent worse costs 0.5-1 point a year | **SURVIVES** |
| 6 | Leakage and timing | Look-ahead test passed; every input known by 15:45; one session late: 20.9% vs 18.5% (2016-19), 30.7% vs 32.7% (2020-21) | **SURVIVES** |
| 7 | Regimes | High-VIX days +30.9% a year against 18.4% for its beta; calm days 11.8% against 14.3%; behind its beta by 15-19 points in 2017, 2021 and 2024 | **WEAKENED** |
| 8 | Mechanism | Edge per day of the hold: day 1 -1.5 and +7.9 bp, days 2-10 about +2.8 and +4.0 bp (2016-19, 2020-21) | **WEAKENED** |
| 9 | Crowding | The one large-cap weekly-reversal ETF (UTRN) closed in March 2025; residual stat-arb decayed after 2002 (lab notes) | **WEAKENED** |
| 10 | Code and data | Engine against a book that holds its shares: ±0.2 point a year; the twin's risk match leaks beta in rising markets | Engine **SURVIVES**; twin test **WEAKENED** |

## 1. Market exposure: how much of it is beta?

**By stretch** (backtest, net, mean a year):

| Stretch | D09 | Beta to SPY | Beta × SPY | Share from beta | Alpha (t) | Random same-volatility stocks (twins) |
|---|---|---|---|---|---|---|
| Round 1, 2016-04 to 2019 (D05.n3; D09 was chosen from it) | +19.1% | 1.12 | +14.9% | 78% | +4.2% (0.92) | +12.8% |
| Round 2, 2020-2021 | +33.9% | 1.29 | +31.0% | 92% | +2.9% (0.19) | +24.5% |
| Final, 2022-01-03 to 2026-11-27 | +16.0% | 1.32 | +9.95% | 62% | +6.1% (1.03) | +11.25% |
| All three, 2016-04 to 2026-11 | +20.5% | 1.27 | +16.1% | 79% | +4.3% (1.09) | — |

**What a beta-matched benchmark made in the final.** 1.32 × SPY's daily excess return earned +9.95% a year, or +42.8%
compounded over the final. D09 made +82.2% and SPY alone +34.2% (both in excess of cash).

**Calendar years** against the beta-matched benchmark (compounded, each stretch's own beta):

| Year | D09 | Beta × SPY | SPY | | Year | D09 | Beta × SPY | SPY |
|---|---|---|---|---|---|---|---|---|
| 2016 (Apr-Dec) | +20.6% | +11.5% | +10.3% | | 2022 | -14.4% | -26.1% | -19.8% |
| 2017 | +11.8% | +23.2% | +20.6% | | 2023 | +25.2% | +26.6% | +19.9% |
| 2018 | -6.3% | -7.3% | -6.4% | | 2024 | +4.7% | +24.9% | +18.7% |
| 2019 | +54.1% | +32.3% | +28.5% | | 2025 | +20.7% | +16.5% | +13.0% |
| 2020 | +38.6% | +21.1% | +17.9% | | 2026 (to 11-27) | +34.6% | +4.8% | +4.0% |
| 2021 | +21.6% | +38.0% | +28.7% | | | | | |

**2022's fall.**
- D09 lost 14.4% while its beta benchmark lost 26.1%.
- From 2022-01-03 to the 2022-10-12 low: D09 -22.2%, 1.27 × SPY -31.1%, SPY -24.9%.
- 2022 is one of D09's good years *relative to its beta*. The loss itself is the beta.

**Other checks.**
- **Other benchmarks barely change the picture.**
  - Adding QQQ-SPY and IWM-SPY spreads raises the final's alpha to +8.2% (t 1.46).
  - The nine sector funds give +5.7% (t 1.03). TLT's beta is 0.02, so there is no bond exposure.
- **Up and down days.** Beta is the same on up and down days (1.28 and 1.28 in the final), so there is no hidden crash
  loading beyond the 1.3.
- **The rule against a 1.27 × SPY book, 2016 to 2026:** D09 was behind that book on a wealth basis from 2021-03-15
  until 2026-11-03. The gap was 27% at its worst (2025-06-05).

**Verdict: BROKEN as a profit claim.** About two-thirds of the final's return (and four-fifths over ten years) is what a
1.3 × S&P 500 position earns for nothing. The rest is not distinguishable from zero in any stretch.

## 2. Selection history: could three good twin p-values be luck?

**How D09 was chosen.**
- It is D05.n3, chosen after the corrected round 1 because it had the best twin p in the D05 family (0.016).
- One correction to its card: D05.n3 was the *second-best* twin p of the 19 runs. D04.n1 had 0.002, but lost money after
  costs.

**The arithmetic** (assuming each twin p is a fair coin under "no edge" and the stretches are independent):

| Question | Probability |
|---|---|
| The best of 19 no-edge runs shows p ≤ 0.016 | 26% (round 1 is no evidence, as the lab says) |
| Two of 19 no-edge runs show p ≤ 0.016 | 3.7% |
| A rule picked in advance then shows p ≤ 0.034 in round 2 **and** ≤ 0.078 in the final | 0.27% |
| The same for the best of the four second tries in round 2 | 1.1% |
| The same, with round 2 judged on alpha (p 0.060) | 1.9% |
| Fisher's combined p, round 2 and final (alpha version) | 0.018 (0.030) |
| All three stretches chained, naive | 0.07% |

So pure luck is unlikely. But three things make the record weaker than these numbers.

**1. The twin leans toward the rule in rising markets.**
- In 2020-21 the rule's beta was 1.29. The twins averaged 1.21, with 5% to 95% between 1.16 and 1.26. None of the 500
  twins took as much market risk.
- At entry their 60-session betas were alike (1.17 for the picks, 1.20 for the twins). While held, the picks carried
  more market risk. The likely reason: the volatility match uses the past 60 sessions, which miss the fresh fall that
  made the stock a pick. A stock that has just fallen is riskier than its history says.
- Judged on alpha (each twin's own beta removed), round 2's twin p is 0.060.
- In 2016-19 the betas matched (1.12 against 1.12), and the alpha-based p stayed 0.016.
- The rule's edge over twins came mostly on days SPY rose: +15.0% a year on up days against +1.8% on down days in
  2020-21, and +9.9% against +1.8% in 2016-19.
- All three stretches rose on average (SPY excess +13.3%, +24.0% and +7.6% a year). So the same lean can push all three
  p-values down together, and they are not independent coin flips.
- The final's twins' betas are not published. I estimate that a gap like 2020-21's would move the final's p from 0.078
  to roughly 0.10. That is an estimate, not computed, because computing it means re-running on held-back data.

**2. The final already misses the bar.** A no-edge rule shows p ≤ 0.078 7.8% of the time.

**3. A twin p counts every day the same.** It does not mind that most of the edge came from a few stocks and months
(section 3). A repeatable effect should not need its best year.

**The field-wide luck tests did not pass either:** SPA p 0.072 in round 2 and 0.147 in the final.

**Verdict: WEAKENED.** Not shown to be luck. Not shown to be skill. The evidence fits a small edge, or a small risk
mismatch in three rising markets, about equally.

## 3. Concentration: stocks, sectors, years, months and crises

**Over time** (published daily series).

- **Without the best days:**
  - Final without its best 5 days: +7.7% a year instead of +16.0%. Its beta benchmark falls from +9.95% to +2.7% the
    same way, so best days matter for any 1.3-beta book.
  - The fair test is the alpha. Without its best 5 residual days (all in 2026: 06-02, 07-21, 07-30, 08-04, 11-11), the
    final's alpha falls from +6.1% to +2.1% a year.
  - Over 2016 to 2026, alpha falls from +4.3% to +1.3% a year without five days (2020-03-20, 03-23, 03-24, 03-25 and the
    vaccine day 2020-11-09).
- **Without the best year:**
  - Final without 2026: mean +11.0%, alpha +0.8% (t 0.15).
  - Round 2 without 2020: alpha -10.6% (t -0.78).
- **Without crises** (alpha 2016-2026, +4.3% a year with everything):
  - without the 2020 rebound (03-24 to 06-08): +3.1%;
  - without 2026-07-01 onward: +2.8%;
  - without the 2022 bear market: +3.4%.
  - Without both the 2020 rebound and the second half of 2026, the out-of-sample alpha is +0.4% (t 0.07).
- **The second half of 2026 is D09's best stretch, and its only T5 data.**
  - The 105 sessions after the model's knowledge cutoff (2026-07-01 to 11-27): +35.8% a year, while 1.32 × SPY lost
    10.4% a year (alpha t 1.44, beta 1.59).
  - It is the slice the lab's evidence tiers trust most. It is also five months long, a single burst, not a
    confirmation.

**By stock and sector, 2016 to 2021** (my rerun; close-to-close arithmetic on the rule's own positions). "Edge" means
the return over the average stock of the same volatility quintile.

| | Round 1 (2016-19) | Round 2 (2020-21) |
|---|---|---|
| Five best stocks' share of net P&L | 31% (NFLX, MU, WYNN, AMD, CMG) | 30% (SPG, CCL, AAL, ETSY, ALGN) |
| Edge over same-volatility stocks | +5.3% a year | +10.9% a year |
| Five best stocks' share of that edge | **76%** (NFLX, NVDA, CMG, MU, WYNN) | **49%** (LRCX, AAL, CCL, MCK, EXPE) |
| Edge without those five | +1.2% a year | +5.5% a year |
| Best sector's share of the edge | about 61% (XLK; XLE lost 39%) | about 51% (XLV) |
| Edge without the best sector | +2.0% a year | +5.4% a year |
| Edge by year | 2016 +3.6%, 2017 -3.6%, 2018 +5.1%, 2019 +15.6% | 2020 +22.0%, 2021 -0.3% |
| Best three months' share of the edge | 74% (2019-01, 06, 07) | 66% (2020-11, 02, 05) |

**In the final** the five best stocks gave 33% of net P&L (lab's figure). The sector and month split of the final would
need a re-run on held-back data. Not done.

**Verdict: BROKEN as "a steady edge".** In every stretch the extra return sits in one year, a few months, a handful of
names and one sector. Outside 2019, 2020 and 2026 it is about zero.

## 4. Drawdowns and the worst ten- and sixty-session losses

**The rule's worst falls** (backtest, net):

| | Round 1 (2016-19) | Round 2 (2020-21) | Final (2022-26) | All, 2016-2026 |
|---|---|---|---|---|
| Worst drawdown | 25.1% (2018-09-24 to 12-24; back 2019-02-25) | 44.9% (2020-02-12 to 03-18; back 06-04) | 27.6% (2024-11-07 to 2025-04-08; back 09-04) | 44.9% |
| Same for the beta benchmark | 22.0% | 41.9% | 32.5% (2022) | 41.4% |
| Worst 10 sessions | -11.8% (Nov 2018) | -41.3% (2020-03-05 to 03-18) | -17.1% (2025-03-26 to 04-08) | -41.3% |
| Worst 60 sessions | -24.3% (Q4 2018) | -33.0% (Jan to Apr 2020) | -24.5% (2022-03-23 to 06-16) | -43.4% |
| 10-session return: 1st / 5th percentile / median | -8.0% / -4.9% / +0.8% | -26.2% / -8.0% / +1.2% | -11.9% / -7.0% / +0.7% | -11.5% / -6.5% / +0.8% |
| 60-session return: 1st / 5th percentile / median | -18.2% / -6.8% / +4.6% | -24.7% / -16.8% / +7.3% | -20.9% / -13.0% / +3.1% | -21.5% / -12.8% / +4.2% |

**What to expect from here: the worst fall within a given number of sessions.** These come from a bootstrap: 4,000
resampled histories built from blocks of the rule's own net daily returns (mean block 10 sessions).

| Within | 2016-2026: 50% / 95% / 99% | 2020-2026 only: 50% / 95% / 99% |
|---|---|---|
| 10 sessions | 2.9% / 9.8% / 15.9% | 3.5% / 11.0% / 17.7% |
| 21 sessions | 4.9% / 14.0% / 20.2% | 5.9% / 15.7% / 24.9% |
| 60 sessions | 9.3% / 21.7% / 37.2% | 10.7% / 24.3% / 41.3% |
| 126 sessions | 13.5% / 30.9% / 44.9% | 15.7% / 37.4% / 47.9% |
| 252 sessions | 18.3% / 41.7% / 52.0% | 20.7% / 45.7% / 54.5% |

**Verdict: SURVIVES.** The drawdowns are no worse than a 1.3 × SPY book's. But they are deep: a fall of about 42% or
more within a year is a one-in-twenty event.

## 5. Costs and fills

- **Final, from the lab's numbers:** +17.95% a year gross, costs 1.93%.
  - At three times the costs: about +12.2% a year (t about 1.1).
  - Break-even: about nine times the modelled cost.
- **2016 to 2021, rerun:**

  | Stretch | 3× costs (t) | Every fill one cent worse | Both |
  |---|---|---|---|
  | 2016-19 | +16.7% (1.92) | +18.2% | +15.7% |
  | 2020-21 | +30.7% (1.10) | +33.1% | +29.9% |

  - One cent per share costs 0.8 to 0.95 points a year at the prices held then (median $76 and $105). Prices are
    higher now, so expect 0.5 to 1 point.
- **Costs against the card.** Costs run four to five times the card's estimate ("about 0.4% a year"), because the
  picks are jumpy, wider-spread stocks. At $500 a position, market impact is nil.

**Verdict: SURVIVES.** Costs are not what is wrong with D09.

## 6. Leakage and timing: is the near-close assumption doing the work?

- **Look-ahead.** The look-ahead test passed in every stretch (2,737 points in the final).
- **What the rule reads** is all known by 15:45:
  - bars that end by 15:30;
  - today's official open;
  - the earlier sessions' opens and closes;
  - a beta and sector fixed before the month;
  - a top 200 chosen from the 60 sessions before the month.
- **The live feed.** It is delayed 15 minutes, so the 15:30 bar is there at about 15:45. The bot asks at 15:47, which
  leaves two minutes of slack. Early-close days work the same way at 12:47.
- **One session late.** Delaying every trade by one session (bought at the next close, sold a session later) changed
  the mean from 18.5% to 20.9% a year in 2016-19 and from 32.7% to 30.7% in 2020-21. That is close-to-close
  arithmetic, net, and within noise.
- **Hindsight in the data.**
  - The corporate-action corrections were found by checking big nights by hand, with hindsight. They feed betas, the
    sector map and P&L, but not the signal's same-session price ratios.
  - The 1.6 outage rule uses a day's full volume. The bot cannot know it at 15:47, so it uses a 15:30 test instead.

**Verdict: SURVIVES.** Nothing depends on knowing the close early, or on buying in that exact auction.

## 7. Regimes: when does it make money, and is that still around?

- **High-VIX days.** On days after the VIX closed above its own one-year median (1,215 of 2,681 sessions), D09 made
  +30.9% a year, against +18.4% for 1.27 × SPY.
- **Calm days.** On the other days it made +11.8%, against +14.3%.
- **Good years.** Its extra return over its beta came in volatile years with sharp rebounds: 2016, 2019 (after the
  late-2018 fall), 2020, 2022, 2025 and 2026.
- **Bad years.** In calm, steadily rising markets it trailed 1.27 × SPY badly: 2017 by 15.0 points, 2021 by 15.8
  points and 2024 by 19.3 points.
- **This matches the reversal literature in the lab's notes.** Reversal pays more when the VIX is high (Nagel 2012) and
  after market declines (Hameed and Mian 2015; `research/papers/2026-11-29-stocks-against-their-peers.md`).
- **Is the regime still present?** 2026 was such a year. Nothing says 2027 will be.

**Verdict: WEAKENED.** The edge appears in volatile, rebounding markets and reverses in calm bull markets.

## 8. Mechanism: does the data show the card's reason?

**What the card says.** A trading-hours fall is selling pressure that liquidity providers are paid to reverse. Its
evidence is a half-life of 0.92 days (Hendershott and Menkveld). If that were the source, most of the edge would come
in the first session or two after the purchase.

**What the data show.**
- **Average edge over same-volatility stocks by session of the hold** (basis points a day, 2016-19 / 2020-21):

  | Session of the hold | 2016-19 | 2020-21 |
  |---|---|---|
  | Session 1 | -1.5 | +7.9 |
  | Sessions 2 to 10, average | +2.8 | +4.0 |
  | Sessions 11 to 15, average | +1.1 | -0.1 |

- **The first night and day** (2016-19 / 2020-21): night -2.4 / +5.6 bp, day +1.2 / +2.4 bp.
- **Entering a session late costs nothing** (section 6).
- **Today's fall alone shows nothing.** The one-session formation (D05.n2) showed no edge in round 1 (twin p 0.573).
- **How noisy this is.** Each session's average has a standard error of about 6 bp (2016-19) and 11 bp (2020-21). The
  profile is flat within that noise.

A flat profile is what a lasting tilt gives: toward stocks that just fell, are jumpy and carry high beta. A quick
reversal of pressure would give a front-loaded one. A slower one-month reversal of the day-return sort (Barardehi et
al.) could fit, but the card did not predict it.

**What would end it.**
- The card's own premise: companies moving earnings into trading hours. I saw no sign of it in the opened sources.
- More, or cheaper, liquidity providers at the close would shrink the pay. I did not check whether that has happened
  since 2022 (nothing opened on it).

**Verdict: WEAKENED.** The returns do not carry the signature of the mechanism that justified the rule.

## 9. Crowding: who else does this, and what happened to them

All from the lab's literature notes (`research/papers/2026-11-29-stocks-against-their-peers.md`). Tiers as given there.

- **UTRN, the Vesper U.S. Large Cap Short-Term Reversal Strategy ETF.**
  - It started in September 2018. It held 25 equally weighted S&P 500 stocks, picked weekly (a search summary).
  - Its liquidation was announced on 2025-03-04, with no reason given. Its return record is unverified.
  - It was the closest long-only product to D09's family.
- **Khandani and Lo (2007, abstract and a secondary source).** A simple buy-losers, sell-winners strategy's profit
  "declined steadily since 1995". The leverage needed to keep the same daily return rose 4.5 times from 1998 to 2007.
  The trade lost heavily in the August 2007 unwind.
- **Avellaneda and Lee (2010).** Residual stat arb against sector funds earned a Sharpe ratio of 1.1 in 1997 to 2007,
  with "a similar degradation after 2002".
- **Do and Faff (2012).** Industry-relative reversal was largely unprofitable after 2002, after institutional costs.
- **Practitioner tests.** The plain weekly version looks dead in mega caps since 2016. A QuantConnect top-100 reversal
  had a Sharpe ratio of 0.29 in 2016 to 2020.
- **Robeco** folded an enhanced short-term reversal into "Quantum short-term alpha". No track record was found.

**Verdict: WEAKENED.** This is the oldest trade in stat arb, done long-short by firms with more speed and capital. The
one product that sold a cousin of it to the public has closed.

## 10. Code and data that could make the backtest look better than live trading

| Item | What I found | Effect | Verdict |
|---|---|---|---|
| The twin's risk match | Volatility over the past 60 sessions misses a fresh shock. In 2020-21 the rule's beta (1.29) was above all 500 twins (mean 1.21). The picks' volatility ran 4% to 6% above the twins' (7% to 10% in the top quintile) | Twin p 0.034 → 0.060 on alpha in round 2. Probably smaller in the final, where SPY rose less | **WEAKENED** |
| The twin's volatility on the scored stretch | The test computes volatility on the scored slice only. So the first ~40 sessions of each stretch have no volatility, and those trades' twins are unmatched: 37 trades in round 1, 74 in round 2 (first matched entry 2020-03-02), the conventions' "60 sessions before d" notwithstanding | Small. In Jan-Feb 2022 (falling) it probably worked *against* D09 | minor |
| Bars compounded at constant weights | The engine rebalances 13 bar segments a day for free | +0.65 (2016-19) and +1.19 (2020-21) points a year | — |
| Daily constant weights | The engine ignores drift. A book that holds its shares did *better* by 0.8 and 1.0 points | Net, engine against a share-holding book: -0.16 and +0.21 points a year | **SURVIVES** |
| Hand corrections of corporate actions | They exist for 2016 to 2026 only. Live, the bot derives actions from Alpaca's adjusted bars, uncorrected | A missed split or spin-off corrupts that stock's beta and sector for up to six months. The signal itself is unaffected | low |
| Fund opens from two sources | The backtest used Yahoo's official open for the funds; the bot uses Alpaca's daily open. A fund's first trade and its official open were over 10 bp apart on 2.4-5.8% of days (99th percentile 15-28 bp) | Taking today's fund open from the first trade changed the picks on 4.8% of days, with a mean change of -0.2 points a year (gross) | low |
| A frozen member list | `components.csv` ends 2026-08-18. September to November 2026 in the final, and every live month, use that list | Additions never enter, removals stay | low |
| Shadow fills at the close, whatever the decision time | Would-be fills are booked at the official close even if the decision came too late for a real closing-auction order (section 11, L4) | Overstates what a paper book could do | medium (for reading results) |

## 11. Live-running risks (code as on disk at about 23:30 Pacific; `bot.py` and `feed.py` were still being edited)

**What D09 needs at 15:45, and where it comes from:**
- **Bars.** 15-minute bars that end by 15:30, for about 200 stocks (universe and held) and the nine sector funds. Alpaca
  SIP, delayed 15 minutes, asked for at 15:47.
- **Today's official opens.** Read at 09:50 (Alpaca's daily `o`).
- **Daily history.** The research caches to 11-27, then the bot's own cache, written by REFRESH at 16:40.
- **The funds' daily opens and closes** from the Yahoo store, which the fund tick refreshes at PRE_OPEN.
- **The month's top 200.** For December 2026 and later, the bot ranks it itself at REFRESH on a month's last session,
  from the frozen member list.
- **The monthly beta and sector map.** Computed inside the panel at every decision from 120 sessions of daily history.
  December's needs the 11-30 close stored by REFRESH on 11-30.
- **Ex-dates are not needed by D09.** The current code no longer closes D09's decision when the corporate-actions
  request fails (`NEEDS_DECLARED_ACTIONS` leaves D09's class out). The version I first read did close it.

**Risks:**

| # | Risk | What happens | Size |
|---|---|---|---|
| L1 | **Day one takes over the rule's whole book** | The first decision buys every stock the rule already holds, about 20, picked over the previous ten sessions. The reason posted is "held by the rule since an earlier session". The control gets 20 random stocks the same day. The scored backtests all started flat | Small for returns (late entries did as well, section 6). But the first ten sessions are not a clean sample of the rule |
| L2 | **Missed or failed decisions are chased the next day** | A skipped decision (Mac asleep, a slow tick) or a panel failure carries every holding, exits due that day included. On a fail-closed day, entries are dropped. At the next good decision the bot trades to the rule's recomputed book: it sells the overdue exits and buys the missed picks one session late | This conflicts with the constitution's rule 6 ("a missed order window is skipped, never chased"). Small for returns; real for fidelity |
| L3 | **Stale fund daily data is not detected** | Each stock's formation needs the sector funds' official open and close for the last four sessions, from the Yahoo store. The bot checks only today's fund bar and open. If the store lacks yesterday, no stock is eligible: the rule picks nothing, due positions are sold, and no fail-closed alert is sent | Medium: it fails open, silently. From reading the code, not run |
| L4 | **The decision may land near or after the auction cutoff** | About 225 data requests at most 170 a minute take at least 80 seconds from 15:47, plus the panel build. Here, the 2016-21 panel built in 4.7 s from caches, and a year's bars rebuild in 3.8 s. A real market-on-close order must be entered by about 15:50 New York time (my knowledge, T0, not opened) | Irrelevant in shadow; decisive for any paper stage. Log the finish time |
| L5 | **Frozen member list** | It ends 2026-08-18. December's top 200 and later ones are ranked from it | Low, but it drifts each quarter |
| L6 | **Live data differ from the stored data** | Live 15:30 bars, and opens read at 09:50, differ slightly from the final files. At the margin: the median gap between the second pick and the next stock is 37 bp, and under 5 bp on 9% of days. Re-running 2016-21 with small independent price errors changed the day's picks on 2.5% of days (1 bp), 10.8% (5 bp) and 19.6% (10 bp). Positions in common: 99.3%, 97.2% and 94.9%. Mean change within ±1 point a year | Low for returns. But exact matching between the live decision and a replay will fail on some days, and the next day's recompute then chases the stored-data pick (L2) |
| L7 | **The Mac and the tick** | The laptop sleeps with the lid closed. It has 16 GB and swaps; a 13-minute tick was seen on 11-23. The stock bot runs inside the fund tick's lock. A decision not run between 15:47 and 15:58 is skipped, then L2 applies | Medium |
| L8 | **No frozen-rule fingerprint for the stock bot** | `config/stockbot.yaml` carries no behaviour fingerprint, and `tests/test_promoted_frozen.py` covers `config/bots.yaml` only. D09 runs on shared research code (`qlab/stocks/rules.py`, `panel.py`). `panel.py` had uncommitted edits tonight for the bot. They reproduce round 2 exactly, but a later edit would change the live rule with no alarm | Medium (governance) |
| L9 | **Outage days** | If more than 10% of the universe lacks a 15:30 bar, a sector fund is missing, or more than 10% of stock requests fail, there are no new entries; exits still go out. Up to 10% of failed stocks are tolerated: those stocks cannot be picked or renewed that day. A panel that cannot be built carries everything. After an Alpaca outage that stays in its history (like 2021-10-25), the rebuilt past leaves about 119 stocks without a formation for five sessions, as the backtest also did | As designed, apart from L2 and L3 |

## 12. Proposed stop rules for the shadow bot (from the rule's own history)

**Reading of the card.** The card's own tombstone says to halve at the 95th-percentile drawdown and suspend at the
99th. In shadow there is nothing to halve, so I read "halve" as **flag**. A flag posts a Discord warning and asks for
the owner's review; the bot keeps running in shadow. **Suspend** means no new entries, exits only, and a restart only
on the owner's word.

**Rule A: the book's fall from its own peak since the first shadow session.** The thresholds depend on how long the bot
has run. They come from the 2016-2026 bootstrap in section 4.

| Sessions since the bot started | Flag at a fall of | Suspend at a fall of |
|---|---|---|
| 1 to 10 | 10% | 16% |
| 11 to 21 | 14% | 20% |
| 22 to 60 | 22% | 37% |
| 61 to 126 | 31% | 45% |
| after 126 | 42% | 45% |

45% is the cap at every age. It is worse than anything D09 did in 10.7 years: its worst was 44.9%, in March 2020. The
one-year 99th percentile (52%) is beyond its own history.

**Rule B: fast losses.**
- Flag any 10-session loss worse than 11.5%, or any 60-session loss worse than 21.5%. These are the 1st percentiles of
  its 2016-2026 windows.
- Suspend on a 10-session loss worse than 17.1%, its worst outside March 2020 (April 2025).

**Rule C: against its own coin-flip control.** This asks whether the picking is failing, not the market. The
thresholds come from the rule against single twins, 2016-2021.
- Flag if the rule trails its control by more than 5.3% over the last 60 sessions, or 6.1% over 126 or 252 sessions
  (5th percentile).
- Review for suspension at 8.3% (60), 9.7% (126) or 10.5% (252) behind (1st percentile).
- One control is noisy. Even in the years when the rule beat its twins on average, it was behind a single twin in 35%
  of 60-session windows.
- The card's "six consecutive months below the median twin" needs many twins. The lab's monitor can compute it from the
  ledger; one control cannot.

**Rule D: against 1.3 × SPY.** Review, without suspending, if the rule trails 1.3 × SPY by more than 12.7% over 252
sessions (5th percentile, 2016-2026). This happened in 2017, 2021 and 2024, so expect it in calm bull markets.

**Rule E: plumbing.** These come before anything from returns. Count a session as **not clean** if any of these
happened:
- the decision was skipped or failed closed;
- the decision finished after 15:50 New York time;
- a sector fund's daily file lacked the previous session (L3);
- the bot bought a stock "held by the rule since an earlier session" after its first day (L2);
- the decision differed from a replay on the stored data for a reason other than known live-data differences (L6).

Restart the ten-session count after any such session. Never promote on P&L.

**Rule F: the card's retire conditions.** Retire if any of these happens:
- the measured round-trip cost over 100 trades is above 1.5 times the model;
- more than 40 of the top 200 have no sector;
- US companies move earnings into trading hours in large numbers.

## 13. What the owner should expect

- **The bot is a stock-market bet about 1.3 times the size of an S&P 500 index fund,** plus a small tilt that may or may
  not be skill. It is UNPROVEN.
- **Trading.**
  - About two buys and two sells on most days (1.9 trades a session in the final).
  - 20 holdings of $500 each on the $10,000 of pretend money, almost always fully invested.
  - On the first day, about 20 buys at once (L1).
  - Costs about 2% of capital a year.
- **Day to day it will move like the market, times 1.3.**
  - On a day SPY falls 2%, expect about -2.6%, give or take 1 to 2 points.
  - Its correlation with SPY is 0.84. With a single same-volatility twin it is 0.87 to 0.93, so the bot and its
    control will look alike in Discord.
- **Ten sessions** (backtest, net): median about +0.7%. One ten-session window in twenty lost more than 6.5% to 7%; one
  in a hundred, more than 11.5% to 12%.
- **A year** (backtest, net): the median worst fall within a year is about 18%; one year in twenty it is about 42%. In
  2020 it fell 44.9% in five weeks and recovered in eleven.
- **Its return depends on the market.**
  - With D09 at 1.3 × SPY plus nothing, a market that earns 6% a year over cash would give it about 8% a year, with
    about 27% a year of volatility.
  - In calm, steadily rising markets (like 2017, 2021 and 2024) expect it to trail a 1.3 × S&P book by 10 to 20 points a
    year.
  - Its extra return came in volatile years with sharp rebounds (2019, 2020, 2022, 2026).
- **The shadow run cannot tell skill from luck.**
  - Suppose the final's edge is real: 4.8% a year over random same-risk stocks. Then after ten sessions the rule is ahead
    of its control about 54% of the time. After a year, about 68%. With no edge, 50%.
  - In 2016-21, over a random ten-session window, the rule was ahead of a single twin 56% of the time.
  - Showing the edge at t = 2 would take about 19 years against one control, or about 9.5 years against 500 twins.
  - The ten clean sessions before paper can test the plumbing only.
- **Read gains and losses with the market next to them.** A great month for the bot will mostly be a great month for
  stocks, and a bad month the same. The real question is whether it beats 1.3 × SPY and its control over years. The
  backtest says that is unsettled.

## 14. What I did not do

- I did not run any rule on data after 2021-12-31. Three things in this memo would need that, so they stay open:
  - the final's twins' betas (to judge the final's twin win on alpha);
  - the final's sector and month split;
  - its twin p without 2026.
- I did not rescue or change the rule, and suggest no change to it. The stop rules above only flag or stop.
- I read the bot's code; I did not run its live path. L3 and L2 come from reading the code.
- The crowding facts are from the lab's notes. I opened no new source, and no web source.

## Files

Scripts and outputs, all in `research/reports/league-4/d09_redteam/`:
- `step0_published_series.py` writes `step0_results.json`. It covers beta, years, windows, crises, the bootstrap, the
  VIX regimes and factor checks, on the published series and market prices.
- `step1_panel_twins.py` writes `step1_results.json`, `step1_arrays.npz` and `step1_twins_round{1,2}.npz`. It covers the
  2016-21 rerun, the twins' daily series and betas, 3× costs and the one-cent-worse fills. The three `.npz` files
  (about 31 MB) were deleted after use so they do not enter git; run step 1 again (about a minute) before steps 2 and
  3.
- `step2_positions.py` writes `step2_results.json`. It covers concentration, the edge by session of the hold, the
  one-session delay, engine artifacts, price-noise and open-source sensitivity.
- `step3_vs_control.py` writes `step3_results.json`. It covers the rule against a single control, the relative stop
  levels, the selection arithmetic and the detection time.
