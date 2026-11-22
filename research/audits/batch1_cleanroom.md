# Batch 1 clean-room replication: H001, H003, H004, H005, H007

Auditor run, 2026-11-21. Pre-lockbox only: every series was cut to dates <= 2021-12-31 straight after loading, and nothing after that date was printed or computed.

The implementation came only from `research/CONVENTIONS.md`, the five cards' YAML baselines and rules, and the data files. `qlab/` was not opened until the comparison step, and then only to diagnose the H004 mismatch (`qlab/strategies/incubator.py`, `qlab/cal.py`) and the exposure definition (`qlab/backtest/engine.py`, `metrics.py`).

Files in this folder:
- `batch1_cleanroom.py` is the replication. `batch1_cleanroom_results.json` holds its output, saved before any lab report was opened.
- `batch1_sanity.py` has the hand check and the zero-position check.
- `batch1_diagnose_h004.py` and `batch1_h004_diagnosis.json` hold the H004 diagnosis.
- `batch1_fragility.py`, `batch1_fragility_extra.py` and their `.json` outputs hold the step 6 tests.

## 1. Comparison (yours = clean room, lab = `research/reports/Hxxx/prelock.json`)

The tolerances were: mean within 10% relative or 0.10 pp absolute, whichever is larger; trades within 2%; t within 0.15. Exposure has no tolerance because the two sides measure different things (see choice 1).

| | Metric | Clean room | Lab | Pass |
|---|---|---|---|---|
| **H001** | first / last / sessions | 1993-01-29 / 2021-12-31 / 7285 | same / 7285 | yes |
| | mean excess, net (ann.) | 0.860% | 0.860% | yes (identical) |
| | mean excess, gross | 8.420% | 8.420% | (identical) |
| | vol / Sharpe | 10.61% / 0.081 | 0.081 | (identical) |
| | t (NW, 10 lags) | 0.490 | 0.490 | yes |
| | trades | 7284 | 7284 | yes |
| | share of sessions with a position | 99.99% | "exposure" 49.99% | different definitions |
| **H003** | first / last / sessions | 1993-01-29 / 2021-12-31 / 7285 | 7285 | yes |
| | mean net / gross | 3.179% / 3.540% | 3.177% / 3.537% | yes |
| | vol / Sharpe | 7.95% / 0.400 | 0.400 | yes |
| | t (10 lags) | 2.283 | 2.281 | yes |
| | trades | 348 | 348 | yes |
| | share of sessions with a position | 19.05% | 19.06% (segment-weighted) | n/a |
| **H004** | first / last / sessions | 2002-07-30 / 2021-12-31 / 4892 | 4892 | yes |
| | mean net / gross | 6.050% / 6.527% | 6.510% / 6.993% | yes (7.1% rel.) |
| | vol / Sharpe | 8.29% / 0.730 | 7.72% / 0.844 | – |
| | t (9 lags) | 3.510 | 3.833 | **FAIL (0.32)** |
| | trades | 309 | 313 | yes (1.3%) |
| | share of sessions with a position | 23.81% | 23.81% | n/a |
| **H005** | first / last / sessions | 1993-01-29 / 2021-12-31 / 7285 | 7285 | yes |
| | mean net / gross | 1.841% / 2.072% | 1.841% / 2.072% | yes (identical) |
| | vol / Sharpe | 3.21% / 0.573 | 0.573 | (identical) |
| | t (10 lags) | 3.111 | 3.111 | yes |
| | trades | 223 | 223 | yes |
| | share of sessions with a position | 3.06% | 3.06% | n/a |
| **H007** | first / last / sessions | 2002-07-30 / 2021-12-31 / 4892 | 4892 | yes |
| | mean net / gross | 4.430% / 4.791% | 4.416% / 4.777% | yes |
| | vol / Sharpe | 4.98% / 0.890 | 0.887 | yes |
| | t (9 lags) | 4.183 | 4.172 | yes |
| | trades | 234 | 234 | yes |
| | share of sessions with a position | 14.31% | 14.32% | n/a |

H001 and H005 match to every printed digit. H003 and H007 differ only because of one first-session choice (choice 2 below). With the lab's choice, my code reproduces both to every digit; that was my first run, before I changed it. H004 also matches to every digit once I adopt the lab's reading of the window (section 3).

Sanity checks (`batch1_sanity.py`):
- **Hand check of H007's first three trades.** The script prints each step:
  - factor = adj_close / close.
  - Adjusted open = open × factor.
  - night = adjusted open / previous adjusted close − 1.
  - Accrual = previous IRX × calendar days / 360.
  - day = adjusted close / adjusted open − 1.
  - Compounding gives the trade return.
- **Trade 1** (2002-07-31, bought at the 07-30 close): factor 35.701530/82.53 = 0.432589, so adjusted open = 81.95 × 0.432589 = 35.450628. Night = 35.450628/35.264614 − 1 = +0.52748%. Accrual = 1.682% × 1/360 = 0.004672%. Day = 35.701530/35.450628 − 1 = +0.70775%. Compounded excess = (1.0052748 − 0.0000467)(1.0070775) − 1 = +1.23426%. Less 2 × 1.5 bp, the trade return is +1.20426%, the same as the script.
- **Trades 2 and 3**: 2002-08-28..08-30 = +1.87555%, and 2002-09-26..09-30 = +0.86299%. In trade 3 the 09-30 night accrues 3 days over the weekend: 1.597% × 3/360.
- **Exit costs** land on the session after each trade: −1.5 bp on 2002-08-01, 09-03 and 10-01.
- **A strategy that holds nothing** gives a maximum |daily excess| of exactly 0.0, with 0 trades, for both the TLT and the SPY calendars.

## 2. Interpretation choices (each one is a place where the written rules are ambiguous)

1. **"Exposure" is not defined in CONVENTIONS.md.** I computed what the brief asked for: the share of sessions with any position. The lab reports the mean gross weight across a session's two segments (`engine.py` line 135). For H001 the lab prints 50% while the strategy holds a position in every session. The conventions page should define the term.
2. **The first session of a test.** It has no prior close, so its night segment is undefined; I set it to zero return and zero weight, as the lab does. For calendar strategies whose window is already open on day one, I hold nothing on the first session, because the cards say "buy at the close" and there is no earlier close to buy at.
   - The lab holds that first session's day segment, which amounts to buying at the open, a fill the card does not allow. This affects H003 (Jan 1993) and H007 (Jul 2002), one trade each, worth +0.002 to +0.015 pp a year. It is negligible but is a small rule deviation in the engine.
   - H007's first trade is a one-session partial window (2002-07-31) under both versions.
3. **H004: which five sessions?** The card says: "In the last five sessions of a month, near the close: if the stock weight is above 60%, own IEF until the next close." I read it literally: a decision at each of the last five closes, each held to the next close. Under that reading the last decision is held over the first session of the next month. The lab holds positions during the last five sessions, each decided at the previous close, so it decides at closes −6..−2 and never uses the month-end close. That is the whole H004 mismatch (section 3).
4. **H004's simulated fund:**
   - **Drift prices.** The fund drifts with total-return closes (adj_close); the card does not say which prices.
   - **First month.** For the first, partial month the fund starts at 60/40 at the first close of the test (2002-07-30).
   - **Ties.** A stock weight of exactly 60% holds nothing.
   - The lab made the same three choices.
5. **H005's events.**
   - Scheduled rows only.
   - Every scheduled meeting day counts as an "announcement day", including 1994–1999 meetings that issued no statement (the README notes this). The card's word "announcement" does not fit those days.
   - The event file starts at 1994-02-04, but the test starts at 1993-01-29. About 230 sessions of 1993 are in the sample with no possible event, which lowers the mean a little: from 1994 it is 1.90%, t 3.11.
6. **The risk-free rate.** IRX is aligned to the NYSE sessions and forward-filled (21 sessions are missing). The night accrual uses the previous session's rate × calendar days / 360.
7. **Costs.**
   - The exit cost is charged on the segment where the zero weight starts, which is the next night.
   - A switch from SPY to IEF pays 1.5 bp on each leg.
   - A position open on 2021-12-31 pays no exit cost. This applies to H003's December-2021 window, which runs into the lockbox.
8. **Statistics.**
   - Sharpe uses the sample standard deviation with ddof = 1.
   - Newey-West autocovariances are divided by n, with Bartlett weights 1 − j/(L+1) and L = floor(4(n/100)^(2/9)): 10 lags for 7285 sessions, 9 for 4892.
   - The lab agrees on every one of these to all printed digits.

## 3. Cause of each mismatch

**H004 t-statistic: 3.51 vs 3.83, mean 6.05% vs 6.51%.** The cause is an ambiguity in the written rules. It is not my error, and the lab's code does what its docstring says.
- In `incubator.py`, `RebalanceFlow.weights` sets `sig = drift_signal.shift(1)` and `active = from_end <= 5`. The fund is therefore held over the last five sessions, with each position decided at the previous close.
- When I rebuild that reading independently, I get 6.510% / 6.993% / Sharpe 0.844 / t 3.833 / 313 trades, the lab's numbers exactly.
- **Effect of the choice:** +0.46 pp a year, +0.32 in t, +0.11 in Sharpe, in the lab's favour.
- The lab's reading arguably fits the mechanism better: it captures the flow before the month-end close, and avoids holding into the first session of the next month, when the paper says prices start to revert.
- The card's text supports my reading. It also says the decision happens "in the last five sessions", yet the lab's first decision is at the sixth-to-last close.
- The card should state the holding window outright. Without that, two honest readers get results 0.3 t apart.

**H003 and H007 (inside tolerance)** differ only because of the first-session fill described in choice 2.

**No lab bug changes any number beyond tolerance.** Two minor findings:
- **First-session open fill** (`engine.py` with calendar flags): it allows a position on the first session that was never entered at a close.
- **Undocumented exposure definition:** "exposure" in `metrics.py` and `engine.py` is a weight average, not a share of time.

## 4. Fragility (step 6), pre-lockbox numbers

H004 is measured on the lab's reading (mean 6.51%, t 3.83) unless stated.

### H004 (month-end rebalancing, SPY vs IEF)
1. **The profit comes from the stock leg, not the "funds buy bonds" leg.**
   - 63% of the holding sessions are in IEF but earn only 28.5% of the profit, 4.9 bp a session.
   - Owning IEF in the same window every month earns about 4.2 bp a session, so the signal adds very little on the bond side.
   - The 37% of sessions in SPY earn 74% of the profit, 21.9 bp a session.
   - The result is mostly "buy SPY near month-end after stocks have lagged bonds", a reversal trade the mechanism does not predict.
2. **Concentration in 2008 and crash days.**
   - 2008 alone is 29.5% of the profit (+42% that year).
   - The best five days carry 27.6% of the profit: 2008-10-28, 11-24, 11-21, 2020-03-26 and 2018-12-26.
   - Without 2008 the mean is 4.84% (t 3.56). Without the best five days it is 4.72% (t 3.51).
3. **The result fades over time:** 7.42% (t 3.38) for 2002–2015, against 4.47% (t 1.80) for 2016–2021.
4. **The near-close assumption and the window ambiguity together are worth about 1 pp a year.**
   - Literal reading of the card: 6.05%, t 3.51.
   - The lab's strict lag-1 neighbour: 5.55%.
   - Skipping the last session: 5.09%.
5. **Possible overlap with the bond month-end effect (H007).** The daily correlation with H007 is low: −0.04 over all sessions, and −0.07 over the 931 sessions where both hold a position. So H004 is not simply H007 in disguise. The calendar baseline "always IEF in the last 5 sessions" alone earns 2.50% (t 4.01), and IEF's buy-and-hold drift contributes about 0.56 pp of H004's mean.

### H005 (FOMC day, SPY)
1. **The effect is gone in the recent period.** 2016–2021: 0.13% a year, t 0.14. Since 2012 (the card's post-publication start): 0.96%, t 1.21. The full-sample t of 3.11 comes from 1994–2015. **This is the most serious concern.**
2. **Concentration.** The best five events carry 37.1% of the profit: 2008-12-16, 2011-08-09, 2008-03-18, 2009-01-28 and 2007-09-18, mostly crisis-era emergency-easing days. Without them the mean is 1.16% (t 2.28); without 2008 it is 1.50% (t 2.68). Only 56.5% of events are positive.
3. **The definition of the event.** In 1994–1999 many scheduled meetings issued no statement, so those days were not announcement days; that sub-period earns 1.90% with t 1.76. The event list also starts 13 months after the test begins.
4. **The window is not the paper's.** Daily bars give close-to-close, against the paper's 2 pm to 2 pm. The average event earns 12.1 bp overnight plus 15.4 bp during the day, so roughly half of the edge arrives before the statement and half includes the volatile post-statement hours.5. **Power is low.** There are 223 events with a mean of 25 bp net each, and SPY averages 4.7 bp a day; a handful of outcomes decide the sign.

### H007 (last three sessions, TLT)
1. **Exposure to a drifting asset during a 20-year bond bull market.** TLT's buy-and-hold excess return was 6.26% a year over 2002–2021. At the 14.3% exposure, drift alone explains about 0.90 pp of the 4.43%. The window earns 13.3 bp a session against 0.7 bp at other times, so most of the result is timing, not drift.
   - In TLT's down years (2006, 2009, 2013, 2015, 2018, 2021) the strategy still made 2.26% a year, but 2022 (in the lockbox) is a different regime.
   - **This regime risk is the most serious concern, and pre-lockbox data cannot settle it.**
2. **Dividend handling is not a problem.** 212 of TLT's 232 ex-dates fall on the first session of the month, outside the window, and only 8 fall inside it. With the unadjusted `close` and `open` the mean is 4.27% (t 4.03), against 4.43% on total-return prices.
3. **The shift profile is not unique.** 3-day windows ending 7 or 9 sessions before month-end earn 8.9 and 9.3 bp a session, against 13.3 at month-end and 2–4 bp just before it. That points to other calendar structure in TLT (mid-month auctions or coupon dates), so the "average 3-day window" baseline is noisy.
4. **The result does not depend on a few days.** The best five days carry 18.3% of the profit; without them the mean is 3.62% (t 3.45), and without 2008 it is 4.28% (t 4.06). The two halves are similar (4.40% and 4.50%), and 90% of years are positive. This is the most robust of the three.
5. **The 3 pm/4 pm mismatch and the reported failure of a practitioner check** cannot be tested with daily bars. The near-close fills at the 4 pm close assume an auction fill on TLT at month-end; that was not verified.

## 5. Not verified
- Fills near the close or at the auction, and the 3 pm vs 4 pm index-pricing issue: intraday data would be needed.
- Whether Yahoo's `adj_close` handles TLT/IEF distributions correctly against the funds' own NAV total returns. I checked internal consistency only.
- Whether the FOMC dates are correct against the Fed's pages. I trusted the file and its README.
- The lab's other gates (twins, bootstrap, deflated Sharpe, false-discovery control) and the neighbour numbers, other than those quoted above.
