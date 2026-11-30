---
id: D01
title: Each session buy the four top-200 stocks that fell most against their sector fund over the last five sessions, and hold each for five sessions
family: liquidity_provision
status: DRAFT
novelty: decay remainder
engine: stocks
strategy: sector_residual_reversal
params:
  bar_minutes: 30
  signal: residual
  formation_sessions: 5
  hold_sessions: 5
  picks_per_session: 4
  max_positions: 20
  beta_window: 120
  beta_min_sessions: 80
  stress_only: false
  rising_sectors_only: false
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2010-01-01'
neighbors:
- label: plain reversal (the raw five-session return, no sector adjustment)
  params:
    signal: raw
- label: hold ten sessions (two picks a session, still at most 20 positions)
  params:
    hold_sessions: 10
    picks_per_session: 2
- label: picks only after a VIX close above its one-year median (the stress condition on)
  params:
    stress_only: true
- label: only stocks whose sector fund is among the four strongest of the nine over the last 21 sessions
  params:
    rising_sectors_only: true
sources:
- Blitz, Huij, Lansdorp & Verbeek (2013), Journal of Financial Markets 16(3) (abstract)
- de Groot, Huij & Zhou (2012), Journal of Banking & Finance 36(2) (abstract; CXO and Quantpedia summaries, secondary)
- Hameed & Mian (2015), JFQA 50(1-2) (abstract; CXO on the 2010 draft, secondary)
- Da, Liu & Schaumburg (2014), Management Science 60(3) (abstract; CXO, secondary)
- Baldi-Lanfranchi, Collin-Dufresne & Daniel (2026), NBER w35840 (abstract)
- Blitz, Hanauer, Honarvar, Huisman & van Vliet (2023), FAJ 79(4) (abstract; Robeco summary, PRACTITIONER)
- Dai, Medhat, Novy-Marx & Rizova (2024), FAJ 80(2) (abstract; Dimensional Q&A, PRACTITIONER)
- Hendershott & Menkveld (2014), JFE 114(3) (abstract)
- Avellaneda & Lee (2010), Quantitative Finance 10(7) (abstract)
- Nagel (2012), RFS 25(7) (NBER abstract)
- Blitz, van der Grient & Honarvar (2023), SSRN 4575689 (Robeco page, PRACTITIONER)
- Vesper US Large Cap Short-Term Reversal ETF (UTRN), N-CSR to 31 Aug 2024, SEC EDGAR (evidence against)
---

## Why this draft exists
The owner asked for the family with the best evidence that the effect is still there in large stocks. Two of the
five scouts rank residual short-term reversal first ("what lasts", rank 1; "stocks against their peers", rank 1). A
**residual** is the part of a stock's return that its sector did not share. The claim: when a large stock falls more
than its sector over a week, part of that fall comes back over the next week. This draft is the plain replication:
the sector fund is the yardstick, a week is the horizon, and the most extreme losers are bought.

## Originality
**What remains of a published effect after decay**, in a niche that capacity keeps open.
- Published and replicated:
  - residual reversal earns about twice the risk-adjusted return of plain reversal and stays significant net of
    institutional costs in large stocks after 1990 (Blitz et al. 2013);
  - within-industry reversal appears in large, liquid stocks (Hameed and Mian 2015);
  - only the residual part reverses (Da, Liu and Schaumburg 2014; Baldi-Lanfranchi, Collin-Dufresne and Daniel 2026);
  - a composite including industry-relative reversal kept its alpha after publication, long-only, to 2021 (Blitz et
    al. 2023).
- Not published: a test on the 200 most traded US stocks after 2016, at a one-week hold, long-only, against random
  stocks of the same volatility (both scouts; UNVERIFIED as a negative).
- The niche: one reversal signal breaks even below 25 bp per one-way trade for institutions (Blitz et al. 2023), and
  Dai et al.'s authors call a stand-alone strategy "impractical". The lab pays about 1 bp a side, so a remainder too
  small for funds could still be visible here.
- Graveyard: the fund versions were rejected (H018, sector Bollinger reversion; league 1's L09, a sector fund after a
  30-minute fall SPY did not share; H008, SPY after a three-day fall). The brief admits this one because the published
  effect is a single-stock effect, and it names L09's stock form as its example. The assets, signal, horizon and
  holding rule all differ, so this is not a rejected card with a filter added.

## Mechanism
- **Who must trade.** A holder who has to sell one stock now, for reasons unrelated to its value: a fund meeting
  redemptions, a risk-limit cut, a mandate change, a block sale. They pay for speed.
- **Who is paid.** Market makers and other liquidity providers take the other side, hold the inventory and unwind
  it. The rebound is their pay. In NYSE specialist data the average price pressure is 0.49%, with a half-life of
  0.92 days (Hendershott and Menkveld 2014).
- **Why the residual.** When the whole sector moves, the move is more often news, and news tends to continue. The
  part the sector did not share is more often pressure, and pressure reverses (Da et al. 2014; Hameed and Mian 2015).
  Baldi-Lanfranchi et al. split each return into a systematic part, which continues, and a residual, which reverses.
- **Why the long side.** Falls in the residual unwind faster than rises (Baldi-Lanfranchi et al.), and the loser
  side is the liquidity-shock side (Da et al.). A long-only rule holds the better leg.
- **Why it persists.** Taking the other side ties up capital and loses when volatility jumps, because the losers then
  fall together (Khandani and Lo 2007). The pay is highest when providers are short of capital (Nagel 2012). And the
  turnover is too high for large funds once they pay their own costs.

## Prediction
When a stock in the month's top 200 is among the four lowest five-session residuals (its return minus beta times its
sector fund's return, measured to 15:30), buying it in that day's closing auction and holding it five sessions earns
more than buying a random top-200 stock of the same volatility quintile at the same close and holding it as long.
Net of costs, the rule's mean daily excess return is positive with t ≥ 2.0, and it beats its volatility-matched
stock-swap twin (p ≤ 0.05).

## Rules
All fields are those of `research/CONVENTIONS-STOCKS.md` version 1.1, as built (`ENGINE-NOTES.md` in this folder).
Bar prices (`o, h, l, c`) are raw. Every comparison across days uses total returns built from `night` (which credits
dividends and spin-offs and undoes splits) and from ratios of two prices of the same session.

### Terms
- Session d, bar b. **L(d) = n_bars[d] − 2**, which equals `close_bars()[d] − 1` (engine notes P14): the last bar that
  ends at or before the 15:45 decision (bar 11, 15:00 to 15:30, on a full session; bar 5, 12:00 to 12:30, on a 13:00
  early close).
- **P(d,k)** = c[d, b*, k], where b* is the largest b ≤ L(d) with a finite c[d, b, k]: the last trade at or before
  15:30. Undefined if bars 0 to L(d) have no trade.
- **The sector fund** of key k in session d: f = SECTOR_FUNDS[sector[d,k]], in the order XLB, XLE, XLF, XLI, XLK, XLP,
  XLU, XLV, XLY for 0 to 8. It is fixed for the month. For the fund: n_f[j] = ref[f].night[j], O_f[j] = ref[f].O[j],
  C_f[j] = ref[f].C[j], and P_f(d) is built from ref[f].c exactly as P is.
- **Daily total return** of an earlier session j: r(j,k) = (1 + night[j,k]) × C[j,k] / O[j,k] − 1. For the fund:
  r_f(j) = (1 + n_f[j]) × C_f[j] / O_f[j] − 1. (Computed from O and C, not from `ref[f].day`, so that no field's
  definition can be misread.)
- **Today to 15:30:** y(d,k) = (1 + night[d,k]) × P(d,k) / O[d,k] − 1, the return from the close of d−1 to the last
  trade at or before 15:30. y_f(d) is the same for the fund.
- **Formation return over F sessions:** R(d,k) = (1 + y(d,k)) × Π over j = d−F+1 … d−1 of (1 + r(j,k)) − 1. With F = 5
  this runs from the close of d−5 to 15:30 of d: four full sessions and today's session to 15:30. R_f(d) is the same
  for the fund.
- **Beta, once a month:** β(m,k) is the least-squares slope, with an intercept, of r(j,k) on r_f(j) over the 120
  sessions before the first session of month m, using the sessions where both exist; f is month m's sector fund.
  Undefined with fewer than 80 such sessions. This is the window and the minimum that already set `sector` (engine
  notes P7).
- **Residual:** e(d,k) = R(d,k) − β(m,k) × R_f(d), where m is the month of d.

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Eligible:** U[d,k] = 1; sector[d,k] between 0 and 8; β(m,k) defined; e(d,k) defined (every input in it finite).
2. **Today's picks:** take the eligible keys that are not already held with an exit session later than d. Sort them by
   e(d,k), lowest first (ties: key name, ascending). The first four are today's picks (fewer if fewer are eligible).
3. **Renew, sell, buy:**
   - a pick that is held and whose exit session is d is **renewed**: its exit session becomes d + 5 and nothing is
     traded;
   - a held key whose exit session is d and that is not a pick is **sold** in the closing auction of d;
   - a pick that is not held is **bought** in the closing auction of d, with exit session d + 5.

   At most 20 keys are then held, by construction: at most 16 with exit sessions d+1 to d+4, and today's four picks.
4. **Weights:** N[d,k] = 1/20 for every key held after step 3, and 0 for every other key. W[d+1, b, k] = N[d,k] for
   every bar b < n_bars[d+1]. Weights change only at closes.

### Which returns are earned
A key bought at the close of session j earns the close-to-close total returns of sessions j+1 to j+5: the night after
j, then each session's bars, through the close of j+5. Each renewal adds five more sessions. At steady state the rule
holds 20 positions of 5% each, and buys four and sells four at each close.

### Corporate actions, early closes, halts and the universe
- **Ex-dividend, split and spin-off days:** nothing special is needed. The signal is built from total returns, so an
  ex-dividend drop is not a fall. A position held over an ex-date earns the dividend through `night`.
- **Early-close sessions:** the decision is at 12:45 with L(d) = 5, and trades are at the 13:00 close.
- **Leaving the universe:** a held key that leaves the top 200 is kept until its exit session (lowering or keeping a
  weight is always allowed). It cannot be renewed, because a renewal needs U = 1.
- **Halts and missing bars:** the rule does not test for them. It sets its weights, and the engine handles what it
  cannot fill:
  - on a session with no daily bar, the held weight stays until the first transition the engine can fill (engine
    notes E1), and the move across the gap is counted (E2);
  - a key held into a year with no bar file is filled at the official open and close (P2).
- **Stopping trading:** a held key that stops trading is ended by the engine (section 4; engine notes E3: at its last
  close, or at zero if it had fallen by more than half).
- **Missing data:** a key with a missing input is not eligible that session. Nothing is filled in.

### Ties
Ranking ties go to the key name, ascending. The rule never compares a price with a level built from another day's
prices, so the tie tolerance of `CONVENTIONS-INTRADAY.md` section 2 does not arise.

### Position size
1/20 of capital per key, at most 20 keys, never more than 1 in total. No leverage, no short side.

## Neighbours (each differs in kind; declared before any run)
1. **Plain reversal** (`signal: raw`): rank on R(d,k) itself, with the same eligible set. This asks whether the
   sector adjustment matters. The residual literature says it roughly doubles the risk-adjusted return (Blitz et al.
   2013; Huij and Lansdorp, via CXO).
2. **Hold ten sessions** (`hold_sessions: 10`, `picks_per_session: 2`): twice the holding time. Picks halve so the
   book stays at 20 positions of 5%. Dai et al.'s authors say the reversal in volatile stocks "lasts a few weeks at
   most"; this asks whether a second week still pays.
3. **Stress on** (`stress_only: true`): picks and renewals are made only on sessions when the previous session's VIX
   close, aux["VIX"][d−1], is above the median of aux["VIX"] over the 252 sessions before d. The median uses the
   sessions that exist; with fewer than 60, there are no picks. On other sessions held positions run to their exit
   sessions and are sold. Reversal pays more when liquidity providers are stretched (Nagel 2012; Hameed and Mian
   2015). The one-year median is the lab's existing convention (H006).
4. **Losers in rising sectors** (`rising_sectors_only: true`): a key is eligible only if its sector fund's 21-session
   return (R_f with F = 21, from the close of d−21 to 15:30) is among the four highest of the nine sector funds that
   session (funds with a missing value are left out; ties in fund order XLB to XLY). Sources:
   - within-industry reversal combined with across-industry momentum earned more than either alone (Hameed and
     Mian's 2010 draft via CXO: 2.3% a month);
   - one-month industry momentum "revives" reversal (Blitz, van der Grient and Honarvar 2023);
   - industry momentum combined with industry-relative reversal was one of the two high-turnover strategies with
     significant net spreads (Novy-Marx and Velikov, 2015 draft, snippet, UNVERIFIED).

## When each input is known
- `sector` and β(m,k): before the month starts, from earlier sessions only.
- r(j,k) and r_f(j) for j ≤ d−1: after the close of j.
- night[d,k], O[d,k] and the fund's: from bar 1 of d (after the opening auction).
- P(d,k) and P_f(d): at 15:30, the end of bar L(d).
- aux["VIX"][d−1]: after the close of d−1.
- U[d,k]: on session d (the month's list is fixed at its first session; the rule reads only the current session's U).

Everything is known at the 15:45 decision. Orders go to the closing auction of d.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"` (section 9). Each trade keeps its entry close, exit close and weight, and
moves to a random top-200 stock in the same 60-session volatility quintile on the entry day that the twin does not
already hold over the span. It answers the owner's question: does choosing the residual losers beat choosing random
stocks of the same jumpiness at the same moments?

The match matters here. Losers tend to be volatile stocks, and in a rising market volatile stocks beat calm ones
through market sensitivity alone ("stocks against their peers", the volatility trap). Reported but not deciding: the
unmatched twin (`match="none"`), and the beta and alpha against SPY.

## Baseline parameters and why
- **The sector fund as yardstick, with a beta.** The lab has no industry codes. The nine sector funds are the closest
  measured industries, and `sector` already picks the fund each stock tracks most. The beta removes the part of the
  stock's move that is its sensitivity to its sector, the systematic part that continues (Baldi-Lanfranchi et al.).
  Avellaneda and Lee build sector-ETF residuals the same way. The 120 sessions with at least 80 present are the
  window that sets `sector`, so the yardstick and its beta come from the same data.
- **Five-session formation, five-session hold.** One week is the horizon of the large-cap evidence (Lehmann 1990; de
  Groot et al. 2012, weekly ranks in the 100 and 500 largest US stocks). It is also longer than the 0.92-day
  half-life of inventory pressure.
- **No skipped day.** de Groot et al. skip a day between ranking and holding, against bid-ask bounce. Here the signal
  ends at a 15:30 trade and the purchase is at the official close, a different price. A one-cent spread on these
  stocks is 0.5 to 2 bp (from a $200 to a $50 stock), against weekly residuals of several percent (my arithmetic).
- **Four picks a session, 20 positions of 5%.** Twenty is a tenth of the universe: the decile the literature sorts on.
  Four a session held five sessions fills exactly 20.
- **Every trade in the closing auction.** It is the cheapest price the engine offers (the rest-of-day half-spread),
  and the bounce starts at night: Lou, Polk and Skouras (2019) find reversal profits "earned entirely overnight".
- **Equal weights.** No source supports another weighting at this horizon, and equal weights are what the twin uses.

## Expected trades, costs and feasibility
- **Start: May 2016.** `sector` and β need at least 80 sessions in common inside their 120-session window, and the
  daily files begin on 2016-01-04. April 2016 has about 60 such sessions and no sector; May 2016 is the first month
  with one (engine notes P7). Round 1 is about 3.7 years for this rule. Build the panel with `history_from` =
  2016-01-04.
- **Trades:** four a session, about 1,000 a year, less renewals (a pick that is again among the four lowest five
  sessions later). About 900 to 1,000 a year, or 3,300 to 3,700 in round 1 (my arithmetic). A signal-only count,
  with no returns, would settle it before registration.
- **Holding time:** five sessions, longer when renewed. Exposure is about 100% once 20 positions are held.
- **Turnover:** 20% of capital bought and 20% sold at each close, about 5,000% a year one way.
- **Cost per round trip:** both sides in the closing auction, at max(0.15, rest half-spread) + 0.35 bp a side.
  - For a $100 stock with a one-cent spread: 2 × (0.5 + 0.35) = 1.7 bp.
  - 1.2 bp at $200 and 2.7 bp at $50.
  - At 1.7 bp: about 0.86% of capital a year (252 × 4 × 1.7 bp / 20), and 1.7% with costs doubled.
- **Gross edge per trade needed:** about 1.7 bp to break even. The lab's feasibility rule (three round trips) asks
  about 5 bp.
- **Published size per trade.** These are long-leg figures: my arithmetic, halving the long-short spreads.
  - About 30 bp per one-week trade, from de Groot et al.'s 100 largest stocks, net of institutional costs, 1990-2009.
  - 14 to 17 bp a week, from within-industry monthly spreads (Hameed and Mian's draft, 1963-2006; Da et al.,
    1982-2009).
  - Both clear 5 bp several times over, if the effect survived. Since 2016 the only large-cap evidence is on the
    plain form, and it is weak (below).
- **Capacity:** paper only. At the lab's size the closing auction absorbs these orders without impact.

## Why it may fail
- **The notes' verdict:** ALIVE in the residual form, WEAKENED in the plain form. No test of either on the top 200
  after 2016 was found.
  - The plain weekly form in mega caps since 2016: a long-short Sharpe of 0.29 in one tutorial and negative in another
    (both PRACTITIONER).
  - The one large-cap reversal fund, UTRN, lagged the S&P 500 from 2018 and closed in 2025.
- **News leaks into a weekly signal.** The best published versions strip earnings announcements (Dai et al. 2024;
  Collin-Dufresne and Daniel's 2014 draft). The lab has no earnings dates, so an earnings fall that keeps going can be
  bought. D05 tests one remedy.
- **These are high-turnover names.** Medhat and Schmeling (2022) find one-month continuation, not reversal, in
  high-turnover stocks. Dai et al. reconcile the two: in high-turnover stocks the reversal is fast. Which wins at one
  week is exactly the test.
- **The yardstick is coarse.** There are nine funds for about eleven sectors, and no communication-services or
  real-estate fund. A stock badly matched to its fund carries sector news in its "residual".
- **Crash risk.** The long leg holds the losers when everything falls together (August 2007; March 2020). The kill
  rules below are for that.
- **Competing explanation:** a residual fall that starts a longer decline, as bad news trickles out. Gutierrez and
  Kelley (2008) find the weekly reversal followed by a longer continuation.
- **The volatility trap** is handled by the matched twin, not by the rule.
- **Cost sensitivity:** low. Costs are about 0.9% a year, so doubling them (G4) changes little if the gross edge is of
  the published size.

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (residual and within-industry reversal), traded
long-only in the direction the papers trade it.

## Tombstone
- Paper kill rules from the bootstrap: halve the size at the 95th-percentile drawdown, suspend at the 99th. Review
  after six consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.
- Retire if the sector map stops covering the universe, for example a fund closes or changes its index so that more
  than a fifth of the top 200 get `sector = -1`.

## Sources note
Every source is in `research/papers/2026-11-29-stocks-against-their-peers.md` (topics 1 and 2) and
`research/papers/2026-11-29-what-lasts-in-single-stocks.md` (parts 0 to 2: Novy-Marx and Velikov in part 0; the
reversal papers, Khandani and Lo and UTRN in part 1; Medhat and Schmeling in part 2). Lou, Polk and Skouras are in
`2026-11-29-night-and-day-in-single-stocks.md`. `post_publication_from` is the first date after de Groot et al.'s
1990-2009 sample, the large-cap weekly test this design follows. Blitz et al. (2023) run to 2021, so rounds 1 and 2
overlap their (global, monthly) sample. Engine behaviour is cited from `ENGINE-NOTES.md` in this folder.
