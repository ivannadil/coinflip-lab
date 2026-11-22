# H004 red team: lean against month-end rebalancing (SPY vs IEF)

Red-team run, 2026-11-21. Pre-lockbox data only (2002-07-30 to 2021-12-31): every series is cut at 2021-12-31 as it loads (`batch1_cleanroom.load`), and the scripts assert it again. Lockbox figures below are quoted from `research/reports/H004/lockbox.md`. None were recomputed.

Code: `redteam_batch1.py` (output `redteam_batch1_results.json`) and `redteam_batch1_extra.py` (output `redteam_batch1_extra.json`). Everything follows the lab's reading of the card, as set out in erratum 1: positions are held over the last five sessions and each is decided at the previous close. The base run reproduces the lab's figures exactly: 6.51% a year, t 3.83, Sharpe 0.84. All figures are net, in excess of T-bills, annualised over every session. t is the Newey-West t with 9 lags.

## 1. Costs

| Cost | Mean/yr | t | Sharpe |
|---|---|---|---|
| none (gross) | 6.99% | 4.11 | 0.91 |
| 1.5 bp per side (lab) | 6.51% | 3.83 | 0.84 |
| 3x = 4.5 bp | 5.55% | 3.28 | 0.72 |
| 5x = 7.5 bp | 4.58% | 2.72 | 0.59 |
| 1.5 bp + 1 cent per share | 6.22% | 3.67 | 0.81 |
| 7.5 bp + 1 cent | 4.29% | 2.56 | 0.56 |

Break-even cost is about 21.7 bp per side. One cent is 1.1 bp of SPY's price in 2002 and 0.21 bp in Dec 2021. **Costs do not break it.**

## 2. Timing

The card decides near the close and trades at that same close.

| Variant | Mean/yr | t | Sharpe |
|---|---|---|---|
| base (decide and fill at the same close) | 6.51% | 3.83 | 0.84 |
| every trade one auction later (next open) | **4.44%** | 2.76 | 0.57 |
| signal one close stale (lab neighbour, lag 1) | 5.55% | 3.37 | 0.72 |
| signal two closes stale | 5.65% | 3.53 | 0.76 |
| one close stale and filled at the next open | 4.11% | 2.69 | 0.54 |

- Filling at the next open costs 2.1 pp, a third of the edge. Each first night of a holding run is worth a lot.
- A two-close-stale signal does *better* than a one-close-stale one. The signal is not a precise flow forecast. It is a slow "month-to-date stocks versus bonds" state that barely changes in the last week.

## 3. Concentration

| Test | Mean/yr | t |
|---|---|---|
| base | 6.51% | 3.83 |
| best 5 days set to flat | 4.71% | 3.50 |
| best 10 days set to flat | **3.70%** | 2.75 |
| drop 2008 (also the worst single-year drop) | 4.84% | 3.56 |
| worst t when dropping one year (2011) | 5.99% | 3.47 |

- **The best 10 days are 43% of all profit. The top 10 months are 52%:** 2008-11, 2008-10, 2020-03, 2011-11, 2008-12, 2018-11, 2015-08, 2003-05, 2012-07 and 2018-12. Only 63% of months are positive.
- The best five days are 2008-10-28, 2008-11-24, 2020-03-26, 2008-11-21 and 2018-12-26. All are SPY rebounds during crashes.

## 4. Simpler explanations

**(a) Unconditional rules over the same sessions (last five of each month)**

| Rule | Mean/yr | t | H004 minus rule | NW t of difference | paired t, 1,165 held sessions |
|---|---|---|---|---|---|
| always IEF | 2.50% | 4.01 | +4.01 pp | **2.23** | 2.11 |
| always SPY | 3.02% | 1.60 | +3.49 pp | 2.91 | 2.69 |
| always 60/40 | 2.80% | 2.55 | +3.71 pp | 3.60 | 3.42 |

The signal's gain over plain "IEF at month-end" only just clears t = 2. Against the t > 3 bar in the lab's own methods note (Harvey, Liu & Zhu), it fails against both always-IEF and always-SPY.

**(b) Profit by the asset held**

| Branch | Sessions | Share of profit | Net per session | Gain over the other asset on the same sessions |
|---|---|---|---|---|
| IEF held (stocks overweight) | 736 (63%) | 28.5% (1.85 pp/yr) | 4.9 bp | +9.8 bp (t 2.79) |
| SPY held (stocks underweight) | 429 (37%) | **74.3%** (4.84 pp/yr) | 21.9 bp | +18.9 bp (t 2.18) |

- **The bond side shows no flow effect.** IEF earns 5.4 bp gross on the sessions the signal picks, against 4.8 bp on every last-five session. Its gain over SPY comes from SPY falling on those days (−4.5 bp), not from IEF rising. The mechanism says funds buying bonds should push bonds up, and that push does not show.
- **Most of the profit sits on one session position.** The SPY branch on the fourth-to-last session (88 sessions, 65 bp each on average, median 44 bp) is **45.5% of all of H004's profit**. Unconditionally, SPY earns +26 bp (t 2.9) on that session. That is the pre-month-end reversal day of the turn-of-month and intramonth-cycle literature (Etula et al.; Nathan, Suominen & Tasa), with the 60/40 signal as a filter.
  - With that one session set to flat: 3.51%, t 2.63.
  - The SPY branch on the fifth-to-last session loses (−14.5 bp, −9% of profit).
  - SPY sessions in 2008 alone are 27.7% of profit.

**(c) Is H004 just H007?** Not in its returns.

| Correlation | Daily | Monthly |
|---|---|---|
| H004 vs H007 | −0.04 | 0.03 |
| H004 vs turn-of-month SPY (last session + first three) | 0.10 | −0.07 |
| H007 vs turn-of-month SPY | −0.09 | −0.14 |

A monthly regression of H004 on H007 and turn-of-month SPY gives R² = 0.004 and an alpha of 0.54% a month. Underneath, though, the two share their bond leg:
- H004 holds IEF in 63% of H007's sessions, and 60% of H004's held sessions fall inside H007's window. In 70% of months both are long Treasuries over the last three sessions.
- On the 440 sessions where both hold bonds, the daily correlation is **0.92**. On the 259 where H004 holds SPY, it is −0.47. The low overall correlation is a hedge between the branches. The two are not independent.
- The 60/40 signal does not pick better bond month-ends: H007 makes 0.39% a month when the signal says bonds and 0.33% when it says stocks (t 0.31).
- The TLT-as-bond neighbour (8.46%) correlates 0.89 with H004.

So H004 is two things: H007's bond month-end drift in a shorter bond (the 28% leg) plus a SPY pre-month-end rebound bet gated by a month-to-date-loser filter (the 74% leg).

## 5. Decay

| Quarter of the sample | Mean/yr | t | Sharpe |
|---|---|---|---|
| 2002-07-30 to 2007-06-07 | 2.75% | 1.27 | 0.50 |
| 2007-06-08 to 2012-04-13 | **12.35%** | 2.34 | 1.07 |
| 2012-04-16 to 2017-02-23 | 6.26% | 2.79 | 1.17 |
| 2017-02-24 to 2021-12-31 | 4.69% | 1.62 | 0.70 |

The trend in yearly profit is −0.22 pp a year (t −0.57). It is not clearly shrinking, but it is lumpy: a single quarter of the sample, the one holding 2008, carries it. Two of the four quarters miss t = 2.

Lockbox, as reported:
- 2022 to 2026-11: 4.91% (t 1.86). The strategy beat only 86% of its coin-flip twins (p = 0.14).
- After publication (2023-04 on): 4.04% (t 1.58).
- After the model cutoff: −4.67% over 6 trades.
- Out of sample, the signal is no longer distinguishable from a coin flip over the same sessions.

## 6. Mechanism: what would end it

The mechanism is 60/40 funds rebalancing on the calendar in the last days of the month (Harvey, Mazzoleni & Melone, NBER w33554). These checkable events would end it:
1. **T+1 settlement (US equities and ETFs, 28 May 2024): already happened.** The money here sits on the fourth-to-last session. The stock-level evidence (Nathan, Suominen & Tasa) shows month-end selling pressure moved one day later, from τ−4 to τ−3, after T+1. If H004's profit is settlement-timed, its key day has moved and the fixed window now straddles it differently. This can only be checked on forward data; the lockbox must not be sliced.
2. **Publication: already happened.** The NBER paper came out in 2025, the version read is dated January 2026, and the paper says pension funds know the cost. After publication the lockbox gives 4.04% (t 1.58).
3. **Funds moving off calendar rebalancing:**
   - Target-date and balanced funds may switch to threshold or daily cash-flow rebalancing, which shows in prospectus and SAI language.
   - Large plans may announce that they rebalance on random or spread-out dates.
   - The card's own tombstone names this, but no one is assigned to watch it.
4. **Crowding.** If others front-run the signal in week 4, the signal-sorted SPY return would move earlier, to the fifth- or sixth-to-last session. Pre-lockbox, the fifth-to-last session already loses on the SPY branch.

The lab should watch:
- The paper-traded P&L of the SPY branch on the fourth- and third-to-last sessions.
- Whether the IEF branch ever beats always-IEF; so far it does not.
- Any rebalancing-policy disclosures by the largest balanced and target-date funds.

## 7. Implementation risk for a $10,000 account at the closing auction

- **Whole-share rounding.** The risk file caps any one bot at 25%, so a sleeve is at most $2,500. Dec-2021 prices are the last in the cached data. The live code sizes buys 0.5% under target.
  - SPY ($450–477): 5 shares. One share is 18.7% of the sleeve, and idle cash averages **6.7%** (up to 9.9%).
  - IEF ($115–116): 21 shares, idle cash 3.0% (up to 3.6%).
  - On a $5,000 sleeve: SPY 6.3%, IEF 1.4%.
  - Exposure therefore jumps between about 93% and about 97% as the bot switches legs. That costs about 0.4 pp a year and adds tracking noise.
  - The simulator, which is the book of record, defaults to `fractional_shares: true`, while the Alpaca mirror floors to whole shares. The paper book will show returns a real $10k account could not get. Many brokers do not accept fractional quantities in auction (OPG/CLS) orders; check this with the broker before relying on fractional fills.
- **The near-close stand-in.** Decisions use an unofficial Yahoo one-minute quote taken 40 to 15 minutes before the close, which can be up to 15 minutes old. Of 1,166 decisions, 7.7% sit within 0.10 points of the 60% line and 19.7% within 0.25 points. A Monte Carlo puts random-walk noise over the last 40 minutes on the decision price. It flips 2.2% of decisions and moves the mean by little: 90% band 6.25% to 7.06%. **This is a small risk.** The larger timing risk is attack 2: a missed closing auction falls back to the next open and gives up about 2 pp a year.
- **Bond ETF pricing.** IEF's month-end session is its strongest (+11.8 bp, t 4.7) and is held in about 63% of months. Any month-end gap between IEF's 4 pm auction print and NAV, such as the bond-ETF discounts of March 2020, lands on the bond leg. That leg is only 28% of the profit, though.

## Verdict: WEAKENED

H004 survives costs, a stale signal and the near-close stand-in. But it is not what the card says it is:
- Three quarters of the profit comes from owning SPY after stocks lagged, and 45% from a single session position: SPY on the fourth-to-last day, a known calendar spot.
- The bond leg shows no price pressure beyond IEF's plain month-end drift.
- The gain over "always IEF" has t 2.2.
- Setting the best 10 days to flat leaves 3.7%. The top 10 months, mostly crash rebounds, are 52% of profit.
- In the lockbox it is indistinguishable from its coin-flip twin (p = 0.14).

If it goes ahead, monitor:
1. **The P&L of the SPY branch by session position**, especially the fourth- and third-to-last sessions, now under T+1. If that branch stops earning, nothing is left.
2. **Auction fill quality and invested fraction:** the realised CLS fill against the official close, missed auctions, and idle cash from whole-share rounding, against the fractional simulator book.
3. **The paper result against its coin-flip twin and against always-IEF over the same sessions**, not against zero.
