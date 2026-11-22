# H007 red team: own TLT for the last three sessions of the month

Red-team run, 2026-11-21. Pre-lockbox data only (2002-07-30 to 2021-12-31): every series is cut at 2021-12-31 as it loads, and the scripts assert it again. Lockbox figures below are quoted from `research/reports/H007/lockbox.md`. None were recomputed.

Code: `redteam_batch1.py` (output `redteam_batch1_results.json`) and `redteam_batch1_extra.py` (output `redteam_batch1_extra.json`). The base run gives 4.43% a year, t 4.18, Sharpe 0.89. The lab reports 4.42% and t 4.17; the only difference is the first-session fill noted in the clean-room audit. All figures are net, in excess of T-bills, annualised over every session. t is the Newey-West t.

## 1. Costs

| Cost | Mean/yr | t | Sharpe |
|---|---|---|---|
| none (gross) | 4.79% | 4.51 | 0.96 |
| 1.5 bp per side (lab) | 4.43% | 4.18 | 0.89 |
| 3x = 4.5 bp | 3.71% | 3.52 | 0.75 |
| 5x = 7.5 bp | 2.99% | 2.84 | 0.60 |
| 1.5 bp + 1 cent per share | 4.21% | 3.98 | 0.85 |
| 7.5 bp + 1 cent | 2.76% | 2.63 | 0.55 |

Break-even cost is about 19.9 bp per side. One cent is 1.2 bp of TLT's price in 2002 and 0.67 bp in Dec 2021. **Costs do not break it.**

## 2. Timing

The rule is calendar only. It buys at the close of the fourth-to-last session and sells at the month-end close.

| Variant | Mean/yr | t | Sharpe |
|---|---|---|---|
| base | 4.43% | 4.18 | 0.89 |
| every trade one auction later (buy at the open of the third-to-last session, sell at the first open of the new month) | **2.34%** | 2.20 | 0.46 |
| window one session earlier (sell at the close before month-end) | **1.20%** | 1.16 | 0.24 |
| window one session later (sell at the close of the first session) | 2.89% | 2.45 | 0.55 |

**The month-end close is the whole trade.**
- The month-end session alone earns 23.3 bp (t 4.34) and carries **63.5% of H007's profit**. With it set to flat, the rest earns 1.62% (t 1.89).
- The night after it, into the new month, loses 10.6 bp.
- Missing the month-end closing auction, or exiting even one auction late, throws away half the edge.

## 3. Concentration

| Test | Mean/yr | t |
|---|---|---|
| base | 4.43% | 4.18 |
| best 5 days set to flat | 3.62% | 3.45 |
| best 10 days set to flat | 2.96% | 2.93 |
| drop 2008 | 4.28% | 4.06 |
| worst single-year drop (2010) | 4.04% | 3.75 |

- The best 10 days are 33% of profit and the top 10 months are 38%. 64% of months are positive.
- The best days are 2011-10-31, 2021-02-26, 2008-11-25, 2008-09-29 and 2020-03-27.
- **H007 is not concentrated by year.** It is concentrated in one session of the month (attack 2).

## 4. Simpler explanations

**(c) Overlap.** H007's daily correlation with turn-of-month SPY is −0.09, and its monthly correlation −0.14. The overlap with H004 is covered in the H004 note, section 4c. In short, the overall correlation is near zero, but on the 440 sessions where H004 holds IEF the daily correlation is 0.92, and in 70% of months both are long Treasuries over the last three sessions.

**(d) Profile by window position.** The table shows 3-session windows ending k sessions before month-end, net of costs.

| k | 0 (H007) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mean/yr % | **4.43** | 1.20 | 0.78 | 0.46 | 0.82 | 1.22 | 1.70 | 2.83 | 2.11 | 2.98 | 1.68 | 1.54 | −1.65 | −2.26 | −2.58 | −1.59 | −2.24 | −2.66 | −2.08 |
| t | 4.18 | 1.16 | 0.75 | 0.44 | 0.82 | 0.99 | 1.29 | 2.54 | 1.80 | 2.71 | 1.46 | 1.37 | −1.44 | −1.88 | −2.12 | −1.40 | −1.82 | −2.13 | −1.85 |

- Windows that start on session 1, 2 or 3 of the month earn −3.79% (t −2.93), −2.35% and −2.29%.
- **Month-end is special, but the profile is not flat.**
  - k = 0 ranks first of 19. The other 18 positions average 0.13% with a spread of 1.93%, which puts k = 0 2.2 spreads above them.
  - Month by month, the last three sessions beat the month's average three-session block by 0.375% (t 4.11, 233 months).
- **TLT has a strong intramonth cycle.** It loses in the first half of the month and the first sessions after month-end, and gains from about session −12 to the month-end close. Two other positions clear t 2: k = 7 and k = 9.
- So H007 is the peak of a monthly swing whose other half is a selloff right after month-end. The Treasury auction cycle (supply concessions before the late-month 2-, 5- and 7-year auctions) is a competing explanation that is not in the lab's notes. Both would show up as this profile.

**(e) Rising-yield versus falling-yield years.** No long-yield series is cached, so the proxy is the sign of TLT's price-only change over the calendar year.

| Years | Which | H007 mean/yr | t | Sharpe |
|---|---|---|---|---|
| rising yields (8) | 2003, 2006, 2009, 2013, 2015, 2016, 2018, 2021 | **2.48%** | 1.53 | 0.52 |
| falling yields (12) | the rest | 5.80% | 4.13 | 1.14 |

- By month, H007 earns −0.06% in months when TLT's price fell over the month and +0.68% when it rose.
- **In rising-yield years the effect is not significant and is less than half its size.**
- The sample has 12 falling-yield years out of 20. The forward period starts after the 2022 bond crash, so its regime is unlike most of the history.

## 5. Decay

| Quarter of the sample | Mean/yr | t | Sharpe |
|---|---|---|---|
| 2002-07-30 to 2007-06-07 | 2.66% | 1.63 | 0.68 |
| 2007-06-08 to 2012-04-13 | 6.66% | 2.26 | 1.03 |
| 2012-04-16 to 2017-02-23 | 4.10% | 2.30 | 0.91 |
| 2017-02-24 to 2021-12-31 | 4.31% | 2.23 | 0.93 |

The trend in yearly profit is +0.11 pp a year (t 0.80). **There is no decay before the lockbox.**

Lockbox, as reported:
- 2022 to 2026-11: **0.96%, t 0.44**, Sharpe 0.19. That is a quarter of the pre-lockbox mean.
- It beat 90.5% of its time-shifted twins (p = 0.096).
- After the model cutoff: −13.25% over 4 trades. 2026 so far is −5.7%.
- After the paper's sample (2019–2021, pre-lockbox): 4.36% (t 1.64).

The effect fell from about 4.4% to about 1% at the point where it moved out of sample. That fits either decay or a bad regime. The data cannot tell which.

## 6. Mechanism: what would end it

The mechanism is bond indexes extending duration at month-end, with index trackers, insurers and window-dressers buying into the close (Hartley & Schwarz 2019; Dyer, Fleming & Shachar 2026). These checkable events would end it:
1. **Index method or pricing-time changes.** A change in the month-end rebalancing rules or the pricing time (now 3 pm) of the Treasury indexes that TLT and the big aggregate funds track would move the flow. The card's own fragility point is that TLT trades until 4 pm while the index strikes at 3 pm. Watch provider notices from ICE and Bloomberg index services. TLT's benchmark provider has changed before; that date is not verified here.
2. **Concentration at the 4 pm close.** The NY Fed shows the share of month-end Treasury volume around 4 pm rose from 11.6% (2021) to 20.4% (2025). This has already happened. If the buying moves into the closing print, a seller in TLT's closing auction still captures it. If it moves to 3 pm, TLT's close misses part of it.
3. **Treasury market structure.** The SEC's mandate for central clearing of Treasuries is phased in for cash trades and then repo; check the current deadlines. It could change dealer balance sheets and month-end window-dressing.
4. **Publication and crowding.** The working paper came out in 2019 and is widely discussed; a practitioner check on TLT reportedly did not confirm it. Crowding would show as the gain moving earlier (k = 1, 2) and the month-end session shrinking.

The lab should watch:
- The month-end session's return and the first night of the new month, separately, in paper trading.
- Index-provider methodology notices.
- Whether the profile peak moves away from k = 0.

## 7. Implementation risk for a $10,000 account at the closing auction

- **Whole-share rounding.** A sleeve is at most $2,500, the 25% bot cap. At Dec-2021 TLT prices ($146.67–154.35) that buys 16 shares, and idle cash averages **4.1%** (up to 6.1%). On a $5,000 sleeve it is 2.1%. That costs about 0.2 pp a year of the 4.4%.
  - The simulator book is fractional by default and the Alpaca mirror floors, so the two books diverge.
  - Fractional quantities may not be accepted in CLS orders; check with the broker.
- **The near-close stand-in** does not matter here, because there is no price signal. But **the exit must fill in the month-end closing auction.**
  - 63.5% of the profit is the month-end session, and exiting one auction late (the next open) drops the mean from 4.43% to 2.34%.
  - One missed or rejected CLS order on the last session gives up a month of edge and then takes the −10.6 bp first night.
  - The live rule "a missed order window is skipped, no late orders" makes a missed exit expensive.
- **Bond ETF pricing around month-end.**
  - TLT's 4 pm auction print can differ from NAV, which is struck on 3 pm index pricing. This is worst in stress: bond ETFs traded at discounts to NAV in March 2020, and 2020-03-27 is one of H007's best five days.
  - Since the trade lives on the month-end print, a systematic month-end premium or discount pattern in TLT would add or remove the effect. With only daily bars and no NAV series, the lab cannot see this.
  - Ex-dividend handling is fine: TLT's ex-dates fall on the first session of the month, outside the window (clean-room audit).

## Verdict: WEAKENED

Before the lockbox, H007 is robust to costs, to removing years and to removing its best days, and month-end is the top of the profile. It is fragile in exactly the ways a live tiny account is exposed:
- It is a bet on a single closing print each month: 63.5% of profit is on the month-end session, and one auction late leaves 2.3%.
- It is less than half as strong and not significant in rising-yield years.
- In the lockbox it earned 0.96% (t 0.44), with −13% after the model cutoff.

The forward test is really a test of whether about 1% a year is different from zero, and twelve trades a year cannot answer that quickly.

If it goes ahead, monitor:
1. **Month-end exit fills:** every last-session CLS fill against the official close, plus any missed exit (each one costs about a month of edge).
2. **The yield regime:** the paper result split by rising and falling long yields, and the kill rule applied without waiting for a regime change.
3. **The mechanism:** index-provider pricing or methodology notices, and the session profile, in particular whether the month-end session stays the peak or the gain moves earlier.
