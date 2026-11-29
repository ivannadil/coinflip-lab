# League 1: draft slate of intraday rules (PAPER, not registered)

Drafted 2026-11-29. These are **drafts**, not hypothesis cards. Nothing here has been run. No result of any kind
was seen while writing them: nothing in `research/reports/` or `research/audits/` was opened, and the minute data
was not read. Every draft is long-only, unlevered, flat by the close, and simulated under
`research/CONVENTIONS-INTRADAY.md` (version 1). All money is pretend money.

The owner asked for a contest between many intraday rules on past data. The lab will run one only if every rule
is written down first, the contest corrects for how many rules compete, and the owner approves the contest rules.
This folder is the candidate slate for that decision. The slate deliberately includes rules the notes rate DEAD or
CONTESTED, because the contest is also meant to show what does not work.

## The slate

Round trips and yearly costs are my estimates, not counts. Yearly cost = round trips a day x 252 x cost per round
trip. Costs used: about 1.3 bp a round trip for SPY, QQQ, DIA and IWM (tonight's SPY measurement was 1.2 to 1.4
bp; the others are not measured yet); about 1.7 to 3.2 bp for sector funds (a one-cent spread of 1 to 2.5 bp plus
0.35 bp a side of fees and slippage), with XLF higher. "Fails feasibility" means the published gross edge is below
three round trips, the lab's rule for writing a card at all.

| Id | Rule in one line | Family | Notes' verdict on the effect | Round trips a day | Yearly cost | Twin |
|---|---|---|---|---|---|---|
| L01 | SPY 15:30-close when previous close to 10:00 was up (H015's rules) | options_hedging | DEAD in US ETFs after about 2013 | ~0.55 | ~1.8% | day_shuffle |
| L02 | SPY above a volatility band from the open, checked each half hour, stop at band/VWAP | intraday_momentum | CONTESTED | ~0.5-1 | ~1.6-3.3% | day_shuffle |
| L03 | QQQ in every minute after a close above session VWAP | intraday_momentum | DEAD net of realistic costs; fails feasibility | ~4-8.5 | ~13-28% | day_shuffle |
| L04 | SPY bought one typical half-hour move below VWAP, sold at VWAP (owner's idea) | liquidity_provision | No evidence for VWAP reversion; nearest reversal evidence dead after spreads | ~0.3-1 | ~1.0-3.3% | time_shift |
| L05 | QQQ 09:35-close after an up first 5 minutes, stop at the 5-minute low | intraday_momentum | DEAD (plain ORB on index funds); fails feasibility | ~0.5 | ~1.6% | day_shuffle |
| L06 | Same breakout on the equity fund with the most unusual opening volume | intraday_momentum | CONTESTED, leaning DEAD (stocks); untested on funds | ~0.4 | ~2% | custom: random fund, same days |
| L07 | SPY from 09:31 after a 1-sd down gap, until the gap fills or the close | liquidity_provision | UNVERIFIED / untested on ETFs | ~0.1 | ~0.3% | day_shuffle |
| L08 | SPY from 09:31 after a 1-sd up gap, to the close unless the gap is given back | intraday_momentum | UNVERIFIED / untested; stock evidence points the other way | ~0.1 | ~0.3% | day_shuffle |
| L09 | Sector fund for 30 min after a 2-sd 30-min fall SPY did not share (checks every 15 min) | liquidity_provision | CONTESTED for tradability | ~1-2 | ~6.3-12.6% | custom: random sector, same minutes |
| L10 | At 15:30 the sector fund down most since yesterday's close, sold at the close | liquidity_provision | WEAKENED (stocks); untested on funds; fails feasibility | 1 | ~4.3-8.1% | custom: random sector, same half hour |
| L11 | SPY 15:30-close after a 1-sd rise from yesterday's close to 15:30 | options_hedging | Hedging channel WEAKENED; unconditional DEAD | ~0.15 | ~0.5% | day_shuffle |
| L12 | SPY 15:30-close after a 1-sd fall from yesterday's close to 15:30 | liquidity_provision | WEAKENED (stocks); index level untested | ~0.15 | ~0.5% | day_shuffle |
| L13 | Each half hour, the sector fund best in that same half hour over 20 sessions | intraday_periodicity | ALIVE as a pattern, not tradable after costs; fails feasibility | ~8-12 | ~50-76% | day_shuffle |
| L14 | The laggard of SPY/DIA for 30 min after a 2-sd 30-min gap (checks every 15 min) | liquidity_provision | DEAD for same-index pairs; CONTESTED for minute pairs | ~0.5-1 | ~1.6-3.3% | custom: coin flip of the leg |
| L15 | SPY for an hour after a 1-sd fall on CPI/payrolls opens or FOMC 14:00-14:15 | liquidity_provision | CONTESTED (announcement days, intraday) | ~0.02-0.04 | ~0.1% | custom: same minutes, ordinary days |
| L16 | L01, only on mornings with first-half-hour volatility at least 1.5x its median | options_hedging | ALIVE in authors' in-sample splits; never tested out of sample | ~0.1 | ~0.3% | day_shuffle |

The three drafts that trade most (L03, L09, L13) are the ones closest to "a couple of times per hour". Their
yearly costs (roughly 6% to 76% of capital) are larger than every gross intraday edge in the notes.

## Rules shared by every draft

- **Early-close days:** every draft stands aside (weight 0 all day) on 210-minute sessions, and leaves them out
  of any "previous N full-length sessions" window. They are about three a year, their volume and time-of-day
  pattern differ, and the `day_shuffle` twin keeps them fixed anyway.
- **Missing minutes:** prices across a gap are bridged by `px`, the last traded price. Each draft names the bars
  it needs; if one is missing, no new position is opened, and an open position follows its exit rule on the
  carried-forward price and is sold at the close at the latest.
- **One fund at a time**, 100% of the bot's capital, no added size on a repeat signal.
- **Kill rules** for every draft, once live: halve size beyond the 95th percentile bootstrap drawdown, suspend
  beyond the 99th, plus the draft's own tombstone.
- **Sources.** Every item cited anywhere in a draft is in one of the lab's notes, named in that draft's "Sources
  note". The header `sources` list names the main ones; in L01 to L04 a few supporting items cited in the text
  (Baltussen et al. 2021 in L01, Gao et al. in L02, Haendler et al. in L03, Li-Giraitis-Sucarrat and Krause et
  al. in L04) are not repeated in the header. Add them to the header when a draft is registered.

## What the contest has to count

- **Trials.** 16 baselines plus 32 neighbours is 48 trials, all in one batch. Many are correlated (below), so the
  effective number is smaller.
- **Luck.** With the notes' expected-maximum formula (fair-contests note, item 5) and six pre-lockbox years, the
  best of 16 independent no-edge rules shows an annual Sharpe of about 0.73 by luck, and the best of 48 about
  0.92 (my arithmetic: E_N of about 1.80 and 2.26, divided by the square root of 6).
- **Correlated groups.** L01, L11 and L16 hold the same half hour (15:30 to the close) in SPY. L05 and L06 use the
  same breakout rule. L07, L08 and L15's morning leg trade the same 09:31 entry on gap days. L09 and L14 use the
  same 15-minute check grid. L10 and L12 are both end-of-day reversal stories.
- **G1.** Gate G1 asks for ten years of pre-lockbox history. Free minute data starts in 2016, so **no draft can
  pass G1 as written**. `docs/INTRADAY-PLAN.md` lists this as a decision for the owner.
- **Trade counts.** L15 may have fewer than 60 trades in 2016 to 2021, and L07, L08, L11, L12 and L16 are near 150
  to 250 by my estimate. A signal count (prices up to the signal only, no later returns) should be made for each
  before registration.
- **Forward test length.** The fair-contests note (item 19) computes that a forward test watching 20 rules needs
  about 2 years to make a true Sharpe of 2 significant, and about 8 years for a Sharpe of 1. The arena's proposed
  "300 trades and 20 sessions" is far shorter than that.

## Places where the intraday conventions did not let a rule be written cleanly

1. **Calendar flags (L15).** "`W[d, m]` may use ... `aux` up to day d-1." and "`aux[name][d]` is day d's own
   closing value". An FOMC or CPI date is known weeks ahead, but the panel has no field for "today is an event
   day". L15 has to store the flag on day d-1 as "the next session is an event day". It works, but it is a
   workaround, and the leak test cannot tell a correct calendar from a leaked one.
2. **VWAP (L02, L03, L04).** The cache has "Columns `t,o,h,l,c,v,n,vw`", but the `MinutePanel` field table carries
   only `o, h, l, c, v`. Session VWAP therefore has to be built from the typical price (h + l + c) / 3 times volume,
   which is not the true VWAP. Adding `vw` (and `n`) to the panel would fix it.
3. **Stops (L02, L05, L06, L07, L08).** "every trade is a market order filled at the next minute's first price plus a
   cost." A stop can only be "the bar closed below the level, so sell at the next minute's open". Real stop orders
   fill inside the bar, and the notes report live stops triggering more often than minute-bar tests.
4. **The opening print (L07, L08, L15).** "`W[d, 0]`, the holding during the first minute, may use nothing from day
   d at all: not its bars and not `overnight[d]`". Gap rules cannot buy the opening auction; they buy at 09:31 and
   give up the first minute.
5. **The closing print (L01, L10, L11, L12, L16).** "Bars stamped at or after the session's close (the 16:00 bar with
   the closing print, and after-hours bars on early-close days) are not part of the minute grid." and "every
   position is sold at the last traded price". Last-half-hour rules exit at the last regular trade, not the
   closing auction. The published end-of-day effect may be partly in the auction print.
6. **Costs by time of day (L03, L05, L06, L07, L08, L15).** "Cost per side for symbol i on day d" uses "the day's first
   traded price" and is the same in every minute. Spreads are widest in the first minutes, exactly when these rules
   trade. Also, the default model gives SPY about 0.5 bp a side at a $300 price, below tonight's measured 0.6 to
   0.7; `per_symbol_half_spread_bps` should be set from measurements before any run.
7. **The time-shift twin for rules that are invested most of the day (L13).** "A holding that the rotation wraps
   around the end of the day is split in two; that is accepted." For an all-day holding this gives each twin an
   extra round trip a day, which at sector-fund costs is about the size of the edge and would favour the strategy.
   L13 therefore uses `day_shuffle`. L04 uses `time_shift`; its holdings are short, so the effect is small there but
   not zero.
8. **Volume across days (L06, L16's neighbour).** The data are "raw prices: not adjusted for splits or dividends",
   and the conventions say only that "Cross-day comparisons must not mix raw prices from different days". They say
   nothing about volume. A share split inside a lookback window would distort relative volume. Whether any of the
   21 funds split in 2016 to 2021 should be checked; the conventions need a rule for it.
9. **Daily returns of earlier days (L11, L12).** There is no helper for a past day's close-to-close return; the
   drafts compute it as (1 + overnight[d']) x L[d'] / o[d', f'] - 1. This is expressible, but an auditor needs it
   written down, so it is in the drafts.

## Ideas considered and left out

| Idea | Why it is not in the slate |
|---|---|
| Stocks-in-play on single stocks; single-stock end-of-day reversal (H014); earnings gaps; stock against its sector fund | Need single stocks (and an earnings calendar). The lab has 21 funds. |
| Order-imbalance signals; spread-aware entries; ES-SPY and SPY-IVV arbitrage | Need trades with quotes and speed; IVV and futures are not in the data. Notes: DEAD for non-co-located traders. |
| Earning the spread (market making) | Needs limit orders; version 1 has "no limit orders". Notes: the profit belongs to co-located firms. |
| Order-book machine learning | Needs full-depth order-book messages. Notes: DEAD net for spread payers. |
| Gamma-conditioned momentum (dealer positioning) | Needs options open interest. |
| Closing-auction reversal | Needs auction imbalance feeds and after-close prices; rules here are flat by the close. |
| "Reverse without news, continue with news" | Needs a news feed; bars cannot tell the two apart (L09 uses "SPY did not move" as a rough stand-in). |
| Treasury-auction 13:00 half hour (Vortex) | Needs a dated auction calendar the lab does not have (AWAITING_DATA if wanted); one practitioner study. |
| EIA 10:30 half hour | The oil fund is not among the 21. |
| Any short side; long-short pairs | No shorting in this lab. |
| Holding SPY through the FOMC afternoon or CPI/payrolls morning | H005, H006 and H013 were REJECTED for holding through these releases; an intraday sub-window would be the same idea with a filter. L15 is the different, reversal bet. |
| 15-minute reversal in SPY (plan step 3) | Overlaps L04 and L09; notes rate it DEAD (Kitron-Wengrowicz; Pagani-Zarattini unprofitable net). Can be added as its own draft if the owner wants it, as one more counted trial. |
| A combination of several league rules | Can only be specified once the members are fixed; the notes' positive combination results use constituent data; choosing the best k of n is almost as biased as the best of n^k (Novy-Marx). A later card, if any. |
| Machine learning on minute bars | No net-of-cost evidence; positive results need lagged returns of every index member. |
| Trend-day / range-day classification | No academic evidence for US index days; the newest test found nothing (Mesfin). |
| Lunch-hour rules | No evidence found. |
| VIX-conditioned versions | Only the previous close's VIX is knowable; notes rate VIX CONTESTED; H006 (VIX-conditioned FOMC) was REJECTED. |
| Bond-fund discounts to NAV (LQD, HYG) | Need daily NAV. |
| Prior-day high and low levels | The only evidence is about resting order-book depth, not returns. |
| Pre-FOMC drift, overnight drift | Need overnight holding; version 1 of the conventions is flat overnight; overnight drift is DEAD. |

## Files

`L01-first-half-hour-predicts-last.md`, `L02-noise-boundary-momentum.md`, `L03-vwap-trend.md`,
`L04-vwap-reversion.md`, `L05-opening-range-breakout.md`, `L06-in-play-fund-breakout.md`,
`L07-gap-down-fade.md`, `L08-gap-up-follow.md`, `L09-sector-residual-fall-reversal.md`,
`L10-sector-end-of-day-loser.md`, `L11-late-day-continuation-large-up-move.md`,
`L12-late-day-reversal-large-fall.md`, `L13-sector-same-half-hour-periodicity.md`, `L14-laggard-of-pair.md`,
`L15-scheduled-release-fall-fade.md`, `L16-first-half-hour-volatile-mornings.md`.

## Reconciliation before registration (2026-11-29)

An independent reviewer wrote its own slow version of every rule from the draft text and compared it with the
code on 5,883 random synthetic cases. It found no coding error. Where a draft's wording and the code differ,
or where a draft left a choice open, **this list is what the code does and what would be registered**:

- **Session VWAP (L02, L03, L04)** is built from each bar's own volume-weighted price (`vw`), which the panel
  carries since conventions 1.1. The typical price (high + low + close) / 3 is used only for a bar with no
  `vw`. The VWAP is kept inside the range of prices seen so far in the day.
- **Volumes compared across days (L06, L16's volume neighbour)** are first put on one share basis with
  `split_factor`. Five sector funds split 2-for-1 on 2025-12-05.
- **L04's cost floor** is computed inside the rule (the larger of 0.15 bp and half a cent over the day's first
  price, plus 0.35 bp), because a rule cannot read the cost model. It is far from binding for SPY and QQQ.
- **L04's twin** is `day_shuffle` (see the correction on its draft). **L10** has one neighbour (see its draft).
- **L15** reads its calendar from `known` (`fomc`, `cpi`, `empsit`), and stands aside on a day when the night
  return or either yardstick is missing (both of its possible trades, not only the one that needs it).
- **L14** measures the first half hour from the 09:30 bar's open for both funds.
- **Standard deviations in L09 and L14** divide by the number of values, and L09's regression has an
  intercept. **L04** counts a session toward its yardstick only when all 13 half-hour moves exist. **L16**
  needs the 09:30 bar to measure the morning's volatility. **L06** counts a session with no opening volume as
  zero. **L13**'s one-session neighbour needs that one session.
- **Warm-up.** Sessions before the first session of the data count as unknown, so rules start trading after
  different numbers of sessions (from 0 for L01, L03, L05 and L10 up to about 57 for L15). The contest
  therefore scores every entrant from the same date (see `docs/INTRADAY-LEAGUE.md`).
- **Thin funds.** A fill in a minute with no trade uses the last traded price. That favours reversal rules in
  thinly traded funds; it applies to L06, L09, L10 and L13 when they hold a sector fund in a quiet minute.

**Runs in the contest:** 16 baselines and 31 neighbours, 47 in all (the first count of 48 was before L10 lost
a neighbour).
